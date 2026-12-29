import assert from 'node:assert/strict'
import { audit, evaluate, fixtures, openCounter } from '../../benchmarks/evidence-replay.mjs'

// Negative controls for the oracle: both a stale and a fabricated cite must fail.
const source = fixtures().find(s=>s.id==='grep-window').steps[0].calls[0]
const read = fixtures().find(s=>s.id==='grep-window').steps[1].calls[0]
const messages = [
  {role:'assistant',content:[]}, {role:'tool',toolCallId:source.id,content:[{type:'text',text:source.raw}]},
  {role:'assistant',content:[]}, {role:'tool',toolCallId:read.id,content:[{type:'text',text:read.raw}]},
]
const registry = new Map([[source.id,source],[read.id,read]])
function replaced(n,id) {
  const projected=structuredClone(messages)
  const text=projected[3].content[0].text
  projected[3].content[0].text=text.split('\n').map(line=>line.startsWith(n+': ')?`[DTR seen "checks.py" L${n}-${n} @"${id}"]`:line).join('\n')
  return projected
}
assert.equal(audit(messages,replaced(22,source.id),registry,true).incorrect,0)
assert.equal(audit(messages,replaced(22,'removed'),registry,true).incorrect,1)
assert.equal(audit(messages,replaced(22,source.id),registry,false).incorrect,1)
assert.equal(audit(messages,replaced(42,source.id),registry,true).incorrect,1)
const stale=new Map(registry).set(source.id,{...source,doc:{...source.doc,version:'older'}})
assert.equal(audit(messages,replaced(22,source.id),stale,true).incorrect,1)
const sameBatch=messages.slice(); sameBatch.splice(2,1)
const beforeCommit=replaced(22,source.id); beforeCommit.splice(2,1)
assert.equal(audit(sameBatch,beforeCommit,registry,true).incorrect,1)
const {count,close}=openCounter(process.env.DTR_TEST_PYTHON || 'python3')
try {
  const {results,summary} = await evaluate(fixtures(), count)
  assert.equal(results.length, 3*fixtures().length)
  for(const t of Object.values(summary.totals)) {
    assert.equal(t.incorrectOmissions,0)
    assert.equal(t.invalidReferences,0)
    assert.equal(t.netSerializedMessageTokensSaved,summary.totals.baseline.serializedMessageTokens-t.serializedMessageTokens)
    assert.equal(t.netSerializedRequestTokensSaved,summary.totals.baseline.serializedRequestTokens-t.serializedRequestTokens)
  }
  const specific=(id,arm)=>results.find(r=>r.id===id && r.arm===arm)
  for(const id of ['disjoint','edited','different-file-same-bytes','branch','failed-read','unverified-grep','compacted-before-receive']) {
    assert.equal(specific(id,'cross_tool').metrics.omittedLines,0,id)
  }
  assert.equal(specific('parallel','cross_tool').requests.find(r=>r.label==='g1+r1').omittedLines,0)
  assert.ok(specific('parallel','cross_tool').requests.find(r=>r.label==='r2').omittedLines>0)
  assert.equal(specific('grep-budget', 'cross_tool').metrics.omittedLines, 8, '75 raw matches, only 8 rendered')
  assert.equal(specific('reading-partial', 'cross_tool').metrics.omittedLines, 27, 'partial last line is ineligible')
  const compacted=specific('anchor-removed-read-survives','cross_tool')
  assert.ok(compacted.requests.find(r=>r.label==='r1').omittedLines>0)
  const after=compacted.requests.find(r=>r.label==='r2')
  assert.ok(!after.visibleCalls.includes('k1'))
  assert.ok(!after.renderedChanges.some(change=>change.id==='r1'),'source text must reappear')
  const recovery=specific('recovery-if-hidden','cross_tool').metrics
  assert.equal(recovery.extraRecoveryReads,1)
  assert.equal(recovery.forceControlCalls,1)
  assert.equal(recovery.forcedReads,1)
  assert.ok(recovery.forcedBodyTokensAtDelivery>0)
  assert.ok(summary.crossToolAdditionalMessageTokensSavedVsReadOnly>0)
  console.log('paired evidence replay and negative-control audit passed')
} finally {close()}
