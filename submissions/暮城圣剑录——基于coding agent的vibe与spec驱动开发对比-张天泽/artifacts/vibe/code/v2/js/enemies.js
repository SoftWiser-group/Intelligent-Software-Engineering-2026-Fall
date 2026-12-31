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
      this.color = opts.color || 0xd88aff;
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
      this.gfx.beginFill(this.color, 0.9);
      this.gfx.drawCircle(0, 0, this.radius + 2);
      this.gfx.endFill();
      this.gfx.beginFill(this.coreColor, 1);
      this.gfx.drawCircle(0, 0, Math.max(2.5, this.radius * 0.55));
      this.gfx.endFill();
    }

    getRect() {
      return {
        x: this.x - this.radius,
        y: this.y - this.radius,
        w: this.radius * 2,
        h: this.radius * 2
      };
    }

    update(dt, level) {
      this.life -= dt;
      if (this.life <= 0) {
        this.dead = true;
        return;
      }
      this.vy += this.gravity * dt;
      this.x += this.vx * dt;
      this.y += this.vy * dt;
      this.gfx.position.set(this.x, this.y);

      const r = this.getRect();
      for (const s of level.getSolidRects()) {
        if (SG.rectsOverlap(r, s)) {
          this.dead = true;
          return;
        }
      }
    }

    destroy() {
      if (this.gfx && this.gfx.parent) {
        this.gfx.parent.removeChild(this.gfx);
      }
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
      this.rig = rig;
      this.container = rig ? rig.root : new PIXI.Container();
    }

    getRect() {
      return { x: this.x, y: this.y, w: this.w, h: this.h };
    }

    takeDamage(dmg, knockDir, effects, sfx) {
      if (this.dead) return;
      this.hp -= dmg;
      this.hurtFlash = 0.14;
      this.vx += knockDir * 150;
      if (effects) {
        effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 8, {
          color: 0xdf9cff,
          speedMin: 60,
          speedMax: 210
        });
      }
      if (this.hp <= 0) {
        this.dead = true;
        if (sfx) sfx.enemyDie();
        if (effects) {
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 38, 0xb54cff, 0.25);
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 16, {
            color: 0xc972ff,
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
      this.rig.setTint(this.hurtFlash > 0 ? 0xffccff : 0xffffff);
      this.rig.update(dt);
      this.rig.root.position.set(this.x + this.w / 2, this.y + this.h / 2);
    }

    destroy() {
      if (this.container && this.container.parent) {
        this.container.parent.removeChild(this.container);
      }
    }
  }

  class GroundWalker extends BaseEnemy {
    constructor(x, y, minX, maxX, assets) {
      super(x, y, 36, 34, 48, assets ? SG.createWalkerRig(assets) : null);
      this.minX = minX;
      this.maxX = maxX;
      this.patrolSpeed = 88;
      this.chargeSpeed = 195;
      this.dir = -1;
    }

    update(dt, player, level) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2;

      const seesPlayer = Math.abs(pcx - cx) < 250 && Math.abs(pcy - cy) < 85;
      if (seesPlayer) this.dir = pcx >= cx ? 1 : -1;

      const targetVx = this.dir * (seesPlayer ? this.chargeSpeed : this.patrolSpeed);
      this.vx += (targetVx - this.vx) * Math.min(1, dt * 10);
      this.facing = this.dir;

      this.x += this.vx * dt;
      if (this.x < this.minX) {
        this.x = this.minX;
        this.dir = 1;
        this.vx = 0;
      } else if (this.x + this.w > this.maxX) {
        this.x = this.maxX - this.w;
        this.dir = -1;
        this.vx = 0;
      }

      this.vy = Math.min(SG.CONST.MAX_FALL_SPEED, this.vy + SG.CONST.GRAVITY * dt);
      this.y += this.vy * dt;
      for (const s of level.getSolidRects()) {
        if (SG.rectsOverlap(this, s) && this.vy > 0) {
          this.y = s.y - this.h;
          this.vy = 0;
        }
      }

      if (this.rig) this.rig.play(seesPlayer ? 'charge' : 'patrol', 0.08);
      this.syncRig(dt);
    }
  }

  class GroundSpitter extends BaseEnemy {
    constructor(x, y, minX, maxX, assets) {
      super(x, y, 34, 42, 42, assets ? SG.createSpitterRig(assets) : null);
      this.minX = minX;
      this.maxX = maxX;
      this.dir = -1;
      this.cooldown = 1.1;
      this.chargeTimer = 0;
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
          const ang = Math.atan2(pcy - (cy - 6), pcx - cx);
          const spd = 285;
          spawnProjectile(
            new Projectile(cx + this.facing * 14, cy - 6, Math.cos(ang) * spd, Math.sin(ang) * spd, {
              radius: 7,
              color: 0xa84cff,
              coreColor: 0xf5dcff
            })
          );
          if (sfx) sfx.enemyShoot();
          this.cooldown = 1.9;
        }
      } else {
        this.cooldown -= dt;
        if (dist < 460 && this.cooldown <= 0) {
          this.chargeTimer = 0.55;
        } else {
          this.vx += (this.dir * 48 - this.vx) * Math.min(1, dt * 8);
          this.x += this.vx * dt;
          if (this.x < this.minX) {
            this.x = this.minX;
            this.dir = 1;
          } else if (this.x + this.w > this.maxX) {
            this.x = this.maxX - this.w;
            this.dir = -1;
          }
        }
      }

      this.vy = Math.min(SG.CONST.MAX_FALL_SPEED, this.vy + SG.CONST.GRAVITY * dt);
      this.y += this.vy * dt;
      for (const s of level.getSolidRects()) {
        if (SG.rectsOverlap(this, s) && this.vy > 0) {
          this.y = s.y - this.h;
          this.vy = 0;
        }
      }

      if (this.rig) this.rig.play(this.chargeTimer > 0 ? 'charge' : 'idle', 0.08);
      this.syncRig(dt);
    }
  }

  class FlyingSwooper extends BaseEnemy {
    constructor(x, y, assets) {
      super(x, y, 34, 30, 36, assets ? SG.createSwooperRig(assets) : null);
      this.anchorX = x;
      this.anchorY = y;
      this.state = 'hover';
      this.stateTimer = 0;
      this.swoopVx = 0;
      this.swoopVy = 0;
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
        const targetX = this.anchorX + Math.sin(this.animTime * 1.8) * 65;
        const targetY = this.anchorY + Math.cos(this.animTime * 2.5) * 20;
        this.vx = (targetX - this.x) * 3.5;
        this.vy = (targetY - this.y) * 3.5;
        this.facing = pcx >= cx ? 1 : -1;
        if (dist < 320) {
          this.state = 'telegraph';
          this.stateTimer = 0.38;
          this.vx = 0;
          this.vy = 0;
        }
      } else if (this.state === 'telegraph') {
        this.stateTimer -= dt;
        this.facing = pcx >= cx ? 1 : -1;
        if (this.stateTimer <= 0) {
          const ang = Math.atan2(pcy - cy, pcx - cx);
          this.swoopVx = Math.cos(ang) * 335;
          this.swoopVy = Math.sin(ang) * 335;
          this.state = 'swoop';
          this.stateTimer = 0.62;
        }
      } else if (this.state === 'swoop') {
        this.stateTimer -= dt;
        this.vx = this.swoopVx;
        this.vy = this.swoopVy;
        if (this.stateTimer <= 0) {
          this.state = 'recover';
          this.stateTimer = 0.9;
        }
      } else {
        this.stateTimer -= dt;
        this.vx = (this.anchorX - this.x) * 2.4;
        this.vy = (this.anchorY - this.y) * 2.4;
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

  class FlyingShooter extends BaseEnemy {
    constructor(x, y, assets) {
      super(x, y, 34, 38, 42, assets ? SG.createShooterRig(assets) : null);
      this.anchorX = x;
      this.anchorY = y;
      this.cooldown = 1.25;
      this.chargeTimer = 0;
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

      let goalX = this.anchorX + Math.sin(this.animTime * 1.4) * 35;
      let goalY = this.anchorY + Math.cos(this.animTime * 2.1) * 18;
      if (dist < 170) goalX = cx - this.facing * 90;

      this.vx += ((goalX - this.x) * 2.5 - this.vx) * Math.min(1, dt * 6);
      this.vy += ((goalY - this.y) * 2.5 - this.vy) * Math.min(1, dt * 6);
      this.x += this.vx * dt;
      this.y += this.vy * dt;

      if (this.chargeTimer > 0) {
        this.chargeTimer -= dt;
        if (this.chargeTimer <= 0) {
          const baseAng = Math.atan2(pcy - cy, pcx - cx);
          const spd = 275;
          for (const offset of [-0.12, 0.12]) {
            const ang = baseAng + offset;
            spawnProjectile(
              new Projectile(cx, cy, Math.cos(ang) * spd, Math.sin(ang) * spd, {
                radius: 6,
                color: 0xc45cff,
                coreColor: 0xffe7ff
              })
            );
          }
          if (sfx) sfx.enemyShoot();
          this.cooldown = 2.2;
        }
      } else {
        this.cooldown -= dt;
        if (dist < 470 && this.cooldown <= 0) {
          this.chargeTimer = 0.55;
        }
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
