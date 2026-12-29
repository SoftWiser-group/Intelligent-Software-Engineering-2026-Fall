import assert from 'node:assert/strict'
import test from 'node:test'
import { posix } from 'node:path'
import { createEvidenceSources, grepFacts, passageFacts, readFacts } from '../../dsh-plugin/evidence/sources.mjs'

const file = '/work/src/data.txt'
const ref = { file, version: '7' }
function nativeRead(rows) {
  return '<path>' + file + '</path>\n<type>file</type>\n<content>\n' + rows.join('\n') +
    '\n\n(End of file - total 12 lines)\n</content>'
}
const rowsOf = facts => facts.map(f => [f.line, f.text])

test('native read admits only unchanged numbered rows of the canonical file in its read envelope', () => {
  const value = { path: file, lines: [
    { number: 1, text: 'alpha' }, { number: 2, text: 'beta' },
    { number: 3, text: 'long... (line truncated to 10 chars)' },
  ] }
  const text = nativeRead(['1: ALPHA', '2: beta', '3: long... (line truncated to 10 chars)', '4: extra'])
  assert.deepEqual(readFacts(file, '7', value, text), [{ ...ref, line: 2, text: 'beta', index: 4 }])
  assert.deepEqual(readFacts(file, '7', value, '2: beta'), [])
  assert.deepEqual(readFacts(file, '7', value, nativeRead(['2: beta', '1: alpha'])), [])
})

test('grep scope, complete text and file identity survive final-format selection', () => {
  const files = new Map([['src/data.txt', ref]])
  const matches = [
    { path: 'src/data.txt', lineNumber: 2, line: '🚉 Beta: here' },
    { path: 'src/data.txt', lineNumber: 3, line: 'C' },
    { path: 'src/other.txt', lineNumber: 2, line: '🚉 Beta: here' },
    { path: 'src/data.txt', lineNumber: 4, line: '(line is not valid UTF-8)' },
  ]
  const grouped = 'Found 4 matches\n\nsrc/other.txt\nLine 2: 🚉 Beta: here\n\nsrc/data.txt\nLine 3: C\nLine 4: (line is not valid UTF-8)'
  assert.deepEqual(rowsOf(grepFacts(files, matches, grouped)), [[3, 'C']])
  const packed = '… 1 lines omitted …\nsrc/data.txt:2:🚉 Beta: here\nsrc/data.txt:3:CCC'
  assert.deepEqual(rowsOf(grepFacts(files, matches, packed)), [[2, '🚉 Beta: here']])
  assert.deepEqual(grepFacts(files, matches, 'Line 2: 🚉 Beta: here'), [])
})

test('4K uses exact Unicode code-point offsets, excludes clipped ends and validates packet text', () => {
  const raw = '🚇prefix\r\nalpha 🚉\r\nbeta 中文\r\nclipped line'
  const chars = Array.from(raw)
  const make = (s,e) => ({ start:s, end:e, text:chars.slice(s,e).join('') })
  const packet = { passages:[make(2, chars.length - 2)] }
  assert.deepEqual(rowsOf(passageFacts(file, '7', raw, JSON.stringify(packet))), [[2,'alpha 🚉'], [3,'beta 中文']])
  packet.passages[0].text = 'changed'
  assert.deepEqual(passageFacts(file, '7', raw, JSON.stringify(packet)), [])
  assert.deepEqual(passageFacts(file, '7', raw, '{"passages":[{"start":0,"end":999,"text":""}]}'), [])
})

function harness(documents = { doc:file }) {
  const hooks = new Map()
  const sent = []
  const session = { id: 'test' }
  let version = 'before'
  const service = {
    async resolve(path, { cwd }) {
      sent.push(path)
      let absolute = posix.resolve(cwd ?? '/work', path)
      if (absolute === '/work/src/link.txt') absolute = file
      return { targetKey:absolute, displayPath:absolute }
    },
    async stat(t) {
      if (t.targetKey === file) return { type:'file', version }
      if (t.targetKey === '/work') return { type:'directory' }
    },
    processPath: t => t.targetKey, processPathFromHostPath: p => p,
    contains: (root, child) => child.targetKey.startsWith(root.targetKey+'/'),
  }
  const traced = obj => new Proxy(obj, { get(t, key) {
    return key === Symbol.for('cordis.original') ? t : t[key]
  } })
  let provider = service
  const ctx = { get(name) { return name === 'fs' ? traced(provider) : this[name] }, on(name, fn) { hooks.set(name, fn) },
    workingDirectory: { ensure: async () => '/work' } }
  const s = createEvidenceSources(ctx, documents)
  async function call(name, args, value, view, opts={}) {
    const exec = { name, arguments:args, agent:{session:traced(session)}, token:Symbol(), callId:'t',
      parent: opts.nested ? Symbol() : undefined, signal:new AbortController().signal }
    const result = {value}
    await hooks.get('tools/execute')(exec, async () => {
      if (name === 'read' && !opts.noObservation) {
        hooks.get('fs/observed')({targetKey:file}, {kind:'present',version}, exec)
      }
      if (name === 'compress_reading') s.recordReading(exec, opts.raw, value)
      if (opts.change) version = 'modified'
      if (opts.replaceDuring) provider = { ...service }
      return result
    })
    return s.capture(exec, result, view)
  }
  return {call, sent, replaceProvider() { provider = { ...service } }}
}

test('three tools share a verified provider version; directory grep is bounded to pre-observed identities', async () => {
  const {call, sent} = harness()
  const grep = {matches:[{path:'src/data.txt',lineNumber:1,line:'ok'},
                          {path:'/etc/private',lineNumber:1,line:'ok'}]}
  const g = await call('grep',{path:'.'},grep,'src/data.txt:1:ok\n/etc/private:1:ok')
  const read = {path:file, lines:[{number:1,text:'ok'}]}
  const r = await call('read',{file_path:file},read,nativeRead(['1: ok']))
  const packet = '{"passages":[{"start":0,"end":2,"text":"ok"}]}'
  const q = await call('compress_reading',{document_id:'doc'},packet,packet,{raw:'ok\n'})
  assert.deepEqual(g.map(f=>[f.file,f.version,f.line,f.text]),r.map(f=>[f.file,f.version,f.line,f.text]))
  assert.deepEqual(rowsOf(q),[[1,'ok']])
  assert.equal(q[0].version, r[0].version)
  assert.equal(q[0].file, r[0].file)
  assert.equal(sent.includes('/etc/private'),false)
})

test('changed/unsupported snapshots, nested calls, rewritten packets and missing read observations yield no facts', async () => {
  const {call} = harness()
  const grep = {matches:[{path:'src/data.txt',lineNumber:1,line:'ok'}]}
  assert.deepEqual(await call('grep',{path:file},grep,'src/data.txt:1:ok',{change:true}), [])
  const read = {path:file,lines:[{number:1,text:'ok'}]}
  assert.deepEqual(await call('read',{file_path:file},read,nativeRead(['1: ok']),{noObservation:true}), [])
  assert.deepEqual(await call('read',{file_path:file},read,nativeRead(['1: ok']),{nested:true}), [])
  const packet = '{"passages":[{"start":0,"end":2,"text":"ok"}]}'
  assert.deepEqual(await call('compress_reading',{document_id:'doc'},packet,packet+' ',{raw:'ok\n'}), [])
})

test('provider replacement isolates equal path, file version and contents across execution worlds', async () => {
  const {call, replaceProvider} = harness()
  const read = {path:file, lines:[{number:1,text:'ok'}]}
  const get = async () => (await call('read',{file_path:file},read,nativeRead(['1: ok'])))[0].version
  const before = await get()
  assert.equal(await get(), before)
  replaceProvider()
  assert.notEqual(await get(), before)
  assert.deepEqual(await call('read',{file_path:file},read,nativeRead(['1: ok']),{replaceDuring:true}), [])
})


test('directory grep learns new canonical matches only for later calls; explicit aliases are checked', async () => {
  const {call} = harness({})
  const m = {matches:[{path:'src/data.txt',lineNumber:1,line:'ok'}]}
  const first = await call('grep',{path:'.'}, m, 'src/data.txt:1:ok')
  assert.deepEqual(first, [])
  assert.deepEqual(rowsOf(await call('grep',{path:'.'},m,'src/data.txt:1:ok')), [[1,'ok']])
  const alias = {matches:[{path:'src/link.txt',lineNumber:1,line:'ok'}]}
  const g = await call('grep',{path:'src/link.txt'},alias,'src/link.txt:1:ok')
  assert.equal(g[0].file, file)
})

test('BOM, astral characters and native truncated row markers never create a false whole-line claim', () => {
  const raw = '\uFEFFa🚉\r\nnext\n'
  const packet = {passages:[{start:1,end:9,text:Array.from(raw).slice(1,9).join('')}]}
  assert.deepEqual(rowsOf(passageFacts(file,'v',raw,JSON.stringify(packet))),[[2,'next']])
  const matches = [{path:'a',lineNumber:3,line:'a long original line'}]
  const view = 'Found 1 of 2 matches\n\na\nLine 3: a long (line truncated)\n\n(Full grep result stored at: t)'
  assert.deepEqual(grepFacts(new Map([['a',ref]]),matches,view),[])
})
