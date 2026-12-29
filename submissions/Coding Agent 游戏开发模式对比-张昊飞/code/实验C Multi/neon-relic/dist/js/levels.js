/* Campaign configuration. Plain scripts keep file:// play available. */
(() => {
  'use strict';
  const modules = window.NeonRelicModules = window.NeonRelicModules || {};
  const spawns = [
    { x: 120, y: 110 }, { x: 1000, y: 110 }, { x: 1000, y: 590 }, { x: 120, y: 590 },
    { x: 560, y: 110 }, { x: 560, y: 590 }, { x: 1000, y: 350 }, { x: 120, y: 350 }
  ];
  const rewards = [
    { id: 1, name: '近战核心', description: '生命 +20 · 近战扇形与伤害强化', maxHpBonus: 20, damageBonus: 0,
      changes: ['最大生命 160 → 180', '近战基础伤害 28 → 34', '近战半径 90 → 115 · 总角度 100° → 140°'] },
    { id: 2, name: '脉冲增幅', description: '全伤 +10% · 远程连发与旋风强化', maxHpBonus: 0, damageBonus: 0.1,
      changes: ['全攻击伤害 +10%', '远程间隔 0.42 → 0.30秒 · 弹速 640 → 760', 'Q 基础伤害 60 → 90 · 半径 130 → 160'] },
    { id: 3, name: '核心超载', description: '生命 +20 · Q/E 核心强化', maxHpBonus: 20, damageBonus: 0,
      changes: ['最大生命 180 → 200', 'Q 基础伤害 90 → 120 · 半径 160 → 185', 'E 基础伤害 80 → 150 · 弹体半径 7 → 10'] }
  ];
  const levels = [
    {
      id: 1, name: '遗迹前庭', subtitle: '重启外围信标', color: '#70f2ce',
      waveNames: ['哨戒苏醒', '巡猎合围', '信标封锁'], bossName: '前庭守望者',
      obstacles: [
        { x: 430, y: 250, w: 260, h: 200 },
        { x: 220, y: 150, w: 90, h: 54 },
        { x: 810, y: 496, w: 90, h: 54 }
      ],
      waves: [4, 6, 8], hpMultiplier: 1.05, damageMultiplier: 1, speedMultiplier: 1,
      bossHp: 900, chargerCountPerWave: 0, shieldSpawn: { x: 560, y: 570 }
    },
    {
      id: 2, name: '双柱回廊', subtitle: '穿越裂隙防线', color: '#bc9bff',
      waveNames: ['裂隙伏兵', '双柱夹击', '脉冲围猎'], bossName: '裂隙裁决者',
      obstacles: [
        { x: 430, y: 200, w: 90, h: 300 },
        { x: 650, y: 200, w: 90, h: 300 },
        { x: 260, y: 150, w: 90, h: 54 },
        { x: 810, y: 496, w: 90, h: 54 }
      ],
      waves: [5, 7, 9], hpMultiplier: 1.3, damageMultiplier: 1.15, speedMultiplier: 1.06,
      bossHp: 1350, chargerCountPerWave: 1, shieldSpawn: { x: 560, y: 350 }
    },
    {
      id: 3, name: '失落核心', subtitle: '终止超载协议', color: '#ffcd80',
      waveNames: ['禁区震荡', '超载集结', '终焉防线'], bossName: '核心终结者',
      obstacles: [
        { x: 460, y: 280, w: 200, h: 140 },
        { x: 260, y: 150, w: 150, h: 60 },
        { x: 710, y: 150, w: 150, h: 60 },
        { x: 260, y: 490, w: 150, h: 60 },
        { x: 710, y: 490, w: 150, h: 60 }
      ],
      waves: [6, 8, 10], hpMultiplier: 1.6, damageMultiplier: 1.3, speedMultiplier: 1.12,
      bossHp: 1900, chargerCountPerWave: 2, shieldSpawn: { x: 560, y: 560 }
    }
  ].map(level => ({
    ...level, spawns, playerSpawn: { x: 160, y: 350 }, bossSpawn: { x: 950, y: 150 },
    charger: { windup: .45, dashDuration: .28, recovery: .55, speed: 900, moveSpeed: 125, damage: 22, triggerRange: 370 },
    boss: {
      ringCount: 14, ringInterval: 2.6, ringSpeed: 205, ringDamage: 13,
      strikeInterval: 4.4, strikeDelay: level.id === 3 ? 1 : 1.15,
      strikeRadius: level.id === 3 ? 88 : 98, strikeCount: level.id === 3 ? 2 : 1,
      strikeOffset: 230, strikeDamage: 30, fanCount: level.id === 1 ? 0 : level.id === 2 ? 5 : 7,
      fanSpread: (level.id === 3 ? 80 : 60) * Math.PI / 180,
      fanSpeed: level.id === 3 ? 330 : 310, fanDamage: 12,
      fanInterval: level.id === 3 ? 3.4 : 3.8, fanWindup: .55
    }
  }));
  const copy = value => JSON.parse(JSON.stringify(value));
  const freeze = value => {
    Object.values(value).forEach(child => { if (child && typeof child === 'object') freeze(child); });
    return Object.freeze(value);
  };
  function getLevel(id) {
    const level = levels.find(item => item.id === id);
    return level ? copy(level) : null;
  }
  function getReward(id) {
    const reward = rewards.find(item => item.id === id);
    return reward ? copy(reward) : null;
  }
  function getPlayerStats(claimedRewards = []) {
    const ids = new Set(Array.isArray(claimedRewards) ? claimedRewards : []);
    return {
      maxHp: 160 + (ids.has(1) ? 20 : 0) + (ids.has(3) ? 20 : 0),
      damageMultiplier: ids.has(2) ? 1.1 : 1,
      meleeDamage: ids.has(1) ? 34 : 28, meleeRadius: ids.has(1) ? 115 : 90,
      meleeHalfAngle: (ids.has(1) ? 70 : 50) * Math.PI / 180, meleeCooldown: .32,
      rangedDamage: 21, rangedCooldown: ids.has(2) ? .3 : .42, rangedSpeed: ids.has(2) ? 760 : 640,
      whirlwindDamage: ids.has(3) ? 120 : ids.has(2) ? 90 : 60,
      whirlwindRadius: ids.has(3) ? 185 : ids.has(2) ? 160 : 130, whirlwindCooldown: 6,
      pierceDamage: ids.has(3) ? 150 : 80, pierceRadius: ids.has(3) ? 10 : 7,
      pierceCooldown: 5, pierceSpeed: 830
    };
  }
  modules.Levels = Object.freeze({ levels: freeze(levels), getLevel, getReward, getPlayerStats });
})();


