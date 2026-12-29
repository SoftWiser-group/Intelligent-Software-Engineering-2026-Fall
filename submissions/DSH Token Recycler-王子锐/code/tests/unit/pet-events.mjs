import assert from 'node:assert/strict'
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'
import { registerRequestProjection } from '../../dsh-plugin/evidence/request.mjs'
import { registerReading } from '../../dsh-plugin/integration/reading-tool.mjs'
import { registerOutput } from '../../dsh-plugin/integration/tool-output.mjs'

const signal = new AbortController().signal
const exec = { agent: { session: { id: 's' } }, name: 'bash', callId: 'c', token: Symbol('execution'), signal }
const block = text => [{ type: 'text', text }]
const logger = { info() {}, warn() {} }

test('reading reports only confirmed counts; observer failures leave the original packet intact', async t => {
  const dir = await mkdtemp(join(tmpdir(), 'dtr-pet-reading-'))
  t.after(() => rm(dir, { recursive: true, force: true }))
  const doc = join(dir, 'private-name.txt')
  await writeFile(doc, 'private evidence')
  const text = JSON.stringify({ passages: [{ start: 0, end: 7, text: 'private' }] })
  const compress = async () => ({ text, receipt: { input_tokens: 3, evidence_tokens: 17 } })
  const ctx = { tools: { register: tool => tool } }
  const events = []
  const tool = registerReading(ctx, { documents: { secret: doc } }, compress, undefined, event => {
    events.push(event)
    throw new Error('pet unavailable')
  })
  const args = { document_id: 'secret', question: 'private question' }
  assert.equal(await tool.execute(args, exec), text)
  assert.deepEqual(events, [{ sessionId: 's', callId: 'c', kind: 'reading', status: 'selected',
    passageCount: 1, inputTokens: 3, outputTokens: 17, executionToken: exec.token }])
  await assert.rejects(tool.execute({ ...args, document_id: 'unknown' }, exec), /Unknown/)
  await tool.execute(args, { ...exec, parent: Symbol() })
  assert.equal(events.length, 1)
})

test('output reports rendered outcomes, separates fallbacks from small outputs, and never sends tool text', async () => {
  const events = [], accept = { kind: 'accept' }
  const raw = { content: block('sensitive text') }
  const base = { changed: true, input_tokens: 200, output_tokens: 18, source_id: 'a'.repeat(64) }
  let hook, receipt
  registerOutput({ logger, on: (_name, fn) => { hook = fn } }, { tools: ['bash'], budget: 64 }, async () => {
    if (!receipt) throw new Error('service unavailable')
    return { text: 'rendered', receipt }
  }, undefined, event => { events.push(event); return Promise.reject(new Error('pet offline')) })
  for (const [status, overrides, changed] of [
    ['compressed', { reason: 'compressed' }, true],
    ['reference', { reason: 'reference_budget' }, true],
    ['unchanged', { changed: false, input_tokens: 18 }, false],
    ['fallback', { changed: false, over_budget: true, output_tokens: 200 }, false],
    ['fallback', null, false],
  ]) {
    receipt = overrides ? { ...base, ...overrides } : null
    const result = await hook(exec, raw, () => accept)
    assert.deepEqual(result, changed ? { ...accept, content: block('rendered') } : accept)
    assert.deepEqual(events.at(-1), { sessionId: 's', callId: 'c', kind: 'output', status,
      inputTokens: receipt?.input_tokens ?? null, outputTokens: receipt?.output_tokens ?? null, executionToken: exec.token })
  }
  await hook({ ...exec, signal: AbortSignal.abort() }, raw, () => accept)
  await hook(exec, { ...raw, isError: true }, () => accept)
  assert.equal(events.length, 5)
})

// A minimal DSH session surface with its replayable range-replacement API.
// Exercise the final provider guard, independently of the evidence ranking rules.
function streamFixture() {
  const events = [], hooks = new Map(), delivered = []
  const session = {
    id: 's', surface: { nodes: [], contentGeneration: 0 }, get seq() { return events.length },
    eventAt: seq => events[seq], deriveEventMessage: e => e.data.message,
    append(ops) {
      return ops.map(([type, data, meta]) => {
        const e = { type, data, seq: events.length, ...meta }
        events.push(e)
        const nodes = this.surface.nodes
        if (meta.surfaceOp?.op === 'replace') nodes[nodes.indexOf(meta.surfaceOp.startSeq)] = e.seq
        else nodes.push(e.seq)
        this.surface.contentGeneration++
        return e
      })
    },
  }
  const add = (type, message) => session.append([[type, { message }, { surfaceOp: 'append' }]])
  add('assistant/message', { id: 'a1', role: 'assistant', content: [{ type: 'tool-call', id: 'g', name: 'grep' }] })
  add('tool/result', { id: 't1', role: 'tool', toolCallId: 'g', content: block('full source') })
  add('assistant/message', { id: 'a2', role: 'assistant', content: [{ type: 'tool-call', id: 'r', name: 'read' }] })
  add('tool/result', { id: 't2', role: 'tool', toolCallId: 'r', content: block('original read') })
  const ctx = { on: (name, fn) => hooks.set(name, fn), get: () => new Map([['s', session]]), logger }
  registerRequestProjection(ctx, async (_id, messages, { deliveries }) => {
    deliveries.set('r', () => delivered.push('r'))
    return messages.map(m => m.id === 't2' ? { ...m, content: block('<path>doc</path>\n[DTR seen "doc" L1-2 @"g"]') } : m)
  }, { observe: true })
  const prepare = async () => {
    await hooks.get('agent/request')({ agent: { session }, signal }, () => ({}))
    return session.surface.nodes.map(n => session.eventAt(n).data.message)
  }
  const stream = (messages, chunks, purpose) => hooks.get('llm/stream')({ sessionId: 's', messages, purpose },
    () => (async function* () { yield* chunks })())
  return { prepare, stream, delivered, session, hooks }
}

test('resuming a pre-rename session restores its referenced read from the recorded original', () => {
  const { session, hooks } = streamFixture()
  const original = session.eventAt(3).data.message
  const folded = { ...original, content: block('<path>doc</path>\n[RCC seen "doc" L1-2 @"g"]') }
  session.append([['tool/result', { message: folded }, {
    surfaceOp: { op: 'replace', startSeq: 3, endSeq: 3 }, sourceEventSeqs: [3, 2],
  }]])
  hooks.get('agent/pre-step')({ agent: { session } }, () => {})
  const restored = session.eventAt(session.surface.nodes.at(-1)).data.message
  assert.deepEqual(restored.content, original.content)
})

test('a duplicate-read notification requires a matching primary dispatch and an adapter acknowledgement', async () => {
  const { prepare, stream, delivered } = streamFixture()
  const success = [{ type: 'block-start', index: 0, blockType: 'text' }, { type: 'finish', reason: { kind: 'stop' } }]
  let messages = await prepare()
  for await (const _ of stream(messages, success, 'compaction')) { /* auxiliary */ }
  assert.deepEqual(delivered, [])
  const stale = []
  for await (const chunk of stream(messages.filter(m => m.id !== 't1'), success)) stale.push(chunk)
  assert.equal(stale[0].reason.failure.code, 'DTR_EVIDENCE_SURFACE_CHANGED')
  assert.deepEqual(delivered, [])
  for (const kind of ['aborted', 'error']) {
    messages = await prepare()
    for await (const _ of stream(messages, [{ type: 'finish', reason: { kind } }])) { /* failed attempt */ }
    assert.deepEqual(delivered, [])
  }
  messages = await prepare()
  const actual = []
  for await (const chunk of stream(messages, success)) actual.push(chunk)
  assert.deepEqual(actual, success)
  assert.deepEqual(delivered, ['r'])
  for await (const _ of stream(messages, success)) { /* replay of the completed dispatch */ }
  assert.deepEqual(delivered, ['r'])
})
