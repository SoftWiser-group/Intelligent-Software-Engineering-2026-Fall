import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import vm from 'node:vm';
import { createStorage } from './vm-harness.mjs';

function loadDomains(storage=createStorage()){
  const sandbox={console,JSON,Map,Set,Object,Array,Number,String,Boolean,Math,localStorage:storage};sandbox.window=sandbox;const context=vm.createContext(sandbox);
  for(const file of ['levels.js','progression.js'])vm.runInContext(readFileSync(new URL('../dist/js/'+file,import.meta.url),'utf8'),context,{filename:file});
  return sandbox.NeonRelicModules;
}
const results=[];
function test(name,fn){try{fn();results.push({name,pass:true});console.log('PASS '+name)}catch(error){results.push({name,pass:false,error:error.stack});console.log('FAIL '+name+': '+error.message)}}
const plain=value=>JSON.parse(JSON.stringify(value));
const open=(storage=createStorage())=>{const M=loadDomains(storage);return{M,storage,p:M.Progression.create(storage),keys:M.Progression.keys}};
function allRewards(p){p.selectLevel(1);for(const id of [1,2,3])assert.equal(p.completeLevel(id).ok,true)}

test('three level definitions and deep-copy geometry remain independent',()=>{
  const{M}=open();assert.equal(M.Levels.levels.length,3);assert.deepEqual(plain(M.Levels.levels.map(l=>l.waves)),[[4,6,8],[5,7,9],[6,8,10]]);assert.deepEqual(plain(M.Levels.levels.map(l=>l.bossHp)),[900,1350,1900]);const l=M.Levels.getLevel(2),original=M.Levels.getLevel(2).obstacles[0].x;l.obstacles[0].x=-100;assert.equal(M.Levels.getLevel(2).obstacles[0].x,original);assert.equal(M.Levels.getLevel(99),null);
});
test('empty storage is clean unsaved state and does not auto-write',()=>{
  const{p,storage}=open(),s=p.getSnapshot();assert.equal(s.hasSave,false);assert.equal(s.corrupt,false);assert.equal(p.canContinue(),false);assert.equal(p.isUnlocked(1),true);assert.equal(p.isUnlocked(2),false);assert.equal(p.getPlayerStats().maxHp,160);assert.equal(p.getPlayerStats().damageMultiplier,1);assert.equal(storage.calls.filter(c=>c.op==='set').length,0);
});
test('locked/invalid level selection and locked reward are rejected unchanged',()=>{
  const{p}=open(),before=JSON.stringify(p.getSnapshot());for(const id of [0,2,3,4,-1,1.5,'2',NaN]){assert.equal(p.selectLevel(id).ok,false);assert.equal(p.completeLevel(id).ok,false)}assert.equal(JSON.stringify(p.getSnapshot()),before);
});
test('valid selection persists separate progress and character records',()=>{
  const{p,storage,keys}=open();assert.equal(p.selectLevel(1).ok,true);assert.ok(storage.getItem(keys.progress));assert.ok(storage.getItem(keys.character));assert.notEqual(keys.progress,keys.character);const progress=JSON.parse(storage.getItem(keys.progress)),character=JSON.parse(storage.getItem(keys.character));assert.equal(progress.lastLevel,1);assert.equal('claimedRewards' in progress,false);assert.equal('unlockedLevels' in character,false);assert.equal(progress.revision,character.revision);assert.equal(p.canContinue(),true);
});
test('first clear one unlocks level two and grants max HP exactly once',()=>{
  const{p}=open();p.selectLevel(1);const first=p.completeLevel(1);assert.equal(first.ok,true);assert.equal(first.firstClear,true);assert.ok(first.reward);assert.equal(p.getPlayerStats().maxHp,180);assert.equal(p.isUnlocked(2),true);const second=p.completeLevel(1);assert.equal(second.ok,true);assert.equal(second.firstClear,false);assert.equal(p.getPlayerStats().maxHp,180);assert.deepEqual(plain(p.getSnapshot().character.claimedRewards),[1]);
});
test('all first clears cap permanent growth at 200 HP and 1.10 damage',()=>{
  const{p}=open();allRewards(p);assert.equal(p.getPlayerStats().maxHp,200);assert.equal(p.getPlayerStats().damageMultiplier,1.1);assert.deepEqual(plain(p.getSnapshot().progress.clearedLevels),[1,2,3]);for(let i=0;i<10;i++)for(const id of [1,2,3]){const r=p.completeLevel(id);assert.equal(r.firstClear,false)}assert.equal(p.getPlayerStats().maxHp,200);assert.equal(p.getPlayerStats().damageMultiplier,1.1);
});
test('reload preserves unique rewards, unlocks and selected unlocked level',()=>{
  const{p,storage}=open();p.selectLevel(1);p.completeLevel(1);p.completeLevel(2);p.selectLevel(3);const r=open(storage).p;assert.equal(r.canContinue(),true);assert.equal(r.getSnapshot().progress.lastLevel,3);assert.equal(r.getPlayerStats().maxHp,180);assert.equal(r.getPlayerStats().damageMultiplier,1.1);assert.equal(r.completeLevel(2).firstClear,false);
});
test('snapshot and stats callers cannot mutate saved manager state',()=>{
  const{p}=open();p.selectLevel(1);const s=p.getSnapshot();s.progress.unlockedLevels.push(3);s.character.claimedRewards.push(3);assert.equal(p.isUnlocked(3),false);assert.equal(p.getPlayerStats().maxHp,160);
});
test('new game resets both domains but preserves unrelated preference data',()=>{
  const{p,storage,keys}=open();allRewards(p);storage.setItem('unrelatedPreference','keep');const reset=p.newGame();assert.equal(reset.ok,true);assert.equal(p.getPlayerStats().maxHp,160);assert.equal(p.getPlayerStats().damageMultiplier,1);assert.deepEqual(plain(p.getSnapshot().progress.unlockedLevels),[1]);assert.deepEqual(plain(p.getSnapshot().character.claimedRewards),[]);assert.equal(storage.getItem('unrelatedPreference'),'keep');const reload=open(storage).p;assert.equal(reload.getPlayerStats().maxHp,160);assert.equal(reload.isUnlocked(2),false);assert.equal(storage.getItem(keys.journal),null);
});
for(const domain of ['progress','character']){
  test('malformed '+domain+' JSON is reported and preserved until explicit new game',()=>{
    const{p,storage,keys}=open();p.selectLevel(1);storage.setItem(keys[domain],'{invalid');const before=storage.snapshot(),bad=open(storage).p;assert.equal(bad.getSnapshot().corrupt,true);assert.equal(bad.canContinue(),false);assert.equal(bad.selectLevel(1).ok,false);assert.equal(bad.completeLevel(1).ok,false);assert.deepEqual(storage.snapshot(),before);assert.equal(bad.newGame().ok,true);assert.equal(open(storage).p.getSnapshot().corrupt,false);
  });
  test('unsupported '+domain+' save version does not get silently overwritten',()=>{
    const{p,storage,keys}=open();p.selectLevel(1);const record=JSON.parse(storage.getItem(keys[domain]));record.version=999;storage.setItem(keys[domain],JSON.stringify(record));const before=storage.snapshot();assert.equal(open(storage).p.getSnapshot().corrupt,true);assert.deepEqual(storage.snapshot(),before);
  });
  test('missing '+domain+' record cannot silently reset the other domain',()=>{
    const{p,storage,keys}=open();p.selectLevel(1);p.completeLevel(1);storage.removeItem(keys[domain]);const before=storage.snapshot();assert.equal(open(storage).p.getSnapshot().corrupt,true);assert.deepEqual(storage.snapshot(),before);
  });
}
test('revision mismatch without a valid journal is preserved as corrupt',()=>{
  const{p,storage,keys}=open();p.selectLevel(1);const c=JSON.parse(storage.getItem(keys.character));c.revision+=1;storage.setItem(keys.character,JSON.stringify(c));const before=storage.snapshot();assert.equal(open(storage).p.getSnapshot().corrupt,true);assert.deepEqual(storage.snapshot(),before);
});
test('impossible reward/unlock fields are rejected without normalization overwrites',()=>{
  const{p,storage,keys}=open();p.selectLevel(1);const c=JSON.parse(storage.getItem(keys.character));c.claimedRewards=[99];storage.setItem(keys.character,JSON.stringify(c));const before=storage.snapshot();assert.equal(open(storage).p.getSnapshot().corrupt,true);assert.deepEqual(storage.snapshot(),before);
});
test('read denial does not crash and clearly reports unavailable persistence',()=>{
  const storage=createStorage();storage.faults.get.add('*');const{p}=open(storage),s=p.getSnapshot();assert.equal(s.storageAvailable,false);assert.ok(s.message);assert.equal(s.persisted,false);
});
test('journal first-write failure leaves both disk domains unchanged, memory reward once',()=>{
  const{p,storage,keys}=open();p.selectLevel(1);const before=storage.snapshot();storage.faults.set.add(keys.journal);const result=p.completeLevel(1);assert.equal(result.ok,true);assert.equal(result.persisted,false);assert.equal(p.getPlayerStats().maxHp,180);assert.equal(p.completeLevel(1).firstClear,false);assert.deepEqual(storage.snapshot(),before);assert.ok(p.getSnapshot().message);storage.faults.set.clear();assert.equal(p.retrySave().persisted,true);assert.equal(open(storage).p.getPlayerStats().maxHp,180);
});
for(const failedDomain of ['progress','character']){
  test('journal recovers '+failedDomain+' partial-write failure atomically on reload',()=>{
    const{p,storage,keys}=open();p.selectLevel(1);storage.faults.set.add(keys[failedDomain]);const r=p.completeLevel(1);assert.equal(r.persisted,false);assert.equal(r.firstClear,true);assert.ok(storage.getItem(keys.journal));storage.faults.set.clear();const recovered=open(storage).p;assert.equal(recovered.getSnapshot().corrupt,false);assert.equal(recovered.getPlayerStats().maxHp,180);assert.equal(recovered.isUnlocked(2),true);assert.equal(recovered.completeLevel(1).firstClear,false);assert.equal(recovered.getSnapshot().progress.revision,recovered.getSnapshot().character.revision);assert.equal(storage.getItem(keys.journal),null);
  });
}
test('journal cleanup failure cannot roll back a later new game to old rewards',()=>{
  const{p,storage,keys}=open();p.selectLevel(1);storage.faults.remove.add(keys.journal);p.completeLevel(1);assert.ok(storage.getItem(keys.journal));p.newGame();assert.equal(p.getPlayerStats().maxHp,160);storage.faults.remove.clear();const recovered=open(storage).p;assert.equal(recovered.getPlayerStats().maxHp,160);assert.equal(recovered.isUnlocked(2),false);assert.equal(recovered.getSnapshot().corrupt,false);
});
test('recovery with writes still denied keeps a visible unsaved in-memory transaction',()=>{
  const{p,storage,keys}=open();p.selectLevel(1);storage.faults.set.add(keys.character);p.completeLevel(1);const recovering=open(storage).p;assert.equal(recovering.getSnapshot().corrupt,false);assert.equal(recovering.getPlayerStats().maxHp,180);assert.equal(recovering.getSnapshot().persisted,false);assert.ok(recovering.getSnapshot().message);storage.faults.set.clear();assert.equal(recovering.retrySave().persisted,true);assert.equal(open(storage).p.getPlayerStats().maxHp,180);
});
test('invalid journal cannot overwrite otherwise valid saved records',()=>{
  const{p,storage,keys}=open();p.selectLevel(1);const goodProgress=storage.getItem(keys.progress),goodCharacter=storage.getItem(keys.character);storage.setItem(keys.journal,'{bad');const broken=open(storage).p;assert.equal(broken.getSnapshot().corrupt,true);assert.equal(storage.getItem(keys.progress),goodProgress);assert.equal(storage.getItem(keys.character),goodCharacter);
});

test('QA-006 read-denied session cannot overwrite unread existing rewards',()=>{
  const{p,storage}=open();allRewards(p);const before=storage.snapshot();storage.faults.get.add('*');const unread=open(storage).p,r=unread.selectLevel(1);assert.equal(r.ok,true);assert.equal(r.persisted,false);assert.ok(unread.getSnapshot().message);assert.deepEqual(storage.snapshot(),before);assert.equal(unread.retrySave().persisted,false);assert.deepEqual(storage.snapshot(),before);
});
test('same-revision disagreement between rewards and clears is preserved as corrupt',()=>{
  const{p,storage,keys}=open();p.selectLevel(1);const c=JSON.parse(storage.getItem(keys.character));c.claimedRewards=[1];storage.setItem(keys.character,JSON.stringify(c));const before=storage.snapshot();assert.equal(open(storage).p.getSnapshot().corrupt,true);assert.deepEqual(storage.snapshot(),before);
});
test('stale valid journal never rolls a newer coherent pair back',()=>{
  const{p,storage,keys}=open();p.selectLevel(1);const old=p.getSnapshot();allRewards(p);storage.setItem(keys.journal,JSON.stringify({version:1,progress:old.progress,character:old.character}));const r=open(storage).p;assert.equal(r.getPlayerStats().maxHp,200);assert.equal(r.getPlayerStats().damageMultiplier,1.1);assert.deepEqual(plain(r.getSnapshot().character.claimedRewards),[1,2,3]);assert.equal(storage.getItem(keys.journal),null);
});
test('QA-006 explicit new game can deliberately replace unread old data after confirmation boundary',()=>{
  const{p,storage}=open();allRewards(p);storage.faults.get.add('*');const locked=open(storage).p;assert.equal(locked.getSnapshot().storageAvailable,false);assert.equal(locked.newGame().ok,true);storage.faults.get.clear();const reset=open(storage).p;assert.equal(reset.getPlayerStats().maxHp,160);assert.equal(reset.isUnlocked(2),false);assert.equal(reset.getSnapshot().corrupt,false);
});
const summary={iteration:3,scope:'Levels/Progression modules in Node VM + fault-injected localStorage stub',total:results.length,passed:results.filter(r=>r.pass).length,failed:results.filter(r=>!r.pass).length,results};
writeFileSync(new URL('./progression-results.json',import.meta.url),JSON.stringify(summary,null,2));console.log(JSON.stringify({total:summary.total,passed:summary.passed,failed:summary.failed}));if(summary.failed)process.exitCode=1;



