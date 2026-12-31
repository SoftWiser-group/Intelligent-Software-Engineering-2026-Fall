(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Effects {
    constructor() {
      this.container = new PIXI.Container();
      this.gfx = new PIXI.Graphics();
      this.spriteLayer = new PIXI.Container();
      this.container.addChild(this.gfx);
      this.container.addChild(this.spriteLayer);

      this.slashTex = null;
      this.hitStarTex = null;
      this.glowTex = null;

      this.particles = [];
      this.slashes = [];
      this.hitStars = [];
      this.afterimages = [];
      this.rings = [];
      this.ambientTimer = 0;

      this.hitStop = 0;
      this.shakeTime = 0;
      this.shakeIntensity = 0;
    }

    setTextures(assets) {
      if (!assets || !assets.textures) return;
      this.slashTex = assets.textures.vfx_slash;
      this.hitStarTex = assets.textures.vfx_hitstar;
      this.glowTex = assets.textures.vfx_glow;
    }

    clear() {
      this.particles.length = 0;
      for (const s of this.slashes) {
        if (s.sprite && s.sprite.parent) s.sprite.parent.removeChild(s.sprite);
      }
      this.slashes.length = 0;
      for (const h of this.hitStars) {
        if (h.sprite && h.sprite.parent) h.sprite.parent.removeChild(h.sprite);
      }
      this.hitStars.length = 0;
      this.afterimages.length = 0;
      this.rings.length = 0;
      this.hitStop = 0;
      this.shakeTime = 0;
      this.shakeIntensity = 0;
      this.gfx.clear();
    }

    addHitStop(duration) { this.hitStop = Math.max(this.hitStop, duration); }
    addShake(intensity, duration) {
      if (intensity >= this.shakeIntensity || this.shakeTime <= 0) this.shakeIntensity = intensity;
      this.shakeTime = Math.max(this.shakeTime, duration);
    }

    spawnHitStar(x, y, color = 0x7ef5ff, size = 76) {
      if (this.hitStarTex && this.hitStarTex.width > 1) {
        const sp = new PIXI.Sprite(this.hitStarTex);
        sp.anchor.set(0.5, 0.5);
        sp.position.set(x, y);
        sp.width = size;
        sp.height = size;
        sp.tint = color;
        sp.rotation = Math.random() * Math.PI;
        if (PIXI.BLEND_MODES) sp.blendMode = PIXI.BLEND_MODES.ADD;
        this.spriteLayer.addChild(sp);
        this.hitStars.push({ sprite: sp, life: 0.16, maxLife: 0.16, baseSize: size });
      }
    }

    spawnParticles(x, y, count, opts = {}) {
      const {
        color = 0x7ef5ff,
        speedMin = 40,
        speedMax = 210,
        angleMin = 0,
        angleMax = Math.PI * 2,
        lifeMin = 0.2,
        lifeMax = 0.55,
        sizeMin = 2.2,
        sizeMax = 5.4,
        gravity = 240,
        drag = 0.96,
        petal = false
      } = opts;
      for (let i = 0; i < count; i++) {
        const ang = angleMin + Math.random() * (angleMax - angleMin);
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        const life = lifeMin + Math.random() * (lifeMax - lifeMin);
        this.particles.push({
          x, y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd,
          life, maxLife: life,
          size: sizeMin + Math.random() * (sizeMax - sizeMin),
          color, gravity, drag, petal
        });
      }
    }

    spawnBiomeAmbient(dt, playerX, playerY, roomType) {
      this.ambientTimer -= dt;
      if (this.ambientTimer > 0) return;
      this.ambientTimer = 0.08;

      const x = playerX + (Math.random() - 0.5) * 1250;
      const y = playerY + (Math.random() - 0.5) * 680;

      if (roomType === 'boss') {
        this.spawnParticles(x, y + 180, 1, {
          color: Math.random() < 0.5 ? 0x7ef5ff : 0xe58cff,
          speedMin: 18, speedMax: 55, angleMin: -Math.PI * 0.7, angleMax: -Math.PI * 0.3,
          gravity: -12, lifeMin: 1.2, lifeMax: 2.2, sizeMin: 2.5, sizeMax: 4.5
        });
      } else if (playerY > 1700) {
        // Crystal Cavern floating cyan mana wisps
        this.spawnParticles(x, y + 120, 1, {
          color: Math.random() < 0.6 ? 0x7ef5ff : 0xb882ff,
          speedMin: 14, speedMax: 42, angleMin: -Math.PI * 0.65, angleMax: -Math.PI * 0.35,
          gravity: -8, lifeMin: 1.4, lifeMax: 2.4, sizeMin: 2.5, sizeMax: 4.5
        });
      } else {
        // Sunlit Sky Gardens drifting pink sakura petals & golden pollen!
        const isPetal = Math.random() < 0.6;
        this.spawnParticles(x, y - 220, 1, {
          color: isPetal ? 0xffb3d6 : 0xfff3b8,
          speedMin: 25, speedMax: 65, angleMin: 0.3, angleMax: 1.2,
          gravity: 16, drag: 0.99, lifeMin: 2.0, lifeMax: 3.4, sizeMin: 3, sizeMax: 5.5,
          petal: isPetal
        });
      }
    }

    spawnSlashArc(x, y, dir, angleDeg, radius, color = 0x7ef5ff, voidAccent = false) {
      let sprite = null;
      if (this.slashTex && this.slashTex.width > 1) {
        sprite = new PIXI.Sprite(this.slashTex);
        sprite.anchor.set(0.5, 0.5);
        sprite.width = radius * 2.25;
        sprite.height = radius * 1.08;
        sprite.position.set(x, y);
        sprite.rotation = (angleDeg * Math.PI) / 180;
        sprite.tint = voidAccent ? 0xe58cff : color;
        if (PIXI.BLEND_MODES) sprite.blendMode = PIXI.BLEND_MODES.ADD;
        this.spriteLayer.addChild(sprite);
      }
      this.slashes.push({
        x, y, dir,
        angle: (angleDeg * Math.PI) / 180,
        radius,
        life: 0.16, maxLife: 0.16,
        color, voidAccent, sprite
      });
    }

    spawnAfterimage(x, y, w, h, facing, color = 0x52d4ff) {
      this.afterimages.push({ x, y, w, h, facing, color, life: 0.18, maxLife: 0.18 });
    }

    spawnRing(x, y, maxRadius, color = 0x7ef5ff, duration = 0.32) {
      this.rings.push({ x, y, maxRadius, color, life: duration, maxLife: duration });
    }

    update(dt) {
      if (this.shakeTime > 0) {
        this.shakeTime = Math.max(0, this.shakeTime - dt);
        if (this.shakeTime === 0) this.shakeIntensity = 0;
      }
      for (let i = this.particles.length - 1; i >= 0; i--) {
        const p = this.particles[i];
        p.life -= dt;
        if (p.life <= 0) { this.particles.splice(i, 1); continue; }
        p.vx *= Math.pow(p.drag, dt * 60);
        p.vy = p.vy * Math.pow(p.drag, dt * 60) + p.gravity * dt;
        if (p.petal) p.vx += Math.sin(p.life * 5) * 24 * dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
      }
      for (let i = this.slashes.length - 1; i >= 0; i--) {
        const s = this.slashes[i];
        s.life -= dt;
        if (s.sprite) s.sprite.alpha = Math.max(0, s.life / s.maxLife);
        if (s.life <= 0) {
          if (s.sprite && s.sprite.parent) s.sprite.parent.removeChild(s.sprite);
          this.slashes.splice(i, 1);
        }
      }
      for (let i = this.hitStars.length - 1; i >= 0; i--) {
        const h = this.hitStars[i];
        h.life -= dt;
        const t = Math.max(0, h.life / h.maxLife);
        h.sprite.alpha = t;
        const sz = h.baseSize * (1.35 - t * 0.55);
        h.sprite.width = sz;
        h.sprite.height = sz;
        if (h.life <= 0) {
          if (h.sprite.parent) h.sprite.parent.removeChild(h.sprite);
          this.hitStars.splice(i, 1);
        }
      }
      for (let i = this.afterimages.length - 1; i >= 0; i--) {
        this.afterimages[i].life -= dt;
        if (this.afterimages[i].life <= 0) this.afterimages.splice(i, 1);
      }
      for (let i = this.rings.length - 1; i >= 0; i--) {
        this.rings[i].life -= dt;
        if (this.rings[i].life <= 0) this.rings.splice(i, 1);
      }
    }

    getShakeOffset() {
      if (this.shakeTime <= 0 || this.shakeIntensity <= 0) return { x: 0, y: 0 };
      const mag = this.shakeIntensity;
      return { x: (Math.random() * 2 - 1) * mag, y: (Math.random() * 2 - 1) * mag };
    }

    syncPixi(player) {
      const g = this.gfx;
      g.clear();

      for (const a of this.afterimages) {
        const alpha = (a.life / a.maxLife) * 0.48;
        const cx = a.x + a.w / 2, cy = a.y + a.h / 2;
        g.beginFill(a.color, alpha);
        g.moveTo(cx, cy - a.h * 0.45);
        g.lineTo(cx + a.w * 0.65, cy + a.h * 0.45);
        g.lineTo(cx - a.w * 0.65, cy + a.h * 0.45);
        g.closePath();
        g.endFill();
      }

      for (const r of this.rings) {
        const t = 1 - r.life / r.maxLife;
        const radius = 8 + (r.maxRadius - 8) * t;
        g.lineStyle(3.4 * (1 - t) + 1, r.color, (1 - t) * 0.9);
        g.drawCircle(r.x, r.y, radius);
      }

      if (player && player.healing) {
        const cx = player.x + player.w / 2, cy = player.y + player.h / 2;
        const progress = 1 - player.healTimer / SG.CONST.PLAYER.HEAL_DURATION;
        g.lineStyle(0);
        g.beginFill(0xfff0b8, 0.22 + 0.16 * progress);
        g.drawCircle(cx, cy, 40 - progress * 8);
        g.endFill();
        g.lineStyle(4, 0xffd25a, 0.95);
        g.arc(cx, cy, 44, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * progress);
        g.lineStyle(2, 0x7ef5ff, 0.8);
        for (let i = 0; i < 6; i++) {
          const ang = progress * 5 + (i * Math.PI) / 3;
          const rOuter = 60 * (1 - progress * 0.55);
          g.moveTo(cx + Math.cos(ang) * rOuter, cy + Math.sin(ang) * rOuter);
          g.lineTo(cx + Math.cos(ang + 0.35) * 14, cy + Math.sin(ang + 0.35) * 14);
        }
      }

      g.lineStyle(0);
      for (const p of this.particles) {
        const alpha = Math.max(0, p.life / p.maxLife);
        g.beginFill(p.color, alpha);
        if (p.petal) {
          g.drawEllipse(p.x, p.y, p.size * 1.4, p.size * 0.7);
        } else {
          g.drawCircle(p.x, p.y, p.size * (0.4 + 0.6 * alpha));
        }
        g.endFill();
      }
    }
  }

  SG.Effects = Effects;
})(window);
