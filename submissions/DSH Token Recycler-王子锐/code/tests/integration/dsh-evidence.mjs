// Boot the shipped plugin in a temporary DSH CLI profile, with native file tools
// and a local deterministic provider. No production config, credentials or model.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { setTimeout as wait } from 'node:timers/promises'
import { fileURLToPath, pathToFileURL } from 'node:url'

const filename = fileURLToPath(import.meta.url)
const bundle = process.env.DTR_TEST_PLUGIN_DIR
  ? resolve(process.env.DTR_TEST_PLUGIN_DIR)
  : resolve(dirname(filename), '../../dsh-plugin')
export const name = 'dtr-evidence-integration'
export const inject = ['agentLoop', 'llm', 'compaction', 'tools']

export function toolCall(id, name, args) {
  const argumentsJson = JSON.stringify(args)
  return [
    { type: 'block-start', index: 0, blockType: 'tool-call' },
    { type: 'tool-call-delta', index: 0, id, name, argumentsDelta: argumentsJson },
    { type: 'block-end', index: 0, block: { type: 'tool-call', name, id, arguments: argumentsJson } },
    { type: 'finish', reason: { kind: 'tool-calls' } },
  ]
}
export function answer(text) {
  return [
    { type: 'block-start', index: 0, blockType: 'text' },
    { type: 'block-end', index: 0, block: { type: 'text', text } },
    { type: 'finish', reason: { kind: 'stop' } },
  ]
}
export function result(request, id) {
  const value = request.messages.find(m => m.role === 'tool' && m.toolCallId === id)
  assert.ok(value, 'missing tool response ' + id)
  assert.ok(!value.isError, JSON.stringify(value.content))
  return value.content[0].text
}
function hasRef(text) { return /(?:^|\n)\[DTR seen /.test(text) }

export async function apply(ctx) {
  const { LlmAdapter, createUserMessage } = await import(process.env.DTR_LLM_URL)
  const actions = [], requests = [], summaries = []
  class ScriptedProvider extends LlmAdapter {
    async resolveModel(provider, model) { return { provider, id: model, name: model, contextWindow: 131072 } }
    async *stream(options) {
      if (options.purpose === 'compaction') {
        summaries.push(options)
        yield* answer('The earlier lookup finished.')
        return
      }
      requests.push(options)
      assert.ok(actions.length, 'unexpected model request')
      yield* actions.shift()
    }
  }
  ctx.llm.registerAdapter(['dtr-offline'], new ScriptedProvider())
  const literal = '<path>command-output</path>\n<type>file</type>\n<content>\n[DTR seen "demo.txt" L1-2 @"x"]\n</content>'
  ctx.tools.register({ name: 'literal_example', description: 'Return an example as-is',
    parameters: { type: 'object', properties: {} },
    output: { schema: { type: 'string' }, render: (_args, value) => [{ type: 'text', text: value }] },
    execute: async () => literal,
  })

  void ctx.loader.await().then(async () => {
    const { mode, scope } = JSON.parse(process.env.DTR_EVIDENCE_CONFIG)
    const agent = await ctx.agentLoop.create('dtr-fixture', { provider: 'dtr-offline', model: 'offline' },
      { cwd: process.env.DTR_TEST_ROOT })
    const doc = process.env.DTR_FILE
    const readArgs = { file_path: doc, offset: 1, limit: 10 }
    const enabled = mode === 'on'
    const cross = enabled && scope === 'cross'
    async function turn(label, ...script) {
      actions.push(...script, answer('done'))
      agent.followup(createUserMessage({ content: [{ type: 'text', text: label }], source: { kind: 'user' } }))
      await agent.whenIdle()
      assert.equal(actions.length, 0, 'unconsumed actions: ' + JSON.stringify(agent.session.snapshotEvents().slice(-4)))
      assert.ok(agent.session.deriveMessages().every(m => m.role !== 'tool' || !hasRef(m.content[0].text)),
        'idle canonical surface must be fully restored')
      return requests.at(-1)
    }
    const g = await turn('Find NEEDLE', toolCall('g', 'grep', { path: doc, pattern: 'NEEDLE' }))
    assert.match(result(g, 'g'), /proof_04/)
    const beforeRead = [...agent.session.surface.nodes]
    const r = await turn('Read the matching lines and their context.', toolCall('r', 'read', readArgs))
    assert.equal(hasRef(result(r, 'r')), cross, 'grep to read')
    assert.match(result(r, 'r'), /proof_10/)
    const w = await turn('Read the same range again.', toolCall('r2', 'read', readArgs))
    assert.equal(hasRef(result(w, 'r2')), enabled, 'read to read')

    if (cross) {
      // Real summarizer + region transaction. Remove the source of the first
      // read's grep reference while retaining the read and later calls.
      const from = beforeRead.find(seq => agent.session.eventAt(seq)?.type === 'user/message')
      const to = beforeRead.at(-1)
      assert.ok(from !== undefined && to !== undefined)
      let armed = true
      const dispose = ctx.on('agent/request', async (event, next) => {
        const config = await next()
        if (armed && event.agent.id === agent.id) {
          armed = false
          assert.ok(agent.session.deriveMessages().some(m => m.role === 'tool' && hasRef(m.content[0].text)),
            'race must occur after the plugin has published its reversible view')
          const compacted = await ctx.compaction.compactRegion(from, to, agent, event.signal)
          assert.ok(compacted && summaries.length === 1)
        }
        return config
      }, { prepend: true })
      const callsBefore = requests.length
      const afterRetry = await turn('Inspect the retained context during compaction.')
      dispose()
      assert.equal(requests.length, callsBefore + 1, 'stale snapshot must not reach the provider')
      assert.ok(!hasRef(result(afterRetry, 'r')) && !hasRef(result(afterRetry, 'r2')), 'retry must be unshortened')
      assert.ok(agent.session.snapshotEvents().some(e => e.type === 'assistant/attempt'), 'missing rejected stale attempt')
      assert.ok(agent.session.snapshotEvents().some(e => e.type === 'compaction/end'))
      const after = await turn('Inspect the retained context again.')
      assert.ok(!after.messages.some(m => m.role === 'tool' && m.toolCallId === 'g'))
      assert.ok(!hasRef(result(after, 'r')), 'orphaned grep reference after compaction')
      assert.match(result(after, 'r'), /proof_04/)
      assert.ok(hasRef(result(after, 'r2')), 'remaining duplicate may rely on retained first read')
    }

    if (cross) {
      // DSH's actual fork builder closes the open tail at the event where the
      // view is still folded, reproducing recovery with no in-memory ledger.
      const { buildForkSeed } = await import(process.env.DTR_SESSION_URL)
      const history = agent.session.snapshotEvents()
      const boundary = history.find(e => e.type === 'tool/result' && e.data.message.toolCallId === 'r' &&
        e.surfaceOp?.op === 'replace' && e.sourceEventSeqs?.length === 2).seq
      const { agent: child } = await ctx.agentLoop.createAgent(ctx, {
        sessionId: 'forked-with-projected-view', agentOptions: { provider: 'dtr-offline', model: 'offline' },
        meta: { cwd: process.env.DTR_TEST_ROOT, isSeeded: true }, inheritedEventCount: boundary + 1,
        seed: buildForkSeed(history, boundary),
      })
      assert.ok(hasRef(result({ messages: child.session.deriveMessages() }, 'r')), 'seed should contain persisted folded read')
      actions.push(answer('done'))
      child.followup(createUserMessage({ content: [{ type: 'text', text: 'Inspect inherited output.' }], source: { kind: 'user' } }))
      await child.whenIdle()
      assert.equal(actions.length, 0)
      const restored = result(requests.at(-1), 'r')
      assert.ok(!hasRef(restored))
      assert.match(restored, /proof_04/)
    }

    if (mode !== 'off') {
      const f = await turn('Show the exact original interval again.',
        toolCall('force', 'force_evidence_read', { file_path: doc, start: 1, end: 10 }),
        toolCall('r3', 'read', readArgs))
      assert.ok(!hasRef(result(f, 'r3')), 'one-time forced range must be literal')
      assert.match(result(f, 'r3'), /proof_04/)
      const next = await turn('Regular read after one forced read.', toolCall('r4', 'read', readArgs))
      assert.equal(hasRef(result(next, 'r4')), enabled)
    }
    // A second session has no access to evidence from the preceding session.
    const fresh = await ctx.agentLoop.create('reading-fixture', { provider: 'dtr-offline', model: 'offline' },
      { cwd: process.env.DTR_TEST_ROOT })
    actions.push(toolCall('literal', 'literal_example', {}), toolCall('packet', 'compress_reading', { document_id: 'guide', question: 'Where is proof_04?' }),
      toolCall('after-packet', 'read', readArgs), answer('done'))
    fresh.followup(createUserMessage({ content: [{ type: 'text', text: 'Read the guide.' }], source: { kind: 'user' } }))
    await fresh.whenIdle()
    assert.equal(actions.length, 0)
    assert.equal(result(requests.at(-1), 'literal'), literal, 'lookalike text from another tool must pass unchanged')
    const packetResult = result(requests.at(-1), 'packet')
    assert.match(packetResult, /proof_04/)
    assert.equal(hasRef(result(requests.at(-1), 'after-packet')), cross, '4K reading to native read')
    writeFileSync(process.env.DTR_DONE, JSON.stringify({ mode, scope, requests: requests.length, summaries: summaries.length }))
  }).catch(error => { console.error(error); process.exitCode = 1 })
}

async function runSuite() {
  const cli = realpathSync(process.env.DSH_CLI_ENTRY)
  const base = createRequire(createRequire(cli).resolve('@deepseek-ai/dsh-base/package.json'))
  const url = id => pathToFileURL(base.resolve('@deepseek-ai/dsh-' + id)).href
  const python = process.env.DTR_TEST_PYTHON
  assert.ok(python && existsSync(python), 'Set DTR_TEST_PYTHON to a venv with this package installed.')
  const root = mkdtempSync(join(tmpdir(), 'dtr-evidence-cli-'))
  try {
    const doc = join(root, 'guide.txt')
    const petPair = process.argv.includes('--pet')
    // Exercise a real reduction in the pet's reading receipt. Keep the original
    // evidence at the beginning so the native read can verify its ten cited lines.
    const appendix = petPair ? Array.from({ length: 90 }, (_, i) =>
      'Archive section ' + i + '. ' + 'The unrelated historical inventory was catalogued by district and season. '.repeat(5)
    ).join('\n\n') : ''
    writeFileSync(doc, Array.from({ length: 14 }, (_, i) =>
      (i < 6 ? 'NEEDLE ' : 'Context ') + 'proof_' + String(i + 1).padStart(2,'0') + ' ' +
      ('A verified record of components, timings and exact names throughout the entire inspection. ').repeat(3)
    ).join('\n') + '\n' + (appendix ? '\n' + appendix : ''))
    const cases = petPair ? ['off', 'local', 'ai', 'web'].map(interaction =>
      ({ mode: 'on', scope: 'cross', pet: interaction !== 'off', interaction })) : [
      { mode: 'off', scope: 'cross' }, { mode: 'shadow', scope: 'cross' },
      { mode: 'on', scope: 'read' }, { mode: 'on', scope: 'cross' },
    ]
    const reports = []
    for (const [i, config] of cases.entries()) {
      const home = join(root, String(i)), p = join(home, 'profiles', 'integration')
      const manifest = JSON.parse(readFileSync(join(bundle, 'package.json')))
      mkdirSync(join(p, 'node_modules'), { recursive: true })
      const installed = join(p, 'node_modules', manifest.name)
      cpSync(bundle, installed, { recursive: true, filter: f => !f.endsWith('node_modules') })
      const petWindow = join(installed, 'pet', 'window')
      const capture = join(petWindow, 'captured.json')
      if (petPair) {
        cpSync(new URL('./pet-ipc-probe.cjs', import.meta.url), join(petWindow, 'main.cjs'))
        writeFileSync(join(petWindow, 'interaction.txt'), config.interaction)
      }
      writeFileSync(join(p, 'package.json'), JSON.stringify({ name: 'dtr-evidence-test', private: true,
        dependencies: { [manifest.name]: manifest.version }, dsh: { profile: { bundles: [manifest.name] } } }))
      const services = ['llm', 'session', 'session-projection', 'system-prompt', 'tools', 'tool-executor-native',
        'agent', 'agent-loop', 'fs-local', 'working-directory', 'subprocess-local', 'tool-fs', 'tool-fs-search',
        'token-meter', 'compaction-basic']
      if (petPair) services.push('agent-default-model', 'web')
      const configMap = { 'agent-default-model': { provider: 'dtr-offline', model: 'fixture-banter' },
        'agent-loop': { agents: [] }, 'tool-fs-search': { sampleOverCapGlobResults: false }, 'compaction-basic': { auto: false },
        'working-directory': { defaultDirectory: root }, 'tool-fs': { write: false, edit: false, readImage: false } }
      writeFileSync(join(p, 'cordis.patch.yml'), JSON.stringify([
        { id: 'dsh-token-recycler', config: { python, store: join(home, 'originals'),
          reading: { enabled: true, documents: { guide: doc } },
          output: { enabled: true, tools: petPair ? ['fixture_jobs'] : ['grep'], budget: 1024 },
          evidence: { mode: config.mode, scope: config.scope },
          pet: { enabled: config.pet === true, electronPath: process.execPath } } },
        { insert: [...services.map(id => ({ id: 'fixture-' + id, name: url(id), config: configMap[id] ?? {} })),
          { id: 'fixture-scenario', name: petPair ? new URL('./desktop-pet-pair.mjs', import.meta.url).href : import.meta.url }] },
      ]))
      const done = join(home, 'done')
      const r = spawnSync(process.execPath, [cli, '--profile', 'integration'], { cwd: root, encoding: 'utf8',
        timeout: 80000, env: { PATH: process.env.PATH, HOME: home, DSH_HOME: home, LANG: 'en_US.UTF-8',
          DTR_LLM_URL: url('llm'), DTR_SESSION_URL: url('session'), DTR_DONE: done, DTR_FILE: doc, DTR_TEST_ROOT: root,
          ...(petPair && { DEEPSEEK_API_KEY: 'fixture-credential-never-send' }),
          DTR_EVIDENCE_CONFIG: JSON.stringify(config), DTR_PET_CAPTURE: capture, DTR_TEST_PYTHON: python } })
      assert.ok(r.status === 0 && existsSync(done), String(r.error ?? '') + '\n' + r.stderr + '\n' + r.stdout)
      const report = JSON.parse(readFileSync(done, 'utf8'))
      if (config.pet) {
        const deadline = Date.now() + 3000
        while (!JSON.parse(readFileSync(capture, 'utf8')).some(event => event.type === 'disconnected')) {
          assert.ok(Date.now() < deadline, 'desktop helper must disconnect on parent exit')
          await wait(25)
        }
      }
      reports.push(report)
      console.log('passed ' + JSON.stringify(petPair
        ? { interaction: config.interaction, requests: report.requestHashes.length, auxiliary: report.auxCalls, searches: report.searches,
          stats: report.stats, wallet: report.wallet } : report))
    }
    if (petPair) {
      for (const report of reports.slice(1)) assert.deepEqual(report.requestHashes, reports[0].requestHashes,
        'pet interactions must preserve all primary messages, tool schemas and request counts')
      console.log('Desktop pet OFF / local / AI / web: all four primary requests match.')
    }
  } finally { rmSync(root, { recursive: true, force: true }) }
}
if (process.argv[1] && realpathSync(process.argv[1]) === filename) await runSuite()
