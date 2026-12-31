(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  // v8 SpriteRig: true frame-by-frame GothicVania pixel-art animation controller
  // with per-frame audited pixel anchors (canceling baked strip offsets so feet stay locked),
  // subtle procedural squash-and-stretch/lean juice, ground shadow, and afterimage frame export.
  class SpriteRig {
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

      this.sprite = new PIXI.Sprite(PIXI.Texture.EMPTY);
      this.sprite.anchor.set(0.5, 1);
      this.root.addChild(this.sprite);

      this.baseScale = opts.baseScale || 1.6;
      this.defaultFacing = opts.defaultFacing || 1; // +1 if art faces right, -1 if art faces left
      this.footOffsetY = opts.footOffsetY !== undefined ? opts.footOffsetY : 25;
      this.facing = 1;
      this.anims = {};
      this.currentAnim = '';
      this.animTime = 0;
      this.frameIdx = 0;
      this.tint = 0xffffff;

      // Dynamic juice offsets (can be manipulated externally, e.g. boss defeat tremor/dissolve)
      this.extraScaleX = 1;
      this.extraScaleY = 1;
      this.extraRot = 0;
      this.extraOffsetX = 0;
      this.extraOffsetY = 0;
      this.spriteAlpha = 1;

      // Compatibility metadata
      this.bones = { root: this.root, body: this.sprite };
    }

    addAnim(name, cfg) {
      // cfg: { frames: Texture[], indices?: number[], fps: number, loop?: bool,
      //        anchor?: [ax, ay], anchors?: Array<[ax, ay]>,
      //        lean?: number, sx?: number, sy?: number, bobAmp?: number, bobFreq?: number }
      this.anims[name] = Object.assign({
        frames: [],
        indices: null,
        fps: 10,
        loop: true,
        anchor: [0.5, 1],
        anchors: null,
        lean: 0,
        sx: 1,
        sy: 1,
        bobAmp: 0,
        bobFreq: 0,
        offsetX: 0,
        offsetY: 0
      }, cfg);
    }

    setFacing(dir) {
      this.facing = dir >= 0 ? 1 : -1;
    }

    setTint(hex) {
      this.tint = hex;
      if (this.sprite) this.sprite.tint = hex;
    }

    play(name, _blend = 0.05, force = false) {
      if (!this.anims[name]) {
        if (!this.currentAnim && Object.keys(this.anims).length > 0) {
          name = Object.keys(this.anims)[0];
        } else {
          return;
        }
      }
      if (this.currentAnim === name && !force) return;
      this.currentAnim = name;
      this.animTime = 0;
      this.frameIdx = 0;
      this._applyFrame();
    }

    update(dt) {
      this.animTime += dt;
      this._applyFrame();
    }

    _applyFrame() {
      const a = this.anims[this.currentAnim];
      if (!a) return;
      const listLen = a.indices ? a.indices.length : a.frames.length;
      let step = 0;
      if (listLen > 0) {
        const raw = Math.floor(this.animTime * a.fps);
        step = a.loop ? ((raw % listLen) + listLen) % listLen : Math.min(listLen - 1, Math.max(0, raw));
        const realIdx = a.indices ? a.indices[step] : step;
        this.frameIdx = realIdx;
        const tex = a.frames[realIdx] || a.frames[0];
        if (tex && this.sprite.texture !== tex) this.sprite.texture = tex;
        const anc = (a.anchors && a.anchors[realIdx]) || a.anchor;
        this.sprite.anchor.set(anc[0], anc[1]);
      }

      const flip = this.facing * this.defaultFacing;
      const bob = a.bobAmp ? Math.sin(this.animTime * a.bobFreq) * a.bobAmp : 0;
      this.sprite.scale.set(
        this.baseScale * a.sx * this.extraScaleX * flip,
        this.baseScale * a.sy * this.extraScaleY
      );
      this.sprite.rotation = a.lean * this.facing + this.extraRot;
      this.sprite.position.set(
        a.offsetX * this.facing + this.extraOffsetX,
        a.offsetY + bob + this.extraOffsetY
      );
      this.sprite.alpha = this.spriteAlpha;
      this.sprite.tint = this.tint;
    }

    placeAt(cx, cy) {
      this.root.position.set(cx, cy + this.footOffsetY);
    }

    getCurrentSnapshot() {
      return {
        texture: this.sprite.texture,
        x: this.root.position.x + this.sprite.position.x,
        y: this.root.position.y + this.sprite.position.y,
        scaleX: this.sprite.scale.x,
        scaleY: this.sprite.scale.y,
        anchorX: this.sprite.anchor.x,
        anchorY: this.sprite.anchor.y,
        rotation: this.sprite.rotation
      };
    }
  }

  // === 1. Player: Gothic Hero (Alucard-style crimson-cloak sword hunter, faces RIGHT +1) ===
  SG.createPlayerRig = function (assets) {
    const rig = new SpriteRig({
      baseScale: 1.65,
      defaultFacing: 1,
      footOffsetY: SG.CONST.PLAYER.H / 2,
      shadowW: 19,
      shadowH: 5
    });

    const fIdle = assets.getFrames('hero_idle');
    const fRun = assets.getFrames('hero_run');
    const fJump = assets.getFrames('hero_jump');
    const fAtk = assets.getFrames('hero_attack');
    const fCrouch = assets.getFrames('hero_crouch');
    const fHurt = assets.getFrames('hero_hurt');
    const fJAtk = assets.getFrames('hero_jump_attack');
    const fClimb = assets.getFrames('hero_climb');

    // Exact per-frame anchors removing vertical jump/climb translation baked into the raw strips
    const jumpAnchors = [
      [26 / 61, 75 / 77],
      [31 / 61, 66 / 77],
      [31 / 61, 47 / 77],
      [29 / 61, 41 / 77],
      [28 / 61, 59 / 77]
    ];
    const jAtkAnchors = [
      [32 / 84, 78 / 80],
      [37 / 84, 69 / 80],
      [37 / 84, 50 / 80],
      [33 / 84, 44 / 80],
      [35 / 84, 45 / 80],
      [34 / 84, 48 / 80]
    ];
    const climbAnchors = [
      [31 / 112, 94 / 96],
      [45 / 112, 86 / 96],
      [51 / 112, 66 / 96],
      [57 / 112, 76 / 96],
      [63 / 112, 71 / 96],
      [68 / 112, 62 / 96],
      [83 / 112, 47 / 96]
    ];

    rig.addAnim('idle', { frames: fIdle, fps: 6, loop: true, anchor: [19 / 38, 47 / 48] });
    rig.addAnim('run', { frames: fRun, fps: 16, loop: true, anchor: [32 / 66, 47 / 48] });
    rig.addAnim('jump', { frames: fJump, indices: [0, 1, 2], fps: 12, loop: false, anchors: jumpAnchors });
    rig.addAnim('doubleJump', { frames: fJump, indices: [1, 2, 3], fps: 14, loop: false, anchors: jumpAnchors, sx: 0.94, sy: 1.07 });
    rig.addAnim('fall', { frames: fJump, indices: [3, 4], fps: 8, loop: true, anchors: jumpAnchors });
    rig.addAnim('glide', { frames: fJump, indices: [2, 3], fps: 6, loop: true, anchors: jumpAnchors, sx: 1.08, sy: 0.94, lean: 0.08, bobAmp: 2.5, bobFreq: 9 });
    rig.addAnim('wallSlide', { frames: fClimb, indices: [2, 3], fps: 5, loop: true, anchors: climbAnchors, offsetX: -4 });
    rig.addAnim('dash', { frames: fRun, indices: [2, 3, 8, 9], fps: 20, loop: true, anchor: [32 / 66, 47 / 48], sx: 1.18, sy: 0.88, lean: 0.14 });
    rig.addAnim('slashFront', { frames: fAtk, indices: [1, 2, 2, 3, 4, 5], fps: 26, loop: false, anchor: [44 / 96, 47 / 48] });
    rig.addAnim('slashUp', { frames: fJAtk, indices: [2, 3, 4, 4, 5], fps: 24, loop: false, anchors: jAtkAnchors, lean: -0.18 });
    rig.addAnim('slashDown', { frames: fJAtk, indices: [3, 4, 4, 5, 2], fps: 24, loop: false, anchors: jAtkAnchors, lean: 0.24 });
    rig.addAnim('sit', { frames: fCrouch, indices: [1, 2], fps: 4, loop: false, anchor: [28 / 48, 47 / 48], offsetY: -4 });
    rig.addAnim('heal', { frames: fCrouch, indices: [1, 2], fps: 6, loop: true, anchor: [28 / 48, 47 / 48], bobAmp: 1.5, bobFreq: 10 });
    rig.addAnim('hurt', { frames: fHurt, fps: 12, loop: false, anchor: [28 / 48, 47 / 48], lean: -0.12 });

    rig.play('idle', 0.01, true);
    return rig;
  };

  // === 2. GroundWalker: Burning Ghoul (town/castle/arenas) & Clothed Skeleton (crypts/cemetery) ===
  SG.createWalkerRig = function (assets, variant = 'ghoul') {
    const isSkel = variant === 'skeleton';
    const frames = assets.getFrames(isSkel ? 'enemy_skeleton' : 'enemy_ghoul');
    const anc = isSkel ? [21 / 44, 51 / 52] : [24 / 57, 59 / 60];
    const rig = new SpriteRig({
      baseScale: isSkel ? 1.62 : 1.58,
      defaultFacing: -1, // Ansimuz enemies face LEFT by default
      footOffsetY: 19,
      shadowW: 21,
      shadowH: 5
    });

    rig.addAnim('patrol', { frames, fps: isSkel ? 10 : 11, loop: true, anchor: anc });
    // Exaggerated pullback wind-up for clear parry/dodge telegraphing
    rig.addAnim('windupSlam', { frames, indices: [0, 1], fps: 8, loop: true, anchor: anc, lean: -0.26, sx: 0.90, sy: 1.14, offsetX: -5 });
    rig.addAnim('windupUppercut', { frames, indices: [3, 4], fps: 9, loop: true, anchor: anc, lean: -0.30, sx: 1.12, sy: 0.86, offsetX: -6 });
    rig.addAnim('slamStrike', { frames, indices: [2, 5, 6], fps: 18, loop: false, anchor: anc, lean: 0.28, sx: 1.18, sy: 0.88, offsetX: 8 });
    rig.addAnim('uppercutCharge', { frames, indices: [0, 4, 5, 6], fps: 20, loop: true, anchor: anc, lean: 0.32, sx: 1.22, sy: 0.92, offsetX: 6 });
    rig.addAnim('recover', { frames, indices: [6, 7], fps: 5, loop: true, anchor: anc, lean: 0.08, sx: 1.04, sy: 0.95 });
    rig.addAnim('stagger', { frames, indices: [1, 3], fps: 10, loop: true, anchor: anc, lean: -0.34, sx: 0.94, sy: 1.04, offsetX: -4 });

    rig.play('patrol', 0.01, true);
    return rig;
  };

  // === 3. GroundSpitter: Church Crimson Wizard (5f idle + 10f hand-raised fire cast!) ===
  SG.createSpitterRig = function (assets) {
    const frames = assets.getFrames('enemy_wizard');
    const anc = [40 / 81, 65 / 66];
    const rig = new SpriteRig({
      baseScale: 1.72,
      defaultFacing: -1,
      footOffsetY: 23,
      shadowW: 20,
      shadowH: 5
    });

    rig.addAnim('idle', { frames, indices: [0, 1, 2, 3, 4], fps: 7, loop: true, anchor: anc });
    rig.addAnim('windupVolley', { frames, indices: [5, 6, 7, 8, 9, 10], fps: 12, loop: false, anchor: anc, sy: 1.06, lean: -0.08 });
    rig.addAnim('windupRetreat', { frames, indices: [6, 8, 9, 10], fps: 14, loop: false, anchor: anc, lean: -0.14 });
    rig.addAnim('spitSnap', { frames, indices: [11, 12, 13, 14], fps: 13, loop: false, anchor: anc, lean: 0.10, sx: 1.08 });
    rig.addAnim('stagger', { frames, indices: [0, 14], fps: 8, loop: true, anchor: anc, lean: -0.24 });

    rig.play('idle', 0.01, true);
    return rig;
  };

  // === 4. FlyingSwooper: GothicVania Fire Skull (8f raging crimson flame skull) ===
  SG.createSwooperRig = function (assets) {
    const frames = assets.getFrames('enemy_skull');
    const anc = [44 / 96, 66 / 112];
    const rig = new SpriteRig({
      baseScale: 0.82,
      defaultFacing: -1,
      footOffsetY: 0,
      shadowW: 0
    });

    rig.addAnim('hover', { frames, fps: 11, loop: true, anchor: anc, bobAmp: 4, bobFreq: 5 });
    rig.addAnim('windupSwoop', { frames, indices: [0, 1, 2, 7], fps: 16, loop: true, anchor: anc, sx: 0.88, sy: 1.15, lean: -0.25 });
    rig.addAnim('swoopDive', { frames, indices: [2, 3, 4, 5], fps: 18, loop: true, anchor: anc, sx: 1.24, sy: 0.84, lean: 0.28 });
    rig.addAnim('brakeRecover', { frames, fps: 9, loop: true, anchor: anc, lean: -0.12 });
    rig.addAnim('stagger', { frames, indices: [4, 6], fps: 14, loop: true, anchor: anc, sx: 0.92, sy: 1.08, lean: -0.4 });

    rig.play('hover', 0.01, true);
    return rig;
  };

  // === 5. FlyingShooter: GothicVania Spectral Ghost (7f idle + 4f dual-claw shriek cast!) ===
  SG.createShooterRig = function (assets) {
    const fIdle = assets.getFrames('enemy_ghost_idle');
    const fShriek = assets.getFrames('enemy_ghost_shriek');
    const rig = new SpriteRig({
      baseScale: 1.38,
      defaultFacing: -1,
      footOffsetY: 0,
      shadowW: 0
    });

    rig.addAnim('float', { frames: fIdle, fps: 9, loop: true, anchor: [0.5, 0.52], bobAmp: 4.5, bobFreq: 4.2 });
    rig.addAnim('windupCast', { frames: fShriek, indices: [0, 1, 2, 3], fps: 8, loop: false, anchor: [0.5, 0.52], sy: 1.08 });
    rig.addAnim('castRelease', { frames: fShriek, indices: [3, 2, 1], fps: 10, loop: false, anchor: [0.5, 0.52], sx: 1.14 });
    rig.addAnim('stagger', { frames: fShriek, indices: [1, 2], fps: 12, loop: true, anchor: [0.5, 0.52], lean: -0.22 });

    rig.play('float', 0.01, true);
    return rig;
  };

  // === 6. Final Boss: Void Reaver / 渊翼魔君 (GothicVania Demon Archlord, faces LEFT -1) ===
  SG.createBossRig = function (assets) {
    const fIdle = assets.getFrames('boss_idle');
    const fAtk = assets.getFrames('boss_attack');
    const ancIdle = [76 / 160, 126 / 144];
    const ancAtk = [100 / 192, 170 / 176]; // exact (+24, +44) registration offset from idle

    const rig = new SpriteRig({
      baseScale: 1.56,
      defaultFacing: -1,
      footOffsetY: 36, // matches boss h/2 (boss h=72)
      shadowW: 62,
      shadowH: 13,
      shadowAlpha: 0.48
    });

    rig.addAnim('idle', { frames: fIdle, fps: 8, loop: true, anchor: ancIdle, bobAmp: 4, bobFreq: 3.2 });
    rig.addAnim('scream', { frames: fAtk, indices: [0, 1, 6, 7, 6, 7], fps: 10, loop: true, anchor: ancAtk, sy: 1.06 });
    rig.addAnim('tripleSlash', { frames: fAtk, indices: [2, 3, 4, 6, 7], fps: 16, loop: true, anchor: ancAtk, lean: 0.14, sx: 1.08 });
    rig.addAnim('slidingCharge', { frames: fAtk, indices: [2, 3, 4, 5], fps: 14, loop: true, anchor: ancAtk, lean: 0.22, sx: 1.14, sy: 0.90 });
    rig.addAnim('spinJump', { frames: fAtk, indices: [3, 4, 5], fps: 18, loop: true, anchor: ancAtk, sy: 0.96 });
    rig.addAnim('dive', { frames: fAtk, indices: [1, 2], fps: 12, loop: true, anchor: ancAtk, lean: 0.28, sx: 0.94, sy: 1.10 });
    rig.addAnim('parry', { frames: fAtk, indices: [1, 2], fps: 7, loop: true, anchor: ancAtk, sx: 0.94, sy: 1.04 });
    rig.addAnim('castVoid', { frames: fAtk, indices: [0, 1, 5, 6, 7], fps: 11, loop: false, anchor: ancAtk, sy: 1.05 });

    // Dedicated defeat-sequence poses: coiled collapse -> agonized roar skyward -> final shatter
    rig.addAnim('dyingCollapse', { frames: fAtk, indices: [1, 2], fps: 6, loop: true, anchor: ancAtk, sx: 1.06, sy: 0.88, lean: 0.12, offsetY: 14 });
    rig.addAnim('dyingOverload', { frames: fAtk, indices: [3, 4, 6, 7], fps: 12, loop: true, anchor: ancAtk, sx: 0.96, sy: 1.08, offsetY: 4 });
    rig.addAnim('dyingShatter', { frames: fAtk, indices: [6, 7], fps: 16, loop: true, anchor: ancAtk, sx: 1.08, sy: 1.18 });

    rig.play('idle', 0.01, true);
    return rig;
  };

  SG.SpriteRig = SpriteRig;
  SG.SkeletonRig = SpriteRig; // backward-compatible alias
})(window);
