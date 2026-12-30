import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { loadGame, createStorage } from './vm-harness.mjs';
import { damageFor, statsFor } from './expectations.mjs';

const results=[];
function test(name,fn){try{fn();results.push({name,pass:true});console.log('PASS '+name)}catch(error){results.push({name,pass:false,error:error.stack});console.log('FAIL '+name+': '+error.message)}}
const plain=v=>JSON.parse(JSON.stringify(v));
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
function openLevel(id=1){const g=loadGame();for(let n=1;n<id;n++)g.api.progression.completeLevel(n);g.api.startLevel(id,42);return g}
function isolate(id=1){const g=openLevel(id);const s=g.api.state;s.enemies=[];s.pickups=[];s.wave=0;return g}
function clearLevel(api){api.state.player.invulnerableUntil=1e9;for(let n=1;n<=3;n++){assert.equal(api.state.wave,n);for(const e of [...api.state.enemies])api.debug.damageEnemy(e.id,10000);api.step(2.3)}assert.equal(api.state.wave,4);const boss=api.state.enemies.find(e=>e.type==='boss');assert.ok(boss);api.debug.damageEnemy(boss.id,10000);api.step(1.51);assert.equal(api.state.mode,'victory')}

test('classic script order loads all modules without imports, fetches or a build server',()=>{
  const g=loadGame();assert.deepEqual(g.scripts,['js/levels.js','js/progression.js','js/settings.js','js/geometry.js','js/combat.js','js/engine.js','js/render.js','js/ui.js','game.js']);assert.ok(g.sandbox.NeonRelicModules);assert.equal(g.api.state.mode,'menu');assert.equal(g.api.progression.canContinue(),false);
  const html=readFileSync(new URL('../dist/index.html',import.meta.url),'utf8');assert.doesNotMatch(html,/<script[^>]*type=["']module["']/i);
});
test('menu/level selection tutorial is a frozen subpage and returns unchanged',()=>{
  const g=loadGame(),a=g.api;for(const mode of ['menu','levelSelect']){if(mode==='levelSelect'){a.start(42);a.continueGame()}const before=JSON.stringify(a.getState());assert.equal(a.state.mode,mode);a.openTutorial();assert.equal(a.getUI().tutorialOpen,true);a.step(20);a.closeTutorial();assert.equal(JSON.stringify(a.getState()),before)}
});
test('new game request and cancel preserve both save domains and current state',()=>{
  const g=openLevel(2),a=g.api;a.openLevelSelect();const before=JSON.stringify(a.getState()),disk=g.storage.snapshot();a.newGame();assert.equal(a.getUI().confirmNew,true);assert.equal(JSON.stringify(a.getState()),before);assert.deepEqual(g.storage.snapshot(),disk);g.events('cancelNewGameButton','click');assert.equal(a.getUI().confirmNew,false);assert.equal(JSON.stringify(a.getState()),before);assert.deepEqual(g.storage.snapshot(),disk);
});
test('confirmed new game resets both domains and starts fresh level one',()=>{
  const g=openLevel(3),a=g.api;a.openLevelSelect();a.newGame();g.events('confirmNewGameButton','click');assert.equal(a.state.mode,'playing');assert.equal(a.state.levelId,1);assert.equal(a.state.wave,1);assert.equal(a.state.player.hp,160);assert.equal(a.state.player.maxHp,160);assert.deepEqual(plain(a.progression.getSnapshot().character.claimedRewards),[]);assert.equal(a.progression.isUnlocked(2),false);
});
test('continue enters selection; locked level cannot mutate or start a run',()=>{
  const g=loadGame(),a=g.api;a.start(42);a.togglePause();a.continueGame();assert.equal(a.state.mode,'levelSelect');const before=JSON.stringify(a.getState()),disk=g.storage.snapshot();a.startLevel(3,42);assert.equal(JSON.stringify(a.getState()),before);assert.deepEqual(g.storage.snapshot(),disk);assert.ok(g.elements.get('level3Button').disabled||g.elements.get('level3Button').hidden);g.events('level1Button','click');assert.equal(a.state.mode,'playing');assert.equal(a.state.levelId,1);
});
test('three levels each spawn expected wave counts, enemy types, HP and Boss HP',()=>{
  const expected=[[4,6,8],[5,7,9],[6,8,10]],bossHp=[900,1350,1900],hpM=[1.05,1.30,1.60],speedM=[1,1.06,1.12];
  for(const id of [1,2,3]){const{api:a}=openLevel(id);a.state.player.invulnerableUntil=1e9;for(let wave=1;wave<=3;wave++){const enemies=a.state.enemies;assert.equal(enemies.length,expected[id-1][wave-1]);assert.equal(enemies.filter(e=>e.type==='charger').length,id===1?0:id===2?1:2);const melee=enemies.find(e=>e.type==='melee');assert.ok(melee);assert.equal(melee.maxHp,Math.round((64+(wave-1)*22)*hpM[id-1]));assert.ok(Math.abs(melee.speed-119*speedM[id-1])<.001);for(const e of enemies)a.debug.damageEnemy(e.id,10000);a.step(2.3)}assert.equal(a.state.enemies.find(e=>e.type==='boss').maxHp,bossHp[id-1])}
});
test('stage victory rewards once and waits for explicit next level',()=>{
  const{api:a}=openLevel(1);clearLevel(a);assert.equal(a.state.levelId,1);assert.equal(a.state.rewardResult.firstClear,true);assert.equal(a.progression.getPlayerStats().maxHp,180);const claimed=JSON.stringify(a.progression.getSnapshot().character.claimedRewards);a.step(100);assert.equal(a.state.mode,'victory');assert.equal(JSON.stringify(a.progression.getSnapshot().character.claimedRewards),claimed);a.nextLevel();assert.equal(a.state.mode,'playing');assert.equal(a.state.levelId,2);assert.equal(a.state.wave,1);assert.equal(a.state.player.hp,180);
});
test('three-stage clear caps growth and repeat clear cannot farm rewards',()=>{
  const{api:a}=openLevel(1);for(let id=1;id<=3;id++){assert.equal(a.state.levelId,id);clearLevel(a);if(id<3)a.nextLevel()}assert.equal(a.progression.getPlayerStats().maxHp,200);assert.equal(a.progression.getPlayerStats().damageMultiplier,1.1);assert.deepEqual(plain(a.progression.getSnapshot().progress.clearedLevels),[1,2,3]);a.nextLevel();assert.notEqual(a.state.levelId,4);a.startLevel(1,42);assert.equal(a.state.player.maxHp,200);clearLevel(a);assert.equal(a.state.rewardResult.firstClear,false);assert.equal(a.progression.getPlayerStats().maxHp,200);assert.equal(a.progression.getPlayerStats().damageMultiplier,1.1);
});
test('permanent damage bonus applies to all four attacks',()=>{
  const{api:a}=isolate(3);a.debug.setPlayer({x:160,y:350});for(const name of ['melee','ranged','whirlwind','pierce']){a.state.enemies=[];a.state.projectiles=[];a.state.hitCount=0;const e=a.debug.spawnEnemy('melee',240,350,{hp:1000,maxHp:1000,speed:0,nextAttack:1e9});a.debug.setPlayer({x:160,y:350});a.actions.aim(400,350);a.actions[name]();a.step(.3);assert.equal(e.hp,1000-damageFor(a,name),name)}
});
test('retry current level keeps growth but resets all temporary battle state',()=>{
  const{api:a}=openLevel(3);a.debug.setPlayer({hp:10,shield:25,shieldUntil:99});a.actions.ranged();a.actions.whirlwind();a.togglePause();a.restart(42);assert.equal(a.state.levelId,3);assert.equal(a.state.wave,1);assert.equal(a.state.time,0);assert.equal(a.state.player.hp,180);assert.equal(a.state.player.maxHp,180);assert.equal(a.state.player.shield,0);assert.equal(a.state.player.cooldowns.whirlwind,0);assert.equal(a.state.projectiles.length,0);assert.equal(a.progression.getPlayerStats().damageMultiplier,1.1);
});
test('reload opens title and continue restarts selected level with saved permanent stats',()=>{
  const g=openLevel(3);g.api.debug.setPlayer({hp:10,shield:25,shieldUntil:99});g.api.step(.4);const reload=loadGame({storage:g.storage}),a=reload.api;assert.equal(a.state.mode,'menu');assert.equal(a.progression.canContinue(),true);a.continueGame();assert.equal(a.state.mode,'levelSelect');a.startLevel(3,42);assert.equal(a.state.wave,1);assert.equal(a.state.time,0);assert.equal(a.state.player.hp,180);assert.equal(a.state.player.shield,0);
});
test('new game cancellation also protects unreadable existing save data',()=>{
  const storage=createStorage(),first=loadGame({storage});first.api.start(42);first.api.progression.completeLevel(1);const keys=first.api.progression.keys;storage.setItem(keys.character,'{bad');const broken=loadGame({storage}),before=storage.snapshot();assert.equal(broken.api.progression.getSnapshot().corrupt,true);broken.api.newGame();broken.events('cancelNewGameButton','click');assert.deepEqual(storage.snapshot(),before);broken.api.newGame(true);assert.equal(broken.api.progression.getSnapshot().corrupt,false);assert.equal(broken.api.state.levelId,1);
});
test('E recoil travels exactly 14px opposite aim in open space',()=>{
  const{api:a}=isolate();a.debug.setPlayer({x:160,y:350});a.actions.aim(400,350);assert.equal(a.actions.pierce(),true);assert.ok(Math.abs(a.state.player.x-146)<.001);assert.equal(a.state.player.y,350);assert.equal(a.state.projectiles[0].damage,statsFor(a).pierceDamage);
});
test('E recoil respects nearby walls and outer arena boundary',()=>{
  const{api:a}=isolate();a.debug.setPlayer({x:710,y:350});a.actions.aim(1000,350);a.actions.pierce();assert.ok(a.state.player.x>=707);assert.equal(a.debug.circleRect(a.state.player.x,a.state.player.y,a.state.player.r,a.state.obstacles[0]),false);a.restart(42);a.state.enemies=[];a.state.pickups=[];a.state.wave=0;a.debug.setPlayer({x:43,y:350});a.actions.aim(400,350);a.actions.pierce();assert.ok(a.state.player.x>=24+a.state.player.r);
});
test('one fixed shield pickup per normal wave has legal position in every level',()=>{
  for(const id of [1,2,3]){const{api:a}=openLevel(id);for(let wave=1;wave<=3;wave++){const shields=a.state.pickups.filter(p=>p.kind==='shield');assert.equal(shields.length,1);for(const p of shields)for(const o of a.state.obstacles)assert.equal(a.debug.circleRect(p.x,p.y,p.r,o),false);a.state.enemies=[];a.state.pickups=[];a.debug.spawnWave(wave===3?1:wave+1)}}
});
test('shield absorbs damage first and applies correct overflow to HP',()=>{
  const{api:a}=isolate();a.debug.setPlayer({shield:25,shieldUntil:8,invulnerableUntil:0});a.debug.damagePlayer(13);assert.equal(a.state.player.shield,12);assert.equal(a.state.player.hp,160);a.debug.setPlayer({invulnerableUntil:0});a.debug.damagePlayer(20);assert.equal(a.state.player.shield,0);assert.equal(a.state.player.hp,152);
});
test('shield pickup refreshes to 25 for eight seconds without stacking',()=>{
  const{api:a}=openLevel(1);a.state.enemies=[];a.state.wave=0;const item=a.state.pickups.find(p=>p.kind==='shield');a.debug.setPlayer({x:item.x,y:item.y,shield:7,shieldUntil:1});a.step(.01);assert.equal(a.state.player.shield,25);assert.ok(Math.abs(a.state.player.shieldUntil-a.state.time-8)<.001);assert.equal(a.state.pickups.some(p=>p.id===item.id),false);
});
test('shield clock freezes during pause and expires after resumed game time',()=>{
  const{api:a}=isolate();a.debug.setPlayer({shield:25,shieldUntil:8});a.step(2);a.togglePause();const before=JSON.stringify(a.getState());a.step(100);assert.equal(JSON.stringify(a.getState()),before);a.togglePause();a.step(5.9);assert.equal(a.state.player.shield,25);a.step(.2);assert.equal(a.state.player.shield,0);
});

test('each level uses its own collision map and enemies navigate around its main wall',()=>{
  const cases=[[1,{x:380,y:350},{x:780,y:350}],[2,{x:380,y:350},{x:790,y:350}],[3,{x:400,y:350},{x:720,y:350}]];
  for(const[id,from,to]of cases){const g=isolate(id),a=g.api;a.debug.setPlayer({...to,invulnerableUntil:1e9});const e=a.debug.spawnEnemy('melee',from.x,from.y,{hp:1000,maxHp:1000,nextAttack:1e9});assert.deepEqual(plain(a.state.obstacles),plain(g.sandbox.NeonRelicModules.Levels.getLevel(id).obstacles));for(let n=0;n<720;n++){a.step(1/60);for(const wall of a.state.obstacles)assert.equal(a.debug.circleRect(e.x,e.y,e.r,wall),false)}assert.ok(distance(e,a.state.player)<75,`level ${id} distance ${distance(e,a.state.player)}`)}
});
test('all wave enemy spawn positions are legal and distinct on all maps',()=>{
  for(const id of [1,2,3]){const{api:a}=openLevel(id);for(const wave of [1,2,3,4]){a.state.enemies=[];a.state.pickups=[];a.debug.spawnWave(wave);const es=a.state.enemies;for(const e of es){assert.ok(e.x-e.r>=24&&e.y-e.r>=24&&e.x+e.r<=1096&&e.y+e.r<=676);for(const wall of a.state.obstacles)assert.equal(a.debug.circleRect(e.x,e.y,e.r,wall),false)}for(let i=0;i<es.length;i++)for(let j=i+1;j<es.length;j++)assert.ok(distance(es[i],es[j])>1)}}
});
test('melee enemy damage scales per level without modifying attack interval',()=>{
  for(const id of [1,2,3]){const{api:a}=isolate(id);a.debug.setPlayer({x:160,y:100,invulnerableUntil:0});const hp=a.state.player.hp;const e=a.debug.spawnEnemy('melee',200,100,{speed:0,nextAttack:0});a.step(1/60);assert.equal(a.state.player.hp,hp-Math.round(13*a.levels.getLevel(id).damageMultiplier));assert.ok(Math.abs(e.nextAttack-a.state.time-.95)<.001)}
});
test('charger warns for configured duration and locks direction when player moves',()=>{
  const{api:a}=isolate(2);a.debug.setPlayer({x:300,y:100,invulnerableUntil:1e9});const cfg=a.levels.getLevel(2).charger,e=a.debug.spawnEnemy('charger',160,100);a.step(1/60);assert.equal(e.chargePhase,'windup');assert.ok(Math.abs(e.chargeUntil-a.state.time-cfg.windup)<.001);const angle=e.chargeAngle,x=e.x;a.step(cfg.windup-.05);assert.equal(e.chargePhase,'windup');assert.equal(e.x,x);a.debug.setPlayer({y:180});a.step(.1);assert.equal(e.chargePhase,'dashing');assert.equal(e.chargeAngle,angle);assert.ok(Math.abs(e.y-100)<.001);
});
test('charger dash can damage only once even after invulnerability is manually cleared',()=>{
  const{api:a}=isolate(2);a.debug.setPlayer({x:300,y:100,invulnerableUntil:0});const hp=a.state.player.hp;const e=a.debug.spawnEnemy('charger',160,100,{chargePhase:'dashing',chargeUntil:.28,chargeAngle:0,chargeHit:false});for(let n=0;n<18;n++){a.debug.setPlayer({invulnerableUntil:0});a.step(1/60)}assert.equal(a.state.player.hp,hp-Math.round(a.levels.getLevel(2).charger.damage*a.levels.getLevel(2).damageMultiplier));assert.equal(e.chargeHit,true);assert.equal(e.chargePhase,'recover');assert.ok(e.chargeUntil>a.state.time);
});
test('charger stops its dash against a wall or boundary without penetrating',()=>{
  for(const from of [{x:380,y:350},{x:1060,y:100}]){const{api:a}=isolate(2);a.debug.setPlayer({x:from.x-80,y:from.y,invulnerableUntil:1e9});const e=a.debug.spawnEnemy('charger',from.x,from.y,{chargePhase:'dashing',chargeUntil:.28,chargeAngle:0,chargeHit:false});a.step(.2);assert.equal(e.chargePhase,'recover');for(const wall of a.state.obstacles)assert.equal(a.debug.circleRect(e.x,e.y,e.r,wall),false);assert.ok(e.x+e.r<=1096)}
});
test('charger windup/dash/recovery, shield and shake clocks all freeze on P',()=>{
  for(const[phase,duration]of[['windup',.45],['dashing',.28],['recover',.55]]){const g=isolate(2),a=g.api;a.debug.setPlayer({x:300,y:100,shield:25,shieldUntil:8});a.debug.spawnEnemy('charger',160,100,{chargePhase:phase,chargeUntil:duration,chargeAngle:0});a.state.shake={startedAt:0,until:.1,amplitude:3};g.events('window','keydown',{code:'KeyP',repeat:false});const before=JSON.stringify(a.getState());a.step(100);g.frame(100);g.frame(10000);assert.equal(JSON.stringify(a.getState()),before);a.togglePause();a.step(.01);assert.ok(a.state.time>0)}
});
test('heavy hit and player damage create bounded short shake; opt-out zeros presentation offset',()=>{
  const{api:a}=isolate();const e=a.debug.spawnEnemy('melee',240,350,{hp:1000,maxHp:1000,speed:0,nextAttack:1e9});a.actions.whirlwind();assert.ok(a.state.shake.amplitude>=2&&a.state.shake.amplitude<=4);assert.ok(a.state.shake.until-a.state.time<=.12);assert.ok(Math.hypot(a.getFeedback().shake.x,a.getFeedback().shake.y)>0);a.setShakeEnabled(false);assert.deepEqual(plain(a.getFeedback().shake),{x:0,y:0});a.setShakeEnabled(true);a.debug.damagePlayer(1);assert.ok(a.state.shake.amplitude>=3);a.step(.13);assert.deepEqual(plain(a.getFeedback().shake),{x:0,y:0});assert.ok(e.hp<1000);
});
test('low-health feedback triggers at 25 percent and healing removes it',()=>{
  const{api:a}=isolate();a.debug.setPlayer({hp:41,invulnerableUntil:0});assert.equal(a.getFeedback().lowHealth,false);a.debug.damagePlayer(1);assert.equal(a.getFeedback().lowHealth,true);const p=a.state.player;a.state.pickups.push({id:999,kind:'health',x:p.x,y:p.y,r:12,heal:32,born:a.state.time,expiresAt:20});a.step(.01);assert.equal(a.getFeedback().lowHealth,false);
});
test('inverse camera keeps visual target aim accurate without changing collision coordinates',()=>{
  const g=isolate(),a=g.api;a.debug.damagePlayer(1);const p=plain(a.state.player),offset=a.getFeedback().shake;g.events('game','pointermove',{clientX:300+offset.x,clientY:350+offset.y});assert.ok(Math.abs(a.state.player.aim)<1e-10);g.events('game','pointermove',{clientX:300,clientY:350});assert.ok(Math.abs(a.state.player.aim-Math.atan2(-offset.y,140-offset.x))<1e-10);const beforeRender=JSON.stringify(a.getState());a.render();assert.equal(JSON.stringify(a.getState()),beforeRender);assert.equal(a.state.player.x,p.x);assert.equal(a.state.player.y,p.y);a.setShakeEnabled(false);g.events('game','pointermove',{clientX:300,clientY:350});assert.equal(a.state.player.aim,0);
});
test('QA-007 failed save remains visible in gameplay HUD and clears after successful retry',()=>{
  const storage=createStorage();storage.faults.set.add('*');const g=loadGame({storage}),a=g.api;a.start(42);assert.equal(a.state.mode,'playing');assert.equal(a.progression.getSnapshot().persisted,false);assert.equal(g.elements.get('overlay').hidden,true);assert.equal(g.elements.get('saveBadge').hidden,false);assert.match(g.elements.get('saveBadge').textContent,/未保存/);assert.ok(g.elements.get('saveBadge').title);a.step(.1);a.render();assert.equal(g.elements.get('saveBadge').hidden,false);storage.faults.set.clear();assert.equal(a.progression.retrySave().persisted,true);a.render();assert.equal(g.elements.get('saveBadge').hidden,true);
  const html=readFileSync(new URL('../dist/index.html',import.meta.url),'utf8'),css=readFileSync(new URL('../dist/styles.css',import.meta.url),'utf8');assert.ok(html.indexOf('id="saveBadge"')<html.indexOf('id="overlay"'));assert.match(css,/\.save-badge\s*\{\s*display:\s*inline-block\s*!important/);assert.match(css,/\.save-badge\[hidden\]\s*\{\s*display:\s*none\s*!important/);
});
test('new-game confirmation blocks P/Enter/R; Escape cancels without modifying saves',()=>{
  const g=openLevel(2),a=g.api;a.openLevelSelect();a.newGame();const state=JSON.stringify(a.getState()),disk=g.storage.snapshot();for(const code of ['KeyP','Enter','KeyR']){g.events('window','keydown',{code,repeat:false});g.events('window','keyup',{code})}assert.equal(a.getUI().confirmNew,true);assert.equal(JSON.stringify(a.getState()),state);assert.deepEqual(g.storage.snapshot(),disk);g.events('window','keydown',{code:'Escape',repeat:false});assert.equal(a.getUI().confirmNew,false);assert.equal(JSON.stringify(a.getState()),state);assert.deepEqual(g.storage.snapshot(),disk);
});
test('new game cannot interrupt active gameplay without going through a static menu',()=>{
  const{api:a}=isolate();const before=JSON.stringify(a.getState());assert.equal(a.newGame(),false);assert.equal(a.getUI().confirmNew,false);assert.equal(JSON.stringify(a.getState()),before);a.step(.1);assert.ok(a.state.time>0);
});
test('growth HUD and live skill damage labels match permanent stats',()=>{
  const g=openLevel(3),a=g.api;a.render();assert.match(g.elements.get('operatorGrowth').textContent,/180/);assert.match(g.elements.get('operatorGrowth').textContent,/10%/);for(const name of ['melee','ranged','whirlwind','pierce'])assert.match(g.elements.get('ability-'+name+'small').textContent,new RegExp('伤害 '+damageFor(a,name)));
});
test('QA-008 focused menu and level buttons keep native Enter activation',()=>{
  const seeded=openLevel(2),g=loadGame({storage:seeded.storage}),a=g.api;
  for(const[id,after]of[['continueButton','levelSelect'],['level2Button','playing']]){let prevented=false;const button=g.elements.get(id),before=JSON.stringify(a.getState()),ui=JSON.stringify(a.getUI());g.events('window','keydown',{code:'Enter',repeat:false,target:{tagName:'SPAN',closest:()=>button},preventDefault(){prevented=true}});assert.equal(prevented,false,id);assert.equal(JSON.stringify(a.getState()),before);assert.equal(JSON.stringify(a.getUI()),ui);g.events(id,'click');assert.equal(a.state.mode,after)}assert.equal(a.state.levelId,2);
});
test('QA-008 focused help and return buttons keep native Enter/Space without global resume',()=>{
  const g=isolate(),a=g.api;a.togglePause();
  for(const[id,code,opened]of[['tutorialButton','Enter',true],['tutorialBackButton','Space',false]]){let prevented=false;const before=JSON.stringify(a.getState()),ui=JSON.stringify(a.getUI());g.events('window','keydown',{code,repeat:false,target:{tagName:'BUTTON',closest:()=>g.elements.get(id)},preventDefault(){prevented=true}});assert.equal(prevented,false,id);assert.equal(JSON.stringify(a.getState()),before);assert.equal(JSON.stringify(a.getUI()),ui);g.events(id,'click');assert.equal(a.getUI().tutorialOpen,opened);assert.equal(a.state.mode,'paused')}
});
const summary={iteration:3,scope:'Campaign/gameplay/UI handlers in Node VM + DOM/Canvas/localStorage stubs',total:results.length,passed:results.filter(r=>r.pass).length,failed:results.filter(r=>!r.pass).length,results};
writeFileSync(new URL('./iteration3-results.json',import.meta.url),JSON.stringify(summary,null,2));console.log(JSON.stringify({total:summary.total,passed:summary.passed,failed:summary.failed}));if(summary.failed)process.exitCode=1;







