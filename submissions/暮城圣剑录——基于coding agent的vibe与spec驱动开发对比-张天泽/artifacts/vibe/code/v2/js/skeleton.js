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

      this.sprite = null;
      if (opts.texture) {
        this.sprite = new PIXI.Sprite(opts.texture);
        this.sprite.anchor.set(
          opts.ax !== undefined ? opts.ax : 0.5,
          opts.ay !== undefined ? opts.ay : 0.5
        );
        if (opts.w && opts.h) {
          this.sprite.width = opts.w;
          this.sprite.height = opts.h;
        }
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

  class SkeletonRig {
    constructor(baseScale = 1) {
      this.root = new PIXI.Container();
      this.baseScale = baseScale;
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
      if (parentName && this.bones[parentName]) {
        this.bones[parentName].addChildBone(bone);
      } else {
        this.root.addChild(bone.container);
      }
      return bone;
    }

    addAnimation(name, def) {
      this.animations[name] = def;
    }

    setFacing(dir) {
      this.facing = dir >= 0 ? 1 : -1;
      this.root.scale.x = this.facing * this.baseScale;
      this.root.scale.y = this.baseScale;
    }

    setTint(tintHex) {
      for (const b of Object.values(this.bones)) {
        if (b.sprite) b.sprite.tint = tintHex;
      }
    }

    play(name, blendDuration = 0.08, forceRestart = false) {
      if (!this.animations[name]) return;
      if (this.currentAnim === name && !forceRestart) return;

      this.fromPose = {};
      for (const [bName, bone] of Object.entries(this.bones)) {
        this.fromPose[bName] = {
          x: bone.x,
          y: bone.y,
          rot: bone.rot,
          sx: bone.sx,
          sy: bone.sy
        };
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
        const k0 = keys[i];
        const k1 = keys[i + 1];
        if (tNorm >= k0.t && tNorm <= k1.t) {
          const span = Math.max(0.0001, k1.t - k0.t);
          const u = (tNorm - k0.t) / span;
          // Smoothstep easing for organic Silksong animation feel
          const s = u * u * (3 - 2 * u);
          return {
            x: k0.x !== undefined || k1.x !== undefined ? lerp(k0.x || 0, k1.x || 0, s) : 0,
            y: k0.y !== undefined || k1.y !== undefined ? lerp(k0.y || 0, k1.y || 0, s) : 0,
            rot: k0.rot !== undefined || k1.rot !== undefined ? lerp(k0.rot || 0, k1.rot || 0, s) : 0,
            sx: k0.sx !== undefined || k1.sx !== undefined ? lerp(k0.sx !== undefined ? k0.sx : 1, k1.sx !== undefined ? k1.sx : 1, s) : 1,
            sy: k0.sy !== undefined || k1.sy !== undefined ? lerp(k0.sy !== undefined ? k0.sy : 1, k1.sy !== undefined ? k1.sy : 1, s) : 1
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
          bone.x = targetX;
          bone.y = targetY;
          bone.rot = targetRot;
          bone.sx = targetSX;
          bone.sy = targetSY;
        }
        bone.applyTransform();
      }
    }
  }

  // === Silksong-Inspired Player Rig (Hornet with Generated Art + Articulated Bones) ===
  SG.createPlayerRig = function (assets) {
    const rig = new SkeletonRig(1);
    const T = assets.parts;
    const TEX = assets.textures;

    rig.addBone('torso', null, { x: 0, y: 2 });
    // Articulated Drifter's Cloak wings behind body (unfurl wide when gliding/double-jumping!)
    rig.addBone('cloakL', 'torso', { x: -4, y: -12, texture: T.pCloakWing, ax: 0.78, ay: 0.12, sx: 0.72, sy: 0.82 });
    rig.addBone('cloakR', 'torso', { x: 4, y: -12, texture: T.pCloakWing, ax: 0.78, ay: 0.12, sx: -0.72, sy: 0.82 });
    // Generated hand-painted Hornet sprite attached to torso bone (drives lean, squash/stretch, crouch, flip)
    rig.addBone('bodySprite', 'torso', { x: 4, y: 24, texture: TEX.player_art, ax: 0.44, ay: 0.96, w: 66, h: 68 });
    // Active articulated weapon arm + needle (visible/lunges dynamically on slashes & dash)
    rig.addBone('arm', 'torso', { x: 4, y: -2 });
    rig.addBone('needle', 'arm', { x: 4, y: 0, texture: T.pNeedle, ax: 0.14, ay: 0.5, sx: 0.01, sy: 0.01 });

    rig.addAnimation('idle', {
      duration: 1.4,
      loop: true,
      tracks: {
        torso: [{ t: 0, y: 0, sy: 1 }, { t: 0.5, y: -2, sy: 1.03 }, { t: 1, y: 0, sy: 1 }],
        cloakL: [{ t: 0, rot: 0.1 }, { t: 0.5, rot: 0.22 }, { t: 1, rot: 0.1 }],
        cloakR: [{ t: 0, rot: -0.06 }, { t: 0.5, rot: -0.16 }, { t: 1, rot: -0.06 }]
      }
    });

    rig.addAnimation('run', {
      duration: 0.34,
      loop: true,
      tracks: {
        torso: [
          { t: 0, rot: 0.22, y: -1, sx: 1.04, sy: 0.96 },
          { t: 0.25, rot: 0.28, y: 2, sx: 0.98, sy: 1.03 },
          { t: 0.5, rot: 0.22, y: -1, sx: 1.04, sy: 0.96 },
          { t: 0.75, rot: 0.28, y: 2, sx: 0.98, sy: 1.03 },
          { t: 1, rot: 0.22, y: -1, sx: 1.04, sy: 0.96 }
        ],
        cloakL: [{ t: 0, rot: 0.55, sx: 1.25 }, { t: 0.5, rot: 0.75, sx: 1.35 }, { t: 1, rot: 0.55, sx: 1.25 }],
        cloakR: [{ t: 0, rot: 0.2 }, { t: 0.5, rot: 0.35 }, { t: 1, rot: 0.2 }]
      }
    });

    rig.addAnimation('jump', {
      duration: 0.28,
      loop: false,
      tracks: {
        torso: [{ t: 0, sy: 1.15, sx: 0.88, rot: 0.08 }, { t: 1, sy: 1.02, sx: 0.98, rot: 0.04 }],
        cloakL: [{ t: 0, rot: 0.2 }, { t: 1, rot: 0.35 }],
        cloakR: [{ t: 0, rot: -0.2 }, { t: 1, rot: -0.35 }]
      }
    });

    rig.addAnimation('doubleJump', {
      duration: 0.28,
      loop: false,
      tracks: {
        torso: [{ t: 0, rot: -0.32, sy: 0.9 }, { t: 0.5, rot: 0.22, sy: 1.12 }, { t: 1, rot: 0.04, sy: 1 }],
        cloakL: [{ t: 0, rot: 1.05, sx: 1.6 }, { t: 1, rot: 0.35, sx: 1.1 }],
        cloakR: [{ t: 0, rot: -1.05, sx: 1.6 }, { t: 1, rot: -0.35, sx: 1.1 }]
      }
    });

    rig.addAnimation('fall', {
      duration: 0.45,
      loop: true,
      tracks: {
        torso: [{ t: 0, rot: -0.06, sy: 1.05, sx: 0.95 }, { t: 0.5, rot: -0.1, sy: 1.08, sx: 0.93 }, { t: 1, rot: -0.06, sy: 1.05, sx: 0.95 }],
        cloakL: [{ t: 0, rot: 0.65, sx: 1.15 }, { t: 0.5, rot: 0.8, sx: 1.25 }, { t: 1, rot: 0.65, sx: 1.15 }],
        cloakR: [{ t: 0, rot: -0.65, sx: 1.15 }, { t: 0.5, rot: -0.8, sx: 1.25 }, { t: 1, rot: -0.65, sx: 1.15 }]
      }
    });

    // Iconic Silksong Drifter's Cloak bell glide!
    rig.addAnimation('glide', {
      duration: 0.52,
      loop: true,
      tracks: {
        torso: [{ t: 0, y: -2, rot: -0.03 }, { t: 0.5, y: 2, rot: 0.03 }, { t: 1, y: -2, rot: -0.03 }],
        cloakL: [{ t: 0, rot: 1.12, sx: 1.75, sy: 1.15 }, { t: 0.5, rot: 1.25, sx: 1.88, sy: 1.2 }, { t: 1, rot: 1.12, sx: 1.75, sy: 1.15 }],
        cloakR: [{ t: 0, rot: -1.12, sx: 1.75, sy: 1.15 }, { t: 0.5, rot: -1.25, sx: 1.88, sy: 1.2 }, { t: 1, rot: -1.12, sx: 1.75, sy: 1.15 }]
      }
    });

    rig.addAnimation('wallSlide', {
      duration: 0.4,
      loop: true,
      tracks: {
        torso: [{ t: 0, rot: -0.16, x: -3 }, { t: 1, rot: -0.16, x: -3 }],
        cloakL: [{ t: 0, rot: 0.18 }, { t: 0.5, rot: 0.28 }, { t: 1, rot: 0.18 }]
      }
    });

    rig.addAnimation('dash', {
      duration: 0.16,
      loop: false,
      tracks: {
        torso: [{ t: 0, rot: 0.48, sx: 1.2, sy: 0.84 }, { t: 1, rot: 0.36, sx: 1.1, sy: 0.92 }],
        cloakL: [{ t: 0, rot: 1.05, sx: 1.65 }, { t: 1, rot: 0.85, sx: 1.4 }],
        arm: [{ t: 0, rot: -0.45, x: 10 }, { t: 1, rot: -0.35, x: 6 }],
        needle: [{ t: 0, sx: 110, sy: 110 }, { t: 1, sx: 95, sy: 95 }]
      }
    });

    rig.addAnimation('slashFront', {
      duration: 0.18,
      loop: false,
      tracks: {
        torso: [{ t: 0, rot: -0.14 }, { t: 0.35, rot: 0.32, x: 6 }, { t: 1, rot: 0.04, x: 0 }],
        arm: [{ t: 0, rot: -0.95 }, { t: 0.35, rot: 0.05, x: 12 }, { t: 1, rot: 0.3, x: 0 }],
        needle: [{ t: 0, sx: 115, sy: 115 }, { t: 0.45, sx: 145, sy: 125 }, { t: 1, sx: 1, sy: 1 }]
      }
    });

    rig.addAnimation('slashUp', {
      duration: 0.18,
      loop: false,
      tracks: {
        torso: [{ t: 0, rot: 0.08 }, { t: 0.35, rot: -0.22, y: -4 }, { t: 1, rot: 0, y: 0 }],
        arm: [{ t: 0, rot: -0.8 }, { t: 0.35, rot: -1.57, y: -12 }, { t: 1, rot: -1.1, y: 0 }],
        needle: [{ t: 0, sx: 115, sy: 115 }, { t: 0.45, sx: 145, sy: 125 }, { t: 1, sx: 1, sy: 1 }]
      }
    });

    rig.addAnimation('slashDown', {
      duration: 0.18,
      loop: false,
      tracks: {
        torso: [{ t: 0, rot: -0.08 }, { t: 0.35, rot: 0.24, y: 4 }, { t: 1, rot: 0, y: 0 }],
        arm: [{ t: 0, rot: 0.7 }, { t: 0.35, rot: 1.57, y: 12 }, { t: 1, rot: 1.0, y: 0 }],
        needle: [{ t: 0, sx: 115, sy: 115 }, { t: 0.45, sx: 145, sy: 125 }, { t: 1, sx: 1, sy: 1 }]
      }
    });

    // Silksong Bind (Heal Channeling): locked cocoon pose
    rig.addAnimation('heal', {
      duration: 0.85,
      loop: false,
      tracks: {
        torso: [
          { t: 0, y: 0, sx: 0.94, sy: 0.94 },
          { t: 0.45, y: -4, sx: 0.88, sy: 0.95 },
          { t: 0.85, y: -5, sx: 0.85, sy: 0.98 },
          { t: 1, y: -7, sx: 1.14, sy: 1.08 }
        ],
        cloakL: [{ t: 0, rot: -0.15, sx: 1.1 }, { t: 0.82, rot: -0.25, sx: 1.2 }, { t: 1, rot: 0.9, sx: 1.5 }],
        cloakR: [{ t: 0, rot: 0.15, sx: 1.1 }, { t: 0.82, rot: 0.25, sx: 1.2 }, { t: 1, rot: -0.9, sx: 1.5 }]
      }
    });

    rig.addAnimation('hurt', {
      duration: 0.25,
      loop: false,
      tracks: {
        torso: [{ t: 0, rot: -0.4, x: -4 }, { t: 1, rot: -0.08, x: 0 }]
      }
    });

    rig.play('idle', 0.01);
    return rig;
  };

  // === Enemy Rigs (Generated Hand-Painted Art + Articulated Skeletal Sub-Bones) ===
  SG.createWalkerRig = function (assets) {
    const rig = new SkeletonRig(1);
    const T = assets.parts;
    const TEX = assets.textures;
    rig.addBone('body', null, { x: 0, y: 4 });
    rig.addBone('leg1', 'body', { x: -11, y: 8, texture: T.eLeg, ax: 0.5, ay: 0.1 });
    rig.addBone('leg2', 'body', { x: 0, y: 8, texture: T.eLeg, ax: 0.5, ay: 0.1 });
    rig.addBone('leg3', 'body', { x: 11, y: 8, texture: T.eLeg, ax: 0.5, ay: 0.1 });
    rig.addBone('sprite', 'body', { x: 0, y: 12, texture: TEX.enemy_walker, ax: 0.5, ay: 0.9, w: 54, h: 42 });

    rig.addAnimation('patrol', {
      duration: 0.42,
      loop: true,
      tracks: {
        body: [{ t: 0, y: 0 }, { t: 0.5, y: -2.5 }, { t: 1, y: 0 }],
        leg1: [{ t: 0, rot: 0.5 }, { t: 0.5, rot: -0.5 }, { t: 1, rot: 0.5 }],
        leg2: [{ t: 0, rot: -0.5 }, { t: 0.5, rot: 0.5 }, { t: 1, rot: -0.5 }],
        leg3: [{ t: 0, rot: 0.5 }, { t: 0.5, rot: -0.5 }, { t: 1, rot: 0.5 }]
      }
    });
    rig.addAnimation('charge', {
      duration: 0.2,
      loop: true,
      tracks: {
        body: [{ t: 0, rot: 0.15, y: 1 }, { t: 0.5, rot: 0.2, y: -2 }, { t: 1, rot: 0.15, y: 1 }],
        leg1: [{ t: 0, rot: 0.75 }, { t: 0.5, rot: -0.75 }, { t: 1, rot: 0.75 }],
        leg2: [{ t: 0, rot: -0.75 }, { t: 0.5, rot: 0.75 }, { t: 1, rot: -0.75 }],
        leg3: [{ t: 0, rot: 0.75 }, { t: 0.5, rot: -0.75 }, { t: 1, rot: 0.75 }]
      }
    });
    rig.play('patrol', 0.01);
    return rig;
  };

  SG.createSpitterRig = function (assets) {
    const rig = new SkeletonRig(1);
    const T = assets.parts;
    const TEX = assets.textures;
    rig.addBone('body', null, { x: 0, y: 4 });
    rig.addBone('sprite', 'body', { x: 0, y: 18, texture: TEX.enemy_spitter, ax: 0.5, ay: 0.95, w: 46, h: 52 });
    rig.addBone('sac', 'body', { x: 2, y: -18, texture: T.eSpitterSac, ax: 0.5, ay: 0.5 });

    rig.addAnimation('idle', {
      duration: 1.0,
      loop: true,
      tracks: {
        body: [{ t: 0, sy: 1 }, { t: 0.5, sy: 1.06 }, { t: 1, sy: 1 }],
        sac: [{ t: 0, sx: 0.85, sy: 0.85 }, { t: 0.5, sx: 1.05, sy: 1.05 }, { t: 1, sx: 0.85, sy: 0.85 }]
      }
    });
    rig.addAnimation('charge', {
      duration: 0.24,
      loop: true,
      tracks: {
        body: [{ t: 0, sy: 0.88, sx: 1.12 }, { t: 0.5, sy: 0.82, sx: 1.18 }, { t: 1, sy: 0.88, sx: 1.12 }],
        sac: [{ t: 0, sx: 1.35, sy: 1.35 }, { t: 0.5, sx: 1.65, sy: 1.65 }, { t: 1, sx: 1.35, sy: 1.35 }]
      }
    });
    rig.play('idle', 0.01);
    return rig;
  };

  SG.createSwooperRig = function (assets) {
    const rig = new SkeletonRig(1);
    const T = assets.parts;
    const TEX = assets.textures;
    rig.addBone('body', null, { x: 0, y: 0 });
    rig.addBone('wingBack', 'body', { x: -4, y: -4, texture: T.eWing, ax: 0.9, ay: 0.6 });
    rig.addBone('sprite', 'body', { x: 0, y: 0, texture: TEX.enemy_swooper, ax: 0.5, ay: 0.5, w: 56, h: 46 });
    rig.addBone('wingFront', 'body', { x: 2, y: -2, texture: T.eWing, ax: 0.9, ay: 0.6 });

    rig.addAnimation('hover', {
      duration: 0.36,
      loop: true,
      tracks: {
        body: [{ t: 0, y: -2 }, { t: 0.5, y: 2 }, { t: 1, y: -2 }],
        wingBack: [{ t: 0, rot: -0.65 }, { t: 0.5, rot: 0.55 }, { t: 1, rot: -0.65 }],
        wingFront: [{ t: 0, rot: -0.4 }, { t: 0.5, rot: 0.75 }, { t: 1, rot: -0.4 }]
      }
    });
    rig.addAnimation('telegraph', {
      duration: 0.22,
      loop: true,
      tracks: {
        body: [{ t: 0, rot: -0.28 }, { t: 0.5, rot: -0.38 }, { t: 1, rot: -0.28 }],
        wingBack: [{ t: 0, rot: -0.95, sx: 1.25 }, { t: 1, rot: -0.95, sx: 1.25 }],
        wingFront: [{ t: 0, rot: -0.85, sx: 1.25 }, { t: 1, rot: -0.85, sx: 1.25 }]
      }
    });
    rig.addAnimation('swoop', {
      duration: 0.18,
      loop: true,
      tracks: {
        body: [{ t: 0, rot: 0.36, sx: 1.14 }, { t: 1, rot: 0.36, sx: 1.14 }],
        wingBack: [{ t: 0, rot: 0.45 }, { t: 0.5, rot: 0.7 }, { t: 1, rot: 0.45 }],
        wingFront: [{ t: 0, rot: 0.5 }, { t: 0.5, rot: 0.75 }, { t: 1, rot: 0.5 }]
      }
    });
    rig.play('hover', 0.01);
    return rig;
  };

  SG.createShooterRig = function (assets) {
    const rig = new SkeletonRig(1);
    const T = assets.parts;
    const TEX = assets.textures;
    rig.addBone('robe', null, { x: 0, y: 0 });
    rig.addBone('sprite', 'robe', { x: 0, y: 0, texture: TEX.enemy_shooter, ax: 0.5, ay: 0.5, w: 50, h: 56 });
    rig.addBone('core', 'robe', { x: 0, y: -2, texture: T.eShooterCore, ax: 0.5, ay: 0.5 });

    rig.addAnimation('float', {
      duration: 1.2,
      loop: true,
      tracks: {
        robe: [{ t: 0, rot: -0.07, y: -3 }, { t: 0.5, rot: 0.07, y: 3 }, { t: 1, rot: -0.07, y: -3 }],
        core: [{ t: 0, sx: 0.9, sy: 0.9 }, { t: 0.5, sx: 1.2, sy: 1.2 }, { t: 1, sx: 0.9, sy: 0.9 }]
      }
    });
    rig.addAnimation('cast', {
      duration: 0.28,
      loop: true,
      tracks: {
        robe: [{ t: 0, sx: 1.15, sy: 0.92 }, { t: 0.5, sx: 1.22, sy: 0.88 }, { t: 1, sx: 1.15, sy: 0.92 }],
        core: [{ t: 0, sx: 1.5, sy: 1.5 }, { t: 0.5, sx: 1.8, sy: 1.8 }, { t: 1, sx: 1.5, sy: 1.5 }]
      }
    });
    rig.play('float', 0.01);
    return rig;
  };

  // === Lost Lace Boss Rig (Generated Art + Articulated Void Dress & Rapier Bones) ===
  SG.createBossRig = function (assets) {
    const rig = new SkeletonRig(1);
    const T = assets.parts;
    const TEX = assets.textures;

    rig.addBone('torso', null, { x: 0, y: 2 });
    rig.addBone('dressL', 'torso', { x: -8, y: -4, texture: T.bDressHalf, ax: 0.7, ay: 0.1 });
    rig.addBone('dressR', 'torso', { x: 8, y: -4, texture: T.bDressHalf, ax: 0.7, ay: 0.1, sx: -1 });
    // Note: boss_art.png faces LEFT by default, so flip sx: -1 on sprite so facing=1 faces RIGHT!
    rig.addBone('bodySprite', 'torso', { x: 0, y: 27, texture: TEX.boss_art, ax: 0.62, ay: 0.95, w: 86, h: 86, sx: -1 });
    rig.addBone('arm', 'torso', { x: 6, y: -6 });
    rig.addBone('needle', 'arm', { x: 8, y: 0, texture: T.bNeedle, ax: 0.16, ay: 0.5, sx: 0.01, sy: 0.01 });

    rig.addAnimation('idle', {
      duration: 0.9,
      loop: true,
      tracks: {
        torso: [{ t: 0, y: 0, rot: 0.05 }, { t: 0.5, y: -3, rot: 0.09 }, { t: 1, y: 0, rot: 0.05 }],
        dressL: [{ t: 0, rot: 0.1 }, { t: 0.5, rot: 0.24 }, { t: 1, rot: 0.1 }],
        dressR: [{ t: 0, rot: -0.1 }, { t: 0.5, rot: -0.24 }, { t: 1, rot: -0.1 }]
      }
    });

    rig.addAnimation('tripleSlash', {
      duration: 0.24,
      loop: true,
      tracks: {
        torso: [{ t: 0, rot: -0.18 }, { t: 0.45, rot: 0.36, x: 10 }, { t: 1, rot: -0.12, x: 0 }],
        arm: [{ t: 0, rot: -1.0 }, { t: 0.45, rot: 0.15, x: 14 }, { t: 1, rot: -0.7, x: 0 }],
        needle: [{ t: 0, sx: 115, sy: 115 }, { t: 0.45, sx: 150, sy: 130 }, { t: 1, sx: 100, sy: 100 }]
      }
    });

    rig.addAnimation('slidingCharge', {
      duration: 0.3,
      loop: true,
      tracks: {
        torso: [{ t: 0, rot: 0.52, y: 10 }, { t: 1, rot: 0.52, y: 10 }],
        dressL: [{ t: 0, rot: 0.95, sx: 1.4 }, { t: 1, rot: 0.95, sx: 1.4 }],
        arm: [{ t: 0, rot: -0.45, x: 12 }, { t: 1, rot: -0.45, x: 12 }],
        needle: [{ t: 0, sx: 120, sy: 120 }, { t: 1, sx: 120, sy: 120 }]
      }
    });

    rig.addAnimation('spinJump', {
      duration: 0.2,
      loop: true,
      tracks: {
        torso: [{ t: 0, rot: 0 }, { t: 0.5, rot: Math.PI }, { t: 1, rot: Math.PI * 2 }],
        dressL: [{ t: 0, rot: 0.65 }, { t: 1, rot: 0.65 }],
        dressR: [{ t: 0, rot: -0.65 }, { t: 1, rot: -0.65 }]
      }
    });

    rig.addAnimation('dive', {
      duration: 0.25,
      loop: true,
      tracks: {
        torso: [{ t: 0, rot: 0.65, sx: 1.12, sy: 0.92 }, { t: 1, rot: 0.65, sx: 1.12, sy: 0.92 }],
        arm: [{ t: 0, rot: 0.45, x: 10 }, { t: 1, rot: 0.45, x: 10 }],
        needle: [{ t: 0, sx: 125, sy: 125 }, { t: 1, sx: 125, sy: 125 }]
      }
    });

    rig.addAnimation('parry', {
      duration: 0.35,
      loop: true,
      tracks: {
        torso: [{ t: 0, rot: -0.1 }, { t: 0.5, rot: -0.14 }, { t: 1, rot: -0.1 }],
        arm: [{ t: 0, rot: -1.42, x: 10, y: -4 }, { t: 1, rot: -1.42, x: 10, y: -4 }],
        needle: [{ t: 0, sx: 125, sy: 125 }, { t: 1, sx: 125, sy: 125 }]
      }
    });

    rig.addAnimation('scream', {
      duration: 0.32,
      loop: true,
      tracks: {
        torso: [{ t: 0, rot: -0.22, sx: 1.08, sy: 1.08 }, { t: 0.5, rot: -0.3, sx: 1.14, sy: 1.04 }, { t: 1, rot: -0.22, sx: 1.08, sy: 1.08 }],
        dressL: [{ t: 0, rot: 0.85, sx: 1.3 }, { t: 0.5, rot: 1.05, sx: 1.4 }, { t: 1, rot: 0.85, sx: 1.3 }],
        dressR: [{ t: 0, rot: -0.85, sx: 1.3 }, { t: 0.5, rot: -1.05, sx: 1.4 }, { t: 1, rot: -0.85, sx: 1.3 }]
      }
    });

    rig.addAnimation('castVoid', {
      duration: 0.35,
      loop: true,
      tracks: {
        torso: [{ t: 0, y: -2, rot: -0.08 }, { t: 0.5, y: -6, rot: -0.14 }, { t: 1, y: -2, rot: -0.08 }],
        arm: [{ t: 0, rot: -1.55, y: -10 }, { t: 1, rot: -1.55, y: -10 }],
        needle: [{ t: 0, sx: 110, sy: 110 }, { t: 1, sx: 110, sy: 110 }]
      }
    });

    rig.play('idle', 0.01);
    return rig;
  };

  SG.Bone = Bone;
  SG.SkeletonRig = SkeletonRig;
})(window);
