import assert from 'node:assert/strict'
import { mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'
import { saveSpill } from '../core.mjs'
import { indexV2, literalHits, readSpillV2, searchSpillV2, searchText } from '../retrieval-v2.mjs'

async function fixture(t) {
  const workspace = await mkdtemp(join(tmpdir(), 'dsh-uri-test-'))
  t.after(() => rm(workspace, { recursive: true, force: true }))
  return { workspace, sessionId: 'session-uri-owner' }
}

test('both tools return identical results for a full issued URI and its bare ID', async t => {
  const owner = await fixture(t)
  const saved = await saveSpill({ ...owner, content: 'begin\nERROR E-42: failed build\nend' })
  const bare = { ...owner, reference: saved.reference }
  const uri = { ...owner, reference: `dsh-spill://${saved.reference}` }
  const search = await searchSpillV2({ ...uri, query: 'ERROR', contextChars: 50 })
  assert.equal(search, await searchSpillV2({ ...bare, query: 'ERROR', contextChars: 50 }))
  assert.match(search, /ERROR E-42: failed build/)
  const read = await readSpillV2({ ...uri, offset: 6, limit: 25 })
  assert.equal(read, await readSpillV2({ ...bare, offset: 6, limit: 25 }))
  assert.match(read, /ERROR E-42/)
})

test('URI tolerance preserves session/workspace ownership and rejects malformed locators', async t => {
  const owner = await fixture(t)
  const otherWorkspace = await fixture(t)
  const saved = await saveSpill({ ...owner, content: 'private result' })
  await saveSpill({ ...owner, sessionId: 'other-session', content: 'other session result' })
  await saveSpill({ ...otherWorkspace, content: 'other workspace result' })
  const reference = `dsh-spill://${saved.reference}`
  for (const retrieve of [readSpillV2, searchSpillV2]) {
    await assert.rejects(retrieve({ ...owner, sessionId: 'other-session', reference, query: 'private' }))
    await assert.rejects(retrieve({ ...otherWorkspace, reference, query: 'private' }))
    await assert.rejects(retrieve({ ...owner, reference: `dsh-spill://${'0'.repeat(32)}`, query: 'private' }))
    for (const invalid of [reference + '/extra', reference + '?x=1', reference + '#fragment',
      reference + '/../answers', 'file://' + saved.reference, 'dsh-spill://' + reference,
      'dsh-spill://%2e%2e/answers', '../answers', null, {}]) {
      await assert.rejects(retrieve({ ...owner, reference: invalid, query: 'private' }), /invalid spill reference/)
    }
  }
})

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
