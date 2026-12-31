(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Projectile {
    constructor(x, y, vx, vy, opts = {}) {
      this.x = x;
      this.y = y;
      this.vx = vx;
      this.vy = vy;
      this.radius = opts.radius || 7;
      this.damage = opts.damage || 1;
      this.life = opts.life || 3.2;
      this.gravity = opts.gravity || 0;
      this.color = opts.color || 0x42c8ff;
      this.coreColor = opts.coreColor || 0xfff8dc;
      this.deflectable = opts.deflectable !== false;
      this.isVoidBlob = !!opts.isVoidBlob;
      this.dead = false;

      this.container = new PIXI.Container();
      this.gfx = new PIXI.Graphics();
      this.glow = null;
      if (opts.glowTex && opts.glowTex.width > 1) {
        this.glow = new PIXI.Sprite(opts.glowTex);
        this.glow.anchor.set(0.5, 0.5);
        this.glow.width = this.radius * 5.2;
        this.glow.height = this.radius * 5.2;
        this.glow.tint = this.color;
        this.glow.alpha = 0.65;
        if (PIXI.BLEND_MODES) this.glow.blendMode = PIXI.BLEND_MODES.ADD;
        this.container.addChild(this.glow);
      }
      this.container.addChild(this.gfx);
      this._draw();
      this.container.position.set(this.x, this.y);
    }

    _draw() {
      this.gfx.clear();
      this.gfx.beginFill(this.color, 0.95);
      this.gfx.drawCircle(0, 0, this.radius + 2.5);
      this.gfx.endFill();
      this.gfx.beginFill(this.coreColor, 1);
      this.gfx.drawCircle(0, 0, Math.max(3, this.radius * 0.58));
      this.gfx.endFill();
    }

    getRect() {
      return { x: this.x - this.radius, y: this.y - this.radius, w: this.radius * 2, h: this.radius * 2 };
    }

    update(dt, level) {
      this.life -= dt;
      if (this.life <= 0) { this.dead = true; return; }
      this.vy += this.gravity * dt;
      this.x += this.vx * dt;
      this.y += this.vy * dt;
      this.container.position.set(this.x, this.y);

      const r = this.getRect();
      for (const s of level.getSolidRects()) {
        if (SG.rectsOverlap(r, s)) { this.dead = true; return; }
      }
    }

    destroy() {
      if (this.container && this.container.parent) this.container.parent.removeChild(this.container);
    }
  }

  class BaseEnemy {
    constructor(x, y, w, h, hp, rig, assets) {
      this.x = x;
      this.y = y;
      this.w = w;
      this.h = h;
      this.vx = 0;
      this.vy = 0;
      this.hp = hp;
      this.maxHp = hp;
      this.facing = -1;
      this.dead = false;
      this.hurtFlash = 0;
      this.animTime = Math.random() * 6;
      this.attackHitbox = null;
      this.staggerTimer = 0;
      this.state = 'patrol';
      this.rig = rig;
      this.assets = assets;
      this.container = rig ? rig.root : new PIXI.Container();
    }

    getRect() { return { x: this.x, y: this.y, w: this.w, h: this.h }; }

    triggerStagger(duration, knockDir, effects, sfx) {
      this.staggerTimer = duration;
      this.state = 'stagger';
      this.attackHitbox = null;
      this.vx = knockDir * 190;
      if (sfx) sfx.parry();
      if (effects) {
        effects.spawnHitFlare(this.x + this.w / 2, this.y + this.h / 2, 0xffe478, 128);
        effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 14, { color: 0xf4dca6 });
      }
    }

    takeDamage(dmg, knockDir, effects, sfx) {
      if (this.dead) return;
      this.hp -= dmg;
      this.hurtFlash = 0.14;
      this.vx += knockDir * 145;
      if (effects) {
        effects.spawnHitFlare(this.x + this.w / 2, this.y + this.h / 2, 0xfff2b2, 92);
        effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 10, { color: 0x42c8ff });
      }
      if (this.hp <= 0) {
        this.dead = true;
        if (sfx) sfx.enemyDie();
        if (effects) {
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 48, 0xf4dca6, 0.28);
          effects.spawnSmoke(this.x + this.w / 2, this.y + this.h / 2, 4, { color: 0xeee5d5, size: 52 });
          effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 16, { color: 0xffcf56 });
        }
      } else if (sfx) {
        sfx.hit();
      }
    }

    syncRig(dt) {
      if (!this.rig) return;
      this.rig.setFacing(this.facing);
      this.rig.setTint(this.hurtFlash > 0 ? 0xffbbbb : this.staggerTimer > 0 ? 0xffe89e : 0xffffff);
      this.rig.update(dt);
      this.rig.root.position.set(this.x + this.w / 2, this.y + this.h / 2);
    }

    destroy() {
      if (this.container && this.container.parent) this.container.parent.removeChild(this.container);
    }
  }

  // === 1. 巨石魔像卫 (Monolith Golem): Raised-Club Slam + Debris + Charge ===
  class GroundWalker extends BaseEnemy {
    constructor(x, y, minX, maxX, assets) {
      super(x, y, 40, 38, 56, assets ? SG.createWalkerRig(assets) : null, assets);
      this.minX = minX;
      this.maxX = maxX;
      this.dir = -1;
      this.state = 'patrol';
      this.stateTimer = 0;
      this.attackType = 'slam';
    }

    update(dt, player, level, spawnProjectile, sfx, effects) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);
      this.attackHitbox = null;

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2;
      const dx = pcx - cx;
      const dy = pcy - cy;

      if (this.state === 'stagger') {
        this.staggerTimer -= dt;
        this.vx *= 0.86;
        if (this.rig) this.rig.play('stagger', 0.05);
        if (this.staggerTimer <= 0) this.state = 'patrol';
      } else if (this.state === 'patrol') {
        const seesPlayer = Math.abs(dx) < 280 && Math.abs(dy) < 110;
        if (seesPlayer && Math.abs(dx) < 185) {
          this.facing = dx >= 0 ? 1 : -1;
          this.dir = this.facing;
          this.attackType = Math.abs(dx) > 105 ? 'uppercut' : 'slam';
          this.state = 'windup';
          this.stateTimer = this.attackType === 'slam' ? 0.48 : 0.42;
          this.vx = -this.facing * 55;
          if (sfx) sfx.telegraph();
          if (effects) effects.spawnTelegraphGlint(cx + this.facing * 18, cy - 22, 0xff8038);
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
              effects.spawnSlashArc(cx + this.facing * 26, cy, this.facing, this.facing > 0 ? 18 : 162, 48, 0xffcf56);
              effects.spawnSmoke(cx + this.facing * 22, this.y + this.h, 3, { color: 0xeae2d2, size: 36 });
              effects.spawnDebris(cx + this.facing * 24, this.y + this.h - 4, 5, { color: 0xa4aab2, speedMax: 240 });
            }
          } else {
            this.vx = this.facing * 430;
            if (dy < -40) this.vy = -310;
            if (this.rig) this.rig.play('uppercutCharge', 0.03, true);
            if (sfx) sfx.slash();
            if (effects) effects.spawnSlashArc(cx + this.facing * 22, cy - 8, this.facing, this.facing > 0 ? -32 : -148, 46, 0x42c8ff);
          }
        }
      } else if (this.state === 'strike') {
        this.stateTimer -= dt;
        this.attackHitbox = { x: this.facing > 0 ? this.x + this.w - 4 : this.x - 48, y: this.y - 6, w: 52, h: this.h + 10 };
        if (this.stateTimer <= 0) {
          this.state = 'recover';
          this.stateTimer = 0.6;
          this.vx = 0;
        }
      } else if (this.state === 'recover') {
        this.stateTimer -= dt;
        this.vx *= 0.82;
        if (this.rig) this.rig.play('recover', 0.08);
        if (this.stateTimer <= 0) this.state = 'patrol';
      }

      this.x += this.vx * dt;
      if (this.x < this.minX) { this.x = this.minX; this.dir = 1; this.vx = 0; }
      else if (this.x + this.w > this.maxX) { this.x = this.maxX - this.w; this.dir = -1; this.vx = 0; }

      this.vy = Math.min(SG.CONST.MAX_FALL_SPEED, this.vy + SG.CONST.GRAVITY * dt);
      this.y += this.vy * dt;
      for (const s of level.getSolidRects()) {
        if (SG.rectsOverlap(this, s) && this.vy > 0) { this.y = s.y - this.h; this.vy = 0; }
      }

      this.syncRig(dt);
    }
  }

  // === 2. 荆棘凝视株 (Gaze Briar-Idol): Cock-Back Medallion Eye Wind-Up -> 3-Orb Mortar Volley ===
  class GroundSpitter extends BaseEnemy {
    constructor(x, y, minX, maxX, assets) {
      super(x, y, 36, 46, 48, assets ? SG.createSpitterRig(assets) : null, assets);
      this.minX = minX;
      this.maxX = maxX;
      this.dir = -1;
      this.state = 'patrol';
      this.stateTimer = 0;
      this.cooldown = 1.0;
      this.retreatMode = false;
    }

    update(dt, player, level, spawnProjectile, sfx, effects) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2;
      const dist = Math.hypot(pcx - cx, pcy - cy);
      this.facing = pcx >= cx ? 1 : -1;

      if (this.state === 'patrol') {
        this.cooldown -= dt;
        if (dist < 480 && this.cooldown <= 0) {
          this.retreatMode = dist < 165;
          this.state = 'windup';
          this.stateTimer = this.retreatMode ? 0.34 : 0.52;
          if (sfx) sfx.telegraph();
          if (effects) effects.spawnTelegraphGlint(cx, cy - 26, 0xff6838);
        } else {
          this.vx += (this.dir * 52 - this.vx) * Math.min(1, dt * 8);
          this.x += this.vx * dt;
          if (this.x < this.minX) { this.x = this.minX; this.dir = 1; }
          else if (this.x + this.w > this.maxX) { this.x = this.maxX - this.w; this.dir = -1; }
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
          const glowTex = this.assets && this.assets.textures ? this.assets.textures.vfx_glow : null;
          if (this.retreatMode) {
            this.vx = -this.facing * 270;
            this.vy = -300;
            const ang = Math.atan2(pcy - (cy - 12), pcx - cx);
            spawnProjectile(
              new Projectile(cx + this.facing * 14, cy - 12, Math.cos(ang) * 355, Math.sin(ang) * 355, {
                radius: 7, color: 0xff6838, coreColor: 0xfff4c4, glowTex
              })
            );
          } else {
            for (const mult of [0.75, 1.0, 1.25]) {
              spawnProjectile(
                new Projectile(cx + this.facing * 12, cy - 18, this.facing * 215 * mult, -315 - 35 * mult, {
                  radius: 7, gravity: 620, color: 0xffcf56, coreColor: 0xff5a28, glowTex
                })
              );
            }
          }
          if (this.rig) this.rig.play('spitSnap', 0.03, true);
          if (sfx) sfx.enemyShoot();
        }
      } else {
        this.stateTimer -= dt;
        this.x += this.vx * dt;
        this.vx *= 0.9;
        if (this.stateTimer <= 0) this.state = 'patrol';
      }

      this.x = SG.clamp(this.x, this.minX, this.maxX - this.w);
      this.vy = Math.min(SG.CONST.MAX_FALL_SPEED, this.vy + SG.CONST.GRAVITY * dt);
      this.y += this.vy * dt;
      for (const s of level.getSolidRects()) {
        if (SG.rectsOverlap(this, s) && this.vy > 0) { this.y = s.y - this.h; this.vy = 0; }
      }
      this.syncRig(dt);
    }
  }

  // === 3. 风车狮鹫枭 (Meadow Gale-Griffin): Cocked-Wings Wind-Up -> Curved Swoop ===
  class FlyingSwooper extends BaseEnemy {
    constructor(x, y, assets) {
      super(x, y, 38, 34, 42, assets ? SG.createSwooperRig(assets) : null, assets);
      this.anchorX = x;
      this.anchorY = y;
      this.state = 'hover';
      this.stateTimer = 0;
    }

    update(dt, player, level, spawnProjectile, sfx, effects) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);
      this.attackHitbox = null;

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2;
      const dist = Math.hypot(pcx - cx, pcy - cy);

      if (this.state === 'stagger') {
        this.staggerTimer -= dt;
        this.vx *= 0.9; this.vy *= 0.9;
        if (this.rig) this.rig.play('stagger', 0.05);
        if (this.staggerTimer <= 0) this.state = 'recover';
      } else if (this.state === 'hover') {
        const targetX = this.anchorX + Math.sin(this.animTime * 1.9) * 75;
        const targetY = this.anchorY + Math.cos(this.animTime * 2.6) * 22;
        this.vx = (targetX - this.x) * 3.5;
        this.vy = (targetY - this.y) * 3.5;
        this.facing = pcx >= cx ? 1 : -1;
        if (dist < 360) {
          this.state = 'windup';
          this.stateTimer = 0.46;
          this.vx = -this.facing * 50;
          this.vy = -80;
          if (sfx) sfx.telegraph();
          if (effects) effects.spawnTelegraphGlint(cx, cy - 10, 0x42c8ff);
        }
        if (this.rig) this.rig.play('hover', 0.06);
      } else if (this.state === 'windup') {
        this.stateTimer -= dt;
        this.facing = pcx >= cx ? 1 : -1;
        if (this.rig) this.rig.play('windupSwoop', 0.05);
        if (this.stateTimer <= 0) {
          const ang = Math.atan2(pcy - cy, pcx - cx);
          this.vx = Math.cos(ang) * 400;
          this.vy = Math.sin(ang) * 400;
          this.state = 'swoop';
          this.stateTimer = 0.65;
          if (sfx) sfx.slash();
        }
      } else if (this.state === 'swoop') {
        this.stateTimer -= dt;
        this.vy -= 520 * dt;
        this.attackHitbox = { x: this.x - 4, y: this.y - 4, w: this.w + 8, h: this.h + 8 };
        if (this.rig) this.rig.play('swoopDive', 0.04);
        if (this.stateTimer <= 0) {
          this.state = 'recover';
          this.stateTimer = 0.72;
        }
      } else {
        this.stateTimer -= dt;
        this.vx = (this.anchorX - this.x) * 2.5;
        this.vy = (this.anchorY - this.y) * 2.5;
        if (this.rig) this.rig.play('brakeRecover', 0.08);
        if (this.stateTimer <= 0) this.state = 'hover';
      }

      this.x += this.vx * dt;
      this.y += this.vy * dt;
      this.syncRig(dt);
    }
  }

  // === 4. 游荡秘术师 (Rogue Duelist Wizard): Dual-Arm Skyward Raise Cast -> 3-Fan Volley ===
  class FlyingShooter extends BaseEnemy {
    constructor(x, y, assets) {
      super(x, y, 38, 42, 46, assets ? SG.createShooterRig(assets) : null, assets);
      this.anchorX = x;
      this.anchorY = y;
      this.state = 'patrol';
      this.stateTimer = 0;
      this.cooldown = 1.25;
      this.blinkCooldown = 0;
    }

    takeDamage(dmg, knockDir, effects, sfx) {
      super.takeDamage(dmg, knockDir, effects, sfx);
      if (!this.dead && this.blinkCooldown <= 0) {
        this.blinkCooldown = 2.4;
        this.x += knockDir * 95;
        this.y -= 35;
        if (effects) effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 38, 0xf4dca6, 0.24);
      }
    }

    update(dt, player, level, spawnProjectile, sfx, effects) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);
      if (this.blinkCooldown > 0) this.blinkCooldown = Math.max(0, this.blinkCooldown - dt);

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2;
      const dist = Math.hypot(pcx - cx, pcy - cy);
      this.facing = pcx >= cx ? 1 : -1;

      let goalX = this.anchorX + Math.sin(this.animTime * 1.4) * 42;
      let goalY = this.anchorY + Math.cos(this.animTime * 2.1) * 20;
      if (dist < 185) goalX = cx - this.facing * 100;

      this.vx += ((goalX - this.x) * 2.5 - this.vx) * Math.min(1, dt * 6);
      this.vy += ((goalY - this.y) * 2.5 - this.vy) * Math.min(1, dt * 6);
      this.x += this.vx * dt;
      this.y += this.vy * dt;

      if (this.state === 'patrol') {
        this.cooldown -= dt;
        if (dist < 490 && this.cooldown <= 0) {
          this.state = 'windup';
          this.stateTimer = 0.58;
          if (sfx) sfx.telegraph();
          if (effects) effects.spawnTelegraphGlint(cx, cy - 26, 0x42c8ff);
        }
        if (this.rig) this.rig.play('float', 0.08);
      } else if (this.state === 'windup') {
        this.stateTimer -= dt;
        if (this.rig) this.rig.play('windupCast', 0.05);
        if (this.stateTimer <= 0) {
          const baseAng = Math.atan2(pcy - cy, pcx - cx);
          const spd = 295;
          const glowTex = this.assets && this.assets.textures ? this.assets.textures.vfx_glow : null;
          for (const offset of [-0.22, 0, 0.22]) {
            const ang = baseAng + offset;
            spawnProjectile(
              new Projectile(cx, cy, Math.cos(ang) * spd, Math.sin(ang) * spd, {
                radius: 7, color: 0x42c8ff, coreColor: 0xfff5d4, glowTex
              })
            );
          }
          if (this.rig) this.rig.play('castRelease', 0.04, true);
          if (sfx) sfx.enemyShoot();
          this.state = 'recover';
          this.stateTimer = 0.55;
          this.cooldown = 2.25;
        }
      } else {
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) this.state = 'patrol';
      }

      this.syncRig(dt);
    }
  }

  SG.Projectile = Projectile;
  SG.GroundWalker = GroundWalker;
  SG.GroundSpitter = GroundSpitter;
  SG.FlyingSwooper = FlyingSwooper;
  SG.FlyingShooter = FlyingShooter;
})(window);
