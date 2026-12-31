(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Effects {
    constructor() {
      this.particles = [];
      this.slashes = [];
      this.afterimages = [];
      this.rings = [];
      this.hitStop = 0;
      this.shakeTime = 0;
      this.shakeIntensity = 0;
    }

    clear() {
      this.particles.length = 0;
      this.slashes.length = 0;
      this.afterimages.length = 0;
      this.rings.length = 0;
      this.hitStop = 0;
      this.shakeTime = 0;
      this.shakeIntensity = 0;
    }

    addHitStop(duration) {
      this.hitStop = Math.max(this.hitStop, duration);
    }

    addShake(intensity, duration) {
      if (intensity >= this.shakeIntensity || this.shakeTime <= 0) {
        this.shakeIntensity = intensity;
      }
      this.shakeTime = Math.max(this.shakeTime, duration);
    }

    spawnParticles(x, y, count, opts = {}) {
      const {
        color = '#f4ede2',
        speedMin = 40,
        speedMax = 210,
        angleMin = 0,
        angleMax = Math.PI * 2,
        lifeMin = 0.2,
        lifeMax = 0.55,
        sizeMin = 2,
        sizeMax = 5,
        gravity = 240,
        drag = 0.96
      } = opts;

      for (let i = 0; i < count; i++) {
        const ang = angleMin + Math.random() * (angleMax - angleMin);
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        const life = lifeMin + Math.random() * (lifeMax - lifeMin);
        this.particles.push({
          x,
          y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd,
          life,
          maxLife: life,
          size: sizeMin + Math.random() * (sizeMax - sizeMin),
          color,
          gravity,
          drag
        });
      }
    }

    spawnSlashArc(x, y, dir, angleDeg, radius, color = '#f6f2eb', voidAccent = false) {
      this.slashes.push({
        x,
        y,
        dir,
        angle: (angleDeg * Math.PI) / 180,
        radius,
        life: 0.14,
        maxLife: 0.14,
        color,
        voidAccent
      });
    }

    spawnAfterimage(x, y, w, h, facing, color = 'rgba(209, 52, 72, 0.55)', isGlide = false) {
      this.afterimages.push({
        x,
        y,
        w,
        h,
        facing,
        color,
        isGlide,
        life: 0.18,
        maxLife: 0.18
      });
    }

    spawnRing(x, y, maxRadius, color = '#df9cff', duration = 0.32) {
      this.rings.push({
        x,
        y,
        maxRadius,
        color,
        life: duration,
        maxLife: duration
      });
    }

    update(dt) {
      if (this.shakeTime > 0) {
        this.shakeTime = Math.max(0, this.shakeTime - dt);
        if (this.shakeTime === 0) this.shakeIntensity = 0;
      }

      for (let i = this.particles.length - 1; i >= 0; i--) {
        const p = this.particles[i];
        p.life -= dt;
        if (p.life <= 0) {
          this.particles.splice(i, 1);
          continue;
        }
        p.vx *= Math.pow(p.drag, dt * 60);
        p.vy = p.vy * Math.pow(p.drag, dt * 60) + p.gravity * dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
      }

      for (let i = this.slashes.length - 1; i >= 0; i--) {
        this.slashes[i].life -= dt;
        if (this.slashes[i].life <= 0) this.slashes.splice(i, 1);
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
      return {
        x: (Math.random() * 2 - 1) * mag,
        y: (Math.random() * 2 - 1) * mag
      };
    }

    render(ctx, camX, camY) {
      // Afterimages
      for (const a of this.afterimages) {
        const alpha = a.life / a.maxLife;
        ctx.save();
        ctx.globalAlpha = alpha * 0.65;
        ctx.fillStyle = a.color;
        ctx.translate(a.x - camX + a.w / 2, a.y - camY + a.h / 2);
        ctx.beginPath();
        ctx.moveTo(0, -a.h * 0.45);
        ctx.lineTo(a.w * 0.65, a.h * 0.45);
        ctx.lineTo(-a.w * 0.65, a.h * 0.45);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      }

      // Shockwave rings
      for (const r of this.rings) {
        const t = 1 - r.life / r.maxLife;
        const radius = 8 + (r.maxRadius - 8) * t;
        ctx.save();
        ctx.globalAlpha = (1 - t) * 0.85;
        ctx.strokeStyle = r.color;
        ctx.lineWidth = 3 * (1 - t) + 1;
        ctx.beginPath();
        ctx.arc(r.x - camX, r.y - camY, radius, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      // Crescent slash arcs
      for (const s of this.slashes) {
        const alpha = s.life / s.maxLife;
        ctx.save();
        ctx.translate(s.x - camX, s.y - camY);
        ctx.rotate(s.angle);
        ctx.globalAlpha = alpha;
        ctx.strokeStyle = s.color;
        ctx.lineWidth = 6 * alpha + 2;
        ctx.beginPath();
        ctx.arc(0, 0, s.radius, -Math.PI * 0.38, Math.PI * 0.38);
        ctx.stroke();

        if (s.voidAccent) {
          ctx.strokeStyle = '#b54cff';
          ctx.lineWidth = 3 * alpha;
          ctx.beginPath();
          ctx.arc(0, 0, s.radius * 0.82, -Math.PI * 0.33, Math.PI * 0.33);
          ctx.stroke();
        }
        ctx.restore();
      }

      // Particles
      for (const p of this.particles) {
        const alpha = Math.max(0, p.life / p.maxLife);
        ctx.save();
        ctx.globalAlpha = alpha;
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x - camX, p.y - camY, p.size * (0.4 + 0.6 * alpha), 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    }
  }

  SG.Effects = Effects;
})(window);
