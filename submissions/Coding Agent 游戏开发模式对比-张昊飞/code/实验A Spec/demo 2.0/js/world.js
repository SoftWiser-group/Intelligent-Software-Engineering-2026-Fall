(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,G=B.Geometry,E=B.Entities,Combat=B.Combat,Fx=B.Effects;
  const dec=(value,dt)=>value-dt<=1e-9?0:value-dt;
  function timers(w,dt) {
    const p=w.player;
    for(const id of Object.keys(p.cooldowns))p.cooldowns[id]=dec(p.cooldowns[id],dt);
    p.qChainRemaining=dec(p.qChainRemaining,dt);if(p.qChainRemaining===0)p.qNextStage=1;
    p.combo.remaining=dec(p.combo.remaining,dt);if(p.combo.remaining===0)p.combo.hitCount=0;
    p.dash.cooldownRemaining=dec(p.dash.cooldownRemaining,dt);
    if(p.dash.startedTick!==null&&w.tick-p.dash.startedTick>=C.dash.durationTicks)p.dash.startedTick=null;
    for(const e of w.enemies) {
      for(const key of ['attackRemaining','repathRemaining','alertRemaining','specialRemaining'])e[key]=dec(e[key],dt);
      if(e.kind==='boss')for(const key of ['skillRemaining','fanRemaining','lockRemaining'])e[key]=dec(e[key],dt);
    }
    for(const p of w.projectiles)p.lifeRemaining=dec(p.lifeRemaining,dt);
    for(const a of w.attacks)if(a.resolved)a.visualRemaining=dec(a.visualRemaining,dt);
    w.redFlashRemaining=dec(w.redFlashRemaining,dt);
    if(w.wave.phase==='INTERMISSION')w.wave.transitionRemaining=dec(w.wave.transitionRemaining,dt);
  }
  function resetCombo(p) {p.combo.hitCount=0;p.combo.remaining=0;}
  function startTransition(w,boss) {
    boss.transitionPending=true;boss.transitionUntilTick=w.tick+C.boss.transitionTicks;
    for(const a of w.attacks)if(a.ownerId===boss.id)Combat.cancel(w,a);
    w.projectiles=w.projectiles.filter(p=>p.ownerId!==boss.id);
    Fx.emit(w,{kind:'phase',origin:boss.pos});
  }
  function bossTransitions(w) {
    for(const boss of w.enemies)if(boss.kind==='boss'&&boss.hp>0) {
      if(boss.transitionUntilTick!==null&&w.tick>=boss.transitionUntilTick) {
        boss.phase=2;boss.transitionPending=false;boss.transitionUntilTick=null;boss.moveSpeed=C.bossPhases[2].speed;
        boss.attackRemaining=1;boss.skillRemaining=2;boss.fanRemaining=0.6;boss.lockRemaining=1.2;
      } else if(boss.transitionPending&&boss.transitionUntilTick===null&&w.tick>=boss.introUntilTick)startTransition(w,boss);
    }
  }
  function movePlayer(w,input,dt,options) {
    const p=w.player,move=input.move||{x:0,y:0},offset=Fx.viewOffset(w,options);
    const aim=input.aimPos?{x:input.aimPos.x-offset.x,y:input.aimPos.y-offset.y}:null;
    if(aim)p.facing=G.unit({x:aim.x-p.pos.x,y:aim.y-p.pos.y},p.facing);
    let acceptedDash=false;
    if(input.dashPressed&&p.dash.cooldownRemaining===0&&p.dash.startedTick===null&&p.hp>0) {
      Combat.cancel(w,Combat.busy(w,p));if(input.qBuffer)input.qBuffer.pending=false;
      p.qNextStage=1;p.qChainRemaining=0;
      p.dash.startedTick=w.tick;p.dash.direction=Math.hypot(move.x,move.y)?G.unit(move):{...p.facing};
      p.dash.cooldownRemaining=C.dash.cooldown;acceptedDash=true;
      Fx.emit(w,{kind:'dash',origin:p.pos,direction:p.dash.direction});
    }
    if(p.dash.startedTick!==null)G.moveActor(p,{x:p.dash.direction.x*C.dash.speed*dt,y:p.dash.direction.y*C.dash.speed*dt},w.obstacles,C.map);
    else if(Math.hypot(move.x,move.y)) {
      const dir=G.unit(move);G.moveActor(p,{x:dir.x*p.moveSpeed*dt,y:dir.y*p.moveSpeed*dt},w.obstacles,C.map);
    }
    if(aim)p.facing=G.unit({x:aim.x-p.pos.x,y:aim.y-p.pos.y},p.facing);
    return acceptedDash;
  }
  function acceptPlayerAction(w,input,dashed) {
    const p=w.player,buffer=input.qBuffer,pressed=input.pressed||new Set(),active=Combat.busy(w,p);
    if(dashed||p.dash.startedTick!==null)return;
    if(buffer?.pending&&!active&&p.cooldowns.meleeBasic===0){buffer.pending=false;Combat.tryPlayerAttack(w,'meleeBasic');return;}
    if(active) {
      if(buffer&&pressed.has('meleeBasic')&&active.definitionId==='meleeBasic'&&active.phase==='RECOVERY'&&active.phaseUntilTick-w.tick<=C.playerCombat.bufferTicks)buffer.pending=true;
      return;
    }
    for(const id of ['meleeBasic','rangedBasic','meleeSkill','rangedSkill'])if(pressed.has(id)&&Combat.tryPlayerAttack(w,id))break;
  }
  function deaths(w) {
    let bossDied=false;
    for(const e of w.enemies.slice().sort((a,b)=>a.id-b.id))if(e.hp<=0&&!e.deathHandled) {
      e.deathHandled=true;w.stats.kills++;if(e.variant==='elite')w.stats.eliteKills++;
      if(e.kind==='boss')bossDied=true;else if(E.nextRandom(w)<C.loot.chance)w.pickups.push(E.healthPack(w,e.pos));
      Fx.emit(w,{kind:'death',actor:e,color:C.art[e.variant==='elite'?'elite':e.kind]});
      for(const a of w.attacks)if(a.ownerId===e.id)Combat.cancel(w,a);
    }
    return bossDied;
  }
  function pickups(w) {
    for(const p of w.pickups.slice().sort((a,b)=>a.id-b.id)) {
      if(w.player.hp>=w.player.maxHp)break;
      if(!p.removed&&G.overlap(G.boxOf(w.player),G.boxOf(p))){w.player.hp=Math.min(w.player.maxHp,w.player.hp+p.healAmount);p.removed=true;}
    }
  }
  function stages(w,wasIntermission,input) {
    const v=w.wave;
    if(v.phase==='NORMAL'&&!w.enemies.some(e=>e.hp>0&&e.kind!=='boss'&&e.waveNumber===v.waveNumber)) {
      v.phase='INTERMISSION';v.transitionRemaining=C.timings.transition;v.spawnPending=true;
      w.projectiles=[];for(const a of w.attacks)if(!a.resolved)Combat.cancel(w,a);
      resetCombo(w.player);w.player.qNextStage=1;w.player.qChainRemaining=0;if(input.qBuffer)input.qBuffer.pending=false;
      Fx.emit(w,{kind:'wave'});
    } else if(wasIntermission&&v.phase==='INTERMISSION'&&v.spawnPending&&v.transitionRemaining===0) {
      v.spawnPending=false;
      if(v.waveNumber===C.waves.length){E.spawnStage(w,true);v.phase='BOSS';}
      else{v.waveNumber++;E.spawnStage(w);v.phase='NORMAL';}Fx.emit(w,{kind:'wave'});
    }
  }
  function cleanup(w) {
    w.enemies=w.enemies.filter(e=>e.hp>0);w.projectiles=w.projectiles.filter(p=>!p.removed&&p.lifeRemaining>0);
    w.attacks=w.attacks.filter(a=>!a.canceled&&!(a.phase==='DONE'&&a.visualRemaining<=0));w.pickups=w.pickups.filter(p=>!p.removed);
    const casts=new Set(),groups=new Set();
    for(const a of [...w.attacks,...w.projectiles]){if(a.castId)casts.add(String(a.castId));if(a.groupId)groups.add(String(a.groupId));}
    for(const id of Object.keys(w.castContexts))if(!casts.has(id))delete w.castContexts[id];
    for(const id of Object.keys(w.enemyGroups))if(!groups.has(id))delete w.enemyGroups[id];
  }
  function update(w,input,dt=C.timings.STEP,options={reduceMotion:false}) {
    w.tick++;w.simTime=w.tick*C.timings.STEP;const wasIntermission=w.wave.phase==='INTERMISSION';
    timers(w,dt);bossTransitions(w);Combat.advanceActions(w);
    const dashed=movePlayer(w,input,dt,options);Combat.moveCharges(w,dt);
    const intents=B.AI.update(w,dt);acceptPlayerAction(w,input,dashed);
    for(const intent of intents){const enemy=w.enemies.find(e=>e.id===intent.enemyId);if(enemy)Combat.createEnemyAttack(w,enemy,intent.definitionId);}
    Combat.applyDamageEvents(w,Combat.collectHits(w,dt));
    const bossDied=deaths(w),result=w.player.hp<=0?'DEFEAT':bossDied?'VICTORY':null;
    if(result) {
      if(result==='DEFEAT')Fx.emit(w,{kind:'death',actor:w.player,color:C.art.player});
      for(const a of w.attacks)Combat.cancel(w,a);w.projectiles=[];w.attacks=[];
      resetCombo(w.player);if(input.qBuffer)input.qBuffer.pending=false;if(result==='VICTORY')w.wave.phase='COMPLETE';
    } else {
      for(const boss of w.enemies)if(boss.kind==='boss'&&boss.hp>0&&boss.phase===1&&!boss.transitionPending&&boss.transitionUntilTick===null&&boss.hp<=boss.maxHp*C.boss.threshold) {
        boss.transitionPending=true;if(w.tick>=boss.introUntilTick)startTransition(w,boss);
      }
      pickups(w);stages(w,wasIntermission,input);Fx.update(w,dt);
    }
    cleanup(w);return result;
  }
  B.World={update};
})();
