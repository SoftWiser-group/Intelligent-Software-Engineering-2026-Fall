// Boss 战：虚空掠夺者 · 渊翼魔君（BS-01 ~ BS-10, ST-01 ~ ST-03, M1 ~ M14, PH-00 ~ PH-08, AS-05, AS-07, FX-12 ~ FX-23, 补充 2 & 4）
import { BOSS_CFG, HITSTOP } from './constants.js';
import { clamp, circleRectOverlap, decay, randRange, rectOverlap, sectorRectOverlap, smoothstep } from './physics.js';

const BOSS_ANIMS = {
  idle: { sheet: 'boss_idle', frames: [0, 1, 2, 3, 4, 5], fps: 8, loop: true, fade: 0.06 },
  windup: { sheet: 'boss_attack', frames: [0, 1, 2], fps: 12, loop: false, lean: -0.14, sx: 0.94, sy: 1.07, fade: 0.04 },
  attack: { sheet: 'boss_attack', frames: [2, 3, 4, 5, 6, 7], fps: 22, loop: false, lean: 0.14, sx: 1.09, sy: 0.94, fade: 0.02 },
  dash: { sheet: 'boss_attack', frames: [3, 4, 5, 6], fps: 20, loop: true, lean: 0.16, sx: 1.15, sy: 0.91, fade: 0.03 },
  dive: { sheet: 'boss_attack', frames: [4, 5, 6, 7], fps: 22, loop: true, lean: 0.30, sx: 0.94, sy: 1.10, fade: 0.03 },
  parry: { sheet: 'boss_attack', frames: [1, 2, 3], fps: 8, loop: true, sx: 0.96, sy: 1.06, fade: 0.04 },
  breath_charge: { sheet: 'boss_breath_attack', frames: [0, 1, 2], fps: 10, loop: false, fade: 0.05 },
  breath: { sheet: 'boss_breath_attack', frames: [3, 4, 5, 6, 7, 8, 9], fps: 15, loop: true, fade: 0.03 },
  breath_end: { sheet: 'boss_breath_attack', frames: [9, 10], fps: 10, loop: false, fade: 0.04 },
  roar: { sheet: 'boss_breath_attack', frames: [1, 2, 3, 4, 5], fps: 12, loop: true, sx: 1.09, sy: 1.08, fade: 0.05 },
  stagger: { sheet: 'boss_idle', frames: [3, 4], fps: 4, loop: true, sx: 1.09, sy: 0.87, lean: -0.12, offsetY: 8, fade: 0.06 },
  hover: { sheet: 'boss_idle', frames: [0, 1, 2, 3, 4, 5], fps: 11, loop: true, bobAmp: 5, bobFreq: 5.5, fade: 0.06 },
  sink: { sheet: 'boss_idle', frames: [2, 3, 4], fps: 10, loop: true, sx: 1.12, sy: 0.65, offsetY: 16, fade: 0.04 },
  recover: { sheet: 'boss_idle', frames: [0, 1, 2, 3], fps: 6, loop: true, fade: 0.06 },
};

const M1_TARGETS = [6250, 6500, 6750, 7000, 7250];
const M4_SLOTS = [6320, 6750, 7180];

export class Boss {
  constructor(textures, frames, hazardLayer, auraLayer, bossLayer, vfx, audio, projectiles) {
    this.textures = textures;
    this.frames = frames;
    this.hazardLayer = hazardLayer;
    this.auraLayer = auraLayer;
    this.bossLayer = bossLayer;
    this.vfx = vfx;
    this.audio = audio;
    this.projectiles = projectiles;

    this.w = BOSS_CFG.w;
    this.h = BOSS_CFG.h;

    // 危险物绘制层（AS-13 第 3 步）
    this.hazardGfx = new PIXI.Graphics();
    this.hazardAddGfx = new PIXI.Graphics();
    this.hazardAddGfx.blendMode = PIXI.BLEND_MODES.ADD;
    this.hazardSpriteLayer = new PIXI.Container();
    this.hazardLayer.addChild(this.hazardGfx, this.hazardSpriteLayer, this.hazardAddGfx);

    // 阶段光环层（FX-13）
    this.auraGlow = new PIXI.Sprite(textures.vfx_glow);
    this.auraGlow.anchor.set(0.5);
    this.auraGlow.blendMode = PIXI.BLEND_MODES.ADD;
    this.auraRune = new PIXI.Sprite(textures.vfx_rune_circle);
    this.auraRune.anchor.set(0.5);
    this.auraRune.blendMode = PIXI.BLEND_MODES.ADD;
    this.auraLayer.addChild(this.auraGlow, this.auraRune);

    // Boss 本体层（AS-05, AS-07）
    this.root = new PIXI.Container();
    this.shadow = new PIXI.Graphics();
    this.shadow.beginFill(0x090512, 0.42).drawEllipse(0, 2, 34, 7).endFill();

    this.fadeSpr = new PIXI.Sprite(frames.boss_idle[0]);
    this.fadeSpr.visible = false;
    this.mainSpr = new PIXI.Sprite(frames.boss_idle[0]);

    this.breathFxLayer = new PIXI.Container();
    this.parryShieldGfx = new PIXI.Graphics();
    this.parryShieldGfx.blendMode = PIXI.BLEND_MODES.ADD;

    this.root.addChild(this.shadow, this.fadeSpr, this.mainSpr, this.parryShieldGfx);
    this.bossLayer.addChild(this.root, this.breathFxLayer);

    // 吐息火焰贴图（FX-17）
    this.breathSprites = [];
    for (let i = 0; i < 4; i++) {
      const sp = new PIXI.Sprite(frames.fx_hell_fire[0]);
      sp.anchor.set(0.5, 0.5);
      sp.blendMode = PIXI.BLEND_MODES.ADD;
      sp.visible = false;
      this.breathFxLayer.addChild(sp);
      this.breathSprites.push(sp);
    }
    this.breathGfx = new PIXI.Graphics();
    this.breathGfx.blendMode = PIXI.BLEND_MODES.ADD;
    this.breathFxLayer.addChild(this.breathGfx);

    this.reset(7080);
  }

  getCenterX() {
    return this.x + this.w * 0.5;
  }

  getCenterY() {
    return this.y + this.h * 0.5;
  }

  getTempo() {
    return BOSS_CFG.tempo[this.phase] || 1.0;
  }

  reset(spawnX = 7080) {
    this.spawnX = spawnX;
    this.x = spawnX;
    this.y = BOSS_CFG.floorY - this.h;
    this.vx = 0;
    this.vy = 0;
    this.facing = -1;
    this.hp = BOSS_CFG.maxHp;
    this.maxHp = BOSS_CFG.maxHp;
    this.phase = 1;
    this.active = false;
    this.defeated = false;

    this.visible = true;
    this.hittable = true;
    this.contactDmg = true;
    this.emergeProtectTimer = 0;

    this.state = 'dormant'; // dormant, intro_pan, intro_roar, intro_return, idle, move, recover, stagger, phase_trans, dying
    this.stateTimer = 0;
    this.subStep = 0;
    this.currentMove = null;
    this.lastMove = null;
    this.m12Cooldown = 0;

    this.staggerCount = 0;
    this.staggerPending = false;
    this.hurtTintTimer = 0;
    this.knockTimer = 0;
    this.knockVx = 0;

    this.breathAngle = 0;
    this.customRot = 0;
    this.animKey = 'idle';
    this.animTime = 0;
    this.fadeTimer = 0;
    this.fadeDuration = 0.06;
    this.fadeSpr.visible = false;
    this.ghostTimer = 0;

    this.outroTime = -1;
    this.outroBurstTimer = 0;
    this.outroCoreBroken = false;
    this.outroBannerShown = false;

    this.phaseTransStart = { x: 0, y: 0 };
    this.phaseTransTarget = { x: 0, y: 0 };
    this.phaseTransNext = 2;

    this._clearHazards();
    this.root.visible = true;
    this.mainSpr.alpha = 1;
    this.auraGlow.visible = false;
    this.auraRune.visible = false;
    this._syncVisual(0, 0);
  }

  _clearHazards() {
    this.m2Spikes = [];
    this.m8Pillars = [];
    this.m9Cores = [];
    this.m10Puddles = [];
    this.m10Scythes = [];
    this.m11Waves = [];
    this.m12Circles = [];
    this.m12Wave = null;
    this.projectiles.removeByKind(['boss_m9', 'boss_m10']);

    this.hazardGfx.clear();
    this.hazardAddGfx.clear();
    while (this.hazardSpriteLayer.children.length > 0) {
      const ch = this.hazardSpriteLayer.removeChildAt(0);
      ch.destroy({ children: true });
    }
    this.breathGfx.clear();
    for (const sp of this.breathSprites) sp.visible = false;
    this.parryShieldGfx.clear();
  }

  // BR-02 触发开场
  startIntro(world, player) {
    if (this.active || this.defeated) return;
    this.active = true;
    this.facing = player.getCenterX() >= this.getCenterX() ? 1 : -1;
    this.state = 'intro_pan';
    this.stateTimer = 0.6;
    world.bossGateClosed = true;
    world.startBossIntroCam(player);
  }

  isControlsLocked() {
    return (
      this.state === 'intro_pan' ||
      this.state === 'intro_roar' ||
      this.state === 'intro_return' ||
      this.state === 'dying'
    );
  }

  isBarVisible() {
    return this.active && !this.defeated && this.state !== 'dormant';
  }

  // 玩家攻击命中 Boss（BS-03, BS-04, ST-01, M7-2）
  onPlayerHit(dmg, player, world, callbacks) {
    if (!this.active || !this.hittable || this.state === 'dormant' || this.state === 'dying') {
      return { hit: false };
    }

    // M7-2 架招弹反
    if (this.state === 'move' && this.currentMove === 'M7' && this.subStep === 1) {
      this.audio.play('parry');
      callbacks.triggerHitstop(HITSTOP.BOSS_PARRY);
      world.triggerShake(7, 0.2);
      this.vfx.spawnFlash(this.getCenterX() + this.facing * 24, this.getCenterY(), 0x52dcff, 128);
      this.vfx.spawnRing(this.getCenterX() + this.facing * 24, this.getCenterY(), 92, 0x52dcff, 0.28);
      this.vfx.spawnSparks(this.getCenterX() + this.facing * 24, this.getCenterY(), 14, 0xfff5d0);

      // 反击突进 M7-2
      this.facing = player.getCenterX() >= this.getCenterX() ? 1 : -1;
      this.subStep = 2;
      this.stateTimer = 0.2;
      this.vx = this.facing * 640;
      this.vy = 0;
      this.audio.play('slash');
      this.vfx.spawnSlash(this, 82, this.facing > 0 ? 0 : Math.PI, this.facing < 0, this.facing * 44, -6, 0x52dcff);
      return { hit: true, parried: true };
    }

    // 正常扣血
    this.hp = Math.max(0, this.hp - dmg);
    this.hurtTintTimer = 0.12;
    this.audio.play('hit');
    callbacks.triggerHitstop(HITSTOP.HIT_BOSS);

    const cx = this.getCenterX();
    const cy = this.getCenterY();
    this.vfx.spawnFlash(cx, cy, 0xfff0b0, 108);
    this.vfx.spawnSparks(cx, cy, 10, 0xffd27a);

    // 击退 BS-04（仅站在地面且处于收招或硬直状态）
    if (this.y >= BOSS_CFG.floorY - this.h - 1 && (this.state === 'recover' || this.state === 'stagger')) {
      const k = cx >= player.getCenterX() ? 1 : -1;
      if (this.state === 'stagger') {
        this.knockVx = 260 * k;
        this.knockTimer = 0.12;
        this.stateTimer = Math.max(0, this.stateTimer - 0.25); // ST-03
      } else {
        this.knockVx = 150 * k;
        this.knockTimer = 0.1;
      }
    } else if (this.state === 'stagger') {
      this.stateTimer = Math.max(0, this.stateTimer - 0.25);
    }

    // HP <= 0 触发终结演出 PH-07
    if (this.hp <= 0) {
      this._enterDeathSequence(world, callbacks);
      return { hit: true, killed: true };
    }

    // 硬直计数 ST-01
    if (this.state !== 'stagger' && this.state !== 'phase_trans' && this.state !== 'dying') {
      this.staggerCount += 1;
      const threshold = this.phase === 1 ? 14 : (this.phase === 2 ? 12 : 10);
      if (this.staggerCount >= threshold) {
        this.staggerCount = 0;
        if (this.currentMove !== 'M12') {
          if (this.y >= BOSS_CFG.floorY - this.h - 1) {
            this._enterStagger();
          } else {
            this.staggerPending = true;
          }
        }
      }
    }

    // 检查阶段转换（若当前处于空闲/收招/硬直立即转阶段）
    if (this.state === 'idle' || this.state === 'recover' || this.state === 'stagger') {
      this._checkPhaseTransition(world);
    }

    return { hit: true };
  }

  _enterStagger() {
    this.state = 'stagger';
    this.stateTimer = 1.9;
    this.currentMove = null;
    this.staggerPending = false;
    this.vx = 0;
    this.vy = 0;
    this.y = BOSS_CFG.floorY - this.h;
    this.customRot = 0;
    this.visible = true;
    this.hittable = true;
    this.contactDmg = true;
    this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 92, 0xffe27a, 0.32);
  }

  _checkPhaseTransition(world) {
    if (this.phase === 1 && this.hp <= BOSS_CFG.p2TriggerHp) {
      this._startPhaseTransition(2, world);
      return true;
    }
    if (this.phase === 2 && this.hp <= BOSS_CFG.p3TriggerHp) {
      this._startPhaseTransition(3, world);
      return true;
    }
    return false;
  }

  _startPhaseTransition(nextPhase, world) {
    this._clearHazards();
    this.state = 'phase_trans';
    this.subStep = 0;
    this.stateTimer = 0.45;
    this.currentMove = null;
    this.staggerPending = false;
    this.vx = 0;
    this.vy = 0;
    this.customRot = 0;
    this.visible = true;
    this.hittable = true;
    this.contactDmg = true;
    this.phaseTransNext = nextPhase;
    this.phaseTransStart = { x: this.x, y: this.y };
    this.phaseTransTarget = {
      x: BOSS_CFG.midX - this.w * 0.5,
      y: (nextPhase === 2 ? 2260 : 2240) - this.h * 0.5,
    };
    this.audio.play('boss_void');
  }

  _enterDeathSequence(world, callbacks) {
    this._clearHazards();
    this.state = 'dying';
    this.currentMove = null;
    this.vx = 0;
    this.vy = 0;
    this.customRot = 0;
    this.visible = true;
    this.hittable = false;
    this.contactDmg = false;
    this.outroTime = 0;
    this.outroBurstTimer = 0;
    this.outroCoreBroken = false;
    this.outroBannerShown = false;
    world.bossGateClosed = false;
    this.audio.play('boss_roar');
    world.triggerShake(10, 0.45);
    callbacks.onBossDyingStart();
  }

  _chooseNextMove(player) {
    const hDist = Math.abs(player.getCenterX() - this.getCenterX());
    const isNear = hDist < BOSS_CFG.nearDist;

    // P3 M12 优先抽取（BS-06）
    if (this.phase === 3 && this.m12Cooldown <= 0 && this.lastMove !== 'M12' && Math.random() < 0.28) {
      return 'M12';
    }

    const pool = ['M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'M7', 'M8', 'M14'];
    if (this.phase >= 2) pool.push('M9', 'M10', 'M11');
    if (this.phase >= 3) pool.push('M12', 'M13');

    const candidates = pool.filter((m) => {
      if (m === this.lastMove) return false;
      if (m === 'M2' && isNear) return false;
      if ((m === 'M3' || m === 'M7') && !isNear) return false;
      if (m === 'M14' && hDist >= 260) return false;
      if (m === 'M12' && this.m12Cooldown > 0) return false;
      return true;
    });

    if (candidates.length === 0) return 'M1';
    return candidates[Math.floor(Math.random() * candidates.length)];
  }

  _startMove(moveId, player, world) {
    const c = this.getTempo();
    this.state = 'move';
    this.currentMove = moveId;
    this.lastMove = moveId;
    this.subStep = 0;
    this.vx = 0;
    this.vy = 0;
    this.customRot = 0;
    this.facing = player.getCenterX() >= this.getCenterX() ? 1 : -1;

    // BS-05 选招预警
    this.vfx.spawnWarnFlash(this.getCenterX() + this.facing * 26, this.getCenterY() - 10, BOSS_CFG.auraColors[this.phase]);

    switch (moveId) {
      case 'M1': // 遁地突袭
        this.stateTimer = 0.28 * c;
        this.contactDmg = false;
        this.audio.play('boss_void');
        break;
      case 'M2': // 虚空突进 + 尖刺 + 收尾挥砍
        this.stateTimer = 0.44 * c;
        this.m2SpikeTimer = 0;
        break;
      case 'M3': // 升龙斩
        this.stateTimer = 0.36 * c;
        break;
      case 'M4': // 空中俯冲
        this.stateTimer = 0.34 * c;
        this.m4Start = { x: this.x, y: this.y };
        this.m4TargetX = M4_SLOTS[Math.floor(Math.random() * M4_SLOTS.length)] - this.w * 0.5;
        this.audio.play('boss_void');
        break;
      case 'M5': // 地面吐息
        this.stateTimer = 0.52 * c;
        this.breathAngle = this.facing > 0 ? 0 : Math.PI;
        break;
      case 'M6': // 空中斜向吐息
        this.stateTimer = 0.32 * c;
        this.m6Start = { x: this.x, y: this.y };
        this.m6TargetX = (player.getCenterX() < BOSS_CFG.midX ? 7140 : 6360) - this.w * 0.5;
        this.m6TargetY = 2050 - this.h * 0.5;
        this.audio.play('boss_void');
        break;
      case 'M7': // 架招反击
        this.stateTimer = 0.22 * c;
        break;
      case 'M8': // 深渊触手地刺柱
        this.stateTimer = 0.42 * c;
        break;
      case 'M9': // 蓄力星核飞镖
        this.stateTimer = 0.38 * c;
        break;
      case 'M10': // 虚空液滴与镰爪
        this.stateTimer = 0.44 * c;
        break;
      case 'M11': // 虚空巨浪
        this.stateTimer = 0.36 * c;
        this.m11Start = { x: this.x, y: this.y };
        this.m11Side = player.getCenterX() < BOSS_CFG.midX ? 1 : -1; // Boss 移到远离玩家一侧
        this.m11TargetX = this.m11Side > 0 ? 7260 - this.w * 0.5 : 6240 - this.w * 0.5;
        this.audio.play('boss_void');
        break;
      case 'M12': // 终焉圆阵斩（P3）
        this.m12Cooldown = 14;
        this.stateTimer = 0.42;
        this.m12Start = { x: this.x, y: this.y };
        this.m12Target = { x: BOSS_CFG.midX - this.w * 0.5, y: 2140 - this.h * 0.5 };
        this.audio.play('boss_roar');
        break;
      case 'M13': // 三连空降伏击（P3）
        this.m13Count = 0;
        this.stateTimer = 0.24 * c;
        this.contactDmg = false;
        this.audio.play('boss_void');
        break;
      case 'M14': // 地面二连斩
        this.m14SlashIdx = 0;
        this.stateTimer = 0.36 * c;
        break;
      default:
        this._finishMove(0.5);
        break;
    }
  }

  _finishMove(recoverDur, world) {
    const c = this.getTempo();
    this.currentMove = null;
    this.vx = 0;
    this.vy = 0;
    this.customRot = 0;
    this.visible = true;
    this.hittable = true;
    this.contactDmg = this.emergeProtectTimer <= 0;
    this.y = BOSS_CFG.floorY - this.h;

    if (world && this._checkPhaseTransition(world)) return;
    if (this.staggerPending) {
      this._enterStagger();
      return;
    }

    this.state = 'recover';
    this.stateTimer = recoverDur * c;
  }

  update(dt, gameTime, player, world, onPlayerHit, callbacks) {
    if (this.hurtTintTimer > 0) this.hurtTintTimer = Math.max(0, this.hurtTintTimer - dt);
    if (this.emergeProtectTimer > 0) {
      this.emergeProtectTimer = Math.max(0, this.emergeProtectTimer - dt);
      if (this.emergeProtectTimer <= 0 && this.state !== 'dying' && !(this.currentMove === 'M12' && this.subStep === 3)) {
        this.contactDmg = true;
      }
    }
    if (this.m12Cooldown > 0) this.m12Cooldown = Math.max(0, this.m12Cooldown - dt);

    // 击退移动 BS-04
    if (this.knockTimer > 0) {
      this.knockTimer -= dt;
      this.x = clamp(this.x + this.knockVx * dt, BOSS_CFG.minX, BOSS_CFG.maxX);
    }

    // 终结演出 PH-07
    if (this.state === 'dying') {
      this._updateDeathSequence(dt, gameTime, world, callbacks);
      this._syncVisual(dt, gameTime);
      return;
    }

    if (!this.active || this.state === 'dormant') {
      this._syncVisual(dt, gameTime);
      return;
    }

    let frameAttackHit = false;
    let frameAttackDmg = 0;
    let frameAttackSrcX = this.getCenterX();
    let frameAttackSrcY = this.getCenterY();

    const recordAttack = (dmg, sx = this.getCenterX(), sy = this.getCenterY()) => {
      if (!frameAttackHit || dmg > frameAttackDmg) {
        frameAttackHit = true;
        frameAttackDmg = dmg;
        frameAttackSrcX = sx;
        frameAttackSrcY = sy;
      }
    };

    // 状态机推进
    if (this.state === 'intro_pan') {
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        this.state = 'intro_roar';
        this.stateTimer = 1.35;
        this.audio.play('boss_roar');
        world.triggerShake(8, 0.6);
        const uv = world.worldToScreenUV(this.getCenterX(), this.getCenterY());
        this.vfx.triggerShockwave(uv.u, uv.v, 0.65, 0.45);
        this.vfx.spawnRays(this.getCenterX(), this.getCenterY(), 320, 0x8b42ff, 0.8);
        this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 180, 0x9b4cff, 0.45);
        this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 120, 0x52dcff, 0.35);
      }
    } else if (this.state === 'intro_roar') {
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        this.state = 'intro_return';
        this.stateTimer = 0.6;
        world.startBossIntroReturnCam(this);
      }
    } else if (this.state === 'intro_return') {
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        this.state = 'idle';
        this.stateTimer = 0.55;
      }
    } else if (this.state === 'phase_trans') {
      this._updatePhaseTransition(dt, world, player);
    } else if (this.state === 'stagger') {
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        this.state = 'idle';
        this.stateTimer = 0.2;
      }
    } else if (this.state === 'recover' || this.state === 'idle') {
      this.facing = player.getCenterX() >= this.getCenterX() ? 1 : -1;
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        if (!this._checkPhaseTransition(world)) {
          const next = this._chooseNextMove(player);
          this._startMove(next, player, world);
        }
      }
    } else if (this.state === 'move') {
      this._updateMove(dt, gameTime, player, world, recordAttack);
    }

    // 边界钳制 BS-01
    this.x = clamp(this.x, BOSS_CFG.minX, BOSS_CFG.maxX);
    this.y = Math.max(BOSS_CFG.minY, this.y);

    // 结算本体攻击与接触伤害（BS-02：同帧只结算一次，攻击判定优先）
    if (frameAttackHit) {
      onPlayerHit(frameAttackDmg, frameAttackSrcX, frameAttackSrcY);
    } else if (this.contactDmg && this.visible && rectOverlap(this, player)) {
      onPlayerHit(1, this.getCenterX(), this.getCenterY());
    }

    // 更新全部场地危险物
    this._updateHazards(dt, gameTime, player, world, onPlayerHit);

    // 同步渲染
    this._syncVisual(dt, gameTime);
  }

  _updatePhaseTransition(dt, world, player) {
    if (this.subStep === 0) {
      this.stateTimer -= dt;
      const k = smoothstep(1 - this.stateTimer / 0.45);
      this.x = this.phaseTransStart.x + (this.phaseTransTarget.x - this.phaseTransStart.x) * k;
      this.y = this.phaseTransStart.y + (this.phaseTransTarget.y - this.phaseTransStart.y) * k;
      if (this.stateTimer <= 0) {
        this.subStep = 1;
        this.phase = this.phaseTransNext;
        const isP3 = this.phase === 3;
        this.stateTimer = isP3 ? 1.4 : 1.2;
        this.audio.play('boss_roar');
        world.triggerShake(isP3 ? 12 : 9, isP3 ? 0.75 : 0.6);
        const uv = world.worldToScreenUV(this.getCenterX(), this.getCenterY());
        this.vfx.triggerShockwave(uv.u, uv.v, isP3 ? 1.35 : 1.1, isP3 ? 0.88 : 0.72);
        this.vfx.triggerFlash(isP3 ? 0xffe07a : 0x9b4cff, isP3 ? 0.4 : 0.35, isP3 ? 0.52 : 0.42);
        this.vfx.spawnRays(this.getCenterX(), this.getCenterY(), isP3 ? 380 : 340, isP3 ? 0xffb84a : 0xc860ff, isP3 ? 1.0 : 0.9);
        this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 220, isP3 ? 0xffb84a : 0xc860ff, 0.48);
      }
    } else if (this.subStep === 1) {
      this.stateTimer -= dt;
      if (Math.random() < 0.35) {
        this.vfx.spawnInhale(this.getCenterX(), this.getCenterY(), 95, 2, BOSS_CFG.auraColors[this.phase], 0.32);
      }
      if (this.stateTimer <= 0) {
        this.subStep = 2;
        this.stateTimer = 0.35;
        this.phaseTransStart = { x: this.x, y: this.y };
      }
    } else if (this.subStep === 2) {
      this.stateTimer -= dt;
      const k = smoothstep(1 - this.stateTimer / 0.35);
      this.y = this.phaseTransStart.y + (BOSS_CFG.floorY - this.h - this.phaseTransStart.y) * k;
      if (this.stateTimer <= 0) {
        this.y = BOSS_CFG.floorY - this.h;
        if (this.phase === 3) {
          this._startMove('M12', player, world); // PH-06 立刻施放 M12
        } else {
          this.state = 'idle';
          this.stateTimer = 0.45;
        }
      }
    }
  }

  _updateMove(dt, gameTime, player, world, recordAttack) {
    const c = this.getTempo();
    const pcx = player.getCenterX();
    const pcy = player.getCenterY();

    switch (this.currentMove) {
      case 'M1': {
        // M1-1 下沉 -> M1-2 隐身选位 -> M1-3 破土
        if (this.subStep === 0) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.48 * c;
            this.visible = false;
            this.hittable = false;
            this.contactDmg = false;
            // 选距玩家水平距离在 [140, 320] 的候选点
            const near = M1_TARGETS.filter((tx) => {
              const d = Math.abs(tx - pcx);
              return d >= 140 && d <= 320;
            });
            const pick = near.length > 0
              ? near[Math.floor(Math.random() * near.length)]
              : M1_TARGETS[Math.floor(Math.random() * M1_TARGETS.length)];
            this.m1TargetX = pick;
            this.vfx.playAnim('fx_ghost_vanish', this.getCenterX(), this.getCenterY());
          }
        } else if (this.subStep === 1) {
          this.stateTimer -= dt;
          if (Math.random() < 0.35) {
            this.vfx.spawnParticle(this.m1TargetX + randRange(-26, 26), BOSS_CFG.floorY - 4, {
              color: 0x9b4cff,
              minSpeed: 20,
              maxSpeed: 80,
              gravity: -60,
            });
          }
          if (this.stateTimer <= 0) {
            this.subStep = 2;
            this.x = clamp(this.m1TargetX - this.w * 0.5, BOSS_CFG.minX, BOSS_CFG.maxX);
            this.y = BOSS_CFG.floorY - this.h;
            this.facing = pcx >= this.getCenterX() ? 1 : -1;
            this.visible = true;
            this.hittable = true;
            this.contactDmg = false;
            this.emergeProtectTimer = 0.3;
            this.audio.play('boss_void');
            this.vfx.playAnim('fx_dark_bolt', this.getCenterX(), BOSS_CFG.floorY);
            this.vfx.spawnRing(this.getCenterX(), BOSS_CFG.floorY - 12, 85, 0x9b4cff, 0.3);
            this.stateTimer = 0.24 * c;
          }
        } else {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            // 破土后若近距 60% 派生 M14，否则 55% 派生 M2
            const hDist = Math.abs(pcx - this.getCenterX());
            if (hDist < BOSS_CFG.nearDist && Math.random() < 0.6) {
              this._startMove('M14', player, world);
            } else if (Math.random() < 0.55) {
              this._startMove('M2', player, world);
            } else {
              this._finishMove(0.42, world);
            }
          }
        }
        break;
      }

      case 'M2': {
        // M2-1 前摇 -> M2-2 突进留刺 -> M2-3 收尾挥砍
        if (this.subStep === 0) {
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.52;
            this.vx = this.facing * 790;
            this.m2SpikeTimer = 0;
            this.audio.play('slash');
          }
        } else if (this.subStep === 1) {
          this.x += this.vx * dt;
          this.stateTimer -= dt;
          this.ghostTimer -= dt;
          if (this.ghostTimer <= 0) {
            this.ghostTimer = 0.038;
            this.vfx.spawnAfterimage(this.mainSpr, this.root.x + this.mainSpr.x, this.root.y + this.mainSpr.y, BOSS_CFG.auraColors[this.phase]);
          }
          this.m2SpikeTimer -= dt;
          if (this.m2SpikeTimer <= 0) {
            this.m2SpikeTimer = 0.085;
            this.m2Spikes.push({ x: this.getCenterX(), age: 0, warn: 0.42, active: 0.55, fade: 0.25 });
          }
          if (rectOverlap({ x: this.x - 10, y: this.y - 4, w: this.w + 20, h: this.h + 4 }, player)) {
            recordAttack(2);
          }
          const hitWall = this.x <= BOSS_CFG.minX || this.x >= BOSS_CFG.maxX;
          if (this.stateTimer <= 0 || hitWall) {
            this.subStep = 2;
            this.vx = 0;
            this.stateTimer = 0.24;
            this.facing = pcx >= this.getCenterX() ? 1 : -1;
            this.audio.play('slash');
            this.vfx.spawnSlash(this, 88, this.facing > 0 ? 0 : Math.PI, this.facing < 0, this.facing * 48, -6, BOSS_CFG.auraColors[this.phase]);
          }
        } else {
          this.stateTimer -= dt;
          if (this.stateTimer > 0.08) {
            const hb = this.facing > 0
              ? { x: this.x + this.w - 8, y: this.y - 12, w: 96, h: this.h + 18 }
              : { x: this.x - 88, y: this.y - 12, w: 96, h: this.h + 18 };
            if (rectOverlap(hb, player)) recordAttack(2);
          }
          if (this.stateTimer <= 0) {
            this._finishMove(0.54, world);
          }
        }
        break;
      }

      case 'M3': {
        // M3-1 前摇 -> M3-2 升龙上冲 -> M3-3 空中滞留 -> M3-4 下落或派生 M4
        if (this.subStep === 0) {
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.34;
            this.vx = this.facing * 260;
            this.vy = -860;
            this.audio.play('slash');
            this.vfx.spawnSlash(this, 84, -Math.PI * 0.5, false, this.facing * 18, -32, BOSS_CFG.auraColors[this.phase]);
          }
        } else if (this.subStep === 1) {
          this.x += this.vx * dt;
          this.y += this.vy * dt;
          this.vy += 1200 * dt;
          this.stateTimer -= dt;
          const hb = { x: this.x - 24, y: this.y - 36, w: this.w + 48, h: this.h + 44 };
          if (rectOverlap(hb, player)) recordAttack(2);
          if (this.stateTimer <= 0 || this.y <= 1980) {
            this.subStep = 2;
            this.vx = 0;
            this.vy = 0;
            this.stateTimer = 0.22 * c;
          }
        } else if (this.subStep === 2) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            // 55% 直接派生 M4 俯冲
            if (Math.random() < 0.55) {
              this.currentMove = 'M4';
              this.lastMove = 'M4';
              this.subStep = 1;
              this.stateTimer = 0.42 * c;
              this.facing = pcx >= this.getCenterX() ? 1 : -1;
              this.vfx.spawnWarnFlash(this.getCenterX(), this.getCenterY(), BOSS_CFG.auraColors[this.phase]);
            } else {
              this.subStep = 3;
              this.vy = 200;
            }
          }
        } else {
          this.vy = Math.min(920, this.vy + 1800 * dt);
          this.y += this.vy * dt;
          if (this.y >= BOSS_CFG.floorY - this.h) {
            this.y = BOSS_CFG.floorY - this.h;
            this._finishMove(0.46, world);
          }
        }
        break;
      }

      case 'M4': {
        // M4-1 升空定位 -> M4-2 空中瞄准 -> M4-3 俯冲砸地
        if (this.subStep === 0) {
          this.stateTimer -= dt;
          const k = smoothstep(1 - this.stateTimer / (0.34 * c));
          this.x = this.m4Start.x + (this.m4TargetX - this.m4Start.x) * k;
          this.y = this.m4Start.y + (1960 - this.m4Start.y) * k;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.42 * c;
            this.facing = pcx >= this.getCenterX() ? 1 : -1;
          }
        } else if (this.subStep === 1) {
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.m4AimX = clamp(pcx, BOSS_CFG.leftWall + 60, BOSS_CFG.rightWall - 60);
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 2;
            const dx = this.m4AimX - this.getCenterX();
            const dy = (BOSS_CFG.floorY - this.h * 0.5) - this.getCenterY();
            const d = Math.max(1, Math.hypot(dx, dy));
            this.vx = (dx / d) * 1020;
            this.vy = (dy / d) * 1020;
            this.audio.play('slash');
          }
        } else {
          this.x += this.vx * dt;
          this.y += this.vy * dt;
          this.ghostTimer -= dt;
          if (this.ghostTimer <= 0) {
            this.ghostTimer = 0.032;
            this.vfx.spawnAfterimage(this.mainSpr, this.root.x + this.mainSpr.x, this.root.y + this.mainSpr.y, BOSS_CFG.auraColors[this.phase]);
          }
          if (rectOverlap({ x: this.x - 14, y: this.y - 8, w: this.w + 28, h: this.h + 16 }, player)) {
            recordAttack(2);
          }
          if (this.y >= BOSS_CFG.floorY - this.h) {
            this.y = BOSS_CFG.floorY - this.h;
            this.audio.play('slam');
            world.triggerShake(9, 0.25);
            const uv = world.worldToScreenUV(this.getCenterX(), BOSS_CFG.floorY);
            this.vfx.triggerShockwave(uv.u, uv.v, 0.72, 0.35);
            this.vfx.spawnRing(this.getCenterX(), BOSS_CFG.floorY - 10, 120, BOSS_CFG.auraColors[this.phase], 0.3);
            this.vfx.playAnim('fx_fire_bomb', this.getCenterX(), BOSS_CFG.floorY - 24);
            this._finishMove(0.56, world);
          }
        }
        break;
      }

      case 'M5': {
        // M5-1 蓄力 -> M5-2 地面水平吐息 -> M5-3 收尾
        if (this.subStep === 0) {
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.breathAngle = this.facing > 0 ? 0 : Math.PI;
          this.stateTimer -= dt;
          if (Math.random() < 0.4) {
            this.vfx.spawnInhale(this.getCenterX() + this.facing * 26, this.getCenterY() - 10, 62, 1, 0xff7040, 0.28);
          }
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.92;
            this.audio.play('boss_wave');
            world.triggerShake(6, 0.85);
          }
        } else if (this.subStep === 1) {
          this.stateTimer -= dt;
          const ox = this.getCenterX() + this.facing * 28;
          const oy = this.getCenterY() - 8;
          if (sectorRectOverlap(ox, oy, 370, this.breathAngle, 20 * (Math.PI / 180), player)) {
            recordAttack(2, ox, oy);
          }
          if (this.stateTimer <= 0) {
            this.subStep = 2;
            this.stateTimer = 0.24;
          }
        } else {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this._finishMove(0.45, world);
          }
        }
        break;
      }

      case 'M6': {
        // M6-1 升空定位并实时瞄准（补充 4）-> M6-2 锁定角度斜向吐息 -> M6-3 落地
        const computeM6Angle = () => {
          const dx = pcx - this.getCenterX();
          const dy = Math.max(20, pcy - this.getCenterY());
          this.facing = dx >= 0 ? 1 : -1;
          const downAngle = clamp(Math.atan2(dy, Math.abs(dx)), 20 * (Math.PI / 180), 80 * (Math.PI / 180));
          this.breathAngle = this.facing > 0 ? downAngle : Math.PI - downAngle;
          this.customRot = this.facing > 0 ? downAngle * 0.55 : -downAngle * 0.55;
        };

        if (this.subStep === 0) {
          this.stateTimer -= dt;
          const k = smoothstep(1 - this.stateTimer / (0.32 * c));
          this.x = this.m6Start.x + (this.m6TargetX - this.m6Start.x) * k;
          this.y = this.m6Start.y + (this.m6TargetY - this.m6Start.y) * k;
          computeM6Angle();
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.45 * c;
          }
        } else if (this.subStep === 1) {
          computeM6Angle();
          this.stateTimer -= dt;
          if (Math.random() < 0.4) {
            this.vfx.spawnInhale(this.getCenterX() + this.facing * 24, this.getCenterY(), 64, 1, 0xff7040, 0.28);
          }
          if (this.stateTimer <= 0) {
            computeM6Angle(); // 锁定最后一帧角度
            this.subStep = 2;
            this.stateTimer = 0.96;
            this.audio.play('boss_wave');
            world.triggerShake(6, 0.9);
          }
        } else if (this.subStep === 2) {
          this.stateTimer -= dt;
          const ox = this.getCenterX() + Math.cos(this.breathAngle) * 28;
          const oy = this.getCenterY() + Math.sin(this.breathAngle) * 28;
          if (sectorRectOverlap(ox, oy, 460, this.breathAngle, 22 * (Math.PI / 180), player)) {
            recordAttack(2, ox, oy);
          }
          if (this.stateTimer <= 0) {
            this.subStep = 3;
            this.customRot = 0; // 补充 4：M6-2 结束时 rotation 归零
            this.vy = 260;
          }
        } else {
          this.vy = Math.min(920, this.vy + 1800 * dt);
          this.y += this.vy * dt;
          if (this.y >= BOSS_CFG.floorY - this.h) {
            this.y = BOSS_CFG.floorY - this.h;
            this._finishMove(0.5, world);
          }
        }
        break;
      }

      case 'M7': {
        // M7-1 前摇 -> M7-2 架招 0.68s（受击弹反转 subStep=2 反击；未受击转 subStep=3 空中旋风斩）
        if (this.subStep === 0) {
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.68;
          }
        } else if (this.subStep === 1) {
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            // 未触发弹反：小跳旋风斩
            this.subStep = 3;
            this.stateTimer = 0.36;
            this.vx = this.facing * 260;
            this.vy = -340;
            this.audio.play('slash');
            this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 86, 0x52dcff, 0.28);
          }
        } else if (this.subStep === 2) {
          // 弹反后的反击突进
          this.x += this.vx * dt;
          this.stateTimer -= dt;
          const hb = this.facing > 0
            ? { x: this.x + this.w - 8, y: this.y - 12, w: 94, h: this.h + 18 }
            : { x: this.x - 86, y: this.y - 12, w: 94, h: this.h + 18 };
          if (rectOverlap(hb, player)) recordAttack(2);
          if (this.stateTimer <= 0) {
            this._finishMove(0.5, world);
          }
        } else {
          this.x += this.vx * dt;
          this.vy += 1280 * dt;
          this.y = Math.min(BOSS_CFG.floorY - this.h, this.y + this.vy * dt);
          this.stateTimer -= dt;
          if (circleRectOverlap(this.getCenterX(), this.getCenterY(), 78, player)) {
            recordAttack(2);
          }
          if (this.stateTimer <= 0 && this.y >= BOSS_CFG.floorY - this.h) {
            this._finishMove(0.5, world);
          }
        }
        break;
      }

      case 'M8': {
        // 深渊触手地刺柱（3~5 根，预警 0.62s，刺出 0.58s）
        if (this.subStep === 0) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            const count = this.phase === 1 ? 3 : (this.phase === 2 ? 4 : 5);
            const spacing = 148;
            const startX = clamp(pcx - ((count - 1) * spacing) * 0.5, BOSS_CFG.leftWall + 64, BOSS_CFG.rightWall - 64 - (count - 1) * spacing);
            for (let i = 0; i < count; i++) {
              this.m8Pillars.push({
                x: clamp(startX + i * spacing, BOSS_CFG.leftWall + 50, BOSS_CFG.rightWall - 50),
                age: 0,
                warn: 0.62 * c,
                active: 0.58,
                fade: 0.22,
                erupted: false,
              });
            }
            this.audio.play('boss_void');
            this._finishMove(0.52, world);
          }
        }
        break;
      }

      case 'M9': {
        // 蓄力星核飞镖（3 颗星核）
        if (this.subStep === 0) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            const offsets = [[-82, -62], [0, -108], [82, -62]];
            for (let i = 0; i < 3; i++) {
              const sx = clamp(this.getCenterX() + offsets[i][0], BOSS_CFG.leftWall + 50, BOSS_CFG.rightWall - 50);
              const sy = this.getCenterY() + offsets[i][1];
              const holder = new PIXI.Container();
              holder.position.set(sx, sy);
              const glow = new PIXI.Sprite(this.textures.vfx_glow);
              glow.anchor.set(0.5);
              glow.blendMode = PIXI.BLEND_MODES.ADD;
              glow.tint = 0xffa840;
              glow.width = 116;
              glow.height = 116;
              const rune = new PIXI.Sprite(this.textures.vfx_rune_circle);
              rune.anchor.set(0.5);
              rune.blendMode = PIXI.BLEND_MODES.ADD;
              rune.tint = 0xffd27a;
              const fb = new PIXI.Sprite(this.frames.fx_fireball[0]);
              fb.anchor.set(0.5);
              fb.tint = 0xfff0c4;
              holder.addChild(glow, rune, fb);
              this.hazardSpriteLayer.addChild(holder);

              this.m9Cores.push({
                x: sx,
                y: sy,
                age: 0,
                chargeDur: (0.48 + i * 0.24) * c,
                holder,
                glow,
                rune,
                fb,
              });
            }
            this.audio.play('boss_void');
            this._finishMove(0.55, world);
          }
        }
        break;
      }

      case 'M10': {
        // 虚空液滴与镰爪
        if (this.subStep === 0) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            const count = this.phase === 3 ? 6 : 4;
            this.audio.play('shoot');
            for (let i = 0; i < count; i++) {
              const t = count > 1 ? i / (count - 1) : 0.5;
              const vx = (t - 0.5) * 660 + randRange(-55, 55);
              const vy = -randRange(460, 650);
              this.projectiles.spawn({
                kind: 'boss_m10',
                styleKey: 'm10_droplet',
                x: this.getCenterX(),
                y: this.getCenterY() - 24,
                vx,
                vy,
                radius: 10,
                gravity: 980,
                damage: 1,
                parryable: false,
                maxLife: 4.0,
                leftWall: BOSS_CFG.leftWall,
                rightWall: BOSS_CFG.rightWall,
                floorY: BOSS_CFG.floorY,
                onGround: (gx) => {
                  this.m10Puddles.push({ x: gx, age: 0, life: 4.5, scytheTimer: 0.72 });
                },
              });
            }
            this._finishMove(0.56, world);
          }
        }
        break;
      }

      case 'M11': {
        // 虚空巨浪（移动到场地一侧 -> 蓄力 -> 放出 1~2 道巨浪）
        if (this.subStep === 0) {
          this.stateTimer -= dt;
          const k = smoothstep(1 - this.stateTimer / (0.36 * c));
          this.x = this.m11Start.x + (this.m11TargetX - this.m11Start.x) * k;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.42 * c;
            this.facing = this.m11Side > 0 ? -1 : 1;
          }
        } else {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            const dir = this.facing;
            const spawnWave = (delay) => {
              this.m11Waves.push({
                x: this.getCenterX() + dir * 24,
                dir,
                delay,
                speed: 480,
                w: 76,
                h: 136,
                active: delay <= 0,
              });
            };
            spawnWave(0);
            if (this.phase === 3) spawnWave(0.55);
            this.audio.play('boss_wave');
            world.triggerShake(7, 0.35);
            this._finishMove(0.58, world);
          }
        }
        break;
      }

      case 'M12': {
        // 终焉圆阵斩（P3）：升空中线 -> 布置 3 圆阵 -> 乱斩 -> 下砸与全场地刺波
        if (this.subStep === 0) {
          this.stateTimer -= dt;
          const k = smoothstep(1 - this.stateTimer / 0.42);
          this.x = this.m12Start.x + (this.m12Target.x - this.m12Start.x) * k;
          this.y = this.m12Start.y + (this.m12Target.y - this.m12Start.y) * k;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.95;
            const xs = [clamp(pcx, 6240, 7260), 6380, 7120];
            for (let i = 0; i < 3; i++) {
              this.m12Circles.push({
                x: xs[i],
                y: BOSS_CFG.floorY - 70,
                radius: 118,
                age: 0,
                warn: 0.95,
                active: 0.65,
                fade: 0.25,
                burst: false,
              });
            }
            this.audio.play('boss_void');
          }
        } else if (this.subStep === 1) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            // M12-3 乱斩期间：可见、不可被攻击、无接触伤害（BS-03）
            this.subStep = 2;
            this.stateTimer = 0.65;
            this.hittable = false;
            this.contactDmg = false;
            this.audio.play('boss_wave');
            world.triggerShake(10, 0.6);
          }
        } else if (this.subStep === 2) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            // M12-4 下砸
            this.subStep = 3;
            this.hittable = true;
            this.contactDmg = true;
            this.vy = 1150;
            this.audio.play('slash');
          }
        } else {
          this.y += this.vy * dt;
          if (rectOverlap({ x: this.x - 16, y: this.y - 8, w: this.w + 32, h: this.h + 16 }, player)) {
            recordAttack(2);
          }
          if (this.y >= BOSS_CFG.floorY - this.h) {
            this.y = BOSS_CFG.floorY - this.h;
            this.audio.play('slam');
            world.triggerShake(13, 0.45);
            const uv = world.worldToScreenUV(this.getCenterX(), BOSS_CFG.floorY);
            this.vfx.triggerShockwave(uv.u, uv.v, 1.25, 0.7);
            this.vfx.spawnRing(this.getCenterX(), BOSS_CFG.floorY - 10, 180, 0xffb84a, 0.4);
            this.m12Wave = {
              originX: this.getCenterX(),
              radius: 0,
              speed: 780,
              maxRadius: 960,
            };
            this._finishMove(0.75, world);
          }
        }
        break;
      }

      case 'M13': {
        // 三连空降伏击（P3）
        if (this.subStep === 0) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.28 * c;
            this.visible = false;
            this.hittable = false;
            this.contactDmg = false;
            this.m13TargetX = clamp(pcx, BOSS_CFG.minX + 20, BOSS_CFG.maxX - 20);
            this.vfx.playAnim('fx_ghost_vanish', this.getCenterX(), this.getCenterY());
          }
        } else if (this.subStep === 1) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 2;
            this.x = clamp(this.m13TargetX - this.w * 0.5, BOSS_CFG.minX, BOSS_CFG.maxX);
            this.y = 2040;
            this.visible = true;
            this.hittable = true;
            this.contactDmg = true;
            this.vx = 0;
            this.vy = 1120;
            this.audio.play('slash');
            this.vfx.playAnim('fx_ghost_appear', this.getCenterX(), this.getCenterY());
          }
        } else {
          this.y += this.vy * dt;
          if (rectOverlap({ x: this.x - 14, y: this.y - 6, w: this.w + 28, h: this.h + 14 }, player)) {
            recordAttack(2);
          }
          if (this.y >= BOSS_CFG.floorY - this.h) {
            this.y = BOSS_CFG.floorY - this.h;
            this.audio.play('slam');
            world.triggerShake(8, 0.22);
            this.vfx.spawnRing(this.getCenterX(), BOSS_CFG.floorY - 8, 105, 0xffb84a, 0.28);
            this.m13Count += 1;
            if (this.m13Count < 3) {
              this.subStep = 0;
              this.stateTimer = 0.16 * c;
              this.contactDmg = false;
            } else {
              this._finishMove(0.62, world);
            }
          }
        }
        break;
      }

      case 'M14': {
        // 地面二连斩
        if (this.subStep === 0) {
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.18;
            this.vx = this.facing * 420;
            this.audio.play('slash');
            this.vfx.spawnSlash(this, 88, this.facing > 0 ? 0 : Math.PI, this.m14SlashIdx === 1, this.facing * 48, -6, BOSS_CFG.auraColors[this.phase]);
          }
        } else if (this.subStep === 1) {
          this.x += this.vx * dt;
          this.vx = decay(this.vx, 0.86, dt);
          this.stateTimer -= dt;
          const hb = this.facing > 0
            ? { x: this.x + this.w - 6, y: this.y - 12, w: 94, h: this.h + 18 }
            : { x: this.x - 88, y: this.y - 12, w: 94, h: this.h + 18 };
          if (rectOverlap(hb, player)) recordAttack(2);
          if (this.stateTimer <= 0) {
            this.m14SlashIdx += 1;
            if (this.m14SlashIdx < 2) {
              this.subStep = 0;
              this.stateTimer = 0.22 * c;
              this.vx = 0;
            } else {
              this._finishMove(0.5, world);
            }
          }
        }
        break;
      }

      default:
        this._finishMove(0.4, world);
        break;
    }
  }

  _updateHazards(dt, gameTime, player, world, onPlayerHit) {
    this.hazardGfx.clear();
    this.hazardAddGfx.clear();
    const g = this.hazardGfx;
    const ga = this.hazardAddGfx;
    const fy = BOSS_CFG.floorY;

    // 1. M2 尖刺
    for (let i = this.m2Spikes.length - 1; i >= 0; i--) {
      const sp = this.m2Spikes[i];
      sp.age += dt;
      if (sp.age >= sp.warn + sp.active + sp.fade) {
        this.m2Spikes.splice(i, 1);
        continue;
      }
      if (sp.age < sp.warn) {
        const k = sp.age / sp.warn;
        ga.lineStyle(2, 0xc860ff, 0.35 + 0.55 * k);
        ga.moveTo(sp.x - 16, fy - 2);
        ga.lineTo(sp.x + 16, fy - 2);
      } else if (sp.age < sp.warn + sp.active) {
        g.beginFill(0x4a1c68, 0.92);
        g.drawPolygon([sp.x - 14, fy, sp.x, fy - 48, sp.x + 14, fy]);
        g.endFill();
        ga.beginFill(0xe890ff, 0.8);
        ga.drawPolygon([sp.x - 5, fy, sp.x, fy - 48, sp.x + 5, fy]);
        ga.endFill();
        if (rectOverlap({ x: sp.x - 12, y: fy - 46, w: 24, h: 46 }, player)) {
          onPlayerHit(1, sp.x, fy - 24);
        }
      } else {
        const fk = 1 - (sp.age - sp.warn - sp.active) / sp.fade;
        g.beginFill(0x4a1c68, 0.7 * fk);
        g.drawPolygon([sp.x - 12, fy, sp.x, fy - 40 * fk, sp.x + 12, fy]);
        g.endFill();
      }
    }

    // 2. M8 深渊触手地刺柱
    for (let i = this.m8Pillars.length - 1; i >= 0; i--) {
      const p = this.m8Pillars[i];
      p.age += dt;
      if (p.age >= p.warn + p.active + p.fade) {
        this.m8Pillars.splice(i, 1);
        continue;
      }
      if (p.age < p.warn) {
        const k = p.age / p.warn;
        ga.beginFill(0x9b4cff, 0.16 + 0.24 * k);
        ga.drawRect(p.x - 24, fy - 360, 48, 360);
        ga.endFill();
        ga.lineStyle(2, 0xe890ff, 0.6 + 0.35 * k);
        ga.drawRect(p.x - 24, fy - 12, 48, 12);
        ga.lineStyle(0);
      } else if (p.age < p.warn + p.active) {
        if (!p.erupted) {
          p.erupted = true;
          this.audio.play('slam');
          world.triggerShake(5, 0.14);
          this.vfx.playAnim('fx_dark_bolt', p.x, fy, { scale: 2.5 });
        }
        g.beginFill(0x3a1458, 0.88);
        g.drawRect(p.x - 22, fy - 350, 44, 350);
        g.endFill();
        ga.beginFill(0xc860ff, 0.72);
        ga.drawRect(p.x - 10, fy - 350, 20, 350);
        ga.endFill();
        if (rectOverlap({ x: p.x - 22, y: fy - 350, w: 44, h: 350 }, player)) {
          onPlayerHit(1, p.x, fy - 160);
        }
      } else {
        const fk = 1 - (p.age - p.warn - p.active) / p.fade;
        ga.beginFill(0xc860ff, 0.55 * fk);
        ga.drawRect(p.x - 16 * fk, fy - 340, 32 * fk, 340);
        ga.endFill();
      }
    }

    // 3. M9 星核（补充 2 渲染 + 发射飞镖）
    const fbFrames = this.frames.fx_fireball;
    for (let i = this.m9Cores.length - 1; i >= 0; i--) {
      const core = this.m9Cores[i];
      core.age += dt;
      const p = clamp(core.age / core.chargeDur, 0, 1);

      core.glow.alpha = 0.55 + 0.4 * p;
      const runeSz = 86 * (1.12 - 0.36 * p);
      core.rune.width = runeSz;
      core.rune.height = runeSz;
      core.rune.rotation += (3 + 7 * p) * dt;
      core.fb.texture = fbFrames[Math.floor(core.age * 16) % 3];
      core.fb.scale.set(1.4 + 0.85 * p);

      if (Math.random() < 0.4) {
        this.vfx.spawnInhale(core.x, core.y, 54, 1, 0xffd27a, 0.3);
      }

      if (core.age >= core.chargeDur) {
        const ang = Math.atan2(player.getCenterY() - core.y, player.getCenterX() - core.x);
        this.audio.play('shoot');
        this.vfx.spawnFlash(core.x, core.y, 0xffcf56, 90);
        this.projectiles.spawn({
          kind: 'boss_m9',
          styleKey: 'm9_dart',
          x: core.x,
          y: core.y,
          vx: Math.cos(ang) * 560,
          vy: Math.sin(ang) * 560,
          radius: 9,
          gravity: 0,
          damage: 1,
          parryable: true,
          maxLife: 3.2,
        });
        if (core.holder.parent) core.holder.parent.removeChild(core.holder);
        core.holder.destroy({ children: true });
        this.m9Cores.splice(i, 1);
      }
    }

    // 4. M10 黑滩与镰爪
    for (let i = this.m10Puddles.length - 1; i >= 0; i--) {
      const pd = this.m10Puddles[i];
      pd.age += dt;
      if (pd.age >= pd.life) {
        this.m10Puddles.splice(i, 1);
        continue;
      }
      const a = pd.life - pd.age < 0.6 ? (pd.life - pd.age) / 0.6 : 1;
      g.beginFill(0x200a36, 0.85 * a);
      g.drawEllipse(pd.x, fy - 3, 44, 8);
      g.endFill();
      ga.lineStyle(2, 0xa858ff, 0.72 * a);
      ga.drawEllipse(pd.x, fy - 3, 42, 7);
      ga.lineStyle(0);

      pd.scytheTimer -= dt;
      if (pd.scytheTimer <= 0 && Math.abs(player.getCenterX() - pd.x) < 110) {
        pd.scytheTimer = 1.35;
        this.m10Scythes.push({ x: pd.x, age: 0, warn: 0.36, active: 0.32 });
      }
    }

    for (let i = this.m10Scythes.length - 1; i >= 0; i--) {
      const sc = this.m10Scythes[i];
      sc.age += dt;
      if (sc.age >= sc.warn + sc.active) {
        this.m10Scythes.splice(i, 1);
        continue;
      }
      if (sc.age < sc.warn) {
        ga.lineStyle(2, 0xd888ff, 0.8);
        ga.moveTo(sc.x, fy);
        ga.lineTo(sc.x, fy - 96 * (sc.age / sc.warn));
        ga.lineStyle(0);
      } else {
        g.beginFill(0x521c88, 0.9);
        g.drawPolygon([sc.x - 16, fy, sc.x, fy - 108, sc.x + 16, fy]);
        g.endFill();
        ga.beginFill(0xe098ff, 0.85);
        ga.drawPolygon([sc.x - 6, fy, sc.x, fy - 108, sc.x + 6, fy]);
        ga.endFill();
        if (rectOverlap({ x: sc.x - 16, y: fy - 104, w: 32, h: 104 }, player)) {
          onPlayerHit(1, sc.x, fy - 52);
        }
      }
    }

    // 5. M11 虚空巨浪
    for (let i = this.m11Waves.length - 1; i >= 0; i--) {
      const wv = this.m11Waves[i];
      if (!wv.active) {
        wv.delay -= dt;
        if (wv.delay <= 0) {
          wv.active = true;
          this.audio.play('boss_wave');
        }
        continue;
      }
      wv.x += wv.dir * wv.speed * dt;
      if (wv.x < BOSS_CFG.leftWall - 60 || wv.x > BOSS_CFG.rightWall + 60) {
        this.m11Waves.splice(i, 1);
        continue;
      }
      const rx = wv.x - wv.w * 0.5;
      const ry = fy - wv.h;
      g.beginFill(0x3a1462, 0.86);
      g.drawRoundedRect(rx, ry, wv.w, wv.h, 18);
      g.endFill();
      ga.lineStyle(3, 0xd884ff, 0.92);
      ga.beginFill(0x9b4cff, 0.45);
      ga.drawRoundedRect(rx + 6, ry + 6, wv.w - 12, wv.h - 8, 14);
      ga.endFill();
      ga.lineStyle(0);

      if (rectOverlap({ x: rx, y: ry, w: wv.w, h: wv.h }, player)) {
        onPlayerHit(2, wv.x, fy - wv.h * 0.5);
      }
    }

    // 6. M12 圆阵斩领域
    for (let i = this.m12Circles.length - 1; i >= 0; i--) {
      const cr = this.m12Circles[i];
      cr.age += dt;
      if (cr.age >= cr.warn + cr.active + cr.fade) {
        this.m12Circles.splice(i, 1);
        continue;
      }
      if (cr.age < cr.warn) {
        const k = cr.age / cr.warn;
        ga.lineStyle(2.5, 0xffcf56, 0.4 + 0.55 * k);
        ga.beginFill(0xffb84a, 0.08 + 0.14 * k);
        ga.drawCircle(cr.x, cr.y, cr.radius);
        ga.endFill();
        ga.lineStyle(1.5, 0xfff0b0, 0.65);
        ga.drawCircle(cr.x, cr.y, cr.radius * (1 - 0.5 * k));
        ga.lineStyle(0);
      } else if (cr.age < cr.warn + cr.active) {
        if (!cr.burst) {
          cr.burst = true;
          this.vfx.spawnFlash(cr.x, cr.y, 0xffd27a, 160);
          this.vfx.spawnRing(cr.x, cr.y, cr.radius, 0xffb84a, 0.34);
        }
        ga.beginFill(0xffb84a, 0.34);
        ga.drawCircle(cr.x, cr.y, cr.radius);
        ga.endFill();
        ga.lineStyle(3, 0xfff5d0, 0.95);
        for (let k = 0; k < 4; k++) {
          const a = gameTime * 16 + (k * Math.PI) / 2;
          ga.moveTo(cr.x + Math.cos(a) * cr.radius, cr.y + Math.sin(a) * cr.radius);
          ga.lineTo(cr.x - Math.cos(a) * cr.radius, cr.y - Math.sin(a) * cr.radius);
        }
        ga.lineStyle(0);
        if (circleRectOverlap(cr.x, cr.y, cr.radius, player)) {
          onPlayerHit(3, cr.x, cr.y);
        }
      } else {
        const fk = 1 - (cr.age - cr.warn - cr.active) / cr.fade;
        ga.beginFill(0xffb84a, 0.25 * fk);
        ga.drawCircle(cr.x, cr.y, cr.radius);
        ga.endFill();
      }
    }

    // 7. M12 下砸全场地刺波
    if (this.m12Wave) {
      const mw = this.m12Wave;
      mw.radius += mw.speed * dt;
      if (mw.radius >= mw.maxRadius) {
        this.m12Wave = null;
      } else {
        const positions = [mw.originX - mw.radius, mw.originX + mw.radius];
        for (const px of positions) {
          if (px < BOSS_CFG.leftWall || px > BOSS_CFG.rightWall) continue;
          g.beginFill(0x521c38, 0.92);
          g.drawPolygon([px - 22, fy, px, fy - 76, px + 22, fy]);
          g.endFill();
          ga.beginFill(0xffcf56, 0.85);
          ga.drawPolygon([px - 9, fy, px, fy - 76, px + 9, fy]);
          ga.endFill();
          if (rectOverlap({ x: px - 20, y: fy - 72, w: 40, h: 72 }, player)) {
            onPlayerHit(2, px, fy - 36);
          }
        }
      }
    }
  }

  // PH-07 4.6s 终结演出时间轴
  _updateDeathSequence(dt, gameTime, world, callbacks) {
    this.outroTime += dt;
    const t = this.outroTime;

    if (t < 1.55) {
      // 落回地面并剧烈颤抖 + 裂解爆点
      if (this.y < BOSS_CFG.floorY - this.h) {
        this.y = Math.min(BOSS_CFG.floorY - this.h, this.y + 500 * dt);
      }
      this.outroBurstTimer -= dt;
      if (this.outroBurstTimer <= 0) {
        const p = t / 1.55;
        this.outroBurstTimer = 0.24 - 0.12 * p;
        this.audio.play('boss_burst', p);
        const bx = this.getCenterX() + randRange(-36, 36);
        const by = this.getCenterY() + randRange(-42, 30);
        this.vfx.spawnFlash(bx, by, Math.random() < 0.5 ? 0xffb84a : 0xc860ff, 95 + 45 * p);
        this.vfx.spawnSparks(bx, by, 8, 0xffe49c);
        world.triggerShake(6 + 4 * p, 0.14);
      }
    } else if (t < 2.25) {
      // 浮空 65px 能量坍缩
      const k = smoothstep((t - 1.55) / 0.7);
      this.y = BOSS_CFG.floorY - this.h - 65 * k;
      if (Math.random() < 0.65) {
        this.vfx.spawnInhale(this.getCenterX(), this.getCenterY(), 110, 2, Math.random() < 0.5 ? 0xffe49c : 0x9b4cff, 0.34);
      }
    } else {
      if (!this.outroCoreBroken) {
        this.outroCoreBroken = true;
        this.audio.play('boss_core_break');
        this.vfx.triggerFlash(0xffffff, 0.55, 0.85);
        const uv = world.worldToScreenUV(this.getCenterX(), this.getCenterY());
        this.vfx.triggerShockwave(uv.u, uv.v, 1.85, 1.0);
        world.triggerShake(16, 0.75);
        this.vfx.spawnRays(this.getCenterX(), this.getCenterY(), 520, 0xffe299, 1.4);
        this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 260, 0xffe49c, 0.52);
        this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 200, 0xc860ff, 0.46);
        this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 140, 0x52dcff, 0.38);
        this.vfx.spawnSparks(this.getCenterX(), this.getCenterY(), 30, 0xffe49c);
        this.vfx.spawnSparks(this.getCenterX(), this.getCenterY(), 20, 0xc860ff);
        this.vfx.spawnStoneChunks(this.getCenterX(), this.getCenterY(), 12);
      }
      if (t >= 2.65 && !this.outroBannerShown) {
        this.outroBannerShown = true;
        this.audio.play('victory_fanfare');
        callbacks.onBossVanquishedBanner();
      }
      if (t >= 4.6) {
        this.defeated = true;
        this.active = false;
        this.visible = false;
        this.outroTime = -1;
        callbacks.onBossVictoryComplete();
      }
    }
  }

  _selectAnimKey() {
    if (this.state === 'dying') return 'roar';
    if (this.state === 'intro_roar' || (this.state === 'phase_trans' && this.subStep === 1)) return 'roar';
    if (this.state === 'phase_trans') return 'hover';
    if (this.state === 'stagger') return 'stagger';
    if (this.state === 'recover') return 'recover';
    if (this.state !== 'move') return 'idle';

    switch (this.currentMove) {
      case 'M1': return this.subStep === 0 ? 'sink' : 'idle';
      case 'M2': return this.subStep === 0 ? 'windup' : (this.subStep === 1 ? 'dash' : 'attack');
      case 'M3': return this.subStep === 0 ? 'windup' : (this.subStep === 1 ? 'attack' : 'hover');
      case 'M4': return this.subStep < 2 ? 'hover' : 'dive';
      case 'M5': return this.subStep === 0 ? 'breath_charge' : (this.subStep === 1 ? 'breath' : 'breath_end');
      case 'M6': return this.subStep < 2 ? 'breath_charge' : (this.subStep === 2 ? 'breath' : 'hover');
      case 'M7': return this.subStep === 0 ? 'windup' : (this.subStep === 1 ? 'parry' : 'attack');
      case 'M11': return this.subStep === 0 ? 'hover' : 'windup';
      case 'M12': return this.subStep < 3 ? 'hover' : 'dive';
      case 'M13': return this.subStep === 0 ? 'sink' : 'dive';
      case 'M14': return this.subStep === 0 ? 'windup' : 'attack';
      default: return 'windup';
    }
  }

  _syncVisual(dt, gameTime) {
    this.root.visible = this.visible;
    if (!this.visible) {
      this.auraGlow.visible = false;
      this.auraRune.visible = false;
      this.breathGfx.clear();
      for (const sp of this.breathSprites) sp.visible = false;
      return;
    }

    const nextKey = this._selectAnimKey();
    if (nextKey !== this.animKey) {
      const cfg = BOSS_ANIMS[nextKey];
      this.fadeSpr.texture = this.mainSpr.texture;
      this.fadeSpr.anchor.copyFrom(this.mainSpr.anchor);
      this.fadeSpr.position.copyFrom(this.mainSpr.position);
      this.fadeSpr.scale.copyFrom(this.mainSpr.scale);
      this.fadeSpr.rotation = this.mainSpr.rotation;
      this.fadeSpr.tint = this.mainSpr.tint;
      this.fadeDuration = cfg.fade ?? 0.06;
      this.fadeTimer = this.fadeDuration;
      this.fadeSpr.visible = true;
      this.animKey = nextKey;
      this.animTime = 0;
    } else {
      this.animTime += dt;
    }

    const cfg = BOSS_ANIMS[this.animKey];
    const sheetFrames = this.frames[cfg.sheet];
    const rawIdx = Math.floor(this.animTime * cfg.fps);
    const fPos = cfg.loop ? rawIdx % cfg.frames.length : Math.min(cfg.frames.length - 1, rawIdx);
    const anc = BOSS_CFG.anchors[cfg.sheet];

    const jitterX = this.state === 'dying' && this.outroTime < 2.25 ? randRange(-5, 5) : 0;
    const jitterY = this.state === 'dying' && this.outroTime < 2.25 ? randRange(-4, 4) : 0;

    this.root.position.set(this.getCenterX() + jitterX, this.y + this.h + jitterY);
    this.shadow.visible = this.y >= BOSS_CFG.floorY - this.h - 4;

    const sx = cfg.sx ?? 1;
    const sy = cfg.sy ?? 1;
    // 素材原朝向左（-1），因此朝右时水平翻转（* -facing）
    this.mainSpr.texture = sheetFrames[cfg.frames[fPos]];
    this.mainSpr.anchor.set(anc.x, anc.y);
    this.mainSpr.scale.set(BOSS_CFG.baseScale * sx * -this.facing, BOSS_CFG.baseScale * sy);
    this.mainSpr.rotation = this.customRot !== 0 ? this.customRot : (cfg.lean ?? 0) * this.facing;
    const bob = cfg.bobAmp ? cfg.bobAmp * Math.sin(this.animTime * cfg.bobFreq) : 0;
    this.mainSpr.position.set(0, (cfg.offsetY ?? 0) + bob);

    // 染色与透明度
    if (this.hurtTintTimer > 0) {
      this.mainSpr.tint = 0xffb8c4;
    } else if (this.state === 'dying' && this.outroTime >= 1.55) {
      this.mainSpr.tint = 0xfff0c4;
    } else {
      this.mainSpr.tint = 0xffffff;
    }

    let alpha = 1;
    if (this.state === 'dying' && this.outroTime >= 2.25) {
      alpha = clamp(1 - (this.outroTime - 2.25) / 0.35, 0, 1);
    }

    if (this.fadeTimer > 0) {
      this.fadeTimer = Math.max(0, this.fadeTimer - dt);
      const fk = this.fadeDuration > 0 ? this.fadeTimer / this.fadeDuration : 0;
      this.fadeSpr.alpha = alpha * fk;
      this.mainSpr.alpha = alpha * (1 - fk * 0.5);
      if (this.fadeTimer <= 0) this.fadeSpr.visible = false;
    } else {
      this.mainSpr.alpha = alpha;
    }

    // 阶段光环 FX-13
    const auraCol = BOSS_CFG.auraColors[this.phase];
    this.auraGlow.visible = this.active && alpha > 0.05;
    this.auraRune.visible = this.active && alpha > 0.05;
    if (this.auraGlow.visible) {
      const pulse = 1 + 0.08 * Math.sin(4.5 * gameTime);
      const sz = (this.phase === 3 ? 230 : (this.phase === 2 ? 190 : 155)) * pulse;
      this.auraGlow.position.set(this.getCenterX(), this.getCenterY());
      this.auraGlow.width = sz;
      this.auraGlow.height = sz;
      this.auraGlow.tint = auraCol;
      this.auraGlow.alpha = (this.phase === 3 ? 0.36 : 0.24) * alpha;

      this.auraRune.position.set(this.getCenterX(), this.getCenterY());
      this.auraRune.width = sz * 0.76;
      this.auraRune.height = sz * 0.76;
      this.auraRune.tint = auraCol;
      this.auraRune.alpha = (this.phase === 3 ? 0.42 : 0.26) * alpha;
      this.auraRune.rotation += (this.phase === 3 ? 1.8 : 1.0) * dt;
    }

    // 架招光盾 FX-18
    this.parryShieldGfx.clear();
    if (this.state === 'move' && this.currentMove === 'M7' && this.subStep === 1) {
      const sxOff = this.facing * 24;
      const syOff = -this.h * 0.5;
      this.parryShieldGfx.lineStyle(3, 0x52dcff, 0.92);
      this.parryShieldGfx.beginFill(0x52dcff, 0.22);
      this.parryShieldGfx.drawCircle(sxOff, syOff, 36);
      this.parryShieldGfx.endFill();
    }

    // 吐息光束与火焰 FX-17
    this.breathGfx.clear();
    const isBreath =
      this.state === 'move' &&
      ((this.currentMove === 'M5' && this.subStep === 1) ||
        (this.currentMove === 'M6' && this.subStep === 2));

    if (isBreath) {
      const len = this.currentMove === 'M5' ? 370 : 460;
      const ox = this.getCenterX() + Math.cos(this.breathAngle) * 28;
      const oy = this.getCenterY() + Math.sin(this.breathAngle) * 28;
      const spread = (this.currentMove === 'M5' ? 20 : 22) * (Math.PI / 180);
      const x1 = ox + Math.cos(this.breathAngle - spread) * len;
      const y1 = oy + Math.sin(this.breathAngle - spread) * len;
      const x2 = ox + Math.cos(this.breathAngle + spread) * len;
      const y2 = oy + Math.sin(this.breathAngle + spread) * len;

      this.breathGfx.beginFill(0xff6430, 0.34);
      this.breathGfx.drawPolygon([ox, oy, x1, y1, x2, y2]);
      this.breathGfx.endFill();
      this.breathGfx.beginFill(0xffe098, 0.45);
      const s2 = spread * 0.48;
      this.breathGfx.drawPolygon([
        ox, oy,
        ox + Math.cos(this.breathAngle - s2) * len * 0.92,
        oy + Math.sin(this.breathAngle - s2) * len * 0.92,
        ox + Math.cos(this.breathAngle + s2) * len * 0.92,
        oy + Math.sin(this.breathAngle + s2) * len * 0.92,
      ]);
      this.breathGfx.endFill();

      const hfFrames = this.frames.fx_hell_fire;
      for (let i = 0; i < this.breathSprites.length; i++) {
        const sp = this.breathSprites[i];
        const dist = (len * (i + 0.6)) / this.breathSprites.length;
        sp.visible = true;
        sp.position.set(ox + Math.cos(this.breathAngle) * dist, oy + Math.sin(this.breathAngle) * dist);
        sp.texture = hfFrames[Math.floor(gameTime * 16 + i) % hfFrames.length];
        sp.scale.set(1.6 + i * 0.45);
        sp.rotation = this.breathAngle;
        sp.tint = 0xffa858;
        sp.alpha = 0.85;
      }
    } else {
      for (const sp of this.breathSprites) sp.visible = false;
    }
  }
}
