(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,G=B.Geometry,E=B.Entities;
  const dec=(value,dt)=>value-dt<=1e-9?0:value-dt;
  function timers(w,dt) {
    for(const id of Object.keys(w.player.cooldowns)) w.player.cooldowns[id]=dec(w.player.cooldowns[id],dt);
    for(const e of w.enemies) {
      e.attackRemaining=dec(e.attackRemaining,dt);e.repathRemaining=dec(e.repathRemaining,dt);
      e.alertRemaining=dec(e.alertRemaining,dt);
      if(e.kind==='boss') e.skillRemaining=dec(e.skillRemaining,dt);
    }
    for(const p of w.projectiles) p.lifeRemaining=dec(p.lifeRemaining,dt);
    for(const a of w.attacks) {
      if(a.resolved) a.visualRemaining=dec(a.visualRemaining,dt);else a.windupRemaining=dec(a.windupRemaining,dt);
    }
    for(const f of w.effects) f.remaining=dec(f.remaining,dt);
    w.redFlashRemaining=dec(w.redFlashRemaining,dt);
    if(w.wave.phase==='INTERMISSION') w.wave.transitionRemaining=dec(w.wave.transitionRemaining,dt);
  }
  function movePlayer(w,input,dt) {
    const p=w.player,move=input.move||{x:0,y:0},length=Math.hypot(move.x,move.y);
    if(length) G.moveActor(p,{x:move.x/length*p.moveSpeed*dt,y:move.y/length*p.moveSpeed*dt},w.obstacles,C.map);
    if(input.aimPos) p.facing=G.unit({x:input.aimPos.x-p.pos.x,y:input.aimPos.y-p.pos.y},p.facing);
  }
  function deaths(w) {
    let bossDied=false;
    for(const e of w.enemies.slice().sort((a,b)=>a.id-b.id)) if(e.hp<=0&&!e.deathHandled) {
      e.deathHandled=true;
      if(e.kind==='boss') bossDied=true;
      else if(E.nextRandom(w)<C.loot.chance) w.pickups.push(E.healthPack(w,e.pos));
      for(const a of w.attacks) if(a.ownerId===e.id&&!a.resolved) a.canceled=true;
      if(e.kind==='boss') e.castingAttackId=null;
    }
    return bossDied;
  }
  function pickups(w) {
    for(const p of w.pickups.slice().sort((a,b)=>a.id-b.id)) {
      if(w.player.hp>=w.player.maxHp) break;
      if(!p.removed&&G.overlap(G.boxOf(w.player),G.boxOf(p))) {w.player.hp=Math.min(w.player.maxHp,w.player.hp+p.healAmount);p.removed=true;}
    }
  }
  function stages(w,wasIntermission) {
    const v=w.wave;
    if(v.phase==='NORMAL'&&!w.enemies.some(e=>e.hp>0&&(e.kind==='melee'||e.kind==='ranged')&&e.waveNumber===v.waveNumber)) {
      v.phase='INTERMISSION';v.transitionRemaining=C.timings.transition;v.spawnPending=true;
      w.projectiles=[];w.attacks=w.attacks.filter(a=>a.resolved&&!a.canceled);
    } else if(wasIntermission&&v.phase==='INTERMISSION'&&v.spawnPending&&v.transitionRemaining===0) {
      v.spawnPending=false;
      if(v.waveNumber===C.waves.length) {E.spawnStage(w,true);v.phase='BOSS';}
      else {v.waveNumber++;E.spawnStage(w);v.phase='NORMAL';}
    }
  }
  function cleanup(w) {
    w.enemies=w.enemies.filter(e=>e.hp>0);
    w.projectiles=w.projectiles.filter(p=>!p.removed&&p.lifeRemaining>0);
    w.attacks=w.attacks.filter(a=>!a.canceled&&(!a.resolved||a.visualRemaining>0));
    w.pickups=w.pickups.filter(p=>!p.removed);w.effects=w.effects.filter(f=>f.remaining>0);
  }
  function update(w,input,dt=C.timings.STEP) {
    // SPEC 6.2: tick -> existing timers -> movement -> attacks -> all hits -> damage -> deaths -> stages.
    w.tick++;w.simTime=w.tick*C.timings.STEP;
    const wasIntermission=w.wave.phase==='INTERMISSION';
    timers(w,dt);movePlayer(w,input,dt);
    const intents=B.AI.update(w,dt),pressed=input.pressed||new Set();
    for(const id of ['meleeBasic','rangedBasic','meleeSkill','rangedSkill']) if(pressed.has(id)) B.Combat.tryPlayerAttack(w,id);
    for(const i of intents) {const e=w.enemies.find(e=>e.id===i.enemyId);if(e&&e.hp>0) B.Combat.createEnemyAttack(w,e,i.definitionId);}
    // Collect both sides before changing HP, so a same-step lethal hit cannot erase an already formed attack.
    B.Combat.applyDamageEvents(w,B.Combat.collectHits(w,dt));
    const bossDied=deaths(w),result=w.player.hp<=0?'DEFEAT':bossDied?'VICTORY':null;
    if(result) {w.projectiles=[];w.attacks=[];if(result==='VICTORY') w.wave.phase='COMPLETE';}
    else {pickups(w);stages(w,wasIntermission);}
    cleanup(w);return result;
  }
  B.World={update};
})();
