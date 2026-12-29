import assert from 'node:assert/strict'
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'
import { importSubprocessSpill, readSpill, saveSpill, searchSpill } from '../core.mjs'

async function fixture(t) {
  const workspace = await mkdtemp(join(tmpdir(), 'dsh-spill-test-'))
  t.after(() => rm(workspace, { recursive: true, force: true }))
  return { workspace, sessionId: 'session-test-a' }
}

test('spill stores full text and emits a coarse index without copying marker contents', async (t) => {
  const context = await fixture(t)
  const text = `${'routine output\n'.repeat(90)}ERROR E-42: hidden marker\n${'routine output\n'.repeat(30)}`
  const saved = await saveSpill({ ...context, content: text })
  assert.equal(saved.bytes, Buffer.byteLength(text))
  assert.match(saved.indexMap, /error x1/)
  assert.doesNotMatch(saved.indexMap, /E-42|hidden marker/)
  assert.match(await readSpill({ ...context, reference: saved.reference, offset: text.indexOf('ERROR'), limit: 18 }), /^ERROR E-42: hidden/)
})

test('literal search works for multiline text and one-line JSON', async (t) => {
  const context = await fixture(t)
  const lines = `noise\n${'quiet\n'.repeat(20)}FIXME(security): rotate token\nend`
  const savedLines = await saveSpill({ ...context, content: lines })
  const hit = await searchSpill({ ...context, reference: savedLines.reference, query: 'FIXME(security)' })
  assert.match(hit, /match at character/)
  assert.match(hit, /rotate token/)

  const json = JSON.stringify(Array.from({ length: 500 }, (_, i) => ({ stage: i === 350 ? 'deploy' : 'build', id: `r-${i}` })))
  const savedJson = await saveSpill({ ...context, content: json })
  const deploy = await searchSpill({ ...context, reference: savedJson.reference, query: '"stage":"deploy"' })
  assert.match(deploy, /"id":"r-350"/)
})

test('a spill reference cannot cross session boundaries or escape by path input', async (t) => {
  const context = await fixture(t)
  const saved = await saveSpill({ ...context, content: 'private result' })
  await assert.rejects(readSpill({ ...context, sessionId: 'session-test-b', reference: saved.reference }))
  await assert.rejects(readSpill({ ...context, reference: '../answers.md' }), /invalid spill reference/)
})

test('retrieval limits and offsets are validated', async (t) => {
  const context = await fixture(t)
  const saved = await saveSpill({ ...context, content: 'short output' })
  await assert.rejects(readSpill({ ...context, reference: saved.reference, offset: -1 }), /offset/)
  await assert.rejects(readSpill({ ...context, reference: saved.reference, limit: 5001 }), /limit/)
  await assert.rejects(searchSpill({ ...context, reference: saved.reference, query: '' }), /query/)
})

test('only recognized DSH subprocess spills are imported', async (t) => {
  const context = await fixture(t)
  const tempRoot = await mkdtemp(join(tmpdir(), 'dsh-subprocess-test-'))
  t.after(() => rm(tempRoot, { recursive: true, force: true }))
  const spillDir = join(tempRoot, 'dsh-subprocess-a1b2c3')
  await mkdir(spillDir)
  const sourcePath = join(spillDir, 'dsh-subprocess-1234-1-abcdef123456-stdout.log')
  await writeFile(sourcePath, 'begin\nCHECKSUM: hidden-42\nend', 'utf8')
  const saved = await importSubprocessSpill({ ...context, sourcePath, tempRoot })
  assert.match(await searchSpill({ ...context, reference: saved.reference, query: 'CHECKSUM' }), /hidden-42/)
  await assert.rejects(importSubprocessSpill({ ...context, sourcePath: context.workspace, tempRoot }), /escaped|recognized/)
})
