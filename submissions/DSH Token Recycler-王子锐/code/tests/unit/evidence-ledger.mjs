import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import test from 'node:test'
import { evidenceLookup, registerEvidence } from '../../dsh-plugin/evidence/ledger.mjs'
import { formatForceReceipt } from '../../dsh-plugin/evidence/force-read.mjs'

function setup(mode) {
  const hooks = new Map(), tools = new Map()
  const ctx = { on: (name, f) => hooks.set(name, f), tools: { register: t => tools.set(t.name, t) } }
  const { isForced } = registerEvidence(ctx, { mode }, {}, 'unused')
  return { hooks, tools, isForced }
}
const block = text => [{ type: 'text', text }]
const session = id => ({ id, visible: [], deriveMessages() { return this.visible } })
const interval = { file_path: 'src/main.js', start: 2, end: 8 }
const readArgs = { file_path: interval.file_path, offset: 2, limit: 7 }
function exec(session, name, args) {
  return { name, token: Symbol(), signal: new AbortController().signal, agent: { session }, callId: 'c', arguments: args }
}

test('force belongs to one visible successful receipt, range and session; parallel siblings cannot reuse it', () => {
  const { hooks, isForced } = setup('on')
  const a = session('a'), b = session('b')
  const arm = exec(a, 'force_evidence_read', interval)
  const receipt = block(formatForceReceipt(interval))
  hooks.get('tools/result')(arm, { content: receipt })
  const read = (s, args = readArgs) => exec(s, 'read', args)
  assert.equal(isForced(read(a)), false, 'arming message not visible yet')
  const armed = { role: 'tool', toolCallId: arm.callId, content: receipt }
  a.visible = [{ ...armed, isError: true }]
  assert.equal(isForced(read(a)), false)
  a.visible = [{ ...armed, content: block('replaced') }]
  assert.equal(isForced(read(a)), false)
  a.visible = b.visible = [armed]
  assert.equal(isForced(read(b)), false, 'fork sees receipt but has independent ledger')
  assert.equal(isForced(read(a, { ...readArgs, limit: 8 })), false)
  assert.equal(isForced({ ...read(a), parent: Symbol() }), false, 'PTC child')
  const first = read(a)
  assert.equal(isForced(first), true)
  assert.equal(isForced({ ...first }), true, 'same execution observed during both hooks')
  assert.equal(isForced(read(a)), false, 'second execution, same arguments')
})

test('off exposes no arming tool; malformed intervals and error receipts cannot force a read', () => {
  const off = setup('off')
  assert.equal(off.tools.size, 0)
  assert.equal(off.isForced, undefined)
  assert.throws(() => formatForceReceipt({ ...interval, end: 1 }))
  assert.throws(() => formatForceReceipt({ ...interval, start: 1.5 }))
  const { isForced, hooks } = setup('shadow')
  const s = session('a')
  const arm = exec(s, 'force_evidence_read', interval)
  const receipt = block(formatForceReceipt(interval))
  hooks.get('tools/result')(arm, { content: receipt, isError: true })
  s.visible = [{ role: 'tool', toolCallId: arm.callId, content: receipt }]
  assert.equal(isForced(exec(s, 'read', readArgs)), false)
})

test('same call ID and text on restored branches require both settled message IDs, including after eviction', () => {
  const call = { type: 'tool-call', id: 'reused', name: 'read' }
  const assistant = id => ({ role: 'assistant', id, content: [call] })
  const oldTurn = assistant('turn-before-fork'), newTurn = assistant('new-fork-turn')
  const result = id => ({ role: 'tool', id, toolCallId: call.id, content: block('identical rendering') })
  const old = result('old-tool-msg'), fresh = result('new-tool-msg')
  const digest = createHash('sha256').update('identical rendering').digest('hex')
  const entry = (turn, m) => ({ assistantId: turn.id, messageId: m.id, tool: call.name, digest })
  // Exercise a fresh ledger that only remembers the new execution; it has no old ID tombstone.
  const newEntry = entry(newTurn, fresh), calls = new Map([[call.id, newEntry]])
  const match = messages => evidenceLookup(messages, calls)(messages.at(-1))
  assert.equal(match([newTurn, fresh]), newEntry)
  assert.equal(match([oldTurn, old]), undefined)
  assert.equal(match([oldTurn, fresh]), undefined, 'different originating assistant')
  assert.equal(match([newTurn, old]), undefined, 'same assistant can be replayed with a different result')
  assert.equal(match([oldTurn, fresh, newTurn]), undefined)
  assert.equal(match([newTurn, { role: 'user', content: [] }, fresh]), undefined)
  assert.equal(match([{ ...newTurn, content: [call, call] }, fresh]), undefined)
  assert.equal(match([newTurn, { ...fresh, content: block('edited') }]), undefined)
  assert.equal(match([newTurn, { ...fresh, isError: true }]), undefined)
  calls.set(call.id, { ...newEntry, messageId: undefined })
  assert.equal(match([newTurn, fresh]), undefined, 'tools/result alone has not produced a durable message')
})
