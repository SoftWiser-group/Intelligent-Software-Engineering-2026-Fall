(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,G=B.Geometry,N=B.Navigation;
  function change(e,state) {e.aiState=state;N.clearPath(e);if(e.kind==='ranged') e.retreatGoal=null;}
  function returnHome(e,w,dt) {
    if(G.distance(e.pos,e.spawnPos)<=C.timings.arrival && G.safeSegment(e,e.pos,e.spawnPos,w)) {
      e.pos={...e.spawnPos};change(e,'REST');return;
    }
    N.moveToward(e,e.spawnPos,w,dt);
    if(G.distance(e.pos,e.spawnPos)<1e-8) change(e,'REST');
  }
  function chooseRetreat(e,w) {
    const candidates=N.cells.filter(p=>G.distance(p,w.player.pos)>=e.preferredMin && G.hasLineOfSight(p,w.player.pos,w.obstacles));
    candidates.sort((a,b)=>G.distance(a,e.pos)-G.distance(b,e.pos)||a.r-b.r||a.c-b.c);
    if(candidates.length) {N.clearPath(e);e.retreatGoal={x:candidates[0].x,y:candidates[0].y};}
    e.repathRemaining=C.timings.repath;
  }
  function rangedMove(e,w,dt) {
    const p=w.player.pos,d=G.distance(e.pos,p),los=G.hasLineOfSight(e.pos,p,w.obstacles);
    if(e.retreatGoal) {
      // Keep a committed detour through temporary occlusion, instead of oscillating at a wall corner.
      if((d>=e.preferredMin && d<=e.preferredMax && los)||d>e.preferredMax) {e.retreatGoal=null;N.clearPath(e);}
      else {N.moveToward(e,e.retreatGoal,w,dt);if(G.distance(e.pos,e.retreatGoal)<1e-8){e.retreatGoal=null;N.clearPath(e);}return;}
    }
    if(!los || d>e.preferredMax) {N.moveToward(e,p,w,dt);return;}
    if(d>=e.preferredMin) return;
    const dir=G.unit({x:e.pos.x-p.x,y:e.pos.y-p.y}),amount=e.moveSpeed*dt;
    const actual=G.moveActor(e,{x:dir.x*amount,y:dir.y*amount},w.obstacles,C.map).actual;
    if(Math.hypot(actual.x,actual.y)<amount*0.25 && e.repathRemaining===0) chooseRetreat(e,w);
  }
  function chase(e,w,dt,intents) {
    const p=w.player.pos;
    if(e.kind==='ranged') rangedMove(e,w,dt);
    else if(G.distance(e.pos,p)>e.attackRange || !G.hasLineOfSight(e.pos,p,w.obstacles)) N.moveToward(e,p,w,dt);
    e.facing=G.unit({x:p.x-e.pos.x,y:p.y-e.pos.y},e.facing);
    const dist=G.distance(e.pos,p),los=G.hasLineOfSight(e.pos,p,w.obstacles);
    if(e.kind==='boss' && e.skillRemaining===0 && dist<=C.attacks.bossSlam.radius) {
      intents.push({enemyId:e.id,definitionId:'bossSlam'});return;
    }
    const range=e.kind==='ranged'?e.fireRange:e.attackRange;
    if(e.attackRemaining===0 && dist<=range && los) intents.push({enemyId:e.id,definitionId:C[e.kind].attackId});
  }
  function update(w,dt) {
    const intents=[];
    for(const e of w.enemies.slice().sort((a,b)=>a.id-b.id)) {
      if(e.hp<=0 || e.castingAttackId!==undefined&&e.castingAttackId!==null) continue;
      const alerted=e.alertRemaining>0;
      const visible=alerted || G.distance(e.pos,w.player.pos)<=e.visionRadius;
      // Damage awareness may interrupt RETURN/REST; mere proximity still cannot interrupt RETURN.
      if(alerted && e.aiState!=='CHASE') change(e,'CHASE');
      if(e.aiState==='RETURN') {returnHome(e,w,dt);continue;}
      if(e.aiState==='REST') {
        if(visible) change(e,'CHASE');
        else {e.hp=Math.min(e.maxHp,e.hp+C[e.kind].healRate*dt);if(e.hp===e.maxHp) change(e,'IDLE');}
        continue;
      }
      if(e.aiState==='IDLE') {if(!visible) continue;change(e,'CHASE');}
      if(!visible) {change(e,'RETURN');returnHome(e,w,dt);continue;}
      chase(e,w,dt,intents);
    }
    return intents;
  }
  B.AI={update};
})();
