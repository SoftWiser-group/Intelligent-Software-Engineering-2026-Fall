/* Simulation, campaign transitions, waves and enemy state machines. */
(() => {
  'use strict';
  const M = window.NeonRelicModules = window.NeonRelicModules || {};
  M.installEngine = function installEngine(R) {
    function createPlayer(stats) {
      return {
        ...stats, ...R.level.playerSpawn, r: 17, hp: stats.maxHp, maxHp: stats.maxHp,
        damageMultiplier: stats.damageMultiplier, aim: 0, speed: 225,
        invulnerableUntil: 0, flashUntil: 0, dashUntil: 0, dashX: 1, dashY: 0,
        shield: 0, shieldUntil: 0,
        cooldowns: { melee: 0, ranged: 0, whirlwind: 0, pierce: 0, dash: 0 }
      };
    }
    function reset(mode = 'menu', seed = R.initialSeed, levelId = 1) {
      R.initialSeed = (Number(seed) >>> 0) || 1234567;
      R.setSeed(R.initialSeed);
      R.nextId = 1;
      R.level = M.Levels.getLevel(levelId) || M.Levels.getLevel(1);
      R.obstacles = R.level.obstacles;
      R.spawns = R.level.spawns;
      R.COLORS.mint = R.level.color;
      R.state = {
        mode, levelId: R.level.id, resumeMode: null, bossDeath: null, rewardResult: null,
        time: 0, wave: 0, kills: 0, combo: 0, bestCombo: 0, hitCount: 0,
        comboUntil: 0, nextWaveAt: null, player: createPlayer(R.progression.getPlayerStats()),
        enemies: [], projectiles: [], pickups: [], effects: [], warnings: [], texts: [],
        banner: '', bannerUntil: 0, screenFlashUntil: 0, lowHealth: false,
        shake: { startedAt: 0, until: 0, amplitude: 0 }, obstacles: R.obstacles
      };
      clearInput();
      R.ui.tutorialOpen = false;
      R.ui.confirmNew = false;
      R.ui.settingsOpen = false;
      R.lastMode = '';
      if (mode === 'playing') spawnWave(1);
      R.syncUI();
      return R.state;
    }
    function startLevel(id, seed = R.initialSeed) {
      const result = R.progression.selectLevel(id);
      if (!result.ok) { R.ui.message = result.snapshot?.message || '此关卡尚未解锁'; R.syncUI(); return false; }
      R.ui.message = result.snapshot?.message || '';
      return reset('playing', seed, id);
    }
    function start(seed = R.initialSeed) { return startLevel(R.state?.levelId || 1, seed); }
    function restart(seed = R.initialSeed) { return startLevel(R.state.levelId, seed); }
    function newGame(confirmed = false) {
      if (R.ui.settingsOpen || R.ui.tutorialOpen) return false;
      if (!confirmed && !['menu', 'levelSelect', 'paused', 'defeat', 'victory'].includes(R.state.mode)) return false;
      if (!confirmed) { R.ui.confirmNew = true; R.lastMode = ''; R.syncUI(); return false; }
      const result = R.progression.newGame();
      R.ui.confirmNew = false;
      if (!result.ok) { R.ui.message = result.snapshot?.message || '无法创建新游戏'; R.syncUI(); return false; }
      return startLevel(1);
    }
    function cancelNewGame() { R.ui.confirmNew = false; R.lastMode = ''; R.syncUI(); }
    function openLevelSelect() {
      if (R.ui.settingsOpen || R.ui.tutorialOpen || R.ui.confirmNew || !R.progression.canContinue()) return false;
      clearInput();
      R.state.mode = 'levelSelect';
      R.state.resumeMode = null;
      R.ui.tutorialOpen = false;
      R.ui.confirmNew = false;
      R.lastMode = '';
      R.syncUI();
      return true;
    }
    function continueGame() { return openLevelSelect(); }
    function nextLevel() {
      if (R.state.mode !== 'victory' || R.state.levelId >= 3) return false;
      return startLevel(R.state.levelId + 1);
    }
    function clearInput() {
      Object.assign(R.input, { x: 0, y: 0, manual: false, left: false, right: false });
      R.input.keys.clear();
    }
    function togglePause(force) {
      const s = R.state;
      if (R.ui.tutorialOpen || R.ui.confirmNew || R.ui.settingsOpen || !['playing', 'bossDying', 'paused'].includes(s.mode)) return s.mode;
      const pause = typeof force === 'boolean' ? force : s.mode !== 'paused';
      if (pause && s.mode !== 'paused') { s.resumeMode = s.mode; s.mode = 'paused'; }
      else if (!pause && s.mode === 'paused') { s.mode = s.resumeMode || 'playing'; s.resumeMode = null; }
      clearInput();
      R.syncUI();
      return s.mode;
    }
    function openTutorial() {
      if (!['menu', 'levelSelect', 'paused', 'defeat'].includes(R.state.mode) || R.ui.confirmNew || R.ui.settingsOpen) return false;
      R.ui.tutorialOpen = true;
      R.lastMode = '';
      R.syncUI();
      return true;
    }
    function closeTutorial() {
      if (!R.ui.tutorialOpen) return false;
      R.ui.tutorialOpen = false;
      R.lastMode = '';
      R.syncUI();
      return true;
    }
    function banner(text, seconds = 2.5) { R.state.banner = text; R.state.bannerUntil = R.state.time + seconds; }
    function spawnEnemy(type = 'melee', x = 1000, y = 110, overrides = {}) {
      const s = R.state, level = R.level;
      const r = type === 'boss' ? 34 : type === 'ranged' ? 18 : 19;
      const point = R.safePoint(x, y, r);
      const baseHp = (type === 'ranged' ? 48 : type === 'charger' ? 76 : 64) + Math.max(0, s.wave - 1) * 22;
      const hp = type === 'boss' ? level.bossHp : Math.round(baseHp * level.hpMultiplier);
      const speed = (type === 'boss' ? 70 : type === 'ranged' ? 108 : type === 'charger' ? level.charger.moveSpeed : 119) * level.speedMultiplier;
      const enemy = {
        id: R.nextId++, type, ...point, r, hp, maxHp: hp, spawnX: point.x, spawnY: point.y,
        mode: 'chase', speed, nextAttack: s.time + 1.15, nextSkill: s.time + 2.8,
        nextBurst: s.time + 1.8, nextFan: s.time + 2.4, fanWindup: null, flashUntil: 0, path: [], repathAt: 0,
        chargePhase: 'idle', chargeUntil: 0, chargeAngle: 0, chargeHit: false, ...overrides
      };
      s.enemies.push(enemy);
      return enemy;
    }
    function waveSpawnPoint(index) {
      for (const offset of [{ x: 0, y: 0 }, { x: 60, y: 0 }, { x: -60, y: 0 }, { x: 0, y: 60 }, { x: 0, y: -60 }]) {
        for (let i = 0; i < R.spawns.length; i++) {
          const base = R.spawns[(index + i) % R.spawns.length];
          const p = { x: base.x + offset.x, y: base.y + offset.y };
          if (!R.blocked(p.x, p.y, 20) && R.dist(p, R.state.player) > 180 && R.state.enemies.every(e => R.dist(e, p) > e.r + 32)) return p;
        }
      }
      return R.safePoint(1000, 110, 20);
    }
    function spawnWave(wave) {
      const s = R.state;
      s.wave = wave;
      s.nextWaveAt = null;
      if (wave === 4) {
        spawnEnemy('boss', R.level.bossSpawn.x, R.level.bossSpawn.y);
        banner('Ω  ' + R.level.bossName + ' · 终极信号', 3.2);
        return;
      }
      const count = R.level.waves[wave - 1];
      for (let i = 0; i < count; i++) {
        const type = i < R.level.chargerCountPerWave ? 'charger' : i % 3 === 2 ? 'ranged' : 'melee';
        const point = waveSpawnPoint(i + wave);
        spawnEnemy(type, point.x, point.y);
      }
      s.pickups = s.pickups.filter(item => item.kind !== 'shield');
      s.pickups.push({ id: R.nextId++, kind: 'shield', ...R.safePoint(R.level.shieldSpawn.x, R.level.shieldSpawn.y, 12), r: 12, amount: 25, duration: 8, born: s.time, expiresAt: Number.MAX_SAFE_INTEGER });
      banner(`第 ${wave} 波 / ${R.level.waveNames[wave - 1]}`);
    }
    function finish(mode) {
      const s = R.state;
      if (s.mode === 'victory' || s.mode === 'defeat') return;
      if (mode === 'victory' && !s.rewardResult) {
        const beforeStats = R.progression.getPlayerStats();
        s.rewardResult = { ...R.progression.completeLevel(s.levelId), beforeStats };
      }
      s.mode = mode;
      s.resumeMode = null;
      clearInput();
      R.syncUI();
    }
    function pruneFeedback() {
      const s = R.state;
      s.effects = s.effects.filter(e => s.time < e.born + e.life);
      s.texts = s.texts.filter(e => s.time < e.born + e.life);
    }
    function updateBossDeath(dt) {
      const s = R.state;
      s.time = Math.min(s.time + dt, s.bossDeath.endsAt);
      pruneFeedback();
      if (s.time >= s.bossDeath.endsAt - 1e-8) finish('victory');
    }
    function movementInput() {
      if (R.input.manual) return { x: R.input.x, y: R.input.y };
      const keys = R.input.keys;
      return {
        x: Number(keys.has('KeyD') || keys.has('ArrowRight')) - Number(keys.has('KeyA') || keys.has('ArrowLeft')),
        y: Number(keys.has('KeyS') || keys.has('ArrowDown')) - Number(keys.has('KeyW') || keys.has('ArrowUp'))
      };
    }
    function updateDisengagement(e, dt, distance) {
      const s = R.state, home = { x: e.spawnX, y: e.spawnY };
      if ((e.mode === 'return' || e.mode === 'guard') && distance < 450) { e.mode = 'chase'; e.path = []; e.repathAt = 0; }
      if (e.mode === 'chase' && distance > 520) { e.mode = 'return'; e.path = []; }
      if (e.mode === 'return') {
        e.hp = Math.min(e.maxHp, e.hp + e.maxHp * .17 * dt);
        R.approach(e, home, e.speed * 1.15, dt);
        if (R.dist(e, home) < 10) { e.mode = 'guard'; e.path = []; }
        return true;
      }
      if (e.mode === 'guard') { e.hp = Math.min(e.maxHp, e.hp + e.maxHp * .24 * dt); return true; }
      return false;
    }
    function enemyDamage(base) { return Math.round(base * R.level.damageMultiplier); }
    function updateMelee(e, dt, distance) {
      const s = R.state, p = s.player;
      if (distance > p.r + e.r + 6) R.approach(e, p, e.speed, dt);
      if (distance < p.r + e.r + 14 && s.time >= e.nextAttack && R.lineClear(e.x, e.y, p.x, p.y)) {
        e.nextAttack = s.time + .95;
        R.damagePlayer(enemyDamage(13));
        R.effect('slash', e.x, e.y, R.COLORS.red, { angle: Math.atan2(p.y - e.y, p.x - e.x), radius: 49, life: .2 });
      }
    }
    function updateRanged(e, dt, distance) {
      const s = R.state, p = s.player, visible = R.lineClear(e.x, e.y, p.x, p.y, 6);
      if (!visible || distance > 290) R.approach(e, p, e.speed, dt);
      else if (distance < 205) {
        const dx = (e.x - p.x) / Math.max(1, distance), dy = (e.y - p.y) / Math.max(1, distance);
        const before = { x: e.x, y: e.y };
        R.moveEntity(e, dx * e.speed * dt, dy * e.speed * dt);
        if (R.dist(e, before) < .2) R.moveEntity(e, -dy * e.speed * dt, dx * e.speed * dt);
      }
      if (distance < 470 && visible && s.time >= e.nextAttack) {
        e.nextAttack = s.time + 1.45;
        R.shoot('enemy', e.x, e.y, Math.atan2(p.y - e.y, p.x - e.x), 260, enemyDamage(11), false, { color: R.COLORS.purple });
        R.effect('ring', e.x, e.y, R.COLORS.purple, { radius: 29, life: .18 });
      }
    }
    function endCharge(e) { e.chargePhase = 'recover'; e.chargeUntil = R.state.time + R.level.charger.recovery; }
    function updateCharger(e, dt, distance) {
      const s = R.state, p = s.player;
      if (e.chargePhase === 'windup') {
        if (s.time >= e.chargeUntil) { e.chargePhase = 'dashing'; e.chargeUntil = s.time + R.level.charger.dashDuration; }
        return;
      }
      if (e.chargePhase === 'dashing') {
        const chargeDt = Math.min(dt, Math.max(0, e.chargeUntil - (s.time - dt)));
        const travel = R.level.charger.speed * R.level.speedMultiplier * chargeDt, steps = Math.max(1, Math.ceil(travel / 5));
        for (let i = 0; i < steps; i++) {
          const nx = e.x + Math.cos(e.chargeAngle) * travel / steps, ny = e.y + Math.sin(e.chargeAngle) * travel / steps;
          if (R.blocked(nx, ny, e.r)) { endCharge(e); return; }
          e.x = nx; e.y = ny;
          if (!e.chargeHit && R.dist(e, p) < e.r + p.r) { e.chargeHit = true; R.damagePlayer(enemyDamage(R.level.charger.damage)); }
        }
        if (s.time >= e.chargeUntil) endCharge(e);
        return;
      }
      if (e.chargePhase === 'recover') { if (s.time >= e.chargeUntil) e.chargePhase = 'idle'; return; }
      if (distance < R.level.charger.triggerRange && R.lineClear(e.x, e.y, p.x, p.y, e.r)) {
        e.chargePhase = 'windup'; e.chargeUntil = s.time + R.level.charger.windup;
        e.chargeAngle = Math.atan2(p.y - e.y, p.x - e.x); e.chargeHit = false;
      } else R.approach(e, p, e.speed, dt);
    }
    function fireFan(e) {
      const config=R.level.boss,windup=e.fanWindup;
      for(let i=0;i<config.fanCount;i++) {
        const angle=windup.angle-config.fanSpread/2+config.fanSpread*i/(config.fanCount-1);
        const x=windup.x+Math.cos(angle)*(e.r+8),y=windup.y+Math.sin(angle)*(e.r+8);
        if(R.lineClear(windup.x,windup.y,x,y,6))R.shoot('enemy',x,y,angle,config.fanSpeed,enemyDamage(config.fanDamage),false,{color:R.COLORS.gold});
      }
      e.fanWindup=null;
    }
    function updateFan(e) {
      const s=R.state,config=R.level.boss;
      if(!config.fanCount)return;
      if(e.fanWindup) {if(s.time>=e.fanWindup.fireAt)fireFan(e);return;}
      if(s.time>=e.nextFan) {
        e.fanWindup={startedAt:s.time,fireAt:s.time+config.fanWindup,angle:Math.atan2(s.player.y-e.y,s.player.x-e.x),x:e.x,y:e.y};
        e.nextFan=s.time+config.fanInterval;
        banner('警报 / 扇形脉冲蓄能',config.fanWindup);
      }
    }
    function strikeCenters(player,config) {
      const centers=[{x:player.x,y:player.y}];
      if(config.strikeCount<2)return centers;
      const towardCenter=Math.atan2(R.H/2-player.y,R.W/2-player.x),radius=config.strikeRadius;
      for(const offset of [0,Math.PI/4,-Math.PI/4,Math.PI/2,-Math.PI/2,Math.PI*3/4,-Math.PI*3/4,Math.PI]) {
        const angle=towardCenter+offset,x=player.x+Math.cos(angle)*config.strikeOffset,y=player.y+Math.sin(angle)*config.strikeOffset;
        if(x-radius>=24&&x+radius<=R.W-24&&y-radius>=24&&y+radius<=R.H-24){centers.push({x,y});break;}
      }
      return centers;
    }
    function beginStrike(e) {
      const s=R.state,config=R.level.boss;
      e.nextSkill=s.time+config.strikeInterval;
      for(const center of strikeCenters(s.player,config))s.warnings.push({id:R.nextId++,kind:'strike',sourceId:e.id,...center,r:config.strikeRadius,born:s.time,detonateAt:s.time+config.strikeDelay,damage:enemyDamage(config.strikeDamage)});
      banner(config.strikeCount>1?'警报 / 双区轰击 · 寻找空隙':'警报 / 离开橙色轰击区',config.strikeDelay+.15);
    }
    function updateBoss(e, dt, distance) {
      const s = R.state, p = s.player,config=R.level.boss;
      if (!e.fanWindup&&(distance > 240 || !R.lineClear(e.x, e.y, p.x, p.y))) R.approach(e, p, e.speed, dt);
      if (distance < e.r + p.r + 12 && s.time >= e.nextAttack) { e.nextAttack = s.time + 1.1; R.damagePlayer(enemyDamage(21)); }
      if (s.time >= e.nextBurst) {
        e.nextBurst = s.time + config.ringInterval;
        const base = Math.atan2(p.y - e.y, p.x - e.x);
        for (let i = 0; i < config.ringCount; i++) R.shoot('enemy', e.x, e.y, base + i * R.TAU / config.ringCount, config.ringSpeed, enemyDamage(config.ringDamage), false, { color: R.COLORS.gold });
        R.effect('ring', e.x, e.y, R.COLORS.gold, { radius: 85, life: .45 });
      }
      if (s.time >= e.nextSkill)beginStrike(e);
      updateFan(e);
    }
    function updateEnemy(e, dt) {
      if (e.hp <= 0) return;
      const distance = R.dist(e, R.state.player);
      if (e.type === 'charger' && distance > 520) e.chargePhase = 'idle';
      if (e.type === 'charger' && e.chargePhase !== 'idle') { updateCharger(e, dt, distance); return; }
      if (e.type !== 'boss' && updateDisengagement(e, dt, distance)) return;
      if (e.type === 'melee') updateMelee(e, dt, distance);
      else if (e.type === 'ranged') updateRanged(e, dt, distance);
      else if (e.type === 'charger') updateCharger(e, dt, distance);
      else updateBoss(e, dt, distance);
    }
    function updatePlayer(dt) {
      const s = R.state, p = s.player;
      if (s.time >= p.shieldUntil) p.shield = 0;
      if (s.time < p.dashUntil) {
        R.moveEntity(p, p.dashX * 810 * dt, p.dashY * 810 * dt);
        if (Math.floor(s.time * 60) % 2 === 0) R.effect('ghost', p.x, p.y, R.COLORS.mint, { life: .24, angle: p.aim });
      } else {
        const m = movementInput(), length = Math.hypot(m.x, m.y);
        if (length) R.moveEntity(p, m.x / length * p.speed * dt, m.y / length * p.speed * dt);
      }
      if (R.input.left || R.input.keys.has('KeyF')) R.melee();
      if (R.input.right || R.input.keys.has('KeyC')) R.ranged();
    }
    function separateEnemies() {
      const enemies = R.state.enemies;
      for (let i = 0; i < enemies.length; i++) for (let j = i + 1; j < enemies.length; j++) {
        const a = enemies[i], b = enemies[j], distance = R.dist(a, b), overlap = a.r + b.r - distance;
        if (a.hp <= 0 || b.hp <= 0 || overlap <= 0) continue;
        const angle = distance > .01 ? Math.atan2(a.y - b.y, a.x - b.x) : a.id * 2.399;
        const dx = Math.cos(angle) * overlap * .2, dy = Math.sin(angle) * overlap * .2;
        R.moveEntity(a, dx, dy); R.moveEntity(b, -dx, -dy);
      }
    }
    function updateWarnings() {
      const s = R.state;
      for (const warning of s.warnings) if (s.time >= warning.detonateAt) {
        R.effect('blast', warning.x, warning.y, R.COLORS.gold, { radius: warning.r, life: .5 });
        R.particles(warning.x, warning.y, R.COLORS.gold, 22);
        if (R.dist(warning, s.player) < warning.r + s.player.r) R.damagePlayer(warning.damage);
        warning.done = true;
      }
      s.warnings = s.warnings.filter(w => !w.done);
    }
    function updatePickups() {
      const s = R.state, p = s.player;
      s.pickups = s.pickups.filter(item => {
        if (R.dist(item, p) >= item.r + p.r) return item.expiresAt > s.time;
        if (item.kind === 'shield') {
          p.shield = item.amount; p.shieldUntil = s.time + item.duration;
          R.floating('护盾 +25', p.x, p.y - 32, R.COLORS.purple);
          R.effect('ring', p.x, p.y, R.COLORS.purple, { radius: 49, life: .4 });
          return false;
        }
        if (p.hp >= p.maxHp) return item.expiresAt > s.time;
        const heal = Math.min(item.heal, p.maxHp - p.hp);
        p.hp += heal; s.lowHealth = p.hp / p.maxHp <= .25;
        R.floating(`+${heal}`, p.x, p.y - 32, R.COLORS.mint);
        R.effect('ring', p.x, p.y, R.COLORS.mint, { radius: 47, life: .4 });
        return false;
      });
    }
    function update(dt) {
      const s = R.state;
      if (s.mode !== 'playing') return;
      s.time += dt;
      if (s.time > s.comboUntil) s.combo = 0;
      updatePlayer(dt);
      if (s.mode !== 'playing') return;
      for (const enemy of s.enemies) { updateEnemy(enemy, dt); if (s.mode !== 'playing') return; }
      separateEnemies(); R.updateProjectiles(dt);
      if (s.mode !== 'playing') return;
      updateWarnings();
      if (s.mode !== 'playing') return;
      updatePickups(); s.enemies = s.enemies.filter(e => e.hp > 0); pruneFeedback();
      if (s.enemies.length === 0 && s.wave > 0 && s.wave < 4 && s.nextWaveAt === null) { s.nextWaveAt = s.time + 2.2; banner('区域肃清 / 下一波信号接近', 2); }
      if (s.nextWaveAt !== null && s.time >= s.nextWaveAt) spawnWave(s.wave + 1);
    }
    function step(seconds = 1 / 60) {
      if (!['playing', 'bossDying'].includes(R.state.mode) || !Number.isFinite(seconds) || seconds <= 0) return R.state;
      let remaining = Math.min(seconds, 120);
      while (remaining > 1e-9 && ['playing', 'bossDying'].includes(R.state.mode)) {
        const dt = Math.min(1 / 60, remaining);
        if (R.state.mode === 'bossDying') updateBossDeath(dt); else update(dt);
        remaining -= dt;
      }
      return R.state;
    }
    Object.assign(R, { reset, start, restart, startLevel, newGame, cancelNewGame, openLevelSelect, continueGame, nextLevel,
      clearInput, togglePause, openTutorial, closeTutorial, banner, spawnEnemy, waveSpawnPoint, spawnWave, finish,
      updateBossDeath, movementInput, updateEnemy, update, step });
  };
})();
