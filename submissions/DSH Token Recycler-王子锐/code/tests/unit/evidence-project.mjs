import assert from 'node:assert/strict'
import test from 'node:test'
import { projectEvidence } from '../../dsh-plugin/evidence/project.mjs'

const line1 = 'long exact evidence from the file '.repeat(12)
const line2 = 'complete next source line with distinct evidence '.repeat(10)
const model = { role: 'assistant', content: [{ type: 'text', text: 'Continue' }] }
const toText = m => m.content[0].text
const count = s => [...s].length // Deterministic unit test; replay uses the bundled tokenizer.

function read(id, lines, version = 'snapshot', force = false) {
  const numbered = lines.map(([n, text]) => n + ': ' + text)
  return { role: 'tool', toolCallId: id, content: [{ type: 'text', text: numbered.join('\n') }],
    meta: { tool: 'read', force, rows: lines.map(([line, text], index) => ({ line, text, index, version, file: '/src/app.py' })) } }
}
const opts = (mode = 'on') => ({ count, mode, scope: 'cross' })
const lookup = m => m.meta

test('same-round peers, changed versions and duplicate IDs never become anchors', async () => {
  const first = read('initial', [[1, line1]])
  const peer = read('peer', [[1, line1]])
  const changed = read('changed', [[1, line1]], 'other version')
  const messages = [model, first, peer, model, changed]
  assert.equal((await projectEvidence(messages, lookup, opts())).messages, messages)
  const duplicate = [model, first, model, { ...peer, toolCallId: first.toolCallId }]
  assert.equal((await projectEvidence(duplicate, lookup, opts())).messages, duplicate)
})

test('nonconsecutive and unprofitable overlap preserve new and short original lines', async () => {
  const known = read('old', [[1, 'a'], [3, line1], [4, line2]])
  const later = read('later', [[1, 'a'], [2, 'new'], [3, line1], [4, line2], [5, 'more']])
  const history = [model, known, model, later]
  const shadow = await projectEvidence(history, lookup, opts('shadow'))
  assert.equal(shadow.messages, history)
  assert.ok(shadow.decisions.at(-1).netSaved > 0)
  const projected = await projectEvidence(history, lookup, opts())
  const visible = toText(projected.messages.at(-1))
  assert.ok(visible.startsWith('1: a\n2: new\n'))
  assert.match(visible, /L3-4 @"old"/)
  assert.ok(visible.endsWith('5: more'))
  assert.equal(shadow.decisions.at(-1).netSaved, toText(later).length - visible.length)
  assert.equal(toText(history.at(-1)).includes(line1), true)
  assert.equal((await projectEvidence([model, later], lookup, opts())).messages.at(-1), later)
})

test('an omitted line cannot anchor a chain of references', async () => {
  const reads = ['first', 'second', 'third'].map(id => read(id, [[1, line1]]))
  const history = reads.flatMap(m => [model, m])
  const full = await projectEvidence(history, lookup, opts())
  assert.equal(full.decisions.at(-1).ranges[0].source, 'first')
  // If compaction removes the original anchor, the first surviving message is restored.
  const reduced = await projectEvidence(history.slice(2), lookup, opts())
  assert.equal(toText(reduced.messages[1]), toText(reads[1]))
  assert.equal(reduced.decisions.at(-1).ranges[0].source, 'second')
})

test('forced intervals stay verbatim even with prior matching evidence', async () => {
  const first = read('origin', [[1, line1]])
  const forced = read('force', [[1, line1]], 'snapshot', true)
  const res = await projectEvidence([model, first, model, forced], lookup, opts())
  assert.equal(res.messages.at(-1), forced)
  assert.equal(res.decisions.at(-1).reason, 'forced')
  assert.equal(res.decisions.at(-1).netSaved, 0)
})
