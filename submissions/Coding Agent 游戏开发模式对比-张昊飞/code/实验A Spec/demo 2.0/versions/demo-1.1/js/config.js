(function () {
  'use strict';
  const B = window.BattleGame = {};
  const attack = (id, team, mode, damage, cooldown, extra = {}) =>
    ({ id, team, mode, damage, cooldown, windup: 0, visualDuration: 0.12, ...extra });
  const config = {
    map: { width: 960, height: 640, cellSize: 40, cols: 24, rows: 16,
      obstacles: [{ id: 'obstacle_center_01', x: 400, y: 200, width: 160, height: 240,
        blocksActors: true, blocksProjectiles: true }],
      spawnPoints: [[60,60],[900,580],[900,60],[60,580],[260,60],[700,580],[700,60],[260,580]].map(([x,y]) => ({x,y})),
      bossSpawn: {x:820,y:300}, spawnPlayerDistance: 120, spawnEnemyDistance: 48 },
    player: { hp: 150, halfW: 14, halfH: 14, speed: 200, start: {x:140,y:320} },
    melee: { halfW:16, halfH:16, speed:95, vision:300, healRate:20, attackId:'enemyMeleeBasic' },
    ranged: { halfW:16, halfH:16, speed:80, vision:320, healRate:20, preferredMin:180, preferredMax:220, fireRange:300, attackId:'enemyRangedBasic' },
    boss: { hp:600, halfW:18, halfH:18, speed:65, vision:420, healRate:30, attackId:'bossBasic' },
    attacks: {
      meleeBasic: attack('meleeBasic','player','sector',20,0.35,{radius:70,angle:Math.PI/2}),
      rangedBasic: attack('rangedBasic','player','projectile',15,0.5,{projectileConfigId:'playerBasicBullet'}),
      meleeSkill: attack('meleeSkill','player','circle',40,4,{radius:110,visualDuration:0.25}),
      rangedSkill: attack('rangedSkill','player','projectile',50,5,{projectileConfigId:'playerSkillBullet'}),
      bossSlam: attack('bossSlam','enemy','castCircle',35,5,{radius:120,windup:0.6,visualDuration:0.25}),
      enemyMeleeBasic: attack('enemyMeleeBasic','enemy','circle',10,1,{radius:42}),
      enemyRangedBasic: attack('enemyRangedBasic','enemy','projectile',8,1.4,{projectileConfigId:'enemyBasicBullet'}),
      bossBasic: attack('bossBasic','enemy','circle',16,1.2,{radius:52})
    },
    projectiles: {
      playerBasicBullet: {halfW:5,halfH:5,speed:420,life:1.6},
      playerSkillBullet: {halfW:9,halfH:9,speed:340,life:2},
      enemyBasicBullet: {halfW:5,halfH:5,speed:240,life:2.5}
    },
    waves: [{count:4,meleeHp:40,rangedHp:30},{count:6,meleeHp:50,rangedHp:40},{count:8,meleeHp:60,rangedHp:50}],
    timings: {STEP:1/60,maxFrame:0.1,maxSteps:6,moveSubstep:4,repath:0.25,arrival:4,transition:2,
      textLife:0.7,textSpeed:40,redFlash:0.18,redAlpha:0.25,alertDuration:6},
    loot: {chance:0.3,heal:25,halfW:10,halfH:10}, seed:20261109
  };
  function freeze(value) {
    Object.values(value).forEach(v => { if (v && typeof v === 'object') freeze(v); });
    return Object.freeze(value);
  }
  B.Config = freeze(config);
})();
