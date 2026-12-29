import assert from 'node:assert/strict'
import { EventEmitter } from 'node:events'
import test from 'node:test'
import { createDesktopPet } from '../../dsh-plugin/pet/desktop.mjs'
import { registerDesktopPet } from '../../dsh-plugin/pet/register.mjs'

const options = { electronPath: process.execPath }
const reading = { sessionId: 'private-session', callId: 'private-call', kind: 'reading', status: 'selected',
  passageCount: 3, inputTokens: 5000, outputTokens: 3200 }
const output = { ...reading, kind: 'output', status: 'compressed', inputTokens: 3072, outputTokens: 992 }
const evidence = { ...reading, kind: 'evidence', status: 'folded', foldedLines: 17 }

function setup({ delayed = false } = {}) {
  const messages = [], pending = [], warnings = []
  const helper = Object.assign(new EventEmitter(), {
    connected: true, channel: { unref() {} }, unref() {},
    send(message, cb) {
      messages.push(message)
      if (delayed) pending.push(cb)
      else cb?.()
    },
    kill() { this.connected = false; this.emit('close') },
  })
  const pet = createDesktopPet(options, {
    spawnImpl(executable, args, opts) {
      assert.equal(executable, process.execPath)
      assert.match(args[0], /[/\\]window[/\\]main\.cjs$/)
      assert.deepEqual(opts.stdio, ['ignore', 'ignore', 'ignore', 'ipc'])
      assert.equal(opts.shell, false)
      assert.ok(['DEEPSEEK_API_KEY', 'NODE_OPTIONS', 'ELECTRON_RUN_AS_NODE'].every(key => !(key in opts.env)))
      return helper
    },
    onError: code => warnings.push(code),
  })
  return { pet, helper, messages, pending, warnings, ready: () => helper.emit('message', { type: 'ready' }) }
}

test('starts immediately and serves zero, latest and cumulative receipts without exposing tool contents', () => {
  const { pet, messages, ready, helper, warnings } = setup()
  assert.deepEqual(messages, [])
  ready()
  assert.deepEqual(messages[0], { type: 'snapshot',
    stats: { counts: { reading: 0, output: 0, evidence: 0, fallback: 0 },
      measuredReadings: 0, readingInputTokens: 0, readingOutputTokens: 0,
      toolInputTokens: 0, toolOutputTokens: 0, foldedLines: 0, last: null }, notice: null,
    wallet: { netSaved: 0, percent: 5, limit: 0, spent: 0, reserved: 0, unsettled: 0,
      available: 0, busy: false, aiEnabled: false, aiAvailable: false, webAvailable: false,
      mode: 'local', searches: 0, cacheHits: 0, lastSource: null } })
  for (const event of [reading, output, evidence]) {
    pet.publish({ ...event, path: 'private-path', text: 'private-text' })
    pet.publish(event)
  }
  pet.publish({ ...output, callId: 'second', status: 'reference' })
  pet.publish({ ...output, callId: 'third', status: 'fallback', inputTokens: null, outputTokens: null })
  const final = messages.at(-1)
  assert.deepEqual(final.stats, { counts: { reading: 1, output: 2, evidence: 1, fallback: 1 },
    measuredReadings: 1, readingInputTokens: 5000, readingOutputTokens: 3200,
    toolInputTokens: 6144, toolOutputTokens: 1984, foldedLines: 17, last: final.notice })
  assert.equal(final.notice.kind, 'fallback')
  assert.match(messages[1].notice.text, /3 段/)
  assert.match(messages[1].notice.text, /节省\s*1,?800 token/)
  assert.match(messages[2].notice.text, /3072 → 992 token/)
  assert.match(messages[3].notice.text, /17 行/)
  assert.match(messages[4].notice.text, /原文引用/)
  assert.doesNotMatch(JSON.stringify(messages), /private|sessionId|callId/)
  pet.dispose()
  assert.deepEqual(messages.at(-1), { type: 'close' })
  helper.kill()
  pet.publish(reading)
  assert.deepEqual(warnings, [])
})

test('only valid results count; reused provider call IDs in different turns or sessions are distinct', () => {
  const { pet, messages, ready, helper } = setup()
  const first = Symbol('tool-execution'), next = Symbol('tool-execution')
  for (const event of [
    { ...reading, sessionId: '' }, { ...reading, callId: '' }, { ...reading, passageCount: NaN },
    { ...output, outputTokens: null }, { ...output, outputTokens: 3999 },
    { ...output, status: 'unchanged' }, { ...evidence, foldedLines: 0 }, { ...evidence, status: 'shadow' },
  ]) pet.publish(event)
  ready()
  assert.equal(messages.at(-1).stats.last, null)
  for (const token of [first, first, next, next]) pet.publish({ ...reading, executionToken: token })
  pet.publish({ ...reading, sessionId: 'another' })
  pet.publish({ ...reading, sessionId: 'another' })
  assert.equal(messages.length, 4)
  assert.equal(messages.at(-1).stats.counts.reading, 3)
  assert.equal(messages.at(-1).stats.measuredReadings, 3)
  assert.equal(messages.at(-1).stats.readingInputTokens, 15000)
  pet.dispose()
  helper.kill()
})

test('reading counts net growth and ties, and excludes incomplete token pairs from sums', () => {
  const { pet, messages, ready, helper } = setup()
  ready()
  const samples = [
    [0, 18, /增加\s*18 token/],
    [20, 20, /持平/],
    [null, 50, /用量未知/],
    [50, undefined, /用量未知/],
    [-1, 80, /用量未知/],
    [13, 2.5, /用量未知/],
  ]
  for (const [i, [inputTokens, outputTokens, description]] of samples.entries()) {
    pet.publish({ ...reading, callId: 'r' + i, inputTokens, outputTokens })
    const result = messages.at(-1)
    assert.match(result.notice.text, /3 段/)
    assert.match(result.notice.text, description)
    assert.deepEqual(result.stats.last, { kind: result.notice.kind, text: result.notice.text })
  }
  const stats = messages.at(-1).stats
  assert.equal(stats.counts.reading, samples.length)
  assert.equal(stats.measuredReadings, 2)
  assert.equal(stats.readingInputTokens, 20)
  assert.equal(stats.readingOutputTokens, 38)
  assert.equal(stats.toolInputTokens, 0)
  assert.equal(stats.toolOutputTokens, 0)
  pet.dispose()
  helper.kill()
})

test('slow startup and bursty writes coalesce UI work while preserving every distinct receipt', () => {
  const { pet, messages, pending, ready, helper } = setup({ delayed: true })
  pet.publish(reading)
  pet.publish(evidence)
  ready()
  assert.equal(messages.length, 1)
  assert.equal(messages[0].notice.kind, 'evidence')
  assert.equal(messages[0].stats.counts.reading, 1)
  for (let i = 0; i < 100; i++) pet.publish({ ...output, callId: 'o' + i })
  assert.equal(messages.length, 1, 'at most one in-flight snapshot')
  pending.shift()()
  assert.equal(messages.length, 2)
  assert.equal(messages[1].stats.counts.output, 100)
  assert.equal(messages[1].stats.toolInputTokens, 307200)
  pending.shift()()
  pet.dispose()
  helper.kill()
})

test('child startup, IPC and cleanup failures are isolated from compression', () => {
  assert.throws(() => createDesktopPet({ electronPath: 'electron' }), /absolute/)
  const { pet, helper, warnings, ready, pending } = setup({ delayed: true })
  ready()
  pending.shift()(new Error('private system details'))
  assert.deepEqual(warnings, ['ipc-send-failed'])
  pet.dispose()
  helper.kill()
  const dead = setup()
  dead.helper.emit('error', Object.assign(new Error('private path'), { code: 'ENOENT' }))
  dead.helper.emit('close')
  dead.pet.publish(output)
  dead.pet.dispose()
  assert.deepEqual(dead.warnings, ['electron-not-found'])
  assert.deepEqual(dead.messages, [])
})

test('disabled profile creates no helper; a retired HTTP config is explicitly skipped', () => {
  const warnings = []
  const ctx = { logger: { warn: message => warnings.push(message) } }
  assert.equal(registerDesktopPet(ctx, {}), undefined)
  assert.deepEqual(warnings, [])
  assert.equal(registerDesktopPet(ctx, { enabled: true, endpoint: 'http://localhost:9999' }), undefined)
  assert.equal(warnings.length, 1)
  assert.match(warnings[0], /remove it to enable the local desktop window/)
})
