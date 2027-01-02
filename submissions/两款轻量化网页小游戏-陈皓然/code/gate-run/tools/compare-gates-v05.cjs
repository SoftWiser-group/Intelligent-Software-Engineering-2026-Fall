const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const baseline = '54b74ef';
const count = Number(process.argv[2] || 1200);
const limit = 5000;
// Snapshot of 54b74ef:game.js; keeps this historical comparison independent of Git.
const baselineText = fs.readFileSync(path.join(__dirname, 'gate-run-v0.4.2-baseline.js'), 'utf8');
const currentText = fs.readFileSync(path.join(__dirname, '..', 'game.js'), 'utf8');
const seeded = seed => () => ((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
function engine(text) {
  const elements=new Map();
  const node=id=>{if(!elements.has(id))elements.set(id,{classList:{add(){},remove(){},toggle(){}},addEventListener(){},setAttribute(){},getContext(){return {setTransform(){}}}});return elements.get(id);};
  const math=Object.create(Math);
  const context={Math:math,document:{getElementById:node},addEventListener(){},requestAnimationFrame(){},performance:{now:()=>0},localStorage:{getItem(){return null;},setItem(){}},innerWidth:1280,innerHeight:800,devicePixelRatio:1};
  const source=text.replace(/\}\)\(\);\s*$/, 'globalThis.audit={reset,addGate,passGate,get game(){return game;}}; })();');
  assert.notEqual(source,text);
  vm.runInNewContext(source,context);
  return {t:context.audit,seed(n){math.random=seeded(n);}};
}

// Match the production 50 ms deterministic update schedule. Keep creation
// before any pass in the same frame. Suppress combat and item actions here.
function events() {
  let distance=0,next=0, sequence=0, rows=[];
  const events=[];
  for(;;) {
    distance+=.05*14;
    if(distance>limit)break;
    next-=.05*14;
    if(next<=0) {
      const id=++sequence;
      rows.push({id,z:distance<1?70:105});
      events.push({distance,spawn:true,id});
      next+=distance<1?13:48;
    }
    for(const r of rows) {
      r.z-=.05*14;
      if(r.z<=0 && !r.done) { r.done=true; events.push({distance,spawn:false,id:r.id}); }
    }
    rows=rows.filter(r=>!r.done);
  }
  return events;
}

const schedule=events();
const negative=o=>o.kind!=='break' && /^[^ ]+ [−÷]/.test(o.label) && !o.label.includes(' / ');
const divide=o=>negative(o)&&o.label.includes('÷');
const chance=o=>o.kind==='break'?null:/^(人数|火力|射速) [×+]/.exec(o.label)?.[1];
const pct=(val,total)=>Number((val*100/total).toFixed(3));
const q=(a,p)=>{a=[...a].sort((x,y)=>x-y);return a.length?Math.round(a[Math.max(0,Math.ceil(a.length*p)-1)]):null;};
const empty=()=>({rows:0,slots:0,negative:0,double:0,earlySlots:0,earlyNegative:0,earlyDiv:0,lateNegative:0,lateDiv:0,left:0,right:0,voluntary:0,chance:{人数:0,火力:0,射速:0}});
const rareLabels=['火力 ×1.5','射速 ×1.5'];

function compare(eng, avoidNegative=false) {
  const tally=empty(), rare=rareLabels.map(()=>({first:[],longest:[],none:0,total:0}));
  let bothMissing=0;
  for(let n=1;n<=count;n++) {
    eng.seed(Math.imul(n,0x9e3779b9)>>>0);
    eng.t.reset();
    const player=seeded((Math.imul(n,0x85ebca6b)^0x89bcde23)>>>0), placed=new Map(), seen=[[],[]];
    for(const event of schedule) {
      const g=eng.t.game;
      g.distance=event.distance;
      if(event.spawn) {
        eng.t.addGate();
        const gate=g.gates.at(-1);
        placed.set(event.id,gate);
        const [l,r]=gate.options.map(negative);
        tally.rows++;tally.slots+=2;tally.negative+=l+r;tally.double+=l&&r;tally.left+=l;tally.right+=r;
        if(event.distance<1500)tally.earlySlots+=2;
        for(const o of gate.options) {
          const cat=chance(o);
          if(cat)tally.chance[cat]++;
          if(negative(o)) {
            if(event.distance<1500){tally.earlyNegative++;tally.earlyDiv+=divide(o);}
            else{tally.lateNegative++;tally.lateDiv+=divide(o);}
          }
          const rareIndex=rareLabels.indexOf(o.label);
          if(rareIndex>=0)seen[rareIndex].push(event.distance);
        }
      } else {
        const gate=placed.get(event.id);
        assert.ok(gate);
        let side=player()<.5?0:1;
        if(avoidNegative&&negative(gate.options[side])&&!negative(gate.options[1-side]))side=1-side;
        if(negative(gate.options[side])&&!negative(gate.options[1-side]))tally.voluntary++;
        gate.z=0;
        eng.t.passGate(gate,side);
        g.gates=g.gates.filter(r=>r!==gate);
      }
    }
    if(seen.every(r=>!r.length))bothMissing++;
    for(let i=0;i<2;i++) {
      const dates=seen[i], metrics=rare[i];
      metrics.total+=dates.length;
      if(dates.length)metrics.first.push(dates[0]);else metrics.none++;
      const all=[0,...dates,limit], gaps=all.slice(1).map((z,j)=>z-all[j]);
      metrics.longest.push(Math.max(...gaps));
    }
  }
  return {rows:tally.rows, slots:tally.slots, negative:pct(tally.negative,tally.slots),double:pct(tally.double,tally.rows),left:pct(tally.left,tally.rows),right:pct(tally.right,tally.rows),voluntary:tally.voluntary,earlyDiv:pct(tally.earlyDiv,tally.earlySlots),earlyDivAmongNeg:pct(tally.earlyDiv,tally.earlyNegative),lateDivAmongNeg:pct(tally.lateDiv,tally.lateNegative),chance:Object.fromEntries(Object.entries(tally.chance).map(([k,v])=>[k,pct(v,tally.slots)])), rare:Object.fromEntries(rare.map((m,i)=>[rareLabels[i],{slotRate:pct(m.total,tally.slots),firstMedian:q(m.first,.5),firstP90:q(m.first,.9),gapMedian:q(m.longest,.5),gapP90:q(m.longest,.9),notShown:pct(m.none,count)}])),neither:pct(bothMissing,count)};
}

console.log(JSON.stringify({versionBefore:'0.4.2', baseline, seedIndices:[1,count], seedMapping:'unsigned (index * 0x9e3779b9)', limit, stepSeconds:.05, selection:'independent seeded left/right input',before:compare(engine(baselineText)),after:compare(engine(currentText)),afterAvoidingVoluntary:compare(engine(currentText),true)},null,2));
