import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import vm from 'node:vm';
import { createStorage } from './vm-harness.mjs';

const plain=v=>JSON.parse(JSON.stringify(v));
function modules(storage=createStorage()){
  const w={JSON,Math,Number,String,Boolean,Object,Array,Set,Map,localStorage:storage};w.window=w;vm.createContext(w);
  for(const name of ['levels','progression','settings'])vm.runInContext(readFileSync(new URL('../dist/js/'+name+'.js',import.meta.url),'utf8'),w,{filename:name+'.js'});
  return w.NeonRelicModules;
}
const results=[];
function test(name,fn){try{fn();results.push({name,pass:true});console.log('PASS '+name)}catch(error){results.push({name,pass:false,error:error.stack});console.log('FAIL '+name+': '+error.message)}}
function open(storage=createStorage()){const M=modules(storage);return{M,storage,s:M.Settings.create(storage),keys:M.Settings.keys}}
const defaults={version:1,shakeEnabled:true,shakeStrength:1,crisisBorderEnabled:true};

test('empty preferences load defaults without touching storage',()=>{
  const{s,storage}=open();assert.deepEqual(plain(s.getValues()),defaults);assert.equal(s.getSnapshot().corrupt,false);assert.equal(s.getSnapshot().persisted,true);assert.equal(storage.calls.filter(c=>c.op==='set').length,0);
});
test('preference key is separate from both save domains and journal',()=>{
  const{M,keys}=open();assert.equal(keys.settings,'neon-relic.v1.settings');for(const key of Object.values(M.Progression.keys))assert.notEqual(keys.settings,key);
});
test('valid preference changes persist and reload without writing campaign records',()=>{
  const storage=createStorage({'neon-relic.v1.progress':'keep-progress','neon-relic.v1.character':'keep-character','neon-relic.v1.transaction':'keep-journal'});const{s,keys}=open(storage),before=storage.snapshot();const r=s.set({shakeEnabled:false,shakeStrength:.5,crisisBorderEnabled:false});assert.equal(r.ok,true);assert.equal(r.persisted,true);assert.deepEqual(plain(open(storage).s.getValues()),{version:1,shakeEnabled:false,shakeStrength:.5,crisisBorderEnabled:false});for(const[k,v]of Object.entries(before))assert.equal(storage.snapshot()[k],v);assert.ok(storage.getItem(keys.settings));
});
test('settings snapshots and values are independent copies',()=>{
  const{s}=open();s.getValues().shakeEnabled=false;s.getSnapshot().values.shakeStrength=.5;assert.deepEqual(plain(s.getValues()),defaults);
});
test('invalid patches are rejected atomically without even one write',()=>{
  const{s,storage}=open();for(const patch of [null,[],42,{shakeStrength:'0.5'},{shakeStrength:0},{shakeStrength:2},{shakeEnabled:1},{crisisBorderEnabled:'false'},{version:2},{unknown:true},{shakeEnabled:false,shakeStrength:.75}]){const before=JSON.stringify(s.getSnapshot()),calls=storage.calls.length;assert.equal(s.set(patch).ok,false);assert.equal(JSON.stringify(s.getSnapshot()),before);assert.equal(storage.calls.length,calls)}
});
for(const raw of ['{bad',JSON.stringify({version:2,shakeEnabled:true,shakeStrength:1,crisisBorderEnabled:true}),JSON.stringify({version:1,shakeEnabled:'false',shakeStrength:1,crisisBorderEnabled:true}),JSON.stringify({version:1,shakeEnabled:true,shakeStrength:0,crisisBorderEnabled:true})]){
  test('bad preference record is not silently overwritten: '+raw.slice(0,26),()=>{
    const storage=createStorage({'neon-relic.v1.settings':raw}),{s,keys}=open(storage);assert.equal(s.getSnapshot().corrupt,true);assert.equal(s.getSnapshot().persisted,false);assert.ok(s.getSnapshot().message);assert.deepEqual(plain(s.getValues()),defaults);s.set({});assert.equal(storage.getItem(keys.settings),raw);assert.equal(s.set({shakeEnabled:false}).ok,true);assert.equal(open(storage).s.getSnapshot().corrupt,false);
  });
}
test('write denial keeps session preferences but never claims they were saved',()=>{
  const{s,storage,keys}=open();storage.faults.set.add(keys.settings);const r=s.set({shakeStrength:.5});assert.equal(r.ok,true);assert.equal(r.persisted,false);assert.equal(s.getValues().shakeStrength,.5);assert.ok(s.getSnapshot().message);assert.equal(storage.snapshot()[keys.settings],undefined);storage.faults.set.clear();assert.equal(s.set({shakeStrength:.5}).persisted,true);assert.equal(open(storage).s.getValues().shakeStrength,.5);
});
test('read denial locks ordinary writes until explicit settings reset',()=>{
  const old=JSON.stringify({version:1,shakeEnabled:false,shakeStrength:.5,crisisBorderEnabled:false}),storage=createStorage({'neon-relic.v1.settings':old});storage.faults.get.add('neon-relic.v1.settings');const{s,keys}=open(storage),before=storage.snapshot();assert.equal(s.getSnapshot().storageAvailable,false);assert.equal(s.set({shakeEnabled:true}).persisted,false);assert.deepEqual(storage.snapshot(),before);assert.equal(s.reset().persisted,true);storage.faults.get.clear();assert.deepEqual(plain(open(storage).s.getValues()),defaults);assert.notEqual(storage.getItem(keys.settings),old);
});
test('new campaign leaves preferences intact; resetting preferences leaves campaign intact',()=>{
  const{M,storage,s,keys}=open();s.set({shakeEnabled:false,shakeStrength:.5,crisisBorderEnabled:false});const settings=storage.getItem(keys.settings),p=M.Progression.create(storage);p.newGame();p.completeLevel(1);assert.equal(storage.getItem(keys.settings),settings);const campaign=Object.fromEntries(Object.values(M.Progression.keys).map(k=>[k,storage.getItem(k)]));s.reset();for(const[k,v]of Object.entries(campaign))assert.equal(storage.getItem(k),v);
});
test('unavailable storage is safe and visible for set and reset',()=>{
  const M=modules(),s=M.Settings.create(null);assert.equal(s.getSnapshot().storageAvailable,false);assert.equal(s.set({shakeEnabled:false}).persisted,false);assert.equal(s.reset().persisted,false);assert.ok(s.getSnapshot().message);
});

test('independent golden skill parameter table matches all four reward tiers',()=>{
  const M=modules();const tiers=[
    [[],160,1,28,90,50,.42,640,60,130,80,7],
    [[1],180,1,34,115,70,.42,640,60,130,80,7],
    [[1,2],180,1.1,34,115,70,.30,760,90,160,80,7],
    [[1,2,3],200,1.1,34,115,70,.30,760,120,185,150,10]
  ];
  for(const[ids,hp,mult,melee,range,half,cd,speed,q,qr,e,er]of tiers){const s=M.Levels.getPlayerStats(ids);assert.equal(s.maxHp,hp);assert.equal(s.damageMultiplier,mult);assert.equal(s.meleeDamage,melee);assert.equal(s.meleeRadius,range);assert.ok(Math.abs(s.meleeHalfAngle-half*Math.PI/180)<1e-12);assert.equal(s.rangedDamage,21);assert.equal(s.rangedCooldown,cd);assert.equal(s.rangedSpeed,speed);assert.equal(s.whirlwindDamage,q);assert.equal(s.whirlwindRadius,qr);assert.equal(s.pierceDamage,e);assert.equal(s.pierceRadius,er);assert.equal(s.meleeCooldown,.32);assert.equal(s.whirlwindCooldown,6);assert.equal(s.pierceCooldown,5)}
});
test('frozen version-1.2 save loads new derived powers without schema writes or repeat rewards',()=>{
  const fixture=JSON.parse(readFileSync(new URL('./legacy-v1.2-save.json',import.meta.url),'utf8')),M=modules(),keys=M.Progression.keys;const storage=createStorage({[keys.progress]:JSON.stringify(fixture.progress),[keys.character]:JSON.stringify(fixture.character)}),before=storage.snapshot(),p=M.Progression.create(storage);assert.equal(p.getSnapshot().corrupt,false);assert.deepEqual(storage.snapshot(),before);const stats=p.getPlayerStats();assert.equal(stats.maxHp,200);assert.equal(stats.meleeRadius,115);assert.equal(stats.rangedCooldown,.3);assert.equal(stats.whirlwindDamage,120);assert.equal(stats.pierceRadius,10);for(const id of [1,2,3])assert.equal(p.completeLevel(id).firstClear,false);assert.deepEqual(storage.snapshot(),before);
});
test('every valid old reward prefix derives its expanded tier and remains idempotent',()=>{
  const M=modules(),k=M.Progression.keys;for(const count of [0,1,2,3]){const ids=Array.from({length:count},(_,i)=>i+1),unlocked=Array.from({length:Math.min(3,count+1)},(_,i)=>i+1);const progress={version:1,revision:6,unlockedLevels:unlocked,clearedLevels:ids,lastLevel:unlocked.at(-1)},character={version:1,revision:6,claimedRewards:ids};const storage=createStorage({[k.progress]:JSON.stringify(progress),[k.character]:JSON.stringify(character)}),before=storage.snapshot(),p=M.Progression.create(storage);assert.equal(p.getSnapshot().corrupt,false);assert.deepEqual(plain(p.getSnapshot().character.claimedRewards),ids);assert.equal(p.getPlayerStats().meleeRadius,count>=1?115:90);assert.equal(p.getPlayerStats().rangedCooldown,count>=2?.30:.42);assert.equal(p.getPlayerStats().pierceRadius,count===3?10:7);for(const id of ids)assert.equal(p.completeLevel(id).firstClear,false);assert.deepEqual(storage.snapshot(),before)}
});
test('nine wave labels and independent enemy/Boss strength table match requirements',()=>{
  const M=modules(),expected=[['哨戒苏醒','巡猎合围','信标封锁'],['裂隙伏兵','双柱夹击','脉冲围猎'],['禁区震荡','超载集结','终焉防线']];const all=[];for(const[id,hp,damage,speed,boss]of[[1,1.05,1,1,900],[2,1.3,1.15,1.06,1350],[3,1.6,1.3,1.12,1900]]){const l=M.Levels.getLevel(id);assert.deepEqual(plain(l.waveNames),expected[id-1]);all.push(...l.waveNames);assert.equal(l.hpMultiplier,hp);assert.equal(l.damageMultiplier,damage);assert.equal(l.speedMultiplier,speed);assert.equal(l.bossHp,boss);assert.equal(l.charger.windup,.45);assert.equal(l.charger.speed,900);assert.equal(l.charger.recovery,.55)}assert.equal(new Set(all).size,9);
});

const summary={iteration:4,scope:'Settings and immutable old-save/skill parameter domain tests; no browser',total:results.length,passed:results.filter(r=>r.pass).length,failed:results.filter(r=>!r.pass).length,results};writeFileSync(new URL('./settings-results.json',import.meta.url),JSON.stringify(summary,null,2));console.log(JSON.stringify({total:summary.total,passed:summary.passed,failed:summary.failed}));if(summary.failed)process.exitCode=1;
