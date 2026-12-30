(function () {
  'use strict';
  const B = window.BattleGame = {};
  const radians = degrees => degrees * Math.PI / 180;
  const attack = (id, team, mode, damage, cooldown, windupTicks, recoveryTicks, extra = {}) =>
    ({ id, team, mode, damage, cooldown, windupTicks, recoveryTicks,
      windup: windupTicks / 60, visualDuration: 0.2, ...extra });
  const config = {
    map: { width: 960, height: 640, cellSize: 40, cols: 24, rows: 16,
      obstacles: [{ id: 'obstacle_center_01', x: 400, y: 200, width: 160, height: 240, blocksActors: true, blocksProjectiles: true }],
      spawnPoints: [[60,60],[900,580],[900,60],[60,580],[260,60],[700,580],[700,60],[260,580]].map(([x,y]) => ({x,y})),
      bossSpawn: {x:820,y:300}, spawnPlayerDistance:120, spawnEnemyDistance:48 },
    player: {hp:150,halfW:14,halfH:14,speed:200,start:{x:140,y:320}},
    melee: {halfW:16,halfH:16,speed:95,vision:300,healRate:20,attackId:'enemyMeleeBasic'},
    ranged: {halfW:16,halfH:16,speed:80,vision:320,healRate:20,preferredMin:180,preferredMax:220,fireRange:300,attackId:'enemyRangedBasic'},
    boss: {hp:600,halfW:18,halfH:18,speed:65,vision:420,healRate:30,attackId:'bossBasic',introTicks:60,transitionTicks:60,threshold:0.55},
    playerCombat: {criticalChance:0.15,criticalMultiplier:1.5,chainTicks:54,comboTicks:120,comboCap:30,bufferTicks:6,
      qStages:[
        {damage:18,windupTicks:3,recoveryTicks:12,cooldown:15/60,radius:74,angle:radians(100),visualDuration:0.16},
        {damage:22,windupTicks:3,recoveryTicks:12,cooldown:15/60,radius:78,angle:radians(110),visualDuration:0.16},
        {damage:34,windupTicks:5,recoveryTicks:19,cooldown:24/60,radius:86,angle:radians(120),visualDuration:0.22}
      ]},
    dash: {cooldown:108/60,durationTicks:12,protectionTicks:9,speed:680},
    elite: {melee:{speed:120,minRange:80,maxRange:220,travel:180,chargeTicks:18,chargeSpeed:600},ranged:{speed:90}},
    attacks: {
      meleeBasic:attack('meleeBasic','player','sector',18,15/60,3,12,{radius:74,angle:radians(100),visualDuration:0.16}),
      rangedBasic:attack('rangedBasic','player','projectile',14,21/60,0,6,{projectileConfigId:'playerBasicBullet',visualDuration:0.08}),
      meleeSkill:attack('meleeSkill','player','circle',46,228/60,6,15,{radius:128,visualDuration:0.35}),
      rangedSkill:attack('rangedSkill','player','projectile',58,5,12,15,{projectileConfigId:'playerSkillBullet',behavior:'explode',explosionRadius:72,visualDuration:0.45}),
      enemyMeleeBasic:attack('enemyMeleeBasic','enemy','circle',10,1,18,12,{radius:42}),
      enemyRangedBasic:attack('enemyRangedBasic','enemy','projectile',8,1.4,15,9,{projectileConfigId:'enemyBasicBullet'}),
      eliteMeleeDash:attack('eliteMeleeDash','enemy','chargeCircle',18,4.5,33,27,{radius:48,chargeTicks:18,chargeSpeed:600}),
      eliteRangedSpread:attack('eliteRangedSpread','enemy','spread',7,3,30,15,{projectileConfigId:'eliteSpreadBullet',angles:[-12,0,12].map(radians)}),
      bossBasic:attack('bossBasic','enemy','circle',16,1.2,21,12,{radius:56}),
      bossSlam:attack('bossSlam','enemy','castCircle',30,4.5,45,21,{radius:120,visualDuration:0.35}),
      bossFan:attack('bossFan','enemy','spread',10,3.4,39,18,{projectileConfigId:'bossFanBullet1',angles:[-40,-20,0,20,40].map(radians)}),
      bossLock:attack('bossLock','enemy','castCircle',28,4.2,60,18,{radius:94,visualDuration:0.4})
    },
    bossPhases: {
      1:{speed:65,bossBasic:{damage:16},bossSlam:{damage:30,windupTicks:45},bossFan:{damage:10,cooldown:3.4,windupTicks:39,projectileConfigId:'bossFanBullet1',angles:[-40,-20,0,20,40].map(radians)}},
      2:{speed:75,bossBasic:{damage:18},bossSlam:{damage:32,windupTicks:42},bossFan:{damage:12,cooldown:2.8,windupTicks:36,projectileConfigId:'bossFanBullet2',angles:[-54,-36,-18,0,18,36,54].map(radians)}}
    },
    projectiles: {
      playerBasicBullet:{halfW:5,halfH:5,speed:460,life:1.6},playerSkillBullet:{halfW:9,halfH:9,speed:380,life:2},
      enemyBasicBullet:{halfW:5,halfH:5,speed:240,life:2.5},eliteSpreadBullet:{halfW:4,halfH:4,speed:260,life:2.4},
      bossFanBullet1:{halfW:4,halfH:4,speed:230,life:2.5},bossFanBullet2:{halfW:4,halfH:4,speed:250,life:2.5}
    },
    waves:[{count:4,meleeHp:40,rangedHp:30,eliteSlots:[]},
      {count:6,meleeHp:50,rangedHp:40,eliteMeleeHp:65,eliteRangedHp:52,eliteSlots:[3,4]},
      {count:8,meleeHp:60,rangedHp:50,eliteMeleeHp:78,eliteRangedHp:65,eliteSlots:[3,4,5,6]}],
    timings:{STEP:1/60,maxFrame:0.1,maxSteps:6,moveSubstep:4,repath:0.25,arrival:4,transition:2,textLife:0.7,textSpeed:40,redFlash:0.18,redAlpha:0.25,alertDuration:6},
    loot:{chance:0.3,heal:25,halfW:10,halfH:10},seed:20261109,
    art:{background:'#050817',floor:'#0B1430',grid:'#19314E',rails:'#245B75',player:'#48F6FF',white:'#EAFDFF',blue:'#428BFF',melee:'#FF963F',ranged:'#B787FF',elite:'#FFD166',boss:'#FF3F93',danger:'#FF5C66',bulletCore:'#FFF0BD',health:'#6BFFA1'},
    fxBudgets:{particles:600,reducedParticles:300,largeEffects:16,playerTrail:6,enemyTrail:4,projectileTrail:4}
  };
  function freeze(value) {Object.values(value).forEach(v=>{if(v&&typeof v==='object')freeze(v);});return Object.freeze(value);}
  B.Config=freeze(config);
})();
