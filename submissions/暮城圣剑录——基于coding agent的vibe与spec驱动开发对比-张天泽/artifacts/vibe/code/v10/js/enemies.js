(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  // ---------- shared geometry helpers ----------
  function pointInSolids(solids, px, py) {
    for (const s of solids) if (px > s.x && px < s.x + s.w && py > s.y && py < s.y + s.h) return true;
    return false;
  }
  function rectHitsSolids(solids, r) {
    for (const s of solids) if (SG.rectsOverlap(r, s)) return true;
    return false;
  }
  // Ray-march between two points; false if any sample lies inside level geometry
  SG.hasLineOfSight = function (level, x1, y1, x2, y2) {
    const solids = level.getSolidRects();
    const dist = Math.hypot(x2 - x1, y2 - y1);
    const steps = Math.max(4, Math.ceil(dist / 18));
    for (let i = 1; i < steps; i++) {
      const t = i / steps;
      if (pointInSolids(solids, x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)) return false;
    }
    return true;
  };

  // ---------- Projectile: animated 3-frame GothicVania pixel fireball + soft bloom halo ----------
  class Projectile {
    constructor(x, y, vx, vy, opts = {}) {
      this.x = x; this.y = y; this.vx = vx; this.vy = vy;
      this.radius = opts.radius || 7;
      this.damage = opts.damage || 1;
      this.life = opts.life || 3.2;
      this.gravity = opts.gravity || 0;
      this.color = opts.color || 0x56dcff;
      this.coreColor = opts.coreColor || 0xfff8dc;
      this.tint = opts.tint !== undefined ? opts.tint : (opts.useRawFire ? 0xffffff : this.color);
      this.deflectable = opts.deflectable !== false;
      this.isVoidBlob = !!opts.isVoidBlob;
      this.dead = false;
      this.age = Math.random() * 3;

      this.container = new PIXI.Container();
      const T = Projectile.textures || {};
      const S = Projectile.sheets || {};
      this.glow = null; this.core = null; this.gfx = null;
      this.frames = (S.fx_fireball && S.fx_fireball.length && S.fx_fireball[0].width > 1) ? S.fx_fireball : null;

      const glowTex = (T.vfx_glow && T.vfx_glow.width > 1) ? T.vfx_glow : opts.glowTex;
      if (glowTex && glowTex.width > 1) {
        this.glow = new PIXI.Sprite(glowTex);
        this.glow.anchor.set(0.5, 0.5);
        this.glow.width = this.radius * 6.4; this.glow.height = this.radius * 6.4;
        this.glow.tint = this.color; this.glow.alpha = 0.65;
        if (PIXI.BLEND_MODES) this.glow.blendMode = PIXI.BLEND_MODES.ADD;
        this.container.addChild(this.glow);
      }
      if (this.frames) {
        this.core = new PIXI.Sprite(this.frames[0]);
        this.core.anchor.set(0.5, 0.5);
        const sc = Math.max(1.05, (this.radius * 2.9) / 26);
        this.core.scale.set(sc, sc);
        this.core.tint = this.tint;
        this.container.addChild(this.core);
      } else {
        this.gfx = new PIXI.Graphics();
        this.gfx.beginFill(this.color, 0.95); this.gfx.drawCircle(0, 0, this.radius + 2); this.gfx.endFill();
        this.gfx.beginFill(this.coreColor, 1); this.gfx.drawCircle(0, 0, Math.max(3, this.radius * 0.55)); this.gfx.endFill();
        this.container.addChild(this.gfx);
      }
      this.container.position.set(this.x, this.y);
    }

    getRect() { return { x: this.x - this.radius, y: this.y - this.radius, w: this.radius * 2, h: this.radius * 2 }; }

    update(dt, level) {
      this.life -= dt;
      this.age += dt;
      if (this.life <= 0) { this.dead = true; return; }
      this.vy += this.gravity * dt;
      this.x += this.vx * dt;
      this.y += this.vy * dt;
      this.container.position.set(this.x, this.y);
      const pulse = 1 + 0.14 * Math.sin(this.age * 18);
      if (this.glow) { this.glow.width = this.radius * 6.4 * pulse; this.glow.height = this.radius * 6.4 * pulse; }
      if (this.core && this.frames) {
        const fi = Math.floor(this.age * 14) % this.frames.length;
        if (this.core.texture !== this.frames[fi]) this.core.texture = this.frames[fi];
        this.core.rotation = Math.atan2(this.vy, this.vx);
      }
      if (rectHitsSolids(level.getSolidRects(), this.getRect())) this.dead = true;
    }

    destroy() { if (this.container && this.container.parent) this.container.parent.removeChild(this.container); }
  }
  Projectile.textures = null;
  Projectile.sheets = null;

  // ---------- Base Enemy with solid-body AABB collision ----------
  class BaseEnemy {
    constructor(x, y, w, h, hp, rig, assets) {
      this.x = x; this.y = y; this.w = w; this.h = h;
      this.vx = 0; this.vy = 0;
      this.hp = hp; this.maxHp = hp;
      this.facing = -1;
      this.dead = false;
      this.hurtFlash = 0;
      this.animTime = Math.random() * 6;
      this.attackHitbox = null;
      this.staggerTimer = 0;
      this.state = 'patrol';
      this.rig = rig;
      this.assets = assets;
      this.flying = false;
      this.coinDropCount = 4;
      this.coinDropValue = 6;
      this.container = rig ? rig.root : new PIXI.Container();
    }

    getRect() { return { x: this.x, y: this.y, w: this.w, h: this.h }; }
    center() { return { x: this.x + this.w / 2, y: this.y + this.h / 2 }; }

    // Axis-separated move against level solids. Both ground & flying enemies use this!
    moveAndCollide(dt, level) {
      const solids = level.getSolidRects();
      const hit = { left: false, right: false, top: false, bottom: false, any: false };
      this.x += this.vx * dt;
      for (const s of solids) {
        if (!SG.rectsOverlap(this, s)) continue;
        if (this.vx > 0) { this.x = s.x - this.w; hit.right = true; }
        else if (this.vx < 0) { this.x = s.x + s.w; hit.left = true; }
        else {
          const pushL = this.x + this.w - s.x, pushR = s.x + s.w - this.x;
          if (pushL < pushR) { this.x -= pushL; hit.right = true; } else { this.x += pushR; hit.left = true; }
        }
      }
      if (hit.left || hit.right) this.vx = 0;
      this.y += this.vy * dt;
      for (const s of solids) {
        if (!SG.rectsOverlap(this, s)) continue;
        if (this.vy > 0) { this.y = s.y - this.h; hit.bottom = true; }
        else if (this.vy < 0) { this.y = s.y + s.h; hit.top = true; }
      }
      if (hit.top || hit.bottom) this.vy = 0;
      hit.any = hit.left || hit.right || hit.top || hit.bottom;
      return hit;
    }

    canSee(player, level) {
      const c = this.center();
      return SG.hasLineOfSight(level, c.x, c.y, player.x + player.w / 2, player.y + player.h / 2);
    }

    triggerStagger(duration, knockDir, effects, sfx) {
      this.staggerTimer = duration;
      this.state = 'stagger';
      this.attackHitbox = null;
      this.vx = knockDir * 190;
      if (sfx) sfx.parry();
      if (effects) {
        const c = this.center();
        effects.spawnBurst(c.x, c.y, { color: 0xffe478, accent: 0x56dcff, size: 1.15 });
      }
    }

    takeDamage(dmg, knockDir, effects, sfx) {
      if (this.dead) return;
      this.hp -= dmg;
      this.hurtFlash = 0.14;
      this.vx += knockDir * 145;
      const c = this.center();
      if (effects) {
        effects.spawnHitFlare(c.x, c.y, 0xfff0b0, 96);
        effects.spawnSparks(c.x, c.y, 9, {
          color: 0xffd27a,
          angleMin: knockDir > 0 ? -1.2 : Math.PI - 1.9,
          angleMax: knockDir > 0 ? 1.2 : Math.PI + 1.9
        });
        effects.spawnSparkles(c.x, c.y, 3, { color: [0xffffff, 0xfff0b0] });
      }
      if (this.hp <= 0) {
        this.dead = true;
        if (sfx) sfx.enemyDie();
        if (effects) this.spawnDeathFx(effects);
      } else if (sfx) {
        sfx.hit();
      }
    }

    spawnDeathFx(effects) {
      const c = this.center();
      effects.spawnAnimFx('fx_enemy_death', c.x, c.y - 6, { scale: 1.55, duration: 0.44, additive: false });
      effects.spawnBurst(c.x, c.y, { color: 0xffbe54, accent: 0xff6840, size: 1.1, embers: 12 });
    }

    syncRig(dt) {
      if (!this.rig) return;
      this.rig.setFacing(this.facing);
      const isWindup = this.state === 'windup';
      const windupFlash = isWindup && Math.floor(this.animTime * 22) % 2 === 0;
      this.rig.setTint(
        this.hurtFlash > 0 ? 0xff9a9a :
        this.staggerTimer > 0 ? 0xffe894 :
        windupFlash ? 0xffe2b8 : 0xffffff
      );
      this.rig.update(dt);
      this.rig.placeAt(this.x + this.w / 2, this.y + this.h / 2);
    }

    destroy() { if (this.container && this.container.parent) this.container.parent.removeChild(this.container); }
  }

  // === 1. GroundWalker: 炼狱焦尸卫 (Burning Ghoul) / 骸骨卫士 (Clothed Skeleton) ===
  class GroundWalker extends BaseEnemy {
    constructor(x, y, minX, maxX, assets, variant = 'ghoul') {
      super(x, y, 40, 38, 56, assets ? SG.createWalkerRig(assets, variant) : null, assets);
      this.variant = variant;
      this.minX = minX; this.maxX = maxX;
      this.dir = -1;
      this.stateTimer = 0;
      this.attackType = 'slam';
      this.attackCooldown = 0.6;
      this.coinDropCount = 4;
      this.coinDropValue = 6;
    }

    spawnDeathFx(effects) {
      const c = this.center();
      if (this.variant === 'skeleton') {
        effects.spawnAnimFx('fx_soul_death', c.x, c.y - 4, { scale: 1.8, duration: 0.42, tint: 0xd8c8ff });
        effects.spawnBurst(c.x, c.y, { color: 0xe8d8ff, accent: 0xff90b8, size: 1.05, embers: 8 });
        effects.spawnDebris(c.x, c.y, 10, { color: 0xd4c4ba, speedMax: 330 });
      } else {
        super.spawnDeathFx(effects);
        effects.spawnDebris(c.x, c.y, 8, { color: 0x6a505c, speedMax: 320 });
      }
    }

    update(dt, player, level, spawnProjectile, sfx, effects) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);
      if (this.attackCooldown > 0) this.attackCooldown -= dt;
      this.attackHitbox = null;

      const pcx = player.x + player.w / 2, pcy = player.y + player.h / 2;
      const c = this.center();
      const dx = pcx - c.x, dy = pcy - c.y;

      if (this.state === 'stagger') {
        this.staggerTimer -= dt;
        this.vx *= 0.86;
        if (this.rig) this.rig.play('stagger', 0.05);
        if (this.staggerTimer <= 0) { this.state = 'patrol'; this.attackCooldown = 0.5; }
      } else if (this.state === 'patrol') {
        const near = Math.abs(dx) < 300 && Math.abs(dy) < 110;
        const seesPlayer = near && this.canSee(player, level);
        if (seesPlayer && Math.abs(dx) < 185 && this.attackCooldown <= 0) {
          this.facing = dx >= 0 ? 1 : -1;
          this.dir = this.facing;
          this.attackType = Math.abs(dx) > 105 ? 'uppercut' : 'slam';
          this.state = 'windup';
          this.stateTimer = this.attackType === 'slam' ? 0.5 : 0.44;
          this.vx = -this.facing * 55;
          if (sfx) sfx.telegraph();
          if (effects) {
            effects.spawnTelegraphGlint(c.x + this.facing * 14, c.y - 26, 0xff8038);
            effects.spawnChargeIn(c.x + this.facing * 16, c.y - 24, 46, 6, 0xffb15a, 0.4);
          }
        } else {
          if (seesPlayer) this.dir = dx >= 0 ? 1 : -1;
          this.facing = this.dir;
          this.vx += (this.dir * (seesPlayer ? 150 : 88) - this.vx) * Math.min(1, dt * 10);
        }
        if (this.rig) this.rig.play('patrol', 0.08);
      } else if (this.state === 'windup') {
        this.stateTimer -= dt;
        this.vx *= 0.84;
        if (this.rig) this.rig.play(this.attackType === 'slam' ? 'windupSlam' : 'windupUppercut', 0.05);
        if (this.stateTimer <= 0) {
          this.state = 'strike';
          this.stateTimer = 0.22;
          if (this.attackType === 'slam') {
            this.vx = this.facing * 350;
            if (this.rig) this.rig.play('slamStrike', 0.03, true);
            if (sfx) sfx.heavySlam();
            if (effects) {
              const fx = c.x + this.facing * 30, fy = this.y + this.h;
              effects.spawnSlashArc(c.x + this.facing * 26, c.y - 2, this.facing, this.facing > 0 ? 10 : 170, 44, 0xffb448, true);
              effects.spawnSmoke(fx, fy, 3, { color: 0xc8b4c4, size: 38 });
              effects.spawnDebris(fx, fy - 4, 6, { color: 0x7c7288, speedMax: 250 });
              effects.spawnRing(fx, fy - 2, 56, 0xffb854, 0.28, 0.3);
              effects.addShake(4, 0.12);
            }
          } else {
            this.vx = this.facing * 430;
            if (dy < -40) this.vy = -310;
            if (this.rig) this.rig.play('uppercutCharge', 0.03, true);
            if (sfx) sfx.slash();
            if (effects) effects.spawnSlashArc(c.x + this.facing * 22, c.y - 8, this.facing, this.facing > 0 ? -24 : -156, 44, 0xff8054, true);
          }
        }
      } else if (this.state === 'strike') {
        this.stateTimer -= dt;
        this.attackHitbox = { x: this.facing > 0 ? this.x + this.w - 4 : this.x - 48, y: this.y - 6, w: 52, h: this.h + 10 };
        if (this.stateTimer <= 0) { this.state = 'recover'; this.stateTimer = 0.6; this.vx = 0; }
      } else if (this.state === 'recover') {
        this.stateTimer -= dt;
        this.vx *= 0.82;
        if (this.rig) this.rig.play('recover', 0.08);
        if (this.stateTimer <= 0) { this.state = 'patrol'; this.attackCooldown = 0.7; }
      }

      this.vy = Math.min(SG.CONST.MAX_FALL_SPEED, this.vy + SG.CONST.GRAVITY * dt);
      const hit = this.moveAndCollide(dt, level);
      if (hit.left || hit.right) {
        this.dir = hit.left ? 1 : -1;
        if (this.state === 'strike' && effects) {
          effects.spawnDebris(hit.right ? this.x + this.w : this.x, c.y, 4, { color: 0x8a809c });
          this.stateTimer = Math.min(this.stateTimer, 0.04);
        }
      }
      if (this.x < this.minX) { this.x = this.minX; this.dir = 1; this.vx = 0; }
      else if (this.x + this.w > this.maxX) { this.x = this.maxX - this.w; this.dir = -1; this.vx = 0; }

      this.syncRig(dt);
    }
  }

  // === 2. GroundSpitter: 猩红秘术师 (Church Wizard — 10-frame hand-raised flame cast!) ===
  class GroundSpitter extends BaseEnemy {
    constructor(x, y, minX, maxX, assets) {
      super(x, y, 36, 46, 48, assets ? SG.createSpitterRig(assets) : null, assets);
      this.minX = minX; this.maxX = maxX;
      this.dir = -1;
      this.stateTimer = 0;
      this.cooldown = 1.0;
      this.retreatMode = false;
      this.coinDropCount = 5;
      this.coinDropValue = 7;
    }

    update(dt, player, level, spawnProjectile, sfx, effects) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);

      const pcx = player.x + player.w / 2, pcy = player.y + player.h / 2;
      const c = this.center();
      const dist = Math.hypot(pcx - c.x, pcy - c.y);
      this.facing = pcx >= c.x ? 1 : -1;

      if (this.state === 'patrol') {
        this.cooldown -= dt;
        const sees = dist < 480 && this.canSee(player, level);
        if (sees && this.cooldown <= 0) {
          this.retreatMode = dist < 165;
          this.state = 'windup';
          this.stateTimer = this.retreatMode ? 0.38 : 0.56;
          if (sfx) sfx.telegraph();
          if (effects) {
            effects.spawnTelegraphGlint(c.x - this.facing * 14, c.y - 24, 0xff7830);
            effects.spawnChargeIn(c.x - this.facing * 14, c.y - 24, 48, 8, 0xffb040, this.stateTimer * 0.9);
          }
        } else {
          this.vx += (this.dir * 52 - this.vx) * Math.min(1, dt * 8);
        }
        if (this.rig) this.rig.play('idle', 0.08);
      } else if (this.state === 'windup') {
        this.stateTimer -= dt;
        this.vx *= 0.85;
        if (this.rig) this.rig.play(this.retreatMode ? 'windupRetreat' : 'windupVolley', 0.05);
        if (this.stateTimer <= 0) {
          this.state = 'recover';
          this.stateTimer = 0.45;
          this.cooldown = 1.85;
          const ox = c.x + this.facing * 18, oy = c.y - 16;
          if (this.retreatMode) {
            this.vx = -this.facing * 270;
            this.vy = -300;
            const ang = Math.atan2(pcy - oy, pcx - ox);
            spawnProjectile(new Projectile(ox, oy, Math.cos(ang) * 355, Math.sin(ang) * 355, { radius: 8, color: 0xff6c28, coreColor: 0xfff4c4, useRawFire: true }));
          } else {
            const g = 620, flightT = SG.clamp(Math.abs(pcx - ox) / 230, 0.55, 1.25);
            const vyMid = (pcy - oy - 0.5 * g * flightT * flightT) / flightT;
            const vxMid = (pcx - ox) / flightT;
            for (const mult of [0.78, 1.0, 1.22]) {
              spawnProjectile(new Projectile(ox, oy, vxMid * mult, Math.min(-180, vyMid) * (0.92 + 0.08 * mult), { radius: 8, gravity: g, color: 0xff9a34, coreColor: 0xfff0b8, useRawFire: true }));
            }
          }
          if (effects) effects.spawnBurst(ox, oy, { color: 0xffa040, accent: 0xffe08a, size: 0.65, ring: false });
          if (this.rig) this.rig.play('spitSnap', 0.03, true);
          if (sfx) sfx.enemyShoot();
        }
      } else {
        this.stateTimer -= dt;
        this.vx *= 0.9;
        if (this.stateTimer <= 0) this.state = 'patrol';
      }

      this.vy = Math.min(SG.CONST.MAX_FALL_SPEED, this.vy + SG.CONST.GRAVITY * dt);
      const hit = this.moveAndCollide(dt, level);
      if (hit.left) this.dir = 1; else if (hit.right) this.dir = -1;
      if (this.x < this.minX) { this.x = this.minX; this.dir = 1; }
      else if (this.x + this.w > this.maxX) { this.x = this.maxX - this.w; this.dir = -1; }
      this.syncRig(dt);
    }
  }

  // === 3. FlyingSwooper: 狱火飞颅 (Fire Skull) — solid body: bonks & stuns on wall impact! ===
  class FlyingSwooper extends BaseEnemy {
    constructor(x, y, assets) {
      super(x, y, 38, 34, 42, assets ? SG.createSwooperRig(assets) : null, assets);
      this.flying = true;
      this.anchorX = x; this.anchorY = y;
      this.state = 'hover';
      this.stateTimer = 0;
      this.cooldown = 0.6;
      this.aimAngle = 0;
      this.coinDropCount = 4;
      this.coinDropValue = 6;
    }

    update(dt, player, level, spawnProjectile, sfx, effects) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);
      if (this.cooldown > 0) this.cooldown -= dt;
      this.attackHitbox = null;

      const pcx = player.x + player.w / 2, pcy = player.y + player.h / 2;
      const c = this.center();
      const dist = Math.hypot(pcx - c.x, pcy - c.y);

      if (this.state === 'stagger' || this.state === 'bonk') {
        this.staggerTimer -= dt;
        this.vx *= 0.88;
        this.vy = this.state === 'bonk' ? Math.min(this.vy + 600 * dt, 260) : this.vy * 0.88;
        if (this.rig) this.rig.play('stagger', 0.05);
        if (this.staggerTimer <= 0) { this.state = 'recover'; this.stateTimer = 0.8; }
      } else if (this.state === 'hover') {
        const targetX = this.anchorX + Math.sin(this.animTime * 1.9) * 75;
        const targetY = this.anchorY + Math.cos(this.animTime * 2.6) * 22;
        this.vx = (targetX - this.x) * 3.5;
        this.vy = (targetY - this.y) * 3.5;
        this.facing = pcx >= c.x ? 1 : -1;
        if (dist < 360 && this.cooldown <= 0 && this.canSee(player, level)) {
          this.state = 'windup';
          this.stateTimer = 0.5;
          this.vx = -this.facing * 50;
          this.vy = -80;
          if (sfx) sfx.telegraph();
          if (effects) effects.spawnTelegraphGlint(c.x, c.y - 12, 0xff7040);
        }
        if (this.rig) this.rig.play('hover', 0.06);
      } else if (this.state === 'windup') {
        this.stateTimer -= dt;
        this.vx *= 0.9; this.vy *= 0.9;
        this.facing = pcx >= c.x ? 1 : -1;
        const leadX = pcx + player.vx * 0.18, leadY = pcy + Math.min(0, player.vy) * 0.08;
        this.aimAngle = Math.atan2(leadY - c.y, leadX - c.x);
        if (effects && Math.random() < 0.5) {
          effects.spawnEmbers(c.x, c.y, 1, { color: [0xff7838, 0xffd27a], speedMin: 40, speedMax: 85, angleMin: this.aimAngle - 0.25, angleMax: this.aimAngle + 0.25, lifeMin: 0.15, lifeMax: 0.26, gravity: 0 });
        }
        if (this.rig) this.rig.play('windupSwoop', 0.05);
        if (this.stateTimer <= 0) {
          if (!this.canSee(player, level)) {
            this.state = 'recover'; this.stateTimer = 0.4;
          } else {
            this.vx = Math.cos(this.aimAngle) * 420;
            this.vy = Math.sin(this.aimAngle) * 420;
            this.state = 'swoop';
            this.stateTimer = 0.62;
            if (sfx) sfx.slash();
            if (effects) effects.spawnRing(c.x, c.y, 34, 0xff8040, 0.22);
          }
        }
      } else if (this.state === 'swoop') {
        this.stateTimer -= dt;
        this.vy -= 520 * dt;
        this.attackHitbox = { x: this.x - 4, y: this.y - 4, w: this.w + 8, h: this.h + 8 };
        if (effects && Math.random() < 0.55) {
          effects.spawnAfterimage(this.x, this.y, this.w, this.h, this.vx >= 0 ? 1 : -1, 0xff6838, this.rig ? this.rig.getCurrentSnapshot() : null);
        }
        if (this.rig) this.rig.play('swoopDive', 0.04);
        if (this.stateTimer <= 0) { this.state = 'recover'; this.stateTimer = 0.72; this.cooldown = 1.1; }
      } else {
        this.stateTimer -= dt;
        this.vx = (this.anchorX - this.x) * 2.5;
        this.vy = (this.anchorY - this.y) * 2.5;
        if (this.rig) this.rig.play('brakeRecover', 0.08);
        if (this.stateTimer <= 0) this.state = 'hover';
      }

      const preVx = this.vx, preVy = this.vy;
      const hit = this.moveAndCollide(dt, level);
      if (hit.any && this.state === 'swoop') {
        // Solid body slams into wall/floor and stuns instead of clipping through!
        this.state = 'bonk';
        this.staggerTimer = 0.6;
        this.attackHitbox = null;
        this.cooldown = 1.4;
        this.vx = hit.left || hit.right ? -preVx * 0.35 : preVx * 0.4;
        this.vy = hit.top || hit.bottom ? -preVy * 0.3 : preVy * 0.3;
        const ix = hit.right ? this.x + this.w : hit.left ? this.x : c.x;
        const iy = hit.bottom ? this.y + this.h : hit.top ? this.y : c.y;
        if (sfx) sfx.hit();
        if (effects) {
          effects.spawnBurst(ix, iy, { color: 0xffd27a, accent: 0xff6838, size: 0.85 });
          effects.spawnDebris(ix, iy, 4, { color: 0x8a809c, speedMax: 220 });
          effects.spawnEmbers(c.x, c.y, 5, { color: [0xff5830, 0xffcf56] });
          effects.addShake(3.5, 0.1);
        }
      }
      this.syncRig(dt);
    }
  }

  // === 4. FlyingShooter: 幽冥死灵 (GothicVania Ghost — shriek cast + animated vanish/appear blink!) ===
  class FlyingShooter extends BaseEnemy {
    constructor(x, y, assets) {
      super(x, y, 38, 42, 46, assets ? SG.createShooterRig(assets) : null, assets);
      this.flying = true;
      this.anchorX = x; this.anchorY = y;
      this.state = 'patrol';
      this.stateTimer = 0;
      this.cooldown = 1.25;
      this.blinkCooldown = 0;
      this.level = null;
      this.coinDropCount = 5;
      this.coinDropValue = 8;
    }

    spawnDeathFx(effects) {
      const c = this.center();
      effects.spawnAnimFx('fx_ghost_vanish', c.x, c.y, { scale: 1.5, duration: 0.45, tint: 0x8ce8ff });
      effects.spawnBurst(c.x, c.y, { color: 0x56dcff, accent: 0xb878ff, size: 1.05, embers: 10 });
    }

    takeDamage(dmg, knockDir, effects, sfx) {
      super.takeDamage(dmg, knockDir, effects, sfx);
      if (this.dead || this.blinkCooldown > 0 || !this.level) return;
      const solids = this.level.getSolidRects();
      const tries = [[knockDir * 95, -35], [knockDir * 60, -60], [-knockDir * 80, -40], [0, -70]];
      for (const [ox, oy] of tries) {
        const r = { x: this.x + ox, y: this.y + oy, w: this.w, h: this.h };
        const c0 = this.center();
        if (!rectHitsSolids(solids, r) && SG.hasLineOfSight(this.level, c0.x, c0.y, r.x + r.w / 2, r.y + r.h / 2)) {
          if (effects) {
            effects.spawnAnimFx('fx_ghost_vanish', c0.x, c0.y, { scale: 1.38, duration: 0.34, tint: 0x9cecff });
            effects.spawnRing(c0.x, c0.y, 34, 0x56dcff, 0.24);
          }
          this.x = r.x; this.y = r.y;
          this.blinkCooldown = 2.4;
          if (effects) {
            effects.spawnAnimFx('fx_ghost_appear', this.x + this.w / 2, this.y + this.h / 2, { scale: 1.38, duration: 0.3, tint: 0x9cecff });
            effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 34, 0xb878ff, 0.24);
          }
          break;
        }
      }
    }

    update(dt, player, level, spawnProjectile, sfx, effects) {
      this.level = level;
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);
      if (this.blinkCooldown > 0) this.blinkCooldown = Math.max(0, this.blinkCooldown - dt);

      const pcx = player.x + player.w / 2, pcy = player.y + player.h / 2;
      const c = this.center();
      const dist = Math.hypot(pcx - c.x, pcy - c.y);
      this.facing = pcx >= c.x ? 1 : -1;

      let goalX = this.anchorX + Math.sin(this.animTime * 1.4) * 42;
      const goalY = this.anchorY + Math.cos(this.animTime * 2.1) * 20;
      if (dist < 185) goalX = c.x - this.facing * 100;
      this.vx += ((goalX - this.x) * 2.5 - this.vx) * Math.min(1, dt * 6);
      this.vy += ((goalY - this.y) * 2.5 - this.vy) * Math.min(1, dt * 6);

      if (this.state === 'patrol') {
        this.cooldown -= dt;
        if (dist < 490 && this.cooldown <= 0 && this.canSee(player, level)) {
          this.state = 'windup';
          this.stateTimer = 0.6;
          if (sfx) sfx.telegraph();
          if (effects) {
            effects.spawnTelegraphGlint(c.x, c.y - 26, 0x56dcff);
            effects.spawnChargeIn(c.x, c.y - 24, 56, 9, 0x80ecff, 0.52);
          }
        }
        if (this.rig) this.rig.play('float', 0.08);
      } else if (this.state === 'windup') {
        this.stateTimer -= dt;
        if (this.rig) this.rig.play('windupCast', 0.05);
        if (this.stateTimer <= 0) {
          if (this.canSee(player, level)) {
            const baseAng = Math.atan2(pcy - c.y, pcx - c.x);
            for (const offset of [-0.22, 0, 0.22]) {
              const ang = baseAng + offset;
              spawnProjectile(new Projectile(c.x, c.y - 10, Math.cos(ang) * 295, Math.sin(ang) * 295, {
                radius: 7, color: 0x48e0ff, coreColor: 0xeafaff, tint: 0x62f0ff
              }));
            }
            if (effects) effects.spawnBurst(c.x, c.y - 10, { color: 0x62f0ff, accent: 0xffffff, size: 0.72, ring: true });
            if (sfx) sfx.enemyShoot();
          }
          if (this.rig) this.rig.play('castRelease', 0.04, true);
          this.state = 'recover';
          this.stateTimer = 0.55;
          this.cooldown = 2.25;
        }
      } else {
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) this.state = 'patrol';
      }

      this.moveAndCollide(dt, level);
      this.syncRig(dt);
    }
  }

  // Keep flyers from stacking inside each other (and push out respecting solids when level provided)
  SG.separateFlyers = function (enemies, level = null) {
    const solids = level ? level.getSolidRects() : null;
    for (let i = 0; i < enemies.length; i++) {
      const a = enemies[i];
      if (!a.flying || a.dead) continue;
      for (let j = i + 1; j < enemies.length; j++) {
        const b = enemies[j];
        if (!b.flying || b.dead) continue;
        const dx = (b.x + b.w / 2) - (a.x + a.w / 2), dy = (b.y + b.h / 2) - (a.y + a.h / 2);
        const d = Math.hypot(dx, dy) || 0.01, min = 40;
        if (d < min) {
          const push = (min - d) * 0.5;
          const px = (dx / d) * push, py = (dy / d) * push;
          const ax = a.x - px, ay = a.y - py;
          const bx = b.x + px, by = b.y + py;
          if (!solids || !rectHitsSolids(solids, { x: ax, y: ay, w: a.w, h: a.h })) { a.x = ax; a.y = ay; }
          if (!solids || !rectHitsSolids(solids, { x: bx, y: by, w: b.w, h: b.h })) { b.x = bx; b.y = by; }
        }
      }
    }
  };

  SG.Projectile = Projectile;
  SG.BaseEnemy = BaseEnemy;
  SG.GroundWalker = GroundWalker;
  SG.GroundSpitter = GroundSpitter;
  SG.FlyingSwooper = FlyingSwooper;
  SG.FlyingShooter = FlyingShooter;
})(window);
