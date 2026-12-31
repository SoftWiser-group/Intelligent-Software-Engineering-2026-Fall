(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  // v8 Animated Pixel-Art VFX & Pooled Particle Engine
  // Combines authentic multi-frame open-source spritesheets (Magic Pack 9, GothicVania Church/Cemetery,
  // Demon breath-fire, Ghost vanish/appear, CC0 Sword Slash) with crisp pooled pixel micro-particles,
  // Alucard-style tinted sprite-silhouette afterimages, god-mode Aegis aura, and full-screen impact flash.
  const MAX_MOTES = 900;
  const ASH_COLORS = [0xf6dcb0, 0xe89078, 0xd8a8c8, 0xffd27a];

  class Effects {
    constructor() {
      this.container = new PIXI.Container();
      this.normalLayer = new PIXI.Container();
      this.addLayer = new PIXI.Container();
      this.gfx = new PIXI.Graphics();
      this.container.addChild(this.normalLayer);
      this.container.addChild(this.gfx);
      this.container.addChild(this.addLayer);
      this.spriteLayer = this.addLayer;

      // Screen-space flash overlay (mounted on stage above worldLayer by Game)
      this.screenFlashGfx = new PIXI.Graphics();
      this.flashColor = 0xffffff;
      this.flashAlpha = 0;
      this.flashTime = 0;
      this.flashDuration = 0.01;

      this.assets = null;
      this.tex = {};
      this.sheets = {};
      this.pools = {};
      this.animPool = [];

      this.animFx = [];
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
      this.godRune = null;
      this.godGlow = null;

      this.hitStop = 0;
      this.shakeTime = 0;
      this.shakeIntensity = 0;
    }

    setTextures(assets) {
      if (!assets) return;
      this.assets = assets;
      this.tex = assets.textures || {};
      this.sheets = assets.sheets || {};
    }

    _hasTex(key) { const t = this.tex[key]; return !!(t && t.width > 1); }
    _getFrames(key) {
      const f = this.sheets[key];
      return (f && f.length > 0 && f[0] && f[0].width > 1) ? f : null;
    }

    _makeSprite(texKey, additive = true) {
      if (!this._hasTex(texKey)) return null;
      const pool = this.pools[texKey] || (this.pools[texKey] = []);
      let sp = pool.pop();
      if (!sp) {
        sp = new PIXI.Sprite(this.tex[texKey]);
        sp._poolKey = texKey;
      }
      sp.visible = true; sp.alpha = 1; sp.rotation = 0; sp.tint = 0xffffff;
      sp.scale.set(1, 1); sp.anchor.set(0.5, 0.5);
      sp.blendMode = additive && PIXI.BLEND_MODES ? PIXI.BLEND_MODES.ADD : (PIXI.BLEND_MODES ? PIXI.BLEND_MODES.NORMAL : 0);
      (additive ? this.addLayer : this.normalLayer).addChild(sp);
      return sp;
    }

    _makeAnimSprite(tex, additive = false) {
      let sp = this.animPool.pop();
      if (!sp) {
        sp = new PIXI.Sprite(tex);
        sp._isAnimPool = true;
      } else {
        sp.texture = tex;
      }
      sp.visible = true; sp.alpha = 1; sp.rotation = 0; sp.tint = 0xffffff;
      sp.scale.set(1, 1); sp.anchor.set(0.5, 0.5);
      sp.blendMode = additive && PIXI.BLEND_MODES ? PIXI.BLEND_MODES.ADD : (PIXI.BLEND_MODES ? PIXI.BLEND_MODES.NORMAL : 0);
      (additive ? this.addLayer : this.normalLayer).addChild(sp);
      return sp;
    }

    _release(sp) {
      if (!sp) return;
      if (sp.parent) sp.parent.removeChild(sp);
      sp.visible = false;
      if (sp._isAnimPool) {
        if (this.animPool.length < 180) this.animPool.push(sp);
      } else if (sp._poolKey) {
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
      this._detachList(this.animFx);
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
      this.flashTime = 0;
      this.flashAlpha = 0;
      this.gfx.clear();
      this.screenFlashGfx.clear();
    }

    addHitStop(duration) { this.hitStop = Math.max(this.hitStop, duration); }
    addShake(intensity, duration) {
      if (intensity >= this.shakeIntensity || this.shakeTime <= 0) this.shakeIntensity = intensity;
      this.shakeTime = Math.max(this.shakeTime, duration);
    }

    triggerScreenFlash(color = 0xfff4d8, alpha = 0.78, duration = 0.55) {
      this.flashColor = color;
      this.flashAlpha = Math.max(this.flashAlpha, alpha);
      this.flashTime = Math.max(this.flashTime, duration);
      this.flashDuration = Math.max(0.05, duration);
    }

    // ---------- true open-source multi-frame pixel-art spritesheet effect ----------
    spawnAnimFx(sheetKey, x, y, opts = {}) {
      const frames = this._getFrames(sheetKey);
      const o = Object.assign({
        scale: 1.8, scaleX: null, scaleY: null,
        fps: 18, duration: null,
        tint: 0xffffff, alpha: 1,
        rotation: 0, flipX: 1, flipY: 1,
        anchorX: 0.5, anchorY: 0.5,
        additive: false,
        startFrame: 0, endFrame: null,
        vx: 0, vy: 0,
        follow: null,
        fadeOut: 0.25
      }, opts);

      const start = o.startFrame || 0;
      const count = frames ? Math.max(1, (o.endFrame !== null ? o.endFrame : frames.length) - start) : 4;
      const life = o.duration !== null ? o.duration : count / o.fps;
      const sx = (o.scaleX !== null ? o.scaleX : o.scale) * o.flipX;
      const sy = (o.scaleY !== null ? o.scaleY : o.scale) * o.flipY;

      let sp = null;
      if (frames) {
        sp = this._makeAnimSprite(frames[start], o.additive);
        sp.position.set(x, y);
        sp.anchor.set(o.anchorX, o.anchorY);
        sp.scale.set(sx, sy);
        sp.rotation = o.rotation;
        sp.tint = o.tint;
        sp.alpha = o.alpha;
      }
      this.animFx.push({
        key: sheetKey,
        sprite: sp,
        frames,
        start,
        count,
        x, y, vx: o.vx, vy: o.vy,
        follow: o.follow || null,
        life, maxLife: life,
        alpha: o.alpha,
        fadeOut: o.fadeOut
      });
    }

    // ---------- generic crisp pixel motes ----------
    _emit(x, y, o) {
      if (this.motes.length >= MAX_MOTES) return;
      const ang = o.angleMin + Math.random() * (o.angleMax - o.angleMin);
      const spd = o.speedMin + Math.random() * (o.speedMax - o.speedMin);
      const life = o.lifeMin + Math.random() * (o.lifeMax - o.lifeMin);
      const size = o.sizeMin + Math.random() * (o.sizeMax - o.sizeMin);
      const color = Array.isArray(o.color) ? o.color[Math.floor(Math.random() * o.color.length)] : o.color;
      const sp = this._makeSprite(o.tex, o.additive);
      if (!sp) {
        this.particles.push({ x, y, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, life, maxLife: life, size: Math.max(1.5, size * 0.4), color, gravity: o.gravity, drag: o.drag });
        return;
      }
      sp.tint = color;
      sp.position.set(x, y);
      sp.rotation = o.alignVelocity ? ang : (o.spin ? Math.random() * Math.PI * 2 : 0);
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
        color: 0xffe8a8, speedMin: 40, speedMax: 210, angleMin: 0, angleMax: Math.PI * 2,
        lifeMin: 0.2, lifeMax: 0.55, sizeMin: 2.2, sizeMax: 4.8, gravity: 240, drag: 0.96,
        tex: 'vfx_pixel', additive: true, sizeEnd: 0.25, alpha: 0.95, spin: 0, sway: 0
      }, opts);
      o.sizeMin *= 1.5; o.sizeMax *= 1.5;
      for (let i = 0; i < count; i++) this._emit(x, y, o);
    }

    spawnPetals(x, y, count, opts = {}) {
      const o = Object.assign({
        color: ASH_COLORS, speedMin: 35, speedMax: 150, angleMin: -Math.PI, angleMax: 0,
        lifeMin: 1.0, lifeMax: 2.2, sizeMin: 4, sizeMax: 7, gravity: 48, drag: 0.97,
        tex: 'vfx_pixel', additive: false, sizeEnd: 0.45, alpha: 0.9, spin: 5, sway: 24
      }, opts);
      for (let i = 0; i < count; i++) this._emit(x, y, o);
    }

    spawnEmbers(x, y, count, opts = {}) {
      const o = Object.assign({
        color: [0xffcf56, 0xff7838, 0xfff2b2], speedMin: 55, speedMax: 210,
        angleMin: -Math.PI * 0.85, angleMax: -Math.PI * 0.15,
        lifeMin: 0.45, lifeMax: 1.05, sizeMin: 3.5, sizeMax: 6.5, gravity: -55, drag: 0.97,
        tex: 'vfx_pixel', additive: true, sizeEnd: 0.2, alpha: 1, spin: 0, sway: 12,
        alignVelocity: true, stretch: 2.0
      }, opts);
      for (let i = 0; i < count; i++) this._emit(x, y, o);
    }

    spawnSparkles(x, y, count, opts = {}) {
      const o = Object.assign({
        color: [0xffffff, 0xffe8a0, 0x72e6ff], speedMin: 20, speedMax: 120, angleMin: 0, angleMax: Math.PI * 2,
        lifeMin: 0.3, lifeMax: 0.72, sizeMin: 7, sizeMax: 13, gravity: -20, drag: 0.94,
        tex: 'vfx_diamond', additive: true, sizeEnd: 0.15, alpha: 1, spin: 0, sway: 0, twinkle: true
      }, opts);
      for (let i = 0; i < count; i++) this._emit(x, y, o);
    }

    spawnChargeIn(x, y, radius, count, color = 0xffcf56, life = 0.42) {
      for (let i = 0; i < count; i++) {
        const a = Math.random() * Math.PI * 2;
        const r = radius * (0.7 + Math.random() * 0.4);
        const sx = x + Math.cos(a) * r, sy = y + Math.sin(a) * r;
        const spd = r / life;
        this._emit(sx, sy, {
          color, speedMin: spd, speedMax: spd, angleMin: a + Math.PI, angleMax: a + Math.PI,
          lifeMin: life * 0.85, lifeMax: life, sizeMin: 4, sizeMax: 6.5, gravity: 0, drag: 1,
          tex: 'vfx_pixel', additive: true, sizeEnd: 0.35, alpha: 1, spin: 0, sway: 0,
          alignVelocity: true, stretch: 2.2, fadeIn: 0.2
        });
      }
    }

    emitProjectileTrail(pr) {
      if (!pr || pr.dead) return;
      if (Math.random() < 0.6) {
        this._emit(pr.x, pr.y, {
          color: pr.color, speedMin: 8, speedMax: 35, angleMin: 0, angleMax: Math.PI * 2,
          lifeMin: 0.18, lifeMax: 0.36, sizeMin: 4, sizeMax: 7, gravity: -15, drag: 0.9,
          tex: 'vfx_pixel', additive: true, sizeEnd: 0.15, alpha: 0.85, spin: 0, sway: 0
        });
      }
      if (Math.random() < 0.2) this.spawnSparkles(pr.x, pr.y, 1, { color: pr.coreColor, sizeMin: 6, sizeMax: 10, speedMax: 35 });
    }

    // ---------- bouncing pixel streak sparks ----------
    spawnSparks(x, y, count, opts = {}) {
      const { color = 0xffeb9c, speedMin = 150, speedMax = 430, angleMin = 0, angleMax: aMax = Math.PI * 2, lifeMin = 0.22, lifeMax = 0.52, gravity = 760 } = opts;
      for (let i = 0; i < count; i++) {
        const ang = angleMin + Math.random() * (aMax - angleMin);
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        const life = lifeMin + Math.random() * (lifeMax - lifeMin);
        const sp = this._makeSprite('vfx_pixel', true);
        if (sp) { sp.tint = color; sp.position.set(x, y); }
        this.sparks.push({ x, y, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, life, maxLife: life, gravity, sprite: sp });
      }
    }

    // ---------- physical tumbling pixel masonry chunks ----------
    spawnDebris(x, y, count, opts = {}) {
      const {
        color = 0x8e80a4, speedMin = 140, speedMax = 380, angleMin = -Math.PI * 0.92, angleMax = -Math.PI * 0.08,
        lifeMin = 0.65, lifeMax = 1.25, sizeMin: sMin = 8, sizeMax: sMax = 16, gravity = 980
      } = opts;
      for (let i = 0; i < count; i++) {
        const ang = angleMin + Math.random() * (angleMax - angleMin);
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        const life = lifeMin + Math.random() * (lifeMax - lifeMin);
        const sz = sMin + Math.random() * (sMax - sMin);
        const sp = this._makeSprite('vfx_stone_chunk', false);
        if (sp) {
          sp.tint = color; sp.width = sz; sp.height = sz * (0.78 + Math.random() * 0.35);
          sp.rotation = Math.random() * Math.PI * 2; sp.position.set(x, y);
        }
        this.debris.push({
          x, y, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, rotSpeed: (Math.random() - 0.5) * 14,
          life, maxLife: life, size: sz, color, gravity, sprite: sp, bounces: 0
        });
      }
    }

    // ---------- pixel dust puffs (replaces blurry v7 fbm clouds) ----------
    spawnSmoke(x, y, count, opts = {}) {
      const { color = 0xd8c8d8, speedMin = 24, speedMax = 88, lifeMin = 0.3, lifeMax = 0.58, size = 34, alpha = 0.55 } = opts;
      // Trigger subtle soul-puff sheet when available for rich landing/dash feel
      if (count >= 3 && this._getFrames('fx_soul_death')) {
        this.spawnAnimFx('fx_soul_death', x, y - size * 0.15, {
          scale: Math.max(0.7, size / 44),
          duration: 0.28,
          tint: color,
          alpha: alpha * 0.85,
          additive: false
        });
      }
      for (let i = 0; i < count * 2; i++) {
        const ang = -Math.PI + Math.random() * Math.PI;
        const spd = speedMin + Math.random() * (speedMax - speedMin);
        const life = lifeMin + Math.random() * (lifeMax - lifeMin);
        const sz = Math.max(4, size * (0.14 + Math.random() * 0.14));
        const sp = this._makeSprite('vfx_pixel', false);
        if (sp) { sp.tint = color; sp.width = sz; sp.height = sz; sp.position.set(x + (Math.random() - 0.5) * 18, y); }
        this.smokes.push({
          x: x + (Math.random() - 0.5) * 18, y,
          vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd * 0.45 - 18,
          life, maxLife: life, size: sz, alpha, spin: 0, sprite: sp
        });
      }
    }

    // ---------- authentic Magic Pack 9 spark hit flare ----------
    spawnHitFlare(x, y, color = 0xfff0b0, size = 110) {
      if (this._getFrames('fx_spark')) {
        this.spawnAnimFx('fx_spark', x, y, {
          scale: Math.max(1.2, size / 34),
          fps: 28,
          tint: color,
          rotation: Math.random() * Math.PI * 2,
          additive: true,
          fadeOut: 0.2
        });
      }
      const glow = this._makeSprite('vfx_glow', true);
      if (glow) { glow.tint = color; glow.width = size * 0.9; glow.height = size * 0.9; glow.position.set(x, y); }
      this.flares.push({ x, y, life: 0.18, maxLife: 0.18, baseSize: size, sprite: null, glow });
    }

    // ---------- enemy/boss raised-arm telegraph glint ----------
    spawnTelegraphGlint(x, y, color = 0xff8038) {
      if (this._getFrames('fx_spark')) {
        this.spawnAnimFx('fx_spark', x, y, { scale: 2.1, duration: 0.34, tint: color, additive: true });
      }
      const rune = this._makeSprite('vfx_rune_circle', true);
      if (rune) { rune.tint = color; rune.width = 52; rune.height = 52; rune.position.set(x, y); }
      const flare = this._makeSprite('vfx_diamond', true);
      if (flare) { flare.tint = 0xfff5d0; flare.width = 28; flare.height = 28; flare.position.set(x, y); }
      this.glints.push({ x, y, life: 0.36, maxLife: 0.36, rune, flare });
    }

    spawnBurst(x, y, opts = {}) {
      const { color = 0xfff0b0, accent = 0x56dcff, size = 1, embers = 0, petals = 0, ring = true, anim = null } = opts;
      if (anim) {
        this.spawnAnimFx(anim, x, y, { scale: 1.5 * size, additive: true, tint: 0xffffff });
      }
      this.spawnHitFlare(x, y, color, 110 * size);
      if (ring) this.spawnRing(x, y, 68 * size, color, 0.30);
      this.spawnSparks(x, y, Math.round(10 * size), { color });
      this.spawnSparkles(x, y, Math.round(5 * size), { color: [0xffffff, color, accent], speedMax: 160 * size });
      if (embers) this.spawnEmbers(x, y, embers, { color: [color, accent, 0xffffff] });
      if (petals) this.spawnPetals(x, y, petals, { speedMax: 210, angleMin: -Math.PI, angleMax: 0 });
    }

    spawnRays(x, y, size = 260, color = 0xfff0be, life = 0.6) {
      const sp = this._makeSprite('vfx_rays', true);
      if (sp) { sp.tint = color; sp.width = size; sp.height = size; sp.position.set(x, y); sp.rotation = Math.random() * 6.28; }
      this.rays.push({ x, y, size, life, maxLife: life, sprite: sp, spin: (Math.random() < 0.5 ? -1 : 1) * 0.7 });
    }

    // ---------- GothicVania Biome Ambiance ----------
    spawnBiomeAmbient(dt, playerX, playerY, roomType) {
      this.ambientTimer -= dt;
      if (this.ambientTimer > 0) return;
      this.ambientTimer = 0.085;

      const x = playerX + (Math.random() - 0.5) * 1300;
      const y = playerY + (Math.random() - 0.5) * 700;
      const r = Math.random();
      if (roomType === 'boss') {
        if (r < 0.58) this.spawnEmbers(x, y + 220, 1, { color: [0xff9a44, 0xc86cff, 0xffe48a], speedMin: 22, speedMax: 65, lifeMin: 2.0, lifeMax: 3.4, gravity: -16, sizeMin: 3.5, sizeMax: 6 });
        else this.spawnSparkles(x, y, 1, { color: [0xb478ff, 0xffe6a8], lifeMin: 0.9, lifeMax: 1.6, sizeMin: 6, sizeMax: 10, speedMax: 12 });
      } else if (roomType === 'sky') {
        if (r < 0.5) this.spawnPetals(x - 620, y, 1, { color: [0xfff8dc, 0xa8e880, 0xffe6a4], speedMin: 48, speedMax: 96, angleMin: -0.25, angleMax: 0.25, gravity: 12, lifeMin: 3.0, lifeMax: 4.8, sizeMin: 4, sizeMax: 6.5 });
        else this.spawnSparkles(x, y, 1, { color: 0xffffff, lifeMin: 0.8, lifeMax: 1.4, sizeMin: 6, sizeMax: 10, speedMax: 14 });
      } else if (playerY > 1650 || roomType === 'cavern') {
        // Blood-moon crypt spectral wisps & drifting ash
        this.spawnParticles(x, y, 1, { color: [0xe860a8, 0x56dcff, 0xa86cff], speedMin: 8, speedMax: 24, gravity: -12, lifeMin: 2.0, lifeMax: 3.5, sizeMin: 2.0, sizeMax: 3.6, sway: 16 });
        if (r < 0.14) this.spawnSparkles(x, y, 1, { color: 0xff80c8, lifeMin: 0.7, lifeMax: 1.3, sizeMin: 6, sizeMax: 10, speedMax: 10 });
      } else if (roomType === 'arena') {
        this.spawnEmbers(x, y + 180, 1, { color: [0xffbe5c, 0xff7048], speedMin: 18, speedMax: 48, lifeMin: 1.6, lifeMax: 2.8, gravity: -14, sizeMin: 3, sizeMax: 5 });
      } else {
        // Twilight gothic village warm lantern embers & rose dusk ash
        if (r < 0.45) this.spawnPetals(x - 600, y, 1, { color: [0xe69890, 0xf2c8a0, 0x9b6884], speedMin: 32, speedMax: 72, angleMin: -0.2, angleMax: 0.28, gravity: 12, lifeMin: 3.2, lifeMax: 5.0, sizeMin: 3.5, sizeMax: 5.5 });
        else this.spawnParticles(x, y, 1, { color: [0xffdc94, 0xffa878, 0xffecc4], speedMin: 6, speedMax: 22, gravity: -10, lifeMin: 1.8, lifeMax: 3.2, sizeMin: 1.8, sizeMax: 3.0, sway: 12 });
      }
    }

    // ---------- 9-frame CC0 pixel-art sword slash crescent ----------
    // fx_slash faces RIGHT (+X) natively: angleDeg=0 -> right, 180 -> left, -90 -> up, 90 -> down
    spawnSlashArc(x, y, dir, angleDeg, radius, color = 0xfff0b0, voidAccent = false, follow = null) {
      const rad = (angleDeg * Math.PI) / 180;
      const scale = Math.max(1.55, (radius / 26));
      const frames = this._getFrames('fx_slash');
      const flipY = (angleDeg === 180 || dir < 0) ? -1 : 1;

      if (frames) {
        // Outer tinted aura crescent
        this.spawnAnimFx('fx_slash', x, y, {
          scaleX: scale * 1.12,
          scaleY: scale * 1.18,
          flipY,
          rotation: rad,
          duration: 0.27,
          tint: voidAccent ? 0xb850ff : 0x52dcff,
          alpha: 0.82,
          additive: true,
          follow,
          fadeOut: 0.2
        });
        // Bright crisp core blade arc (starts at frame 1 for instant snappy readability!)
        this.spawnAnimFx('fx_slash', x, y, {
          scaleX: scale,
          scaleY: scale * 1.02,
          flipY,
          rotation: rad,
          startFrame: 1,
          duration: 0.25,
          tint: color,
          alpha: 1.0,
          additive: true,
          follow,
          fadeOut: 0.18
        });
      } else {
        // Headless record for verification
        this.slashes.push({ x, y, life: 0.25, maxLife: 0.25, radius, angleDeg, color, follow, sprite: null, glow: null });
      }

      // Tiny crisp diamond glints along the sweeping edge
      const nx = Math.cos(rad), ny = Math.sin(rad);
      for (let i = 0; i < 4; i++) {
        const t = (i / 3 - 0.5) * 1.5;
        const px = x + nx * radius * 0.72 - ny * t * radius * 0.55;
        const py = y + ny * radius * 0.72 + nx * t * radius * 0.55;
        this.spawnSparkles(px, py, 1, { color: [0xffffff, color], sizeMin: 7, sizeMax: 12, speedMax: 55, lifeMin: 0.18, lifeMax: 0.35 });
      }
    }

    // ---------- Alucard-style tinted pixel-art silhouette afterimage ----------
    spawnAfterimage(x, y, w, h, facing, color = 0x56dcff, snapshot = null) {
      let sp = null;
      if (snapshot && snapshot.texture && snapshot.texture.width > 1) {
        sp = this._makeAnimSprite(snapshot.texture, true);
        sp.position.set(snapshot.x, snapshot.y);
        sp.anchor.set(snapshot.anchorX, snapshot.anchorY);
        sp.scale.set(snapshot.scaleX, snapshot.scaleY);
        sp.rotation = snapshot.rotation;
        sp.tint = color;
        sp.alpha = 0.58;
      } else {
        sp = this._makeSprite('vfx_streak', true);
        if (sp) {
          sp.tint = color; sp.width = 76; sp.height = h * 0.65; sp.alpha = 0.5;
          sp.scale.x = Math.abs(sp.scale.x) * (facing >= 0 ? 1 : -1);
          sp.position.set(x + w / 2 - facing * 24, y + h / 2);
        }
      }
      this.afterimages.push({ x, y, w, h, facing, color, life: 0.24, maxLife: 0.24, sprite: sp });
    }

    spawnRing(x, y, maxRadius, color = 0xf0cf86, duration = 0.32, squash = 1) {
      const sp = this._makeSprite('vfx_ring', true);
      if (sp) { sp.tint = color; sp.position.set(x, y); sp.width = 12; sp.height = 12 * squash; }
      this.rings.push({ x, y, maxRadius, color, life: duration, maxLife: duration, sprite: sp, squash });
    }

    update(dt, level = null) {
      if (this.shakeTime > 0) {
        this.shakeTime = Math.max(0, this.shakeTime - dt);
        if (this.shakeTime === 0) this.shakeIntensity = 0;
      }
      if (this.flashTime > 0) {
        this.flashTime = Math.max(0, this.flashTime - dt);
        if (this.flashTime === 0) this.flashAlpha = 0;
      }

      // Animated pixel VFX sheets
      for (let i = this.animFx.length - 1; i >= 0; i--) {
        const fx = this.animFx[i];
        fx.life -= dt;
        if (fx.life <= 0) {
          this._release(fx.sprite);
          this.animFx.splice(i, 1);
          continue;
        }
        if (fx.follow && fx.follow.target) {
          const tgt = fx.follow.target;
          fx.x = tgt.x + (tgt.w || 0) * 0.5 + (fx.follow.offsetX || 0);
          fx.y = tgt.y + (tgt.h || 0) * 0.5 + (fx.follow.offsetY || 0);
        } else {
          fx.x += fx.vx * dt;
          fx.y += fx.vy * dt;
        }
        if (fx.sprite && fx.frames) {
          const t = 1 - fx.life / fx.maxLife;
          const idx = fx.start + Math.min(fx.count - 1, Math.floor(t * fx.count));
          const tex = fx.frames[idx];
          if (tex && fx.sprite.texture !== tex) fx.sprite.texture = tex;
          fx.sprite.position.set(fx.x, fx.y);
          const fadeStart = 1 - fx.fadeOut;
          fx.sprite.alpha = (fx.fadeOut > 0 && t > fadeStart)
            ? fx.alpha * (1 - (t - fadeStart) / fx.fadeOut)
            : fx.alpha;
        }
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
          s.sprite.width = SG.clamp(spd * 0.045, 5, 18);
          s.sprite.height = 3;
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
            if (Math.abs(d.vy) > 170 && d.bounces < 2) this.spawnSmoke(d.x, box.y, 1, { size: 18, alpha: 0.35, lifeMin: 0.22, lifeMax: 0.38 });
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
        const sz = Math.max(2, m.size * (1 + (m.sizeEnd - 1) * t) * (m.twinkle ? 0.7 + 0.3 * Math.sin(m.swayPhase * 5) : 1));
        const sp = m.sprite;
        sp.position.set(m.x, m.y);
        sp.alpha = a;
        if (m.alignVelocity) {
          sp.rotation = Math.atan2(m.vy, m.vx);
          sp.width = sz * m.stretch; sp.height = sz;
        } else {
          sp.rotation += m.spin * dt;
          sp.width = sz; sp.height = sz;
        }
      }

      for (let i = this.smokes.length - 1; i >= 0; i--) {
        const m = this.smokes[i];
        m.life -= dt;
        if (m.life <= 0) { this._release(m.sprite); this.smokes.splice(i, 1); continue; }
        m.vx *= Math.pow(0.91, dt * 60);
        m.x += m.vx * dt; m.y += m.vy * dt;
        if (m.sprite) {
          const t = 1 - m.life / m.maxLife;
          const sz = m.size * (0.9 + t * 0.8);
          m.sprite.width = sz; m.sprite.height = sz;
          m.sprite.alpha = (1 - t) * m.alpha;
          m.sprite.position.set(m.x, m.y);
        }
      }

      for (let i = this.flares.length - 1; i >= 0; i--) {
        const f = this.flares[i];
        f.life -= dt;
        if (f.life <= 0) { this._release(f.sprite); this._release(f.glow); this.flares.splice(i, 1); continue; }
        const t = f.life / f.maxLife;
        if (f.glow) { f.glow.alpha = t * 0.72; const gz = f.baseSize * (0.75 + (1 - t) * 0.85); f.glow.width = gz; f.glow.height = gz; }
      }

      for (let i = this.glints.length - 1; i >= 0; i--) {
        const gl = this.glints[i];
        gl.life -= dt;
        if (gl.life <= 0) { this._release(gl.rune); this._release(gl.flare); this.glints.splice(i, 1); continue; }
        const t = 1 - gl.life / gl.maxLife;
        if (gl.rune) { gl.rune.rotation += dt * 6; const sz = 28 + t * 40; gl.rune.width = sz; gl.rune.height = sz; gl.rune.alpha = 1 - t; }
        if (gl.flare) { const sz = Math.max(6, (1 - Math.abs(t - 0.3)) * 34); gl.flare.width = sz; gl.flare.height = sz; gl.flare.alpha = 1 - t; }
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
        if (s.follow && s.follow.target) {
          const tgt = s.follow.target;
          s.x = tgt.x + (tgt.w || 0) * 0.5 + (s.follow.offsetX || 0);
          s.y = tgt.y + (tgt.h || 0) * 0.5 + (s.follow.offsetY || 0);
        }
      }

      for (let i = this.afterimages.length - 1; i >= 0; i--) {
        const a = this.afterimages[i];
        a.life -= dt;
        if (a.life <= 0) { this._release(a.sprite); this.afterimages.splice(i, 1); continue; }
        if (a.sprite) a.sprite.alpha = 0.56 * (a.life / a.maxLife);
      }

      for (let i = this.rings.length - 1; i >= 0; i--) {
        const r = this.rings[i];
        r.life -= dt;
        if (r.life <= 0) { this._release(r.sprite); this.rings.splice(i, 1); continue; }
        if (r.sprite) {
          const t = 1 - r.life / r.maxLife;
          const ease = 1 - Math.pow(1 - t, 3);
          const rad = 8 + (r.maxRadius - 8) * ease;
          r.sprite.width = rad * 2.4; r.sprite.height = rad * 2.4 * r.squash;
          r.sprite.alpha = (1 - t) * 0.92;
        }
      }

      for (let i = this.rays.length - 1; i >= 0; i--) {
        const r = this.rays[i];
        r.life -= dt;
        if (r.life <= 0) { this._release(r.sprite); this.rays.splice(i, 1); continue; }
        if (r.sprite) {
          const t = 1 - r.life / r.maxLife;
          r.sprite.rotation += r.spin * dt;
          const sz = r.size * (0.65 + 0.55 * Math.sqrt(t));
          r.sprite.width = sz; r.sprite.height = sz;
          r.sprite.alpha = Math.sin(Math.PI * Math.min(1, t * 1.08)) * 0.85;
        }
      }
    }

    getShakeOffset() {
      if (this.shakeTime <= 0 || this.shakeIntensity <= 0) return { x: 0, y: 0 };
      const mag = this.shakeIntensity;
      return { x: (Math.random() * 2 - 1) * mag, y: (Math.random() * 2 - 1) * mag };
    }

    syncPixi(player, time = 0) {
      for (const fx of this.animFx) {
        if (fx.follow && fx.follow.target) {
          const tgt = fx.follow.target;
          fx.x = tgt.x + (tgt.w || 0) * 0.5 + (fx.follow.offsetX || 0);
          fx.y = tgt.y + (tgt.h || 0) * 0.5 + (fx.follow.offsetY || 0);
          if (fx.sprite) fx.sprite.position.set(fx.x, fx.y);
        }
      }
      const g = this.gfx;
      g.clear();

      // Headless fallbacks
      for (const r of this.rings) {
        if (r.sprite) continue;
        const t = 1 - r.life / r.maxLife;
        g.lineStyle(3 * (1 - t) + 1, r.color, (1 - t) * 0.9);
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
        g.drawRect(p.x - p.size * 0.5, p.y - p.size * 0.5, p.size, p.size);
        g.endFill();
      }

      // Sacred Aegis Aura when Invincibility Mode (A) is active
      const godOn = !!(player && player.godMode);
      if (godOn && !this.godRune && this._hasTex('vfx_rune_circle')) {
        this.godGlow = this._makeSprite('vfx_glow', true);
        this.godRune = this._makeSprite('vfx_rune_circle', true);
      }
      if (godOn) {
        const cx = player.x + player.w / 2, cy = player.y + player.h / 2 - 4;
        const pulse = 1 + 0.06 * Math.sin(time * 5.2);
        if (this.godGlow) {
          this.godGlow.position.set(cx, cy);
          this.godGlow.width = 112 * pulse; this.godGlow.height = 112 * pulse;
          this.godGlow.tint = 0xffe070;
          this.godGlow.alpha = 0.24 + 0.08 * Math.sin(time * 6.5);
        }
        if (this.godRune) {
          this.godRune.position.set(cx, cy + 2);
          this.godRune.rotation = -time * 1.4;
          this.godRune.width = 76 * pulse; this.godRune.height = 76 * pulse;
          this.godRune.tint = 0xffe27a;
          this.godRune.alpha = 0.36 + 0.12 * Math.sin(time * 5.2);
        }
        // Subtle 2 orbiting golden shield pips
        for (let k = 0; k < 2; k++) {
          const a = time * 3.8 + k * Math.PI;
          const ox = cx + Math.cos(a) * 32, oy = cy + Math.sin(a) * 34;
          g.beginFill(0xfff4c2, 0.92);
          g.drawRect(ox - 2, oy - 2, 4, 4);
          g.endFill();
        }
      } else if (this.godRune || this.godGlow) {
        this._release(this.godRune); this._release(this.godGlow);
        this.godRune = null; this.godGlow = null;
      }

      // Sacred Heal Rune Circle (C key channeling)
      const healing = !!(player && player.healing);
      if (healing && !this.healRune && this._hasTex('vfx_rune_circle')) {
        this.healGlow = this._makeSprite('vfx_glow', true);
        this.healRune = this._makeSprite('vfx_rune_circle', true);
      }
      if (healing) {
        const cx = player.x + player.w / 2, cy = player.y + player.h / 2;
        const progress = 1 - player.healTimer / SG.CONST.PLAYER.HEAL_DURATION;
        if (this.healRune) {
          this.healRune.position.set(cx, cy + 2);
          this.healRune.rotation += 0.05;
          const sz = 74 + progress * 48;
          this.healRune.width = sz; this.healRune.height = sz;
          this.healRune.tint = 0xffd77a;
          this.healRune.alpha = 0.65 + 0.32 * progress;
        }
        if (this.healGlow) {
          this.healGlow.position.set(cx, cy);
          const gz = 115 + progress * 75;
          this.healGlow.width = gz; this.healGlow.height = gz;
          this.healGlow.tint = 0xfff0be;
          this.healGlow.alpha = 0.38 + 0.34 * progress;
        }
        g.lineStyle(3, 0xfff0b2, 0.95);
        g.arc(cx, cy, 48, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * progress);
        g.lineStyle(0);
      } else if (this.healRune || this.healGlow) {
        this._release(this.healRune); this._release(this.healGlow);
        this.healRune = null; this.healGlow = null;
      }

      // Screen-space dramatic flash (boss death blow / final shatter)
      const fg = this.screenFlashGfx;
      fg.clear();
      if (this.flashTime > 0 && this.flashAlpha > 0.005) {
        const k = SG.clamp(this.flashTime / this.flashDuration, 0, 1);
        fg.beginFill(this.flashColor, this.flashAlpha * k * k);
        fg.drawRect(0, 0, SG.CONST.VIEW_W, SG.CONST.VIEW_H);
        fg.endFill();
      }
    }
  }

  SG.Effects = Effects;
})(window);
