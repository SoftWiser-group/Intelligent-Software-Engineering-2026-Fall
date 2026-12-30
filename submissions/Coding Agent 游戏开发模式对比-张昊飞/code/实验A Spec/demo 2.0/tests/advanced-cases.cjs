const assert=require('node:assert/strict');
module.exports=function({B,C,G,E,STEP,runtime,empty,enemy,run,input,test,near,same,hurt,playerHit,assertLegal,killWave}) {
  const arena=()=>{const w=empty();w.player.pos={x:200,y:100};return w;};
  const target=(w,x=250,y=100)=>enemy(w,'melee',x,y);
  const coldBoss=(w,x=500,y=100)=>{const e=enemy(w,'boss',x,y,false);e.introUntilTick=0;e.attackRemaining=e.skillRemaining=e.fanRemaining=e.lockRemaining=60;return e;};
  const event=(w,t,amount,id=E.id(w),extra={})=>({sourceId:999,attackId:id,targetId:t.id,amount,hitPos:{...t.pos},...extra});
  test('T01','three exact Q timings, one late buffer and 54-tick chain expiry',()=>{
    const w=arena(),e=target(w),buffer={pending:false};run(w,1,{...input(0,0,['meleeBasic']),qBuffer:buffer});const first=w.attacks[0];
    run(w,2);near(e.hp,200);run(w,1);near(e.hp,182);run(w,5);run(w,1,{...input(0,0,['meleeBasic']),qBuffer:buffer});assert.equal(buffer.pending,true);
    run(w,6,{...input(),qBuffer:buffer});const second=B.Combat.busy(w,w.player);assert.equal(second.stage,2);assert.equal(second.phaseStartedTick,16);assert.equal(buffer.pending,false);
    run(w,3);near(e.hp,160);run(w,12);run(w,1,input(0,0,['meleeBasic']));assert.equal(B.Combat.busy(w,w.player).stage,3);run(w,4);near(e.hp,160);run(w,1);near(e.hp,126);assert.equal(w.player.qNextStage,1);run(w,54);near(w.player.qChainRemaining,0);assert.equal(w.player.qNextStage,1);
    for(const stage of [2,3]){const r=runtime(),b=r.B;b.Game.handleCommand('START');const p=b.Game.session.world.player;p.qNextStage=stage;p.qChainRemaining=0.9;r.emit('window','keydown',{code:'KeyQ'});b.test.step(1);assert.equal(r.elements['card-meleeBasic'].style['--cooldown'],'100.00%');}
  });
  test('T02','action arbitration, early/late Q buffer, pause clear, dash cancellation',()=>{
    const r=runtime(),b=r.B;b.Game.handleCommand('START');const w=b.Game.session.world;let draws=0;b.Entities.nextCombatRandom=()=>{draws++;return 0.99;};
    for(const code of ['KeyQ','KeyE','KeyR','KeyF'])r.emit('window','keydown',{code});b.test.step(1);assert.equal(draws,1);assert.equal(w.player.cooldowns.rangedSkill,0);
    r.emit('window','keyup',{code:'KeyQ'});r.emit('window','keydown',{code:'KeyQ'});b.test.step(1);assert.equal(b.Input.state.qBuffer.pending,false);b.test.step(7);
    r.emit('window','keyup',{code:'KeyQ'});r.emit('window','keydown',{code:'KeyQ'});b.test.step(1);assert.equal(b.Input.state.qBuffer.pending,true);
    const frozen=JSON.stringify(w);b.Game.handleCommand('PAUSE');assert.equal(b.Input.state.qBuffer.pending,false);assert.equal(JSON.stringify(w),frozen);
    b.Game.handleCommand('RESUME');r.emit('window','keydown',{code:'Space'});b.test.step(1);assert.equal(w.player.activeAttackId,null);assert.ok(w.player.cooldowns.meleeBasic>0);assert.equal(draws,1);assert.equal(w.player.qNextStage,1);
  });
  test('T03','R/F release from current position; F single immediate blast, walls and expiry',()=>{
    for(const [action,delay]of [['meleeSkill',6],['rangedSkill',12]]) {
      const w=arena();target(w,300,145);run(w,1,input(0,1,[action]));const a=B.Combat.busy(w,w.player);run(w,delay-1,input(0,1));assert.equal(a.resolved,false);run(w,1,input(0,1));near(a.origin.y,w.player.pos.y);near(a.direction.x,1);assert.equal(a.resolved,true);
    }
    let w=arena();const a=target(w,300),b=target(w,345),c=target(w,348);run(w,40,input(0,0,['rangedSkill']));near(a.hp,142);near(b.hp,142);near(c.hp,200);assert.equal(w.player.combo.hitCount,1);
    w=arena();w.player.pos={x:386,y:225};const behind=target(w,425,184),front=target(w,330,225);run(w,13,input(0,0,['rangedSkill']));near(behind.hp,200);near(front.hp,142);assert.equal(w.effects.filter(f=>f.kind==='explosion').length,1);
    w=arena();w.player.pos={x:946,y:100};run(w,13,input(0,0,['rangedSkill']));assert.equal(w.effects.filter(f=>f.kind==='explosion').length,0);
    w=arena();run(w,13,input(0,0,['rangedSkill']));w.projectiles[0].lifeRemaining=STEP;run(w,1);assert.equal(w.effects.filter(f=>f.kind==='explosion').length,0);
  });
  test('T04','critical threshold, one random per cast, shared AoE crit and actual overkill',()=>{
    const original=E.nextCombatRandom;let draws=0;
    try {
      for(const [value,damage]of [[0.1499,27],[0.15,18]]){E.nextCombatRandom=()=>{draws++;return value;};const w=arena(),e=target(w);run(w,4,input(0,0,['meleeBasic']));near(e.hp,200-damage);}
      assert.equal(draws,2);draws=0;E.nextCombatRandom=()=>{draws++;return 0;};const w=arena(),targets=[target(w,250),target(w,270),target(w,290)];run(w,7,input(0,0,['meleeSkill']));assert.equal(draws,1);targets.forEach(e=>near(e.hp,131));assert.equal(w.stats.criticalSuccessfulCasts,1);
      const w2=arena(),e=target(w2);e.hp=10;run(w2,4,input(0,0,['meleeBasic']));const f=w2.effects.find(f=>f.kind==='damage');near(f.amount,10);assert.equal(f.critical,true);near(f.duration,0.8);
    }finally{E.nextCombatRandom=original;}
  });
  test('T05','combo per cast, damage steps, refresh, timeout, immunity and cap',()=>{
    const w=arena(),e=target(w);for(let i=0;i<3;i++)run(w,22,input(0,0,['rangedBasic']));assert.equal(w.player.combo.hitCount,3);run(w,4,input(0,0,['meleeBasic']));near(e.hp,139);assert.equal(w.player.combo.hitCount,4);
    const w2=arena();for(let i=0;i<8;i++)target(w2);run(w2,7,input(0,0,['meleeSkill']));assert.equal(w2.player.combo.hitCount,1);near(w2.player.combo.remaining,2);run(w2,120);assert.equal(w2.player.combo.hitCount,0);
    const w3=arena();target(w3);w3.player.combo={hitCount:30,remaining:1};run(w3,1,input(0,0,['meleeBasic']));const ctx=Object.values(w3.castContexts)[0];near(ctx.comboMultiplier,1.25);near(ctx.plannedDamage,23);w3.player.dash.startedTick=w3.tick;hurt(w3,w3.player,10);assert.equal(w3.player.combo.hitCount,30);w3.player.dash.startedTick=null;hurt(w3,w3.player,0);assert.equal(w3.player.combo.hitCount,30);hurt(w3,w3.player,1);assert.equal(w3.player.combo.hitCount,0);
  });
  test('T06','in-flight cast multiplier fixed; hit credits before damage reset regardless of order',()=>{
    const w=arena(),e=target(w,400);w.player.combo={hitCount:3,remaining:2};run(w,1,input(0,0,['rangedBasic']));near(w.projectiles[0].damage,15);w.player.combo.hitCount=0;run(w,30);near(e.hp,185);
    for(const reverse of [false,true]) {
      const w=arena(),e=target(w,400);run(w,22,input(0,0,['meleeSkill']));const first=Object.values(w.castContexts)[0];run(w,1,input(0,0,['rangedBasic']));const second=Object.values(w.castContexts).find(c=>c.id!==first.id);
      const events=[event(w,e,46,80,{sourceId:w.player.id,castId:first.id}),event(w,e,14,81,{sourceId:w.player.id,castId:second.id}),event(w,w.player,5,82)];if(reverse)events.reverse();B.Combat.applyDamageEvents(w,events);
      assert.equal(w.stats.successfulCasts,2);assert.equal(w.player.combo.hitCount,0);assert.equal(w.stats.peakHitCount,2);near(w.stats.damageTaken,5);
    }
  });
  test('T07','dash 136 distance; 9 protected / 3 exposed steps; collision and latest aim',()=>{
    const w=arena();run(w,1,{...input(),dashPressed:true});const started=w.player.dash.startedTick;run(w,8);hurt(w,w.player,10);near(w.player.hp,150);run(w,1);hurt(w,w.player,10);near(w.player.hp,140);run(w,2);near(w.player.pos.x,336);run(w,1);assert.equal(w.player.dash.startedTick,null);near(w.player.pos.x,336);run(w,96);near(w.player.dash.cooldownRemaining,0);
    for(const move of [[0,0],[1,1]]){const v=arena();v.player.pos={x:386,y:320};run(v,12,{...input(...move),dashPressed:true});assert.ok(v.player.pos.x<=386+1e-7);assertLegal(v);}
    const v=arena();run(v,1,{...input(0,0,[],{x:200,y:0}),dashPressed:true});near(v.player.pos.x,200);assert.ok(v.player.pos.y<100);
    const failed=arena();failed.player.dash.cooldownRemaining=1;run(failed,1,{...input(0,0,['meleeBasic']),dashPressed:true});assert.equal(B.Combat.busy(failed,failed.player).definitionId,'meleeBasic');
    const ongoing=arena();run(ongoing,1,{...input(),dashPressed:true});const before=ongoing.player.dash.startedTick;run(ongoing,1,{...input(0,0,['meleeSkill']),dashPressed:true});assert.equal(ongoing.player.dash.startedTick,before);assert.equal(ongoing.player.cooldowns.meleeSkill,0);
  });
  test('T08','elite charge 33+18 ticks, only landing hurts, route rejection and blocked cancellation',()=>{
    for(const dodge of [false,true]) {
      const w=arena();w.player.pos={x:350,y:100};const e=E.createEnemy('melee',2,{x:200,y:100},w,'elite');e.specialRemaining=0;e.attackRemaining=60;w.enemies.push(e);run(w,1);const a=B.Combat.busy(w,e);assert.equal(a.definitionId,'eliteMeleeDash');run(w,32);near(e.pos.x,200);if(dodge)w.player.pos.y=170;run(w,18);near(w.player.hp,150);near(e.pos.x,350);run(w,1);near(w.player.hp,dodge?150:132);assert.equal(a.phase,'RECOVERY');
    }
    const w=arena();w.player.pos={x:580,y:320};const e=E.createEnemy('melee',2,{x:360,y:320},w,'elite');e.specialRemaining=0;e.attackRemaining=60;w.enemies.push(e);run(w,1);assert.equal(e.specialRemaining,0);assert.equal(e.castingAttackId,null);
    const blocked=arena();blocked.player.pos={x:350,y:100};const charger=E.createEnemy('melee',2,{x:200,y:100},blocked,'elite');blocked.enemies.push(charger);B.Combat.createEnemyAttack(blocked,charger,'eliteMeleeDash');blocked.obstacles.push({x:260,y:70,width:20,height:60});run(blocked,51);near(blocked.player.hp,150);assert.ok(blocked.attacks.some(a=>a.chargeBlocked&&a.phase==='RECOVERY'));assertLegal(blocked);
  });
  test('T09','spread contact group survives recovery, consumes through dash protection, independent groups',()=>{
    for(const protectedFirst of [false,true]) {
      const w=arena(),e=E.createEnemy('ranged',2,{x:240,y:100},w,'elite');e.specialRemaining=0;e.attackRemaining=60;w.enemies.push(e);run(w,31);assert.equal(w.projectiles.length,3);const groupId=w.projectiles[0].groupId;
      w.projectiles.forEach((p,i)=>{p.pos={x:i?500+i*30:220,y:100};p.direction={x:-1,y:0};});if(protectedFirst)w.player.dash.startedTick=w.tick;run(w,1);near(w.player.hp,protectedFirst?150:143);assert.equal(w.enemyGroups[groupId].playerContactConsumed,true);
      run(w,20);assert.ok(w.enemyGroups[groupId]);w.projectiles[0].pos={x:218,y:100};w.projectiles[0].direction={x:-1,y:0};run(w,1);near(w.player.hp,protectedFirst?150:143);
      const id=E.id(w);w.enemyGroups[id]={id,ownerId:e.id,playerContactConsumed:false};B.Combat.applyDamageEvents(w,[event(w,w.player,7,900,{groupId:id})]);near(w.player.hp,protectedFirst?143:136);
    }
  });
  test('T10','elite slots and wave cleanup release windup locks but retain resolved recovery',()=>{
    const w=E.createWorld();run(w,1,input(0,0,['meleeSkill']));assert.ok(w.player.activeAttackId);w.enemies.forEach(e=>hurt(w,e,999));run(w,1);assert.equal(w.player.activeAttackId,null);assert.ok(w.player.cooldowns.meleeSkill>0);run(w,120);same(w.enemies.filter(e=>e.variant==='elite').map(e=>e.kind),['melee','ranged']);killWave(w);run(w,120);assert.equal(w.enemies.filter(e=>e.variant==='elite').length,4);
    const v=E.createWorld();v.player.pos={x:200,y:100};v.enemies=[];const e=target(v);v.wave.phase='NORMAL';const buffer={pending:false};run(v,4,{...input(0,0,['meleeBasic']),qBuffer:buffer});run(v,5);hurt(v,e,999);run(v,1,{...input(0,0,['meleeBasic']),qBuffer:buffer});assert.equal(buffer.pending,false);assert.ok(v.player.activeAttackId);assert.equal(v.player.qNextStage,1);run(v,6);assert.equal(v.player.activeAttackId,null);run(v,1,input(0,0,['rangedBasic']));assert.ok(v.player.activeAttackId);
  });
  test('T11','Boss threshold once, exact 60-tick transition, intro latch, death and no regression',()=>{
    const w=arena(),boss=coldBoss(w,600);boss.hp=331;B.Combat.createEnemyAttack(w,boss,'bossSlam');hurt(w,boss,1);run(w,1);const deadline=boss.transitionUntilTick;assert.equal(deadline,w.tick+60);assert.equal(boss.castingAttackId,null);run(w,10);hurt(w,boss,1);run(w,49);assert.equal(boss.transitionUntilTick,deadline);assert.equal(boss.phase,1);run(w,1);assert.equal(boss.phase,2);near(boss.fanRemaining,0.6);near(boss.lockRemaining,1.2);near(boss.moveSpeed,75);
    const v=arena(),intro=coldBoss(v,600);intro.introUntilTick=60;intro.hp=331;intro.fanRemaining=intro.skillRemaining=0;hurt(v,intro,1);run(v,59);assert.equal(intro.transitionPending,true);assert.equal(intro.transitionUntilTick,null);run(v,1);assert.equal(intro.transitionUntilTick,120);assert.equal(intro.castingAttackId,null);
    const dead=arena(),b=coldBoss(dead,600);b.hp=331;hurt(dead,b,999);assert.equal(run(dead,1),'VICTORY');assert.equal(dead.effects.filter(f=>f.kind==='phase').length,0);
    const healed=arena(),second=coldBoss(healed,740);second.phase=2;second.aiState='REST';second.hp=590;run(healed,60);near(second.hp,600);assert.equal(second.phase,2);
  });
  test('T12','three independent streams, exact legacy loot, Fx IDs/budget do not change gameplay IDs',()=>{
    const r=runtime(),b=r.B,w=b.Entities.createWorld(),v=b.Entities.createWorld();let state=C.seed>>>0;const expected=[],actual=[];
    for(let i=0;i<10;i++){state=(Math.imul(1664525,state)+1013904223)>>>0;expected.push(state/4294967296);actual.push(b.Entities.nextRandom(w));for(let j=0;j<10;j++)r.nativeCombatRandom(w);b.Effects.emit(w,{kind:'explosion',origin:{x:200,y:100}});}
    same(actual,expected);const baseline=[];for(let i=0;i<10;i++)baseline.push(b.Entities.nextRandom(v));same(actual,baseline);
    const full=b.Entities.createWorld(),low=b.Entities.createWorld();low.fx.particleLimit=0;const before=full.nextId;
    for(let i=0;i<30;i++){b.Effects.emit(full,{kind:'explosion',origin:{x:200,y:100}});b.Effects.emit(low,{kind:'explosion',origin:{x:200,y:100}});}assert.equal(full.fxRngState,low.fxRngState);assert.equal(full.nextId,before);assert.equal(low.nextId,before);assert.ok(full.fx.particles.length<=600);assert.equal(low.fx.particles.length,0);
    const fresh=b.Entities.createWorld();assert.equal(fresh.combatRngState,(C.seed^0x9E3779B9)>>>0);assert.equal(fresh.fxRngState,(C.seed^0x85EBCA6B)>>>0);
  });
  test('T13','camera pure, bounded and inverse-transformed for same-tick dash aim',()=>{
    const w=arena();w.tick=9;w.fx.shake={startedTick:1,durationTicks:20,amplitude:4};const before=JSON.stringify(w),offset=B.Effects.viewOffset({...w,tick:10},{});for(let i=0;i<40;i++){const o=B.Effects.viewOffset(w,{});assert.ok(Math.hypot(o.x,o.y)<=4);}
    assert.equal(JSON.stringify(w),before);same(B.Effects.viewOffset(w,{reduceMotion:true}),{x:0,y:0});
    const direction=G.unit({x:300-offset.x-200,y:150-offset.y-100});run(w,1,{...input(0,0,[],{x:300,y:150}),dashPressed:true});near(w.player.dash.direction.x,direction.x);near(w.player.dash.direction.y,direction.y);assertLegal(w);
  });
  test('T14','real damage only, Fx separate death, stats once and immediate terminal freeze',()=>{
    const w=arena(),e=target(w);playerHit(w,e,999);run(w,1);assert.equal(w.stats.kills,1);assert.ok(w.effects.some(f=>f.kind==='death'));assert.ok(w.fx.particles.length>0);run(w,10);assert.equal(w.stats.kills,1);
    const r=runtime(),b=r.B;b.Game.handleCommand('START');const v=b.Game.session.world;v.player.hp=1;const m=v.enemies[0];m.pos={x:170,y:320};b.Combat.createEnemyAttack(v,m,'enemyMeleeBasic');v.attacks[0].phaseUntilTick=1;b.test.step(1);assert.equal(b.Game.session.state,'DEFEAT');assert.ok(v.effects.some(f=>f.kind==='death'&&f.actorKind==='player'));const frozen=JSON.stringify(v);b.test.step(500);assert.equal(JSON.stringify(v),frozen);
    const simultaneous=arena(),boss=coldBoss(simultaneous);B.Effects.emit(simultaneous,{kind:'death',actor:boss,color:C.art.boss});const fragments=simultaneous.fx.particles.slice(),positions=fragments.map(p=>[p.x,p.y]);B.Effects.emit(simultaneous,{kind:'death',actor:simultaneous.player,color:C.art.player});same(fragments.map(p=>[p.x,p.y]),positions);
  });
  test('T15','Boss every phase skill snapshot, windup/recovery, five/seven bullets and full selector loop',()=>{
    for(const phase of [1,2])for(const id of ['bossBasic','bossSlam','bossFan',...(phase===2?['bossLock']:[])]) {
      const w=arena(),boss=coldBoss(w,id==='bossBasic'?240:id==='bossSlam'?300:500);boss.phase=phase;
      const field={bossBasic:'attackRemaining',bossSlam:'skillRemaining',bossFan:'fanRemaining',bossLock:'lockRemaining'}[id];boss[field]=0;run(w,1);const a=B.Combat.busy(w,boss);assert.equal(a.definitionId,id);const deadline=a.phaseUntilTick;
      run(w,a.windupTicks-1);assert.equal(a.resolved,false);assert.equal(w.projectiles.length,0);run(w,1);assert.equal(w.tick,deadline);assert.equal(a.resolved,true);assert.equal(a.phase,'RECOVERY');assert.equal(boss.castingAttackId,a.id);
      if(id==='bossFan'){assert.equal(w.projectiles.length,phase===1?5:7);near(w.projectiles[0].damage,phase===1?10:12);}
    }
    const w=arena(),boss=coldBoss(w,500);boss.phase=2;boss.attackRemaining=boss.skillRemaining=boss.fanRemaining=boss.lockRemaining=0;w.player.hp=w.player.maxHp=10000;const seen=new Set();for(let i=0;i<2700;i++){run(w,1);w.attacks.forEach(a=>seen.add(a.definitionId));}for(const id of ['bossBasic','bossSlam','bossFan','bossLock'])assert.ok(seen.has(id),id);
  });
  test('T16','Slam/lock circle endpoints, escape and wall occlusion',()=>{
    for(const distance of [120,120.1]){const w=arena(),boss=coldBoss(w,320);w.player.pos={x:320-distance,y:100};B.Combat.createEnemyAttack(w,boss,'bossSlam');run(w,45);near(w.player.hp,distance===120?120:150);}
    for(const [distance,hp]of [[94,122],[94.1,150]]){const w=arena(),boss=coldBoss(w,500);boss.phase=2;B.Combat.createEnemyAttack(w,boss,'bossLock');w.player.pos.x+=distance;run(w,60);near(w.player.hp,hp);}
    const w=arena();w.player.pos={x:386,y:225};const boss=coldBoss(w,425,184);boss.skillRemaining=0;run(w,1);assert.equal(boss.castingAttackId,null);B.Combat.createEnemyAttack(w,boss,'bossSlam');run(w,45);near(w.player.hp,150);
  });
  test('T17','same-tick Boss/player death 30 and 14, reversed input, no phase resurrection',()=>{
    for(const reverse of [false,true]){const w=arena(),boss=coldBoss(w,300);w.player.hp=30;boss.hp=14;B.Combat.createEnemyAttack(w,boss,'bossSlam');w.attacks[0].phaseUntilTick=1;B.Combat.tryPlayerAttack(w,'rangedBasic');B.Combat.collectHits(w,STEP);w.projectiles[0].pos={x:270,y:100};const original=B.Combat.applyDamageEvents;let count=0;B.Combat.applyDamageEvents=(world,events)=>{count=events.length;if(reverse)events.reverse();return original(world,events);};try{assert.equal(run(w,1),'DEFEAT');assert.equal(count,2);near(boss.hp,0);assert.equal(boss.transitionUntilTick,null);}finally{B.Combat.applyDamageEvents=original;}}
  });
  test('T18','all advanced mutable state freezes and presentation changes never mutate World',()=>{
    const r=runtime(),b=r.B;b.Game.handleCommand('START');const w=b.Game.session.world;for(const scene of ['meleeBasic','rangedSkill','dash','elite','boss-transition','boss-lock']) {
      b.Game.handleCommand('PAUSE');b.Game.handleCommand('RESTART');const world=b.Game.session.world;
      if(scene==='dash'){r.emit('window','keydown',{code:'Space'});b.test.step(1);}
      else if(scene==='elite'){world.enemies=[];const e=b.Entities.createEnemy('melee',2,{x:260,y:320},world,'elite');world.enemies.push(e);b.Combat.createEnemyAttack(world,e,'eliteMeleeDash');b.test.step(35);}
      else if(scene.startsWith('boss')){world.enemies=[];world.wave.phase='BOSS';const e=b.Entities.createEnemy('boss',null,{x:260,y:320},world);e.introUntilTick=0;world.enemies.push(e);if(scene==='boss-transition'){e.hp=330;b.test.step(1);}else{e.phase=2;b.Combat.createEnemyAttack(world,e,'bossLock');}}
      else{b.Combat.tryPlayerAttack(world,scene);b.test.step(1);}
      b.Game.handleCommand('PAUSE');const frozen=JSON.stringify(world);b.test.step(300);assert.equal(JSON.stringify(world),frozen);r.emit('reduce-motion-pause','change',{target:{checked:true}});assert.equal(JSON.stringify(world),frozen);b.Game.handleCommand('RESUME');b.test.step(1);assert.equal(world.tick,JSON.parse(frozen).tick+1);
    }
  });
  test('T19','ten terminal/paused restarts reset all state and retain only presentation setting',()=>{
    const r=runtime(),b=r.B;b.Game.handleCommand('START');const expected=JSON.stringify(b.test.snapshot().world),listeners=JSON.stringify(Object.fromEntries(Object.entries(r.listeners).map(([k,v])=>[k,v.length])));r.emit('reduce-motion-tutorial','change',{target:{checked:true}});
    for(let i=0;i<10;i++){const w=b.Game.session.world;b.Combat.tryPlayerAttack(w,'rangedSkill');b.Effects.emit(w,{kind:'explosion',origin:w.player.pos});b.Game.session.state=['PAUSED','VICTORY','DEFEAT'][i%3];b.Game.handleCommand('RESTART');assert.equal(JSON.stringify(b.test.snapshot().world),expected);assert.equal(b.Game.session.presentationOptions.reduceMotion,true);}
    assert.equal(JSON.stringify(Object.fromEntries(Object.entries(r.listeners).map(([k,v])=>[k,v.length]))),listeners);assert.equal(r.frames.length,1);
  });
};
