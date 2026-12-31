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
      this.color = opts.color || '#d88aff';
      this.coreColor = opts.coreColor || '#ffffff';
      this.deflectable = opts.deflectable !== false;
      this.dead = false;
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

      const r = this.getRect();
      for (const s of level.getSolidRects()) {
        if (SG.rectsOverlap(r, s)) {
          this.dead = true;
          return;
        }
      }
    }

    render(ctx, camX, camY) {
      const sx = this.x - camX;
      const sy = this.y - camY;
      ctx.save();
      ctx.fillStyle = this.color;
      ctx.beginPath();
      ctx.arc(sx, sy, this.radius + 2, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = this.coreColor;
      ctx.beginPath();
      ctx.arc(sx, sy, Math.max(2.5, this.radius * 0.55), 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }

  class BaseEnemy {
    constructor(x, y, w, h, hp) {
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
          color: '#df9cff',
          speedMin: 60,
          speedMax: 210
        });
      }
      if (this.hp <= 0) {
        this.dead = true;
        if (sfx) sfx.enemyDie();
        if (effects) {
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 38, '#b54cff', 0.25);
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 16, {
            color: '#c972ff',
            speedMin: 70,
            speedMax: 240
          });
        }
      } else if (sfx) {
        sfx.hit();
      }
    }
  }

  // 1. Ground Melee: 巡影甲虫 (GroundWalker)
  class GroundWalker extends BaseEnemy {
    constructor(x, y, minX, maxX) {
      super(x, y, 36, 34, 48);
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
      if (seesPlayer) {
        this.dir = pcx >= cx ? 1 : -1;
      }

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
        if (SG.rectsOverlap(this, s)) {
          if (this.vy > 0) {
            this.y = s.y - this.h;
            this.vy = 0;
          }
        }
      }
    }

    render(ctx, camX, camY) {
      const sx = this.x - camX;
      const sy = this.y - camY;
      ctx.save();
      ctx.translate(sx + this.w / 2, sy + this.h / 2);
      if (this.hurtFlash > 0) ctx.filter = 'brightness(2.3)';
      ctx.scale(this.facing, 1);

      // Carapace shell
      ctx.fillStyle = '#1b1426';
      ctx.strokeStyle = '#9b59d6';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(0, 4, 17, Math.PI, 0);
      ctx.lineTo(17, 15);
      ctx.lineTo(-17, 15);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Forward horns
      ctx.fillStyle = '#ddd0e8';
      ctx.beginPath();
      ctx.moveTo(11, -2);
      ctx.lineTo(22, -7);
      ctx.lineTo(14, 5);
      ctx.closePath();
      ctx.fill();

      // Glowing eye
      ctx.fillStyle = '#e08aff';
      ctx.beginPath();
      ctx.arc(8, 2, 3, 0, Math.PI * 2);
      ctx.fill();

      // Scuttling legs
      const step = Math.sin(this.animTime * 15) * 3;
      ctx.strokeStyle = '#c5b4d9';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(-9, 14);
      ctx.lineTo(-11 + step, 18);
      ctx.moveTo(0, 14);
      ctx.lineTo(0 - step, 18);
      ctx.moveTo(9, 14);
      ctx.lineTo(11 + step, 18);
      ctx.stroke();

      ctx.restore();
    }
  }

  // 2. Ground Ranged: 虚空喷吐者 (GroundSpitter)
  class GroundSpitter extends BaseEnemy {
    constructor(x, y, minX, maxX) {
      super(x, y, 34, 42, 42);
      this.minX = minX;
      this.maxX = maxX;
      this.dir = -1;
      this.cooldown = 1.1;
      this.chargeTimer = 0;
    }

    update(dt, player, level, projectiles, sfx) {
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
          projectiles.push(
            new Projectile(cx + this.facing * 14, cy - 6, Math.cos(ang) * spd, Math.sin(ang) * spd, {
              radius: 7,
              color: '#a84cff',
              coreColor: '#f5dcff'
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
          // Slow patrol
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
        if (SG.rectsOverlap(this, s)) {
          if (this.vy > 0) {
            this.y = s.y - this.h;
            this.vy = 0;
          }
        }
      }
    }

    render(ctx, camX, camY) {
      const sx = this.x - camX;
      const sy = this.y - camY;
      ctx.save();
      ctx.translate(sx + this.w / 2, sy + this.h / 2);
      if (this.hurtFlash > 0) ctx.filter = 'brightness(2.3)';
      ctx.scale(this.facing, 1);

      // Tall void bulb body
      ctx.fillStyle = '#20132e';
      ctx.strokeStyle = '#9f52e0';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.ellipse(0, 4, 14, 18, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Glowing crown sac (pulses brightly when charging shot)
      const charging = this.chargeTimer > 0;
      ctx.fillStyle = charging ? '#f3b8ff' : '#9c40e8';
      ctx.beginPath();
      ctx.arc(4, -10, charging ? 8 + Math.sin(this.animTime * 35) * 2 : 6, 0, Math.PI * 2);
      ctx.fill();

      // Eye
      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.arc(8, 1, 2.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.restore();
    }
  }

  // 3. Flying Melee: 暗翼飞虫 (FlyingSwooper)
  class FlyingSwooper extends BaseEnemy {
    constructor(x, y) {
      super(x, y, 34, 30, 36);
      this.anchorX = x;
      this.anchorY = y;
      this.state = 'hover'; // 'hover' | 'telegraph' | 'swoop' | 'recover'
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
        this.vx *= 0.8;
        this.vy *= 0.8;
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
      } else if (this.state === 'recover') {
        this.stateTimer -= dt;
        this.vx = (this.anchorX - this.x) * 2.4;
        this.vy = (this.anchorY - this.y) * 2.4;
        if (this.stateTimer <= 0) {
          this.state = 'hover';
        }
      }

      this.x += this.vx * dt;
      this.y += this.vy * dt;
    }

    render(ctx, camX, camY) {
      const sx = this.x - camX;
      const sy = this.y - camY;
      ctx.save();
      ctx.translate(sx + this.w / 2, sy + this.h / 2);
      if (this.hurtFlash > 0) ctx.filter = 'brightness(2.3)';
      ctx.scale(this.facing, 1);

      const flap = Math.sin(this.animTime * (this.state === 'swoop' ? 32 : 18)) * 9;

      // Wings
      ctx.fillStyle = this.state === 'telegraph' ? '#e399ff' : '#532d7a';
      ctx.beginPath();
      ctx.moveTo(-2, -2);
      ctx.quadraticCurveTo(-18, -18 + flap, -22, 0 + flap * 0.5);
      ctx.closePath();
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(2, -2);
      ctx.quadraticCurveTo(-12, -20 - flap, -16, -2 - flap * 0.4);
      ctx.closePath();
      ctx.fill();

      // Body
      ctx.fillStyle = '#181024';
      ctx.strokeStyle = '#c580ff';
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.ellipse(0, 2, 13, 10, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Sharp beak/eye
      ctx.fillStyle = this.state === 'telegraph' ? '#ffffff' : '#f272ff';
      ctx.beginPath();
      ctx.arc(6, 0, 3, 0, Math.PI * 2);
      ctx.fill();

      ctx.restore();
    }
  }

  // 4. Flying Ranged: 深渊灯灵 (FlyingShooter)
  class FlyingShooter extends BaseEnemy {
    constructor(x, y) {
      super(x, y, 34, 38, 42);
      this.anchorX = x;
      this.anchorY = y;
      this.cooldown = 1.25;
      this.chargeTimer = 0;
    }

    update(dt, player, level, projectiles, sfx) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2;
      const dist = Math.hypot(pcx - cx, pcy - cy);

      this.facing = pcx >= cx ? 1 : -1;

      // Float while keeping medium spacing
      let goalX = this.anchorX + Math.sin(this.animTime * 1.4) * 35;
      let goalY = this.anchorY + Math.cos(this.animTime * 2.1) * 18;
      if (dist < 170) {
        goalX = cx - this.facing * 90;
      }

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
            projectiles.push(
              new Projectile(cx, cy, Math.cos(ang) * spd, Math.sin(ang) * spd, {
                radius: 6,
                color: '#c45cff',
                coreColor: '#ffe7ff'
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
    }

    render(ctx, camX, camY) {
      const sx = this.x - camX;
      const sy = this.y - camY;
      ctx.save();
      ctx.translate(sx + this.w / 2, sy + this.h / 2);
      if (this.hurtFlash > 0) ctx.filter = 'brightness(2.3)';

      // Floating lantern robe
      ctx.fillStyle = '#1b1128';
      ctx.strokeStyle = '#a464e3';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(0, -18);
      ctx.lineTo(14, 10);
      ctx.lineTo(4, 17);
      ctx.lineTo(-4, 17);
      ctx.lineTo(-14, 10);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Glowing core
      const charging = this.chargeTimer > 0;
      ctx.fillStyle = charging ? '#ffffff' : '#d27bff';
      ctx.beginPath();
      ctx.arc(0, -2, charging ? 7 : 5, 0, Math.PI * 2);
      ctx.fill();

      ctx.restore();
    }
  }

  SG.Projectile = Projectile;
  SG.GroundWalker = GroundWalker;
  SG.GroundSpitter = GroundSpitter;
  SG.FlyingSwooper = FlyingSwooper;
  SG.FlyingShooter = FlyingShooter;
})(window);
