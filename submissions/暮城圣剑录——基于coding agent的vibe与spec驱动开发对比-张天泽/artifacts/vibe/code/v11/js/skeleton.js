(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  class Bone {
    constructor(name, opts = {}) {
      this.name = name;
      this.container = new PIXI.Container();
      this.restX = opts.x || 0;
      this.restY = opts.y || 0;
      this.restRot = opts.rot || 0;
      this.restSX = opts.sx !== undefined ? opts.sx : 1;
      this.restSY = opts.sy !== undefined ? opts.sy : 1;
      this.x = this.restX;
      this.y = this.restY;
      this.rot = this.restRot;
      this.sx = this.restSX;
      this.sy = this.restSY;
      this.baseTint = opts.tint !== undefined ? opts.tint : 0xffffff;
      this.baseAlpha = opts.alpha !== undefined ? opts.alpha : 1;

      this.sprite = null;
      this.targetW = opts.w || 64;
      this.targetH = opts.h || 64;
      if (opts.texture) {
        this.sprite = new PIXI.Sprite(opts.texture);
        this.sprite.anchor.set(opts.ax !== undefined ? opts.ax : 0.5, opts.ay !== undefined ? opts.ay : 0.5);
        this.sprite.width = this.targetW;
        this.sprite.height = this.targetH;
        this.sprite.tint = this.baseTint;
        this.sprite.alpha = this.baseAlpha;
        this.container.addChild(this.sprite);
      }
      this.applyTransform();
    }

    addChildBone(childBone) {
      this.container.addChild(childBone.container);
      return childBone;
    }

    applyTransform() {
      this.container.position.set(this.x, this.y);
      this.container.rotation = this.rot;
      this.container.scale.set(this.sx, this.sy);
    }
  }

  class HDSkeletonRig {
    constructor(opts = {}) {
      this.root = new PIXI.Container();
      this.shadow = new PIXI.Graphics();
      this.shadowW = opts.shadowW || 0;
      this.shadowH = opts.shadowH || 0;
      this.shadowAlpha = opts.shadowAlpha || 0.38;
      if (this.shadowW > 0) {
        this.shadow.beginFill(0x090512, this.shadowAlpha);
        this.shadow.drawEllipse(0, 1, this.shadowW, this.shadowH);
        this.shadow.endFill();
        this.root.addChild(this.shadow);
      }

      this.pivot = new PIXI.Container();
      this.root.addChild(this.pivot);

      this.baseScale = opts.baseScale !== undefined ? opts.baseScale : 1.0;
      this.defaultFacing = opts.defaultFacing || 1;
      this.footOffsetY = opts.footOffsetY !== undefined ? opts.footOffsetY : 25;
      this.facing = 1;
      this.tint = 0xffffff;

      // Dynamic modifiers used by boss/hurt/polish juice
      this.extraScaleX = 1;
      this.extraScaleY = 1;
      this.extraRot = 0;
      this.extraOffsetX = 0;
      this.extraOffsetY = 0;
      this.spriteAlpha = 1;

      this.bones = {};
      this.animations = {};
      this.currentAnim = null;
      this.animTime = 0;
      this.blendTime = 0.06;
      this.blendElapsed = 0;
      this.fromPose = {};
      this.snapshotBoneName = null;
    }

    addBone(name, parentName, opts = {}) {
      const bone = new Bone(name, opts);
      this.bones[name] = bone;
      if (parentName && this.bones[parentName]) this.bones[parentName].addChildBone(bone);
      else this.pivot.addChild(bone.container);
      if (!this.snapshotBoneName && bone.sprite) this.snapshotBoneName = name;
      return bone;
    }

    addAnimation(name, def) {
      this.animations[name] = def;
    }

    addAnim(name, def) {
      this.animations[name] = def;
    }

    setFacing(dir) {
      this.facing = dir >= 0 ? 1 : -1;
      this._syncRootTransform();
    }

    setTint(tintHex) {
      this.tint = tintHex;
      for (const bone of Object.values(this.bones)) {
        if (!bone.sprite) continue;
        if (tintHex === 0xffffff) {
          bone.sprite.tint = bone.baseTint;
        } else if (bone.baseTint === 0xffffff) {
          bone.sprite.tint = tintHex;
        } else {
          // Multiply base tint with status flash tint cleanly
          const r1 = (tintHex >> 16) & 0xff, g1 = (tintHex >> 8) & 0xff, b1 = tintHex & 0xff;
          const r2 = (bone.baseTint >> 16) & 0xff, g2 = (bone.baseTint >> 8) & 0xff, b2 = bone.baseTint & 0xff;
          bone.sprite.tint = ((Math.round((r1 * r2) / 255) << 16) | (Math.round((g1 * g2) / 255) << 8) | Math.round((b1 * b2) / 255));
        }
      }
    }

    placeAt(cx, cy) {
      this.root.position.set(cx, cy + this.footOffsetY);
    }

    play(name, blendDuration = 0.06, forceRestart = false) {
      if (!this.animations[name]) {
        const keys = Object.keys(this.animations);
        if (!this.currentAnim && keys.length > 0) name = keys[0];
        else return;
      }
      if (this.currentAnim === name && !forceRestart) return;
      this.fromPose = {};
      for (const [bName, bone] of Object.entries(this.bones)) {
        this.fromPose[bName] = { x: bone.x, y: bone.y, rot: bone.rot, sx: bone.sx, sy: bone.sy };
      }
      this.currentAnim = name;
      this.animTime = 0;
      this.blendTime = Math.max(0.01, blendDuration || 0.05);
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

    _syncRootTransform() {
      const flip = this.facing * this.defaultFacing;
      this.pivot.scale.set(
        this.baseScale * this.extraScaleX * flip,
        this.baseScale * this.extraScaleY
      );
      this.pivot.rotation = this.extraRot;
      this.pivot.position.set(this.extraOffsetX, this.extraOffsetY);
      this.pivot.alpha = this.spriteAlpha;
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
          bone.x = targetX;
          bone.y = targetY;
          bone.rot = targetRot;
          bone.sx = targetSX;
          bone.sy = targetSY;
        }
        bone.applyTransform();
      }
      this._syncRootTransform();
    }

    getCurrentSnapshot() {
      const bone = this.bones[this.snapshotBoneName] || Object.values(this.bones)[0];
      if (!bone || !bone.sprite) return null;
      const tex = bone.sprite.texture;
      const flip = this.facing * this.defaultFacing;
      const texW = tex && tex.width > 1 ? tex.width : 1;
      const texH = tex && tex.height > 1 ? tex.height : 1;
      return {
        texture: tex,
        x: this.root.position.x + this.pivot.position.x + bone.x * this.baseScale * this.extraScaleX * flip,
        y: this.root.position.y + this.pivot.position.y + bone.y * this.baseScale * this.extraScaleY,
        scaleX: (bone.targetW / texW) * bone.sx * this.baseScale * this.extraScaleX * flip,
        scaleY: (bone.targetH / texH) * bone.sy * this.baseScale * this.extraScaleY,
        anchorX: bone.sprite.anchor.x,
        anchorY: bone.sprite.anchor.y,
        rotation: bone.rot * flip + this.extraRot
      };
    }
  }

  // === 1. Player: HD 5-Bone Gothic Sword Hunter (facing RIGHT +1) ===
  SG.createPlayerRig = function (assets) {
    const P = (assets && assets.parts) || {};
    const rig = new HDSkeletonRig({
      baseScale: 1.0,
      defaultFacing: 1,
      footOffsetY: SG.CONST.PLAYER.H / 2,
      shadowW: 21,
      shadowH: 5
    });

    // Core spine container carries torsoLegs + properly ordered front/back child limbs
    rig.addBone('spine', null, { x: 0, y: 0 });
    rig.addBone('cloak', 'spine', {
      x: 2, y: -56, texture: P.hero_cloak || PIXI.Texture.EMPTY,
      ax: 0.78, ay: 0.14, w: 56, h: 38
    });
    rig.addBone('offhandArm', 'spine', {
      x: 5, y: -49, texture: P.hero_offhand_arm || PIXI.Texture.EMPTY,
      ax: 0.14, ay: 0.45, w: 30, h: 13
    });
    rig.addBone('torsoLegs', 'spine', {
      x: 0, y: 0, texture: P.hero_torso_legs || PIXI.Texture.EMPTY,
      ax: 0.50, ay: 0.99, w: 42, h: 64
    });
    rig.addBone('head', 'spine', {
      x: 2, y: -55, texture: P.hero_head || PIXI.Texture.EMPTY,
      ax: 0.48, ay: 0.86, w: 19, h: 24
    });
    rig.addBone('weaponArm', 'spine', {
      x: -2, y: -49, texture: P.hero_weapon_arm || PIXI.Texture.EMPTY,
      ax: 0.28, ay: 0.10, w: 42, h: 63
    });
    rig.snapshotBoneName = 'torsoLegs';

    rig.addAnimation('idle', {
      duration: 1.4, loop: true,
      tracks: {
        spine: [{ t: 0, y: 0, sy: 1 }, { t: 0.5, y: -1.5, sy: 1.02 }, { t: 1, y: 0, sy: 1 }],
        head: [{ t: 0, rot: -0.03 }, { t: 0.5, rot: 0.04 }, { t: 1, rot: -0.03 }],
        cloak: [{ t: 0, rot: 0.04 }, { t: 0.5, rot: 0.16, sx: 1.06 }, { t: 1, rot: 0.04 }],
        offhandArm: [{ t: 0, rot: 0.35 }, { t: 0.5, rot: 0.44 }, { t: 1, rot: 0.35 }],
        weaponArm: [{ t: 0, rot: -0.06 }, { t: 0.5, rot: 0.04 }, { t: 1, rot: -0.06 }]
      }
    });

    rig.addAnimation('sit', {
      duration: 1.8, loop: true,
      tracks: {
        spine: [{ t: 0, y: 8, sy: 0.88, rot: -0.04 }, { t: 0.5, y: 7, sy: 0.90, rot: -0.02 }, { t: 1, y: 8, sy: 0.88, rot: -0.04 }],
        head: [{ t: 0, rot: 0.12 }, { t: 0.5, rot: 0.18 }, { t: 1, rot: 0.12 }],
        cloak: [{ t: 0, rot: -0.1, sx: 0.92 }, { t: 1, rot: -0.1, sx: 0.92 }],
        offhandArm: [{ t: 0, rot: 0.58 }, { t: 1, rot: 0.58 }],
        weaponArm: [{ t: 0, rot: 0.32 }, { t: 1, rot: 0.32 }]
      }
    });

    rig.addAnimation('heal', {
      duration: 0.72, loop: true,
      tracks: {
        spine: [{ t: 0, y: -2, sy: 1.03 }, { t: 0.5, y: -5, sy: 1.06 }, { t: 1, y: -2, sy: 1.03 }],
        head: [{ t: 0, rot: -0.14 }, { t: 0.5, rot: -0.22 }, { t: 1, rot: -0.14 }],
        cloak: [{ t: 0, rot: 0.36, sx: 1.18 }, { t: 0.5, rot: 0.52, sx: 1.28 }, { t: 1, rot: 0.36, sx: 1.18 }],
        offhandArm: [{ t: 0, rot: -0.58 }, { t: 0.5, rot: -0.72 }, { t: 1, rot: -0.58 }],
        weaponArm: [{ t: 0, rot: -0.75 }, { t: 0.5, rot: -0.92 }, { t: 1, rot: -0.75 }]
      }
    });

    rig.addAnimation('run', {
      duration: 0.38, loop: true,
      tracks: {
        spine: [{ t: 0, rot: 0.18, y: -2, sx: 1.03, sy: 0.98 }, { t: 0.5, rot: 0.22, y: 1.5, sx: 0.98, sy: 1.03 }, { t: 1, rot: 0.18, y: -2, sx: 1.03, sy: 0.98 }],
        head: [{ t: 0, rot: -0.14 }, { t: 1, rot: -0.14 }],
        cloak: [{ t: 0, rot: 0.32, sx: 1.2 }, { t: 0.5, rot: 0.48, sx: 1.32 }, { t: 1, rot: 0.32, sx: 1.2 }],
        offhandArm: [{ t: 0, rot: -0.42 }, { t: 0.5, rot: 0.48 }, { t: 1, rot: -0.42 }],
        weaponArm: [{ t: 0, rot: 0.18 }, { t: 0.5, rot: 0.32 }, { t: 1, rot: 0.18 }]
      }
    });

    rig.addAnimation('jump', {
      duration: 0.28, loop: false,
      tracks: {
        spine: [{ t: 0, sy: 1.12, sx: 0.9 }, { t: 1, sy: 1.02, sx: 0.98 }],
        cloak: [{ t: 0, rot: 0.18 }, { t: 1, rot: 0.34 }],
        offhandArm: [{ t: 0, rot: -0.52 }, { t: 1, rot: -0.25 }],
        weaponArm: [{ t: 0, rot: -0.35 }, { t: 1, rot: -0.12 }]
      }
    });

    rig.addAnimation('doubleJump', {
      duration: 0.28, loop: false,
      tracks: {
        spine: [{ t: 0, rot: -0.22, sy: 0.92 }, { t: 0.5, rot: 0.18, sy: 1.10 }, { t: 1, rot: 0.04, sy: 1 }],
        cloak: [{ t: 0, rot: 0.68, sx: 1.35 }, { t: 1, rot: 0.28, sx: 1.1 }],
        weaponArm: [{ t: 0, rot: -1.1 }, { t: 1, rot: 0.05 }]
      }
    });

    rig.addAnimation('fall', {
      duration: 0.45, loop: true,
      tracks: {
        spine: [{ t: 0, rot: -0.06, sy: 1.04 }, { t: 1, rot: -0.06, sy: 1.04 }],
        cloak: [{ t: 0, rot: 0.46, sx: 1.14 }, { t: 0.5, rot: 0.62, sx: 1.24 }, { t: 1, rot: 0.46, sx: 1.14 }],
        offhandArm: [{ t: 0, rot: -0.42 }, { t: 1, rot: -0.32 }]
      }
    });

    rig.addAnimation('glide', {
      duration: 0.5, loop: true,
      tracks: {
        spine: [{ t: 0, rot: 0.08, y: -1 }, { t: 0.5, rot: 0.12, y: 2 }, { t: 1, rot: 0.08, y: -1 }],
        cloak: [{ t: 0, rot: 0.72, sx: 1.38, sy: 1.12 }, { t: 0.5, rot: 0.84, sx: 1.44, sy: 1.16 }, { t: 1, rot: 0.72, sx: 1.38, sy: 1.12 }],
        offhandArm: [{ t: 0, rot: -0.25 }, { t: 1, rot: -0.25 }]
      }
    });

    rig.addAnimation('wallSlide', {
      duration: 0.4, loop: true,
      tracks: {
        spine: [{ t: 0, rot: -0.08, x: -3 }, { t: 1, rot: -0.08, x: -3 }],
        cloak: [{ t: 0, rot: 0.28 }, { t: 1, rot: 0.36 }],
        offhandArm: [{ t: 0, rot: -0.85 }, { t: 1, rot: -0.85 }]
      }
    });

    rig.addAnimation('dash', {
      duration: 0.2, loop: true,
      tracks: {
        spine: [{ t: 0, rot: 0.32, sx: 1.16, sy: 0.88 }, { t: 1, rot: 0.32, sx: 1.16, sy: 0.88 }],
        head: [{ t: 0, rot: -0.22 }, { t: 1, rot: -0.22 }],
        cloak: [{ t: 0, rot: 0.55, sx: 1.48 }, { t: 1, rot: 0.55, sx: 1.48 }],
        weaponArm: [{ t: 0, rot: 0.52 }, { t: 1, rot: 0.52 }]
      }
    });

    rig.addAnimation('slashFront', {
      duration: 0.22, loop: false,
      tracks: {
        spine: [{ t: 0, rot: -0.1, x: -3 }, { t: 0.3, rot: 0.26, x: 5 }, { t: 1, rot: 0.06, x: 0 }],
        head: [{ t: 0, rot: 0.05 }, { t: 0.4, rot: -0.15 }, { t: 1, rot: 0 }],
        cloak: [{ t: 0, rot: 0.14 }, { t: 0.35, rot: 0.58, sx: 1.32 }, { t: 1, rot: 0.16 }],
        weaponArm: [{ t: 0, rot: -2.15 }, { t: 0.32, rot: -0.15 }, { t: 0.65, rot: 0.38 }, { t: 1, rot: 0.12 }],
        offhandArm: [{ t: 0, rot: 0.62 }, { t: 0.35, rot: -0.45 }, { t: 1, rot: 0.32 }]
      }
    });

    rig.addAnimation('slashUp', {
      duration: 0.22, loop: false,
      tracks: {
        spine: [{ t: 0, rot: 0.08, y: 2 }, { t: 0.35, rot: -0.24, y: -4 }, { t: 1, rot: -0.06, y: 0 }],
        head: [{ t: 0, rot: -0.12 }, { t: 0.35, rot: -0.35 }, { t: 1, rot: -0.08 }],
        cloak: [{ t: 0, rot: 0.3 }, { t: 0.4, rot: 0.52 }, { t: 1, rot: 0.2 }],
        weaponArm: [{ t: 0, rot: 0.25 }, { t: 0.35, rot: -2.45 }, { t: 1, rot: -1.75 }]
      }
    });

    rig.addAnimation('slashDown', {
      duration: 0.22, loop: false,
      tracks: {
        spine: [{ t: 0, rot: -0.14 }, { t: 0.35, rot: 0.28 }, { t: 1, rot: 0.08 }],
        cloak: [{ t: 0, rot: 0.45 }, { t: 0.4, rot: 0.72 }, { t: 1, rot: 0.42 }],
        weaponArm: [{ t: 0, rot: -1.35 }, { t: 0.35, rot: 0.78 }, { t: 1, rot: 0.48 }]
      }
    });

    rig.addAnimation('hurt', {
      duration: 0.28, loop: false,
      tracks: {
        spine: [{ t: 0, rot: -0.26, x: -4 }, { t: 1, rot: -0.08, x: 0 }],
        head: [{ t: 0, rot: -0.22 }, { t: 1, rot: 0 }],
        weaponArm: [{ t: 0, rot: 0.42 }, { t: 1, rot: 0.1 }]
      }
    });

    rig.play('idle', 0.01, true);
    return rig;
  };

  // === 2. GroundWalker: HD Cursed Bone Knight / Ghoul (faces LEFT -1) ===
  SG.createWalkerRig = function (assets, variant = 'ghoul') {
    const P = (assets && assets.parts) || {};
    const isSkel = variant === 'skeleton';
    const rig = new HDSkeletonRig({
      baseScale: 1.0,
      defaultFacing: -1,
      footOffsetY: 19,
      shadowW: 23,
      shadowH: 6
    });
    rig.addBone('body', null, {
      x: 0, y: 0,
      texture: P.enemy_walker_hd || PIXI.Texture.EMPTY,
      ax: 0.48, ay: 0.98, w: 62, h: 68,
      tint: isSkel ? 0xd2dcff : 0xffe4d6
    });

    rig.addAnimation('patrol', {
      duration: 0.56, loop: true,
      tracks: {
        body: [
          { t: 0, y: 0, rot: -0.03, sx: 1.0, sy: 1.0 },
          { t: 0.25, y: -3, rot: 0.04, sx: 0.97, sy: 1.04 },
          { t: 0.5, y: 0, rot: -0.04, sx: 1.03, sy: 0.97 },
          { t: 0.75, y: -2.5, rot: 0.03, sx: 0.98, sy: 1.03 },
          { t: 1, y: 0, rot: -0.03, sx: 1.0, sy: 1.0 }
        ]
      }
    });
    rig.addAnimation('windupSlam', {
      duration: 0.45, loop: true,
      tracks: {
        body: [{ t: 0, x: 5, rot: 0.26, sx: 0.90, sy: 1.14 }, { t: 0.5, x: 7, rot: 0.30, sx: 0.88, sy: 1.16 }, { t: 1, x: 5, rot: 0.26, sx: 0.90, sy: 1.14 }]
      }
    });
    rig.addAnimation('windupUppercut', {
      duration: 0.42, loop: true,
      tracks: {
        body: [{ t: 0, x: 6, rot: 0.28, sx: 1.12, sy: 0.86 }, { t: 0.5, x: 8, rot: 0.32, sx: 1.14, sy: 0.84 }, { t: 1, x: 6, rot: 0.28, sx: 1.12, sy: 0.86 }]
      }
    });
    rig.addAnimation('slamStrike', {
      duration: 0.22, loop: false,
      tracks: {
        body: [{ t: 0, x: -2, rot: 0.14 }, { t: 0.45, x: -9, rot: -0.28, sx: 1.18, sy: 0.88 }, { t: 1, x: -6, rot: -0.18, sx: 1.08, sy: 0.94 }]
      }
    });
    rig.addAnimation('uppercutCharge', {
      duration: 0.26, loop: true,
      tracks: {
        body: [{ t: 0, x: -7, rot: -0.28, sx: 1.20, sy: 0.92 }, { t: 0.5, x: -9, rot: -0.34, sx: 1.24, sy: 0.90 }, { t: 1, x: -7, rot: -0.28, sx: 1.20, sy: 0.92 }]
      }
    });
    rig.addAnimation('recover', {
      duration: 0.5, loop: true,
      tracks: {
        body: [{ t: 0, rot: -0.06, sx: 1.04, sy: 0.95 }, { t: 1, rot: -0.02, sx: 1.0, sy: 1.0 }]
      }
    });
    rig.addAnimation('stagger', {
      duration: 0.32, loop: true,
      tracks: {
        body: [{ t: 0, x: 5, rot: 0.30, sx: 0.94, sy: 1.04 }, { t: 0.5, x: 2, rot: 0.22, sx: 0.96, sy: 1.02 }, { t: 1, x: 5, rot: 0.30, sx: 0.94, sy: 1.04 }]
      }
    });

    rig.play('patrol', 0.01, true);
    return rig;
  };

  // === 3. GroundSpitter: HD Crimson Archmage Censer Caster (faces LEFT -1) ===
  SG.createSpitterRig = function (assets) {
    const P = (assets && assets.parts) || {};
    const rig = new HDSkeletonRig({
      baseScale: 1.0,
      defaultFacing: -1,
      footOffsetY: 23,
      shadowW: 22,
      shadowH: 5
    });
    rig.addBone('body', null, {
      x: 0, y: 0,
      texture: P.enemy_spitter_hd || PIXI.Texture.EMPTY,
      ax: 0.54, ay: 0.98, w: 68, h: 72
    });

    rig.addAnimation('idle', {
      duration: 1.2, loop: true,
      tracks: {
        body: [{ t: 0, y: 0, sy: 1.0 }, { t: 0.5, y: -2, sy: 1.03, rot: -0.03 }, { t: 1, y: 0, sy: 1.0 }]
      }
    });
    rig.addAnimation('windupVolley', {
      duration: 0.54, loop: false,
      tracks: {
        body: [{ t: 0, rot: 0, sy: 1 }, { t: 0.65, rot: 0.14, sy: 1.09, sx: 0.94, y: -4 }, { t: 1, rot: 0.18, sy: 1.11, y: -5 }]
      }
    });
    rig.addAnimation('windupRetreat', {
      duration: 0.36, loop: false,
      tracks: {
        body: [{ t: 0, rot: 0.12, sy: 1.05 }, { t: 1, rot: 0.20, sx: 0.92, sy: 1.08 }]
      }
    });
    rig.addAnimation('spitSnap', {
      duration: 0.3, loop: false,
      tracks: {
        body: [{ t: 0, rot: -0.18, sx: 1.12, sy: 0.94, x: -6 }, { t: 1, rot: 0, sx: 1, sy: 1, x: 0 }]
      }
    });
    rig.addAnimation('stagger', {
      duration: 0.3, loop: true,
      tracks: {
        body: [{ t: 0, rot: 0.24, x: 4 }, { t: 1, rot: 0.18, x: 2 }]
      }
    });

    rig.play('idle', 0.01, true);
    return rig;
  };

  // === 4. FlyingSwooper: HD Hellfire Horned Skull (faces LEFT -1) ===
  SG.createSwooperRig = function (assets) {
    const P = (assets && assets.parts) || {};
    const rig = new HDSkeletonRig({
      baseScale: 1.0,
      defaultFacing: -1,
      footOffsetY: 0,
      shadowW: 0
    });
    rig.addBone('body', null, {
      x: 0, y: 0,
      texture: P.enemy_swooper_hd || PIXI.Texture.EMPTY,
      ax: 0.44, ay: 0.54, w: 50, h: 58
    });

    rig.addAnimation('hover', {
      duration: 0.8, loop: true,
      tracks: {
        body: [{ t: 0, y: -3, rot: -0.04 }, { t: 0.5, y: 4, rot: 0.04 }, { t: 1, y: -3, rot: -0.04 }]
      }
    });
    rig.addAnimation('windupSwoop', {
      duration: 0.4, loop: true,
      tracks: {
        body: [{ t: 0, x: 4, rot: 0.26, sx: 0.88, sy: 1.14 }, { t: 0.5, x: 6, rot: 0.30, sx: 0.86, sy: 1.16 }, { t: 1, x: 4, rot: 0.26, sx: 0.88, sy: 1.14 }]
      }
    });
    rig.addAnimation('swoopDive', {
      duration: 0.24, loop: true,
      tracks: {
        body: [{ t: 0, rot: -0.28, sx: 1.24, sy: 0.84 }, { t: 0.5, rot: -0.32, sx: 1.28, sy: 0.82 }, { t: 1, rot: -0.28, sx: 1.24, sy: 0.84 }]
      }
    });
    rig.addAnimation('brakeRecover', {
      duration: 0.5, loop: true,
      tracks: {
        body: [{ t: 0, rot: 0.14, sx: 0.96, sy: 1.05 }, { t: 1, rot: 0, sx: 1, sy: 1 }]
      }
    });
    rig.addAnimation('stagger', {
      duration: 0.28, loop: true,
      tracks: {
        body: [{ t: 0, rot: 0.38, sx: 0.92, sy: 1.08 }, { t: 0.5, rot: 0.26, sx: 0.95, sy: 1.05 }, { t: 1, rot: 0.38, sx: 0.92, sy: 1.08 }]
      }
    });

    rig.play('hover', 0.01, true);
    return rig;
  };

  // === 5. FlyingShooter: HD Spectral Banshee Wraith (faces LEFT -1) ===
  SG.createShooterRig = function (assets) {
    const P = (assets && assets.parts) || {};
    const rig = new HDSkeletonRig({
      baseScale: 1.0,
      defaultFacing: -1,
      footOffsetY: 0,
      shadowW: 0
    });
    rig.addBone('body', null, {
      x: 0, y: 0,
      texture: P.enemy_shooter_hd || PIXI.Texture.EMPTY,
      ax: 0.48, ay: 0.52, w: 62, h: 62,
      alpha: 0.94
    });

    rig.addAnimation('float', {
      duration: 1.1, loop: true,
      tracks: {
        body: [{ t: 0, y: -4, rot: -0.04 }, { t: 0.5, y: 4, rot: 0.04 }, { t: 1, y: -4, rot: -0.04 }]
      }
    });
    rig.addAnimation('windupCast', {
      duration: 0.55, loop: false,
      tracks: {
        body: [{ t: 0, y: 0, sy: 1 }, { t: 0.6, y: -7, sy: 1.10, sx: 0.94, rot: 0.12 }, { t: 1, y: -8, sy: 1.12, rot: 0.16 }]
      }
    });
    rig.addAnimation('castRelease', {
      duration: 0.3, loop: false,
      tracks: {
        body: [{ t: 0, x: -6, rot: -0.16, sx: 1.16, sy: 0.92 }, { t: 1, x: 0, rot: 0, sx: 1, sy: 1 }]
      }
    });
    rig.addAnimation('stagger', {
      duration: 0.28, loop: true,
      tracks: {
        body: [{ t: 0, rot: 0.24, x: 4 }, { t: 1, rot: 0.16, x: 2 }]
      }
    });

    rig.play('float', 0.01, true);
    return rig;
  };

  // === 6. Final Boss: HD 3-Bone Void Reaver / 渊翼魔君 (faces LEFT -1) ===
  SG.createBossRig = function (assets) {
    const P = (assets && assets.parts) || {};
    const rig = new HDSkeletonRig({
      baseScale: 1.0,
      defaultFacing: -1,
      footOffsetY: 36,
      shadowW: 66,
      shadowH: 14,
      shadowAlpha: 0.50
    });

    rig.addBone('spine', null, { x: 0, y: 0 });
    rig.addBone('clawArm', 'spine', {
      x: -20, y: -96,
      texture: P.boss_claw_arm_hd || PIXI.Texture.EMPTY,
      ax: 0.86, ay: 0.28, w: 66, h: 42
    });
    rig.addBone('body', 'spine', {
      x: 0, y: 0,
      texture: P.boss_body_hd || PIXI.Texture.EMPTY,
      ax: 0.36, ay: 0.98, w: 120, h: 145
    });
    rig.addBone('weaponArm', 'spine', {
      x: -5, y: -95,
      texture: P.boss_weapon_arm_hd || PIXI.Texture.EMPTY,
      ax: 0.90, ay: 0.26, w: 132, h: 58
    });
    rig.snapshotBoneName = 'body';

    rig.addAnimation('idle', {
      duration: 1.4, loop: true,
      tracks: {
        spine: [{ t: 0, y: 0, sy: 1 }, { t: 0.5, y: -4, sy: 1.02 }, { t: 1, y: 0, sy: 1 }],
        weaponArm: [{ t: 0, rot: -0.06 }, { t: 0.5, rot: 0.06 }, { t: 1, rot: -0.06 }],
        clawArm: [{ t: 0, rot: 0.08 }, { t: 0.5, rot: -0.06 }, { t: 1, rot: 0.08 }]
      }
    });
    rig.addAnimation('scream', {
      duration: 0.65, loop: true,
      tracks: {
        spine: [{ t: 0, y: -2, sy: 1.04, rot: 0.08 }, { t: 0.5, y: -5, sy: 1.07, rot: 0.14 }, { t: 1, y: -2, sy: 1.04, rot: 0.08 }],
        weaponArm: [{ t: 0, rot: 0.62 }, { t: 0.5, rot: 0.82 }, { t: 1, rot: 0.62 }],
        clawArm: [{ t: 0, rot: 0.72 }, { t: 0.5, rot: 0.95 }, { t: 1, rot: 0.72 }]
      }
    });
    rig.addAnimation('tripleSlash', {
      duration: 0.36, loop: true,
      tracks: {
        spine: [{ t: 0, rot: 0.12, x: 4 }, { t: 0.45, rot: -0.18, x: -8, sx: 1.08 }, { t: 1, rot: 0.12, x: 4 }],
        weaponArm: [{ t: 0, rot: 1.55 }, { t: 0.45, rot: -0.58 }, { t: 1, rot: 1.35 }],
        clawArm: [{ t: 0, rot: -0.3 }, { t: 0.45, rot: 0.48 }, { t: 1, rot: -0.3 }]
      }
    });
    rig.addAnimation('slidingCharge', {
      duration: 0.28, loop: true,
      tracks: {
        spine: [{ t: 0, rot: -0.24, sx: 1.14, sy: 0.90 }, { t: 0.5, rot: -0.28, sx: 1.18, sy: 0.88 }, { t: 1, rot: -0.24, sx: 1.14, sy: 0.90 }],
        weaponArm: [{ t: 0, rot: -0.25 }, { t: 1, rot: -0.25 }],
        clawArm: [{ t: 0, rot: 0.38 }, { t: 1, rot: 0.38 }]
      }
    });
    rig.addAnimation('spinJump', {
      duration: 0.26, loop: true,
      tracks: {
        spine: [{ t: 0, y: -4, sy: 0.96, rot: -0.14 }, { t: 0.5, y: -8, sy: 1.04, rot: 0.14 }, { t: 1, y: -4, sy: 0.96, rot: -0.14 }],
        weaponArm: [{ t: 0, rot: 1.8 }, { t: 0.5, rot: -0.8 }, { t: 1, rot: 1.8 }],
        clawArm: [{ t: 0, rot: -0.6 }, { t: 0.5, rot: 0.7 }, { t: 1, rot: -0.6 }]
      }
    });
    rig.addAnimation('dive', {
      duration: 0.25, loop: true,
      tracks: {
        spine: [{ t: 0, rot: -0.28, sx: 0.94, sy: 1.12 }, { t: 1, rot: -0.28, sx: 0.94, sy: 1.12 }],
        weaponArm: [{ t: 0, rot: -0.82 }, { t: 1, rot: -0.82 }],
        clawArm: [{ t: 0, rot: -0.64 }, { t: 1, rot: -0.64 }]
      }
    });
    rig.addAnimation('parry', {
      duration: 0.4, loop: true,
      tracks: {
        spine: [{ t: 0, rot: 0.08, sx: 0.95, sy: 1.04 }, { t: 1, rot: 0.08, sx: 0.95, sy: 1.04 }],
        weaponArm: [{ t: 0, rot: 1.05 }, { t: 1, rot: 1.05 }],
        clawArm: [{ t: 0, rot: 0.42 }, { t: 1, rot: 0.42 }]
      }
    });
    rig.addAnimation('castVoid', {
      duration: 0.5, loop: false,
      tracks: {
        spine: [{ t: 0, y: -2, sy: 1.04 }, { t: 0.6, y: -6, sy: 1.08, rot: 0.1 }, { t: 1, y: -3, sy: 1.05 }],
        weaponArm: [{ t: 0, rot: 0.3 }, { t: 1, rot: 0.95 }],
        clawArm: [{ t: 0, rot: 0.2 }, { t: 0.6, rot: 1.05 }, { t: 1, rot: 0.8 }]
      }
    });

    rig.addAnimation('dyingCollapse', {
      duration: 0.5, loop: true,
      tracks: {
        spine: [{ t: 0, y: 12, sx: 1.06, sy: 0.88, rot: -0.14 }, { t: 0.5, y: 14, sx: 1.08, sy: 0.86, rot: -0.18 }, { t: 1, y: 12, sx: 1.06, sy: 0.88, rot: -0.14 }],
        weaponArm: [{ t: 0, rot: -0.65 }, { t: 1, rot: -0.72 }],
        clawArm: [{ t: 0, rot: -0.5 }, { t: 1, rot: -0.58 }]
      }
    });
    rig.addAnimation('dyingOverload', {
      duration: 0.35, loop: true,
      tracks: {
        spine: [{ t: 0, y: 2, sx: 0.96, sy: 1.08, rot: 0.08 }, { t: 0.5, y: -2, sx: 1.0, sy: 1.12, rot: 0.14 }, { t: 1, y: 2, sx: 0.96, sy: 1.08, rot: 0.08 }],
        weaponArm: [{ t: 0, rot: 1.1 }, { t: 0.5, rot: 1.45 }, { t: 1, rot: 1.1 }],
        clawArm: [{ t: 0, rot: 0.9 }, { t: 0.5, rot: 1.2 }, { t: 1, rot: 0.9 }]
      }
    });
    rig.addAnimation('dyingShatter', {
      duration: 0.25, loop: true,
      tracks: {
        spine: [{ t: 0, sx: 1.08, sy: 1.16, rot: 0.16 }, { t: 0.5, sx: 1.12, sy: 1.20, rot: -0.12 }, { t: 1, sx: 1.08, sy: 1.16, rot: 0.16 }],
        weaponArm: [{ t: 0, rot: 1.75 }, { t: 1, rot: 1.95 }],
        clawArm: [{ t: 0, rot: 1.35 }, { t: 1, rot: 1.55 }]
      }
    });

    rig.play('idle', 0.01, true);
    return rig;
  };

  SG.HDSkeletonRig = HDSkeletonRig;
  SG.SkeletonRig = HDSkeletonRig;
  SG.SpriteRig = HDSkeletonRig;
})(window);
