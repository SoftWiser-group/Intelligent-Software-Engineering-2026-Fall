import assert from 'node:assert/strict'
import test from 'node:test'
import { indexV2, literalHits, searchText } from '../retrieval-v2.mjs'

test('search locates literal punctuation and preserves original Unicode offsets', () => {
  assert.deepEqual(literalHits('İ-abc\nFIXME(security): x', 'FIXME(security)'), [{ offset: 6, length: 15 }])
  assert.match(searchText('İ-abc\nFIXME(security): x', { query: 'FIXME(security)' }), /line 2, character 6/)
})

test('search distinguishes complete scan from bounded returned hits and supports latest match', () => {
  const text = 'completed first\nnoise\ncompleted final'
  const result = searchText(text, { query: 'completed', maxMatches: 1, contextChars: 0, order: 'last' })
  assert.match(result, /2 total matches; showing 1 \(last\)/)
  assert.match(result, /line 3/)
  assert.doesNotMatch(result, /All matching occurrences/)
  assert.match(searchText(text, { query: 'not-here' }), /0 total matches/)
})

test('oversized return requests are capped without retry errors; invalid inputs still fail', () => {
  const result = searchText('ok\n'.repeat(100), { query: 'ok', maxMatches: 50, contextChars: 1000 })
  assert.match(result, /maxMatches capped at 12/)
  assert.match(result, /contextChars capped at 500/)
  assert.equal((result.match(/match at line/g) ?? []).length, 12)
  assert.throws(() => searchText('text', { query: '' }), /query/)
  assert.throws(() => searchText('text', { query: 't', maxMatches: -1 }), /maxMatches/)
})

test('index reports success-marker locations without revealing stage identity or duration', () => {
  const result = indexV2('noise\nphase private-name completed in 19.05s\nERROR failed')
  assert.match(result, /success: 1 occurrences/)
  assert.doesNotMatch(result, /private-name|19\.05/)
})
