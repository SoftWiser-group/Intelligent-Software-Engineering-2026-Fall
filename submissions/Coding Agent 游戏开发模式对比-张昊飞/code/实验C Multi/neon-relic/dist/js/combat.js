/* Damage, attacks, projectiles and transient combat feedback. */
(() => {
  'use strict';
  const M = window.NeonRelicModules = window.NeonRelicModules || {};
  M.installCombat = function installCombat(R) {
    function effect(kind, x, y, color = R.COLORS.mint, extra = {}) {
      R.state.effects.push({ id: R.nextId++, kind, x, y, color, born: R.state.time, life: .35, ...extra });
    }
    function particles(x, y, color, count = 9) {
      for (let i = 0; i < count; i++) {
        const angle = R.random() * R.TAU, speed = 35 + R.random() * 110;
        effect('particle', x, y, color, { vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed, life: .3 + R.random() * .35, size: 1 + R.random() * 2 });
      }
    }
    function floating(text, x, y, color = R.COLORS.red, big = false) {
      R.state.texts.push({ text, x, y, color, big, born: R.state.time, life: .85 });
    }
    function kickShake(amplitude = 2, duration = .1) {
      const s = R.state;
      s.shake = { startedAt: s.time, until: s.time + duration, amplitude: Math.max(amplitude, s.time < s.shake.until ? s.shake.amplitude : 0) };
    }
    function damageEnemy(enemy, amount, criticalEligible = true, heavyHit = false) {
      const s = R.state;
      if (!enemy || enemy.hp <= 0 || s.mode !== 'playing') return 0;
      let critical = false;
      if (criticalEligible) {
        s.hitCount++;
        critical = s.hitCount % 5 === 0;
        s.combo = s.time > s.comboUntil ? 1 : s.combo + 1;
        s.comboUntil = s.time + 3;
        s.bestCombo = Math.max(s.bestCombo, s.combo);
      }
      const damage = Math.round(amount * s.player.damageMultiplier * (critical ? 1.75 : 1));
      enemy.hp = Math.max(0, enemy.hp - damage);
      enemy.flashUntil = s.time + .15;
      floating(`${critical ? '暴击 ' : ''}${damage}`, enemy.x, enemy.y - enemy.r - 6, critical ? R.COLORS.gold : '#e5fff7', critical);
      particles(enemy.x, enemy.y, critical ? R.COLORS.gold : R.COLORS.mint, critical ? 12 : 5);
      if (heavyHit || damage >= 70) kickShake(critical ? 3 : 2, .1);
      if (enemy.hp <= 0) {
        s.kills++;
        effect('ring', enemy.x, enemy.y, enemy.type === 'boss' ? R.COLORS.gold : R.COLORS.red, { radius: enemy.r + 30, life: .55 });
        if (enemy.type !== 'boss' && R.random() < .4) s.pickups.push({ id: R.nextId++, kind: 'health', x: enemy.x, y: enemy.y, r: 12, heal: 32, born: s.time, expiresAt: s.time + 22 });
        if (enemy.type === 'boss') beginBossDeath(enemy);
      }
      return damage;
    }
    function damagePlayer(amount) {
      const s = R.state, p = s.player;
      if (s.mode !== 'playing' || p.hp <= 0 || s.time < p.invulnerableUntil) return false;
      if (s.time >= p.shieldUntil) p.shield = 0;
      const absorbed = Math.min(p.shield, amount), healthDamage = amount - absorbed;
      p.shield -= absorbed;
      p.hp = Math.max(0, p.hp - healthDamage);
      p.flashUntil = s.time + .2;
      p.invulnerableUntil = s.time + .38;
      s.screenFlashUntil = s.time + .18;
      s.lowHealth = p.hp / p.maxHp <= .25;
      if (absorbed) floating(`护盾 −${absorbed}`, p.x, p.y - 44, R.COLORS.purple);
      if (healthDamage) floating(`−${healthDamage}`, p.x, p.y - 30, R.COLORS.red, true);
      particles(p.x, p.y, healthDamage ? R.COLORS.red : R.COLORS.purple, 7);
      kickShake(3, .1);
      if (p.hp <= 0) R.finish('defeat');
      return true;
    }
    function beginBossDeath(enemy) {
      const s = R.state;
      if (s.mode !== 'playing' || s.bossDeath) return;
      s.bossDeath = { x: enemy.x, y: enemy.y, r: enemy.r, startedAt: s.time, endsAt: s.time + 1.5 };
      s.mode = 'bossDying';
      s.projectiles = [];
      s.warnings = [];
      for(const other of s.enemies)other.fanWindup=null;
      R.clearInput();
      const finalText = s.texts[s.texts.length - 1];
      if (finalText) finalText.life = 1.5;
      effect('bossDeath', enemy.x, enemy.y, R.COLORS.gold, { radius: enemy.r, life: 1.5 });
      for (let i = 0; i < 32; i++) {
        const angle = R.random() * R.TAU, speed = 35 + R.random() * 110;
        effect('particle', enemy.x, enemy.y, R.COLORS.gold, { vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed, life: 1.5, size: 2 + R.random() * 3 });
      }
      kickShake(4, .12);
      R.banner('核心信号瓦解 / 遗迹正在稳定', 1.5);
      R.syncUI();
    }
    function canUse(name, cooldown) {
      const s = R.state;
      if (s.mode !== 'playing' || s.time + 1e-8 < s.player.cooldowns[name]) return false;
      s.player.cooldowns[name] = s.time + cooldown;
      return true;
    }
    function melee() {
      if (!canUse('melee', R.state.player.meleeCooldown)) return false;
      const p = R.state.player;
      effect('slash', p.x, p.y, R.COLORS.mint, { angle: p.aim, radius: p.meleeRadius, halfAngle: p.meleeHalfAngle, life: .19 });
      for (const enemy of R.state.enemies) {
        const angle = Math.atan2(enemy.y - p.y, enemy.x - p.x);
        if (enemy.hp > 0 && R.dist(enemy, p) < p.meleeRadius + enemy.r && Math.abs(R.angleDiff(angle, p.aim)) < p.meleeHalfAngle && R.lineClear(p.x, p.y, enemy.x, enemy.y)) damageEnemy(enemy, p.meleeDamage);
      }
      return true;
    }
    function shoot(owner, x, y, angle, speed, damage, pierce = false, extra = {}) {
      const radius = pierce ? 7 : owner === 'player' ? 4 : 6;
      const projectile = { id: R.nextId++, owner, x, y, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed, r: radius, damage, pierce, hitIds: [], expiresAt: R.state.time + 3.2, ...extra };
      if (!R.blocked(x, y, projectile.r)) R.state.projectiles.push(projectile);
      return projectile;
    }
    function ranged() {
      if (!canUse('ranged', R.state.player.rangedCooldown)) return false;
      const p = R.state.player;
      shoot('player', p.x + Math.cos(p.aim) * 23, p.y + Math.sin(p.aim) * 23, p.aim, p.rangedSpeed, p.rangedDamage);
      effect('muzzle', p.x + Math.cos(p.aim) * 25, p.y + Math.sin(p.aim) * 25, R.COLORS.mint, { life: .12 });
      return true;
    }
    function whirlwind() {
      if (!canUse('whirlwind', R.state.player.whirlwindCooldown)) return false;
      const p = R.state.player;
      effect('whirlwind', p.x, p.y, R.COLORS.mint, { radius: p.whirlwindRadius, life: .5 });
      for (const enemy of R.state.enemies) if (enemy.hp > 0 && R.dist(enemy, p) < p.whirlwindRadius + enemy.r && R.lineClear(p.x, p.y, enemy.x, enemy.y)) damageEnemy(enemy, p.whirlwindDamage, true, true);
      return true;
    }
    function pierce() {
      if (!canUse('pierce', R.state.player.pierceCooldown)) return false;
      const p = R.state.player;
      shoot('player', p.x + Math.cos(p.aim) * 25, p.y + Math.sin(p.aim) * 25, p.aim, p.pierceSpeed, p.pierceDamage, true, {r:p.pierceRadius,heavyHit:true});
      effect('muzzle', p.x, p.y, R.COLORS.purple, { life: .2 });
      R.moveEntity(p, -Math.cos(p.aim) * 14, -Math.sin(p.aim) * 14);
      return true;
    }
    function dash() {
      if (!canUse('dash', 2.3)) return false;
      const s = R.state, p = s.player, movement = R.movementInput(), length = Math.hypot(movement.x, movement.y);
      p.dashX = length ? movement.x / length : Math.cos(p.aim);
      p.dashY = length ? movement.y / length : Math.sin(p.aim);
      p.dashUntil = s.time + .17;
      p.invulnerableUntil = Math.max(p.invulnerableUntil, s.time + .24);
      effect('ring', p.x, p.y, R.COLORS.mint, { radius: 45, life: .25 });
      return true;
    }
    function updateProjectiles(dt) {
      const s = R.state;
      for (const projectile of s.projectiles) {
        if (projectile.expiresAt <= s.time) continue;
        const steps = Math.max(1, Math.ceil(Math.hypot(projectile.vx, projectile.vy) * dt / 5));
        for (let i = 0; i < steps; i++) {
          projectile.x += projectile.vx * dt / steps;
          projectile.y += projectile.vy * dt / steps;
          if (R.blocked(projectile.x, projectile.y, projectile.r)) {
            projectile.expiresAt = 0;
            particles(projectile.x, projectile.y, projectile.owner === 'player' ? R.COLORS.mint : projectile.color || R.COLORS.red, 3);
            break;
          }
          if (projectile.owner === 'player') {
            for (const enemy of s.enemies) if (enemy.hp > 0 && !projectile.hitIds.includes(enemy.id) && R.dist(projectile, enemy) < projectile.r + enemy.r) {
              projectile.hitIds.push(enemy.id);
              damageEnemy(enemy, projectile.damage, true, projectile.heavyHit);
              if (!projectile.pierce) { projectile.expiresAt = 0; break; }
            }
          } else if (R.dist(projectile, s.player) < projectile.r + s.player.r) { damagePlayer(projectile.damage); projectile.expiresAt = 0; }
          if (projectile.expiresAt === 0 || s.mode !== 'playing') break;
        }
      }
      s.projectiles = s.projectiles.filter(projectile => projectile.expiresAt > s.time);
    }
    Object.assign(R, { effect, particles, floating, kickShake, damageEnemy, damagePlayer, beginBossDeath, canUse, melee, shoot, ranged, whirlwind, pierce, dash, updateProjectiles });
  };
})();
