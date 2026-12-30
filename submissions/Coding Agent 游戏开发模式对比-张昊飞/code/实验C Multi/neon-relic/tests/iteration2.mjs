import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { loadGame } from './vm-harness.mjs';
import { damageFor } from './expectations.mjs';

const results=[];
function test(name,fn){try{fn();results.push({name,pass:true});console.log('PASS '+name)}catch(error){results.push({name,pass:false,error:error.stack});console.log('FAIL '+name+': '+error.message)}}
function setup(){const g=loadGame();g.api.start(42);g.api.state.enemies=[];g.api.state.pickups=[];g.api.state.wave=0;return g}
function enemy(api,x,y,props={}){return api.debug.spawnEnemy('melee',x,y,{hp:1000,maxHp:1000,speed:0,nextAttack:1e9,...props})}
function bossScene(){const g=setup(),a=g.api;a.debug.spawnWave(4);a.state.projectiles.push({id:999,owner:'enemy',x:160,y:350,vx:0,vy:0,r:6,damage:999,pierce:false,hitIds:[],expiresAt:100});a.state.warnings.push({id:1000,x:160,y:350,r:98,born:0,detonateAt:.1,damage:999});const boss=a.state.enemies.find(e=>e.type==='boss');a.debug.damageEnemy(boss.id,10000);return g}

test('QA-004: nearby player keeps chase despite enemy far from spawn',()=>{
  const {api:a}=setup();a.debug.setPlayer({x:840,y:110});const e=enemy(a,800,110,{spawnX:120,spawnY:110,hp:50,maxHp:100,speed:119,nextAttack:0});a.step(.1);assert.equal(e.mode,'chase');assert.equal(e.hp,50);assert.ok(e.x>=800);
});
test('QA-004: returning enemy immediately reengages nearby player without healing',()=>{
  const {api:a}=setup();a.debug.setPlayer({x:840,y:110});const e=enemy(a,800,110,{spawnX:120,spawnY:110,hp:50,maxHp:100,mode:'return',speed:119});a.step(1/60);assert.equal(e.mode,'chase');assert.equal(e.hp,50);
});
test('QA-004: guarding enemy reengages without healing on that frame',()=>{
  const {api:a}=setup();a.debug.setPlayer({x:250,y:110});const e=enemy(a,120,110,{hp:50,maxHp:100,mode:'guard'});a.step(1/60);assert.equal(e.mode,'chase');assert.equal(e.hp,50);
});
test('QA-004: 520/450 hysteresis avoids return/chase oscillation',()=>{
  const {api:a}=setup();a.debug.setPlayer({x:600,y:100});const e=enemy(a,100,100,{spawnX:100,spawnY:100});
  a.step(.1);assert.equal(e.mode,'chase');a.debug.setPlayer({x:630,y:100});a.step(.1);assert.ok(['return','guard'].includes(e.mode));a.debug.setPlayer({x:600,y:100});a.step(.1);assert.ok(['return','guard'].includes(e.mode));a.debug.setPlayer({x:540,y:100});a.step(.1);assert.equal(e.mode,'chase');
});
test('F performs melee and C performs ranged through real key handlers',()=>{
  const g=setup(),a=g.api,e=enemy(a,240,350);g.events('window','keydown',{code:'KeyF',repeat:false});assert.equal(e.hp,1000-damageFor(a,'melee'));g.events('window','keyup',{code:'KeyF'});g.events('window','keydown',{code:'KeyC',repeat:false});assert.equal(a.state.projectiles.length,1);assert.equal(a.state.projectiles[0].owner,'player');
});
test('held F/C repeat attacks respect cooldowns and keyup stops firing',()=>{
  const g=setup(),a=g.api,e=enemy(a,240,350);g.events('window','keydown',{code:'KeyF',repeat:false});g.events('window','keydown',{code:'KeyF',repeat:true});a.step(.7);assert.equal(e.hp,1000-3*damageFor(a,'melee'));g.events('window','keyup',{code:'KeyF'});a.step(.4);assert.equal(e.hp,1000-3*damageFor(a,'melee'));
  g.events('window','keydown',{code:'KeyC',repeat:false});a.step(.8);g.events('window','keyup',{code:'KeyC'});assert.ok(e.hp<1000-3*damageFor(a,'melee'));
});
test('left/right mouse attacks retain their mapping',()=>{
  const g=setup(),a=g.api,e=enemy(a,240,350);g.events('game','pointerdown',{button:0,clientX:400,clientY:350});assert.equal(e.hp,1000-damageFor(a,'melee'));g.events('window','pointerup',{button:0});g.events('game','pointerdown',{button:2,clientX:400,clientY:350});assert.equal(a.state.projectiles.length,1);g.events('window','pointerup',{button:2});
});
test('J/K no longer trigger attacks; visible labels consistently use F/C (static)',()=>{
  const g=setup(),a=g.api,e=enemy(a,240,350);for(const code of ['KeyJ','KeyK']){g.events('window','keydown',{code,repeat:false});a.step(.1);g.events('window','keyup',{code});}assert.equal(e.hp,1000);assert.equal(a.state.projectiles.length,0);
  const html=readFileSync(new URL('../dist/index.html',import.meta.url),'utf8');assert.doesNotMatch(html,/J\s*\/|K\s*\/|J近战|K远程/);assert.match(html,/F\s*\/\s*左键/);assert.match(html,/C\s*\/\s*右键/);
});
test('skill cards expose matching base damage values (static)',()=>{
  const html=readFileSync(new URL('../dist/index.html',import.meta.url),'utf8');const pairs=[['melee',28],['ranged',21],['whirlwind',60],['pierce',80]];
  for(let i=0;i<pairs.length;i++){const[name,value]=pairs[i];const start=html.indexOf('data-ability="'+name+'"');assert.ok(start>=0);const next=html.indexOf('data-ability=',start+15);const section=html.slice(start,next<0?undefined:next);assert.match(section,new RegExp('伤害[^<\\n]*'+value+'|'+value+'[^<\\n]*伤害'));}
});
test('Boss fatal hit enters a timed death sequence and clears hazards',()=>{
  const{api:a}=bossScene();assert.equal(a.state.mode,'bossDying');assert.equal(a.state.bossDeath.endsAt-a.state.bossDeath.startedAt,1.5);assert.equal(a.state.projectiles.length,0);assert.equal(a.state.warnings.length,0);assert.ok(a.state.texts.length>0);assert.equal(a.state.kills,1);a.step(1.49);assert.equal(a.state.mode,'bossDying');a.step(.02);assert.equal(a.state.mode,'victory');
});
test('Boss death sequence rejects player damage and all combat actions',()=>{
  const{api:a}=bossScene(),before=JSON.stringify(a.state.player);assert.equal(a.debug.damagePlayer(999),false);for(const name of ['melee','ranged','whirlwind','pierce','dash'])assert.equal(a.actions[name](),false);assert.equal(JSON.stringify(a.state.player),before);a.step(1);assert.equal(a.state.player.hp,160);
});
test('P pauses Boss death timer absolutely, then resumes remaining sequence',()=>{
  const g=bossScene(),a=g.api;a.step(.5);g.events('window','keydown',{code:'KeyP',repeat:false});assert.equal(a.state.mode,'paused');assert.equal(a.state.resumeMode,'bossDying');const snap=JSON.stringify(a.getState());a.step(100);g.frame(1000);g.frame(9000);assert.equal(JSON.stringify(a.getState()),snap);g.events('window','keyup',{code:'KeyP'});g.events('window','keydown',{code:'KeyP',repeat:false});assert.equal(a.state.mode,'bossDying');a.step(.8);assert.equal(a.state.mode,'bossDying');a.step(.3);assert.equal(a.state.mode,'victory');
});
test('Boss death sequence auto pauses on blur and can restart cleanly',()=>{
  const g=bossScene(),a=g.api;g.events('window','blur');assert.equal(a.state.mode,'paused');assert.equal(a.state.resumeMode,'bossDying');a.restart(42);assert.equal(a.state.mode,'playing');assert.equal(a.state.bossDeath,null);assert.equal(a.state.resumeMode,null);assert.equal(a.state.time,0);
});
for(const origin of ['paused','defeat']){
  test('tutorial roundtrip preserves complete '+origin+' game state',()=>{
    const g=setup(),a=g.api;if(origin==='paused'){a.actions.ranged();a.step(.2);a.togglePause()}else a.debug.damagePlayer(999);
    const snapshot=JSON.stringify(a.getState());assert.equal(a.state.mode,origin);assert.equal(g.elements.get('tutorialButton').hidden,false);g.events('tutorialButton','click');assert.equal(a.getUI().tutorialOpen,true);assert.equal(JSON.stringify(a.getState()),snapshot);a.step(20);assert.equal(JSON.stringify(a.getState()),snapshot);g.events('tutorialBackButton','click');assert.equal(a.getUI().tutorialOpen,false);assert.equal(a.state.mode,origin);assert.equal(JSON.stringify(a.getState()),snapshot);
  });
  test('tutorial from '+origin+' blocks P/Enter/R and Escape returns',()=>{
    const g=setup(),a=g.api;if(origin==='paused')a.togglePause();else a.debug.damagePlayer(999);a.openTutorial();const snap=JSON.stringify(a.getState());for(const code of ['KeyP','Enter','KeyR']){g.events('window','keydown',{code,repeat:false});g.events('window','keyup',{code})}assert.equal(a.getUI().tutorialOpen,true);assert.equal(JSON.stringify(a.getState()),snap);g.events('window','keydown',{code:'Escape',repeat:false});assert.equal(a.getUI().tutorialOpen,false);assert.equal(JSON.stringify(a.getState()),snap);
  });
}
test('tutorial from paused Boss death returns to same suspended sequence',()=>{
  const g=bossScene(),a=g.api;a.step(.5);a.togglePause();const snap=JSON.stringify(a.getState());a.openTutorial();a.step(50);a.closeTutorial();assert.equal(JSON.stringify(a.getState()),snap);a.togglePause();assert.equal(a.state.mode,'bossDying');a.step(1.1);assert.equal(a.state.mode,'victory');
});

test('QA-005 layout budgets fit five desktop viewport sizes without distorting canvas (logic only)',()=>{
  const{api:a}=loadGame();for(const[w,h]of[[1920,1080],[1440,900],[1366,768],[1280,720],[1024,600]]){const l=a.computeLayout(w,h);assert.equal(l.desktop,true);assert.ok(l.appWidth<=w,`${w}x${h} width`);assert.ok(l.totalHeight<=h,`${w}x${h} height`);assert.ok(l.arenaWidth>2&&l.arenaHeight>2);assert.ok(Math.abs((l.arenaWidth-2)/(l.arenaHeight-2)-1120/700)<1e-10);}
});
test('layout resize applies CSS variables/classes and small screens opt into scroll layout (DOM stub)',()=>{
  const g=loadGame(),a=g.api;a.fitLayout(1024,600);assert.equal(g.document.documentElement.classList.contains('fit-desktop'),true);assert.equal(g.document.documentElement.classList.contains('fit-compact'),true);assert.ok(parseFloat(g.document.documentElement.style['--layout-arenaWidth'])>0);
  g.sandbox.innerWidth=1440;g.sandbox.innerHeight=900;g.events('window','resize');assert.equal(g.document.documentElement.classList.contains('fit-compact'),false);assert.equal(a.computeLayout(979,900).desktop,false);assert.equal(a.computeLayout(1280,559).desktop,false);
});
test('QA-005 dialog is outside arena and constrained to viewport with scrolling (static only)',()=>{
  const html=readFileSync(new URL('../dist/index.html',import.meta.url),'utf8'),css=readFileSync(new URL('../dist/styles.css',import.meta.url),'utf8');assert.ok(html.indexOf('</main>')<html.indexOf('id="overlay"'));assert.ok(html.indexOf('id="overlay"')<html.indexOf('<script'));assert.match(css,/\.overlay\s*\{\s*position:\s*fixed/);assert.match(css,/max-height:\s*calc\(100dvh\s*-\s*32px\)/);assert.match(css,/overflow-y:\s*auto/);assert.match(css,/aspect-ratio:\s*1120\s*\/\s*700/);
});
const summary={iteration:2,environment:'Node VM + DOM/Canvas stub; CSS/HTML assertions are static, not viewport proof',total:results.length,passed:results.filter(r=>r.pass).length,failed:results.filter(r=>!r.pass).length,results};
writeFileSync(new URL('./iteration2-results.json',import.meta.url),JSON.stringify(summary,null,2));console.log(JSON.stringify({total:summary.total,passed:summary.passed,failed:summary.failed}));if(summary.failed)process.exitCode=1;




