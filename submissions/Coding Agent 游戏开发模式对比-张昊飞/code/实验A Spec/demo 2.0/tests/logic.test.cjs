/* Deterministic acceptance tests run the production scripts, not a second simulation. */
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'),results=[];
function runtime(search='?debug=1&manual=1') {
  const listeners={},elements={},frames=[];
  const element=id=>elements[id]??=( {id,hidden:false,textContent:'',width:960,height:640,style:{width:'',getPropertyValue(name){return this[name]||'';},setProperty(name,value){this[name]=value;}},classList:{toggle(){}},
    addEventListener(type,fn){(listeners[id+':'+type]??=[]).push(fn);},
    getBoundingClientRect(){return {left:0,top:0,width:480,height:320};}} );
  const window={location:{search},devicePixelRatio:1,
    addEventListener(type,fn){(listeners['window:'+type]??=[]).push(fn);},requestAnimationFrame(fn){frames.push(fn);}};
  const document={hidden:false,getElementById:element,addEventListener(type,fn){(listeners['document:'+type]??=[]).push(fn);}};
  const context=vm.createContext({window,document,URLSearchParams,console,Set,Map,Math,JSON});
  const files=['config','geometry','navigation','entities','effects','input','combat','ai','world','art','render','main'];
  for(const file of files) vm.runInContext(fs.readFileSync(path.join(root,'js',file+'.js'),'utf8'),context,{filename:file+'.js'});
  const B=window.BattleGame,nativeCombatRandom=B.Entities.nextCombatRandom; B.Entities.nextCombatRandom=()=>0.99;
  const emit=(target,type,event={})=>(listeners[target+':'+type]||[]).forEach(fn=>fn({code:'',repeat:false,preventDefault(){},...event}));
  return {B,listeners,elements,frames,emit,window,document,nativeCombatRandom};
}
const {B}=runtime(),C=B.Config,G=B.Geometry,E=B.Entities,STEP=C.timings.STEP;
const near=(a,b,tolerance=1e-6)=>assert.ok(Math.abs(a-b)<=tolerance,`${a} != ${b}`);
const same=(a,b)=>assert.deepEqual(JSON.parse(JSON.stringify(a)),JSON.parse(JSON.stringify(b)));
const input=(x=0,y=0,actions=[],aimPos=null)=>({move:{x,y},pressed:new Set(actions),aimPos});
function empty() {const w=E.createWorld(C,C.seed);w.enemies=[];w.wave={phase:'BOSS',waveNumber:3,transitionRemaining:0,spawnPending:false};return w;}
function enemy(w,kind,x,y,stationary=true) {
  const e=E.createEnemy(kind,kind==='boss'?null:1,{x,y},w);
  if(kind==='boss'){e.introUntilTick=0;e.fanRemaining=e.lockRemaining=60;}
  if(stationary){e.moveSpeed=0;e.aiState='CHASE';e.hp=e.maxHp=200;e.attackRemaining=60;if(kind==='boss')e.skillRemaining=60;}
  w.enemies.push(e);return e;
}
function run(w,n,inp=input()) {let result=null;for(let i=0;i<n;i++){result=B.World.update(w,i===0?inp:{...inp,pressed:new Set()},STEP);if(result)break;}return result;}
function test(id,name,fn) {try{fn();results.push({id,name,status:'PASS'});console.log(`PASS ${id} ${name}`);}catch(e){results.push({id,name,status:'FAIL',error:e.stack});console.error(`FAIL ${id} ${name}: ${e.stack}`);}}
function hurt(w,target,amount) {B.Combat.applyDamageEvents(w,[{sourceId:999,attackId:E.id(w),targetId:target.id,amount,hitPos:{...target.pos}}]);}
function playerHit(w,target,amount) {B.Combat.applyDamageEvents(w,[{sourceId:w.player.id,attackId:E.id(w),targetId:target.id,amount,hitPos:{...target.pos}}]);}
function assertLegal(w) {[w.player,...w.enemies].forEach(a=>assert.ok(G.legal(a,a.pos,w.obstacles),`${a.kind} illegal ${JSON.stringify(a.pos)}`));}
function killWave(w) {w.enemies.forEach(e=>hurt(w,e,9999));run(w,1);}

test('A01','straight, normalized diagonal, release',()=>{
  let w=empty();run(w,60,input(1,0));near(w.player.pos.x,340);near(w.player.pos.y,320);const x=w.player.pos.x;run(w,1);near(w.player.pos.x,x);
  w=empty();run(w,60,input(1,1));near(G.distance(w.player.pos,C.player.start),200);near(w.player.pos.x-140,Math.sqrt(20000));
});
test('A02','player wall sliding and all four bounds',()=>{
  const w=empty();w.player.pos={x:360,y:320};run(w,120,input(1,0));near(w.player.pos.x,386);run(w,30,input(1,1));assert.ok(w.player.pos.y>320);assertLegal(w);
  for(const [x,y] of [[0,-1],[-1,0],[0,1],[1,0]]){run(w,700,input(x,y));assertLegal(w);}
});
test('A03','same collision for all enemies',()=>{
  for(const kind of ['melee','ranged','boss']) {const w=empty(),e=enemy(w,kind,360,320,false);for(let i=0;i<120;i++)G.moveActor(e,{x:e.moveSpeed*STEP,y:0},w.obstacles,C.map);assert.ok(e.pos.x<=400-e.halfW);const y=e.pos.y;for(let i=0;i<30;i++)G.moveActor(e,{x:e.moveSpeed*STEP/Math.SQRT2,y:e.moveSpeed*STEP/Math.SQRT2},w.obstacles,C.map);assert.ok(e.pos.y>y);assertLegal(w);}
});
test('A04','A* around obstacle and occluded short-range Boss',()=>{
  for(const fixture of [{kind:'melee',e:{x:780,y:320},p:{x:300,y:320},steps:720,range:42},{kind:'boss',e:{x:418,y:182},p:{x:386,y:216},steps:180,range:52}]){
    const w=empty();w.player.pos=fixture.p;const e=enemy(w,fixture.kind,fixture.e.x,fixture.e.y,false);e.visionRadius=600;e.attackRemaining=60;e.skillRemaining=60;e.introUntilTick=0;e.fanRemaining=e.lockRemaining=60;
    for(let i=0;i<fixture.steps;i++){run(w,1);assertLegal(w);}assert.ok(G.distance(e.pos,w.player.pos)<=fixture.range+1e-6,JSON.stringify(e.pos));assert.ok(G.hasLineOfSight(e.pos,w.player.pos,w.obstacles));
  }
});
test('A05','sector and full circle hit once per target',()=>{
  for(const action of ['meleeBasic','meleeSkill']){const w=empty();w.player.pos={x:200,y:320};const targets=[[250,320],[200,380],[310,320]].map(([x,y])=>enemy(w,'melee',x,y));run(w,7,input(0,0,[action]));assert.deepEqual(targets.map(e=>e.hp),action==='meleeBasic'?[182,200,200]:[154,154,154]);run(w,20);assert.deepEqual(targets.map(e=>e.hp),action==='meleeBasic'?[182,200,200]:[154,154,154]);}
});
test('A06','single bullet, direction locked',()=>{
  for(const [action,damage] of [['rangedBasic',14],['rangedSkill',58]]) {const w=empty();w.player.pos={x:200,y:320};const e=enemy(w,'melee',300,320);run(w,action==='rangedBasic'?1:13,input(0,0,[action]));assert.equal(w.projectiles.length,1);run(w,39,input(0,0,[],{x:0,y:320}));near(e.hp,200-damage);assert.equal(w.projectiles.length,0);}
});
test('A07','independent cooldowns; failed attack does not reset',()=>{
  const w=empty();run(w,1,input(0,0,['meleeSkill']));near(w.player.cooldowns.meleeSkill,3.8);run(w,1,input(0,0,['meleeSkill','meleeBasic','rangedBasic','rangedSkill']));near(w.player.cooldowns.meleeSkill,3.8-STEP);assert.equal(w.projectiles.length,0);run(w,20);run(w,1,input(0,0,['rangedBasic']));assert.equal(w.projectiles.length,1);assert.ok(w.player.cooldowns.meleeSkill>0);run(w,206);near(w.player.cooldowns.meleeSkill,0);run(w,1,input(0,0,['meleeSkill']));near(w.player.cooldowns.meleeSkill,3.8);
});
test('A08','all attacks occluded; exact radius and angle edges',()=>{
  for(const action of ['rangedBasic','rangedSkill']) {const w=empty();w.player.pos={x:380,y:320};const e=enemy(w,'melee',580,320);run(w,60,input(0,0,[action]));near(e.hp,200);assert.equal(w.projectiles.length,0);}
  for(const action of ['meleeBasic','meleeSkill']) {const w=empty();w.player.pos={x:386,y:225};const e=enemy(w,'melee',425,184);run(w,7,input(0,0,[action],e.pos));near(e.hp,200);}
  for(const [radius,angle,expected] of [[74,0,182],[74.1,0,200],[60,50,182],[60,50.1,200]]) {const w=empty();w.player.pos={x:200,y:320};const a=angle*Math.PI/180,e=enemy(w,'melee',200+radius*Math.cos(a),320+radius*Math.sin(a));run(w,4,input(0,0,['meleeBasic']));near(e.hp,expected);}
  for(const radius of [128,128.1]) {const w=empty();w.player.pos={x:200,y:320};const e=enemy(w,'melee',200+radius,320);run(w,7,input(0,0,['meleeSkill']));near(e.hp,radius===128?154:200);}
});
test('A09','first collision, wall ties, muzzle wall, boundary, long sweep',()=>{
  let w=empty();w.player.pos={x:200,y:320};let a=enemy(w,'melee',260,320),b=enemy(w,'melee',320,320);a.hp=b.hp=10;run(w,30,input(0,0,['rangedBasic']));near(a.hp,0);near(b.hp,10);
  w=empty();w.player.pos={x:380,y:205};a=enemy(w,'melee',416,184);run(w,10,input(0,0,['rangedBasic']));near(a.hp,200);
  for(const action of ['rangedBasic','rangedSkill']) {w=empty();w.player.pos={x:386,y:320};run(w,20,input(0,0,[action]));assert.equal(w.projectiles.length,0);}
  w=empty();w.player.pos={x:946,y:100};run(w,1,input(0,0,['rangedBasic']));assert.equal(w.projectiles.length,1);run(w,1);assert.equal(w.projectiles.length,0);
  near(G.sweepAabb({x:0,y:100},{x:500,y:100},5,5,{x:100,y:90,width:10,height:20}).t,0.19);
});
test('A10','HP bounds and enemy cleanup (visual bars checked in browser)',()=>{
  const w=empty();for(const kind of ['melee','ranged','boss'])enemy(w,kind,200,100);hurt(w,w.player,3.25);near(w.player.hp,146.75);w.enemies.forEach(e=>hurt(w,e,10));assert.ok(w.enemies.every(e=>e.hp===190));w.enemies.forEach(e=>hurt(w,e,1000));run(w,1);assert.equal(w.enemies.length,0);
});
test('A11','drop threshold, ID order, once only; no Boss RNG',()=>{
  const w=empty(),a=enemy(w,'melee',200,100),b=enemy(w,'ranged',700,100);w.enemies.reverse();hurt(w,a,999);hurt(w,b,999);
  const original=E.nextRandom,values=[0.2999,0.3];let calls=0;E.nextRandom=()=>{calls++;return values.shift();};
  try{run(w,1);assert.equal(w.pickups.length,1);near(w.pickups[0].pos.x,200);run(w,120);assert.equal(calls,2);const boss=enemy(w,'boss',700,100);hurt(w,boss,999);run(w,1);assert.equal(calls,2);}finally{E.nextRandom=original;}
});
test('A12','healing cap, full-health preservation, pack ID order',()=>{
  const w=empty();w.player.hp=140;w.pickups=[E.healthPack(w,w.player.pos),E.healthPack(w,w.player.pos)];const second=w.pickups[1].id;w.pickups.reverse();run(w,1);near(w.player.hp,150);assert.equal(w.pickups.length,1);assert.equal(w.pickups[0].id,second);w.player.pos.x+=80;run(w,1);w.player.hp=100;w.player.pos.x-=80;run(w,1);near(w.player.hp,125);assert.equal(w.pickups.length,0);
});
test('A13','lethal damage cannot be healed; actual overkill text',()=>{
  const w=empty();w.player.hp=8;w.pickups.push(E.healthPack(w,w.player.pos));const e=enemy(w,'melee',170,320);B.Combat.createEnemyAttack(w,e,'enemyMeleeBasic');w.attacks[0].phaseUntilTick=1;assert.equal(run(w,1),'DEFEAT');near(w.player.hp,0);assert.equal(w.pickups.length,1);near(w.effects.find(f=>f.kind==='damage').amount,8);
});
test('A14','melee chases, attacks every 60 steps, no contact damage',()=>{
  const w=empty(),e=enemy(w,'melee',340,320,false);let step=0;while(w.player.hp===150&&step<300){run(w,1);step++;}assert.ok(step<300);assert.ok(G.distance(e.pos,w.player.pos)<=42);near(w.player.hp,140);run(w,59);near(w.player.hp,140);run(w,1);near(w.player.hp,130);run(w,60);near(w.player.hp,120);
});
test('A15','ranged distance band, cooldown and exact 300 shot limit',()=>{
  for(const x of [420,340,240]) {const w=empty();w.player.pos={x:140,y:100};const e=enemy(w,'ranged',x,100,false);run(w,240);assert.ok(G.distance(e.pos,w.player.pos)>=179&&G.distance(e.pos,w.player.pos)<=221);}
  for(const dist of [300,301]) {const w=empty();w.player.pos={x:140,y:100};const e=enemy(w,'ranged',140+dist,100);e.attackRemaining=0;run(w,1);assert.equal(w.attacks.length,dist===300?1:0);if(dist===300){near(e.attackRemaining,1.4);run(w,15);assert.equal(w.projectiles.length,1);run(w,69);near(e.attackRemaining,1.4);}}
});
test('A16','ranged wall detour and persistent boundary retreat',()=>{
  for(const [ep,pp,steps] of [[{x:780,y:320},{x:380,y:320},720],[{x:16,y:100},{x:116,y:100},240]]){
    const w=empty();w.player.pos=pp;const e=enemy(w,'ranged',ep.x,ep.y,false);e.visionRadius=600;e.attackRemaining=60;
    for(let i=0;i<steps;i++){run(w,1);assertLegal(w);}const d=G.distance(e.pos,w.player.pos);assert.ok(d>=179.99&&d<=220.01,`${d} ${JSON.stringify(e.pos)}`);assert.ok(G.hasLineOfSight(e.pos,w.player.pos,w.obstacles));
  }
});
test('A17','all enemy types return uninterrupted then heal at home',()=>{
  for(const kind of ['melee','ranged','boss']){const w=empty();w.player.pos={x:900,y:100};const e=enemy(w,kind,300,100,false);e.hp=10;e.spawnPos={x:140,y:100};e.aiState='CHASE';e.attackRemaining=60;if(kind==='boss')e.skillRemaining=60;
    run(w,1);assert.equal(e.aiState,'RETURN');near(e.hp,10);w.player.pos={x:340,y:100};let n=0;while(e.aiState==='RETURN'&&n++<300){run(w,1);near(e.hp,10);assert.equal(w.attacks.length+w.projectiles.length,0);}assert.equal(e.aiState,'REST');near(e.pos.x,140);w.player.pos={x:900,y:100};run(w,60);near(e.hp,10+C[kind].healRate);run(w,1800);near(e.hp,e.maxHp);assert.equal(e.aiState,'IDLE');}
});
test('A18','REST reacquisition and inclusive vision independent of walls',()=>{
  for(const kind of ['melee','ranged','boss']) {
    let w=empty();w.player.pos={x:200,y:100};let e=enemy(w,kind,140,100);e.aiState='REST';e.hp=10;run(w,1);assert.equal(e.aiState,'CHASE');near(e.hp,10);
    for(const extra of [0,0.1]) {w=empty();e=enemy(w,kind,140,100);e.spawnPos={x:60,y:100};w.player.pos={x:140+e.visionRadius+extra,y:100};run(w,1);assert.equal(e.aiState,extra===0?'CHASE':'RETURN');}
  }
  const w=empty();w.player.pos={x:380,y:320};const e=enemy(w,'ranged',580,320);run(w,1);assert.equal(e.aiState,'CHASE');
});
test('A19','first wave clear, exactly 120-step intermission',()=>{
  const w=E.createWorld();w.enemies.slice(1).forEach(e=>hurt(w,e,999));run(w,1);assert.equal(w.wave.phase,'NORMAL');hurt(w,w.enemies[0],999);run(w,1);assert.equal(w.wave.phase,'INTERMISSION');near(w.wave.transitionRemaining,2);run(w,119);assert.equal(w.enemies.length,0);run(w,1);assert.equal(w.wave.waveNumber,2);assert.equal(w.enemies.length,6);same(w.enemies.map(e=>e.maxHp),[50,40,65,52,50,40]);assert.ok(w.enemies.every(e=>e.aiState==='IDLE'&&e.attackRemaining===C.attacks[C[e.kind].attackId].cooldown));
});
test('A20','third wave exactly once and no player reset',()=>{
  const w=E.createWorld();killWave(w);run(w,120);w.player.pos={x:140,y:400};w.player.hp=123;w.player.cooldowns.meleeSkill=4;killWave(w);const hp=w.player.hp;run(w,120);assert.equal(w.enemies.length,8);assert.equal(w.wave.waveNumber,3);same(w.enemies.map(e=>e.maxHp),[60,50,78,65,78,65,60,50]);near(w.player.pos.y,400);near(w.player.hp,hp);near(w.player.cooldowns.meleeSkill,4-121*STEP);w.enemies.forEach(e=>{e.moveSpeed=0;e.attackRemaining=60;e.specialRemaining=60;});run(w,120);assert.equal(w.enemies.length,8);
});
test('A21','third wave clears attacks, keeps packs, one Boss only',()=>{
  const w=E.createWorld();killWave(w);run(w,120);killWave(w);run(w,120);w.pickups=[E.healthPack(w,{x:100,y:100}),E.healthPack(w,{x:120,y:100})];
  B.Combat.tryPlayerAttack(w,'rangedBasic');B.Combat.createEnemyAttack(w,w.enemies.find(e=>e.kind==='ranged'),'enemyRangedBasic');B.Combat.createEnemyAttack(w,w.enemies[0],'enemyMeleeBasic');w.attacks[0].phaseUntilTick=w.tick+180;
  const original=E.nextRandom;E.nextRandom=()=>1;try{killWave(w);}finally{E.nextRandom=original;}
  assert.equal(w.projectiles.length,0);assert.equal(w.attacks.filter(a=>!a.resolved).length,0);assert.equal(w.pickups.length,2);run(w,120);assert.equal(w.enemies.length,1);assert.equal(w.enemies[0].kind,'boss');near(w.enemies[0].hp,600);assert.equal(w.wave.phase,'BOSS');
});
test('A22','paused intermission does not advance',()=>{
  const r=runtime(),{B:b}=r;b.Game.handleCommand('START');const w=b.Game.session.world;w.enemies.forEach(e=>e.hp=0);b.test.step(1);b.test.step(30);b.Game.handleCommand('TOGGLE_PAUSE');const before=JSON.stringify(b.test.snapshot());b.test.step(300);assert.equal(JSON.stringify(b.test.snapshot()),before);b.Game.handleCommand('RESUME');b.test.step(89);assert.equal(w.enemies.length,0);b.test.step(1);assert.equal(w.enemies.length,6);
});
test('A23','Boss slam priority, fixed origin, 45 ticks, dodge, once only',()=>{
  for(const dodge of [false,true]) {const w=empty();w.player.pos={x:200,y:320};const e=enemy(w,'boss',300,320,false);e.skillRemaining=e.attackRemaining=0;run(w,1);assert.equal(w.attacks.length,1);assert.equal(w.attacks[0].definitionId,'bossSlam');near(w.attacks[0].windupRemaining,0.75);const origin={...w.attacks[0].origin};if(dodge)w.player.pos={x:140,y:320};run(w,44);near(w.player.hp,150);same(w.attacks[0].origin,origin);run(w,1);near(w.player.hp,dodge?150:120);run(w,15);near(w.player.hp,dodge?150:120);}
});
test('A24','Boss windup pauses, early death cancels future slam',()=>{
  const r=runtime(),b=r.B;b.Game.handleCommand('START');const w=empty(),e=enemy(w,'boss',240,320,false);e.skillRemaining=0;b.Game.session.world=w;b.test.step(1);b.test.step(18);b.Game.handleCommand('TOGGLE_PAUSE');const before=JSON.stringify(b.test.snapshot());b.test.step(300);assert.equal(JSON.stringify(b.test.snapshot()),before);b.Game.handleCommand('RESUME');b.test.step(26);near(w.player.hp,150);b.test.step(1);near(w.player.hp,120);
  const w2=empty();w2.player.pos={x:200,y:320};const e2=enemy(w2,'boss',300,320,false);e2.skillRemaining=0;run(w2,1);run(w2,42);e2.hp=14;run(w2,1,input(0,0,['rangedBasic']));w2.projectiles[0].pos={x:270,y:320};assert.equal(run(w2,1),'VICTORY');near(w2.player.hp,150);assert.equal(w2.attacks.length,0);
});
test('A25','Boss death victory; terminal freeze via standard scheduler',()=>{
  const r=runtime(),b=r.B;b.Game.handleCommand('START');const w=b.Game.session.world;w.enemies=[];w.wave.phase='BOSS';const e=b.Entities.createEnemy('boss',null,{x:240,y:320},w);e.hp=20;e.moveSpeed=0;e.attackRemaining=e.skillRemaining=e.fanRemaining=e.lockRemaining=60;e.introUntilTick=0;w.enemies.push(e);r.emit('window','keydown',{code:'KeyR'});b.test.step(7);assert.equal(b.Game.session.state,'VICTORY');assert.equal(w.wave.phase,'COMPLETE');const before=JSON.stringify(b.test.snapshot());r.emit('window','keydown',{code:'KeyE'});b.test.step(600);assert.equal(JSON.stringify(b.test.snapshot()),before);assert.equal(r.elements['status-title'].textContent,'胜利');
});
test('A26','defeat from melee, projectile, Boss basic and slam',()=>{
  for(const kind of ['melee','ranged','bossBasic','bossSlam']) {
    const w=empty();w.player.pos={x:200,y:320};w.player.hp=1;const e=enemy(w,kind.startsWith('boss')?'boss':kind,230,320);e.attackRemaining=0;
    if(kind==='bossSlam')e.skillRemaining=0;
    const result=run(w,60);assert.equal(result,'DEFEAT',kind);near(w.player.hp,0);assert.equal(w.attacks.length+w.projectiles.length,0);
  }
});
test('A27','same-step double death independent of two-event input order',()=>{
  for(const reverse of [false,true]) {
    const w=empty();w.player.pos={x:200,y:320};w.player.hp=30;const e=enemy(w,'boss',300,320,false);e.hp=14;B.Combat.createEnemyAttack(w,e,'bossSlam');w.attacks[0].phaseUntilTick=1;B.Combat.tryPlayerAttack(w,'rangedBasic');B.Combat.collectHits(w,STEP);w.projectiles[0].pos={x:270,y:320};
    const original=B.Combat.applyDamageEvents;let eventCount=0;
    B.Combat.applyDamageEvents=(world,events)=>{eventCount=events.length;if(reverse)events.reverse();return original(world,events);};
    try{assert.equal(run(w,1),'DEFEAT');assert.equal(eventCount,2);near(w.player.hp,0);near(e.hp,0);}finally{B.Combat.applyDamageEvents=original;}
  }
});
test('A28','actual damage text, 42-tick lifetime, red reset and zero damage',()=>{
  const w=empty();hurt(w,w.player,10);near(w.redFlashRemaining,0.18);run(w,5);hurt(w,w.player,10);near(w.redFlashRemaining,0.18);const len=w.effects.length;hurt(w,w.player,0);assert.equal(w.effects.length,len);run(w,37);assert.equal(w.effects.length,1);run(w,5);assert.equal(w.effects.length,0);near(w.redFlashRemaining,0);
});
test('A29','feedback and red flash freeze with whole world',()=>{
  const r=runtime(),b=r.B;b.Game.handleCommand('START');const w=b.Game.session.world;b.Combat.applyDamageEvents(w,[{sourceId:9,attackId:99,targetId:w.player.id,amount:4,hitPos:{...w.player.pos}}]);b.Game.handleCommand('PAUSE');const before=JSON.stringify(b.test.snapshot());b.test.step(300);assert.equal(JSON.stringify(b.test.snapshot()),before);b.Game.handleCommand('RESUME');b.test.step(1);near(w.redFlashRemaining,0.18-STEP);
});
test('A30','all world fields freeze in combat, return, REST, cast, intermission',()=>{
  for(const scene of ['combat','return','rest','cast','intermission']) {
    const r=runtime(),b=r.B;b.Game.handleCommand('START');const w=b.Game.session.world;
    if(scene==='combat'){for(const id of Object.keys(w.player.cooldowns)) b.Combat.tryPlayerAttack(w,id);}
    if(scene==='return'||scene==='rest'){w.enemies[0].aiState=scene==='return'?'RETURN':'REST';w.enemies[0].hp=10;}
    if(scene==='cast'){w.enemies=[];const e=b.Entities.createEnemy('boss',null,{x:240,y:320},w);w.enemies.push(e);b.Combat.createEnemyAttack(w,e,'bossSlam');}
    if(scene==='intermission'){w.enemies.forEach(e=>e.hp=0);b.test.step(1);}
    r.emit('window','keydown',{code:'KeyP'});const before=JSON.stringify(b.test.snapshot());b.test.step(300);assert.equal(JSON.stringify(b.test.snapshot()),before,scene);
  }
});
test('A31','pause discards held, pressed and mouse; resume consumes no stale input',()=>{
  const r=runtime(),b=r.B;b.Game.handleCommand('START');r.emit('window','keydown',{code:'KeyD'});r.emit('window','keydown',{code:'KeyP'});const before=JSON.stringify(b.test.snapshot());r.emit('window','keydown',{code:'KeyE'});r.emit('window','keydown',{code:'KeyW'});r.emit('arena','mousemove',{currentTarget:r.elements.arena,clientX:10,clientY:10});assert.equal(JSON.stringify(b.test.snapshot()),before);b.Game.handleCommand('RESUME');b.test.step(1);near(b.Game.session.world.player.pos.x,140);near(b.Game.session.world.player.pos.y,320);assert.equal(b.Game.session.world.projectiles.length,0);assert.equal(b.Game.session.world.tick,1);
});
test('A32','blur and hidden pause, focus does not resume',()=>{
  const r=runtime(),b=r.B;b.Game.handleCommand('START');r.emit('window','blur');assert.equal(b.Game.session.state,'PAUSED');r.emit('window','focus');assert.equal(b.Game.session.state,'PAUSED');b.Game.handleCommand('RESUME');r.document.hidden=true;r.emit('document','visibilitychange');assert.equal(b.Game.session.state,'PAUSED');r.document.hidden=false;r.emit('document','visibilitychange');assert.equal(b.Game.session.state,'PAUSED');
});
test('A33','repeat P ignored, P ineffective in tutorial and terminals',()=>{
  const r=runtime(),b=r.B;r.emit('window','keydown',{code:'KeyP'});assert.equal(b.Game.session.state,'TUTORIAL');b.Game.handleCommand('START');r.emit('window','keydown',{code:'KeyP'});for(let i=0;i<10;i++)r.emit('window','keydown',{code:'KeyP',repeat:true});assert.equal(b.Game.session.state,'PAUSED');r.emit('window','keyup',{code:'KeyP'});r.emit('window','keydown',{code:'KeyP'});assert.equal(b.Game.session.state,'PLAYING');for(const s of ['VICTORY','DEFEAT']){b.Game.session.state=s;r.emit('window','keydown',{code:'KeyP'});assert.equal(b.Game.session.state,s);}
});
test('A34','restart replaces entire world and matches clean initial state',()=>{
  const r=runtime(),b=r.B;b.Game.handleCommand('START');const pristine=JSON.stringify(b.test.snapshot().world),old=b.Game.session.world;b.test.step(300);old.player.hp=1;old.pickups.push(b.Entities.healthPack(old,old.player.pos));b.Game.handleCommand('PAUSE');b.Game.handleCommand('RESTART');assert.notEqual(old,b.Game.session.world);assert.equal(JSON.stringify(b.test.snapshot().world),pristine);assert.equal(b.Game.session.state,'PLAYING');assert.equal(b.Input.state.held.size,0);
});
test('A35','restart buttons and N in all allowed states only',()=>{
  const r=runtime(),b=r.B;b.Game.handleCommand('START');const first=b.Game.session.world;r.emit('window','keydown',{code:'KeyN'});assert.equal(b.Game.session.world,first);
  for(const state of ['PAUSED','VICTORY','DEFEAT'])for(const route of ['key','button']){b.Game.session.state=state;route==='key'?r.emit('window','keydown',{code:'KeyN'}):r.emit('restart','click');assert.equal(b.Game.session.state,'PLAYING');near(b.Game.session.world.player.hp,150);assert.equal(b.Game.session.world.enemies.length,4);}
});
test('A36','ten restarts do not add listeners or rAF; one key creates one shot',()=>{
  const r=runtime(),b=r.B;b.Game.handleCommand('START');const counts=Object.fromEntries(Object.entries(r.listeners).map(([k,v])=>[k,v.length]));for(let i=0;i<10;i++){b.Game.handleCommand('PAUSE');b.Game.handleCommand('RESTART');}assert.deepEqual(Object.fromEntries(Object.entries(r.listeners).map(([k,v])=>[k,v.length])),counts);assert.equal(r.frames.length,1);r.emit('window','keydown',{code:'KeyE'});b.test.step(1);assert.equal(b.Game.session.world.projectiles.length,1);r.emit('window','keydown',{code:'KeyD'});b.test.step(60);near(b.Game.session.world.player.pos.x,340);
});
test('A37','tutorial has null world and ignores all game inputs',()=>{
  const r=runtime(),b=r.B;for(const code of ['KeyW','KeyQ','KeyE','KeyR','KeyF','KeyP','KeyN'])r.emit('window','keydown',{code});b.test.step(600);assert.equal(b.Game.session.state,'TUTORIAL');assert.equal(b.Game.session.world,null);
});
test('A38','start idempotent and CSS-scaled mouse coordinates',()=>{
  const r=runtime(),b=r.B;r.emit('start','click');const w=b.Game.session.world;r.emit('start','click');assert.equal(b.Game.session.world,w);assert.equal(w.enemies.length,4);assert.equal(r.elements.overlay.hidden,true);r.emit('arena','mousemove',{currentTarget:r.elements.arena,clientX:480,clientY:320});b.test.step(1);const u=G.unit({x:960-140,y:640-320});near(w.player.facing.x,u.x);near(w.player.facing.y,u.y);
});
test('A39','Q/E/R/F preserve action order; R never restarts, N only restarts allowed states',()=>{
  const r=runtime(),b=r.B;b.Game.handleCommand('START');const w=b.Game.session.world;
  for(const code of ['KeyQ','KeyE','KeyR','KeyF'])r.emit('window','keydown',{code});
  b.test.step(1);assert.equal(b.Game.session.world,w);
  same(w.attacks.map(a=>a.definitionId),['meleeBasic']);
  assert.equal(w.projectiles.length,0);
  const created=[...w.attacks.map(a=>({id:a.id,action:a.definitionId})),...w.projectiles.map(p=>({id:p.id,action:p.attackDefinitionId}))].sort((a,b)=>a.id-b.id);
  same(created.map(a=>a.action),['meleeBasic']);
  const before=w.nextId;r.emit('window','keydown',{code:'KeyR',repeat:true});b.test.step(1);assert.equal(w.nextId,before);
  r.emit('window','keydown',{code:'KeyN'});assert.equal(b.Game.session.world,w);
  b.Game.handleCommand('PAUSE');const frozen=JSON.stringify(b.test.snapshot());
  for(const code of ['KeyQ','KeyE','KeyR','KeyF'])r.emit('window','keydown',{code});
  assert.equal(JSON.stringify(b.test.snapshot()),frozen);r.emit('window','keydown',{code:'KeyN'});
  assert.notEqual(b.Game.session.world,w);assert.equal(b.Game.session.state,'PLAYING');
  for(const state of ['VICTORY','DEFEAT']){b.Game.session.state=state;r.emit('window','keydown',{code:'KeyR'});assert.equal(b.Game.session.state,state);r.emit('window','keydown',{code:'KeyN'});assert.equal(b.Game.session.state,'PLAYING');}
});
test('A40','real E/F projectiles wake all three enemy kinds outside vision and provoke retaliation',()=>{
  for(const kind of ['melee','ranged','boss'])for(const action of ['rangedBasic','rangedSkill']) {
    const w=empty();w.player.pos={x:140,y:100};const e=enemy(w,kind,830,100,false);e.hp=e.maxHp=200;
    assert.ok(G.distance(e.pos,w.player.pos)>e.visionRadius);run(w,60);assert.equal(e.aiState,'IDLE');near(e.pos.x,830);
    run(w,1,input(0,0,[action]));let ticks=1;
    while(e.hp===200&&ticks++<125)run(w,1);
    near(e.hp,action==='rangedBasic'?186:142);near(e.alertRemaining,6);
    const oldX=e.pos.x;run(w,1);assert.equal(e.aiState,'CHASE');assert.ok(e.pos.x<oldX);
    let guard=0;while(w.player.hp===150&&guard++<900){run(w,1);assertLegal(w);}
    assert.ok(w.player.hp<150,`${kind}/${action} never retaliated`);assert.ok(e.hp<=186);
  }
});
test('A41','alert refresh, RETURN/REST interruption, zero/lethal/missed hits and intact Boss cast',()=>{
  for(const kind of ['melee','ranged','boss'])for(const state of ['RETURN','REST']) {
    const w=empty();w.player.pos={x:140,y:100};const e=enemy(w,kind,740,100,false);e.aiState=state;e.hp=e.maxHp=200;e.spawnPos={x:900,y:100};
    playerHit(w,e,15);near(e.alertRemaining,6);run(w,60);assert.equal(e.aiState,'CHASE');assert.ok(e.pos.x<740);near(e.hp,185);near(e.alertRemaining,5);
    playerHit(w,e,1);near(e.alertRemaining,6);near(e.hp,184);run(w,1);near(e.alertRemaining,6-STEP);
  }
  let w=empty();w.player.pos={x:140,y:100};let e=enemy(w,'melee',740,100,false);
  playerHit(w,e,0);near(e.alertRemaining,0);hurt(w,e,1);near(e.alertRemaining,0);playerHit(w,e,999);near(e.alertRemaining,0);run(w,1);assert.equal(w.enemies.length,0);
  w=empty();w.player.pos={x:380,y:320};e=enemy(w,'boss',580,320,false);run(w,60,input(0,0,['rangedSkill']));near(e.hp,600);near(e.alertRemaining,0);
  w=empty();w.player.pos={x:140,y:100};e=enemy(w,'boss',740,100,false);B.Combat.createEnemyAttack(w,e,'bossSlam');const castId=e.castingAttackId;playerHit(w,e,15);run(w,18);assert.equal(e.castingAttackId,castId);near(e.pos.x,740);run(w,27);assert.equal(e.castingAttackId,castId);run(w,21);assert.equal(e.aiState,'CHASE');assert.ok(e.pos.x<740);
});
test('A42','alert expires on step 360, freezes through pause, resets on restart',()=>{
  const w=empty();w.player.pos={x:140,y:100};const e=enemy(w,'boss',740,100);e.spawnPos={x:900,y:100};playerHit(w,e,15);run(w,359);assert.equal(e.aiState,'CHASE');near(e.alertRemaining,STEP);run(w,1);near(e.alertRemaining,0);assert.equal(e.aiState,'RETURN');
  const r=runtime(),b=r.B;b.Game.handleCommand('START');const world=b.Game.session.world,monster=world.enemies[0];
  b.Combat.applyDamageEvents(world,[{sourceId:world.player.id,attackId:900,targetId:monster.id,amount:1,hitPos:{...monster.pos}}]);
  r.emit('window','keydown',{code:'KeyP'});const frozen=JSON.stringify(b.test.snapshot());b.test.step(300);assert.equal(JSON.stringify(b.test.snapshot()),frozen);near(monster.alertRemaining,6);
  b.Game.handleCommand('RESUME');b.test.step(1);near(monster.alertRemaining,6-STEP);b.Game.handleCommand('PAUSE');r.emit('window','keydown',{code:'KeyN'});assert.ok(b.Game.session.world.enemies.every(e=>e.alertRemaining===0));
});
test('EX01','spawn fallback, separate spawn position, deterministic seed',()=>{
  const w=empty();w.wave.phase='NORMAL';w.wave.waveNumber=1;w.player.pos={x:60,y:60};E.spawnStage(w);assert.equal(w.enemies.length,4);assert.ok(w.enemies.every(e=>G.distance(e.pos,w.player.pos)>=120));assertLegal(w);const e=w.enemies[0],home={...e.spawnPos};e.pos.x+=1;same(e.spawnPos,home);const a=E.createWorld(),b=E.createWorld();for(let i=0;i<30;i++)near(E.nextRandom(a),E.nextRandom(b));
});
test('EX02','fixed seed production end-to-end via actual attacks',()=>{
  const w=E.createWorld();let result=null,steps=0,stages=new Set(),actions=new Set();
  // Test driver chooses legal positions and attacks; no direct HP changes or forced wave advancement.
  while(!result&&steps<12000) {
    stages.add(w.wave.phase+':'+w.wave.waveNumber);
    const e=w.enemies[0];let inp=input();
    if(e){const positions=[{x:e.pos.x-50,y:e.pos.y},{x:e.pos.x+50,y:e.pos.y},{x:e.pos.x,y:e.pos.y-50},{x:e.pos.x,y:e.pos.y+50}];const pos=positions.find(p=>G.legal(w.player,p,w.obstacles)&&G.hasLineOfSight(p,e.pos,w.obstacles));if(pos)w.player.pos=pos;
      const ready=['rangedSkill','meleeSkill','meleeBasic','rangedBasic'].filter(id=>w.player.cooldowns[id]===0).slice(0,1);ready.forEach(a=>actions.add(a));inp=input(0,0,ready,{...e.pos});const threat=B.Combat.busy(w,e);if(threat&&!threat.resolved&&threat.phaseUntilTick-w.tick<=7)inp.dashPressed=true;}
    result=B.World.update(w,inp,STEP);assertLegal(w);steps++;
  }
  assert.equal(result,'VICTORY');assert.equal(actions.size,4);assert.ok(stages.has('NORMAL:1')&&stages.has('NORMAL:2')&&stages.has('NORMAL:3')&&stages.has('BOSS:3'));console.log('  end-to-end ticks:',steps,'player HP:',w.player.hp);
});
test('EX03','factory failure reports error and pauses without partial new world',()=>{
  const r=runtime(),b=r.B,original=b.Entities.createWorld,originalLog=console.error;
  b.Entities.createWorld=()=>{throw new Error('配置错误：找不到合法出生点');};console.error=()=>{};
  try {b.Game.handleCommand('START');assert.equal(b.Game.session.state,'PAUSED');assert.equal(b.Game.session.world,null);assert.equal(r.elements.error.hidden,false);b.Game.handleCommand('RESUME');assert.equal(b.Game.session.state,'PAUSED');}
  finally {b.Entities.createWorld=original;console.error=originalLog;}
  b.Game.handleCommand('RESTART');assert.equal(b.Game.session.state,'PLAYING');assert.equal(b.Game.session.world.enemies.length,4);assert.equal(r.elements.error.hidden,true);
});
require('./advanced-cases.cjs')({B,C,G,E,STEP,runtime,empty,enemy,run,input,test,near,same,hurt,playerHit,assertLegal,killWave});
fs.mkdirSync(path.join(root,'test-results','advanced'),{recursive:true});
fs.writeFileSync(path.join(root,'test-results','advanced','logic-results.json'),JSON.stringify({date:new Date().toISOString(),results},null,2));
console.log(`${results.filter(r=>r.status==='PASS').length}/${results.length} passed`);
if(results.some(r=>r.status==='FAIL'))process.exitCode=1;
