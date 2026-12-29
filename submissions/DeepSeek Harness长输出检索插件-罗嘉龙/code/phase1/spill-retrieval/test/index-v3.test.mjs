import assert from 'node:assert/strict'
import test from 'node:test'
import { indexV3, indexV3Limits } from '../index-v3.mjs'

function entries(index) {
  return JSON.parse(index.match(/index: (\[.*?\])\./)[1])
}

test('every suggested query exists literally; category aliases are not invented', () => {
  const text = 'phase private-name completed in 19.05s\nquiet'
  const index = indexV3(text)
  for (const e of entries(index)) assert.ok(text.toLowerCase().includes(e.query.toLowerCase()))
  assert.deepEqual(entries(index).map(e => e.query), ['completed'])
  assert.doesNotMatch(index, /private-name|19\.05s|success/)
})

test('last-occurrence window points to evidence without including it in the notice', () => {
  const text = 'finished early\n' + 'routine\n'.repeat(100) + 'phase confidential finished in 17.21s\n'
  const index = indexV3(text)
  const e = entries(index).find(e => e.query === 'finished')
  assert.equal(e.matches, 2)
  assert.equal(e.readOffset, text.lastIndexOf('finished')-180)
  assert.match(text.slice(e.readOffset, e.readOffset+600), /confidential finished in 17\.21s/)
  assert.doesNotMatch(index, /confidential|17\.21|line /)
})

test('dense terms and non-markers fall back without index overhead', () => {
  assert.equal(indexV3('"stage":'.repeat(100)), '')
  assert.equal(indexV3('worker looks normal; bookkeeping'), '')
  assert.equal(indexV3('ERROR\n'.repeat(100)), '')
})

test('sparse index is bounded, handles CRLF, and does not expose unrelated text', () => {
  const text = 'secret-id\r\n' + 'AssertionError Traceback FAIL ERROR FATAL FIXME TODO completed finished passed succeeded success ok\r\n'
  const result = indexV3(text)
  assert.ok(result.length <= indexV3Limits.maxChars)
  assert.ok(entries(result).length <= indexV3Limits.maxEntries)
  assert.doesNotMatch(result, /secret-id/)
})
