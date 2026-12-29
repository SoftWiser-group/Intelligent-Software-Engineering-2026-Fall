(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,G=B.Geometry,E=B.Entities,Fx=B.Effects;
  const ownerOf=(w,a)=>a.ownerId===w.player.id?w.player:w.enemies.find(e=>e.id===a.ownerId);
  const busy=(w,actor)=>w.attacks.find(a=>a.id===(actor.team==='player'?actor.activeAttackId:actor.castingAttackId)&&!a.canceled&&a.phase!=='DONE');
  const immune=w=>w.player.dash.startedTick!==null&&w.tick-w.player.dash.startedTick<C.dash.protectionTicks;
  function release(w,a) {
    const owner=ownerOf(w,a);if(!owner)return;
    const key=owner.team==='player'?'activeAttackId':'castingAttackId';if(owner[key]===a.id)owner[key]=null;
  }
  function cancel(w,a) {if(a){a.canceled=true;a.phase='DONE';release(w,a);}}
  function setPhase(w,a,phase,ticks) {a.phase=phase;a.phaseStartedTick=w.tick;a.phaseUntilTick=w.tick+ticks;}
  function begin(w,owner,id,extra={}) {
    const base=C.attacks[id],phase=owner.kind==='boss'?C.bossPhases[owner.phase][id]||{}:{};
    const d={...base,...phase,...extra};
    const a={...d,id:E.id(w),definitionId:id,ownerId:owner.id,team:owner.team,castId:null,groupId:null,
      origin:{...owner.pos},direction:{...owner.facing},stage:extra.stage||0,baseDamage:d.damage,
      windupRemaining:d.windupTicks*C.timings.STEP,visualRemaining:0,resolved:false,canceled:false,chargeBlocked:false};
    setPhase(w,a,'WINDUP',d.windupTicks);w.attacks.push(a);
    if(owner.team==='player')owner.activeAttackId=a.id;else owner.castingAttackId=a.id;
    return a;
  }
  function tryPlayerAttack(w,id) {
    const p=w.player;
    if(p.hp<=0||!Object.hasOwn(p.cooldowns,id)||p.cooldowns[id]>0||busy(w,p)||p.dash.startedTick!==null)return false;
    const stage=id==='meleeBasic'?p.qNextStage:0,extra=stage?{...C.playerCombat.qStages[stage-1],stage}:{};
    const a=begin(w,p,id,extra),critical=E.nextCombatRandom(w)<C.playerCombat.criticalChance;
    const comboMultiplier=1+0.05*Math.min(Math.floor(p.combo.hitCount/3),5),castId=E.id(w);
    const plannedDamage=Math.round(a.baseDamage*comboMultiplier*(critical?C.playerCombat.criticalMultiplier:1));
    w.castContexts[castId]={id:castId,actionId:id,stage,critical,comboMultiplier,plannedDamage,credited:false};
    a.castId=castId;a.damage=plannedDamage;a.critical=critical;p.cooldowns[id]=a.cooldown;
    if(stage){p.qNextStage=stage%3+1;p.qChainRemaining=C.playerCombat.chainTicks*C.timings.STEP;}
    return true;
  }
  function createEnemyAttack(w,e,id) {
    if(e.hp<=0||busy(w,e))return false;
    let goal=null;
    if(id==='eliteMeleeDash') {
      const distance=G.distance(e.pos,w.player.pos),dir=G.unit({x:w.player.pos.x-e.pos.x,y:w.player.pos.y-e.pos.y});
      goal={x:e.pos.x+dir.x*Math.min(distance,C.elite.melee.travel),y:e.pos.y+dir.y*Math.min(distance,C.elite.melee.travel)};
      if(!G.safeSegment(e,e.pos,goal,w))return false;
    }
    const a=begin(w,e,id);
    if(id==='bossLock')a.origin={...w.player.pos};
    if(goal)a.chargeGoal=goal;
    if(a.mode==='spread') {
      a.groupId=E.id(w);w.enemyGroups[a.groupId]={id:a.groupId,ownerId:e.id,playerContactConsumed:false};
    }
    if(id==='bossSlam')e.skillRemaining=a.cooldown;
    else if(id==='bossFan')e.fanRemaining=a.cooldown;
    else if(id==='bossLock')e.lockRemaining=a.cooldown;
    else if(id==='eliteMeleeDash'||id==='eliteRangedSpread')e.specialRemaining=a.cooldown;
    else e.attackRemaining=a.cooldown;
    return true;
  }
  function advanceActions(w) {
    for(const a of w.attacks) {
      if(a.canceled)continue;
      if(a.phase==='RECOVERY'&&w.tick>=a.phaseUntilTick){setPhase(w,a,'DONE',0);release(w,a);}
      if(a.phase==='WINDUP') {
        a.windupRemaining=Math.max(0,(a.phaseUntilTick-w.tick)*C.timings.STEP);
        if(a.mode==='chargeCircle'&&w.tick>=a.phaseUntilTick)setPhase(w,a,'CHARGE',a.chargeTicks);
      }
    }
  }
  function moveCharges(w,dt) {
    for(const a of w.attacks)if(!a.canceled&&a.phase==='CHARGE'&&w.tick<a.phaseUntilTick) {
      const owner=ownerOf(w,a);if(!owner||owner.hp<=0)continue;
      const distance=G.distance(owner.pos,a.chargeGoal),amount=Math.min(a.chargeSpeed*dt,distance);
      if(amount<1e-9)continue;
      const dir=G.unit({x:a.chargeGoal.x-owner.pos.x,y:a.chargeGoal.y-owner.pos.y});
      const result=G.moveActor(owner,{x:dir.x*amount,y:dir.y*amount},w.obstacles,C.map);
      if(result.blocked&&G.distance(owner.pos,a.chargeGoal)>1e-6)a.chargeBlocked=true;
    }
  }
  function projectile(w,a,direction) {
    const p=C.projectiles[a.projectileConfigId];
    w.projectiles.push({id:E.id(w),ownerId:a.ownerId,team:a.team,attackDefinitionId:a.definitionId,castId:a.castId,groupId:a.groupId,
      pos:{...a.origin},previousPos:{...a.origin},direction:{...direction},speed:p.speed,halfW:p.halfW,halfH:p.halfH,
      damage:a.damage,critical:!!a.critical,lifeRemaining:p.life,removed:false,behavior:a.behavior||'direct',explosionRadius:a.explosionRadius||0});
  }
  function damageEvent(a,target) {
    return {sourceId:a.ownerId,attackId:a.id,targetId:target.id,amount:a.damage,hitPos:{...target.pos},
      castId:a.castId||null,groupId:a.groupId||null,critical:!!a.critical};
  }
  function rangeHits(w,a,targets,events) {
    for(const target of targets) {
      if(target.team===a.team||target.hp<=0)continue;
      const distance=G.distance(a.origin,target.pos);if(distance>a.radius+1e-9)continue;
      if(a.mode==='sector'&&distance>0) {
        const dot=(a.direction.x*(target.pos.x-a.origin.x)+a.direction.y*(target.pos.y-a.origin.y))/distance;
        if(dot<Math.cos(a.angle/2)-1e-12)continue;
      }
      if(G.hasLineOfSight(a.origin,target.pos,w.obstacles))events.push(damageEvent(a,target));
    }
  }
  function resolve(w,a,targets,events) {
    const owner=ownerOf(w,a);if(!owner||owner.hp<=0){cancel(w,a);return;}
    if(a.team==='player')a.origin={...owner.pos};
    if(a.mode==='chargeCircle')a.origin={...owner.pos};
    if(a.mode==='projectile')projectile(w,a,a.direction);
    else if(a.mode==='spread')for(const angle of a.angles)projectile(w,a,{x:a.direction.x*Math.cos(angle)-a.direction.y*Math.sin(angle),y:a.direction.x*Math.sin(angle)+a.direction.y*Math.cos(angle)});
    else if(!a.chargeBlocked)rangeHits(w,a,targets,events);
    a.resolved=true;a.visualRemaining=a.visualDuration;
    setPhase(w,a,'RECOVERY',a.recoveryTicks);
    Fx.emit(w,{kind:'attack',attack:a,origin:a.origin,color:a.team==='enemy'?C.art.danger:C.art.player});
  }
  function boundaryHit(p,end) {
    let first=null;
    for(const [axis,lo,hi] of [['x',p.halfW,C.map.width-p.halfW],['y',p.halfH,C.map.height-p.halfH]]) {
      const start=p.pos[axis],dest=end[axis],d=dest-start;
      if(start<lo||start>hi)return 0;
      if(dest<lo||dest>hi){const t=((dest<lo?lo:hi)-start)/d;first=first===null?t:Math.min(first,t);}
    }
    return first;
  }
  function moveProjectile(w,p,targets,dt,events) {
    if(p.removed||p.lifeRemaining<=0){p.removed=true;return;}
    p.previousPos={...p.pos};const end={x:p.pos.x+p.direction.x*p.speed*dt,y:p.pos.y+p.direction.y*p.speed*dt},hits=[];
    const boundary=boundaryHit(p,end);if(boundary!==null)hits.push({t:boundary,priority:0,id:0,kind:'boundary'});
    for(const obstacle of w.obstacles){const h=G.sweepAabb(p.pos,end,p.halfW,p.halfH,obstacle);if(h)hits.push({t:h.t,priority:0,id:0,kind:'wall'});}
    for(const target of targets)if(target.hp>0&&target.team!==p.team){const h=G.sweepAabb(p.pos,end,p.halfW,p.halfH,G.boxOf(target));if(h)hits.push({t:h.t,priority:1,id:target.id,target,kind:'actor'});}
    hits.sort((a,b)=>Math.abs(a.t-b.t)>1e-9?a.t-b.t:a.priority-b.priority||a.id-b.id);
    const hit=hits[0];if(!hit){p.pos=end;return;}
    p.pos={x:p.pos.x+(end.x-p.pos.x)*hit.t,y:p.pos.y+(end.y-p.pos.y)*hit.t};p.removed=true;
    if(p.behavior==='explode'&&hit.kind!=='boundary') {
      rangeHits(w,{...p,origin:p.pos,radius:p.explosionRadius,mode:'circle'},targets,events);
      Fx.emit(w,{kind:'explosion',origin:p.pos,radius:p.explosionRadius});
    } else if(hit.target&&p.behavior!=='explode')events.push(damageEvent(p,hit.target));
  }
  function collectHits(w,dt) {
    const targets=[w.player,...w.enemies].filter(a=>a.hp>0),events=[];
    for(const a of w.attacks)if(!a.canceled&&!a.resolved&&(a.phase==='WINDUP'||a.phase==='CHARGE')&&w.tick>=a.phaseUntilTick)resolve(w,a,targets,events);
    for(const p of w.projectiles)moveProjectile(w,p,targets,dt,events);
    return events;
  }
  function applyDamageEvents(w,events) {
    const targets=new Map([w.player,...w.enemies].filter(a=>a.hp>0).map(a=>[a.id,a])),seen=new Set(),deadIds=[],hitCasts=new Set();
    let playerHurt=false;
    const sorted=events.slice().sort((a,b)=>a.targetId-b.targetId||a.attackId-b.attackId||a.sourceId-b.sourceId);
    for(const event of sorted) {
      const key=event.attackId+':'+event.targetId,target=targets.get(event.targetId);
      if(seen.has(key)||!target)continue;seen.add(key);
      if(event.groupId&&target.team==='player') {
        const group=w.enemyGroups[event.groupId];if(!group||group.playerContactConsumed)continue;
        group.playerContactConsumed=true;
      }
      if(target.team==='player'&&immune(w))continue;
      const actual=Math.min(Math.max(0,event.amount),target.hp);if(actual<=0)continue;
      target.hp=G.clamp(target.hp-actual,0,target.maxHp);
      if(target.team==='enemy'&&event.sourceId===w.player.id) {
        w.stats.damageDealt+=actual;if(target.hp>0)target.alertRemaining=C.timings.alertDuration;
        if(event.castId&&w.castContexts[event.castId])hitCasts.add(event.castId);
      }
      if(target.team==='player'){playerHurt=true;w.stats.damageTaken+=actual;w.redFlashRemaining=C.timings.redFlash;}
      Fx.emit(w,{kind:'damage',origin:event.hitPos,actor:target,amount:actual,critical:event.critical,color:C.art[target.kind]});
      if(target.hp===0)deadIds.push(target.id);
    }
    // Credit casts first, then clear combo on real player damage: iteration order cannot change the outcome.
    for(const id of hitCasts) {
      const context=w.castContexts[id];if(context.credited)continue;context.credited=true;
      w.stats.successfulCasts++;if(context.critical)w.stats.criticalSuccessfulCasts++;
      const combo=w.player.combo;combo.hitCount=Math.min(C.playerCombat.comboCap,combo.hitCount+1);combo.remaining=C.playerCombat.comboTicks*C.timings.STEP;
      w.stats.peakHitCount=Math.max(w.stats.peakHitCount,combo.hitCount);
      if(context.actionId==='meleeBasic'&&context.stage===3)Fx.shake(w,1.5,0.1);
      if(context.actionId==='meleeSkill')Fx.shake(w,2,0.12);
      if(context.actionId==='rangedSkill')Fx.shake(w,2.5,0.14);
    }
    if(playerHurt){w.player.combo.hitCount=0;w.player.combo.remaining=0;}
    return {deadIds};
  }
  B.Combat={tryPlayerAttack,createEnemyAttack,advanceActions,moveCharges,collectHits,applyDamageEvents,busy,cancel,immune};
})();
