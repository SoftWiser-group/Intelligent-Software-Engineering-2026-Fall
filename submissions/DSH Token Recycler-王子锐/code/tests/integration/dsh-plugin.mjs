// Run with DSH_CLI_ENTRY pointing to an installed DSH CLI JavaScript entry and
// DTR_TEST_PYTHON pointing to a Python environment containing this project.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const ownPath = fileURLToPath(import.meta.url)
const bundle = process.env.DTR_TEST_PLUGIN_DIR
  ? resolve(process.env.DTR_TEST_PLUGIN_DIR)
  : resolve(dirname(ownPath), '../../dsh-plugin')
const documentText = '🚉北站每天八点开放。南站每天九点开放。'
const question = 'Which job failed and what is its error code?'
const jobs = JSON.stringify(Array.from({ length: 80 }, (_, id) => ({
  id, status: id === 23 ? 'failed' : 'ok', error: id === 23 ? 'E_TIMEOUT' : null,
})))
const lines = (n, build) => Array.from({ length: n }, (_, i) => build(i)).join('\n')
const toolCases = [
  {
    category: 'search', tool: 'grep', args: { pattern: 'needle', path: 'src' },
    raw: 'Found 61 matches\n\nsrc/index.py\n' + lines(61, i =>
      `Line ${i + 1}: ${i === 50 ? 'needle = selected_marker' : 'irrelevant_identifier'}`),
    evidence: /src\/index\.py:51:needle = selected_marker/,
  },
  {
    category: 'directory', tool: 'glob', args: { pattern: '**/*.ts' },
    raw: lines(100, i => `packages/application/src/component_${i}.ts`)
      + '\n\n(Showing 100 of 152 paths. Full sorted result stored at: fixture://all-paths. Read to inspect.)',
    evidence: /packages\/application\/src\/.*component_0\.ts/,
  },
  {
    category: 'log', tool: 'grep', args: { pattern: '.', path: 'service.log' },
    raw: 'Found 60 matches\n\nservice.log\n' + lines(60, i =>
      `Line ${i + 1}: ${i === 40 ? 'ERROR code E_CHECKPOINT' : 'INFO working through queue'}`),
    evidence: /service\.log:41:ERROR code E_CHECKPOINT/,
  },
  {
    category: 'test', tool: 'bash', args: { command: 'pytest -v' },
    raw: lines(90, i => `tests/test_io.py::test_case_${i} PASSED`)
      + '\n______ test_header ______\nE   AssertionError: missing tag\n1 failed, 90 passed in 0.12s\n[exit code: 1]',
    evidence: /test_header[\s\S]*missing tag[\s\S]*1 failed, 90 passed/,
  },
  {
    category: 'diff', tool: 'bash', args: { command: 'git diff' },
    raw: 'diff --git a/lib.py b/lib.py\n--- a/lib.py\n+++ b/lib.py\n@@ -1,101 +1,101 @@\n'
      + lines(100, i => ` untouched safe line ${i}`) + '\n-suspended = True\n+suspended = False',
    evidence: /--- a\/lib\.py[\s\S]*-suspended = True\n\+suspended = False/,
  },
  {
    category: 'git', tool: 'bash', args: { command: 'git status --short' },
    raw: lines(100, i => i === 91 ? 'UU src/conflict.rs' : `?? build/artifact_${i}.out`),
    evidence: /UU src\/conflict\.rs/,
  },
  {
    category: 'build', tool: 'bash', args: { command: 'cargo build' },
    raw: '[stderr]\n' + lines(100, i => `   Compiling library_${i} v1.0.0`)
      + '\nerror[E0308]: incompatible type\n  --> src/lib.rs:4:5\nerror: could not compile library\n[exit code: 1]',
    evidence: /\[stderr\][\s\S]*error\[E0308\]: incompatible type[\s\S]*src\/lib\.rs:4:5/,
  },
  {
    category: 'json', tool: 'fixture_jobs', args: { question }, raw: jobs,
    evidence: /"id":23,"status":"failed","error":"E_TIMEOUT"/,
  },
  {
    category: 'terminal', tool: 'bash', args: { command: 'fixture-progress' },
    raw: lines(110, i => i === 50 ? '\x1b[31mValueError: T_CONFIG\x1b[0m' : `stage ${i}: processed item`)
      + '\n[exit code: 2]',
    evidence: /ValueError: T_CONFIG/,
  },
  {
    category: 'html', tool: 'web_fetch', args: { url: 'https://example.invalid/help' },
    raw: '<html><body><nav>' + 'menu item '.repeat(300)
      + '</nav><article><h1>Service access</h1><p>Requests close on May 12. '
      + 'The committee meets weekly. '.repeat(8) + '</p></article></body></html>',
    evidence: /Service access[\s\S]*Requests close on May 12/,
  },
]
const overflowCase = {
  tool: 'bash', args: { command: 'fixture-critical' },
  raw: lines(80, i => `ValueError: preserve every unique diagnostic ${i}`),
}
const rawCases = [...toolCases.filter(item => item.tool !== 'fixture_jobs'), overflowCase]

export const name = 'dsh-token-recycler-test-driver'
export const inject = ['tools']

// This file also acts as the fixture plugin inside the isolated DSH process.
export async function apply(ctx) {
  const { defineTool } = await import(process.env.TEST_TOOLS_MODULE)
  const output = { schema: { type: 'string' }, render: (_args, value) => [{ type: 'text', text: value }] }
  const tools = ['fixture_jobs', 'fixture_other', 'fixture_failure', 'fixture_blocks', 'fixture_policy']
  for (const toolName of tools) {
    ctx.tools.register(defineTool({
      name: toolName, description: 'Offline test fixture',
      parameters: { question: { type: 'string', required: true } },
      output: toolName === 'fixture_blocks' ? { ...output, render: (_args, value) => [
        { type: 'text', text: value }, { type: 'text', text: 'second block' },
      ] } : output,
      async execute() {
        if (toolName === 'fixture_failure') throw Error('fixture failure sentinel')
        return jobs
      },
    }))
  }
  // These fixture tools render already-produced, realistic DSH responses. No
  // shell commands, HTTP requests, model providers or external plugins run.
  for (const toolName of new Set(rawCases.map(item => item.tool))) {
    const fixtures = rawCases.filter(item => item.tool === toolName)
    const keys = [...new Set(fixtures.flatMap(item => Object.keys(item.args)))]
    ctx.tools.register(defineTool({
      name: toolName, description: 'Offline output routing fixture',
      parameters: Object.fromEntries(keys.map(key => [key, { type: 'string' }])),
      output,
      async execute(args) {
        const fixture = fixtures.find(item => Object.entries(item.args).every(([key, val]) => args[key] === val))
        assert.ok(fixture, 'unknown fixture call for ' + toolName)
        return fixture.raw
      },
    }))
  }

  ctx.on('tools/post-execute', async (exec, result, next) => {
    if (exec.name === 'fixture_policy') return { kind: 'accept', content: [{ type: 'text', text: 'already transformed' }] }
    return next()
  })

  void ctx.loader.await().then(async () => {
    const { reading, output: outputEnabled, broken, overflow = 'original' } = JSON.parse(process.env.TEST_SCENARIO)
    const evidenceTool = 'compress_reading'
    const available = ctx.tools.schemas().map(tool => tool.name)
    assert.equal(available.includes(evidenceTool), reading)
    let calls = 0
    const run = async (name, args) => {
      const callId = 'fixture-' + (++calls)
      const signal = new AbortController().signal
      if (process.env.TEST_BATCH_EXECUTOR === 'true') {
        const batch = await ctx.tools.execute({
          calls: [{ type: 'tool-call', id: callId, name, arguments: JSON.stringify(args) }], signal,
        })
        return batch.results[0].result
      }
      return ctx.tools.execute({ name, arguments: args, callId, signal })
    }
    const expectText = (result, expected) => {
      assert.ok(!result.isError, JSON.stringify(result.content))
      assert.deepEqual(result.content, [{ type: 'text', text: expected }])
      assert.equal(result.value, expected)
    }

    const before = await run('fixture_other', { question })
    expectText(before, jobs)
    assert.ok(!existsSync(process.env.TEST_STORE), 'a non-selected tool invoked compression')
    const bad = await run('fixture_failure', { question })
    assert.ok(bad.isError)
    assert.match(JSON.stringify(bad.content), /fixture failure sentinel/)
    assert.ok(!existsSync(process.env.TEST_STORE), 'a failed tool invoked compression')

    const blocks = await run('fixture_blocks', { question })
    assert.deepEqual(blocks.content.map(block => block.text), [jobs, 'second block'])
    const policy = await run('fixture_policy', { question })
    assert.equal(policy.value, jobs)
    assert.deepEqual(policy.content, [{ type: 'text', text: 'already transformed' }])
    assert.ok(!existsSync(process.env.TEST_STORE), 'a skipped or already-transformed result invoked Python')

    const processed = await run('fixture_jobs', { question })
    if (outputEnabled && !broken) {
      assert.ok(!processed.isError)
      assert.equal(processed.value, jobs, 'programmatic callers must retain the canonical value')
      assert.equal(processed.content.length, 1)
      const visible = processed.content[0].text
      assert.notEqual(visible, jobs)
      assert.match(visible, /E_TIMEOUT/)
      const counted = spawnSync(process.env.TEST_GOOD_PYTHON, ['-I', '-B', '-c',
        'import sys; from dsh_token_recycler.tokens import TokenCounter; print(TokenCounter().text(sys.stdin.read()))'],
      { input: visible, encoding: 'utf8' })
      assert.equal(counted.status, 0, counted.stderr)
      assert.ok(Number(counted.stdout) <= 128, 'model-visible text exceeds budget')
    } else {
      expectText(processed, jobs)
    }
    if (reading && outputEnabled && !broken && overflow === 'original') {
      const observed = []
      for (const fixture of toolCases) {
        const result = fixture.tool === 'fixture_jobs' ? processed : await run(fixture.tool, fixture.args)
        assert.ok(!result.isError, fixture.category + ' returned an error')
        assert.equal(result.value, fixture.raw, fixture.category + ' changed the canonical result')
        const visible = result.content[0].text
        assert.notEqual(visible, fixture.raw, fixture.category + ' did not compress')
        assert.match(visible, fixture.evidence, fixture.category + ' lost the marked evidence')
        if (fixture.raw.includes('[exit code:')) {
          assert.equal(visible.split('\n').at(-1), fixture.raw.split('\n').at(-1), 'lost shell status')
        }
        if (fixture.tool === 'glob') {
          assert.ok(visible.endsWith(fixture.raw.split('\n').at(-1)), 'lost upstream glob recovery locator')
        }
        const source = createHash('sha256').update(fixture.raw).digest('hex')
        assert.equal(readFileSync(join(process.env.TEST_STORE, source), 'utf8'), fixture.raw)
        observed.push({ ...fixture, visible })
      }
      // Check the DSH hook against the public Python entry and its exact token
      // counts. Sending all ten together loads the tokenizer only once.
      const probe = spawnSync(process.env.TEST_GOOD_PYTHON, ['-I', '-B', '-c', [
        'import json, sys',
        'from dsh_token_recycler.tokens import TokenCounter',
        'from dsh_token_recycler.tool_output import compress_tool',
        'c = TokenCounter()',
        'for f in json.load(sys.stdin):',
        ' a = f["args"]',
        ' r = compress_tool(f["raw"], a.get("question", a.get("pattern", "")), 128, c, tool=f["tool"], command=a.get("command",""), pattern=a.get("pattern",""), path=a.get("path",""))',
        ' assert r["category"] == f["category"] and r["reason"] == "compressed", (f["category"],r)',
        ' assert r["text"] == f["visible"] and r["output_tokens"] == c.text(f["visible"]) <= 128, f["category"]',
      ].join('\n')], { input: JSON.stringify(observed), encoding: 'utf8' })
      assert.equal(probe.status, 0, probe.error?.message || probe.stderr)
    }
    if (outputEnabled && !broken) {
      const result = await run(overflowCase.tool, overflowCase.args)
      assert.equal(result.value, overflowCase.raw)
      if (overflow === 'reference') {
        const source = createHash('sha256').update(overflowCase.raw).digest('hex')
        assert.equal(result.content[0].text, '[Original output: ' + source + ']')
        assert.equal(readFileSync(join(process.env.TEST_STORE, source), 'utf8'), overflowCase.raw)
      } else {
        expectText(result, overflowCase.raw)
      }
    }

    if (reading) {
      const args = { question: '南站几点开放？', document_id: 'station' }
      const read = await run(evidenceTool, args)
      if (broken) {
        assert.ok(read.isError, 'reading must explicitly report a missing compressor')
      } else {
        assert.ok(!read.isError, JSON.stringify(read.content))
        assert.equal(read.value, read.content[0].text)
        const { passages } = JSON.parse(read.value)
        assert.ok(passages.some(row => row.text.includes('南站每天九点开放')))
        for (const row of passages) assert.equal(row.text, Array.from(documentText).slice(row.start, row.end).join(''))
        const escaped = await run(evidenceTool, { ...args, document_id: '../private.txt' })
        assert.ok(escaped.isError)
        assert.ok(!JSON.stringify(escaped.content).includes('PRIVATE_SENTINEL'))
      }
    } else {
      const missing = await run(evidenceTool, { document_id: 'station', question: '南站？' })
      assert.ok(missing.isError)
    }
    writeFileSync(process.env.TEST_DONE, 'passed')
  }).catch(error => {
    console.error(error)
    process.exitCode = 1
  })
}

function runSuite() {
  const entry = process.env.DSH_CLI_ENTRY
  assert.ok(entry && existsSync(entry), 'Set DSH_CLI_ENTRY to the installed dsh CLI JavaScript entry.')
  const cli = realpathSync(entry)
  const cliRequire = createRequire(cli)
  const dsh = createRequire(cliRequire.resolve('@deepseek-ai/dsh-base/package.json'))
  const modules = ['@deepseek-ai/dsh-system-prompt', '@deepseek-ai/dsh-tools']
    .map(pkg => pathToFileURL(dsh.resolve(pkg)).href)
  // Newer DSH compositions select an executor explicitly. Older releases
  // include native execution in dsh-tools and do not publish this package.
  let executor
  try {
    executor = pathToFileURL(dsh.resolve('@deepseek-ai/dsh-tool-executor-native')).href
  } catch (error) {
    if (error.code !== 'MODULE_NOT_FOUND') throw error
  }
  const python = process.env.DTR_TEST_PYTHON || 'python3'
  const manifest = JSON.parse(readFileSync(join(bundle, 'package.json'), 'utf8'))
  const root = mkdtempSync(join(tmpdir(), 'dsh-token-recycler-dsh-'))
  const scenarios = [
    { reading: true, output: true },
    { reading: true, output: false },
    { reading: false, output: true },
    { reading: false, output: false },
    { reading: true, output: true, broken: true },
    { reading: false, output: true, overflow: 'reference' },
  ]
  try {
    writeFileSync(join(root, 'station.txt'), documentText)
    writeFileSync(join(root, 'private.txt'), 'PRIVATE_SENTINEL')
    for (const [index, scenario] of scenarios.entries()) {
      const home = join(root, String(index))
      const profile = join(home, 'profiles', 'integration')
      const installed = join(profile, 'node_modules', manifest.name)
      mkdirSync(dirname(installed), { recursive: true })
      cpSync(bundle, installed, { recursive: true, filter: path => !path.endsWith('/node_modules') })
      writeFileSync(join(profile, 'package.json'), JSON.stringify({
        name: 'dsh-test-profile', private: true, dependencies: { [manifest.name]: manifest.version },
        dsh: { profile: { bundles: [manifest.name] } },
      }))
      const store = join(home, 'originals')
      const done = join(home, 'done')
      const patch = [
        { id: 'dsh-token-recycler', config: {
          python: scenario.broken ? join(home, 'missing-python') : python, store,
          reading: { enabled: scenario.reading, documents: { station: join(root, 'station.txt') } },
          output: { enabled: scenario.output, budget: 128, overflow: scenario.overflow ?? 'original',
            tools: ['fixture_jobs', 'fixture_failure', 'fixture_blocks', 'fixture_policy', 'compress_reading',
              ...new Set(rawCases.map(item => item.tool))] },
        } },
        { insert: [
          { id: 'fixture-system-prompt', name: modules[0] },
          { id: 'fixture-tools', name: modules[1] },
          ...(executor ? [{ id: 'fixture-executor', name: executor }] : []),
          { id: 'fixture-driver', name: import.meta.url },
        ] },
      ]
      writeFileSync(join(profile, 'cordis.patch.yml'), JSON.stringify(patch))
      // Do not inherit production settings, tokens, sessions, uploads or model providers.
      const env = {
        HOME: home, DSH_HOME: home, PATH: process.env.PATH, LANG: 'en_US.UTF-8',
        TEST_GOOD_PYTHON: python, TEST_SCENARIO: JSON.stringify(scenario),
        TEST_BATCH_EXECUTOR: String(Boolean(executor)),
        TEST_TOOLS_MODULE: modules[1], TEST_STORE: store, TEST_DONE: done,
      }
      const r = spawnSync(process.execPath, [cli, '--profile', 'integration'], {
        cwd: home, env, encoding: 'utf8', timeout: 60000, stdio: ['ignore', 'pipe', 'pipe'],
      })
      assert.equal(r.status, 0, r.error?.message || r.stderr || r.stdout)
      assert.ok(existsSync(done), 'fixture did not complete: ' + r.stderr)
      console.log('passed', JSON.stringify(scenario))
    }
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(ownPath)) runSuite()
