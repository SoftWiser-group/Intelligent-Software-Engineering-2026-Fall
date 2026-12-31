(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  // v7 particle system: every particle is a textured sprite (soft glow dots, petals, embers, sparkles,
  // streak sparks, faceted debris, fbm smoke, shock rings, ray bursts) drawn from per-texture pools.
  // A Graphics fallback is kept only for headless tests where textures are unavailable.
  const MAX_MOTES = 900;
  const PETAL_COLORS = [0xf480cc, 0x6a8cff, 0xfff6ea, 0x9a86f0, 0xffd27a];

  class Effects {
    constructor() {
      this.container = new PIXI.Container();
      this.normalLayer = new PIXI.Container();
      this.addLayer = new PIXI.Container();
      this.gfx = new PIXI.Graphics();
      this.container.addChild(this.normalLayer);
      this.container.addChild(this.gfx);
      this.container.addChild(this.addLayer);
      this.spriteLayer = this.addLayer; // backward compatible alias

      this.tex = {};
      this.pools = {};
      this.particles = []; // headless fallback dots
      this.motes = [];
      this.sparks = [];
      this.debris = [];
      this.smokes = [];
      this.slashes = [];
      this.flares = [];
      this.glints = [];
      this.afterimages = [];
      this.rings = [];
      this.rays = [];
      this.ambientTimer = 0;
      this.healRune = null;
      this.healGlow = null;

      this.hitStop = 0;
      this.shakeTime = 0;
      this.shakeIntensity = 0;
    }

    setTextures(assets) {
      if (!assets || !assets.textures) return;
      this.tex = assets.textures;
    }

    _hasTex(key) { const t = this.tex[key]; return !!(t && t.width > 1); }

    _makeSprite(texKey, additive = true) {
      if (!this._hasTex(texKey)) return null;
      const pool = this.pools[texKey] || (this.pools[texKey] = []);
      let sp = pool.pop();
      if (!sp) {
        sp = new PIXI.Sprite(this.tex[texKey]);
        sp.anchor.set(0.5, 0.5);
        sp._poolKey = texKey;
      }
      sp.visible = true; sp.alpha = 1; sp.rotation = 0; sp.tint = 0xffffff;
      sp.scale.set(1, 1); sp.anchor.set(0.5, 0.5);
      sp.blendMode = additive && PIXI.BLEND_MODES ? PIXI.BLEND_MODES.ADD : PIXI.BLEND_MODES ? PIXI.BLEND_MODES.NORMAL : 0;
      (additive ? this.addLayer : this.normalLayer).addChild(sp);
      return sp;
    }

    _release(sp) {
      if (!sp) return;
      if (sp.parent) sp.parent.removeChild(sp);
      sp.visible = false;
      if (sp._poolKey) {
        const pool = this.pools[sp._poolKey] || (this.pools[sp._poolKey] = []);
        if (pool.length < 400) pool.push(sp);
      }
    }

    _detachList(list) {
      for (const item of list) {
        this._release(item.sprite);
        this._release(item.glow);
        this._release(item.rune);
        this._release(item.flare);
        this._release(item.core);
      }
      list.length = 0;
    }

    clear() {
      this.particles.length = 0;
      this._detachList(this.motes);
      this._detachList(this.sparks);
      this._detachList(this.debris);
      this._detachList(this.smokes);
      this._detachList(this.slashes);
      this._detachList(this.flares);
      this._detachList(this.glints);
      this._detachList(this.rings);
      this._detachList(this.rays);
      this._detachList(this.afterimages);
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

    // ---------- generic textured motes ----------
    _emit(x, y, o) {
      if (this.motes.length >= MAX_MOTES) return;
      const ang = o.angleMin + Math.random() * (o.angleMax - o.angleMin);
      const spd = o.speedMin + Math.random() * (o.speedMax - o.speedMin);
      const life = o.lifeMin + Math.random() * (o.lifeMax - o.lifeMin);
      const size = o.sizeMin + Math.random() * (o.sizeMax - o.sizeMin);
      const color = Array.isArray(o.color) ? o.color[Math.floor(Math.random() * o.color.length)] : o.color;
      const sp = this._makeSprite(o.tex, o.additive);
      if (!sp) {
        this.particles.push({ x, y, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, life, maxLife: life, size: size / 4, color, gravity: o.gravity, drag: o.drag });
        return;
      }
      sp.tint = color;
      sp.position.set(x, y);
      sp.rotation = o.alignVelocity ? ang : Math.random() * Math.PI * 2;
      this.motes.push({
        sprite: sp, x, y,
        vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd,
        life, maxLife: life, size, sizeEnd: o.sizeEnd, alpha: o.alpha,
        gravity: o.gravity, drag: o.drag,
        spin: (Math.random() - 0.5) * o.spin,
        sway: o.sway, swayPhase: Math.random() * 6.28, swaySpeed: 2 + Math.random() * 3,
        alignVelocity: !!o.alignVelocity, twinkle: !!o.twinkle,
        stretch: o.stretch || 1, fadeIn: o.fadeIn || 0
      });
    }

    spawnParticles(x, y, count, opts = {}) {
      const o = Object.assign({
        color: 0xfff0b8, speedMin: 40, speedMax: 210, angleMin: 0, angleMax: Math.PI * 2,
        lifeMin: 0.2, lifeMax: 0.55, sizeMin: 2.2, sizeMax: 5.4, gravity: 240, drag: 0.96,
        tex: 'vfx_dot', additive: true, sizeEnd: 0.35, alpha: 1, spin: 0, sway: 0
      }, opts);
      // sizes in v6 were radii; dot texture core occupies ~1/3 of the sprite
      o.sizeMin *= 4.2; o.sizeMax *= 4.2;
      for (let i = 0; i < count; i++) this._emit(x, y, o);
    }

    spawnPetals(x, y, count, opts = {}) {
      const o = Object.assign({
        color: PETAL_COLORS, speedMin: 40, speedMax: 160, angleMin: -Math.PI, angleMax: 0,
        lifeMin: 1.1, lifeMax: 2.2, sizeMin: 9, sizeMax: 15, gravity: 60, drag: 0.97,
        tex: 'vfx_petal', additive: false, sizeEnd: 0.8, alpha: 1, spin: 7, sway: 26
      }, opts);
      for (let i = 0; i < count; i++) this._emit(x, y, o);
    }

    spawnEmbers(x, y, count, opts = {}) {
      const o = Object.assign({
        color: [0xffcf56, 0xff8a3c, 0xfff2b2], speedMin: 60, speedMax: 220, angleMin: -Math.PI * 0.85, angleMax: -Math.PI * 0.15,
        lifeMin: 0.5, lifeMax: 1.1, sizeMin: 10, sizeMax: 18, gravity: -40, drag: 0.97,
        tex: 'vfx_ember', additive: true, sizeEnd: 0.2, alpha: 1, spin: 0, sway: 10, alignVelocity: true, stretch: 2
      }, opts);
      for (let i = 0; i < count; i++) this._emit(x, y, o);
    }

    spawnSparkles(x, y, count, opts = {}) {
      const o = Object.assign({
        color: [0xffffff, 0xfff2b2, 0xbfe9ff], speedMin: 20, speedMax: 120, angleMin: 0, angleMax: Math.PI * 2,
        lifeMin: 0.35, lifeMax: 0.8, sizeMin: 14, sizeMax: 30, gravity: -20, drag: 0.94,
        tex: 'vfx_sparkle', additive: true, sizeEnd: 0.1, alpha: 1, spin: 2, sway: 0, twinkle: true
      }, opts);
      for (let i = 0; i < count; i++) this._emit(x, y, o);
    }

    // particles spawned on a circle that converge into (x, y): spell charge-up
    spawnChargeIn(x, y, radius, count, color = 0xffcf56, life = 0.45) {
      for (let i = 0; i < count; i++) {
        const a = Math.random() * Math.PI * 2;
        const r = radius * (0.7 + Math.random() * 0.4);
        const sx = x + Math.cos(a) * r, sy = y + Math.sin(a) * r;
        const spd = r / life;
        this._emit(sx, sy, {
          color, speedMin: spd, speedMax: spd, angleMin: a + Math.PI, angleMax: a + Math.PI,
          lifeMin: life * 0.9, lifeMax: life, sizeMin: 10, sizeMax: 18, gravity: 0, drag: 1,
          tex: 'vfx_ember', additive: true, sizeEnd: 0.4, alpha: 1, spin: 0, sway: 0, alignVelocity: true, stretch: 2.2, fadeIn: 0.25
        });
      }
    }

    emitProjectileTrail(pr) {
      if (!pr || pr.dead) return;
      if (Math.random() < 0.65) {
        this._emit(pr.x, pr.y, {
          color: pr.color, speedMin: 5, speedMax: 30, angleMin: 0, angleMax: Math.PI * 2,
          lifeMin: 0.2, lifeMax: 0.4, sizeMin: pr.radius * 2.6, sizeMax: pr.radius * 3.6, gravity: 0, drag: 0.9,
          tex: 'vfx_dot', additive: true, sizeEnd: 0.1, alpha: 0.75, spin: 0, sway: 0
        });
      }
      if (Math.random() < 0.18) this.spawnSparkles(pr.x, pr.y, 1, { color: pr.coreColor, sizeMin: 8, sizeMax: 14, speedMax: 40 });
    }

    // ---------- streak sparks with floor bounce ----------
    spawnSparks(x, y, count, opts = {}) {
      const { color = 0xfff0a8, speedMin = 150, speedMax = 440, angleMin = 0, angleMax = Math.PI * 2, lifeMin = 0.24, lifeMax = 0.58, gravity = 760 } = opts;
      for (let i = 0; i < count; i++) {
        const ang = angleMin + Math.random() * (angleMax - angleMin);
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        const life = lifeMin + Math.random() * (lifeMax - lifeMin);
        const sp = this._makeSprite('vfx_spark', true);
        if (sp) { sp.tint = color; sp.position.set(x, y); }
        this.sparks.push({ x, y, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, life, maxLife: life, gravity, sprite: sp });
      }
    }

    // ---------- physical tumbling stone / brick chunks ----------
    spawnDebris(x, y, count, opts = {}) {
      const {
        color = 0xa4aab2, speedMin = 140, speedMax = 380, angleMin = -Math.PI * 0.92, angleMax = -Math.PI * 0.08,
        lifeMin = 0.7, lifeMax = 1.3, sizeMin = 9, sizeMax = 20, gravity = 980
      } = opts;
      for (let i = 0; i < count; i++) {
        const ang = angleMin + Math.random() * (angleMax - angleMin);
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        const life = lifeMin + Math.random() * (lifeMax - lifeMin);
        const sz = sizeMin + Math.random() * (sizeMax - sizeMin);
        const sp = this._makeSprite('vfx_stone_chunk', false);
        if (sp) {
          sp.tint = color; sp.width = sz; sp.height = sz * (0.75 + Math.random() * 0.4);
          sp.rotation = Math.random() * Math.PI * 2; sp.position.set(x, y);
        }
        this.debris.push({
          x, y, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, rotSpeed: (Math.random() - 0.5) * 14,
          life, maxLife: life, size: sz, color, gravity, sprite: sp, bounces: 0
        });
      }
    }

    spawnSmoke(x, y, count, opts = {}) {
      const { color = 0xf2ebe0, speedMin = 25, speedMax = 95, lifeMin = 0.4, lifeMax = 0.8, size = 44, alpha = 0.5 } = opts;
      for (let i = 0; i < count; i++) {
        const ang = -Math.PI + Math.random() * Math.PI;
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        const life = lifeMin + Math.random() * (lifeMax - lifeMin);
        const sp = this._makeSprite('vfx_smoke', false);
        if (sp) { sp.tint = color; sp.width = size; sp.height = size; sp.position.set(x, y); sp.rotation = Math.random() * 6.28; }
        this.smokes.push({
          x, y, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd * 0.5 - 14,
          life, maxLife: life, size, alpha, spin: (Math.random() - 0.5) * 1.6, sprite: sp
        });
      }
    }

    spawnHitFlare(x, y, color = 0xfff2b2, size = 128) {
      const sp = this._makeSprite('vfx_hit_flare', true);
      const glow = this._makeSprite('vfx_glow', true);
      if (sp) { sp.tint = color; sp.width = size; sp.height = size; sp.rotation = Math.random() * Math.PI; sp.position.set(x, y); }
      if (glow) { glow.tint = color; glow.width = size * 0.9; glow.height = size * 0.9; glow.position.set(x, y); }
      this.flares.push({ x, y, life: 0.2, maxLife: 0.2, baseSize: size, sprite: sp, glow });
    }

    spawnTelegraphGlint(x, y, color = 0xff8038) {
      const rune = this._makeSprite('vfx_rune_circle', true);
      if (rune) { rune.tint = color; rune.width = 62; rune.height = 62; rune.position.set(x, y); }
      const flare = this._makeSprite('vfx_sparkle', true);
      if (flare) { flare.tint = 0xfff5d0; flare.width = 70; flare.height = 70; flare.position.set(x, y); }
      this.glints.push({ x, y, life: 0.38, maxLife: 0.38, rune, flare });
    }

    // Composite impact: flare + ring + sparks + sparkles (+ optional embers / petals)
    spawnBurst(x, y, opts = {}) {
      const { color = 0xfff2b2, accent = 0x42c8ff, size = 1, embers = 0, petals = 0, ring = true } = opts;
      this.spawnHitFlare(x, y, color, 120 * size);
      if (ring) this.spawnRing(x, y, 70 * size, color, 0.32);
      this.spawnSparks(x, y, Math.round(10 * size), { color });
      this.spawnSparkles(x, y, Math.round(4 * size), { color: [0xffffff, color, accent], speedMax: 160 * size });
      if (embers) this.spawnEmbers(x, y, embers, { color: [color, accent, 0xffffff] });
      if (petals) this.spawnPetals(x, y, petals, { speedMax: 220, angleMin: -Math.PI, angleMax: 0 });
    }

    spawnRays(x, y, size = 260, color = 0xfff0be, life = 0.6) {
      const sp = this._makeSprite('vfx_rays', true);
      if (sp) { sp.tint = color; sp.width = size; sp.height = size; sp.position.set(x, y); sp.rotation = Math.random() * 6.28; }
      this.rays.push({ x, y, size, life, maxLife: life, sprite: sp, spin: (Math.random() < 0.5 ? -1 : 1) * 0.6 });
    }

    // Biome ambience: fluttering wildflower petals + sunlit motes (meadow), cyan motes (ruins), eclipse embers (boss)
    spawnBiomeAmbient(dt, playerX, playerY, roomType) {
      this.ambientTimer -= dt;
      if (this.ambientTimer > 0) return;
      this.ambientTimer = 0.07;

      const x = playerX + (Math.random() - 0.5) * 1300;
      const y = playerY + (Math.random() - 0.5) * 700;
      const r = Math.random();
      if (roomType === 'boss') {
        if (r < 0.6) this.spawnEmbers(x, y + 200, 1, { color: [0xffcf56, 0x9c6bff, 0xff8a3c], speedMin: 20, speedMax: 60, lifeMin: 2.2, lifeMax: 3.5, gravity: -14, sizeMin: 8, sizeMax: 14 });
        else this.spawnParticles(x, y, 1, { color: [0xffe6a8, 0xb898ff], speedMin: 8, speedMax: 26, gravity: -6, lifeMin: 2, lifeMax: 3.4, sizeMin: 1.6, sizeMax: 3.2 });
      } else if (playerY > 1700 || roomType === 'cavern') {
        this.spawnParticles(x, y, 1, { color: [0x68d4ff, 0xf4dca6, 0x9ff0ff], speedMin: 6, speedMax: 24, gravity: -8, lifeMin: 2.2, lifeMax: 3.6, sizeMin: 1.4, sizeMax: 3.2 });
        if (r < 0.12) this.spawnSparkles(x, y, 1, { color: 0xbfefff, lifeMin: 0.8, lifeMax: 1.4, sizeMin: 10, sizeMax: 16, speedMax: 10 });
      } else {
        if (r < 0.42) {
          this.spawnPetals(x - 640, y, 1, { speedMin: 40, speedMax: 90, angleMin: -0.35, angleMax: 0.2, gravity: 14, lifeMin: 3.5, lifeMax: 5.5, sizeMin: 8, sizeMax: 13 });
        } else if (r < 0.9) {
          this.spawnParticles(x, y, 1, { color: [0xfff0c4, 0xffe39a, 0xd8ffb0], speedMin: 8, speedMax: 26, gravity: -6, lifeMin: 2.0, lifeMax: 3.4, sizeMin: 1.4, sizeMax: 3.0, sway: 14 });
        } else {
          this.spawnSparkles(x, y, 1, { color: 0xfff6d8, lifeMin: 0.7, lifeMax: 1.2, sizeMin: 10, sizeMax: 16, speedMax: 10 });
        }
      }
    }

    // Two-layer cleave crescent: wide tinted aura + bright core, with sparkles along the arc
    spawnSlashArc(x, y, dir, angleDeg, radius, color = 0xfff2b2, voidAccent = false) {
      const rot = (angleDeg * Math.PI) / 180 + Math.PI / 2;
      const aura = this._makeSprite('vfx_slash_arc', true);
      const core = this._makeSprite('vfx_slash_arc', true);
      const w = radius * 2.7, h = radius * 1.35;
      if (aura) {
        aura.anchor.set(0.5, 0.42); aura.width = w * 1.18; aura.height = h * 1.3; aura.rotation = rot;
        aura.position.set(x, y); aura.tint = voidAccent ? 0x8c5cff : 0x48c8ff; aura.alpha = 0.7;
      }
      if (core) {
        core.anchor.set(0.5, 0.42); core.width = w; core.height = h; core.rotation = rot;
        core.position.set(x, y); core.tint = color;
      }
      this.slashes.push({ x, y, life: 0.2, maxLife: 0.2, w, h, sprite: core, glow: aura });
      const nx = Math.cos(rot - Math.PI / 2), ny = Math.sin(rot - Math.PI / 2);
      for (let i = 0; i < 3; i++) {
        const t = (Math.random() - 0.5) * 1.6;
        const px = x + nx * radius * 0.75 + -ny * t * radius * 0.6;
        const py = y + ny * radius * 0.75 + nx * t * radius * 0.6;
        this.spawnSparkles(px, py, 1, { color: [0xffffff, color], sizeMin: 12, sizeMax: 22, speedMax: 50, lifeMin: 0.2, lifeMax: 0.4 });
      }
    }

    // Gale-dash wind ribbon behind the wizard
    spawnAfterimage(x, y, w, h, facing, color = 0x42c8ff) {
      const sp = this._makeSprite('vfx_streak', true);
      if (sp) {
        sp.tint = color; sp.width = 90; sp.height = h * 0.7; sp.alpha = 0.55;
        sp.scale.x = Math.abs(sp.scale.x) * (facing >= 0 ? 1 : -1);
        sp.position.set(x + w / 2 - facing * 30, y + h / 2 + (Math.random() - 0.5) * 14);
      }
      this.afterimages.push({ x, y, w, h, facing, color, life: 0.22, maxLife: 0.22, sprite: sp });
    }

    spawnRing(x, y, maxRadius, color = 0xf4dca6, duration = 0.32, squash = 1) {
      const sp = this._makeSprite('vfx_ring', true);
      if (sp) { sp.tint = color; sp.position.set(x, y); sp.width = 10; sp.height = 10 * squash; }
      this.rings.push({ x, y, maxRadius, color, life: duration, maxLife: duration, sprite: sp, squash });
    }

    update(dt, level = null) {
      if (this.shakeTime > 0) {
        this.shakeTime = Math.max(0, this.shakeTime - dt);
        if (this.shakeTime === 0) this.shakeIntensity = 0;
      }
      const solids = level ? level.getSolidRects() : null;
      const pointInSolid = (px, py) => {
        if (!solids) return null;
        for (const box of solids) if (px >= box.x && px <= box.x + box.w && py >= box.y && py <= box.y + box.h) return box;
        return null;
      };

      for (let i = this.sparks.length - 1; i >= 0; i--) {
        const s = this.sparks[i];
        s.life -= dt;
        if (s.life <= 0) { this._release(s.sprite); this.sparks.splice(i, 1); continue; }
        s.vy += s.gravity * dt;
        const nx = s.x + s.vx * dt, ny = s.y + s.vy * dt;
        const box = pointInSolid(nx, ny);
        if (box) {
          if (s.y <= box.y || s.y >= box.y + box.h) { s.vy = -s.vy * 0.45; s.vx *= 0.78; } else s.vx = -s.vx * 0.45;
        } else { s.x = nx; s.y = ny; }
        if (s.sprite) {
          const spd = Math.hypot(s.vx, s.vy);
          s.sprite.position.set(s.x, s.y);
          s.sprite.rotation = Math.atan2(s.vy, s.vx);
          s.sprite.width = SG.clamp(spd * 0.09, 12, 52);
          s.sprite.height = 8;
          s.sprite.alpha = Math.max(0, s.life / s.maxLife);
        }
      }

      for (let i = this.debris.length - 1; i >= 0; i--) {
        const d = this.debris[i];
        d.life -= dt;
        if (d.life <= 0) { this._release(d.sprite); this.debris.splice(i, 1); continue; }
        d.vy += d.gravity * dt;
        const nx = d.x + d.vx * dt, ny = d.y + d.vy * dt;
        const box = pointInSolid(nx, ny);
        if (box) {
          if (d.y <= box.y || d.y >= box.y + box.h) {
            if (Math.abs(d.vy) > 160 && d.bounces < 2 && this._hasTex('vfx_smoke')) this.spawnSmoke(d.x, box.y, 1, { size: 22, alpha: 0.35, lifeMin: 0.3, lifeMax: 0.5 });
            d.vy = -d.vy * 0.42; d.vx *= 0.74; d.rotSpeed *= 0.65; d.bounces++;
          } else d.vx = -d.vx * 0.42;
        } else { d.x = nx; d.y = ny; }
        if (d.sprite) {
          d.sprite.position.set(d.x, d.y);
          d.sprite.rotation += d.rotSpeed * dt;
          d.sprite.alpha = Math.min(1, (d.life / d.maxLife) * 2.2);
        }
      }

      for (let i = this.motes.length - 1; i >= 0; i--) {
        const m = this.motes[i];
        m.life -= dt;
        if (m.life <= 0) { this._release(m.sprite); this.motes.splice(i, 1); continue; }
        const dragF = Math.pow(m.drag, dt * 60);
        m.vx *= dragF;
        m.vy = m.vy * dragF + m.gravity * dt;
        m.swayPhase += dt * m.swaySpeed;
        m.x += (m.vx + Math.sin(m.swayPhase) * m.sway) * dt;
        m.y += m.vy * dt;
        const t = 1 - m.life / m.maxLife;
        let a = m.alpha * Math.min(1, (m.life / m.maxLife) * 2.5);
        if (m.fadeIn > 0) a *= Math.min(1, t / m.fadeIn);
        const sz = m.size * (1 + (m.sizeEnd - 1) * t) * (m.twinkle ? 0.75 + 0.25 * Math.sin(m.swayPhase * 4) : 1);
        const sp = m.sprite;
        sp.position.set(m.x, m.y);
        sp.alpha = a;
        if (m.alignVelocity) {
          sp.rotation = Math.atan2(m.vy, m.vx);
          sp.width = sz * m.stretch; sp.height = sz;
        } else {
          sp.rotation += m.spin * dt;
          sp.width = sz; sp.height = sz * (m.sway > 0 ? 0.6 + 0.4 * Math.abs(Math.cos(m.swayPhase)) : 1);
        }
      }

      for (let i = this.smokes.length - 1; i >= 0; i--) {
        const m = this.smokes[i];
        m.life -= dt;
        if (m.life <= 0) { this._release(m.sprite); this.smokes.splice(i, 1); continue; }
        m.vx *= Math.pow(0.92, dt * 60);
        m.x += m.vx * dt; m.y += m.vy * dt;
        if (m.sprite) {
          const t = 1 - m.life / m.maxLife;
          const sz = m.size * (0.65 + t * 1.0);
          m.sprite.width = sz; m.sprite.height = sz;
          m.sprite.rotation += m.spin * dt;
          m.sprite.alpha = (1 - t) * m.alpha * Math.min(1, t * 8 + 0.2);
          m.sprite.position.set(m.x, m.y);
        }
      }

      for (let i = this.flares.length - 1; i >= 0; i--) {
        const f = this.flares[i];
        f.life -= dt;
        if (f.life <= 0) { this._release(f.sprite); this._release(f.glow); this.flares.splice(i, 1); continue; }
        const t = f.life / f.maxLife;
        if (f.sprite) { f.sprite.alpha = t; const sz = f.baseSize * (1.3 - t * 0.5); f.sprite.width = sz; f.sprite.height = sz; }
        if (f.glow) { f.glow.alpha = t * 0.8; const gz = f.baseSize * (0.7 + (1 - t) * 0.9); f.glow.width = gz; f.glow.height = gz; }
      }

      for (let i = this.glints.length - 1; i >= 0; i--) {
        const gl = this.glints[i];
        gl.life -= dt;
        if (gl.life <= 0) { this._release(gl.rune); this._release(gl.flare); this.glints.splice(i, 1); continue; }
        const t = 1 - gl.life / gl.maxLife;
        if (gl.rune) { gl.rune.rotation += dt * 6; const sz = 30 + t * 46; gl.rune.width = sz; gl.rune.height = sz; gl.rune.alpha = 1 - t; }
        if (gl.flare) { const sz = Math.max(8, (1 - Math.abs(t - 0.3)) * 84); gl.flare.width = sz; gl.flare.height = sz; gl.flare.alpha = 1 - t; gl.flare.rotation += dt * 2; }
      }

      for (let i = this.particles.length - 1; i >= 0; i--) {
        const p = this.particles[i];
        p.life -= dt;
        if (p.life <= 0) { this.particles.splice(i, 1); continue; }
        p.vx *= Math.pow(p.drag, dt * 60);
        p.vy = p.vy * Math.pow(p.drag, dt * 60) + p.gravity * dt;
        p.x += p.vx * dt; p.y += p.vy * dt;
      }

      for (let i = this.slashes.length - 1; i >= 0; i--) {
        const s = this.slashes[i];
        s.life -= dt;
        if (s.life <= 0) { this._release(s.sprite); this._release(s.glow); this.slashes.splice(i, 1); continue; }
        const t = 1 - s.life / s.maxLife;
        const grow = 0.88 + 0.2 * Math.sqrt(t);
        if (s.sprite) { s.sprite.alpha = 1 - t * t; s.sprite.width = s.w * grow; s.sprite.height = s.h * grow; }
        if (s.glow) { s.glow.alpha = 0.7 * (1 - t); s.glow.width = s.w * 1.18 * (grow + 0.08); s.glow.height = s.h * 1.3 * (grow + 0.08); }
      }

      for (let i = this.afterimages.length - 1; i >= 0; i--) {
        const a = this.afterimages[i];
        a.life -= dt;
        if (a.life <= 0) { this._release(a.sprite); this.afterimages.splice(i, 1); continue; }
        if (a.sprite) a.sprite.alpha = 0.55 * (a.life / a.maxLife);
      }

      for (let i = this.rings.length - 1; i >= 0; i--) {
        const r = this.rings[i];
        r.life -= dt;
        if (r.life <= 0) { this._release(r.sprite); this.rings.splice(i, 1); continue; }
        if (r.sprite) {
          const t = 1 - r.life / r.maxLife;
          const ease = 1 - Math.pow(1 - t, 3);
          const rad = 8 + (r.maxRadius - 8) * ease;
          r.sprite.width = rad * 2.5; r.sprite.height = rad * 2.5 * r.squash;
          r.sprite.alpha = (1 - t) * 0.95;
        }
      }

      for (let i = this.rays.length - 1; i >= 0; i--) {
        const r = this.rays[i];
        r.life -= dt;
        if (r.life <= 0) { this._release(r.sprite); this.rays.splice(i, 1); continue; }
        if (r.sprite) {
          const t = 1 - r.life / r.maxLife;
          r.sprite.rotation += r.spin * dt;
          const sz = r.size * (0.6 + 0.5 * Math.sqrt(t));
          r.sprite.width = sz; r.sprite.height = sz;
          r.sprite.alpha = Math.sin(Math.PI * Math.min(1, t * 1.1)) * 0.85;
        }
      }
    }

    getShakeOffset() {
      if (this.shakeTime <= 0 || this.shakeIntensity <= 0) return { x: 0, y: 0 };
      const mag = this.shakeIntensity;
      return { x: (Math.random() * 2 - 1) * mag, y: (Math.random() * 2 - 1) * mag };
    }

    syncPixi(player, time = 0) {
      const g = this.gfx;
      g.clear();

      // Headless fallbacks
      for (const r of this.rings) {
        if (r.sprite) continue;
        const t = 1 - r.life / r.maxLife;
        g.lineStyle(3.4 * (1 - t) + 1, r.color, (1 - t) * 0.9);
        g.drawCircle(r.x, r.y, 8 + (r.maxRadius - 8) * t);
      }
      g.lineStyle(0);
      for (const d of this.debris) {
        if (d.sprite) continue;
        g.beginFill(d.color, Math.min(1, d.life / d.maxLife));
        g.drawRect(d.x - d.size * 0.5, d.y - d.size * 0.5, d.size, d.size);
        g.endFill();
      }
      for (const p of this.particles) {
        const alpha = Math.max(0, p.life / p.maxLife);
        g.beginFill(p.color, alpha);
        g.drawCircle(p.x, p.y, Math.max(0.5, p.size) * (0.4 + 0.6 * alpha));
        g.endFill();
      }

      // Zenith heal: rotating golden rune circle + glow + thin progress arc
      const healing = player && player.healing;
      if (healing && !this.healRune && this._hasTex('vfx_rune_circle')) {
        this.healGlow = this._makeSprite('vfx_glow', true);
        this.healRune = this._makeSprite('vfx_rune_circle', true);
      }
      if (healing) {
        const cx = player.x + player.w / 2, cy = player.y + player.h / 2;
        const progress = 1 - player.healTimer / SG.CONST.PLAYER.HEAL_DURATION;
        if (this.healRune) {
          this.healRune.position.set(cx, cy + 4);
          this.healRune.rotation += 0.04;
          const sz = 70 + progress * 46;
          this.healRune.width = sz; this.healRune.height = sz;
          this.healRune.tint = 0xffd77a;
          this.healRune.alpha = 0.55 + 0.4 * progress;
        }
        if (this.healGlow) {
          this.healGlow.position.set(cx, cy);
          const gz = 110 + progress * 70;
          this.healGlow.width = gz; this.healGlow.height = gz;
          this.healGlow.tint = 0xfff0be;
          this.healGlow.alpha = 0.35 + 0.35 * progress;
        }
        g.lineStyle(2.5, 0xfff2b2, 0.9);
        g.arc(cx, cy, 50, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * progress);
        g.lineStyle(0);
      } else if (this.healRune || this.healGlow) {
        this._release(this.healRune); this._release(this.healGlow);
        this.healRune = null; this.healGlow = null;
      }
    }
  }

  SG.Effects = Effects;
})(window);
