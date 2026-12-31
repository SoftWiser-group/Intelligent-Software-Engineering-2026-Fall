(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Effects {
    constructor() {
      this.container = new PIXI.Container();
      this.gfx = new PIXI.Graphics();
      this.spriteLayer = new PIXI.Container();
      this.container.addChild(this.gfx);
      this.container.addChild(this.spriteLayer);

      this.tex = {};
      this.particles = [];
      this.sparks = [];
      this.smokes = [];
      this.slashes = [];
      this.flares = [];
      this.glints = [];
      this.afterimages = [];
      this.rings = [];
      this.ambientTimer = 0;

      this.hitStop = 0;
      this.shakeTime = 0;
      this.shakeIntensity = 0;
    }

    setTextures(assets) {
      if (!assets || !assets.textures) return;
      this.tex = assets.textures;
    }

    _detachList(list) {
      for (const item of list) {
        if (item.sprite && item.sprite.parent) item.sprite.parent.removeChild(item.sprite);
      }
      list.length = 0;
    }

    clear() {
      this.particles.length = 0;
      this._detachList(this.sparks);
      this._detachList(this.smokes);
      this._detachList(this.slashes);
      this._detachList(this.flares);
      this._detachList(this.glints);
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

    _makeSprite(texKey, additive = true) {
      const t = this.tex[texKey];
      if (!t || t.width <= 1) return null;
      const sp = new PIXI.Sprite(t);
      sp.anchor.set(0.5, 0.5);
      if (additive && PIXI.BLEND_MODES) sp.blendMode = PIXI.BLEND_MODES.ADD;
      this.spriteLayer.addChild(sp);
      return sp;
    }

    // Physics-driven velocity-stretched sparks that bounce off solid floors & walls!
    spawnSparks(x, y, count, opts = {}) {
      const {
        color = 0x7ef5ff,
        speedMin = 150,
        speedMax = 440,
        angleMin = 0,
        angleMax = Math.PI * 2,
        lifeMin = 0.24,
        lifeMax = 0.58,
        gravity = 760
      } = opts;
      for (let i = 0; i < count; i++) {
        const ang = angleMin + Math.random() * (angleMax - angleMin);
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        const life = lifeMin + Math.random() * (lifeMax - lifeMin);
        const sp = this._makeSprite('vfx_spark', true);
        if (sp) {
          sp.tint = color;
          sp.position.set(x, y);
        }
        this.sparks.push({
          x, y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd,
          life, maxLife: life,
          gravity,
          sprite: sp
        });
      }
    }

    // Soft volumetric dust/smoke puffs on landings, dashes, heavy monster slams
    spawnSmoke(x, y, count, opts = {}) {
      const {
        color = 0xcfdff5,
        speedMin = 25,
        speedMax = 95,
        lifeMin = 0.32,
        lifeMax = 0.68,
        size = 44
      } = opts;
      for (let i = 0; i < count; i++) {
        const ang = -Math.PI + Math.random() * Math.PI;
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        const life = lifeMin + Math.random() * (lifeMax - lifeMin);
        const sp = this._makeSprite('vfx_smoke', false);
        if (sp) {
          sp.tint = color;
          sp.width = size;
          sp.height = size;
          sp.position.set(x, y);
        }
        this.smokes.push({
          x, y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd * 0.5 - 12,
          life, maxLife: life,
          size,
          sprite: sp
        });
      }
    }

    // Anamorphic impact lens flare + bloom flash
    spawnHitFlare(x, y, color = 0x7ef5ff, size = 128) {
      const sp = this._makeSprite('vfx_hit_flare', true);
      if (sp) {
        sp.tint = color;
        sp.width = size;
        sp.height = size;
        sp.rotation = (Math.random() - 0.5) * 0.5;
        sp.position.set(x, y);
      }
      this.flares.push({ x, y, life: 0.16, maxLife: 0.16, baseSize: size, sprite: sp });
    }

    // Crisp danger telegraph glint at monster's raised weapon/claw tip during wind-up!
    spawnTelegraphGlint(x, y, color = 0xff62a8) {
      const rune = this._makeSprite('vfx_rune_circle', true);
      if (rune) {
        rune.tint = color;
        rune.width = 58;
        rune.height = 58;
        rune.position.set(x, y);
      }
      const flare = this._makeSprite('vfx_hit_flare', true);
      if (flare) {
        flare.tint = 0xffffff;
        flare.width = 88;
        flare.height = 88;
        flare.position.set(x, y);
      }
      this.glints.push({ x, y, life: 0.34, maxLife: 0.34, rune, flare });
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

    spawnBiomeAmbient(dt, playerX, playerY, roomType) {
      this.ambientTimer -= dt;
      if (this.ambientTimer > 0) return;
      this.ambientTimer = 0.075;

      const x = playerX + (Math.random() - 0.5) * 1260;
      const y = playerY + (Math.random() - 0.5) * 680;
      const color =
        roomType === 'boss'
          ? (Math.random() < 0.5 ? 0x7ef5ff : 0xe58cff)
          : playerY > 1700
            ? (Math.random() < 0.6 ? 0x7ef5ff : 0xb882ff)
            : (Math.random() < 0.55 ? 0xa8ffdd : 0xffe69c);

      this.spawnParticles(x, y + 140, 1, {
        color,
        speedMin: 16, speedMax: 48,
        angleMin: -Math.PI * 0.75, angleMax: -Math.PI * 0.25,
        gravity: -12, lifeMin: 1.4, lifeMax: 2.6, sizeMin: 2.4, sizeMax: 4.8
      });
    }

    spawnSlashArc(x, y, dir, angleDeg, radius, color = 0x7ef5ff, voidAccent = false) {
      const sp = this._makeSprite('vfx_slash_arc', true);
      if (sp) {
        sp.width = radius * 2.45;
        sp.height = radius * 1.15;
        sp.position.set(x, y);
        sp.rotation = (angleDeg * Math.PI) / 180;
        sp.tint = voidAccent ? 0xe58cff : color;
      }
      this.slashes.push({
        x, y, dir,
        angle: (angleDeg * Math.PI) / 180,
        radius,
        life: 0.16, maxLife: 0.16,
        color, voidAccent, sprite: sp
      });
    }

    spawnAfterimage(x, y, w, h, facing, color = 0x56e4ff) {
      this.afterimages.push({ x, y, w, h, facing, color, life: 0.18, maxLife: 0.18 });
    }

    spawnRing(x, y, maxRadius, color = 0x7ef5ff, duration = 0.32) {
      this.rings.push({ x, y, maxRadius, color, life: duration, maxLife: duration });
    }

    update(dt, level = null) {
      if (this.shakeTime > 0) {
        this.shakeTime = Math.max(0, this.shakeTime - dt);
        if (this.shakeTime === 0) this.shakeIntensity = 0;
      }

      // Physics sparks with solid-surface collision bounce!
      const solids = level ? level.getSolidRects() : null;
      for (let i = this.sparks.length - 1; i >= 0; i--) {
        const s = this.sparks[i];
        s.life -= dt;
        if (s.life <= 0) {
          if (s.sprite && s.sprite.parent) s.sprite.parent.removeChild(s.sprite);
          this.sparks.splice(i, 1);
          continue;
        }
        s.vy += s.gravity * dt;
        const nx = s.x + s.vx * dt;
        const ny = s.y + s.vy * dt;

        if (solids) {
          let bounced = false;
          for (const box of solids) {
            if (nx >= box.x && nx <= box.x + box.w && ny >= box.y && ny <= box.y + box.h) {
              // Reflect primarily vertical velocity if hitting top/bottom
              if (s.y <= box.y || s.y >= box.y + box.h) {
                s.vy = -s.vy * 0.45;
                s.vx *= 0.78;
              } else {
                s.vx = -s.vx * 0.45;
              }
              bounced = true;
              break;
            }
          }
          if (!bounced) { s.x = nx; s.y = ny; }
        } else {
          s.x = nx; s.y = ny;
        }

        if (s.sprite) {
          const alpha = Math.max(0, s.life / s.maxLife);
          const spd = Math.hypot(s.vx, s.vy);
          s.sprite.position.set(s.x, s.y);
          s.sprite.rotation = Math.atan2(s.vy, s.vx);
          s.sprite.width = SG.clamp(spd * 0.085, 14, 46);
          s.sprite.height = 7;
          s.sprite.alpha = alpha;
        }
      }

      for (let i = this.smokes.length - 1; i >= 0; i--) {
        const m = this.smokes[i];
        m.life -= dt;
        if (m.life <= 0) {
          if (m.sprite && m.sprite.parent) m.sprite.parent.removeChild(m.sprite);
          this.smokes.splice(i, 1);
          continue;
        }
        m.vx *= Math.pow(0.92, dt * 60);
        m.x += m.vx * dt;
        m.y += m.vy * dt;
        if (m.sprite) {
          const t = 1 - m.life / m.maxLife;
          const sz = m.size * (0.7 + t * 0.9);
          m.sprite.width = sz;
          m.sprite.height = sz;
          m.sprite.alpha = (1 - t) * 0.42;
          m.sprite.position.set(m.x, m.y);
        }
      }

      for (let i = this.flares.length - 1; i >= 0; i--) {
        const f = this.flares[i];
        f.life -= dt;
        if (f.life <= 0) {
          if (f.sprite && f.sprite.parent) f.sprite.parent.removeChild(f.sprite);
          this.flares.splice(i, 1);
          continue;
        }
        if (f.sprite) {
          const t = f.life / f.maxLife;
          f.sprite.alpha = t;
          const sz = f.baseSize * (1.25 - t * 0.45);
          f.sprite.width = sz;
          f.sprite.height = sz;
        }
      }

      for (let i = this.glints.length - 1; i >= 0; i--) {
        const gl = this.glints[i];
        gl.life -= dt;
        if (gl.life <= 0) {
          if (gl.rune && gl.rune.parent) gl.rune.parent.removeChild(gl.rune);
          if (gl.flare && gl.flare.parent) gl.flare.parent.removeChild(gl.flare);
          this.glints.splice(i, 1);
          continue;
        }
        const t = 1 - gl.life / gl.maxLife;
        if (gl.rune) {
          gl.rune.rotation += dt * 7;
          const sz = 28 + t * 44;
          gl.rune.width = sz;
          gl.rune.height = sz;
          gl.rune.alpha = 1 - t;
        }
        if (gl.flare) {
          const sz = (1 - Math.abs(t - 0.35)) * 96;
          gl.flare.width = Math.max(8, sz);
          gl.flare.height = Math.max(8, sz);
          gl.flare.alpha = 1 - t;
        }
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
        if (s.sprite) s.sprite.alpha = Math.max(0, s.life / s.maxLife);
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
        g.drawCircle(cx, cy, 42 - progress * 8);
        g.endFill();
        g.lineStyle(4, 0xffd25a, 0.95);
        g.arc(cx, cy, 46, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * progress);
        g.lineStyle(2, 0x7ef5ff, 0.8);
        for (let i = 0; i < 6; i++) {
          const ang = progress * 5 + (i * Math.PI) / 3;
          const rOuter = 62 * (1 - progress * 0.55);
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
