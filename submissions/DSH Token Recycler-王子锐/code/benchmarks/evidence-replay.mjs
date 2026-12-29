/** Offline paired replay of fixed tool workflows with the shipped request projector. */
import { spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { mkdir, writeFile } from 'node:fs/promises'
import { basename, dirname, resolve } from 'node:path'
import { createInterface } from 'node:readline'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { projectEvidence } from '../dsh-plugin/evidence/project.mjs'
import { readFacts, grepFacts, passageFacts } from '../dsh-plugin/evidence/sources.mjs'
import { FORCE_SCHEMA, formatForceReceipt } from '../dsh-plugin/evidence/force-read.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const arms = { baseline: ['off', 'cross'], read_only: ['on', 'read'], cross_tool: ['on', 'cross'] }
const textBlock = text => [{ type: 'text', text }]
const interval = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i)
const step = (...calls) => ({ calls })

/** One offline tokenizer process for all arms; retain exact whole-string counts. */
export function openCounter(python, pythonArgs = []) {
  const program = `from dsh_token_recycler.tokens import TokenCounter
import json,sys
counter=TokenCounter()
for line in sys.stdin:
 print(json.dumps([counter.text(s) for s in json.loads(line)]),flush=True)`
  const child = spawn(python, [...pythonArgs, '-B', '-u', '-c', program], { cwd: root, stdio: ['pipe', 'pipe', 'pipe'] })
  const queue = [], cache = new Map()
  let problem = '', stopped
  function fail(error) {
    stopped = error
    for (const task of queue.splice(0)) task.reject(error)
  }
  child.on('error', fail)
  child.stdin.on('error', fail)
  child.stderr.on('data', chunk => { problem = (problem + chunk).slice(-2000) })
  child.on('close', code => fail(new Error(`tokenizer terminated (${code}): ${problem}`)))
  createInterface({ input: child.stdout }).on('line', line => {
    const task = queue.shift()
    if (!task) return
    try { task.resolve(JSON.parse(line)) } catch (error) { task.reject(error) }
  })
  async function many(strings) {
    const missing = [...new Set(strings.filter(s => !cache.has(s)))]
    if (missing.length) {
      if (stopped) throw stopped
      const values = await new Promise((res, rej) => {
        queue.push({ resolve: res, reject: rej })
        child.stdin.write(JSON.stringify(missing) + '\n')
      })
      if (values.length !== missing.length || values.some(n => !Number.isSafeInteger(n))) throw Error('bad tokenizer reply')
      missing.forEach((s, i) => cache.set(s, values[i]))
    }
    return strings.map(s => cache.get(s))
  }
  const count = async s => (await many([s]))[0]
  count.many = many
  return { count, close: () => child.stdin.end() }
}

function document(file, change = false) {
  const lines = interval(1, 90).map(n => `check_${String(n).padStart(3, '0')} = validate(route='eu-${n % 5}', attempts=${n % 3 + 2}, key='record-${993 + 7 * n}')`)
  if (change) lines[9] = 'check_010 = validate(route="ap-2", attempts=99, key="reissued")'
  const source = lines.join('\n') + '\n'
  return { file, lines, source, version: createHash('sha256').update(source).digest('hex') }
}

function toolCall(id, tool, doc, numbers, { canonical = numbers, partial = false, error = false, verified = true, force = false } = {}) {
  const { file, lines, source, version } = doc
  let raw, rows, args
  if (tool === 'grep') {
    const rendered = numbers.map(n => `${file}:${n}:${lines[n - 1]}`)
    raw = rendered.join('\n')
    const matches = canonical.map(n => ({ path: file, lineNumber: n, line: lines[n - 1] }))
    rows = grepFacts(new Map([[file, {file, version}]]), matches, raw)
    args = { path: file, pattern: 'validate' }
  } else if (tool === 'compress_reading') {
    const first = numbers[0], last = numbers.at(-1)
    const start = first === 1 ? 0 : lines.slice(0, first - 1).join('\n').length + 1
    const end = start + lines.slice(first - 1, last).join('\n').length - (partial ? 12 : 0)
    raw = JSON.stringify({ passages: [{ start, end, text: source.slice(start, end) }] })
    rows = passageFacts(file, version, source, raw)
    args = { document_id: 'checks', question: 'Find the validation checks for the active region.' }
  } else {
    raw = [`<path>${file}</path>`, '<type>file</type>', '<content>', ...numbers.map(n => `${n}: ${lines[n - 1]}`), '',
      `(Showing lines ${numbers[0]}-${numbers.at(-1)} of ${lines.length}. Use offset=${numbers.at(-1) + 1} to continue.)`, '</content>'].join('\n')
    const complete = { path: file, lines: canonical.map(n => ({ number: n, text: lines[n - 1] })) }
    rows = readFacts(file, version, complete, raw)
    args = { file_path: file, offset: numbers[0], limit: numbers.length }
  }
  if (error) raw = 'File access failed.'
  return { id, tool, raw, args, doc, force, error, verified,
    meta: { tool, rows: error || !verified ? [] : rows, force } }
}

/** Source ranges are fixed before each arm; errors, compaction, unsupported provenance and misses stay in the denominator. */
export function fixtures() {
  const a = document('/work/agent/checks.py'), b = document(a.file, true), other = document('/work/other/checks.py')
  const grep = (id, lo, hi, opts) => toolCall(id, 'grep', a, interval(lo, hi), opts)
  const read = (id, lo, hi, doc = a, opts) => toolCall(id, 'read', doc, interval(lo, hi), opts)
  const fourK = (id, lo, hi, opts) => toolCall(id, 'compress_reading', a, interval(lo, hi), opts)
  const scenario = (id, steps) => ({ id, steps })
  return [
    scenario('disjoint', [step(grep('g1', 2, 14)), step(read('r1', 40, 54))]),
    scenario('repeat-read', [step(read('r0', 4, 41)), step(read('r1', 14, 50)), step(read('r2', 8, 28))]),
    scenario('grep-window', [step(grep('g1', 14, 32)), step(read('r1', 8, 57))]),
    scenario('grep-budget', [step(grep('g1', 20, 27, { canonical: interval(1, 75) })), step(read('r1', 10, 39))]),
    scenario('reading-partial', [step(fourK('k1', 17, 44, { partial: true })), step(read('r1', 10, 46))]),
    scenario('mixed-sources', [step(grep('g1', 8, 22)), step(fourK('k1', 33, 46)), step(read('r1', 3, 55))]),
    scenario('edited', [step(grep('g1', 2, 35)), step(read('r1', 2, 35, b))]),
    scenario('different-file-same-bytes', [step(grep('g1', 5, 30)), step(read('r1', 5, 30, other))]),
    scenario('unverified-grep', [step(grep('g1', 1, 38, {verified: false})), step(read('r1', 1, 38))]),
    scenario('parallel', [step(grep('g1', 9, 40), read('r1', 9, 40)), step(read('r2', 15, 42))]),
    scenario('compacted-before-receive', [step(grep('g1', 9, 38)), { reset: 'checkpoint' }, step(read('r1', 9, 38))]),
    scenario('anchor-removed-read-survives', [step(fourK('k1', 8, 30)), step(read('r1', 10, 27)), { prune: ['k1'] }, step(read('r2', 2, 14))]),
    scenario('branch', [step(read('r0', 12, 42)), { reset: 'sibling branch' }, step(read('r1', 12, 42))]),
    scenario('failed-read', [step(read('fail', 8, 26, a, {error: true})), step(read('r1', 4, 31))]),
    scenario('explicit-force', [step(grep('g1', 1, 26)), step(read('r1', 1, 26)), step(read('force', 12, 23, a, {force: true}))]),
    scenario('recovery-if-hidden', [step(grep('g1', 3, 34)), step(read('r1', 8, 30)), { recoverIfHidden: 'r1', line: 15, call: read('force', 13, 17, a, {force: true}) }]),
  ]
}

function toolText(m) { return m.content?.filter(x => x.type === 'text').map(x => x.text).join('\n') ?? '' }
function messagesFor(calls) {
  const content = calls.map(c => ({ type: 'tool-call', name: c.tool, id: c.id, arguments: JSON.stringify(c.args) }))
  const results = calls.map(c => ({ role: 'tool', toolCallId: c.id, content: textBlock(c.raw), ...(c.error ? { isError: true } : {}) }))
  return [{ role: 'assistant', content }, ...results]
}

/** Parse the *projected* representation independently of adapter rows and projector decisions. */
function displayed(call, view) {
  const seen = new Map()
  if (!call || call.error) return seen
  function record(n, text) { if (Number.isInteger(n) && text === call.doc.lines[n - 1]) seen.set(n, text) }
  if (call.tool === 'compress_reading') {
    const passages = JSON.parse(view).passages
    for (const p of passages) {
      if (call.doc.source.slice(p.start, p.end) !== p.text) continue
      let pos = 0
      call.doc.lines.forEach((line, i) => {
        if (pos >= p.start && pos + line.length <= p.end) record(i + 1, line)
        pos += line.length + 1
      })
    }
  } else {
    for (const line of view.split('\n')) {
      if (call.tool === 'grep' && !line.startsWith(call.doc.file + ':')) continue
      const candidate = call.tool === 'grep' ? line.slice(call.doc.file.length + 1) : line
      const m = /^(\d+): ?(.*)$/.exec(candidate)
      if (m) record(Number(m[1]), m[2])
    }
  }
  return seen
}

/** A literal anchor in an earlier assistant batch on this very request is the ground truth. */
export function audit(original, projected, registry, allowCross) {
  const available = new Map(), pending = new Map(), issues = [], markers = []
  let omissions = 0, incorrect = 0
  if (original.length !== projected.length) throw Error('projector changed the message count')
  for (let i = 0; i < original.length; i++) {
    const message = original[i], out = projected[i]
    if (message.role !== out.role || message.toolCallId !== out.toolCallId) throw Error('projector changed the message sequence')
    if (message.role === 'assistant') {
      for (const [id, evidence] of pending) available.set(id, evidence)
      pending.clear()
    }
    const call = registry.get(message.toolCallId)
    if (!call) continue
    const before = displayed(call, toolText(message)), after = displayed(call, toolText(out))
    const justified = new Set()
    for (const row of toolText(out).split('\n')) {
      if (!row.startsWith('[DTR seen ')) continue
      markers.push(row)
      const match = /^\[DTR seen ("(?:\\.|[^"])*") L(\d+)-(\d+) @("(?:\\.|[^"])*")\]$/.exec(row)
      let valid = false
      if (match && call.tool === 'read' && !call.force && call.verified) {
        const source = available.get(JSON.parse(match[4]))
        const start = Number(match[2]), end = Number(match[3])
        if (JSON.parse(match[1]) === basename(call.doc.file) && start >= 1 && start <= end &&
            end <= call.doc.lines.length && source?.call.verified && source.call.doc.file === call.doc.file &&
            source.call.doc.version === call.doc.version && (allowCross || source.call.tool === 'read')) {
          const span = interval(start, end)
          valid = span.every(n => before.has(n) && !after.has(n) && source.visible.get(n) === before.get(n))
          if (valid) for (const n of span) justified.add(n)
        }
      }
      if (!valid) issues.push({ callId: call.id, marker: row, reason: 'invalid reference' })
    }
    for (const n of before.keys()) {
      if (after.has(n)) continue
      omissions++
      if (!justified.has(n)) {
        incorrect++
        issues.push({ callId: call.id, line: n, reason: 'no exact prior visible cited anchor' })
      }
    }
    pending.set(call.id, { call, visible: after })
  }
  return { omissions, incorrect, issues, markers }
}

const startingMessage = {
  role: 'user', content: textBlock('Inspect the validation source and report the requested checks with exact file positions.'),
}

// A small reproducible mock profile. Each arm sees the same three task tools;
// only enabled dedupe profiles advertise the additional, actual force-tool definition.
const commonSchemas = [
  ['read', 'Read the specified file window.', { file_path: 'string', offset: 'integer', limit: 'integer' }],
  ['grep', 'Find source lines matching a pattern.', { path: 'string', pattern: 'string' }],
  ['compress_reading', 'Select verbatim evidence for a reading question.', { document_id: 'string', question: 'string' }],
].map(([name, description, fields]) => ({
  name, description,
  parameters: {
    type: 'object', properties: Object.fromEntries(Object.entries(fields).map(([field, type]) => [field, { type }])),
    required: Object.keys(fields), additionalProperties: false,
  },
}))

function controlExchange(read) {
  const args = { file_path: read.doc.file, start: read.args.offset, end: read.args.offset + read.args.limit - 1 }
  return {
    id: read.id + '-arm', tool: 'force_evidence_read', args,
    raw: formatForceReceipt(args), error: false,
  }
}

export async function replayCase(test, arm, count) {
  const [mode, scope] = arms[arm]
  let history = [startingMessage], lastProjected = []
  const registry = new Map(), requests = []
  const tools = mode === 'off' ? commonSchemas : [...commonSchemas, FORCE_SCHEMA]
  const metrics = {
    workflows: 1, requestCount: 0, serializedRequestTokens: 0, serializedMessageTokens: 0, toolTextTokens: 0, markerTokens: 0,
    omittedLines: 0, incorrectOmissions: 0, invalidReferences: 0, forcedReads: 0, forceControlCalls: 0,
    forcedBodyTokensAtDelivery: 0, extraRecoveryReads: 0,
  }

  async function capture(label, delivered = []) {
    const before = JSON.stringify(history)
    const lookup = message => registry.get(message.toolCallId)?.meta
    const { messages, decisions } = await projectEvidence(history, lookup, { mode, scope, count })
    if (JSON.stringify(history) !== before) throw Error('projection mutated the stored history')
    const surface = JSON.stringify(messages)
    if (mode === 'off' && surface !== before) throw Error('off mode changed a message')
    const audited = audit(history, messages, registry, scope === 'cross')
    const [messageTokens, requestTokens] = await count.many([surface, JSON.stringify({ messages, tools })])
    const texts = messages.filter(m => m.role === 'tool').map(toolText)
    const sum = values => values.reduce((a, b) => a + b, 0)
    const toolTokens = sum(await count.many(texts))
    const markerTokens = sum(await count.many(audited.markers))
    let forceTokens = 0
    for (const call of delivered.filter(call => call.force)) {
      const message = messages.find(m => m.toolCallId === call.id)
      if (toolText(message) !== call.raw) throw Error('forced read was altered')
      forceTokens += await count(toolText(message))
      metrics.forcedReads++
    }
    metrics.requestCount++
    metrics.serializedRequestTokens += requestTokens
    metrics.serializedMessageTokens += messageTokens
    metrics.toolTextTokens += toolTokens
    metrics.markerTokens += markerTokens
    metrics.omittedLines += audited.omissions
    metrics.incorrectOmissions += audited.incorrect
    metrics.invalidReferences += audited.issues.filter(i => i.reason !== 'no exact prior visible cited anchor').length
    metrics.forcedBodyTokensAtDelivery += forceTokens
    const renderedChanges = messages.flatMap((message, i) => {
      if (message.role !== 'tool' || toolText(message) === toolText(history[i])) return []
      return [{ id: message.toolCallId, view: toolText(message) }]
    })
    requests.push({
      label, serializedRequestTokens: requestTokens, serializedMessageTokens: messageTokens, toolTextTokens: toolTokens,
      markerTokens, forcedDeliveryTokens: forceTokens, omittedLines: audited.omissions, incorrectOmissions: audited.incorrect,
      auditIssues: audited.issues, decisions, visibleCalls: messages.filter(m => m.role === 'tool').map(m => m.toolCallId), renderedChanges,
    })
    lastProjected = messages
  }

  async function runStep(calls) {
    for (const call of calls) {
      if (registry.has(call.id)) throw Error(`duplicate call ${call.id}`)
      registry.set(call.id, call)
    }
    if (mode === 'on') {
      for (const call of calls.filter(call => call.force)) {
        history = [...history, ...messagesFor([controlExchange(call)])]
        metrics.forceControlCalls++
        await capture(`arm-${call.id}`)
      }
    }
    history = [...history, ...messagesFor(calls)]
    await capture(calls.map(call => call.id).join('+'), calls)
  }

  await capture('initial')
  for (const event of test.steps) {
    if (event.calls) {
      await runStep(event.calls)
    } else if (event.reset) {
      history = [{ role: 'user', content: textBlock(`Continue the inspection after ${event.reset}; consult current evidence.`) }]
    } else if (event.prune) {
      history = history.flatMap(message => {
        if (message.role === 'tool' && event.prune.includes(message.toolCallId)) return []
        if (message.role !== 'assistant') return [message]
        const content = message.content.filter(block => !event.prune.includes(block.id))
        return content.length ? [{ ...message, content }] : []
      })
      history.unshift({ role: 'user', content: textBlock('Earlier findings summarized; verify any missing source lines.') })
    } else if (event.recoverIfHidden) {
      const call = registry.get(event.recoverIfHidden)
      const visible = lastProjected.find(message => message.toolCallId === call.id)
      if (!displayed(call, toolText(visible)).has(event.line)) {
        metrics.extraRecoveryReads++
        await runStep([event.call])
      }
    } else throw Error('unknown trace event')
  }
  return { id: test.id, arm, metrics, requests }
}

export async function evaluate(cases, count) {
  const results = [], totals = {}
  for (const arm of Object.keys(arms)) {
    const values = {}
    for (const test of cases) {
      const row = await replayCase(test, arm, count)
      results.push(row)
      for (const [key, n] of Object.entries(row.metrics)) values[key] = (values[key] ?? 0) + n
    }
    totals[arm] = values
  }
  const base = totals.baseline
  for (const values of Object.values(totals)) {
    values.netSerializedRequestTokensSaved = base.serializedRequestTokens - values.serializedRequestTokens
    values.netSerializedMessageTokensSaved = base.serializedMessageTokens - values.serializedMessageTokens
    values.netToolTextTokensSaved = base.toolTextTokens - values.toolTextTokens
    values.requestTokenReduction = base.serializedRequestTokens ? values.netSerializedRequestTokensSaved / base.serializedRequestTokens : null
    values.messageTokenReduction = base.serializedMessageTokens ? values.netSerializedMessageTokensSaved / base.serializedMessageTokens : null
  }
  const summary = {
    corpus: 'controlled synthetic session replay', workflowCount: cases.length, tokenizer: 'bundled Qwen tokenizer', billsRealModel: false,
    netMeasurement: 'Sum of exact tokenizer counts on JSON.stringify({messages,tools}) at each simulated model request. The controlled profile has three common schemas; enabled arms advertise the actual force tool schema. Includes repeated history, control exchanges, references and conditional full rereads. Message-only and tool-body counts are also reported. No provider-specific chat template, system prompt, billing, cache discount or model completions.',
    costAttribution: 'Marker tokens and forced delivery tokens are diagnostics already included in request totals. Omission counts are line occurrences per request. Conditional recovery simulates a fixed consumer policy when line 15 is hidden; no model behavior is inferred.',
    totals,
    crossToolAdditionalRequestTokensSavedVsReadOnly: totals.read_only.serializedRequestTokens - totals.cross_tool.serializedRequestTokens,
    crossToolAdditionalMessageTokensSavedVsReadOnly: totals.read_only.serializedMessageTokens - totals.cross_tool.serializedMessageTokens,
  }
  return { results, summary }
}

async function main(argv) {
  let python = process.env.DTR_TEST_PYTHON || 'python3', output
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--output-dir' && argv[i + 1]) output = argv[++i]
    else if (argv[i] === '--python' && argv[i + 1]) python = argv[++i]
    else throw Error('usage: node benchmarks/evidence-replay.mjs [--python PYTHON] [--output-dir NEW_DIR]')
  }
  const { count, close } = openCounter(python)
  try {
    const { results, summary } = await evaluate(fixtures(), count)
    if (output) {
      output = resolve(output)
      await mkdir(dirname(output), { recursive: true })
      await mkdir(output)
      await writeFile(resolve(output, 'summary.json'), JSON.stringify(summary, null, 2) + '\n')
      await writeFile(resolve(output, 'traces.jsonl'), results.map(r => JSON.stringify(r)).join('\n') + '\n')
    }
    console.log(JSON.stringify(summary, null, 2))
    if (Object.values(summary.totals).some(s => s.incorrectOmissions || s.invalidReferences)) process.exitCode = 1
  } finally { close() }
}
if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  main(process.argv.slice(2)).catch(error => { console.error(error); process.exitCode = 1 })
}
