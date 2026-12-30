(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,G=B.Geometry;
  const id=w=>w.nextId++;
  function actor(w,kind,pos,hp) {
    const c=C[kind];
    return {id:id(w),kind,bornTick:w.tick,team:kind==='player'?'player':'enemy',pos:{...pos},halfW:c.halfW,halfH:c.halfH,
      hp,maxHp:hp,moveSpeed:c.speed,facing:{x:1,y:0}};
  }
  function createEnemy(kind,waveNumber,spawnPos,w,variant='normal') {
    const c=C[kind],wave=kind==='boss'?null:C.waves[waveNumber-1];
    const hp=kind==='boss'?c.hp:variant==='elite'?wave[kind==='melee'?'eliteMeleeHp':'eliteRangedHp']:wave[kind+'Hp'];
    const a=actor(w,kind,spawnPos,hp),d=C.attacks[c.attackId];
    Object.assign(a,{spawnPos:{...spawnPos},aiState:'IDLE',visionRadius:c.vision,alertRemaining:0,attackRemaining:d.cooldown,
      path:[],pathIndex:0,repathRemaining:0,pathGoalCell:null,waveNumber,deathHandled:false,variant,
      specialRemaining:variant==='elite'?C.attacks[kind==='melee'?'eliteMeleeDash':'eliteRangedSpread'].cooldown:0,castingAttackId:null,
      facing:G.unit({x:w.player.pos.x-spawnPos.x,y:w.player.pos.y-spawnPos.y})});
    if(variant==='elite') a.moveSpeed=C.elite[kind].speed;
    if(kind==='ranged') Object.assign(a,{preferredMin:c.preferredMin,preferredMax:c.preferredMax,fireRange:c.fireRange,projectileConfigId:d.projectileConfigId,retreatGoal:null});
    else Object.assign(a,{attackDamage:d.damage,attackRange:d.radius});
    if(kind==='boss') Object.assign(a,{skillRemaining:C.attacks.bossSlam.cooldown,phase:1,introUntilTick:w.tick+C.boss.introTicks,
      transitionUntilTick:null,transitionPending:false,fanRemaining:C.attacks.bossFan.cooldown,lockRemaining:C.attacks.bossLock.cooldown});
    return a;
  }
  function spawnStage(w,boss=false) {
    const placed=[],n=boss?1:C.waves[w.wave.waveNumber-1].count;
    for(let i=0;i<n;i++) {
      const kind=boss?'boss':i%2?'ranged':'melee',c=C[kind],requested=boss?C.map.bossSpawn:C.map.spawnPoints[i];
      const valid=p=>G.legal(c,p,w.obstacles) && G.distance(p,w.player.pos)>=C.map.spawnPlayerDistance && placed.every(e=>G.distance(e.pos,p)>=C.map.spawnEnemyDistance);
      const pos=valid(requested)?requested:B.Navigation.cells.filter(valid).slice().sort((a,b)=>G.distance(a,requested)-G.distance(b,requested)||a.r-b.r||a.c-b.c)[0];
      if(!pos) throw new Error('配置错误：找不到合法出生点');
      const variant=!boss&&C.waves[w.wave.waveNumber-1].eliteSlots.includes(i+1)?'elite':'normal';
      placed.push(createEnemy(kind,boss?null:w.wave.waveNumber,{x:pos.x,y:pos.y},w,variant));
    }
    w.enemies.push(...placed);
  }
  function createWorld(config=C,seed=config.seed) {
    const w={tick:0,simTime:0,nextId:1,rngState:seed>>>0,combatRngState:(seed^0x9E3779B9)>>>0,fxRngState:(seed^0x85EBCA6B)>>>0,
      castContexts:{},enemyGroups:{},player:null,enemies:[],projectiles:[],attacks:[],
      obstacles:config.map.obstacles.map(o=>({...o})),pickups:[],effects:[],
      wave:{phase:'NORMAL',waveNumber:1,transitionRemaining:0,spawnPending:false},redFlashRemaining:0,
      fx:{nextId:1,particles:[],trails:{},motion:{},hits:{},shake:null,core:{from:0,to:0,changedTick:0},banner:{bornTick:0,remaining:0.45},particleLimit:config.fxBudgets.particles},
      stats:{kills:0,eliteKills:0,damageDealt:0,damageTaken:0,successfulCasts:0,criticalSuccessfulCasts:0,peakHitCount:0}};
    w.player=actor(w,'player',config.player.start,config.player.hp);
    w.player.cooldowns={meleeBasic:0,rangedBasic:0,meleeSkill:0,rangedSkill:0};
    Object.assign(w.player,{activeAttackId:null,qNextStage:1,qChainRemaining:0,
      dash:{startedTick:null,direction:{x:1,y:0},cooldownRemaining:0},combo:{hitCount:0,remaining:0}});
    spawnStage(w);return w;
  }
  function nextRandom(w) {w.rngState=(Math.imul(1664525,w.rngState)+1013904223)>>>0;return w.rngState/4294967296;}
  function nextCombatRandom(w) {w.combatRngState=(Math.imul(1664525,w.combatRngState)+1013904223)>>>0;return w.combatRngState/4294967296;}
  function healthPack(w,pos) {return {id:id(w),pos:{...pos},halfW:C.loot.halfW,halfH:C.loot.halfH,healAmount:C.loot.heal,removed:false};}
  B.Entities={id,createWorld,createEnemy,spawnStage,nextRandom,nextCombatRandom,healthPack};
})();
