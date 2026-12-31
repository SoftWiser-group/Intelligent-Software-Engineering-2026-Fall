(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  function lerp(a, b, t) { return a + (b - a) * t; }

  class Bone {
    constructor(name, opts = {}) {
      this.name = name;
      this.container = new PIXI.Container();
      this.restX = opts.x || 0;
      this.restY = opts.y || 0;
      this.restRot = opts.rot || 0;
      this.restSX = opts.sx !== undefined ? opts.sx : 1;
      this.restSY = opts.sy !== undefined ? opts.sy : 1;
      this.x = this.restX; this.y = this.restY; this.rot = this.restRot;
      this.sx = this.restSX; this.sy = this.restSY;

      this.sprite = null;
      if (opts.texture) {
        this.sprite = new PIXI.Sprite(opts.texture);
        this.sprite.anchor.set(opts.ax !== undefined ? opts.ax : 0.5, opts.ay !== undefined ? opts.ay : 0.5);
        if (opts.w && opts.h) { this.sprite.width = opts.w; this.sprite.height = opts.h; }
        this.container.addChild(this.sprite);
      }
      this.applyTransform();
    }

    addChildBone(childBone) { this.container.addChild(childBone.container); return childBone; }
    applyTransform() {
      this.container.position.set(this.x, this.y);
      this.container.rotation = this.rot;
      this.container.scale.set(this.sx, this.sy);
    }
  }

  class SkeletonRig {
    constructor(baseScale = 1, footY = 0) {
      this.root = new PIXI.Container();
      this.baseScale = baseScale;
      this.footY = footY;
      this.bones = {};
      this.animations = {};
      this.currentAnim = null;
      this.animTime = 0;
      this.blendTime = 0;
      this.blendElapsed = 0;
      this.fromPose = {};
      this.facing = 1;
    }

    addBone(name, parentName, opts = {}) {
      const bone = new Bone(name, opts);
      this.bones[name] = bone;
      if (parentName && this.bones[parentName]) this.bones[parentName].addChildBone(bone);
      else this.root.addChild(bone.container);
      return bone;
    }

    addAnimation(name, def) { this.animations[name] = def; }
    setFacing(dir) {
      this.facing = dir >= 0 ? 1 : -1;
      this.root.scale.x = this.facing * this.baseScale;
      this.root.scale.y = this.baseScale;
    }
    setTint(tintHex) { for (const b of Object.values(this.bones)) { if (b.sprite) b.sprite.tint = tintHex; } }
    // Place the rig so its feet stay on the hitbox bottom even when the visual model is scaled up
    placeAt(x, y) { this.root.position.set(x, y + this.footY * (1 - this.baseScale)); }

    play(name, blendDuration = 0.08, forceRestart = false) {
      if (!this.animations[name]) return;
      if (this.currentAnim === name && !forceRestart) return;
      this.fromPose = {};
      for (const [bName, bone] of Object.entries(this.bones)) {
        this.fromPose[bName] = { x: bone.x, y: bone.y, rot: bone.rot, sx: bone.sx, sy: bone.sy };
      }
      this.currentAnim = name;
      this.animTime = 0;
      this.blendTime = Math.max(0.001, blendDuration);
      this.blendElapsed = 0;
    }

    _sampleTrack(keys, tNorm) {
      if (!keys || keys.length === 0) return {};
      if (keys.length === 1 || tNorm <= keys[0].t) return keys[0];
      const last = keys[keys.length - 1];
      if (tNorm >= last.t) return last;
      for (let i = 0; i < keys.length - 1; i++) {
        const k0 = keys[i], k1 = keys[i + 1];
        if (tNorm >= k0.t && tNorm <= k1.t) {
          const u = (tNorm - k0.t) / Math.max(0.0001, k1.t - k0.t);
          const s = u * u * (3 - 2 * u);
          return {
            x: lerp(k0.x || 0, k1.x || 0, s),
            y: lerp(k0.y || 0, k1.y || 0, s),
            rot: lerp(k0.rot || 0, k1.rot || 0, s),
            sx: lerp(k0.sx !== undefined ? k0.sx : 1, k1.sx !== undefined ? k1.sx : 1, s),
            sy: lerp(k0.sy !== undefined ? k0.sy : 1, k1.sy !== undefined ? k1.sy : 1, s)
          };
        }
      }
      return last;
    }

    update(dt) {
      const anim = this.animations[this.currentAnim];
      if (!anim) return;
      this.animTime += dt;
      const dur = Math.max(0.01, anim.duration || 1);
      const tNorm = anim.loop !== false ? (this.animTime % dur) / dur : Math.min(1, this.animTime / dur);
      this.blendElapsed = Math.min(this.blendTime, this.blendElapsed + dt);
      const blendT = this.blendTime > 0 ? this.blendElapsed / this.blendTime : 1;

      for (const [bName, bone] of Object.entries(this.bones)) {
        const track = anim.tracks && anim.tracks[bName];
        const sample = track ? this._sampleTrack(track, tNorm) : {};
        const targetX = bone.restX + (sample.x || 0);
        const targetY = bone.restY + (sample.y || 0);
        const targetRot = bone.restRot + (sample.rot || 0);
        const targetSX = bone.restSX * (sample.sx !== undefined ? sample.sx : 1);
        const targetSY = bone.restSY * (sample.sy !== undefined ? sample.sy : 1);

        if (blendT < 1 && this.fromPose[bName]) {
          const fp = this.fromPose[bName];
          bone.x = lerp(fp.x, targetX, blendT);
          bone.y = lerp(fp.y, targetY, blendT);
          bone.rot = lerp(fp.rot, targetRot, blendT);
          bone.sx = lerp(fp.sx, targetSX, blendT);
          bone.sy = lerp(fp.sy, targetSY, blendT);
        } else {
          bone.x = targetX; bone.y = targetY; bone.rot = targetRot; bone.sx = targetSX; bone.sy = targetSY;
        }
        bone.applyTransform();
      }
    }
  }

  // === 1. Iconic Small Magic 5-Bone Meadow Staff Wizard ===
  SG.createPlayerRig = function (assets) {
    const rig = new SkeletonRig(1.3, 26);
    const P = assets.parts;

    rig.addBone('torsoLegs', null, { x: 0, y: 26, texture: P.hero_torso_legs, ax: 0.5, ay: 1.0, w: 26, h: 46 });
    rig.addBone('cloak', 'torsoLegs', { x: -4, y: -40, texture: P.hero_cloak, ax: 0.85, ay: 0.25, w: 34, h: 20 });
    rig.addBone('offhandArm', 'torsoLegs', { x: -5, y: -36, texture: P.hero_offhand_arm, ax: 0.14, ay: 0.25, w: 28, h: 16 });
    rig.addBone('head', 'torsoLegs', { x: 2, y: -42, texture: P.hero_head, ax: 0.48, ay: 0.65, w: 23, h: 33 });
    rig.addBone('weaponArm', 'torsoLegs', { x: 4, y: -36, texture: P.hero_weapon_arm, ax: 0.24, ay: 0.16, w: 52, h: 54 });

    rig.addAnimation('idle', {
      duration: 1.35, loop: true,
      tracks: {
        torsoLegs: [{ t: 0, y: 0, sy: 1 }, { t: 0.5, y: -2, sy: 1.03 }, { t: 1, y: 0, sy: 1 }],
        head: [{ t: 0, rot: -0.04 }, { t: 0.5, rot: 0.05 }, { t: 1, rot: -0.04 }],
        cloak: [{ t: 0, rot: 0.08 }, { t: 0.5, rot: 0.22 }, { t: 1, rot: 0.08 }],
        offhandArm: [{ t: 0, rot: 0.35 }, { t: 0.5, rot: 0.46 }, { t: 1, rot: 0.35 }],
        weaponArm: [{ t: 0, rot: -0.08 }, { t: 0.5, rot: 0.04 }, { t: 1, rot: -0.08 }]
      }
    });
    rig.addAnimation('sit', {
      duration: 1.8, loop: true,
      tracks: {
        torsoLegs: [{ t: 0, y: 6, sy: 0.88, rot: -0.05 }, { t: 0.5, y: 5, sy: 0.9, rot: -0.03 }, { t: 1, y: 6, sy: 0.88, rot: -0.05 }],
        head: [{ t: 0, rot: 0.14 }, { t: 0.5, rot: 0.2 }, { t: 1, rot: 0.14 }],
        offhandArm: [{ t: 0, rot: 0.55 }, { t: 1, rot: 0.55 }],
        weaponArm: [{ t: 0, rot: 0.38 }, { t: 1, rot: 0.38 }]
      }
    });
    rig.addAnimation('run', {
      duration: 0.34, loop: true,
      tracks: {
        torsoLegs: [{ t: 0, rot: 0.22, y: -1, sx: 1.05, sy: 0.96 }, { t: 0.5, rot: 0.26, y: 2, sx: 0.98, sy: 1.03 }, { t: 1, rot: 0.22, y: -1, sx: 1.05, sy: 0.96 }],
        head: [{ t: 0, rot: -0.16 }, { t: 1, rot: -0.16 }],
        cloak: [{ t: 0, rot: 0.56, sx: 1.25 }, { t: 0.5, rot: 0.78, sx: 1.38 }, { t: 1, rot: 0.56, sx: 1.25 }],
        offhandArm: [{ t: 0, rot: -0.45 }, { t: 0.5, rot: 0.52 }, { t: 1, rot: -0.45 }],
        weaponArm: [{ t: 0, rot: 0.24 }, { t: 0.5, rot: 0.36 }, { t: 1, rot: 0.24 }]
      }
    });
    rig.addAnimation('jump', {
      duration: 0.28, loop: false,
      tracks: {
        torsoLegs: [{ t: 0, sy: 1.14, sx: 0.88 }, { t: 1, sy: 1.02, sx: 0.98 }],
        cloak: [{ t: 0, rot: 0.2 }, { t: 1, rot: 0.38 }],
        offhandArm: [{ t: 0, rot: -0.6 }, { t: 1, rot: -0.3 }]
      }
    });
    rig.addAnimation('doubleJump', {
      duration: 0.28, loop: false,
      tracks: {
        torsoLegs: [{ t: 0, rot: -0.28, sy: 0.92 }, { t: 0.5, rot: 0.22, sy: 1.12 }, { t: 1, rot: 0.04, sy: 1 }],
        cloak: [{ t: 0, rot: 0.95, sx: 1.48 }, { t: 1, rot: 0.35, sx: 1.1 }],
        weaponArm: [{ t: 0, rot: -0.8 }, { t: 1, rot: 0.1 }]
      }
    });
    rig.addAnimation('fall', {
      duration: 0.45, loop: true,
      tracks: {
        torsoLegs: [{ t: 0, rot: -0.06, sy: 1.05 }, { t: 1, rot: -0.06, sy: 1.05 }],
        cloak: [{ t: 0, rot: 0.65, sx: 1.15 }, { t: 0.5, rot: 0.82, sx: 1.26 }, { t: 1, rot: 0.65, sx: 1.15 }],
        offhandArm: [{ t: 0, rot: -0.4 }, { t: 1, rot: -0.3 }]
      }
    });
    rig.addAnimation('glide', {
      duration: 0.52, loop: true,
      tracks: {
        torsoLegs: [{ t: 0, y: -2, rot: -0.04 }, { t: 0.5, y: 2, rot: 0.04 }, { t: 1, y: -2, rot: -0.04 }],
        cloak: [{ t: 0, rot: 1.25, sx: 1.82, sy: 1.15 }, { t: 0.5, rot: 1.38, sx: 1.96, sy: 1.22 }, { t: 1, rot: 1.25, sx: 1.82, sy: 1.15 }],
        offhandArm: [{ t: 0, rot: -0.95 }, { t: 0.5, rot: -0.82 }, { t: 1, rot: -0.95 }],
        weaponArm: [{ t: 0, rot: -0.65 }, { t: 0.5, rot: -0.52 }, { t: 1, rot: -0.65 }]
      }
    });
    rig.addAnimation('wallSlide', {
      duration: 0.4, loop: true,
      tracks: {
        torsoLegs: [{ t: 0, rot: -0.16, x: -3 }, { t: 1, rot: -0.16, x: -3 }],
        offhandArm: [{ t: 0, rot: -1.1 }, { t: 1, rot: -1.1 }],
        weaponArm: [{ t: 0, rot: -0.95 }, { t: 1, rot: -0.95 }]
      }
    });
    rig.addAnimation('dash', {
      duration: 0.16, loop: false,
      tracks: {
        torsoLegs: [{ t: 0, rot: 0.48, sx: 1.18, sy: 0.86 }, { t: 1, rot: 0.34, sx: 1.08, sy: 0.94 }],
        cloak: [{ t: 0, rot: 0.95, sx: 1.6 }, { t: 1, rot: 0.75, sx: 1.3 }],
        offhandArm: [{ t: 0, rot: 0.9 }, { t: 1, rot: 0.6 }],
        weaponArm: [{ t: 0, rot: 0.45, x: 4 }, { t: 1, rot: 0.25, x: 2 }]
      }
    });
    rig.addAnimation('slashFront', {
      duration: 0.18, loop: false,
      tracks: {
        torsoLegs: [{ t: 0, rot: -0.14 }, { t: 0.35, rot: 0.32, x: 5 }, { t: 1, rot: 0.04, x: 0 }],
        offhandArm: [{ t: 0, rot: 0.4 }, { t: 0.35, rot: -0.75 }, { t: 1, rot: 0.2 }],
        weaponArm: [{ t: 0, rot: -1.25 }, { t: 0.35, rot: 0.15, x: 8, sx: 1.24, sy: 1.12 }, { t: 1, rot: 0.22, x: 0 }]
      }
    });
    rig.addAnimation('slashUp', {
      duration: 0.18, loop: false,
      tracks: {
        torsoLegs: [{ t: 0, rot: 0.08 }, { t: 0.35, rot: -0.22, y: -4 }, { t: 1, rot: 0, y: 0 }],
        offhandArm: [{ t: 0, rot: 0.2 }, { t: 0.35, rot: -0.8 }, { t: 1, rot: 0.1 }],
        weaponArm: [{ t: 0, rot: -0.6 }, { t: 0.35, rot: -1.65, y: -8, sx: 1.22 }, { t: 1, rot: -0.75, y: 0 }]
      }
    });
    rig.addAnimation('slashDown', {
      duration: 0.18, loop: false,
      tracks: {
        torsoLegs: [{ t: 0, rot: -0.08 }, { t: 0.35, rot: 0.24, y: 4 }, { t: 1, rot: 0, y: 0 }],
        offhandArm: [{ t: 0, rot: -0.5 }, { t: 0.35, rot: -1.0 }, { t: 1, rot: -0.3 }],
        weaponArm: [{ t: 0, rot: 0.3 }, { t: 0.35, rot: 1.28, y: 6, sx: 1.22 }, { t: 1, rot: 0.65, y: 0 }]
      }
    });
    rig.addAnimation('heal', {
      duration: 0.85, loop: false,
      tracks: {
        torsoLegs: [{ t: 0, y: 0, sx: 0.94, sy: 0.94 }, { t: 0.5, y: -4, sx: 0.88, sy: 0.96 }, { t: 0.85, y: -5, sx: 0.86, sy: 0.98 }, { t: 1, y: -7, sx: 1.14, sy: 1.08 }],
        head: [{ t: 0, rot: -0.18 }, { t: 0.85, rot: -0.25 }, { t: 1, rot: 0.08 }],
        cloak: [{ t: 0, rot: -0.15, sx: 1.1 }, { t: 0.82, rot: -0.25, sx: 1.2 }, { t: 1, rot: 0.85, sx: 1.5 }],
        offhandArm: [{ t: 0, rot: -1.0 }, { t: 0.85, rot: -1.25 }, { t: 1, rot: 0.2 }],
        weaponArm: [{ t: 0, rot: -1.1 }, { t: 0.85, rot: -1.32 }, { t: 1, rot: 0.05 }]
      }
    });
    rig.addAnimation('hurt', {
      duration: 0.25, loop: false,
      tracks: { torsoLegs: [{ t: 0, rot: -0.42, x: -4 }, { t: 1, rot: -0.08, x: 0 }], head: [{ t: 0, rot: -0.28 }, { t: 1, rot: 0 }] }
    });
    rig.play('idle', 0.01);
    return rig;
  };

  // === 2. Monster 1: 巨石魔像卫 (Monolith Golem) — Raised Stone-Club Slam & Charge ===
  SG.createWalkerRig = function (assets) {
    const rig = new SkeletonRig(1.22, 18);
    const P = assets.parts;

    rig.addBone('carapace', null, { x: -2, y: 18, texture: P.walker_carapace, ax: 0.5, ay: 0.96, w: 40, h: 42 });
    rig.addBone('headHorn', 'carapace', { x: 8, y: -24, texture: P.walker_head_horn, ax: 0.35, ay: 0.72, w: 26, h: 25 });
    rig.addBone('frontClawArm', 'carapace', { x: 10, y: -18, texture: P.walker_front_claw, ax: 0.24, ay: 0.72, w: 42, h: 24 });

    rig.addAnimation('patrol', {
      duration: 0.48, loop: true,
      tracks: {
        carapace: [{ t: 0, y: 0, rot: 0 }, { t: 0.5, y: -2.5, rot: 0.04 }, { t: 1, y: 0, rot: 0 }],
        headHorn: [{ t: 0, rot: 0.04 }, { t: 0.5, rot: -0.06 }, { t: 1, rot: 0.04 }],
        frontClawArm: [{ t: 0, rot: -0.14 }, { t: 0.5, rot: 0.16 }, { t: 1, rot: -0.14 }]
      }
    });
    rig.addAnimation('windupSlam', {
      duration: 0.48, loop: false,
      tracks: {
        carapace: [{ t: 0, rot: 0 }, { t: 0.45, rot: -0.34, x: -5, y: -2 }, { t: 1, rot: -0.42, x: -7, y: -3 }],
        headHorn: [{ t: 0, rot: 0 }, { t: 1, rot: -0.52 }],
        frontClawArm: [{ t: 0, rot: -0.2 }, { t: 0.45, rot: -1.35, y: -4 }, { t: 1, rot: -1.48, y: -6, sx: 1.15, sy: 1.15 }]
      }
    });
    rig.addAnimation('slamStrike', {
      duration: 0.22, loop: false,
      tracks: {
        carapace: [{ t: 0, rot: -0.2 }, { t: 0.45, rot: 0.34, x: 9, y: 2 }, { t: 1, rot: 0.18, x: 5 }],
        headHorn: [{ t: 0, rot: -0.3 }, { t: 0.45, rot: 0.42 }, { t: 1, rot: 0.22 }],
        frontClawArm: [{ t: 0, rot: -1.2 }, { t: 0.45, rot: 0.78, sx: 1.22 }, { t: 1, rot: 0.45 }]
      }
    });
    rig.addAnimation('windupUppercut', {
      duration: 0.42, loop: false,
      tracks: {
        carapace: [{ t: 0, y: 0, sy: 1 }, { t: 1, y: 6, sy: 0.85, sx: 1.12, rot: 0.16 }],
        headHorn: [{ t: 0, rot: 0 }, { t: 1, rot: 0.56 }],
        frontClawArm: [{ t: 0, rot: 0 }, { t: 1, rot: 0.48 }]
      }
    });
    rig.addAnimation('uppercutCharge', {
      duration: 0.24, loop: true,
      tracks: {
        carapace: [{ t: 0, rot: -0.18, x: 6, sy: 1.08 }, { t: 1, rot: -0.24, x: 8, sy: 1.08 }],
        headHorn: [{ t: 0, rot: -0.98, sx: 1.2 }, { t: 1, rot: -1.08, sx: 1.2 }],
        frontClawArm: [{ t: 0, rot: -0.85 }, { t: 1, rot: -0.95 }]
      }
    });
    rig.addAnimation('recover', {
      duration: 0.55, loop: true,
      tracks: { carapace: [{ t: 0, rot: 0.12 }, { t: 0.5, rot: 0.06 }, { t: 1, rot: 0.12 }], headHorn: [{ t: 0, rot: 0.18 }, { t: 1, rot: 0.18 }] }
    });
    rig.addAnimation('stagger', {
      duration: 0.35, loop: true,
      tracks: {
        carapace: [{ t: 0, rot: -0.32, x: -3 }, { t: 0.5, rot: -0.22, x: -1 }, { t: 1, rot: -0.32, x: -3 }],
        headHorn: [{ t: 0, rot: -0.45 }, { t: 1, rot: -0.35 }],
        frontClawArm: [{ t: 0, rot: -0.85 }, { t: 1, rot: -0.65 }]
      }
    });
    rig.play('patrol', 0.01);
    return rig;
  };

  // === 3. Monster 2: 荆棘凝视株 (Gaze Briar-Idol) — Cock-Back Medallion Eye Head & Swell ===
  SG.createSpitterRig = function (assets) {
    const rig = new SkeletonRig(1.22, 24);
    const P = assets.parts;

    rig.addBone('stalkBase', null, { x: 0, y: 24, texture: P.spitter_stalk_base, ax: 0.5, ay: 0.96, w: 34, h: 38 });
    rig.addBone('orbHead', 'stalkBase', { x: 0, y: -32, texture: P.spitter_orb_head, ax: 0.5, ay: 0.72, w: 34, h: 34 });

    rig.addAnimation('idle', {
      duration: 1.0, loop: true,
      tracks: {
        stalkBase: [{ t: 0, sy: 1 }, { t: 0.5, sy: 1.06 }, { t: 1, sy: 1 }],
        orbHead: [{ t: 0, rot: -0.05 }, { t: 0.5, rot: 0.06, sx: 1.06, sy: 1.06 }, { t: 1, rot: -0.05 }]
      }
    });
    rig.addAnimation('windupVolley', {
      duration: 0.52, loop: false,
      tracks: {
        stalkBase: [{ t: 0, rot: 0, sy: 1 }, { t: 1, rot: -0.44, sy: 0.9, sx: 1.1 }],
        orbHead: [{ t: 0, rot: 0, sx: 1, sy: 1 }, { t: 1, rot: -0.72, sx: 1.32, sy: 1.32 }]
      }
    });
    rig.addAnimation('spitSnap', {
      duration: 0.22, loop: false,
      tracks: {
        stalkBase: [{ t: 0, rot: -0.35 }, { t: 0.5, rot: 0.42, sy: 1.12 }, { t: 1, rot: 0.1 }],
        orbHead: [{ t: 0, rot: -0.5 }, { t: 0.5, rot: 0.65, sx: 0.88, sy: 1.15 }, { t: 1, rot: 0.1 }]
      }
    });
    rig.addAnimation('windupRetreat', {
      duration: 0.34, loop: false,
      tracks: { stalkBase: [{ t: 0, sy: 1 }, { t: 1, sy: 0.74, sx: 1.22 }], orbHead: [{ t: 0, y: 0 }, { t: 1, y: 4, sx: 1.2 }] }
    });
    rig.addAnimation('recover', {
      duration: 0.45, loop: true,
      tracks: { stalkBase: [{ t: 0, rot: 0.08 }, { t: 1, rot: 0 }] }
    });
    rig.play('idle', 0.01);
    return rig;
  };

  // === 4. Monster 3: 风车狮鹫枭 (Meadow Gale-Griffin) — Articulated Dual Painted Wings ===
  SG.createSwooperRig = function (assets) {
    const rig = new SkeletonRig(1.2, 0);
    const P = assets.parts;

    rig.addBone('body', null, { x: 0, y: 0, texture: P.swooper_body, ax: 0.5, ay: 0.48, w: 28, h: 48 });
    rig.addBone('wingL', 'body', { x: -4, y: -8, texture: P.swooper_wing_l, ax: 0.88, ay: 0.52, w: 38, h: 56 });
    rig.addBone('wingR', 'body', { x: 6, y: -8, texture: P.swooper_wing_r, ax: 0.12, ay: 0.52, w: 30, h: 52 });

    rig.addAnimation('hover', {
      duration: 0.36, loop: true,
      tracks: {
        body: [{ t: 0, y: -2 }, { t: 0.5, y: 2 }, { t: 1, y: -2 }],
        wingL: [{ t: 0, rot: -0.65 }, { t: 0.5, rot: 0.55 }, { t: 1, rot: -0.65 }],
        wingR: [{ t: 0, rot: 0.65 }, { t: 0.5, rot: -0.55 }, { t: 1, rot: 0.65 }]
      }
    });
    rig.addAnimation('windupSwoop', {
      duration: 0.46, loop: false,
      tracks: {
        body: [{ t: 0, rot: 0 }, { t: 1, rot: -0.45, y: -5 }],
        wingL: [{ t: 0, rot: -0.4 }, { t: 1, rot: -1.18, sx: 1.18 }],
        wingR: [{ t: 0, rot: 0.4 }, { t: 1, rot: 1.15, sx: 1.18 }]
      }
    });
    rig.addAnimation('swoopDive', {
      duration: 0.18, loop: true,
      tracks: {
        body: [{ t: 0, rot: 0.52, sx: 1.14 }, { t: 1, rot: 0.52, sx: 1.14 }],
        wingL: [{ t: 0, rot: 0.62 }, { t: 0.5, rot: 0.82 }, { t: 1, rot: 0.62 }],
        wingR: [{ t: 0, rot: -0.62 }, { t: 0.5, rot: -0.82 }, { t: 1, rot: -0.62 }]
      }
    });
    rig.addAnimation('brakeRecover', {
      duration: 0.55, loop: true,
      tracks: {
        body: [{ t: 0, rot: -0.22 }, { t: 1, rot: -0.1 }],
        wingL: [{ t: 0, rot: -0.2 }, { t: 0.5, rot: 0.3 }, { t: 1, rot: -0.2 }],
        wingR: [{ t: 0, rot: 0.2 }, { t: 0.5, rot: -0.3 }, { t: 1, rot: 0.2 }]
      }
    });
    rig.addAnimation('stagger', {
      duration: 0.35, loop: true,
      tracks: { body: [{ t: 0, rot: -0.35 }, { t: 0.5, rot: 0.2 }, { t: 1, rot: -0.35 }], wingL: [{ t: 0, rot: 0.9 }, { t: 1, rot: 0.7 }] }
    });
    rig.play('hover', 0.01);
    return rig;
  };

  // === 5. Monster 4: 游荡秘术师 (Rogue Duelist Wizard) — Dual-Arm Skyward Raise Cast ===
  SG.createShooterRig = function (assets) {
    const rig = new SkeletonRig(1.2, 0);
    const P = assets.parts;

    rig.addBone('body', null, { x: 0, y: 0, texture: P.shooter_body, ax: 0.5, ay: 0.5, w: 38, h: 64 });
    rig.addBone('lantern', 'body', { x: 0, y: -4, texture: P.shooter_lantern, ax: 0.5, ay: 0.5, w: 22, h: 24 });
    rig.addBone('armL', 'body', { x: -13, y: -4, texture: P.shooter_arm_l, ax: 0.8, ay: 0.14, w: 16, h: 30 });
    rig.addBone('armR', 'body', { x: 13, y: -4, texture: P.shooter_arm_r, ax: 0.2, ay: 0.14, w: 16, h: 30 });

    rig.addAnimation('float', {
      duration: 1.2, loop: true,
      tracks: {
        body: [{ t: 0, rot: -0.06, y: -3 }, { t: 0.5, rot: 0.06, y: 3 }, { t: 1, rot: -0.06, y: -3 }],
        lantern: [{ t: 0, rot: 0.06 }, { t: 0.5, rot: -0.06, sx: 1.08, sy: 1.08 }, { t: 1, rot: 0.06 }],
        armL: [{ t: 0, rot: 0.12 }, { t: 0.5, rot: 0.24 }, { t: 1, rot: 0.12 }],
        armR: [{ t: 0, rot: -0.12 }, { t: 0.5, rot: -0.24 }, { t: 1, rot: -0.12 }]
      }
    });
    rig.addAnimation('windupCast', {
      duration: 0.58, loop: false,
      tracks: {
        body: [{ t: 0, y: 0 }, { t: 1, y: -6, sy: 1.08 }],
        lantern: [{ t: 0, y: 0, sx: 1, sy: 1 }, { t: 1, y: -6, sx: 1.45, sy: 1.45 }],
        armL: [{ t: 0, rot: 0 }, { t: 0.55, rot: 1.85 }, { t: 1, rot: 2.08 }],
        armR: [{ t: 0, rot: 0 }, { t: 0.55, rot: -1.85 }, { t: 1, rot: -2.08 }]
      }
    });
    rig.addAnimation('castRelease', {
      duration: 0.26, loop: false,
      tracks: {
        body: [{ t: 0, y: -4 }, { t: 0.5, y: 4, rot: 0.18 }, { t: 1, y: 0, rot: 0 }],
        armL: [{ t: 0, rot: 2.0 }, { t: 0.5, rot: -0.75 }, { t: 1, rot: 0.1 }],
        armR: [{ t: 0, rot: -2.0 }, { t: 0.5, rot: 0.75 }, { t: 1, rot: -0.1 }]
      }
    });
    rig.addAnimation('recover', {
      duration: 0.5, loop: true,
      tracks: { body: [{ t: 0, rot: 0.08 }, { t: 1, rot: 0 }] }
    });
    rig.play('float', 0.01);
    return rig;
  };

  // === 6. Final Boss: 虚空掠夺者 (Eclipse Archmage-Titan) — Natively Facing RIGHT ===
  SG.createBossRig = function (assets) {
    const rig = new SkeletonRig(1.18, 30);
    const P = assets.parts;

    rig.addBone('torsoDress', null, { x: 0, y: 30, texture: P.boss_torso_dress, ax: 0.52, ay: 0.96, w: 48, h: 72, sx: 1 });
    rig.addBone('head', 'torsoDress', { x: 0, y: -62, texture: P.boss_head, ax: 0.52, ay: 0.78, w: 38, h: 34 });
    rig.addBone('rapierArm', 'torsoDress', { x: 14, y: -50, texture: P.boss_rapier_arm, ax: 0.12, ay: 0.42, w: 58, h: 84 });
    rig.addBone('clawArm', 'torsoDress', { x: -16, y: -48, texture: P.boss_claw_arm, ax: 0.82, ay: 0.65, w: 30, h: 42 });

    rig.addAnimation('idle', {
      duration: 0.95, loop: true,
      tracks: {
        torsoDress: [{ t: 0, y: 0, rot: -0.03 }, { t: 0.5, y: -3, rot: -0.06 }, { t: 1, y: 0, rot: -0.03 }],
        rapierArm: [{ t: 0, rot: 0.06 }, { t: 0.5, rot: -0.08 }, { t: 1, rot: 0.06 }],
        clawArm: [{ t: 0, rot: -0.08 }, { t: 0.5, rot: 0.18 }, { t: 1, rot: -0.08 }]
      }
    });
    rig.addAnimation('tripleSlash', {
      duration: 0.24, loop: true,
      tracks: {
        torsoDress: [{ t: 0, rot: -0.18 }, { t: 0.45, rot: 0.34, x: 10 }, { t: 1, rot: -0.12, x: 0 }],
        rapierArm: [{ t: 0, rot: -1.25 }, { t: 0.45, rot: 0.22, sx: 1.25 }, { t: 1, rot: -0.85 }],
        clawArm: [{ t: 0, rot: 0.45 }, { t: 1, rot: -0.25 }]
      }
    });
    rig.addAnimation('slidingCharge', {
      duration: 0.3, loop: true,
      tracks: {
        torsoDress: [{ t: 0, rot: 0.44, y: 8 }, { t: 1, rot: 0.44, y: 8 }],
        rapierArm: [{ t: 0, rot: 0.1, sx: 1.2 }, { t: 1, rot: 0.1, sx: 1.2 }],
        clawArm: [{ t: 0, rot: -0.65 }, { t: 1, rot: -0.65 }]
      }
    });
    rig.addAnimation('spinJump', {
      duration: 0.2, loop: true,
      tracks: { torsoDress: [{ t: 0, rot: 0 }, { t: 0.5, rot: Math.PI }, { t: 1, rot: Math.PI * 2 }] }
    });
    rig.addAnimation('dive', {
      duration: 0.25, loop: true,
      tracks: { torsoDress: [{ t: 0, rot: 0.58, sy: 0.92 }, { t: 1, rot: 0.58, sy: 0.92 }], rapierArm: [{ t: 0, rot: 0.55 }, { t: 1, rot: 0.55 }] }
    });
    rig.addAnimation('parry', {
      duration: 0.35, loop: true,
      tracks: { torsoDress: [{ t: 0, rot: -0.1 }, { t: 1, rot: -0.1 }], rapierArm: [{ t: 0, rot: -1.35 }, { t: 1, rot: -1.35 }] }
    });
    rig.addAnimation('scream', {
      duration: 0.32, loop: true,
      tracks: {
        torsoDress: [{ t: 0, rot: -0.2, sy: 1.06 }, { t: 0.5, rot: -0.28, sy: 1.02 }, { t: 1, rot: -0.2, sy: 1.06 }],
        head: [{ t: 0, rot: -0.25 }, { t: 0.5, rot: -0.35 }, { t: 1, rot: -0.25 }],
        rapierArm: [{ t: 0, rot: -1.45 }, { t: 1, rot: -1.65 }],
        clawArm: [{ t: 0, rot: -1.4 }, { t: 1, rot: -1.6 }]
      }
    });
    rig.addAnimation('castVoid', {
      duration: 0.35, loop: true,
      tracks: {
        torsoDress: [{ t: 0, y: -2, rot: -0.08 }, { t: 0.5, y: -5, rot: -0.12 }, { t: 1, y: -2, rot: -0.08 }],
        clawArm: [{ t: 0, rot: -1.35 }, { t: 0.5, rot: -1.65, sx: 1.2, sy: 1.2 }, { t: 1, rot: -1.35 }],
        rapierArm: [{ t: 0, rot: -0.95 }, { t: 1, rot: -0.95 }]
      }
    });
    rig.play('idle', 0.01);
    return rig;
  };

  SG.Bone = Bone;
  SG.SkeletonRig = SkeletonRig;
})(window);
