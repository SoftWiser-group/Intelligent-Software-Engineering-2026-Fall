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
      this.color = opts.color || 0x7ef5ff;
      this.coreColor = opts.coreColor || 0xffffff;
      this.deflectable = opts.deflectable !== false;
      this.isVoidBlob = !!opts.isVoidBlob;
      this.dead = false;

      this.gfx = new PIXI.Graphics();
      this._draw();
      this.gfx.position.set(this.x, this.y);
    }

    _draw() {
      this.gfx.clear();
      this.gfx.beginFill(this.color, 0.92);
      this.gfx.drawCircle(0, 0, this.radius + 3);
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
      this.gfx.position.set(this.x, this.y);

      const r = this.getRect();
      for (const s of level.getSolidRects()) {
        if (SG.rectsOverlap(r, s)) { this.dead = true; return; }
      }
    }

    destroy() {
      if (this.gfx && this.gfx.parent) this.gfx.parent.removeChild(this.gfx);
    }
  }

  class BaseEnemy {
    constructor(x, y, w, h, hp, rig) {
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
      this.rig = rig;
      this.container = rig ? rig.root : new PIXI.Container();
    }

    getRect() { return { x: this.x, y: this.y, w: this.w, h: this.h }; }

    takeDamage(dmg, knockDir, effects, sfx) {
      if (this.dead) return;
      this.hp -= dmg;
      this.hurtFlash = 0.14;
      this.vx += knockDir * 145;
      if (effects) {
        effects.spawnHitStar(this.x + this.w / 2, this.y + this.h / 2, 0x7ef5ff, 70);
        effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 10, {
          color: 0x7ef5ff,
          speedMin: 60,
          speedMax: 220
        });
      }
      if (this.hp <= 0) {
        this.dead = true;
        if (sfx) sfx.enemyDie();
        if (effects) {
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 42, 0x7ef5ff, 0.26);
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 16, {
            color: 0xffcf5c,
            speedMin: 70,
            speedMax: 240
          });
        }
      } else if (sfx) {
        sfx.hit();
      }
    }

    syncRig(dt) {
      if (!this.rig) return;
      this.rig.setFacing(this.facing);
      this.rig.setTint(this.hurtFlash > 0 ? 0xffcccc : 0xffffff);
      this.rig.update(dt);
      this.rig.root.position.set(this.x + this.w / 2, this.y + this.h / 2);
    }

    destroy() {
      if (this.container && this.container.parent) this.container.parent.removeChild(this.container);
    }
  }

  // 1. Silksong-Style Ground Melee: 2-Hit Lunge Slash Combo + Jump Slam
  class GroundWalker extends BaseEnemy {
    constructor(x, y, minX, maxX, assets) {
      super(x, y, 38, 36, 52, assets ? SG.createWalkerRig(assets) : null);
      this.minX = minX;
      this.maxX = maxX;
      this.dir = -1;
      this.state = 'patrol'; // 'patrol' | 'windup' | 'combo1' | 'combo2' | 'recover'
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
      const dx = pcx - cx;
      const dy = pcy - cy;

      if (this.state === 'patrol') {
        const seesPlayer = Math.abs(dx) < 270 && Math.abs(dy) < 110;
        if (seesPlayer && Math.abs(dx) < 195) {
          this.facing = dx >= 0 ? 1 : -1;
          this.dir = this.facing;
          this.state = 'windup';
          this.stateTimer = 0.3;
          this.vx = -this.facing * 50; // Silksong step-back telegraph!
        } else {
          if (seesPlayer) this.dir = dx >= 0 ? 1 : -1;
          this.facing = this.dir;
          this.vx += (this.dir * (seesPlayer ? 155 : 88) - this.vx) * Math.min(1, dt * 10);
        }
        if (this.rig) this.rig.play('patrol', 0.08);
      } else if (this.state === 'windup') {
        this.stateTimer -= dt;
        this.vx *= 0.85;
        if (this.rig) this.rig.play('windup', 0.05);
        if (this.stateTimer <= 0) {
          this.state = 'combo1';
          this.stateTimer = 0.16;
          this.vx = this.facing * 390;
          if (dy < -45) this.vy = -340; // Leap slash if player is slightly higher!
          if (sfx) sfx.slash();
          if (effects) effects.spawnSlashArc(cx + this.facing * 24, cy, this.facing, this.facing > 0 ? 0 : 180, 44, 0xffe17d);
        }
      } else if (this.state === 'combo1') {
        this.stateTimer -= dt;
        this.attackHitbox = { x: this.facing > 0 ? this.x + this.w - 4 : this.x - 46, y: this.y - 4, w: 50, h: this.h + 8 };
        if (this.rig) this.rig.play('slash', 0.04);
        if (this.stateTimer <= 0) {
          this.state = 'combo2';
          this.stateTimer = 0.16;
          this.facing = dx >= 0 ? 1 : -1;
          this.vx = this.facing * 310;
          if (sfx) sfx.slash();
          if (effects) effects.spawnSlashArc(cx + this.facing * 24, cy, this.facing, this.facing > 0 ? 0 : 180, 44, 0x56e4ff);
        }
      } else if (this.state === 'combo2') {
        this.stateTimer -= dt;
        this.attackHitbox = { x: this.facing > 0 ? this.x + this.w - 4 : this.x - 46, y: this.y - 4, w: 50, h: this.h + 8 };
        if (this.stateTimer <= 0) {
          this.state = 'recover';
          this.stateTimer = 0.55;
          this.vx = 0;
        }
      } else {
        this.stateTimer -= dt;
        this.vx *= 0.82;
        if (this.rig) this.rig.play('patrol', 0.08);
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

  // 2. Silksong-Style Ground Ranged: 3-Orb Arcing Lob Volley + Close-Range Backhop Retreat
  class GroundSpitter extends BaseEnemy {
    constructor(x, y, minX, maxX, assets) {
      super(x, y, 36, 44, 46, assets ? SG.createSpitterRig(assets) : null);
      this.minX = minX;
      this.maxX = maxX;
      this.dir = -1;
      this.cooldown = 1.1;
      this.chargeTimer = 0;
      this.retreatMode = false;
    }

    update(dt, player, level, spawnProjectile, sfx) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2;
      const dist = Math.hypot(pcx - cx, pcy - cy);

      this.facing = pcx >= cx ? 1 : -1;

      if (this.chargeTimer > 0) {
        this.chargeTimer -= dt;
        this.vx *= 0.85;
        if (this.chargeTimer <= 0) {
          if (this.retreatMode) {
            // Quick backhop + single fast aimed needle bolt
            this.vx = -this.facing * 260;
            this.vy = -290;
            const ang = Math.atan2(pcy - (cy - 8), pcx - cx);
            spawnProjectile(
              new Projectile(cx + this.facing * 14, cy - 8, Math.cos(ang) * 350, Math.sin(ang) * 350, {
                radius: 7, color: 0xff7eb6, coreColor: 0xffffff
              })
            );
          } else {
            // 3-orb arcing lob volley (Silksong spitter spread!)
            for (const mult of [0.75, 1.0, 1.25]) {
              spawnProjectile(
                new Projectile(cx + this.facing * 12, cy - 14, this.facing * 210 * mult, -310 - 35 * mult, {
                  radius: 7, gravity: 620, color: 0x9c6bff, coreColor: 0x82f7ff
                })
              );
            }
          }
          if (sfx) sfx.enemyShoot();
          this.cooldown = 1.85;
        }
      } else {
        this.cooldown -= dt;
        if (dist < 470 && this.cooldown <= 0) {
          this.retreatMode = dist < 165;
          this.chargeTimer = this.retreatMode ? 0.35 : 0.55;
        } else {
          this.vx += (this.dir * 52 - this.vx) * Math.min(1, dt * 8);
          this.x += this.vx * dt;
          if (this.x < this.minX) { this.x = this.minX; this.dir = 1; }
          else if (this.x + this.w > this.maxX) { this.x = this.maxX - this.w; this.dir = -1; }
        }
      }

      this.x += this.vx * dt * (this.chargeTimer > 0 ? 0.2 : 0.5);
      this.x = SG.clamp(this.x, this.minX, this.maxX - this.w);
      this.vy = Math.min(SG.CONST.MAX_FALL_SPEED, this.vy + SG.CONST.GRAVITY * dt);
      this.y += this.vy * dt;
      for (const s of level.getSolidRects()) {
        if (SG.rectsOverlap(this, s) && this.vy > 0) { this.y = s.y - this.h; this.vy = 0; }
      }

      if (this.rig) this.rig.play(this.chargeTimer > 0 ? 'charge' : 'idle', 0.08);
      this.syncRig(dt);
    }
  }

  // 3. Silksong-Style Flying Melee: High Lock -> Curved Swoop Dive -> Upward Ascent Arc
  class FlyingSwooper extends BaseEnemy {
    constructor(x, y, assets) {
      super(x, y, 36, 32, 40, assets ? SG.createSwooperRig(assets) : null);
      this.anchorX = x;
      this.anchorY = y;
      this.state = 'hover';
      this.stateTimer = 0;
      this.diveDirX = 1;
      this.diveVy = 0;
    }

    update(dt, player) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2;
      const dist = Math.hypot(pcx - cx, pcy - cy);

      if (this.state === 'hover') {
        const targetX = this.anchorX + Math.sin(this.animTime * 1.9) * 75;
        const targetY = this.anchorY + Math.cos(this.animTime * 2.6) * 22;
        this.vx = (targetX - this.x) * 3.5;
        this.vy = (targetY - this.y) * 3.5;
        this.facing = pcx >= cx ? 1 : -1;
        if (dist < 350) {
          this.state = 'telegraph';
          this.stateTimer = 0.36;
          this.vx = -this.facing * 45;
          this.vy = -70; // Silksong upward recoil before swoop!
        }
      } else if (this.state === 'telegraph') {
        this.stateTimer -= dt;
        this.facing = pcx >= cx ? 1 : -1;
        if (this.stateTimer <= 0) {
          this.diveDirX = this.facing;
          const ang = Math.atan2(pcy - cy, pcx - cx);
          this.vx = Math.cos(ang) * 390;
          this.vy = Math.sin(ang) * 390;
          this.state = 'swoop';
          this.stateTimer = 0.68;
        }
      } else if (this.state === 'swoop') {
        this.stateTimer -= dt;
        // Curved swoop: gently curves upward in second half like Silksong aerial flyers!
        this.vy -= 520 * dt;
        if (this.stateTimer <= 0) {
          this.state = 'recover';
          this.stateTimer = 0.85;
        }
      } else {
        this.stateTimer -= dt;
        this.vx = (this.anchorX - this.x) * 2.5;
        this.vy = (this.anchorY - this.y) * 2.5;
        if (this.stateTimer <= 0) this.state = 'hover';
      }

      this.x += this.vx * dt;
      this.y += this.vy * dt;

      if (this.rig) {
        const anim = this.state === 'telegraph' ? 'telegraph' : this.state === 'swoop' ? 'swoop' : 'hover';
        this.rig.play(anim, 0.06);
      }
      this.syncRig(dt);
    }
  }

  // 4. Silksong-Style Flying Ranged: 3-Shot Arcane Fan Volley + Reactive Blink Dodge
  class FlyingShooter extends BaseEnemy {
    constructor(x, y, assets) {
      super(x, y, 36, 38, 44, assets ? SG.createShooterRig(assets) : null);
      this.anchorX = x;
      this.anchorY = y;
      this.cooldown = 1.25;
      this.chargeTimer = 0;
      this.blinkCooldown = 0;
    }

    takeDamage(dmg, knockDir, effects, sfx) {
      super.takeDamage(dmg, knockDir, effects, sfx);
      // Silksong caster reactive sideways blink when struck!
      if (!this.dead && this.blinkCooldown <= 0) {
        this.blinkCooldown = 2.4;
        this.x += knockDir * 95;
        this.y -= 35;
        if (effects) effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 34, 0xff94f0, 0.22);
      }
    }

    update(dt, player, level, spawnProjectile, sfx) {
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

      if (this.chargeTimer > 0) {
        this.chargeTimer -= dt;
        if (this.chargeTimer <= 0) {
          const baseAng = Math.atan2(pcy - cy, pcx - cx);
          const spd = 290;
          // 3-shot arcane fan spread!
          for (const offset of [-0.22, 0, 0.22]) {
            const ang = baseAng + offset;
            spawnProjectile(
              new Projectile(cx, cy, Math.cos(ang) * spd, Math.sin(ang) * spd, {
                radius: 6, color: 0xe65cff, coreColor: 0xffffff
              })
            );
          }
          if (sfx) sfx.enemyShoot();
          this.cooldown = 2.25;
        }
      } else {
        this.cooldown -= dt;
        if (dist < 490 && this.cooldown <= 0) this.chargeTimer = 0.55;
      }

      if (this.rig) this.rig.play(this.chargeTimer > 0 ? 'cast' : 'float', 0.08);
      this.syncRig(dt);
    }
  }

  SG.Projectile = Projectile;
  SG.GroundWalker = GroundWalker;
  SG.GroundSpitter = GroundSpitter;
  SG.FlyingSwooper = FlyingSwooper;
  SG.FlyingShooter = FlyingShooter;
})(window);
