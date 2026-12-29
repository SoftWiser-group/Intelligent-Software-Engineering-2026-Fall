import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { appendFile, mkdir, readFile, writeFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { replayCase, openCounter } from '../evidence-replay.mjs'
import { readFacts, grepFacts, passageFacts } from '../../dsh-plugin/evidence/sources.mjs'

const repo = fileURLToPath(new URL('../../', import.meta.url))
const [python, destination] = process.argv.slice(2)
if (!python || !destination || process.argv.length !== 4) {
  throw Error('node benchmarks/course/evidence.mjs PYTHON NEW_RESULTS_DIR')
}
const out = resolve(destination)
const range = (first, length) => Array.from({length}, (_, i) => first+i)
const hash = data => createHash('sha256').update(data).digest('hex')
const modes = ['baseline','read_only','cross_tool']
const sourceKinds = ['read','grep','sparse grep','reading passage','grep and passage']
const lifecycles = ['normal','parallel','edited','different file','checkpoint','prune source','conditional reread','explicit force','unverified source','failed source']
const docTypes = ['routing','inventory','transit','measurement','permissions','calendar','pricing','experiment']
function sourceLine(kind, serial, n) {
  const zone = ['north','south','east','west','central'][(serial+n)%5]
  const key = (serial*127 + n*43 + (n%7)*11) % 100003
  switch (kind) {
    case 'routing': return `route_${n} = validate(region="${zone}", queue="q-${key}", retries=${1+n%7}, timeout_ms=${25+key%930})`
    case 'inventory': return `validate SKU-${serial}-${n} | warehouse=${zone} | bin=B${key%841} | current=${key%63} units | reorder below ${key%13}`
    case 'transit': return `stop ${n} validate departure for ${zone} loop; route=${key%311}, connection=${(key+69)%311}, dwell=${key%81} seconds`
    case 'measurement': return `record=${n},validate=true,sensor=${zone}-${serial},unit=mbar,measured=${key%2000}.${key%19},calibration=std-${key%8}`
    case 'permissions': return `policy ${n}: validate group=${zone}-${serial}, object=volume-${key%85}, access=${n%2?'read':'write'}, revision=r${key}`
    case 'calendar': return `event_${n} validate booking: room ${zone}/${key%47}, organizer=team-${serial}, starts ${8+key%12}:30, duration ${1+n%3}h`
    case 'pricing': return `band-${n} validate product in region ${zone}: batch=${serial}, rate=${1+key%341}.${key%20}, effective period=${1+key%12}`
    default: return `trial ${n} validate cohort=${zone}-${serial}, replicates=${2+n%9}, protocol=P${key%541}, observation set=${key}`
  }
}
function workflow(i, b, s, l) {
  const ratio = [0,.25,.50,.75,1][b], reads = [1,3,5,8][l]
  const lifecycle = lifecycles[(4*s+l+2*b)%lifecycles.length]
  const domain = docTypes[(i+3*l+b)%docTypes.length]
  const width = 16+((i*7+s+l)%21), start = 5+(i*13)%23
  const advance = width-Math.round(width*ratio)
  const lines = range(1, start+(reads+1)*width+13).map(n=>sourceLine(domain,i,n))
  const file = '/workspace/'+domain+'/team-'+i+'/records.txt'
  const snapshots = {}
  function saveSnapshot(id, path, lines) {
    const content=lines.join('\n')+'\n'
    snapshots[id]={file:path,version:hash(content),source:content}
  }
  saveSnapshot('original',file,lines)
  const target=lifecycle==='edited'?'updated':lifecycle==='different file'?'other':'original'
  if(target==='updated') {
    const modified=lines.slice()
    modified[start+advance-1]+=' [revision '+(i+104)+' supersedes earlier value]'
    saveSnapshot(target,file,modified)
  } else if(target==='other') saveSnapshot(target,'/workspace/archive/team-'+i+'/records.txt',lines)
  const steps=[]
  const call=(id,tool,first,length,extra={})=>({id,tool,doc:'original',first,length,...extra})
  const seedOptions={verified:lifecycle!=='unverified source',error:lifecycle==='failed source'}
  const prefix='S'+String(i).padStart(3,'0')+'-'
  function source(tool,first,length,index,extra={}) {
    return call(prefix+'s'+index,tool,first,length,{...seedOptions,...extra})
  }
  const seed=s===0?[source('read',start,width,0)]:
    s===1?[source('grep',start,width,0)]:
    s===2?[source('grep',start,width,0,{stride:2+(i%3)})]:
    s===3?[source('compress_reading',start,width,0,{partial:i%2===0})]:
    [source('grep',start,Math.floor(width/2),0),source('compress_reading',start+Math.floor(width/2),width-Math.floor(width/2),1,{partial:i%2===0})]
  if(lifecycle!=='parallel') steps.push({calls:seed})
  if(lifecycle==='checkpoint') steps.push({reset:'a checkpoint removed all earlier tool messages'})
  for(let j=1;j<=reads;j++) {
    const first=start+j*advance
    const current=call(prefix+'r'+j,'read',first,width,{doc:target,force:lifecycle==='explicit force'&&j===1})
    steps.push({calls:j===1&&lifecycle==='parallel'?[...seed,current]:[current]})
    if(j===1 && lifecycle==='prune source') {
      steps.push({prune:seed.map(x=>x.id)})
      if(reads===1) steps.push({calls:[call(prefix+'audit','read',first+2,Math.floor(width/2),{doc:target})]})
    }
    if(j===1 && lifecycle==='conditional reread') {
      const wanted=first+1
      steps.push({recoverIfHidden:current.id,line:wanted,call:call(prefix+'force','read',wanted-1,3,{doc:target,force:true})})
    }
  }
  return {id:prefix.slice(0,-1),sourceKind:sourceKinds[s],nominalOverlapPct:ratio*100,reads,lifecycle,domain,width,start,advance,snapshots,steps}
}
function materialize(plan) {
  const docs=Object.fromEntries(Object.entries(plan.snapshots).map(([name, d])=>{
    assert.equal(hash(d.source),d.version)
    return [name,{...d,lines:d.source.slice(0,-1).split('\n')}]
  }))
  function build(spec) {
    const {id,tool,first,length}=spec, doc=docs[spec.doc], {file,version,source,lines}=doc
    const numbers=range(first,length)
    assert(numbers.at(-1)<=lines.length && first>0)
    let raw, rows, args
    if(tool==='read') {
      raw=[`<path>${file}</path>`,'<type>file</type>','<content>',...numbers.map(n=>n+': '+lines[n-1]),'',`(Showing lines ${first}-${numbers.at(-1)} of ${lines.length}. Use offset=${first+length} to continue.)`,'</content>'].join('\n')
      rows=readFacts(file,version,{path:file,lines:numbers.map(n=>({number:n,text:lines[n-1]}))},raw)
      args={file_path:file,offset:first,limit:length}
    } else if(tool==='grep') {
      const visible=numbers.filter((_,j)=>j%(spec.stride??1)===0)
      raw=visible.map(n=>file+':'+n+':'+lines[n-1]).join('\n')
      rows=grepFacts(new Map([[file,{file,version}]]),numbers.map(n=>({path:file,lineNumber:n,line:lines[n-1]})),raw)
      args={path:file,pattern:'validate'}
      assert.equal(rows.length,visible.length)
    } else {
      const start=first===1?0:lines.slice(0,first-1).join('\n').length+1
      const end=start+lines.slice(first-1,first-1+length).join('\n').length-(spec.partial?7:0)
      raw=JSON.stringify({passages:[{start,end,text:source.slice(start,end)}]})
      rows=passageFacts(file,version,source,raw)
      args={document_id:plan.domain+'-'+plan.id,question:'Find the validation records for the requested review.'}
      assert.equal(rows.length,length-(spec.partial?1:0))
    }
    const verified=spec.verified!==false, error=!!spec.error, force=!!spec.force
    if(error) raw='File operation failed.'
    return {id,tool,doc,args,raw,verified,error,force,meta:{tool,rows:verified&&!error?rows:[],force}}
  }
  const steps=plan.steps.map(event=>event.calls?{calls:event.calls.map(build)}:event.call?{...event,call:build(event.call)}:event)
  return {id:plan.id,steps}
}
const metrics=['requestCount','serializedRequestTokens','serializedMessageTokens','toolTextTokens','markerTokens','omittedLines','incorrectOmissions','invalidReferences','forcedReads','forceControlCalls','forcedBodyTokensAtDelivery','extraRecoveryReads']
function totals(items) {
  const arms={}
  for(const m of modes) {
    const rs=items.filter(x=>x.arm===m)
    arms[m]=Object.fromEntries(metrics.map(k=>[k,rs.reduce((a,r)=>a+r.metrics[k],0)]))
    arms[m].workflows=rs.length
  }
  function diff(lhs,rhs) {
    const L=arms[lhs], R=arms[rhs]
    const ids=items.filter(x=>x.arm===lhs).map(x=>x.id)
    const changes=ids.map(id=>{
      const row=arm=>items.find(x=>x.id===id&&x.arm===arm).metrics.serializedRequestTokens
      return row(lhs)-row(rhs)
    })
    return {
      fullRequestSaved:L.serializedRequestTokens-R.serializedRequestTokens,
      fullRequestPct:100*(L.serializedRequestTokens-R.serializedRequestTokens)/L.serializedRequestTokens,
      toolTextSaved:L.toolTextTokens-R.toolTextTokens, toolTextPct:100*(L.toolTextTokens-R.toolTextTokens)/L.toolTextTokens,
      messageTokensSaved:L.serializedMessageTokens-R.serializedMessageTokens,
      workflowsSaving:changes.filter(x=>x>0).length,workflowsBreakingEven:changes.filter(x=>x===0).length,workflowsCosting:changes.filter(x=>x<0).length,
    }
  }
  return {arms,readVsOff:diff('baseline','read_only'),crossVsOff:diff('baseline','cross_tool'),crossVsRead:diff('read_only','cross_tool')}
}
const specs=[]
for(let b=0;b<5;b++) for(let s=0;s<5;s++) for(let l=0;l<4;l++) specs.push(workflow(specs.length+1,b,s,l))
assert.equal(specs.length,100)
assert.equal(new Set(specs.map(x=>x.snapshots.original.version)).size,100)
await mkdir(dirname(out),{recursive:true})
await mkdir(out,{recursive:false})
const input=specs.map(x=>JSON.stringify(x)).join('\n')+'\n'
await writeFile(join(out,'inputs.jsonl'),input)
const versions={}
for(const file of ['benchmarks/evidence-replay.mjs','dsh-plugin/evidence/project.mjs','dsh-plugin/evidence/sources.mjs','dsh-plugin/evidence/force-read.mjs']) versions[file]=hash(await readFile(join(repo,file)))
const manifest={workflows:100,arms:modes,seed:'deterministic full factorial; no sampling or exclusions',sourceKinds,lifecycles,
  reads:[1,3,5,8],nominalOverlapPct:[0,25,50,75,100],inputSha256:hash(input),node:process.version,sourceHashes:versions,
  measurement:'Count each individual JSON.stringify({messages,tools}) at every request with installed tokenizer, then sum. Also report tool message text only and serialized messages. Marker and reread costs are included and must not be added again. There are no provider requests, invisible provider templates, model output tokens, or cached discounts.',
  sampling:'5 source profiles x 5 target overlap bands x 4 subsequent ordinary read counts. Each lifecycle occurs twice per overlap band. Nominal overlap is adjacent source-window overlap before provenance/visibility checks, rounded to the nearest attainable integer row. Sparse or partial rendering, resets, errors and file changes can reduce shareable rows.',
  recoveryPolicy:'For conditional reread inspect the second line of the first projected read. A three-line forced read is issued only if this target line was folded at that step. Explicit force applies to the first read unconditionally in that scenario.',
  independence:'These are distinct controlled synthetic workflows, not independently sampled production sessions. DSH request serialization and tool schemas use the repository replay profile. Fixed read and grep windows and preselected reading passages exercise evidence projection; tool selection or 4K passage selection by a real model is not simulated.'}
await writeFile(join(out,'manifest.json'),JSON.stringify(manifest,null,2)+'\n')
const all=[], outcome=[]
for(let batch=0;batch<10;batch++) {
  const {count,close}=openCounter(python, ['-I'])
  try {
    for(const spec of specs.slice(batch*10,batch*10+10)) {
      const test=materialize(spec)
      for(const arm of modes) {
        const row=await replayCase(test,arm,count)
        assert.equal(row.metrics.requestCount,row.requests.length)
        for(const sumField of ['serializedRequestTokens','serializedMessageTokens','toolTextTokens','markerTokens','omittedLines','incorrectOmissions']) {
          assert.equal(row.metrics[sumField],row.requests.reduce((a,r)=>a+r[sumField],0))
        }
        const firstRead = spec.id+'-r1'
        const firstDelivery=row.requests.find(r=>r.label.split('+').includes(firstRead))
        if(['edited','different file','checkpoint','unverified source','failed source','parallel','explicit force'].includes(spec.lifecycle)||spec.nominalOverlapPct===0) {
          const decision=firstDelivery.decisions.find(d=>d.callId===firstRead)
          assert(!decision||decision.reason!=='projected',spec.id+' '+arm+' first read violated provenance or overlap')
        }
        if(arm==='baseline') assert.equal(row.metrics.omittedLines,0)
        const features=Object.fromEntries(['sourceKind','nominalOverlapPct','reads','lifecycle','domain'].map(k=>[k,spec[k]]))
        all.push({id:spec.id,arm,...features,metrics:row.metrics})
        for(let i=0;i<row.requests.length;i++) {
          const req=row.requests[i]
          outcome.push(JSON.stringify({id:spec.id,arm,...features,request:i,...req}))
        }
      }
    }
  } finally {close()}
  await appendFile(join(out,'requests.jsonl'),outcome.splice(0).join('\n')+'\n')
  console.log('Completed',10*(batch+1),'workflows x 3 arms')
}
const overall=totals(all), grouped={}
for(const k of ['nominalOverlapPct','reads','lifecycle','sourceKind']) {
  grouped[k]={}
  for(const value of new Set(specs.map(s=>s[k]))) grouped[k][String(value)]=totals(all.filter(row=>row[k]===value))
}
await writeFile(join(out,'workflows.jsonl'),all.map(x=>JSON.stringify(x)).join('\n')+'\n')
const groupedGrid={}
for(const pct of manifest.nominalOverlapPct) for(const length of manifest.reads) {
  groupedGrid[pct+'pct_'+length+'reads']=totals(all.filter(x=>x.nominalOverlapPct===pct&&x.reads===length)).crossVsOff
}
const summary={overall,groups:grouped,overlapByLength:groupedGrid,inputSha256:hash(input),audit:'Independent line reconstruction in each outbound history using repository replay audit. First-delivery negative controls assert no references across untrusted provenance, different version/path, reset, same batch, explicit force or zero overlap.'}
await writeFile(join(out,'summary.json'),JSON.stringify(summary,null,2)+'\n')
console.log(JSON.stringify(overall))
if(modes.some(m=>overall.arms[m].incorrectOmissions||overall.arms[m].invalidReferences)) process.exitCode=1
