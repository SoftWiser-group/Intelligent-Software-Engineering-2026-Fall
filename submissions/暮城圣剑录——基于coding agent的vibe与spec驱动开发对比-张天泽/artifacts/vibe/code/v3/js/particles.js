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
      this.particles = [];
      this.slashes = [];
      this.afterimages = [];
      this.rings = [];
      this.hitStop = 0;
      this.shakeTime = 0;
      this.shakeIntensity = 0;
    }

    setTextures(assets) {
      this.slashTex = assets && assets.textures ? assets.textures.vfx_slash : null;
    }

    clear() {
      this.particles.length = 0;
      for (const s of this.slashes) {
        if (s.sprite && s.sprite.parent) s.sprite.parent.removeChild(s.sprite);
      }
      this.slashes.length = 0;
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
        sizeMax = 5.2,
        gravity = 240,
        drag = 0.96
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
          color, gravity, drag
        });
      }
    }

    spawnSlashArc(x, y, dir, angleDeg, radius, color = 0x7ef5ff, voidAccent = false) {
      let sprite = null;
      if (this.slashTex && this.slashTex.width > 1) {
        sprite = new PIXI.Sprite(this.slashTex);
        sprite.anchor.set(0.5, 0.5);
        sprite.width = radius * 2.1;
        sprite.height = radius * 0.95;
        sprite.position.set(x, y);
        sprite.rotation = (angleDeg * Math.PI) / 180;
        sprite.tint = voidAccent ? 0xe58cff : color;
        this.spriteLayer.addChild(sprite);
      }
      this.slashes.push({
        x, y, dir,
        angle: (angleDeg * Math.PI) / 180,
        radius,
        life: 0.16,
        maxLife: 0.16,
        color,
        voidAccent,
        sprite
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
        p.x += p.vx * dt;
        p.y += p.vy * dt;
      }
      for (let i = this.slashes.length - 1; i >= 0; i--) {
        const s = this.slashes[i];
        s.life -= dt;
        if (s.sprite) {
          const a = Math.max(0, s.life / s.maxLife);
          s.sprite.alpha = a;
        }
        if (s.life <= 0) {
          if (s.sprite && s.sprite.parent) s.sprite.parent.removeChild(s.sprite);
          this.slashes.splice(i, 1);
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
        const alpha = (a.life / a.maxLife) * 0.45;
        const cx = a.x + a.w / 2;
        const cy = a.y + a.h / 2;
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
        g.lineStyle(3.2 * (1 - t) + 1, r.color, (1 - t) * 0.88);
        g.drawCircle(r.x, r.y, radius);
      }

      for (const s of this.slashes) {
        if (s.sprite) continue;
        const alpha = s.life / s.maxLife;
        g.lineStyle(6 * alpha + 2, s.color, alpha);
        g.arc(s.x, s.y, s.radius, s.angle - Math.PI * 0.38, s.angle + Math.PI * 0.38);
      }

      // Heal (+3 HP) Channeling Radiant Cocoon & Progress Ring
      if (player && player.healing) {
        const cx = player.x + player.w / 2;
        const cy = player.y + player.h / 2;
        const progress = 1 - player.healTimer / SG.CONST.PLAYER.HEAL_DURATION;

        g.lineStyle(0);
        g.beginFill(0xfff0b8, 0.2 + 0.16 * progress);
        g.drawCircle(cx, cy, 38 - progress * 8);
        g.endFill();

        g.lineStyle(4, 0xffd25a, 0.95);
        g.arc(cx, cy, 42, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * progress);

        g.lineStyle(2, 0x7ef5ff, 0.78);
        for (let i = 0; i < 6; i++) {
          const ang = progress * 5 + (i * Math.PI) / 3;
          const rOuter = 58 * (1 - progress * 0.55);
          g.moveTo(cx + Math.cos(ang) * rOuter, cy + Math.sin(ang) * rOuter);
          g.lineTo(cx + Math.cos(ang + 0.35) * 14, cy + Math.sin(ang + 0.35) * 14);
        }
      }

      g.lineStyle(0);
      for (const p of this.particles) {
        const alpha = Math.max(0, p.life / p.maxLife);
        g.beginFill(p.color, alpha);
        g.drawCircle(p.x, p.y, p.size * (0.4 + 0.6 * alpha));
        g.endFill();
      }
    }
  }

  SG.Effects = Effects;
})(window);
