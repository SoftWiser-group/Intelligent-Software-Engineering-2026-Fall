// Run with node test-game.js. Execute the real game logic with a minimal DOM.
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const elements = {};
function element(id) { return elements[id] ||= {classList:{add(){},remove(){},toggle(){}}, addEventListener(){}, setAttribute(){}, setPointerCapture(){}, getContext(){return {setTransform(){}};}}; }
const listeners = {};
const context = {document:{getElementById:element}, addEventListener(name,fn){listeners[name]=fn;}, devicePixelRatio:1, innerWidth:800, innerHeight:600, requestAnimationFrame(){}, performance:{now:()=>0}, localStorage:{getItem(){return 0;},setItem(){}}, Math:Object.create(Math)};
context.Math.random = () => .4;
const source = fs.readFileSync('game.js','utf8').replace(/\}\)\(\);\s*$/, 'globalThis.test = {reset, start, pause, end, update, addGate, hitBreak, passGate, breakOption, earnedCap, choices, change, ordinaryPair, normalHp, addBoss, bossCoefficient, collectPickup, useSlot, applyBuff, buffMultiplier, actualStat, addWave, squadSkin, dropBoss, spawnGreen, project, pickupRadius, setItemRandom(fn){itemRandom=fn;}, setSkinRandom(fn){skinRandom=fn;}, get game(){return game;}}; })();');
vm.runInNewContext(source, context);
const t = context.test;
t.setItemRandom(() => .25);
for (const [index, stat] of [[8,'squad'],[9,'power'],[10,'rate'],[11,'squad'],[12,'power'],[13,'rate']]) {
  t.reset(); t.game.squad=20; t.game.power=4; t.game.rate=4;
  const before = {squad:t.game.squad,power:t.game.power,rate:t.game.rate};
  t.choices[index]().apply();
  for (const key of Object.keys(before)) assert(key === stat ? t.game[key] < before[key] : t.game[key] === before[key]);
}
for (const [index, stat] of [[14,'power'],[15,'rate']]) {
  t.reset(); t.game.squad=20; t.game.power=2.3; t.game.rate=2.3;
  const before={squad:t.game.squad,power:t.game.power,rate:t.game.rate};
  t.choices[index]().apply();
  for (const key of Object.keys(before)) assert.equal(t.game[key],key===stat ? 3.5 : before[key]);
  t.game[stat]=t.game.caps[stat]-.1; t.choices[index]().apply();
  assert.equal(t.game[stat],t.game.caps[stat]);
}
t.reset(); t.change('squad',999); t.change('power',999); t.change('rate',999);
assert.equal(t.game.squad,120); assert.equal(t.game.power,8); assert.equal(t.game.rate,5);
function firedDamage(distance, z) {
  t.reset(); t.game.distance=distance; t.game.squad=20; t.game.power=2; t.game.x=-.5;
  t.game.nextGate=999; t.game.nextWave=999;
  const option=t.breakOption('squad'); option.lock=0;
  t.game.gates=[{z,options:[option,t.choices[0]()] }]; t.update(.05);
  assert.equal(t.game.shots.length,1, 'the gate received a shot');
  return option.damage;
}
const early=firedDamage(300,50), late=firedDamage(900,50), earlyNear=firedDamage(300,20);
assert(early>late, 'higher run mileage reduces damage at the same gate range');
assert.equal(early,earlyNear, 'gate range does not affect damage within firing range');
assert(Math.abs(early - 26*(.2+.8/(1+300.7/400)))<1e-10, 'shot uses mileage at firing');
console.log('Controlled shot damage: 300.7m '+early.toFixed(3)+', 900.7m '+late.toFixed(3));
t.reset(); t.change('squad',999); t.change('power',999); t.change('rate',999);
const lockOnly=t.breakOption('power'); t.hitBreak(lockOnly,30,0); t.passGate({options:[lockOnly]},0); assert.equal(t.game.caps.power,8);
const boost=t.breakOption('squad'); t.hitBreak(boost,130,0); t.passGate({options:[boost]},0); assert.equal(t.game.caps.squad,125); assert.equal(t.game.squad,120); t.change('squad',10); assert.equal(t.game.squad,125);
t.reset(); const other=t.breakOption('squad'); t.hitBreak(other,130,0); t.passGate({options:[other,t.choices[0]()]},1); assert.equal(t.game.caps.squad,120);
t.reset(); t.game.distance=219; t.addGate(); assert(!t.game.gates[0].options.some(o=>o.kind==='break')); t.game.distance=220; t.addGate(); assert(t.game.gates[1].options[0].kind==='break'); t.game.distance=411; t.addGate(); assert(!t.game.gates[2].options.some(o=>o.kind==='break')); t.game.distance=412; t.addGate(); assert(t.game.gates[3].options[1].kind==='break');
t.reset(); const left=t.breakOption('squad'); t.game.gates=[{z:50,options:[left,t.choices[0]()] }]; t.game.nextGate=999; t.game.nextWave=999; t.game.x=.5; t.update(.05); assert.equal(left.lock,30); t.game.x=-.5; t.update(.05); assert(left.lock<30);
context.Math.random=()=>.9; t.reset(); t.game.x=.8; let first, crossed;
for (let i=0;i<800 && !crossed;i++) { if(t.game.distance>100) t.game.x=-.8; t.update(.05); const gate=t.game.gates.find(g=>g.options.some(o=>o.kind==='break')); if(gate && !first) first={distance:t.game.distance, gate}; if(first && first.gate.done) crossed=t.game.distance; assert(t.game.squad>0, 'ordinary opening survives'); }
context.Math.random=()=>.4; assert(first && crossed); assert(first.distance>=220); assert(t.game.caps.squad>120, 'opening can lift cap');
console.log('All deterministic game checks passed; first spawned at '+first.distance.toFixed(1)+'m, crossed at '+crossed.toFixed(1)+'m, squad cap '+t.game.caps.squad);
t.reset(); assert.equal(t.game.caps.squad,120); assert.equal(t.game.caps.power,8); assert.equal(t.game.caps.rate,5); assert.equal(t.game.breakCount,0);
// Seeded sampling exercises the ordinary generator at a fixed appearance state.
let seed=123456789;
context.Math.random=()=>{ seed=(1664525*seed+1013904223)>>>0; return seed/4294967296; };
function sample(distance) {
  let negative=0, division=0, single=0, double=0;
  for(let i=0;i<100000;i++) {
    const pair=t.ordinaryPair(distance), negatives=pair.filter(x=>x>=8&&x<=13);
    negative+=negatives.length; double+=negatives.length===2;
    if(negatives.length===1) { single++; division+=negatives[0]>=10 && negatives[0]<=12; }
  }
  return {negative:negative/200000, double:double/100000, division:division/single};
}
t.reset(); const statsEarly=sample(1499), statsLate=sample(1500);
assert(Math.abs(statsEarly.negative-.35)<.008 && Math.abs(statsLate.negative-.35)<.008);
assert(Math.abs(statsEarly.double-.215)<.008);
assert(Math.abs(statsEarly.division-.45)<.012 && Math.abs(statsLate.division-.50)<.012);
t.game.recentNegativeSlots=Array(14).fill(1); t.game.voluntaryNegativeStreak=5;
const pressured=sample(1499);
assert(pressured.negative<statsEarly.negative-.025, 'negative pressure reduces appearances');
console.log('Ordinary pairs:',statsEarly,statsLate,pressured);

// Supply a complete row's random draws to exercise the actual generator and overrides.
const seededRandom=context.Math.random;
function withRolls(rolls, action) {
  let i=0; context.Math.random=()=>rolls[i++ % rolls.length];
  try { return action(); } finally { context.Math.random=seededRandom; }
}
function rolls(changes={}) { const values=Array(12).fill(.9); for(const [index,value] of Object.entries(changes)) values[index]=value; return values; }
t.reset(); t.game.distance=220;
// The first generated choice is a power multiplier, but the break gate replaces it.
withRolls(rolls({0:.9,6:.55,7:0,9:0,11:0}),()=>t.addGate());
assert.equal(t.game.gates[0].options[0].kind,'break');
assert.equal(t.game.multiplierLast.power,0, 'overwritten rare ticket is not recorded');
assert.equal(t.game.categoryLast.power,0, 'overwritten category is not recorded');
assert.equal(t.game.categoryLast.squad,220, 'visible second ticket is recorded');
// Mixed choice 7 is positive squad; a plain power addition must not reset multiplier history.
t.reset(); t.game.distance=200; t.game.multiplierLast.power=40;
withRolls(rolls({0:.9,6:.1,8:.99,9:.55,10:.9,11:0}),()=>t.addGate());
assert(t.game.gates[0].options[0].label.includes('人数 +8 /'), 'mixed positive squad ticket shown');
assert.equal(t.game.categoryLast.squad,200);
assert.equal(t.game.categoryLast.power,200);
assert.equal(t.game.multiplierLast.power,40, 'plain addition preserves rare drought');
const negative=Object.assign(t.choices[8](),{pureNegative:true});
const positive=Object.assign(t.choices[0](),{pureNegative:false});
const otherNegative=Object.assign(t.choices[9](),{pureNegative:true});
t.game.voluntaryNegativeStreak=0; t.passGate({options:[negative,positive]},0);
assert.equal(t.game.voluntaryNegativeStreak,1, 'voluntary negative increments streak');
t.passGate({options:[negative,otherNegative]},0);
assert.equal(t.game.voluntaryNegativeStreak,0, 'forced double negative does not count');
t.passGate({options:[negative,positive]},1);
assert.equal(t.game.voluntaryNegativeStreak,0, 'positive choice resets streak');
// Alter only positive-layer rolls with identical appearance state and forced sign.
t.reset(); const firstRolls=rolls({0:.3,1:0,2:.1,3:.2,6:.1,7:.1,8:.1,9:.1,10:.1,11:.1});
const second=firstRolls.slice(); second.splice(6,6,.9,.9,.9,.9,.9,.9);
const pairA=withRolls(firstRolls,()=>t.ordinaryPair(400));
const pairB=withRolls(second,()=>t.ordinaryPair(400));
assert.equal(pairA[0],pairB[0], 'positive-layer draws do not change negative ticket');
assert(pairA[0]>=8 && pairA[0]<=13 && (pairB[1]<8 || pairB[1]>=14));

// With all display history and random draws fixed, voluntary choices affect only
// the sign layer. When signs stay the same, the complete displayed pair matches.
t.reset(); const sameSigns=rolls({0:.99,6:.55,7:.1,8:.2,9:.8,10:.2,11:.6});
t.game.voluntaryNegativeStreak=0;
const noPressurePair=withRolls(sameSigns,()=>t.ordinaryPair(400));
t.game.voluntaryNegativeStreak=30;
const pressurePair=withRolls(sameSigns,()=>t.ordinaryPair(400));
assert.deepStrictEqual(Array.from(noPressurePair),Array.from(pressurePair), 'voluntary streak leaves later selection unchanged when signs match');
const changingSigns=rolls({0:.20});
t.game.voluntaryNegativeStreak=0;
const doubleNegative=withRolls(changingSigns,()=>t.ordinaryPair(400));
t.game.voluntaryNegativeStreak=30;
const singleNegative=withRolls(changingSigns,()=>t.ordinaryPair(400));
const negatives=pair=>pair.filter(id=>id>=8 && id<=13).length;
assert.equal(negatives(doubleNegative),2);
assert.equal(negatives(singleNegative),1);
assert(t.normalHp(1499)<t.normalHp(1500) && t.normalHp(1501)>t.normalHp(1500));
assert(Math.abs(t.normalHp(1501)-t.normalHp(1500)-.14)<1e-10);
assert(Math.abs(t.normalHp(2500)-t.normalHp(1500)-140)<1e-10);
function setup() { t.reset(); t.game.nextGate=1e9; t.game.nextWave=1e9; t.game.lastGateWorld=-48; t.game.gates=[{z:150,options:[t.choices[0](),t.choices[1]()]}]; }
setup(); t.game.distance=1499; t.update(.05); assert.equal(t.game.zombies.length,0); t.update(.05); assert.equal(t.game.zombies.filter(z=>z.boss).length,1); t.update(.05); assert.equal(t.game.zombies.filter(z=>z.boss).length,1);
setup(); t.game.distance=1499.9; t.game.nextWave=0; t.game.squad=20; t.game.power=2.3; t.game.rate=1.7; t.update(.05);
let boss=t.game.zombies.find(z=>z.boss); assert(boss && t.game.zombies.some(z=>!z.boss)); assert(Math.abs(boss.max-20*2.3*1.7*(108/16)*.8)<1e-9); assert.equal(boss.z,108);
const snapshot=boss.hp; t.game.squad=30; t.game.power=4; t.game.rate=3; assert.equal(boss.hp,snapshot); assert.equal(boss.max,snapshot);
t.game.distance=2299.9; t.update(.05); assert.equal(t.game.zombies.filter(z=>z.boss).length,2);
t.game.distance=3099.9; t.update(.05); assert.equal(t.game.zombies.filter(z=>z.boss).length,3); t.update(.05); assert.equal(t.game.zombies.filter(z=>z.boss).length,3); assert.equal(t.game.nextBoss,3900);
setup(); t.game.squad=10; t.game.zombies=[{x:0,z:.1,hp:2.01,max:3,phase:0}]; t.update(.05); assert.equal(t.game.squad,7); assert(t.game.message.includes('−3'));
setup(); t.game.squad=2; t.game.zombies=[{boss:true,x:0,z:.1,hp:2.01,max:3,phase:0}]; t.update(.05); assert.equal(t.game.squad,0); assert.equal(t.game.bossKills,0); assert(Math.abs(t.bossCoefficient()-.8)<1e-10);
setup(); t.game.squad=10; t.game.zombies=[{boss:true,x:0,z:.1,hp:2.01,max:3,phase:0}]; t.update(.05); assert.equal(t.game.squad,7); assert.equal(t.game.bossKills,0); assert(Math.abs(t.bossCoefficient()-.8)<1e-10);
setup(); t.game.zombies=[{boss:true,milestone:1500,x:0,z:20,hp:.1,max:3,phase:0}]; t.update(.05); assert.equal(t.game.bossKills,1); assert(Math.abs(t.bossCoefficient()-.86)<1e-10); assert(t.game.message.includes('BOSS 击败'));
let previous=t.bossCoefficient(), increment=previous-.8;
for(let kills=2;kills<=30;kills++) { t.game.bossKills=kills; const current=t.bossCoefficient(), nextIncrement=current-previous; assert(current<=1.1 && nextIncrement>0 && nextIncrement<increment); if(kills===2) assert(Math.abs(current-.908)<1e-10); if(kills===3) assert(Math.abs(current-.9464)<1e-10); previous=current; increment=nextIncrement; }
t.game.bossKills=1000; assert(Math.abs(t.bossCoefficient()-1.1)<1e-10 && t.bossCoefficient()<=1.1);
element('restartButton').onclick(); assert.equal(t.game.bossKills,0); assert(Math.abs(t.bossCoefficient()-.8)<1e-10);
setup(); let gate=t.breakOption('squad'); let enemy={x:0,z:30,hp:100,max:100,phase:0}; t.game.gates=[{z:50,options:[gate,t.choices[0]()] }]; t.game.zombies=[enemy]; t.game.x=-.5; t.update(.05); assert(gate.lock<30 && enemy.hp===100);
t.game.fire=0; t.game.x=.5; t.update(.05); assert(enemy.hp<100);
t.game.fire=0; t.game.x=-.5; enemy.z=17; const lock=gate.lock; t.update(.05); assert.equal(gate.lock,lock);
setup(); boss={boss:true,milestone:1500,x:0,z:90,hp:100,max:100,phase:0}; t.game.zombies=[boss]; t.update(.05); assert(boss.hp<100, 'Boss can be targeted within 100 m');
setup(); enemy={x:0,z:90,hp:100,max:100,phase:0}; t.game.zombies=[enemy]; t.update(.05); assert.equal(enemy.hp,100, 'normal enemy range remains 75 m');
setup(); gate=t.breakOption('squad'); boss={boss:true,milestone:1500,x:0,z:90,hp:100,max:100,phase:0}; t.game.gates=[{z:50,options:[gate,t.choices[0]()]}]; t.game.zombies=[boss]; t.game.x=-.5; t.update(.05); assert(gate.lock<30 && boss.hp===100, 'selected gate takes priority over distant Boss');
t.game.fire=0; t.game.x=.5; t.update(.05); assert(boss.hp<100, 'switching sides returns fire to the Boss');
t.game.fire=0; t.game.x=-.5; boss.z=17; const bossGateLock=gate.lock; t.update(.05); assert.equal(gate.lock,bossGateLock, 'near Boss takes priority over selected gate');
// A deterministic, legal strategy chooses the stronger visible gate and stays on a breakthrough gate.
function score(o) { if(o.kind==='break') return 15; const l=o.label; if(l.includes('×2')) return t.game.squad<100?40:3; if(l.includes('人数 +8')) return t.game.squad<100?25:4; if(l.includes('人数 +5')) return t.game.squad<100?18:3; if(l.includes('火力 +')) return t.game.power<t.game.caps.power?20:2; if(l.includes('射速 +')) return t.game.rate<t.game.caps.rate?20:2; return -20; }
let bestRun=0, bossReached=false, bossDefeated=false;
for(let run=0;run<12;run++) { t.reset(); for(let i=0;i<6500 && t.game.squad>0;i++) { const g=t.game.gates.find(g=>!g.done && g.z<75); if(g) t.game.x=score(g.options[0])>=score(g.options[1])?-.8:.8; t.update(.05); if(t.game.nextBoss>1500) bossReached=true; if(t.game.bossKills) bossDefeated=true; } bestRun=Math.max(bestRun,t.game.distance); }
console.log('Greedy ordinary-start runs: best',bestRun.toFixed(1),'boss reached',bossReached,'boss defeated',bossDefeated);
assert(bossReached, 'a normal deterministic route reaches the first Boss');
setup(); t.game.squad=1; t.game.zombies=[{x:0,z:.1,hp:1,max:1,phase:0},{boss:true,milestone:1500,x:0,z:20,hp:.1,max:1,phase:0}]; t.update(.05); assert.equal(t.game.bossKills,0, 'a defeated squad cannot fire after a breach');
t.reset(); assert.equal(t.game.nextBoss,1500); assert.equal(t.game.bossKills,0);
// Skins are visual state, selected once without consuming the gameplay RNG.
setup();
for(const [power,rate,skin] of [[1,1,0],[2,1,1],[3,2,2],[6,3,3],[1,1,0]]) {
  Object.assign(t.game,{squad:8,power,rate});
  t.applyBuff('power','purple');
  assert.equal(t.squadSkin(),skin);
}
t.game.distance=720;
let visualRoll=0;
t.setSkinRandom(()=>((visualRoll++%4)+.25)/4);
t.addWave();
const ordinarySkins=Array.from(t.game.zombies,z=>z.skin);
assert.equal(new Set(ordinarySkins).size,3);
assert(!ordinarySkins.includes(4+t.game.omittedNormalSkin));
assert.equal(visualRoll,4,'one existing visual random draw per normal zombie');
t.addWave();
assert.deepEqual(Array.from(t.game.zombies.slice(0,4),z=>z.skin),ordinarySkins,'spawned skins stay fixed');
assert(new Set(t.game.zombies.map(z=>z.skin)).size<=3);
assert.ok(t.game.zombies.every(z=>z.max===t.normalHp(720)));
t.setSkinRandom(()=>.999);
t.addBoss(1500); t.addBoss(2300);
assert.deepEqual(Array.from(t.game.zombies.filter(z=>z.boss),z=>z.skin),[14,13]);
setup(); t.addBoss(1500); assert.equal(t.game.zombies[0].skin,14);
assert.equal(t.game.zombies[0].max,8*6.75*.8);
// Items use a separate random stream, including exact rarity boundaries.
t.setItemRandom(()=>.25); setup(); assert.equal(t.game.nextPickup,90); t.spawnGreen(); assert(Math.abs(t.game.pickups[0].x+.2525)<1e-10); assert.equal(t.game.pickups[0].effect,'power');
for (const [roll,kind] of [[0,'purple'],[.89999,'purple'],[.9,'orange'],[.98999,'orange'],[.99,'red']]) { setup(); t.dropBoss(30,-.2,roll); assert.equal(t.game.pickups.length,1); assert.equal(t.game.pickups[0].kind,kind); assert(Math.abs(t.game.pickups[0].x+.144)<1e-10); assert.equal(t.game.pickups[0].z,30); }
// Fixed rows include an ordinary row and a breakthrough row. Every point is
// clear of both, and changing only item RNG varies both coordinates.
setup(); t.game.gates=[{z:35,options:[t.choices[0](),t.choices[1]()]},{z:83,options:[t.breakOption('power'),t.choices[0]()]}];
let positionSeed=12345; t.setItemRandom(()=>{positionSeed=(1664525*positionSeed+1013904223)>>>0; return positionSeed/4294967296;});
for(let i=0;i<200;i++) t.spawnGreen();
const xs=new Set(), zs=new Set();
for(const item of t.game.pickups) { assert(Math.abs(item.x)>=.12 && Math.abs(item.x)<=.65); assert(item.z>=24 && item.z<=105); const rows=[t.game.lastGateWorld-t.game.distance,...t.game.gates.map(g=>g.z)].sort((a,b)=>a-b); assert(rows.some((row,i)=>i+1<rows.length && item.z>=row+12 && item.z<=rows[i+1]-12), 'pickup is bracketed by adjacent rows'); xs.add(item.x.toFixed(3)); zs.add(item.z.toFixed(3)); }
assert(xs.size>100 && zs.size>100);
for(const z of [0,24,70,105,125]) for(const x of [-.65,-.12,.12,.65]) { const item={x,z,kind:'green'}, p=t.project(x,z), radius=t.pickupRadius(item,p), halfWidth=t.project(1,z).x-400; assert(radius>0 && radius<=halfWidth-Math.abs(p.x-400)); }
// Nearest legal drop stays on the kill-time half and close to the kill.
setup(); t.game.gates=[{z:40,options:[t.breakOption('squad'),t.choices[0]()]},{z:88,options:[t.choices[0](),t.choices[1]()] }];
t.dropBoss(42,-.4,.99); assert.equal(t.game.pickups[0].z,52); assert(Math.abs(t.game.pickups[0].x+.288)<1e-10);
setup(); t.game.distance=1000.3; t.game.lastGateWorld=998.8; t.game.nextGate=5; t.dropBoss(1,.01,.99); assert(Math.abs(t.game.pickups[0].z-10.5)<1e-9); assert.equal(t.game.pickups[0].x,.12);
setup(); t.game.nextGate=5; t.dropBoss(109,1,.99); assert.equal(t.game.pickups[0].z,97); assert.equal(t.game.pickups[0].x,.65);
// A forecast row can spawn up to 0.7 m behind its predicted position.
setup(); t.game.gates=[{z:62,options:[t.choices[0](),t.choices[1]()] }]; t.game.nextGate=5; t.setItemRandom(()=>.999999); for(let i=0;i<50;i++) t.spawnGreen();
for(const item of t.game.pickups) { assert(item.z<=97); assert(109.3-item.z>=12); assert(item.z>=74); }
for (const [roll,stat] of [[0,'squad'],[.34,'power'],[.67,'rate']]) {
  t.setItemRandom(()=>roll); setup(); t.dropBoss(20,.5,.9);
  assert.equal(t.game.pickups[0].stat,stat);
}
t.setItemRandom(()=>.25);
// First foot contact commits a lane while the row is still ahead. Later movement cannot switch it.
setup(); t.game.nextPickup=1e9; t.game.x=-.65; t.update(.05);
const contactGate={z:24,options:[t.choices[0](),t.choices[3]()]};
t.game.gates=[contactGate];
for(let frame=0;frame<60&&!contactGate.done;frame++)t.update(.05);
assert.ok(contactGate.done&&contactGate.z>0,'the front soldier has not crossed the rear line');
assert.equal(contactGate.chosenSide,0);
assert.equal(t.game.squad,13);
t.game.x=.9;
for(let frame=0;frame<30;frame++)t.update(.05);
assert.equal(t.game.squad,13);
assert.equal(t.game.power,1);

setup(); t.game.nextPickup=1e9; t.game.squad=1;
const seamGate={z:8,options:[t.choices[0](),t.choices[3]()]};
t.game.gates=[seamGate];
for(let frame=0;frame<20&&!seamGate.done;frame++)t.update(.05);
assert.equal(seamGate.chosenSide,1,'a central tie follows the right-lane convention');

setup(); t.game.nextPickup=1e9; t.game.x=-.78; t.update(.05);
const touchedPickup={kind:'green',effect:'power',x:-.55,z:13};
t.game.pickups=[touchedPickup,{kind:'green',effect:'rate',x:-.12,z:13}];
for(let frame=0;frame<40&&!touchedPickup.done;frame++)t.update(.05);
assert.ok(touchedPickup.done&&touchedPickup.z>0,'a soldier collects on contact, before crossing');
assert.ok(t.buffMultiplier('power')>1);
for(let frame=0;frame<30;frame++)t.update(.05);
assert.equal(t.game.pickups.length,0);
assert.equal(t.buffMultiplier('rate'),1,'same half without actual overlap is a miss');

setup(); t.game.nextPickup=1e9; t.game.squad=1; t.game.x=-1; t.update(.05);
t.game.pickups=[{kind:'green',effect:'rate',x:.15,z:1}];
t.game.x=1; t.update(.05);
assert.equal(t.buffMultiplier('rate'),1.35,'a fast drag across the pickup still registers contact');
setup(); t.game.nextPickup=1e9; t.game.zombies=[{boss:true,milestone:1500,x:0,z:20,hp:.1,max:1,phase:0}]; t.update(.05); assert.equal(t.game.pickups.length,1); t.update(.05); assert.equal(t.game.pickups.length,1);
setup(); t.game.nextPickup=1e9; t.game.zombies=[{boss:true,x:0,z:.1,hp:1,max:1,phase:0}]; t.update(.05); assert.equal(t.game.pickups.length,0);
// A B C; use B; D fills B; E releases A; F releases C, leaving D.
setup(); const purple = effect => t.collectPickup({kind:'purple',effect});
purple('power'); purple('rate'); purple('power'); t.useSlot(1); purple('rate');
assert.deepEqual(Array.from(t.game.slots, s=>s.sequence),[1,4,3]);
t.game.buffs=[]; purple('rate'); assert.deepEqual(Array.from(t.game.slots,s=>s.sequence),[5,4,3]); assert.equal(t.buffMultiplier('power'),1.65); assert.equal(t.buffMultiplier('rate'),1);
t.game.buffs=[]; purple('rate'); assert.deepEqual(Array.from(t.game.slots,s=>s.sequence),[5,4,6]); assert.equal(t.buffMultiplier('power'),1.65); assert.equal(t.buffMultiplier('rate'),1);
function passChoice(index) { t.passGate({options:[t.choices[index](),t.choices[0]()]},0); }
for (const [stat,floor] of [['squad',21],['power',1.4],['rate',1]]) {
  setup(); Object.assign(t.game,{squad:30,power:4.5,rate:2.6});
  const before={...t.game.floors},caps={...t.game.caps};
  t.collectPickup({kind:'orange',stat});
  assert.deepEqual({...t.game.floors},{...before,[stat]:floor});
  assert.deepEqual({...t.game.caps},caps);
  assert.deepEqual([t.game.squad,t.game.power,t.game.rate],[30,4.5,2.6]);
  t.game.floors[stat]=caps[stat]-.1;
  t.collectPickup({kind:'orange',stat});
  assert.equal(t.game.floors[stat],caps[stat]);
}
setup(); Object.assign(t.game,{squad:30,power:4.5,rate:2.6});
t.game.floors.power=2; t.applyBuff('power','purple');
t.collectPickup({kind:'orange',stat:'power'});
assert.deepEqual({...t.game.floors},{squad:1,power:3.2,rate:.2});
passChoice(12); assert.equal(t.game.power,3.2,'the firepower gate stops at the fixed gold floor');
passChoice(8); assert.equal(t.game.squad,26,'the gold pickup leaves other stats unprotected');
// Gate effects use the same floors for subtraction, division, and mixed choices.
setup(); Object.assign(t.game,{squad:30,power:4,rate:2}); t.game.floors.squad=40;
t.collectPickup({kind:'red'});
assert.deepEqual({...t.game.floors},{squad:40,power:4,rate:2});
passChoice(8); assert.equal(t.game.squad,30, 'below the floor, a gate does not heal');
t.game.squad=45; passChoice(8); assert.equal(t.game.squad,41, 'value above the floor can be lost');
passChoice(11); assert.equal(t.game.squad,40, 'division stops at the floor');
passChoice(6); assert.equal(t.game.power,4, 'mixed gate protects its negative component'); assert.equal(t.game.rate,3.5);
passChoice(10); assert.equal(t.game.rate,2, 'rate division stops at its floor');
setup(); t.game.floors.squad=40; t.game.squad=30; t.game.power=3; t.game.rate=2; t.applyBuff('power','purple'); t.applyBuff('rate','purple'); t.addBoss(1500); const beforeItems=t.game.zombies[0].max; t.collectPickup({kind:'red'}); assert.equal(t.game.floors.squad,40); assert.equal(t.game.floors.power,3); assert.equal(t.game.floors.rate,2); assert.equal(t.game.zombies[0].max,beforeItems); t.game.power=5; assert.equal(t.game.floors.power,3);
setup(); t.game.squad=8; t.collectPickup({kind:'orange',stat:'squad'}); t.game.zombies=[{x:0,z:.1,hp:8,max:8,phase:0}]; t.update(.05); assert.equal(t.game.squad,0); assert.equal(elements.finalDistance.textContent,0, 'combat breach ends the run despite the floor');
setup(); t.game.nextPickup=1e9; t.game.squad=20; t.game.power=2; t.game.rate=2; t.applyBuff('power','green'); t.applyBuff('power','purple'); t.applyBuff('rate','green'); t.applyBuff('rate','purple'); assert.equal(t.buffMultiplier('power'),1.65); assert.equal(t.buffMultiplier('rate'),1.6); t.game.zombies=[{x:0,z:30,hp:100,max:100,phase:0}]; t.update(.05); assert(Math.abs(t.game.zombies[0].hp-(100-20*.65*2*1.65))<1e-9); assert(Math.abs(t.game.fire-.42/3.2)<1e-9); t.addBoss(1500); assert(Math.abs(t.game.zombies.find(z=>z.boss).max-20*2*2*(108/16)*.8)<1e-9);
t.applyBuff('power','green'); assert.equal(t.game.buffs.find(b=>b.effect==='power'&&b.tier==='green').remaining,5); t.update(8.1); assert.equal(t.buffMultiplier('power'),1); assert.equal(t.buffMultiplier('rate'),1);
t.reset(); assert.equal(t.game.pickups.length,0); assert.equal(t.game.slots.filter(Boolean).length,0); assert.equal(t.game.pickupSequence,0); assert.equal(t.game.buffs.length,0); assert.deepEqual({...t.game.floors},{squad:1,power:.2,rate:.2});
console.log('Pickup, inventory, floor, buff and restart checks passed');

// Effective values are capped at use time, shared by damage, cadence and HUD.
setup(); t.game.squad=20; t.game.power=2.3; t.game.rate=2; t.applyBuff('power','purple'); t.applyBuff('rate','purple');
let effectiveEnemy={x:0,z:30,hp:1000,max:1000,phase:0}; t.game.zombies=[effectiveEnemy]; t.update(.05);
assert(Math.abs(effectiveEnemy.hp-(1000-20*.65*3.795))<1e-9);
assert(Math.abs(t.game.fire-.42/3.2)<1e-9);
assert.equal(element('actualStats').textContent,'实际数值　火力 3.795　射速 3.2');
assert.equal(element('power').textContent,'2.3 / 8.0'); assert.equal(element('rate').textContent,'2.0 / 5.0');
assert.equal(element('itemBuffStatus').textContent,'火力 ×1.65 8.0秒\n射速 ×1.60 8.0秒');
setup(); t.game.squad=20; t.game.power=7; t.game.rate=4; t.applyBuff('power','purple'); t.applyBuff('rate','purple');
effectiveEnemy={x:0,z:30,hp:1000,max:1000,phase:0}; t.game.zombies=[effectiveEnemy]; t.update(.05);
assert.equal(effectiveEnemy.hp,1000-20*.65*8); assert.equal(t.game.fire,.42/5);
assert.equal(element('actualStats').textContent,'实际数值　火力 8.0　射速 5.0');
t.addBoss(1500); const lockedBoss=t.game.zombies.find(z=>z.boss); const bossMax=lockedBoss.max;
assert(Math.abs(bossMax-20*7*4*(108/16)*.8)<1e-9);
const lift=t.breakOption('power'); lift.lock=0; lift.damage=400; t.game.x=-.5;
t.update(.01); // Already on the left before the test gate enters contact range.
t.game.gates=[{z:.1,options:[lift,t.choices[0]()]}];
t.game.fire=0; const hpBeforeLift=effectiveEnemy.hp; t.update(.05);
assert.equal(t.game.caps.power,10); assert.equal(t.game.power,7); assert.equal(lockedBoss.max,bossMax);
assert.equal(element('actualStats').textContent,'实际数值　火力 10.0　射速 5.0');
assert.equal(effectiveEnemy.hp,hpBeforeLift-20*.65*10);
setup(); t.game.squad=20; t.game.power=7; t.game.rate=4; t.applyBuff('power','purple'); t.applyBuff('rate','purple'); t.game.x=-.5;
const shotGate=t.breakOption('power'); shotGate.lock=0; t.game.gates=[{z:50,options:[shotGate,t.choices[0]()]}]; t.update(.05);
assert(Math.abs(shotGate.damage-20*.65*8*(.2+.8/(1+.7/400)))<1e-9); assert.equal(t.game.fire,.42/5);
t.game.buffs.forEach(b=>b.remaining=.01); t.game.fire=0; const damageBefore=shotGate.damage; t.update(.05);
assert(Math.abs(shotGate.damage-damageBefore-20*.65*7*(.2+.8/(1+1.4/400)))<1e-9);
assert.equal(t.game.fire,.42/4); assert.equal(element('actualStats').textContent,'实际数值　火力 7.0　射速 4.0'); assert.equal(element('itemBuffStatus').textContent,'');

// Dispatch the installed handler, including numpad-compatible key values.
const press=(key,repeat=false,code='')=>listeners.keydown({key,repeat,code,preventDefault(){}});
t.reset(); t.game.slots[0]={effect:'power',sequence:1}; press('1'); assert(t.game.slots[0], 'start screen ignores digits');
t.start(); for(let i=0;i<3;i++) t.game.slots[i]={effect:i===1?'rate':'power',sequence:i+1};
press('1'); assert.equal(t.game.slots[0],null); assert.equal(t.buffMultiplier('power'),1.65); assert.match(element('itemBuffStatus').textContent,/火力 ×1.65/); assert.equal(element('actualStats').textContent,'实际数值　火力 1.65　射速 1.0');
press('2',true); assert(t.game.slots[1]); press('2',false,'Numpad2'); assert.equal(t.game.slots[1],null); assert.equal(t.buffMultiplier('rate'),1.6);
press('3'); assert.equal(t.game.slots[2],null); const count=t.game.buffs.length; press('3'); assert.equal(t.game.buffs.length,count);
t.game.slots[0]={effect:'power',sequence:4}; t.pause(); press('1'); assert(t.game.slots[0], 'pause ignores digits');
t.start(); t.game.slots[0]={effect:'power',sequence:1}; element('helpDialog').open=true; press('1'); assert(t.game.slots[0], 'help ignores digits'); element('helpDialog').open=false;
t.end(); press('1'); assert(t.game.slots[0], 'game over ignores digits');
console.log('Effective combat, HUD, cap lift, expiry and keyboard checks passed');

// Capture canvas operations, without simulating pixels, layout or browser timing.
{
  const calls=[], drawn=new Set(), nodes={};
  let balance=0;
  const canvasContext=new Proxy({
    createLinearGradient(){return {addColorStop(){}};},
    save(){balance++;},restore(){assert(balance>0);balance--;},
    drawImage(img,...a) {
      assert(a.every(Number.isFinite));
      if(img.src.includes('characters.webp')) {
        const [x,y,width,height]=a, cell=Math.floor(x/256)+5*Math.floor(y/256);
        assert(x%256+width<=256 && y%256+height<=256,'atlas sample confined to a single cell');
        drawn.add(cell); calls.push([cell,...a]);
      }
    },
    fillText(label){calls.push(label);},
    lineTo(x,y){assert(Number.isFinite(x) && Number.isFinite(y));}
  },{get(obj,key){ return obj[key]??(()=>{}); }});
  const mock={
    ...context, Math:Object.create(Math),
    Image:class { complete=true;naturalWidth=1280; },
    document:{getElementById(id){return nodes[id]??={...element(id),getContext(){return canvasContext;},style:{}};}},
    addEventListener(){},innerWidth:390,innerHeight:844
  };
  const exported=fs.readFileSync('game.js','utf8').replace(/\}\)\(\);\s*$/,
    'globalThis.view={draw,start,update,resize,drawCharacter,sharedPhases,addBoss,choices,breakOption,frame,pause,get game(){return game;},get fx(){return fx;},noRolls(fn){skinRandom=itemRandom=fn;}};})();');
  vm.runInNewContext(exported,mock);
  const v=mock.view;
  v.draw(); v.start();
  const g=v.game;
  Object.assign(g,{nextWave:999,nextGate:999,nextPickup:999,squad:8,x:-.4});
  v.addBoss(1500);
  const z=g.zombies[0];
  v.update(.01); assert.equal(nodes.bossTitle.textContent,'BOSS 来袭');
  z.z=42; v.update(.01);
  assert.equal(g.shots[0].kind,'boss');
  assert.equal(z.hitTime,v.fx.time); assert.match(nodes.bossDistance.textContent,/ m.*%/);
  g.gates=[{z:28,options:[v.choices[6](),v.breakOption('power')]}];
  g.pickups=[{kind:'green',x:.43,z:12,effect:'rate'}];
  mock.Math.random=()=>assert.fail('render consumed a combat roll');
  v.noRolls(()=>assert.fail('render consumed a skin or item roll'));
  const snapshot=JSON.stringify(g);
  for(const [width,height] of [[390,844],[844,390],[1280,720]]) {
    mock.innerWidth=width;mock.innerHeight=height;v.resize();
    calls.length=0;v.draw();
    for(const label of ['射速 +1.5','火力 −0.5','火力破限门','锁 30']) assert(calls.includes(label));
    assert.equal(balance,0,'canvas save/restore balance');
  }
  assert.equal(JSON.stringify(g),snapshot);
  for(let skin=0;skin<15;skin++) {
    const pose=phase=>{calls.length=0;v.drawCharacter({x:100,y:200},skin,80,phase);return calls.slice();};
    const first=pose(Math.PI/2),second=pose(-Math.PI/2);
    if(skin<14) {
      assert.notDeepEqual(first,second,'opposite stride changes each biped');
      const frozenPose=phase=>{calls.length=0;v.drawCharacter({x:100,y:200},skin,80,phase,0,0,false,true);return calls.slice();};
      assert.notDeepEqual(frozenPose(Math.PI/2),frozenPose(-Math.PI/2),'shared frozen pose retains leg movement');
    }
  }
  for(const skin of [0,4]) {
    const poses=v.sharedPhases.map(phase=>{calls.length=0;v.drawCharacter({x:100,y:200},skin,80,phase,0,0,false,true);return JSON.stringify(calls);});
    assert.equal(new Set(poses).size,4,'all shared phases have distinct leg geometry');
  }
  assert.equal(drawn.size,15);
  z.z=17; g.fire=99; v.update(.01);assert.equal(nodes.bossTitle.textContent,'BOSS 即将越线');
  z.hp=2.1; z.z=.01; v.update(.01);assert.equal(g.squad,5);
  assert.equal(nodes.bossTitle.textContent,'BOSS 突破　−3 人');assert(v.fx.breach>0);
  v.pause(); const frozen=v.fx.time;v.frame(80);assert.equal(v.fx.time,frozen);
  assert.equal(balance,0);
  console.log('Canvas operation smoke passed for 15 skins, split labels, Boss feedback and pause');
}
