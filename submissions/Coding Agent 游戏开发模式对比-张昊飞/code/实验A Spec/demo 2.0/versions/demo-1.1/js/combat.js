(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,G=B.Geometry,E=B.Entities;
  function create(w,owner,definitionId) {
    const d=C.attacks[definitionId];
    if(d.mode==='projectile') {
      const p=C.projectiles[d.projectileConfigId];
      w.projectiles.push({id:E.id(w),ownerId:owner.id,team:owner.team,attackDefinitionId:d.id,
        pos:{...owner.pos},previousPos:{...owner.pos},direction:{...owner.facing},speed:p.speed,halfW:p.halfW,halfH:p.halfH,
        damage:d.damage,lifeRemaining:p.life,removed:false});
    } else {
      const a={id:E.id(w),definitionId:d.id,ownerId:owner.id,team:owner.team,origin:{...owner.pos},direction:{...owner.facing},
        windupRemaining:d.windup,visualRemaining:0,resolved:false,canceled:false};
      w.attacks.push(a);if(d.id==='bossSlam') owner.castingAttackId=a.id;
    }
  }
  function tryPlayerAttack(w,id) {
    const p=w.player;
    if(p.hp<=0 || !Object.hasOwn(p.cooldowns,id) || p.cooldowns[id]>0) return false;
    create(w,p,id);p.cooldowns[id]=C.attacks[id].cooldown;return true;
  }
  function createEnemyAttack(w,e,id) {
    if(e.hp<=0) return;
    create(w,e,id);
    if(id==='bossSlam') e.skillRemaining=C.attacks[id].cooldown;else e.attackRemaining=C.attacks[id].cooldown;
  }
  function rangeHits(w,a,targets,events) {
    const d=C.attacks[a.definitionId];
    for(const t of targets) {
      if(t.team===a.team || t.hp<=0) continue;
      const dist=G.distance(a.origin,t.pos);
      if(dist>d.radius+1e-9) continue;
      if(d.mode==='sector' && dist>0) {
        const dot=(a.direction.x*(t.pos.x-a.origin.x)+a.direction.y*(t.pos.y-a.origin.y))/dist;
        if(dot<Math.cos(d.angle/2)-1e-12) continue;
      }
      if(G.hasLineOfSight(a.origin,t.pos,w.obstacles)) events.push(event(a.ownerId,a.id,t,d.damage));
    }
    a.resolved=true;a.visualRemaining=d.visualDuration;
    const owner=w.enemies.find(e=>e.id===a.ownerId);
    if(owner && owner.castingAttackId===a.id) owner.castingAttackId=null;
  }
  const event=(sourceId,attackId,t,amount)=>({sourceId,attackId,targetId:t.id,amount,hitPos:{...t.pos}});
  function boundaryHit(p,end) {
    let first=null;
    for(const [axis,lo,hi] of [['x',p.halfW,C.map.width-p.halfW],['y',p.halfH,C.map.height-p.halfH]]) {
      const start=p.pos[axis],dest=end[axis],d=dest-start;
      if(start<lo||start>hi) return 0;
      if(dest<lo||dest>hi) {const t=((dest<lo?lo:hi)-start)/d;first=first===null?t:Math.min(first,t);}
    }
    return first;
  }
  function projectileHit(w,p,targets,dt,events) {
    if(p.removed||p.lifeRemaining===0) {p.removed=true;return;}
    p.previousPos={...p.pos};
    const end={x:p.pos.x+p.direction.x*p.speed*dt,y:p.pos.y+p.direction.y*p.speed*dt},hits=[];
    const boundary=boundaryHit(p,end);if(boundary!==null) hits.push({t:boundary,priority:0,id:0});
    for(const o of w.obstacles) {
      const h=G.sweepAabb(p.pos,end,p.halfW,p.halfH,o);
      if(h) hits.push({t:h.t,priority:0,id:0});
    }
    for(const target of targets) if(target.hp>0&&target.team!==p.team) {
      const h=G.sweepAabb(p.pos,end,p.halfW,p.halfH,G.boxOf(target));
      if(h) hits.push({t:h.t,priority:1,id:target.id,target});
    }
    hits.sort((a,b)=>Math.abs(a.t-b.t)>1e-9?a.t-b.t:a.priority-b.priority||a.id-b.id);
    const hit=hits[0];
    if(hit) {
      p.pos={x:p.pos.x+(end.x-p.pos.x)*hit.t,y:p.pos.y+(end.y-p.pos.y)*hit.t};p.removed=true;
      if(hit.target) events.push(event(p.ownerId,p.id,hit.target,p.damage));
    } else p.pos=end;
  }
  function collectHits(w,dt) {
    const targets=[w.player,...w.enemies].filter(a=>a.hp>0),events=[];
    for(const a of w.attacks) if(!a.canceled&&!a.resolved&&a.windupRemaining===0) rangeHits(w,a,targets,events);
    for(const p of w.projectiles) projectileHit(w,p,targets,dt,events);
    return events;
  }
  function applyDamageEvents(w,events) {
    const targets=new Map([w.player,...w.enemies].filter(a=>a.hp>0).map(a=>[a.id,a])),seen=new Set(),deadIds=[];
    const sorted=events.slice().sort((a,b)=>a.targetId-b.targetId||a.attackId-b.attackId||a.sourceId-b.sourceId);
    for(const e of sorted) {
      const k=e.attackId+':'+e.targetId,t=targets.get(e.targetId);
      if(seen.has(k)||!t) continue;seen.add(k);
      const actual=Math.min(Math.max(0,e.amount),t.hp);
      if(actual<=0) continue;
      t.hp=G.clamp(t.hp-actual,0,t.maxHp);
      // Actual player damage reveals the attacker, including outside vision and during a return home.
      if(t.team==='enemy' && t.hp>0 && e.sourceId===w.player.id) t.alertRemaining=C.timings.alertDuration;
      w.effects.push({id:E.id(w),kind:'damage',origin:{x:e.hitPos.x,y:e.hitPos.y-t.halfH-8},amount:actual,remaining:C.timings.textLife});
      if(t.team==='player') w.redFlashRemaining=C.timings.redFlash;
      if(t.hp===0) deadIds.push(t.id);
    }
    return {deadIds};
  }
  B.Combat={tryPlayerAttack,createEnemyAttack,collectHits,applyDamageEvents};
})();
