import assert from 'node:assert/strict';
import { readFileSync,writeFileSync } from 'node:fs';
import { loadGame,createStorage } from './vm-harness.mjs';
const plain=v=>JSON.parse(JSON.stringify(v)),distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
const results=[];function test(name,fn){try{fn();results.push({name,pass:true});console.log('PASS '+name)}catch(error){results.push({name,pass:false,error:error.stack});console.log('FAIL '+name+': '+error.message)}}
function tier(ids=[],level=1){const g=loadGame();for(const id of ids)g.api.progression.completeLevel(id);g.api.startLevel(level,42);Object.assign(g.api.state,{enemies:[],pickups:[],wave:0});return g}
function target(a,x,y){return a.debug.spawnEnemy('melee',x,y,{hp:1000,maxHp:1000,speed:0,nextAttack:1e9})}
function boss(id,props={}){const g=tier(Array.from({length:id-1},(_,i)=>i+1),id),a=g.api;a.debug.setPlayer({x:700,y:100,invulnerableUntil:1e9});g.boss=a.debug.spawnEnemy('boss',400,100,{speed:0,nextAttack:1e9,nextBurst:1e9,nextSkill:1e9,nextFan:1e9,...props});return g}
function profileDisk(g){return Object.fromEntries(Object.values(g.api.progression.keys).map(key=>[key,g.storage.snapshot()[key]]))}

test('settings menu roundtrip and preference changes leave full game state/save unchanged',()=>{
  const g=loadGame(),a=g.api,state=JSON.stringify(a.getState()),disk=profileDisk(g);g.events('settingsButton','click');assert.equal(a.getUI().settingsOpen,true);a.updateSettings({shakeStrength:.5,crisisBorderEnabled:false});a.step(40);g.frame(1000);g.events('settingsBackButton','click');assert.equal(a.state.mode,'menu');assert.equal(a.getUI().settingsOpen,false);assert.equal(JSON.stringify(a.getState()),state);assert.deepEqual(profileDisk(g),disk);
});
test('paused settings blocks P/Enter/R and returns with every timer/entity unchanged',()=>{
  const g=tier(),a=g.api;a.actions.ranged();a.debug.setPlayer({shield:25,shieldUntil:8});a.togglePause();const before=JSON.stringify(a.getState()),disk=profileDisk(g);a.openSettings();for(const code of ['KeyP','Enter','KeyR'])g.events('window','keydown',{code,repeat:false});a.updateSettings({shakeEnabled:false});a.step(100);g.frame(1000);g.frame(9000);assert.equal(JSON.stringify(a.getState()),before);assert.equal(a.getUI().settingsOpen,true);g.events('window','keydown',{code:'Escape',repeat:false});assert.equal(a.getUI().settingsOpen,false);assert.equal(a.state.mode,'paused');assert.equal(JSON.stringify(a.getState()),before);assert.deepEqual(profileDisk(g),disk);
});
test('settings during paused Boss death preserves resume target and remaining animation',()=>{
  const g=boss(1),a=g.api;a.debug.damageEnemy(g.boss.id,10000);a.step(.4);a.togglePause();const before=JSON.stringify(a.getState());a.openSettings();a.updateSettings({shakeStrength:.5});a.step(100);a.closeSettings();assert.equal(JSON.stringify(a.getState()),before);assert.equal(a.state.resumeMode,'bossDying');a.togglePause();a.step(.9);assert.equal(a.state.mode,'bossDying');a.step(.3);assert.equal(a.state.mode,'victory');
});
test('settings, tutorial and new-game confirmation remain mutually exclusive',()=>{
  const g=loadGame(),a=g.api;a.openSettings();assert.equal(a.openTutorial(),false);a.newGame();assert.equal(a.getUI().confirmNew,false);a.closeSettings();a.openTutorial();assert.equal(a.openSettings(),false);a.closeTutorial();a.newGame();assert.equal(a.openSettings(),false);assert.equal(a.getUI().confirmNew,true);a.cancelNewGame();a.start(42);assert.equal(a.openSettings(),false);
});
test('focused settings and back controls keep native keyboard activation',()=>{
  const g=loadGame(),a=g.api;for(const[id,open]of[['settingsButton',true],['settingsBackButton',false]]){let prevented=false;g.events('window','keydown',{code:'Enter',repeat:false,target:{tagName:'BUTTON',closest:()=>g.elements.get(id)},preventDefault(){prevented=true}});assert.equal(prevented,false);assert.equal(a.getUI().settingsOpen,!open);g.events(id,'click');assert.equal(a.getUI().settingsOpen,open)}assert.equal(a.state.mode,'menu');
});
test('settings controls persist and disabled shake strength retains its selected value',()=>{
  const g=loadGame(),a=g.api;a.openSettings();g.elements.get('shakeStrength').value='0.5';g.events('shakeStrength','change');assert.equal(a.getSettings().shakeStrength,.5);g.elements.get('shakeToggle').checked=false;g.events('shakeToggle','change');assert.equal(a.getSettings().shakeEnabled,false);assert.equal(g.elements.get('shakeStrength').disabled,true);assert.equal(a.getSettings().shakeStrength,.5);g.elements.get('shakeToggle').checked=true;g.events('shakeToggle','change');assert.equal(g.elements.get('shakeStrength').disabled,false);assert.equal(a.getSettings().shakeStrength,.5);g.elements.get('crisisBorderToggle').checked=false;g.events('crisisBorderToggle','change');const reload=loadGame({storage:g.storage});assert.equal(reload.api.getSettings().shakeStrength,.5);assert.equal(reload.api.getSettings().crisisBorderEnabled,false);
});
test('half shake strength exactly halves presentation and crisis border can be disabled',()=>{
  const{api:a}=tier();a.debug.damagePlayer(1);const full=a.getFeedback().shake;a.updateSettings({shakeStrength:.5});const half=a.getFeedback().shake;assert.ok(Math.abs(half.x-full.x*.5)<1e-12);assert.ok(Math.abs(half.y-full.y*.5)<1e-12);a.debug.setPlayer({hp:40});assert.equal(a.getFeedback().crisisVisible,true);a.updateSettings({crisisBorderEnabled:false});assert.equal(a.getFeedback().lowHealth,true);assert.equal(a.getFeedback().crisisVisible,false);
});
test('settings write failure is visible without marking valid campaign data unsaved',()=>{
  const g=tier(),a=g.api;a.togglePause();a.openSettings();g.storage.faults.set.add(a.settings.keys.settings);const before=profileDisk(g),r=a.updateSettings({shakeStrength:.5});assert.equal(r.persisted,false);assert.match(g.elements.get('settingsNotice').textContent,/无法保存|仅在本次/);assert.equal(a.progression.getSnapshot().persisted,true);assert.deepEqual(profileDisk(g),before);
});
test('QA-009 menu and level selection restore fixed theme after every stage',()=>{
  for(const level of [1,2,3]){const g=tier([1,2,3],level),a=g.api;a.render();assert.equal(g.document.documentElement.style['--mint'],a.levels.getLevel(level).color);a.openLevelSelect();assert.equal(g.document.documentElement.style['--mint'],'#70f2ce');g.events('backMenuButton','click');assert.equal(a.state.mode,'menu');assert.equal(g.document.documentElement.style['--mint'],'#70f2ce');a.openSettings();assert.equal(g.document.documentElement.style['--mint'],'#70f2ce');const reload=loadGame({storage:g.storage});assert.equal(reload.document.documentElement.style['--mint'],'#70f2ce')}
});
test('all nine wave names reach both banner and mission labels',()=>{
  const labels=[['哨戒苏醒','巡猎合围','信标封锁'],['裂隙伏兵','双柱夹击','脉冲围猎'],['禁区震荡','超载集结','终焉防线']];for(const id of [1,2,3]){const g=tier([1,2,3],id),a=g.api;for(let n=1;n<=3;n++){a.state.enemies=[];a.debug.spawnWave(n);a.render();assert.ok(a.state.banner.includes(labels[id-1][n-1]));assert.ok(g.elements.get('waveLabel').textContent.includes(labels[id-1][n-1]));for(let i=1;i<=3;i++)assert.equal(g.elements.get('stage-'+i+'span').textContent,labels[id-1][i-1])}}
});
test('pause actions are real styled buttons rather than text-only links (static)',()=>{
  const html=readFileSync(new URL('../dist/index.html',import.meta.url),'utf8'),css=readFileSync(new URL('../dist/styles.css',import.meta.url),'utf8');for(const id of ['primaryButton','restartButton','tutorialButton','settingsButton','selectLevelButton'])assert.match(html,new RegExp('<button[^>]*id="'+id+'"[^>]*class="(?:primary-button|nav-button)"'));assert.ok(/\.nav-button\s*\{[^}]*border:[^}]*background:/.test(css),'navigation buttons need visible border/background');assert.ok(/\.nav-button:hover/.test(css),'navigation hover state');
});
test('actual attacks match independent damage table across all four reward tiers',()=>{
  for(const[ids,damage]of[[[],[28,21,60,80]],[[1],[34,21,60,80]],[[1,2],[37,23,99,88]],[[1,2,3],[37,23,132,165]]])for(const[name,n]of ['melee','ranged','whirlwind','pierce'].map((name,i)=>[name,damage[i]])){const{api:a}=tier(ids);const e=target(a,240,350);a.actions.aim(400,350);a.actions[name]();a.step(.25);assert.equal(e.hp,1000-n,JSON.stringify(ids)+' '+name)}
});
test('melee radius boundary expands from 90 to 115 with reward one',()=>{
  for(const[ids,radius]of[[[],90],[[1],115]]){const{api:a}=tier(ids);const inside=target(a,160+radius+19-.25,350),outside=target(a,160+radius+19+.25,350);a.actions.aim(400,350);a.actions.melee();assert.ok(inside.hp<1000);assert.equal(outside.hp,1000)}
});
test('melee full cone expands from 100 to 140 degrees with reward one',()=>{
  for(const[ids,half]of[[[],50],[[1],70]]){const{api:a}=tier(ids);const insideAngle=(half-.1)*Math.PI/180,outsideAngle=(half+.1)*Math.PI/180;const inside=target(a,160+80*Math.cos(insideAngle),350+80*Math.sin(insideAngle)),outside=target(a,160+80*Math.cos(outsideAngle),350+80*Math.sin(outsideAngle));a.actions.aim(400,350);a.actions.melee();assert.ok(inside.hp<1000);assert.equal(outside.hp,1000)}
});
test('Q radius boundaries are actual hit boundaries at 130, 160 and 185',()=>{
  for(const[ids,radius]of[[[],130],[[1,2],160],[[1,2,3],185]]){const{api:a}=tier(ids);const inside=target(a,160+radius+19-.25,350),outside=target(a,160+radius+19+.25,350);a.actions.whirlwind();assert.ok(inside.hp<1000);assert.equal(outside.hp,1000)}
});
test('C reward changes actual cooldown and projectile speed from .42/640 to .30/760',()=>{
  for(const[ids,cd,speed]of[[[],.42,640],[[1,2],.30,760]]){const{api:a}=tier(ids);a.actions.aim(400,350);assert.equal(a.actions.ranged(),true);assert.ok(Math.abs(Math.hypot(a.state.projectiles[0].vx,a.state.projectiles[0].vy)-speed)<1e-9);a.step(cd-.001);assert.equal(a.actions.ranged(),false);a.step(.002);assert.equal(a.actions.ranged(),true)}
});
test('E radius grows from 7 to 10 with actual grazing hits and misses',()=>{
  for(const[ids,radius]of[[[],7],[[1,2,3],10]])for(const offset of [-.5,.5]){const{api:a}=tier(ids),e=target(a,300,350+19+radius+offset);a.actions.aim(400,350);a.actions.pierce();a.step(.3);assert.equal(e.hp<1000,offset<0)}
});
test('expanded E still pierces each target once and has no added explosion damage',()=>{
  const{api:a}=tier([1,2,3]),one=target(a,260,350),two=target(a,350,350),side=target(a,300,400);a.actions.aim(400,350);a.actions.pierce();a.step(.35);assert.equal(one.hp,835);assert.equal(two.hp,835);assert.equal(side.hp,1000);
});
test('damage is rounded once after global multiplier and critical multiplier',()=>{
  const{api:a}=tier([1,2]);const e=target(a,240,350);a.state.hitCount=4;a.debug.damageEnemy(e.id,27);assert.equal(e.hp,948);
});
test('reward card shows actual before/after and disappears for already-claimed stage',()=>{
  const g=tier(),a=g.api;a.debug.spawnWave(4);const e=a.state.enemies.find(e=>e.type==='boss');a.debug.damageEnemy(e.id,10000);a.step(1.51);assert.equal(g.elements.get('rewardCard').hidden,false);const html=g.elements.get('rewardChanges').innerHTML;for(const number of ['160','180','90','115','100','140'])assert.ok(html.includes(number));assert.match(g.elements.get('rewardFootnote').textContent,/下次|一次/);a.startLevel(1,42);a.state.enemies=[];a.debug.spawnWave(4);a.debug.damageEnemy(a.state.enemies[0].id,10000);a.step(1.51);assert.equal(a.state.rewardResult.firstClear,false);assert.equal(g.elements.get('rewardCard').hidden,true);
});
test('level one Boss has no fan shot despite forced fan timer',()=>{
  const g=boss(1,{nextFan:0}),a=g.api;a.step(.7);assert.equal(g.boss.fanWindup,null);assert.equal(a.state.projectiles.length,0);
});
test('level two and three Boss fans lock angle and fire independent 5/7-shot patterns',()=>{
  for(const[id,count,spread,speed,damage,interval]of[[2,5,60,310,14,3.8],[3,7,80,330,16,3.4]]){const g=boss(id,{nextFan:0}),a=g.api,e=g.boss;a.step(1/60);const w=plain(e.fanWindup);assert.ok(Math.abs(w.fireAt-w.startedAt-.55)<1e-10);assert.ok(Math.abs(e.nextFan-w.startedAt-interval)<1e-10);a.debug.setPlayer({x:700,y:190});a.step(.54);assert.equal(a.state.projectiles.length,0);assert.equal(e.fanWindup.angle,w.angle);a.step(.02);assert.equal(e.fanWindup,null);assert.equal(a.state.projectiles.length,count);const angles=a.state.projectiles.map(p=>Math.atan2(p.vy,p.vx));assert.ok(Math.abs(angles.at(-1)-angles[0]-spread*Math.PI/180)<1e-9);assert.ok(Math.abs((angles[0]+angles.at(-1))/2-w.angle)<1e-9);for(const p of a.state.projectiles){assert.ok(Math.abs(Math.hypot(p.vx,p.vy)-speed)<1e-8);assert.equal(p.damage,damage)}}
});
test('fan warning, double strike warnings and projectiles absolutely freeze on pause/settings',()=>{
  const g=boss(3,{nextFan:0,nextSkill:0}),a=g.api;a.step(.3);a.togglePause();const before=JSON.stringify(a.getState());a.openSettings();a.step(100);g.frame(1000);g.frame(9000);a.closeSettings();assert.equal(JSON.stringify(a.getState()),before);a.togglePause();a.step(.3);assert.ok(a.state.projectiles.length>0);a.togglePause();const fired=JSON.stringify(a.getState());a.step(100);assert.equal(JSON.stringify(a.getState()),fired);
});
test('third Boss strike first circle is on player, second is 230 away and direction stays fixed',()=>{
  const g=boss(3,{nextSkill:0}),a=g.api;a.debug.setPlayer({x:160,y:350});a.step(1/60);assert.equal(a.state.warnings.length,2);const[first,second]=a.state.warnings;assert.equal(first.x,160);assert.equal(first.y,350);assert.ok(Math.abs(distance(first,second)-230)<1e-8);for(const w of a.state.warnings){assert.equal(w.r,88);assert.equal(w.damage,39);assert.ok(Math.abs(w.detonateAt-w.born-1)<1e-9)}const fixed=plain(a.state.warnings);a.actions.move(1,0);a.step(.52);a.actions.move(0,0);assert.deepEqual(plain(a.state.warnings),fixed);const hp=a.state.player.hp;a.debug.setPlayer({invulnerableUntil:0});a.step(.5);assert.equal(a.state.player.hp,hp);assert.equal(a.state.warnings.length,0);
});
test('Boss death clears pending fan/strikes and cannot create late hazards',()=>{
  const g=boss(3,{nextFan:0,nextSkill:0}),a=g.api;a.step(.2);assert.ok(g.boss.fanWindup);assert.equal(a.state.warnings.length,2);a.debug.damageEnemy(g.boss.id,10000);assert.equal(a.state.mode,'bossDying');assert.equal(a.state.warnings.length,0);assert.equal(a.state.projectiles.length,0);a.step(1.51);assert.equal(a.state.mode,'victory');assert.equal(a.state.projectiles.length,0);assert.equal(a.state.warnings.length,0);
});

const summary={iteration:4,scope:'Settings UI, skill hit boundaries, fixed menu theme and enhanced Boss state machines in VM; no browser visuals',total:results.length,passed:results.filter(r=>r.pass).length,failed:results.filter(r=>!r.pass).length,results};writeFileSync(new URL('./iteration4-results.json',import.meta.url),JSON.stringify(summary,null,2));console.log(JSON.stringify({total:summary.total,passed:summary.passed,failed:summary.failed}));if(summary.failed)process.exitCode=1;

