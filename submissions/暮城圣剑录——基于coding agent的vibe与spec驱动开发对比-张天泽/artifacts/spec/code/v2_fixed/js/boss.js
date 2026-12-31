// Boss 战：虚空掠夺者 · 渊翼魔君（BS-01 ~ BS-10, ST-01 ~ ST-03, M1 ~ M14, PH-00 ~ PH-08, AS-05, AS-07, FX-12 ~ FX-25）
import { BOSS_CFG, GRAVITY, HITSTOP } from './constants.js';
import { clamp, circleRectOverlap, decay, randRange, rectOverlap, sectorRectOverlap, smoothstep } from './physics.js';

// AS-07 Boss 动画定义
const BOSS_ANIMS = {
  idle: { sheet: 'boss_idle', frames: [0, 1, 2, 3, 4, 5], fps: 8, loop: true, bobAmp: 4, bobFreq: 3.2, fade: 0.06 },
  sink: { sheet: 'boss_attack', frames: [0], fps: 1, loop: false, sx: 1.04, sy: 0.92, fade: 0.04 },
  crouch: { sheet: 'boss_attack', frames: [0], fps: 1, loop: false, sx: 1.06, sy: 0.90, fade: 0.04 },
  charge: { sheet: 'boss_attack', frames: [0, 1], fps: 6, loop: true, lean: 0.10, fade: 0.04 },
  dash: { sheet: 'boss_attack', frames: [2, 3, 4, 5], fps: 14, loop: true, lean: 0.22, sx: 1.14, sy: 0.90, fade: 0.03 },
  slash: { sheet: 'boss_attack', frames: [2, 3, 4, 6, 7], fps: 16, loop: false, lean: 0.14, sx: 1.08, fade: 0.02 },
  air: { sheet: 'boss_attack', frames: [3, 4, 5], fps: 18, loop: true, sy: 0.96, fade: 0.04 },
  dive: { sheet: 'boss_attack', frames: [1, 2], fps: 12, loop: true, lean: 0.28, sx: 0.94, sy: 1.10, fade: 0.03 },
  parry: { sheet: 'boss_attack', frames: [1, 2], fps: 7, loop: true, sx: 0.94, sy: 1.04, fade: 0.04 },
  cast: { sheet: 'boss_attack', frames: [0, 1, 5, 6, 7], fps: 11, loop: false, sy: 1.05, fade: 0.04 },
  breath_charge: { sheet: 'boss_breath_attack', frames: [0, 1, 2, 3, 4, 5], fps: 12, loop: false, fade: 0.04 },
  breath: { sheet: 'boss_breath_attack', frames: [6, 7, 8, 9, 10], fps: 11, loop: true, fade: 0.03 },
  roar: { sheet: 'boss_attack', frames: [0, 1, 6, 7, 6, 7], fps: 10, loop: true, sy: 1.06, fade: 0.04 },
  stagger: { sheet: 'boss_attack', frames: [1, 2], fps: 6, loop: true, sx: 1.06, sy: 0.88, lean: 0.12, offsetY: 14, fade: 0.05 },
  down: { sheet: 'boss_attack', frames: [1, 2], fps: 6, loop: true, sx: 1.06, sy: 0.88, lean: 0.12, offsetY: 14, fade: 0.05 },
  overload: { sheet: 'boss_attack', frames: [3, 4, 6, 7], fps: 12, loop: true, sx: 0.96, sy: 1.08, offsetY: 4, fade: 0.04 },
  shatter: { sheet: 'boss_attack', frames: [6, 7], fps: 16, loop: true, sx: 1.08, sy: 1.18, fade: 0.04 },
};

const M8_PILLAR_XS = [6247, 6582, 6918, 7253];
const M9_CORE_OFFSETS = [
  [-185, -180],
  [0, -230],
  [185, -180],
];
const M9_CHARGE_DURS = [0.58, 0.76, 0.94];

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
    this.hazardSpriteLayer = new PIXI.Container();
    this.hazardAddGfx = new PIXI.Graphics();
    this.hazardAddGfx.blendMode = PIXI.BLEND_MODES.ADD;
    this.hazardLayer.addChild(this.hazardGfx, this.hazardSpriteLayer, this.hazardAddGfx);

    // Boss 光环 & 架招符印 & 跪地光环（FX-13, FX-14, FX-18）
    this.auraGlow = new PIXI.Sprite(textures.vfx_glow);
    this.auraGlow.anchor.set(0.5);
    this.auraGlow.blendMode = PIXI.BLEND_MODES.ADD;
    this.auraGlow.width = 220;
    this.auraGlow.height = 240;

    this.parryGlow = new PIXI.Sprite(textures.vfx_glow);
    this.parryGlow.anchor.set(0.5);
    this.parryGlow.blendMode = PIXI.BLEND_MODES.ADD;
    this.parryGlow.width = 180;
    this.parryGlow.height = 180;
    this.parryGlow.tint = 0xffe08a;
    this.parryGlow.alpha = 0.45;
    this.parryGlow.visible = false;

    this.parryRune = new PIXI.Sprite(textures.vfx_rune_circle);
    this.parryRune.anchor.set(0.5);
    this.parryRune.blendMode = PIXI.BLEND_MODES.ADD;
    this.parryRune.width = 148;
    this.parryRune.height = 148;
    this.parryRune.tint = 0xf0cf86;
    this.parryRune.visible = false;

    this.staggerRing = new PIXI.Sprite(textures.vfx_ring);
    this.staggerRing.anchor.set(0.5);
    this.staggerRing.blendMode = PIXI.BLEND_MODES.ADD;
    this.staggerRing.width = 64;
    this.staggerRing.height = 20;
    this.staggerRing.tint = 0xffffff;
    this.staggerRing.visible = false;

    this.m12ChargeGlow = new PIXI.Sprite(textures.vfx_glow);
    this.m12ChargeGlow.anchor.set(0.5);
    this.m12ChargeGlow.blendMode = PIXI.BLEND_MODES.ADD;
    this.m12ChargeGlow.width = 220;
    this.m12ChargeGlow.height = 220;
    this.m12ChargeGlow.tint = 0xffffff;
    this.m12ChargeGlow.visible = false;

    this.auraLayer.addChild(
      this.auraGlow,
      this.parryGlow,
      this.parryRune,
      this.staggerRing,
      this.m12ChargeGlow
    );

    // Boss 本体层（AS-05, AS-07）
    this.root = new PIXI.Container();
    this.shadow = new PIXI.Graphics();
    this.shadow.beginFill(0x090512, 0.48).drawEllipse(0, 1, 62, 13).endFill();

    this.fadeSpr = new PIXI.Sprite(frames.boss_idle[0]);
    this.fadeSpr.visible = false;
    this.mainSpr = new PIXI.Sprite(frames.boss_idle[0]);

    this.root.addChild(this.shadow, this.fadeSpr, this.mainSpr);
    this.bossLayer.addChild(this.root);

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

  isOnGround() {
    return this.y >= BOSS_CFG.floorY - this.h - 0.5;
  }

  _setVisibility(visible, hittable, contactDmg) {
    this.visible = visible;
    this.hittable = hittable;
    this.contactDmg = contactDmg;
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
    this.barVisible = false;

    // PH-00：战前隐身于地下
    this._setVisibility(false, false, false);
    this.emergeProtectTimer = 0;
    this.sinkOffsetY = 72;
    this.spriteAlphaOverride = 0;

    // 状态机：dormant, intro_rise, intro_roar, recover, stagger, move, p2p3_trans, dying
    this.state = 'dormant';
    this.stateTimer = 0;
    this.subStep = 0;
    this.currentMove = null;
    this.lastMove = null;
    this.recoverSlideMode = false;

    this.phaseTransPending = 0;
    this.p2FirstMoveDone = false;

    // ST-01 / ST-02
    this.staggerCount = 0;
    this.staggerPending = false;
    this.staggerDmgTaken = 0;
    this.hurtTintTimer = 0;
    this.knockTimer = 0;
    this.knockVx = 0;

    // 动画与特效状态
    this.animKey = 'idle';
    this.animTime = 0;
    this.fadeTimer = 0;
    this.fadeDuration = 0.06;
    this.fadeSpr.visible = false;
    this.emberTimer = 0;
    this.auraAlpha = 0;
    this.customRot = 0;
    this.roarRingQueue = [];

    // 各招式运行变量
    this.m1TargetX = BOSS_CFG.midX;
    this.m1WarnActive = false;
    this.m1WarnX = BOSS_CFG.midX;
    this.m1FromStagger = false;

    this.m2Seg = 0;
    this.m2SpikeTimer = 0;
    this.m3SlashTimer = 0;
    this.m3SlashAngle = 0;

    this.m4Angle = Math.PI * 0.5;
    this.m4AimActive = false;
    this.m4DiveVx = 0;
    this.m4DiveVy = 0;

    this.m6DownAngle = Math.PI * 0.25;
    this.m7Parried = false;
    this.m7CounterType = 0;
    this.m7Vx = 0;
    this.m7Vy = 0;

    this.m9AimX = BOSS_CFG.midX;
    this.m9AimY = BOSS_CFG.floorY - 40;

    this.m11IsTransition = false;
    this.m11WaveIndex = 0;
    this.m11Dir1 = -1;
    this.m11Dir2 = 1;
    this.m11WarnSide = 0;
    this.m11WarnTimer = 0;

    this.m12Elapsed = 0;
    this.m12HighIdx = 1;
    this.m12Order = [0, 2, 1];
    this.m12SlashTimer = 0;
    this.m12SlashAngle = 0;
    this.m12DropWarnActive = false;

    this.m13FromIntro = false;
    this.m13ToastText = '';
    this.m14SlashIdx = 0;

    // PH-07 终结演出
    this.outroTime = -1;
    this.outroBurstTimer = 0;
    this.outroBolt192 = false;
    this.outroBolt252 = false;
    this.outroCoreBroken = false;
    this.outroBannerShown = false;
    this.outroFanfarePlayed = false;

    this._clearHazards();
    this.root.visible = false;
    this.mainSpr.alpha = 1;
    this.auraGlow.alpha = 0;
    this.auraGlow.visible = false;
    this.parryGlow.visible = false;
    this.parryRune.visible = false;
    this.staggerRing.visible = false;
    this.m12ChargeGlow.visible = false;
    this._syncVisual(0, 0);
  }

  _clearHazards() {
    this.m2Spikes = [];
    this.m8Pillars = [];
    this.m9Cores = [];
    this.m10Puddles = [];
    this.m11Waves = [];
    this.m12Circles = [];
    this.m12SpikeRow = null;
    this.flameStrips = [];
    this.m1WarnActive = false;
    this.m4AimActive = false;
    this.m12DropWarnActive = false;
    this.roarRingQueue = [];
    this.projectiles.removeByKind(['boss_m9', 'boss_m10']);

    this.hazardGfx.clear();
    this.hazardAddGfx.clear();
    while (this.hazardSpriteLayer.children.length > 0) {
      const ch = this.hazardSpriteLayer.removeChildAt(0);
      ch.destroy({ children: true });
    }
    this.parryGlow.visible = false;
    this.parryRune.visible = false;
    this.staggerRing.visible = false;
    this.m12ChargeGlow.visible = false;
  }

  // BR-02 / PH-01 触发开场
  startIntro(world, player) {
    if (this.active || this.defeated) return;
    this.active = true;
    this.x = this.spawnX;
    this.y = BOSS_CFG.floorY - this.h;
    this.facing = -1;
    this.state = 'intro_rise';
    this.stateTimer = 0.6;
    this.sinkOffsetY = 72;
    this.spriteAlphaOverride = 0;
    this._setVisibility(true, false, false);
    this.barVisible = false;
    world.bossGateClosed = true;
    world.startBossIntroCam(player);
    this.vfx.playAnim('fx_dark_bolt', this.getCenterX(), BOSS_CFG.floorY, { scale: 2.3, tint: 0xc860ff });
  }

  // PH-01：0 ~ 1.8s 锁定玩家操作；PH-07 终结演出锁定玩家操作
  isControlsLocked() {
    return (
      this.state === 'intro_rise' ||
      this.state === 'intro_roar' ||
      this.state === 'dying'
    );
  }

  // HUD-07：开场 1.8s 结束后显示，直到终结演出结束
  isBarVisible() {
    return this.barVisible && !this.defeated;
  }

  // 玩家攻击命中 Boss（BS-03, BS-04, ST-01, ST-02, M7-2, PH-02, PH-04, PH-06）
  onPlayerHit(dmg, player, world, callbacks) {
    if (!this.active || !this.hittable || this.state === 'dormant' || this.state === 'dying') {
      return { hit: false };
    }

    // M7-2 架招弹反
    if (this.state === 'move' && this.currentMove === 'M7' && this.subStep === 0 && !this.m7Parried) {
      this.m7Parried = true;
      this.parryGlow.visible = false;
      this.parryRune.visible = false;
      this.audio.play('parry');
      callbacks.triggerHitstop(HITSTOP.BOSS_PARRY);
      const uv = world.worldToScreenUV(this.getCenterX(), this.getCenterY());
      this.vfx.triggerShockwave(uv.u, uv.v, 1.2, 1.0);
      this.vfx.spawnFlash(this.getCenterX(), this.getCenterY(), 0xffffff, 150);
      callbacks.showToast('虚空格挡反击！跳跃翻越躲避！', 1.2);

      this.facing = player.getCenterX() >= this.getCenterX() ? 1 : -1;
      if (Math.random() < 0.5) {
        // 反击 ①：地面连刺
        this.m7CounterType = 1;
        this.subStep = 1;
        this.stateTimer = 0.26;
        this.vx = this.facing * 590;
        this.vy = 0;
        const slashCol = this.phase === 3 ? 0xffe08a : 0xff7aa8;
        this.vfx.spawnSlash(this, 74, this.facing > 0 ? 0 : Math.PI, this.facing < 0, this.facing * 42, -4, slashCol);
      } else {
        // 反击 ②：空中旋风斩
        this.m7CounterType = 2;
        this.subStep = 2;
        this.stateTimer = 0.16;
        this.vx = 0;
        this.vy = 0;
        this.vfx.playAnim('fx_ghost_vanish', this.getCenterX(), this.getCenterY(), { tint: 0xffe08a });
        this._setVisibility(false, false, false);
      }
      return { hit: true, parried: true };
    }

    // 扣血（PH-02：P1 最低锁在 185）
    if (this.phase === 1) {
      this.hp = Math.max(BOSS_CFG.p1MinHp, this.hp - dmg);
    } else {
      this.hp = Math.max(0, this.hp - dmg);
    }

    // BS-04 受击染色 0.12s、顿帧 0.035s、命中音效
    this.hurtTintTimer = 0.12;
    this.audio.play('hit');
    callbacks.triggerHitstop(HITSTOP.HIT_BOSS);
    this.vfx.spawnFlash(this.getCenterX(), this.getCenterY(), 0xfff0b0, 105);
    this.vfx.spawnSparks(this.getCenterX(), this.getCenterY(), 10, 0xffd27a);

    // BS-04 击退：仅在地面且处于收招或硬直时
    if (this.isOnGround() && (this.state === 'recover' || this.state === 'stagger')) {
      const awayDir = this.getCenterX() >= player.getCenterX() ? 1 : -1;
      if (this.state === 'stagger') {
        this.knockVx = awayDir * 260;
        this.knockTimer = 0.12;
      } else {
        this.knockVx = awayDir * 150;
        this.knockTimer = 0.10;
      }
    }

    // PH-06 死亡判定
    if (this.hp <= 0) {
      this._beginDeathSequence(player, world, callbacks);
      return { hit: true, parried: false };
    }

    // PH-02：P1 HP <= 369 标记待转 P2
    if (this.phase === 1 && this.hp <= BOSS_CFG.p2TriggerHp) {
      this.phaseTransPending = 2;
    }

    // PH-04：P2 HP <= 184 立即中断进入 P2->P3 转场
    if (this.phase === 2 && this.hp <= BOSS_CFG.p3TriggerHp && this.state !== 'p2p3_trans') {
      this._beginP2P3Transition(world);
      return { hit: true, parried: false };
    }

    // ST-01 / ST-02 硬直计数与硬直提前结束
    const isRoaring = this.state === 'intro_roar' || (this.state === 'move' && this.currentMove === 'M13');
    if (this.state === 'stagger') {
      this.staggerDmgTaken += dmg;
      if (this.staggerDmgTaken >= 36) {
        this._endStaggerAndStartM1(player, world);
      }
    } else if (!isRoaring) {
      this.staggerCount += 1;
      if (this.staggerCount >= 6) {
        this.staggerCount = 0;
        this.staggerPending = true;
      }
    }

    return { hit: true, parried: false };
  }

  // PH-04 -> PH-05 立即中断进入 P2->P3 转场
  _beginP2P3Transition(world) {
    this.staggerPending = false;
    this.staggerCount = 0;
    this.phaseTransPending = 0;
    this.currentMove = null;
    this.recoverSlideMode = false;
    this.vx = 0;
    this.vy = 0;
    this.customRot = 0;
    this._clearHazards();

    this.state = 'p2p3_trans';
    if (this.visible) {
      // 先执行 M1-1 下沉 0.3s
      this.subStep = 0;
      this.stateTimer = 0.3;
      this.sinkOffsetY = 0;
      this.spriteAlphaOverride = 1;
      this._setVisibility(true, true, false);
      this.vfx.playAnim('fx_dark_bolt', this.getCenterX(), BOSS_CFG.floorY, { scale: 2.3, tint: 0xc860ff });
    } else {
      // 已隐身，直接进入步骤 ① 暗化 1.0s
      this._setVisibility(false, false, false);
      this._startP2P3Darken(world);
    }
  }

  _startP2P3Darken(world) {
    this.subStep = 1;
    this.stateTimer = 1.0;
    this.vfx.triggerFlash(0xffffff, 0.3, 0.55);
    world.triggerShake(6, 1.0);
  }

  // ST-02 开始硬直
  _enterStagger() {
    this.state = 'stagger';
    this.stateTimer = 1.6;
    this.staggerPending = false;
    this.staggerDmgTaken = 0;
    this.currentMove = null;
    this.recoverSlideMode = false;
    this.vx = 0;
    this.vy = 0;
    this.customRot = 0;
    this.y = BOSS_CFG.floorY - this.h;
    this._setVisibility(true, true, true);
    this.vfx.spawnFlash(this.getCenterX(), this.y - 16, 0xffffff, 140);
    this.vfx.spawnSparks(this.getCenterX(), this.y - 16, 12, 0xffffff);
  }

  // ST-03 硬直结束立即执行一次完整 M1（不计入 lastMove）
  _endStaggerAndStartM1(player, world) {
    this.staggerRing.visible = false;
    this._startMove('M1', player, world, false, true);
  }

  // PH-06 / PH-07 开始终结演出
  _beginDeathSequence(player, world, callbacks) {
    this.hp = 0;
    this.state = 'dying';
    this.currentMove = null;
    this.outroTime = 0;
    this.outroBurstTimer = 0.25;
    this.outroBolt192 = false;
    this.outroBolt252 = false;
    this.outroCoreBroken = false;
    this.outroBannerShown = false;
    this.outroFanfarePlayed = false;
    this.customRot = 0;
    this.sinkOffsetY = 0;
    this.spriteAlphaOverride = -1;
    this._clearHazards();
    this._setVisibility(true, false, false);

    // 0s：向后击飞（水平 140、竖直 120 向上）
    const awayDir = this.getCenterX() >= player.getCenterX() ? 1 : -1;
    this.vx = awayDir * 140;
    this.vy = -120;

    this.audio.play('boss_roar');
    callbacks.triggerHitstop(0.18);
    world.triggerShake(12, 0.65);
    this.vfx.triggerFlash(0xfff4e0, 0.32, 0.62);
    this.vfx.triggerShockwave(0.5, 0.5, 1.5, 1.3);
    callbacks.onBossDyingStart();
  }

  // BS-07 选招时刻
  _selectNextAction(player, world, callbacks) {
    // 1. 待执行的 P1 -> P2 转换（PH-03）
    if (this.phaseTransPending === 2) {
      this.phaseTransPending = 0;
      this.phase = 2;
      this.p2FirstMoveDone = false;
      this._startM13(false, '虚空掠夺者 · 阶段二 暗雷狂潮', world, callbacks);
      return;
    }

    // 2. 待执行的硬直（ST-02）
    if (this.staggerPending) {
      this._enterStagger();
      return;
    }

    // 3. 刚进入 P2 且本阶段还没出过招：必出 M8
    if (this.phase === 2 && !this.p2FirstMoveDone) {
      this.p2FirstMoveDone = true;
      this.lastMove = 'M8';
      this._startMove('M8', player, world, true, false);
      return;
    }

    // 4. 从当前阶段招式池等概率抽取，排除 lastMove（BS-08）
    const dist = Math.abs(player.getCenterX() - this.getCenterX());
    const pool = ['M1', 'M2', 'M4', 'M5', 'M14'];
    if (dist < BOSS_CFG.nearDist) pool.push('M7');
    if (this.phase >= 2) pool.push('M8', 'M9', 'M10');
    if (this.phase >= 3) pool.push('M11', 'M12');

    const candidates = pool.filter((m) => m !== this.lastMove);
    const chosen = candidates.length > 0
      ? candidates[Math.floor(Math.random() * candidates.length)]
      : pool[0];
    this.lastMove = chosen;
    this._startMove(chosen, player, world, true, false);
  }

  // BS-05 选招预警闪光与脚下吸入粒子（FX-12）
  _spawnSelectWarning() {
    const wx = this.getCenterX() + 36 * this.facing;
    const wy = this.y - 10;
    const col = this.phase === 3 ? 0xffcf56 : 0xc978ff;
    this.vfx.spawnWarnFlash(wx, wy, col);
    this.vfx.spawnInhale(this.getCenterX(), this.y + this.h, 82, 9, col, 0.35);
  }

  _enterRecover(baseDuration, slideMode = false) {
    this.state = 'recover';
    this.currentMove = null;
    this.stateTimer = baseDuration * this.getTempo();
    this.recoverSlideMode = slideMode;
    this.customRot = 0;
    this.m4AimActive = false;
    this.m12DropWarnActive = false;
    this.parryGlow.visible = false;
    this.parryRune.visible = false;
    this.m12ChargeGlow.visible = false;
    if (!slideMode) {
      this.vx = 0;
    }
    this.vy = 0;
    this._setVisibility(true, true, this.emergeProtectTimer <= 0);
  }

  // 启动 M13 战吼（PH-01 / PH-03 / PH-05）
  _startM13(fromIntro, toastText, world, callbacks) {
    this.state = fromIntro ? 'intro_roar' : 'move';
    this.currentMove = 'M13';
    this.subStep = 0;
    this.stateTimer = 1.2;
    this.m13FromIntro = fromIntro;
    this.m13ToastText = toastText;
    this.vx = 0;
    this.vy = 0;
    this.y = BOSS_CFG.floorY - this.h;
    this.customRot = 0;
    this.sinkOffsetY = 0;
    this.spriteAlphaOverride = -1;
    if (fromIntro) {
      this.facing = -1;
      this._setVisibility(true, false, false);
    } else {
      this._setVisibility(true, true, true);
    }

    this.audio.play('boss_roar');
    this.vfx.triggerShockwave(0.5, 0.5, 1.4, 1.2);
    world.triggerShake(11, 0.55);
    this.vfx.triggerFlash(this.phase === 3 ? 0xffcf56 : 0xc070ff, 0.25, 0.45);

    // FX-23：3 个圆环间隔 0.2s + 脚下特效 + 爆炎 + 放射光
    this.roarRingQueue = [0, 0.2, 0.4];
    const groundFx = this.phase === 3 ? 'fx_lightning' : 'fx_dark_bolt';
    this.vfx.playAnim(groundFx, this.getCenterX(), BOSS_CFG.floorY, { scale: 3.1, duration: 0.58 });
    this.vfx.playAnim('fx_fire_bomb', this.getCenterX(), this.getCenterY() - 16, { scale: 2.6, startFrame: 7, duration: 0.5 });
    this.vfx.spawnRays(this.getCenterX(), this.getCenterY(), 520, this.phase === 3 ? 0xffcf56 : 0xc860ff, 0.9);

    if (toastText && callbacks && callbacks.showToast) {
      callbacks.showToast(toastText, 2.2);
    }
  }

  // 启动具体招式（isFromPool 表示是否从招式池选出，fromStagger 用于 ST-03）
  _startMove(moveId, player, world, isFromPool = true, fromStagger = false) {
    this.state = 'move';
    this.currentMove = moveId;
    this.subStep = 0;
    this.recoverSlideMode = false;
    this.customRot = 0;
    this.m4AimActive = false;
    this.m12DropWarnActive = false;
    this.facing = player.getCenterX() >= this.getCenterX() ? 1 : -1;

    // BS-05：从招式池选招时显示预警闪光与吸入粒子
    if (isFromPool) {
      this._spawnSelectWarning();
    }

    switch (moveId) {
      case 'M1':
        // M1-1 下沉 0.3s
        this.vx = 0;
        this.vy = 0;
        this.stateTimer = 0.3;
        this.sinkOffsetY = 0;
        this.spriteAlphaOverride = 1;
        this.m1FromStagger = fromStagger;
        this._setVisibility(true, true, false);
        this.vfx.playAnim('fx_dark_bolt', this.getCenterX(), BOSS_CFG.floorY, { scale: 2.3, tint: 0xc860ff });
        break;

      case 'M2':
        // M2-1 前摇 0.45s
        this.m2Seg = 1;
        this.stateTimer = 0.45;
        this.vx = -this.facing * 90;
        this.vy = 0;
        break;

      case 'M3':
        // M3-1 下蹲 0.25s（由 M2-5 派生）
        this.stateTimer = 0.25;
        this.vx = 0;
        this.vy = 0;
        this.m3SlashTimer = 0;
        this.m3SlashAngle = 0;
        break;

      case 'M4':
        if (isFromPool) {
          // M4-1 由招式池选中：先按 BS-10 起跳
          this.subStep = 0;
          this.vx = 0;
          this.vy = -900;
        } else {
          // 由 M1 / M3 派生：已在最高点，直接悬停瞄准 0.3s
          this.subStep = 1;
          this.stateTimer = 0.3;
          this.vx = 0;
          this.vy = 0;
          this.m4AimActive = true;
        }
        break;

      case 'M5':
        // M5-1 地面前摇 0.5s
        this.stateTimer = 0.5;
        this.vx = 0;
        this.vy = 0;
        break;

      case 'M6':
        // M6-1 悬停前摇 0.4s（仅由 M1 / M3 派生）
        this.stateTimer = 0.4;
        this.vx = 0;
        this.vy = 0;
        break;

      case 'M7':
        // M7-1 直接进入 0.7s 架招
        this.m7Parried = false;
        this.m7CounterType = 0;
        this.stateTimer = 0.7;
        this.vx = 0;
        this.vy = 0;
        this.parryGlow.visible = true;
        this.parryRune.visible = true;
        break;

      case 'M8':
        // M8-1 地面施法 0.4s
        this.stateTimer = 0.4;
        this.vx = 0;
        this.vy = 0;
        break;

      case 'M9':
        // M9-1 地面施法 0.4s
        this.stateTimer = 0.4;
        this.vx = 0;
        this.vy = 0;
        break;

      case 'M10':
        // M10-1 跃起飞向中央上空
        this.subStep = 0;
        this.vy = -790;
        this.vx = (6725 - this.x) / 0.556;
        break;

      case 'M11':
        // M11-1 下沉 0.3s 后隐身
        this.m11IsTransition = false;
        this.m11WaveIndex = 0;
        this.m11Dir1 = player.getCenterX() < BOSS_CFG.midX ? -1 : 1; // 从对面墙出发：pc < 6750 -> 右墙向左 (-1)
        this.m11Dir2 = -this.m11Dir1;
        this.subStep = 0;
        this.stateTimer = 0.3;
        this.vx = 0;
        this.vy = 0;
        this.sinkOffsetY = 0;
        this.spriteAlphaOverride = 1;
        this._setVisibility(true, true, false);
        this.vfx.playAnim('fx_dark_bolt', this.getCenterX(), BOSS_CFG.floorY, { scale: 2.3, tint: 0xc860ff });
        break;

      case 'M12':
        // M12-1 前摇 0.45s 站定下蹲 + 白色强光
        this.subStep = 0;
        this.stateTimer = 0.45;
        this.vx = 0;
        this.vy = 0;
        this.m12ChargeGlow.visible = true;
        break;

      case 'M14':
        // M14-1 前摇 0.26s
        this.m14SlashIdx = 0;
        this.subStep = 0;
        this.stateTimer = 0.26;
        this.vx = 0;
        this.vy = 0;
        break;

      default:
        this._enterRecover(0.4);
        break;
    }
  }

  // 主每帧更新
  update(dt, gameTime, player, world, onPlayerHit, callbacks) {
    if (this.hurtTintTimer > 0) this.hurtTintTimer = Math.max(0, this.hurtTintTimer - dt);

    // 破土保护计时（BS-03）
    if (this.emergeProtectTimer > 0) {
      this.emergeProtectTimer = Math.max(0, this.emergeProtectTimer - dt);
      if (this.emergeProtectTimer <= 0 && this.visible && this.hittable && this.state !== 'dying') {
        if (!(this.state === 'move' && this.currentMove === 'M1' && this.subStep === 0) &&
            !(this.state === 'move' && this.currentMove === 'M11' && this.subStep === 0)) {
          this.contactDmg = true;
        }
      }
    }

    // 击退位移（BS-04）
    if (this.knockTimer > 0) {
      this.knockTimer = Math.max(0, this.knockTimer - dt);
      this.x = clamp(this.x + this.knockVx * dt, BOSS_CFG.minX, BOSS_CFG.maxX);
    }

    // 战吼延迟圆环队列（FX-23）
    for (let i = this.roarRingQueue.length - 1; i >= 0; i--) {
      this.roarRingQueue[i] -= dt;
      if (this.roarRingQueue[i] <= 0) {
        this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 700, 0xfff0be, 0.8);
        this.roarRingQueue.splice(i, 1);
      }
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
    if (this.state === 'intro_rise') {
      this.stateTimer -= dt;
      const p = clamp(1 - this.stateTimer / 0.6, 0, 1);
      this.sinkOffsetY = 72 * (1 - p);
      this.spriteAlphaOverride = p;
      if (this.stateTimer <= 0) {
        this.sinkOffsetY = 0;
        this.spriteAlphaOverride = -1;
        this._startM13(true, '', world, callbacks);
      }
    } else if (this.state === 'intro_roar') {
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        // PH-01 1.8s：进入 P1、显示血条、相机平滑移回玩家（不阻塞玩家与 Boss）、收招 0.3s
        this.phase = 1;
        this.barVisible = true;
        world.startBossIntroReturnCam(this);
        this._enterRecover(0.3);
      }
    } else if (this.state === 'p2p3_trans') {
      this._updateP2P3Transition(dt, gameTime, player, world, callbacks);
    } else if (this.state === 'stagger') {
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        this._endStaggerAndStartM1(player, world);
      }
    } else if (this.state === 'recover') {
      this._updateRecover(dt, player, world, callbacks);
    } else if (this.state === 'move') {
      this._updateMove(dt, gameTime, player, world, recordAttack, callbacks);
    }

    // 边界钳制 BS-01
    this.x = clamp(this.x, BOSS_CFG.minX, BOSS_CFG.maxX);
    this.y = Math.max(BOSS_CFG.minY, this.y);

    // BS-02 结算本体攻击与接触伤害（同帧只结算一次，攻击判定优先）
    if (frameAttackHit) {
      onPlayerHit(frameAttackDmg, frameAttackSrcX, frameAttackSrcY);
    } else if (this.contactDmg && this.visible && rectOverlap(this, player)) {
      onPlayerHit(1, this.getCenterX(), this.getCenterY());
    }

    // 更新全部场地危险物与视觉
    this._updateHazards(dt, gameTime, player, world, onPlayerHit);
    this._syncVisual(dt, gameTime);
  }

  // BS-06 收招更新
  _updateRecover(dt, player, world, callbacks) {
    this.facing = player.getCenterX() >= this.getCenterX() ? 1 : -1;

    // 重力
    if (!this.isOnGround()) {
      this.vy = Math.min(820, this.vy + GRAVITY * dt);
      this.y += this.vy * dt;
      if (this.y >= BOSS_CFG.floorY - this.h) {
        this.y = BOSS_CFG.floorY - this.h;
        this.vy = 0;
      }
    }

    if (this.recoverSlideMode) {
      // M4-4 落地滑行衰减
      this.x += this.vx * dt;
      this.vx = decay(this.vx, 0.82, dt);
    } else {
      const horizDist = Math.abs(player.getCenterX() - this.getCenterX());
      if (horizDist > 225) {
        this.vx = 145 * this.facing;
      } else if (horizDist < 125) {
        this.vx = -115 * this.facing;
      } else {
        this.vx = decay(this.vx, 0.82, dt);
      }
      this.x += this.vx * dt;
    }

    this.stateTimer -= dt;
    if (this.stateTimer <= 0) {
      this.recoverSlideMode = false;
      this.vx = 0;
      this._selectNextAction(player, world, callbacks);
    }
  }

  // PH-05 P2 -> P3 转场状态机
  _updateP2P3Transition(dt, gameTime, player, world, callbacks) {
    if (this.subStep === 0) {
      // 先下沉 0.3s
      this.stateTimer -= dt;
      const p = clamp(1 - this.stateTimer / 0.3, 0, 1);
      this.sinkOffsetY = 72 * p;
      this.spriteAlphaOverride = 1 - p;
      if (this.stateTimer <= 0) {
        this.vfx.playAnim('fx_ghost_vanish', this.getCenterX(), this.getCenterY(), { tint: 0xb870ff });
        this.audio.play('boss_void');
        this._setVisibility(false, false, false);
        this.sinkOffsetY = 0;
        this.spriteAlphaOverride = -1;
        this._startP2P3Darken(world);
      }
    } else if (this.subStep === 1) {
      // ① 0-1.0s 持续震屏 6px + 屏幕上方飘落黑粒（FX-21）
      world.triggerShake(6, 0.12);
      this._spawnTransitionFallParticles(world);
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        // ② 开始 M11 第 1 浪预警（固定左墙 -> 右墙）
        this.subStep = 2;
        this.m11WaveIndex = 0;
        this.m11Dir1 = 1;
        this.m11Dir2 = -1;
        this.m11WarnSide = -1; // 左墙
        this.m11WarnTimer = 1.35;
      }
    } else if (this.subStep === 2) {
      // 巨浪预警 1.35s
      this._spawnWaveWarnParticles(this.m11WarnSide);
      world.triggerShake(6, 0.12);
      this.m11WarnTimer -= dt;
      if (this.m11WarnTimer <= 0) {
        const dir = this.m11WaveIndex === 0 ? this.m11Dir1 : this.m11Dir2;
        this._spawnVoidWave(dir);
        this.subStep = 3;
      }
    } else if (this.subStep === 3) {
      // 等待当前浪消失
      if (this.m11Waves.length === 0) {
        if (this.m11WaveIndex === 0) {
          this.m11WaveIndex = 1;
          this.subStep = 4;
          this.stateTimer = 1.15; // M11-5 间隔 1.15s 后开始第 2 浪预警
        } else {
          // ③ 第 2 浪消失后等 1.0s，在 x=6750 预警 0.3s 破土
          this.subStep = 5;
          this.stateTimer = 1.0;
        }
      }
    } else if (this.subStep === 4) {
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        this.subStep = 2;
        this.m11WarnSide = 1; // 右墙
        this.m11WarnTimer = 1.35;
      }
    } else if (this.subStep === 5) {
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        this.subStep = 6;
        this.stateTimer = 0.3;
        this.m1WarnActive = true;
        this.m1WarnX = BOSS_CFG.midX;
      }
    } else if (this.subStep === 6) {
      this.stateTimer -= dt;
      if (this.stateTimer <= 0) {
        this.m1WarnActive = false;
        this.x = clamp(BOSS_CFG.midX - this.w * 0.5, BOSS_CFG.minX, BOSS_CFG.maxX);
        this.y = BOSS_CFG.floorY - this.h;
        this.facing = player.getCenterX() >= this.getCenterX() ? 1 : -1;
        this.phase = 3;
        this.emergeProtectTimer = 0.3;
        this._setVisibility(true, true, false);
        this.vfx.playAnim('fx_ghost_appear', this.getCenterX(), this.getCenterY(), { tint: 0xc878ff });
        this.vfx.playAnim('fx_dark_bolt', this.getCenterX(), BOSS_CFG.floorY, { scale: 2.3, tint: 0xc860ff });
        this.audio.play('boss_void');
        // 切 P3 后执行 M13 + 提示
        this._startM13(false, '虚空掠夺者 · 终幕 血月灾厄', world, callbacks);
      }
    }
  }

  _spawnTransitionFallParticles(world) {
    const viewL = world.viewLeft || (BOSS_CFG.leftWall - 60);
    const viewT = world.viewTop || (BOSS_CFG.floorY - 720);
    for (let i = 0; i < 2; i++) {
      this.vfx.spawnParticle(viewL + randRange(0, 1280), viewT - 10, {
        vx: randRange(-15, 15),
        vy: randRange(40, 120),
        gravity: 0,
        drag: 1.0,
        color: 0x1a0828,
        minSize: 4,
        maxSize: 8,
        minLife: 1.5,
        maxLife: 2.5,
        add: false,
      });
    }
  }

  _spawnWaveWarnParticles(side) {
    const baseX = side < 0 ? BOSS_CFG.leftWall : BOSS_CFG.rightWall - 120;
    for (let i = 0; i < 2; i++) {
      this.vfx.spawnParticle(baseX + randRange(0, 120), BOSS_CFG.floorY - 4, {
        vx: randRange(-20, 20),
        vy: -randRange(60, 160),
        gravity: 0,
        drag: 1.0,
        color: 0x1a0828,
        minSize: 4,
        maxSize: 8,
        minLife: 0.4,
        maxLife: 0.8,
        add: false,
      });
    }
  }

  _spawnVoidWave(dir) {
    const startX = dir > 0 ? BOSS_CFG.leftWall + 50 : BOSS_CFG.rightWall - 50;
    const spr = new PIXI.Sprite(this.frames.fx_hell_fire[0]);
    spr.anchor.set(0.5, 1);
    spr.tint = 0x9b54ff;
    spr.blendMode = PIXI.BLEND_MODES.ADD;
    this.hazardSpriteLayer.addChild(spr);

    this.m11Waves.push({
      x: startX,
      dir,
      w: 100,
      speed: 752,
      age: 0,
      spr,
    });
    this.audio.play('boss_wave');
  }

  _spawnFlameStrip(originX, originY, angleRad, length, duration) {
    const sprites = [];
    const cos = Math.cos(angleRad);
    const sin = Math.sin(angleRad);
    for (let d = 30; d <= length; d += 60) {
      const sp = new PIXI.Sprite(this.frames.fx_hell_fire[0]);
      sp.anchor.set(0.5, 1);
      sp.position.set(originX + cos * d, originY + sin * d);
      sp.scale.set(1.1);
      sp.tint = 0x9b54ff;
      sp.blendMode = PIXI.BLEND_MODES.ADD;
      this.hazardSpriteLayer.addChild(sp);
      sprites.push(sp);
    }
    this.flameStrips.push({
      sprites,
      age: 0,
      activeDur: duration,
      fadeDur: 0.15,
    });
  }

  // 全部 14 招更新逻辑（M1 ~ M14）
  _updateMove(dt, gameTime, player, world, recordAttack, callbacks) {
    const c = this.getTempo();
    const pcx = player.getCenterX();
    const pcy = player.getCenterY();

    switch (this.currentMove) {
      case 'M1': {
        if (this.subStep === 0) {
          // M1-1 下沉 0.3s
          this.stateTimer -= dt;
          const p = clamp(1 - this.stateTimer / 0.3, 0, 1);
          this.sinkOffsetY = 72 * p;
          this.spriteAlphaOverride = 1 - p;
          if (this.stateTimer <= 0) {
            this.vfx.playAnim('fx_ghost_vanish', this.getCenterX(), this.getCenterY(), { tint: 0xb870ff });
            this.audio.play('boss_void');
            this._setVisibility(false, false, false);
            this.sinkOffsetY = 0;
            this.spriteAlphaOverride = -1;
            // M1-2 目标（τ=0）
            const sign = Math.random() < 0.5 ? 1 : -1;
            this.m1TargetX = clamp(pcx + sign * randRange(145, 230), 6140, 7360);
            this.subStep = 1;
            this.stateTimer = 0.1; // τ=0 ~ 0.1s 隐身等待
          }
        } else if (this.subStep === 1) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 2;
            this.stateTimer = 0.3; // τ=0.1 ~ 0.4s 破土预警柱（FX-15）
            this.m1WarnActive = true;
            this.m1WarnX = this.m1TargetX;
          }
        } else if (this.subStep === 2) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            // M1-4 破土
            this.m1WarnActive = false;
            this.x = clamp(this.m1TargetX - this.w * 0.5, BOSS_CFG.minX, BOSS_CFG.maxX);
            this.y = BOSS_CFG.floorY - this.h;
            this.facing = pcx >= this.getCenterX() ? 1 : -1;
            this.emergeProtectTimer = 0.3;
            this._setVisibility(true, true, false);
            this.vfx.playAnim('fx_ghost_appear', this.getCenterX(), this.getCenterY(), { tint: 0xc878ff });
            this.vfx.playAnim('fx_dark_bolt', this.getCenterX(), BOSS_CFG.floorY, { scale: 2.3, tint: 0xc860ff });
            this.audio.play('boss_void');

            if (Math.random() < 0.5) {
              // 50% 站立收招 0.25 * c
              this._enterRecover(0.25);
            } else {
              // 50% 按 BS-10 起跳至最高点，再等概率接 M4 或 M6
              this.subStep = 3;
              this.vx = 0;
              this.vy = -900;
            }
          }
        } else if (this.subStep === 3) {
          // BS-10 起跳上升至最高点
          this.vy += GRAVITY * dt;
          this.y += this.vy * dt;
          if (this.vy >= 0) {
            this.vy = 0;
            const nextDerived = Math.random() < 0.5 ? 'M4' : 'M6';
            this._startMove(nextDerived, player, world, false, false);
          }
        }
        break;
      }

      case 'M2': {
        if (this.subStep === 0) {
          // M2-1 前摇 0.45s 后退 + 黑色粒子
          this.x += this.vx * dt;
          if (Math.random() < 0.45) {
            this.vfx.spawnInhale(this.getCenterX(), this.y + this.h, 58, 1, 0x1a0828, 0.32);
          }
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this._startM2DashSegment(player);
          }
        } else if (this.subStep === 1) {
          // M2-2 突进段（最长 0.777s，速度 690 px/s）
          this.x += this.vx * dt;
          this.stateTimer -= dt;

          // M2-3 尖刺每 0.095s 生成
          this.m2SpikeTimer -= dt;
          if (this.m2SpikeTimer <= 0) {
            this.m2SpikeTimer = 0.095;
            this._spawnM2Spike(this.getCenterX());
          }

          // M2-2 判定框 {B.x-10, B.y+8, B.w+20, B.h-8}
          const hb = { x: this.x - 10, y: this.y + 8, w: this.w + 20, h: this.h - 8 };
          if (rectOverlap(hb, player)) recordAttack(2);

          const hitEdge = (this.facing < 0 && this.x <= BOSS_CFG.minX) ||
                          (this.facing > 0 && this.x >= BOSS_CFG.maxX);
          if (this.stateTimer <= 0 || hitEdge) {
            this.vx = 0;
            if (this.m2Seg === 1) {
              // M2-4 第 1 段后停顿 0.35s 进入第 2 段
              this.m2Seg = 2;
              this.subStep = 2;
              this.stateTimer = 0.35;
            } else if (this.m2Seg === 2) {
              // M2-5 第 2 段后决策
              const playerAbove = (BOSS_CFG.floorY - (player.y + player.h)) >= 120;
              if (playerAbove) {
                this._startMove('M3', player, world, false, false);
              } else {
                const roll = Math.random();
                if (roll < 0.6) {
                  this.m2Seg = 3;
                  this.subStep = 2;
                  this.stateTimer = 0.35;
                } else if (roll < 0.8) {
                  this._startMove('M5', player, world, false, false);
                } else {
                  this._startMove('M3', player, world, false, false);
                }
              }
            } else {
              // 第 3 段结束收尾挥砍 0.14s
              this.subStep = 3;
              this.stateTimer = 0.14;
              const slashCol = this.phase === 3 ? 0xffe08a : 0xff7aa8;
              this.vfx.spawnSlash(this, 74, this.facing > 0 ? 0 : Math.PI, this.facing < 0, this.facing * 42, -4, slashCol);
            }
          }
        } else if (this.subStep === 2) {
          // 段间停顿 0.35s
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this._startM2DashSegment(player);
          }
        } else if (this.subStep === 3) {
          // 第 3 段收尾挥砍 0.14s
          this.stateTimer -= dt;
          const hb = this.facing > 0
            ? { x: this.x + this.w - 8, y: this.y, w: 94, h: 72 }
            : { x: this.x - 86, y: this.y, w: 94, h: 72 };
          if (rectOverlap(hb, player)) recordAttack(2);
          if (this.stateTimer <= 0) {
            this._enterRecover(0.6); // M2-6 收招 0.6 * c
          }
        }
        break;
      }

      case 'M3': {
        if (this.subStep === 0) {
          // M3-1 下蹲 0.25s
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.vx = this.facing * 300;
            this.vy = -760;
            this.m3SlashTimer = 0;
          }
        } else if (this.subStep === 1) {
          // M3-2 升龙（水平 300、竖直 760、重力 1420，半径 80 圆形判定）
          this.vy += GRAVITY * dt;
          this.x += this.vx * dt;
          this.y += this.vy * dt;

          this.m3SlashTimer -= dt;
          if (this.m3SlashTimer <= 0) {
            this.m3SlashTimer = 0.1;
            this.vfx.spawnSlash(this, 80, this.m3SlashAngle, false, 0, 0, 0xffffff);
            this.m3SlashAngle += (72 * Math.PI) / 180;
          }

          if (circleRectOverlap(this.getCenterX(), this.getCenterY(), 80, player)) {
            recordAttack(2);
          }

          // M3-3 到达最高点悬停，等概率接 M4 或 M6
          if (this.vy >= 0) {
            this.vx = 0;
            this.vy = 0;
            const nextDerived = Math.random() < 0.5 ? 'M4' : 'M6';
            this._startMove(nextDerived, player, world, false, false);
          }
        }
        break;
      }

      case 'M4': {
        if (this.subStep === 0) {
          // M4-1 BS-10 起跳至最高点
          this.vy += GRAVITY * dt;
          this.y += this.vy * dt;
          if (this.vy >= 0) {
            this.vy = 0;
            this.subStep = 1;
            this.stateTimer = 0.3;
            this.m4AimActive = true;
          }
        } else if (this.subStep === 1) {
          // M4-2 悬停瞄准 0.3s
          const dx = pcx - this.getCenterX();
          const dy = Math.max(10, pcy - this.getCenterY());
          this.facing = dx >= 0 ? 1 : -1;
          const downAngle = clamp(Math.atan2(dy, Math.abs(dx)), (20 * Math.PI) / 180, (80 * Math.PI) / 180);
          this.m4Angle = this.facing > 0 ? downAngle : Math.PI - downAngle;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            // M4-3 以 1000 px/s 沿最后角度俯冲
            this.m4AimActive = false;
            this.subStep = 2;
            this.m4DiveVx = Math.cos(this.m4Angle) * 1000;
            this.m4DiveVy = Math.sin(this.m4Angle) * 1000;
            this.vx = this.m4DiveVx;
            this.vy = this.m4DiveVy;
            this.audio.play('slash');
          }
        } else if (this.subStep === 2) {
          // M4-3 俯冲
          this.x += this.vx * dt;
          this.y += this.vy * dt;
          if (this.x <= BOSS_CFG.minX || this.x >= BOSS_CFG.maxX) {
            this.x = clamp(this.x, BOSS_CFG.minX, BOSS_CFG.maxX);
            this.vx = 0;
          }
          const hb = { x: this.x - 10, y: this.y - 6, w: this.w + 20, h: this.h + 12 };
          if (rectOverlap(hb, player)) recordAttack(2);

          if (this.y >= BOSS_CFG.floorY - this.h) {
            // M4-4 触地滑行 + 收招 0.55 * c
            this.y = BOSS_CFG.floorY - this.h;
            this.vy = 0;
            this.vx = this.m4DiveVx * 0.35;
            world.triggerShake(7, 0.18);
            this.vfx.playAnim('fx_fire_bomb', this.getCenterX(), BOSS_CFG.floorY - 12);
            this._enterRecover(0.55, true);
          }
        }
        break;
      }

      case 'M5': {
        if (this.subStep === 0) {
          // M5-1 前摇 0.5s
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.45;
            this.audio.play('boss_wave');
            const startX = this.facing > 0 ? this.x + this.w : this.x;
            const endX = this.facing > 0
              ? Math.min(BOSS_CFG.rightWall, startX + 470)
              : Math.max(BOSS_CFG.leftWall, startX - 470);
            const len = Math.abs(endX - startX);
            this._spawnFlameStrip(startX, BOSS_CFG.floorY, this.facing > 0 ? 0 : Math.PI, len, 0.45);
          }
        } else if (this.subStep === 1) {
          // M5-2 执行 0.45s，矩形判定从 B 前缘向前 470px（被墙截断）、离地 0-80px
          this.stateTimer -= dt;
          const x1 = this.facing > 0 ? this.x + this.w : Math.max(BOSS_CFG.leftWall, this.x - 470);
          const x2 = this.facing > 0 ? Math.min(BOSS_CFG.rightWall, this.x + this.w + 470) : this.x;
          if (x2 > x1) {
            const hb = { x: x1, y: BOSS_CFG.floorY - 80, w: x2 - x1, h: 80 };
            if (rectOverlap(hb, player)) recordAttack(2, (x1 + x2) * 0.5, BOSS_CFG.floorY - 40);
          }
          if (this.stateTimer <= 0) {
            this._enterRecover(0.55); // M5-3 收招 0.55 * c
          }
        }
        break;
      }

      case 'M6': {
        const updateM6Aim = () => {
          const dx = pcx - this.getCenterX();
          const dy = Math.max(10, pcy - this.getCenterY());
          this.facing = dx >= 0 ? 1 : -1;
          this.m6DownAngle = clamp(Math.atan2(dy, Math.abs(dx)), (20 * Math.PI) / 180, (80 * Math.PI) / 180);
          this.customRot = this.m6DownAngle * this.facing;
        };

        if (this.subStep === 0) {
          // M6-1 悬停前摇 0.4s
          updateM6Aim();
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            updateM6Aim();
            this.subStep = 1;
            this.stateTimer = 0.4;
            this.vx = -this.facing * 180;
            this.vy = 0;
            this.audio.play('boss_wave');
            const dirAng = this.facing > 0 ? this.m6DownAngle : Math.PI - this.m6DownAngle;
            this._spawnFlameStrip(this.getCenterX(), this.getCenterY(), dirAng, 300, 0.4);
          }
        } else if (this.subStep === 1) {
          // M6-2 执行 0.4s：后退 180 + 重力下落 + 半径 300 张角 60° 扇形
          this.vy = Math.min(820, this.vy + GRAVITY * dt);
          this.x += this.vx * dt;
          this.y = Math.min(BOSS_CFG.floorY - this.h, this.y + this.vy * dt);
          if (this.y >= BOSS_CFG.floorY - this.h) this.vy = 0;

          const dirAng = this.facing > 0 ? this.m6DownAngle : Math.PI - this.m6DownAngle;
          if (sectorRectOverlap(this.getCenterX(), this.getCenterY(), 300, dirAng, (30 * Math.PI) / 180, player)) {
            recordAttack(2);
          }

          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.customRot = 0;
            this.subStep = 2;
          }
        } else if (this.subStep === 2) {
          // M6-3 下落至地面后收招 0.4 * c
          this.vy = Math.min(820, this.vy + GRAVITY * dt);
          this.y += this.vy * dt;
          if (this.y >= BOSS_CFG.floorY - this.h) {
            this.y = BOSS_CFG.floorY - this.h;
            this.vy = 0;
            this._enterRecover(0.4);
          }
        }
        break;
      }

      case 'M7': {
        if (this.subStep === 0) {
          // M7-1 架招 0.7s
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.parryGlow.visible = false;
            this.parryRune.visible = false;
            this._enterRecover(0.3);
          }
        } else if (this.subStep === 1) {
          // M7-2 反击 ①：地面连刺 0.26s
          this.x += this.vx * dt;
          const hb = this.facing > 0
            ? { x: this.x + this.w - 6, y: this.y, w: 92, h: 72 }
            : { x: this.x - 86, y: this.y, w: 92, h: 72 };
          if (rectOverlap(hb, player)) recordAttack(2);
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this._enterRecover(0.55);
          }
        } else if (this.subStep === 2) {
          // M7-2 反击 ②：隐身 0.16s
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            const targetCx = pcx - player.facing * 110;
            const targetCy = pcy - 145;
            this.x = clamp(targetCx - this.w * 0.5, BOSS_CFG.minX, BOSS_CFG.maxX);
            this.y = clamp(targetCy - this.h * 0.5, BOSS_CFG.minY, BOSS_CFG.floorY - this.h);
            this.facing = pcx >= this.getCenterX() ? 1 : -1;
            this._setVisibility(true, true, true);
            this.vfx.playAnim('fx_ghost_appear', this.getCenterX(), this.getCenterY(), { tint: 0xffe08a });
            const ang = Math.atan2(pcy - this.getCenterY(), pcx - this.getCenterX());
            this.m7Vx = Math.cos(ang) * 760;
            this.m7Vy = Math.sin(ang) * 760;
            this.audio.play('slash');
            this.subStep = 3;
            this.stateTimer = 0.45;
          }
        } else if (this.subStep === 3) {
          // 反击 ②：空中直线斩（最多 0.45s 或触地）
          this.x += this.m7Vx * dt;
          this.y += this.m7Vy * dt;
          const hb = { x: this.x - 12, y: this.y - 8, w: this.w + 24, h: this.h + 16 };
          if (rectOverlap(hb, player)) recordAttack(2);
          this.stateTimer -= dt;
          const touchedGround = this.y >= BOSS_CFG.floorY - this.h;
          if (touchedGround) this.y = BOSS_CFG.floorY - this.h;
          if (this.stateTimer <= 0 || touchedGround) {
            // 背离玩家跳开（vx=300, vy=-420）
            const awayDir = this.getCenterX() >= pcx ? 1 : -1;
            this.vx = awayDir * 300;
            this.vy = -420;
            this.subStep = 4;
          }
        } else if (this.subStep === 4) {
          // 跳开下落至地面后收招 0.55 * c
          this.vy = Math.min(820, this.vy + GRAVITY * dt);
          this.x += this.vx * dt;
          this.y += this.vy * dt;
          if (this.y >= BOSS_CFG.floorY - this.h) {
            this.y = BOSS_CFG.floorY - this.h;
            this.vx = 0;
            this.vy = 0;
            this._enterRecover(0.55);
          }
        }
        break;
      }

      case 'M8': {
        // M8-1 地面施法 0.4s -> 固定 4 处预警 0.75s、爆发 0.5s（宽 40 高 270）
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) {
          for (const px of M8_PILLAR_XS) {
            this._spawnM8Pillar(px);
          }
          this._enterRecover(0.4);
        }
        break;
      }

      case 'M9': {
        // M9-1 地面施法 0.4s，结束时记录 P0 并生成 3 颗星核
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) {
          this.m9AimX = pcx;
          this.m9AimY = pcy;
          for (let i = 0; i < 3; i++) {
            const sx = clamp(this.getCenterX() + M9_CORE_OFFSETS[i][0], 6140, 7360);
            const sy = Math.max(1700, this.getCenterY() + M9_CORE_OFFSETS[i][1]);
            this._spawnM9Core(sx, sy, M9_CHARGE_DURS[i], this.m9AimX, this.m9AimY);
          }
          this._enterRecover(0.5);
        }
        break;
      }

      case 'M10': {
        if (this.subStep === 0) {
          // M10-1 跃起至中央上空
          this.vy += GRAVITY * dt;
          this.x += this.vx * dt;
          this.y += this.vy * dt;
          if (this.vy >= 0) {
            this.vx = 0;
            this.vy = 0;
            this.subStep = 1;
            this.stateTimer = 0.45; // M10-2 空中施法 0.45s
          }
        } else if (this.subStep === 1) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            // M10-3 抛出 6 颗液滴（左右各 3，k=1,2,3）
            const cx = this.getCenterX();
            const cy = this.getCenterY();
            for (const dir of [-1, 1]) {
              for (let k = 1; k <= 3; k++) {
                this.projectiles.spawn({
                  kind: 'boss_m10',
                  styleKey: 'm10_droplet',
                  x: cx,
                  y: cy,
                  vx: dir * (120 + 115 * k),
                  vy: -(210 + 45 * k),
                  radius: 10,
                  gravity: 960,
                  damage: 1,
                  parryable: true,
                  maxLife: 4.5,
                  bounceWalls: true,
                  leftWall: BOSS_CFG.leftWall,
                  rightWall: BOSS_CFG.rightWall,
                  floorY: BOSS_CFG.floorY,
                  onGround: (gx) => this._spawnM10Puddle(gx),
                });
              }
            }
            this.audio.play('boss_void');
            this.subStep = 2;
            this.vy = 0;
          }
        } else if (this.subStep === 2) {
          // M10-5 受重力下落，落地后收招 0.4 * c
          this.vy = Math.min(820, this.vy + GRAVITY * dt);
          this.y += this.vy * dt;
          if (this.y >= BOSS_CFG.floorY - this.h) {
            this.y = BOSS_CFG.floorY - this.h;
            this.vy = 0;
            this._enterRecover(0.4);
          }
        }
        break;
      }

      case 'M11': {
        if (this.subStep === 0) {
          // M11-1 下沉 0.3s 后隐身并立即开始第 1 浪预警
          this.stateTimer -= dt;
          const p = clamp(1 - this.stateTimer / 0.3, 0, 1);
          this.sinkOffsetY = 72 * p;
          this.spriteAlphaOverride = 1 - p;
          if (this.stateTimer <= 0) {
            this.vfx.playAnim('fx_ghost_vanish', this.getCenterX(), this.getCenterY(), { tint: 0xb870ff });
            this.audio.play('boss_void');
            this._setVisibility(false, false, false);
            this.sinkOffsetY = 0;
            this.spriteAlphaOverride = -1;
            this.subStep = 1;
            this.m11WarnSide = this.m11Dir1 > 0 ? -1 : 1;
            this.m11WarnTimer = 1.35;
          }
        } else if (this.subStep === 1) {
          // M11-3 预警 1.35s
          this._spawnWaveWarnParticles(this.m11WarnSide);
          world.triggerShake(6, 0.12);
          this.m11WarnTimer -= dt;
          if (this.m11WarnTimer <= 0) {
            const dir = this.m11WaveIndex === 0 ? this.m11Dir1 : this.m11Dir2;
            this._spawnVoidWave(dir);
            this.subStep = 2;
          }
        } else if (this.subStep === 2) {
          // 等待当前浪消失
          if (this.m11Waves.length === 0) {
            if (this.m11WaveIndex === 0) {
              this.m11WaveIndex = 1;
              this.subStep = 3;
              this.stateTimer = 1.15; // M11-5 间隔 1.15s 后开始第 2 浪预警
            } else {
              // M11-7 第 2 浪消失后按 M1-2 ~ M1-4 破土
              const sign = Math.random() < 0.5 ? 1 : -1;
              this.m1TargetX = clamp(pcx + sign * randRange(145, 230), 6140, 7360);
              this.currentMove = 'M1';
              this.subStep = 1;
              this.stateTimer = 0.1;
            }
          }
        } else if (this.subStep === 3) {
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.m11WarnSide = this.m11Dir2 > 0 ? -1 : 1;
            this.m11WarnTimer = 1.35;
          }
        }
        break;
      }

      case 'M12': {
        if (this.subStep === 0) {
          // M12-1 前摇 0.45s 站定下蹲 + 白色强光
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.m12ChargeGlow.visible = false;
            this.vfx.playAnim('fx_ghost_vanish', this.getCenterX(), this.getCenterY(), { tint: 0xffffff });
            this._setVisibility(false, false, false);

            // M12-2 生成 3 个半径 150 的白色领域
            const ax = clamp(pcx, 6230, 7270);
            const ay = clamp(pcy, 1740, BOSS_CFG.floorY - 80);
            const bx = clamp(ax - 300, 6230, 7270);
            const cx = clamp(ax + 300, 6230, 7270);
            const distB = Math.abs(bx - BOSS_CFG.midX);
            const distC = Math.abs(cx - BOSS_CFG.midX);
            const highIsB = distB <= distC;

            this.m12Circles = [
              { x: ax, y: ay, radius: 150, start: 0.6, end: 1.0, active: false, done: false },
              { x: bx, y: highIsB ? ay - 50 : ay, radius: 150, start: highIsB ? 1.6 : 1.1, end: highIsB ? 2.0 : 1.5, active: false, done: false },
              { x: cx, y: highIsB ? ay : ay - 50, radius: 150, start: highIsB ? 1.1 : 1.6, end: highIsB ? 1.5 : 2.0, active: false, done: false },
            ];
            this.m12HighIdx = highIsB ? 1 : 2;
            this.m12Elapsed = 0;
            this.m12SlashTimer = 0;
            this.m12SlashAngle = 0;
            this.subStep = 1;
          }
        } else if (this.subStep === 1) {
          // M12-3 阶段 A（0 ~ 2.0s）三次乱斩
          this.m12Elapsed += dt;
          let activeCircle = null;
          for (const cr of this.m12Circles) {
            if (this.m12Elapsed >= cr.start && this.m12Elapsed < cr.end) {
              cr.active = true;
              activeCircle = cr;
            } else if (this.m12Elapsed >= cr.end) {
              cr.active = false;
              cr.done = true;
            }
          }

          if (activeCircle) {
            this.x = clamp(activeCircle.x - this.w * 0.5, BOSS_CFG.minX, BOSS_CFG.maxX);
            this.y = clamp(activeCircle.y - this.h * 0.5, BOSS_CFG.minY, BOSS_CFG.floorY - this.h);
            this._setVisibility(true, false, false);
            this.m12SlashTimer -= dt;
            if (this.m12SlashTimer <= 0) {
              this.m12SlashTimer = 0.1;
              this.vfx.spawnSlash(this, 80, this.m12SlashAngle, false, 0, 0, 0xffffff);
              this.m12SlashAngle += (72 * Math.PI) / 180;
            }
            if (circleRectOverlap(activeCircle.x, activeCircle.y, activeCircle.radius, player)) {
              recordAttack(3, activeCircle.x, activeCircle.y);
            }
          } else {
            this._setVisibility(false, false, false);
          }

          if (this.m12Elapsed >= 2.0) {
            // M12-4 阶段 B：高位现身悬停 0.4s
            const highCr = this.m12Circles[this.m12HighIdx];
            this.m12Circles = [];
            let targetCx = highCr.x;
            let targetCy = highCr.y;
            if (Math.abs(pcx - highCr.x) > 200) {
              targetCx = pcx;
              targetCy = pcy - 300;
            }
            this.x = clamp(targetCx - this.w * 0.5, BOSS_CFG.minX, BOSS_CFG.maxX);
            this.y = clamp(targetCy - this.h * 0.5, BOSS_CFG.minY, BOSS_CFG.floorY - this.h);
            this._setVisibility(true, true, true);
            this.m12DropWarnActive = true;
            this.subStep = 2;
            this.stateTimer = 0.4;
          }
        } else if (this.subStep === 2) {
          // 悬停预警 0.4s
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.m12DropWarnActive = false;
            this.subStep = 3;
            this.vy = 1600;
            this.audio.play('slash');
          }
        } else if (this.subStep === 3) {
          // 1600 px/s 垂直下砸
          this.y += this.vy * dt;
          if (rectOverlap(this, player)) recordAttack(2);
          if (this.y >= BOSS_CFG.floorY - this.h) {
            this.y = BOSS_CFG.floorY - this.h;
            this.vy = 0;
            this.vfx.playAnim('fx_lightning', this.getCenterX(), BOSS_CFG.floorY, { scale: 2.9, duration: 0.52 });
            world.triggerShake(9, 0.25);
            // M12-5 触地 0.15s 后推出一排黑色地刺，持续 0.6s
            const x1 = Math.max(BOSS_CFG.leftWall, this.getCenterX() - 360);
            const x2 = Math.min(BOSS_CFG.rightWall, this.getCenterX() + 360);
            this.m12SpikeRow = { x1, x2, delay: 0.15, age: 0, duration: 0.6 };
            this._enterRecover(0.7); // M12-6 收招 0.7 * c
          }
        }
        break;
      }

      case 'M13': {
        // M13 阶段战吼 1.2s，结束后收招 0.3 * c
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) {
          this._enterRecover(0.3);
        }
        break;
      }

      case 'M14': {
        if (this.subStep === 0) {
          // M14-1 前摇 0.26s 或斩击间隔 0.16 * c
          this.facing = pcx >= this.getCenterX() ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            // M14-3 第 3 斩前判定距离
            if (this.m14SlashIdx === 2) {
              const dist = Math.abs(pcx - this.getCenterX());
              if (dist < 60) {
                this._startMove('M7', player, world, false, false);
                return;
              }
              if (dist > 300) {
                this._startMove('M5', player, world, false, false);
                return;
              }
            }
            this.subStep = 1;
            this.stateTimer = 0.14;
            this.vx = this.facing * 560;
            this.audio.play('slash');
            const slashCol = this.phase === 3 ? 0xffe08a : 0xff7aa8;
            this.vfx.spawnSlash(this, 74, this.facing > 0 ? 0 : Math.PI, this.facing < 0, this.facing * 42, -4, slashCol);
          }
        } else if (this.subStep === 1) {
          // M14-2 单次斩击 0.14s
          this.x += this.vx * dt;
          const hb = this.facing > 0
            ? { x: this.x + this.w - 8, y: this.y, w: 94, h: 72 }
            : { x: this.x - 86, y: this.y, w: 94, h: 72 };
          if (rectOverlap(hb, player)) recordAttack(2);
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.vx = 0;
            this.m14SlashIdx += 1;
            if (this.m14SlashIdx < 3) {
              this.subStep = 0;
              this.stateTimer = 0.16 * c; // BS-08：M14 斩击间隔乘 c
            } else {
              this._enterRecover(0.45); // M14-4 收招 0.45 * c
            }
          }
        }
        break;
      }

      default:
        this._enterRecover(0.4);
        break;
    }
  }

  _startM2DashSegment(player) {
    this.facing = player.getCenterX() >= this.getCenterX() ? 1 : -1;
    this.subStep = 1;
    this.stateTimer = 0.777;
    this.vx = this.facing * 690;
    this.m2SpikeTimer = 0.095;
    this.audio.play('slash');
  }

  _spawnM2Spike(cx) {
    const rune = new PIXI.Sprite(this.textures.vfx_rune_circle);
    rune.anchor.set(0.5);
    rune.position.set(cx, BOSS_CFG.floorY - 4);
    rune.tint = 0xd888ff;
    rune.blendMode = PIXI.BLEND_MODES.ADD;

    const glow = new PIXI.Sprite(this.textures.vfx_glow);
    glow.anchor.set(0.5, 1);
    glow.position.set(cx, BOSS_CFG.floorY + 12);
    glow.tint = 0xd888ff;
    glow.alpha = 0.65;
    glow.blendMode = PIXI.BLEND_MODES.ADD;
    glow.visible = false;

    const bolt = new PIXI.Sprite(this.frames.fx_dark_bolt[0]);
    bolt.anchor.set(0.5, 1);
    bolt.position.set(cx, BOSS_CFG.floorY + 6);
    bolt.blendMode = PIXI.BLEND_MODES.ADD;
    bolt.visible = false;

    this.hazardSpriteLayer.addChild(rune, glow, bolt);
    this.m2Spikes.push({
      x: cx,
      w: 32,
      h: 124,
      age: 0,
      warn: 0.24,
      active: 0.5,
      rune,
      glow,
      bolt,
    });
  }

  _spawnM8Pillar(cx) {
    const rune = new PIXI.Sprite(this.textures.vfx_rune_circle);
    rune.anchor.set(0.5);
    rune.position.set(cx, BOSS_CFG.floorY - 4);
    rune.tint = 0xd888ff;
    rune.blendMode = PIXI.BLEND_MODES.ADD;

    const glow = new PIXI.Sprite(this.textures.vfx_glow);
    glow.anchor.set(0.5, 1);
    glow.position.set(cx, BOSS_CFG.floorY + 20);
    glow.tint = 0xd888ff;
    glow.alpha = 0.65;
    glow.blendMode = PIXI.BLEND_MODES.ADD;
    glow.visible = false;

    const bolt = new PIXI.Sprite(this.frames.fx_dark_bolt[0]);
    bolt.anchor.set(0.5, 1);
    bolt.position.set(cx, BOSS_CFG.floorY + 6);
    bolt.blendMode = PIXI.BLEND_MODES.ADD;
    bolt.visible = false;

    this.hazardSpriteLayer.addChild(rune, glow, bolt);
    this.m8Pillars.push({
      x: cx,
      w: 40,
      h: 270,
      age: 0,
      warn: 0.75,
      active: 0.5,
      erupted: false,
      rune,
      glow,
      bolt,
    });
  }

  _spawnM9Core(sx, sy, chargeDur, aimX, aimY) {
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
      aimX,
      aimY,
      age: 0,
      chargeDur,
      holder,
      glow,
      rune,
      fb,
    });
  }

  _spawnM10Puddle(gx) {
    const px = clamp(gx, BOSS_CFG.leftWall + 24, BOSS_CFG.rightWall - 24);
    const holder = new PIXI.Container();

    const glow = new PIXI.Sprite(this.textures.vfx_glow);
    glow.anchor.set(0.5);
    glow.position.set(px, BOSS_CFG.floorY - 6);
    glow.width = 148;
    glow.height = 46;
    glow.tint = 0x7030ff;
    glow.blendMode = PIXI.BLEND_MODES.ADD;

    const fire = new PIXI.Sprite(this.frames.fx_hell_fire[0]);
    fire.anchor.set(0.5, 1);
    fire.position.set(px, BOSS_CFG.floorY + 2);
    fire.scale.set(0.65, 0.52);
    fire.alpha = 0.85;
    fire.tint = 0x9b54ff;
    fire.blendMode = PIXI.BLEND_MODES.ADD;

    const scythe = new PIXI.Sprite(this.frames.fx_slash[0]);
    scythe.anchor.set(0.5);
    scythe.position.set(px, 2450);
    scythe.scale.set(1.7);
    scythe.tint = 0xc878ff;
    scythe.blendMode = PIXI.BLEND_MODES.ADD;
    scythe.visible = false;

    holder.addChild(glow, fire, scythe);
    this.hazardSpriteLayer.addChild(holder);

    this.m10Puddles.push({
      x: px,
      age: 0,
      warn: 0.45,
      active: 0.8,
      holder,
      fire,
      scythe,
    });
  }

  // 更新全部场地危险物（FX-15 ~ FX-22, FX-25）
  _updateHazards(dt, gameTime, player, world, onPlayerHit) {
    const g = this.hazardGfx;
    const ga = this.hazardAddGfx;
    g.clear();
    ga.clear();

    const fy = BOSS_CFG.floorY;

    // 0. M1 破土预警柱（FX-15）
    if (this.m1WarnActive) {
      const a = 0.6 + 0.4 * Math.sin(30 * gameTime);
      g.beginFill(0x1a0828, a);
      g.drawRect(this.m1WarnX - 4, fy - 60, 8, 60);
      g.endFill();
      ga.beginFill(0xc878ff, a);
      const dy = fy - 60;
      ga.drawPolygon([this.m1WarnX, dy - 9, this.m1WarnX + 9, dy, this.m1WarnX, dy + 9, this.m1WarnX - 9, dy]);
      ga.endFill();
    }

    // 0b. M4 瞄准线 & M12 下砸预警线（FX-16）
    if (this.m4AimActive) {
      const a = 0.5 + 0.5 * Math.sin(20 * gameTime);
      const cx = this.getCenterX();
      const cy = this.getCenterY();
      const sin = Math.max(0.1, Math.sin(this.m4Angle));
      const cos = Math.cos(this.m4Angle);
      const dist = (fy - cy) / sin;
      const ex = clamp(cx + cos * dist, BOSS_CFG.leftWall, BOSS_CFG.rightWall);
      ga.lineStyle(2, 0xffffff, a);
      ga.moveTo(cx, cy);
      ga.lineTo(ex, fy);
      ga.lineStyle(0);
    }
    if (this.m12DropWarnActive) {
      const a = 0.5 + 0.5 * Math.sin(20 * gameTime);
      const cx = this.getCenterX();
      ga.lineStyle(2, 0xffffff, a);
      ga.moveTo(cx, this.y + this.h);
      ga.lineTo(cx, fy);
      ga.lineStyle(0);
    }

    // 1. M2 尖刺 & M8 地刺柱（FX-19）
    const updateSpikeList = (list, isM8) => {
      const boltFrames = this.frames.fx_dark_bolt;
      for (let i = list.length - 1; i >= 0; i--) {
        const sp = list[i];
        sp.age += dt;
        if (sp.age >= sp.warn + sp.active) {
          for (const ch of [sp.rune, sp.glow, sp.bolt]) {
            if (ch.parent) ch.parent.removeChild(ch);
            ch.destroy();
          }
          list.splice(i, 1);
          continue;
        }
        if (sp.age < sp.warn) {
          const k = sp.age / sp.warn;
          const rw = sp.w * (2.0 + 1.2 * k);
          sp.rune.visible = true;
          sp.rune.width = rw;
          sp.rune.height = rw * 0.3;
          sp.rune.alpha = clamp(0.35 + 0.55 * k + 0.1 * Math.sin(30 * gameTime), 0, 1);
          sp.rune.rotation += (2 + 6 * k) * dt;
          if (Math.random() < 0.35) {
            this.vfx.spawnParticle(sp.x + randRange(-sp.w * 0.8, sp.w * 0.8), fy - 4, {
              vx: randRange(-15, 15),
              vy: -randRange(30, 90),
              gravity: -60,
              color: 0xd888ff,
              minLife: 0.25,
              maxLife: 0.45,
            });
          }
        } else {
          if (isM8 && !sp.erupted) {
            sp.erupted = true;
            this.audio.play('boss_void');
          }
          const k = (sp.age - sp.warn) / sp.active;
          sp.rune.visible = false;
          sp.glow.visible = true;
          sp.glow.width = sp.w * 3.2;
          sp.glow.height = sp.h * 1.5;
          sp.bolt.visible = true;
          const fi = Math.min(boltFrames.length - 1, Math.floor(k * boltFrames.length));
          sp.bolt.texture = boltFrames[fi];
          sp.bolt.width = sp.w;
          sp.bolt.height = sp.h;
          if (rectOverlap({ x: sp.x - sp.w * 0.5, y: fy - sp.h, w: sp.w, h: sp.h }, player)) {
            onPlayerHit(1, sp.x, fy - sp.h * 0.5);
          }
        }
      }
    };
    updateSpikeList(this.m2Spikes, false);
    updateSpikeList(this.m8Pillars, true);

    // 2. M9 星核（FX-25）与抛物线飞镖（M9-3）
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
      core.fb.texture = fbFrames[Math.floor(core.age * 16) % fbFrames.length];
      core.fb.scale.set(1.4 + 0.85 * p);

      if (Math.random() < 0.4) {
        this.vfx.spawnInhale(core.x, core.y, 54, 1, 0xffd27a, 0.3);
      }

      if (core.age >= core.chargeDur) {
        // M9-3 抛物线飞镖：gravity=900，0.8s 到达 M9-1 结束时的 P0
        const vx = (core.aimX - core.x) / 0.8;
        const vy = (core.aimY - core.y) / 0.8 - 360;
        this.audio.play('shoot');
        this.vfx.spawnFlash(core.x, core.y, 0xffcf56, 90);
        this.projectiles.spawn({
          kind: 'boss_m9',
          styleKey: 'm9_dart',
          x: core.x,
          y: core.y,
          vx,
          vy,
          radius: 9,
          gravity: 900,
          damage: 1,
          parryable: true,
          maxLife: 3.2,
        });
        if (core.holder.parent) core.holder.parent.removeChild(core.holder);
        core.holder.destroy({ children: true });
        this.m9Cores.splice(i, 1);
      }
    }

    // 3. M10 黑滩与旋转镰爪（M10-4, FX-20）
    const hfFrames = this.frames.fx_hell_fire;
    const slFrames = this.frames.fx_slash;
    for (let i = this.m10Puddles.length - 1; i >= 0; i--) {
      const pd = this.m10Puddles[i];
      pd.age += dt;
      if (pd.age >= pd.warn + pd.active) {
        if (pd.holder.parent) pd.holder.parent.removeChild(pd.holder);
        pd.holder.destroy({ children: true });
        this.m10Puddles.splice(i, 1);
        continue;
      }
      pd.fire.texture = hfFrames[Math.floor(pd.age * 18) % hfFrames.length];
      if (pd.age >= pd.warn) {
        pd.scythe.visible = true;
        pd.scythe.rotation += 12 * dt;
        pd.scythe.texture = slFrames[Math.floor((pd.age - pd.warn) * 24) % slFrames.length];
        if (circleRectOverlap(pd.x, 2450, 44, player)) {
          onPlayerHit(1, pd.x, 2450);
        }
      }
    }

    // 4. M11 虚空巨浪（M11-4, FX-21）
    for (let i = this.m11Waves.length - 1; i >= 0; i--) {
      const wv = this.m11Waves[i];
      wv.age += dt;
      wv.x += wv.dir * wv.speed * dt;
      if ((wv.dir > 0 && wv.x >= BOSS_CFG.rightWall) || (wv.dir < 0 && wv.x <= BOSS_CFG.leftWall)) {
        if (wv.spr.parent) wv.spr.parent.removeChild(wv.spr);
        wv.spr.destroy();
        this.m11Waves.splice(i, 1);
        continue;
      }
      const h = clamp(70 + 119 * (1 - Math.abs(wv.x - BOSS_CFG.midX) / 620), 70, 189);
      wv.spr.position.set(wv.x, fy);
      wv.spr.texture = hfFrames[Math.floor(wv.age * 18) % hfFrames.length];
      wv.spr.width = wv.w;
      wv.spr.height = h;
      if (rectOverlap({ x: wv.x - wv.w * 0.5, y: fy - h, w: wv.w, h }, player)) {
        onPlayerHit(2, wv.x, fy - h * 0.5);
      }
    }

    // 5. M5 / M6 虚空火焰（FX-17）
    for (let i = this.flameStrips.length - 1; i >= 0; i--) {
      const fs = this.flameStrips[i];
      fs.age += dt;
      if (fs.age >= fs.activeDur + fs.fadeDur) {
        for (const sp of fs.sprites) {
          if (sp.parent) sp.parent.removeChild(sp);
          sp.destroy();
        }
        this.flameStrips.splice(i, 1);
        continue;
      }
      const alpha = fs.age > fs.activeDur ? 1 - (fs.age - fs.activeDur) / fs.fadeDur : 1;
      const tex = hfFrames[Math.floor(fs.age * 18) % hfFrames.length];
      for (const sp of fs.sprites) {
        sp.texture = tex;
        sp.alpha = alpha;
      }
    }

    // 6. M12 圆阵斩领域（FX-22）
    for (const cr of this.m12Circles) {
      if (cr.done) continue;
      if (cr.active) {
        ga.beginFill(0xffffff, 0.18);
        ga.drawCircle(cr.x, cr.y, cr.radius);
        ga.endFill();
      } else {
        ga.lineStyle(2, 0xffffff, 0.7);
        ga.drawCircle(cr.x, cr.y, cr.radius);
        const crossA = 0.5 + 0.5 * Math.sin(20 * gameTime);
        ga.lineStyle(2, 0xffffff, crossA);
        const d = cr.radius * Math.SQRT1_2;
        ga.moveTo(cr.x - d, cr.y - d);
        ga.lineTo(cr.x + d, cr.y + d);
        ga.moveTo(cr.x - d, cr.y + d);
        ga.lineTo(cr.x + d, cr.y - d);
        ga.lineStyle(0);
      }
    }

    // 7. M12 地面地刺波（M12-5）
    if (this.m12SpikeRow) {
      const sr = this.m12SpikeRow;
      if (sr.delay > 0) {
        sr.delay -= dt;
      } else {
        sr.age += dt;
        if (sr.age >= sr.duration) {
          this.m12SpikeRow = null;
        } else {
          const rise = clamp(sr.age / 0.1, 0, 1);
          const sh = 62 * rise;
          for (let sx = sr.x1 + 12; sx <= sr.x2 - 12; sx += 24) {
            g.beginFill(0x1a0828, 0.95);
            g.drawPolygon([sx - 11, fy, sx, fy - sh, sx + 11, fy]);
            g.endFill();
            ga.lineStyle(1.5, 0x9b54ff, 0.9);
            ga.moveTo(sx - 11, fy);
            ga.lineTo(sx, fy - sh);
            ga.lineTo(sx + 11, fy);
            ga.lineStyle(0);
          }
          if (rectOverlap({ x: sr.x1, y: fy - 62, w: sr.x2 - sr.x1, h: 62 }, player)) {
            onPlayerHit(2, (sr.x1 + sr.x2) * 0.5, fy - 31);
          }
        }
      }
    }
  }

  // PH-07 4.6s 终结演出时间轴
  _updateDeathSequence(dt, gameTime, world, callbacks) {
    this.outroTime += dt;
    const t = this.outroTime;

    // 0 ~ 1.4s 物理落回地面并减速
    if (!this.isOnGround()) {
      this.vy = Math.min(820, this.vy + GRAVITY * dt);
      this.x = clamp(this.x + this.vx * dt, BOSS_CFG.minX, BOSS_CFG.maxX);
      this.y = Math.min(BOSS_CFG.floorY - this.h, this.y + this.vy * dt);
      if (this.y >= BOSS_CFG.floorY - this.h) this.vy = 0;
    } else {
      this.x = clamp(this.x + this.vx * dt, BOSS_CFG.minX, BOSS_CFG.maxX);
      this.vx = decay(this.vx, 0.82, dt);
    }

    if (t < 1.4) {
      // 0 - 1.4s：倒下、抖动、每 0.25s 爆点
      this.outroBurstTimer -= dt;
      if (this.outroBurstTimer <= 0) {
        this.outroBurstTimer = 0.25;
        const p = t / 1.4;
        this.audio.play('boss_burst', p);
        const bx = this.getCenterX() + randRange(-36, 36);
        const by = this.getCenterY() + randRange(-40, 26);
        this.vfx.spawnFlash(bx, by, 0xffb84a, 95);
        this.vfx.spawnSparks(bx, by, 8, 0xffe49c);
        world.triggerShake(5, 0.14);
      }
    } else if (t < 3.0) {
      // 1.4 - 3.0s：过载、抖动加剧、每 0.13s 爆点、1.92s & 2.52s 落雷
      this.outroBurstTimer -= dt;
      if (this.outroBurstTimer <= 0) {
        this.outroBurstTimer = 0.13;
        const p = clamp((t - 1.4) / 1.6, 0, 1);
        this.audio.play('boss_burst', p);
        const bx = this.getCenterX() + randRange(-44, 44);
        const by = this.getCenterY() + randRange(-46, 30);
        this.vfx.spawnFlash(bx, by, Math.random() < 0.5 ? 0xffb84a : 0xc860ff, 115 + 35 * p);
        this.vfx.spawnSparks(bx, by, 10, 0xffe49c);
        world.triggerShake(7 + 3 * p, 0.14);
      }
      if (t >= 1.92 && !this.outroBolt192) {
        this.outroBolt192 = true;
        this.vfx.playAnim('fx_lightning', this.getCenterX() - 42, BOSS_CFG.floorY, { scale: 2.9, duration: 0.52 });
        world.triggerShake(9, 0.2);
      }
      if (t >= 2.52 && !this.outroBolt252) {
        this.outroBolt252 = true;
        this.vfx.playAnim('fx_lightning', this.getCenterX() + 42, BOSS_CFG.floorY, { scale: 2.9, duration: 0.52 });
        world.triggerShake(9, 0.2);
      }
    } else if (t < 3.65) {
      // 3.0s：核心崩解
      if (!this.outroCoreBroken) {
        this.outroCoreBroken = true;
        world.bossGateClosed = false;
        this.audio.play('boss_core_break');
        world.triggerShake(20, 0.95);
        this.vfx.triggerFlash(0xfff5e0, 0.55, 0.85);
        const uv = world.worldToScreenUV(this.getCenterX(), this.getCenterY());
        this.vfx.triggerShockwave(uv.u, uv.v, 1.6, 1.4);
        this.vfx.spawnRays(this.getCenterX(), this.getCenterY(), 580, 0xffe8a0, 1.2);
        this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 360, 0xffcf56, 0.65);
        this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 240, 0xc860ff, 0.5);
        this.vfx.playAnim('fx_lightning', this.getCenterX(), BOSS_CFG.floorY, { scale: 3.1, duration: 0.52 });
        this.vfx.playAnim('fx_fire_bomb', this.getCenterX() - 32, this.getCenterY(), { scale: 2.4 });
        this.vfx.playAnim('fx_fire_bomb', this.getCenterX() + 32, this.getCenterY() - 18, { scale: 2.4 });
        this.vfx.spawnSparks(this.getCenterX(), this.getCenterY(), 36, 0xffe49c);
      }
      if (t >= 3.08 && !this.outroBannerShown) {
        this.outroBannerShown = true;
        callbacks.onBossVanquishedBanner();
      }
      if (t >= 3.28 && !this.outroFanfarePlayed) {
        this.outroFanfarePlayed = true;
        this.audio.play('victory_fanfare');
      }
    } else if (t < 4.6) {
      // 3.65 - 4.6s：Boss 不可见
      this._setVisibility(false, false, false);
    } else {
      // 4.6s：胜利界面（PH-08）
      this.defeated = true;
      this.active = false;
      this.barVisible = false;
      this.state = 'dormant';
      this.outroTime = -1;
      this.root.visible = false;
      this.auraGlow.visible = false;
      callbacks.onBossVictoryComplete();
    }
  }

  _resolveAnimKey() {
    if (this.state === 'dying') {
      if (this.outroTime < 1.4) return 'down';
      if (this.outroTime < 3.0) return 'overload';
      return 'shatter';
    }
    if (this.state === 'intro_rise') return 'sink';
    if (this.state === 'intro_roar') return 'roar';
    if (this.state === 'stagger') return 'stagger';
    if (this.state === 'recover' || this.state === 'dormant') return 'idle';
    if (this.state === 'p2p3_trans') return 'sink';

    if (this.state === 'move') {
      switch (this.currentMove) {
        case 'M1':
          if (this.subStep === 0) return 'sink';
          if (this.subStep === 3) return 'air';
          return 'idle';
        case 'M2':
          if (this.subStep === 0 || this.subStep === 2) return 'charge';
          if (this.subStep === 1) return 'dash';
          return 'slash';
        case 'M3':
          return this.subStep === 0 ? 'crouch' : 'air';
        case 'M4':
          return this.subStep <= 1 ? 'air' : 'dive';
        case 'M5':
          return this.subStep === 0 ? 'breath_charge' : 'breath';
        case 'M6':
          if (this.subStep === 0) return 'breath_charge';
          if (this.subStep === 1) return 'breath';
          return 'air';
        case 'M7':
          if (this.subStep === 0) return 'parry';
          if (this.subStep === 1) return 'slash';
          if (this.subStep === 3) return 'dive';
          return 'air';
        case 'M8':
        case 'M9':
          return 'cast';
        case 'M10':
          return this.subStep === 1 ? 'cast' : 'air';
        case 'M11':
          return 'sink';
        case 'M12':
          if (this.subStep === 0) return 'crouch';
          if (this.subStep === 1) return 'slash';
          if (this.subStep === 2) return 'air';
          return 'dive';
        case 'M13':
          return 'roar';
        case 'M14':
          return this.subStep === 0 ? 'charge' : 'slash';
        default:
          return 'idle';
      }
    }
    return 'idle';
  }

  _syncVisual(dt, gameTime) {
    this.root.visible = this.visible;

    // 位置与终结抖动
    let jitterX = 0;
    let jitterY = 0;
    if (this.state === 'dying') {
      if (this.outroTime < 1.4) {
        jitterX = randRange(-4, 4);
        jitterY = randRange(-2, 2);
      } else if (this.outroTime < 3.0) {
        jitterX = randRange(-7, 7);
        jitterY = randRange(-4, 4);
      }
    }
    this.root.position.set(this.getCenterX() + jitterX, this.y + this.h + jitterY);

    // 阴影（PH-07 3.325s 隐藏阴影）
    this.shadow.visible = this.visible && this.isOnGround() && !(this.state === 'dying' && this.outroTime >= 3.325);

    // 阶段光环（FX-13）与余烬
    let targetAuraAlpha = 0;
    let auraColor = BOSS_CFG.auraColors[this.phase] || 0x52dcff;
    if (this.state === 'dying') {
      if (this.outroTime < 1.4) {
        targetAuraAlpha = 0.36;
      } else if (this.outroTime < 3.0) {
        targetAuraAlpha = 0.55;
        auraColor = Math.floor(gameTime * 14) % 2 === 0 ? 0xffcf56 : 0xc860ff;
      } else if (this.outroTime < 3.65) {
        targetAuraAlpha = 0.55 * (1 - (this.outroTime - 3.0) / 0.65);
      } else {
        targetAuraAlpha = 0;
      }
    } else if (this.active && this.visible) {
      targetAuraAlpha = 0.36 + 0.08 * Math.sin(4 * gameTime);
    }

    this.auraAlpha += (targetAuraAlpha - this.auraAlpha) * Math.min(1, 6 * dt);
    this.auraGlow.visible = this.auraAlpha > 0.01;
    if (this.auraGlow.visible) {
      this.auraGlow.position.set(this.getCenterX(), this.getCenterY() - 28);
      this.auraGlow.tint = auraColor;
      this.auraGlow.alpha = this.auraAlpha;
    }

    // FX-13 战斗余烬
    if (this.active && this.visible && this.state !== 'dying' && this.state !== 'intro_rise') {
      this.emberTimer -= dt;
      if (this.emberTimer <= 0) {
        this.emberTimer = this.phase === 3 ? 0.05 : (this.phase === 2 ? 0.10 : 0.18);
        this.vfx.spawnParticle(this.getCenterX() + randRange(-40, 40), this.y + this.h, {
          vx: randRange(-18, 18),
          vy: -randRange(55, 210),
          gravity: -55,
          color: auraColor,
        });
      }
    }

    // FX-18 架招符印
    if (this.parryRune.visible) {
      const px = this.getCenterX();
      const py = this.getCenterY() - 18;
      this.parryGlow.position.set(px, py);
      this.parryRune.position.set(px, py);
      this.parryRune.rotation += 5.2 * dt;
      this.parryRune.alpha = 0.75 + 0.25 * Math.sin(16 * gameTime);
    }

    // FX-14 跪地光环
    this.staggerRing.visible = this.state === 'stagger' && this.visible;
    if (this.staggerRing.visible) {
      this.staggerRing.position.set(this.getCenterX(), this.y - 16);
      this.staggerRing.alpha = 0.7 + 0.3 * Math.sin(8 * gameTime);
    }

    // M12-1 白色强光
    if (this.m12ChargeGlow.visible) {
      this.m12ChargeGlow.position.set(this.getCenterX(), this.getCenterY());
    }

    // 精灵动画（AS-05, AS-07）
    const nextKey = this._resolveAnimKey();
    if (nextKey !== this.animKey) {
      const prevSpec = BOSS_ANIMS[this.animKey] || BOSS_ANIMS.idle;
      this.fadeSpr.texture = this.mainSpr.texture;
      this.fadeSpr.anchor.set(this.mainSpr.anchor.x, this.mainSpr.anchor.y);
      this.fadeSpr.position.set(this.mainSpr.position.x, this.mainSpr.position.y);
      this.fadeSpr.scale.set(this.mainSpr.scale.x, this.mainSpr.scale.y);
      this.fadeSpr.rotation = this.mainSpr.rotation;
      this.fadeSpr.tint = this.mainSpr.tint;
      this.fadeDuration = (BOSS_ANIMS[nextKey] || prevSpec).fade || 0.06;
      this.fadeTimer = this.fadeDuration;
      this.fadeSpr.visible = this.visible;
      this.animKey = nextKey;
      this.animTime = 0;
    }

    const spec = BOSS_ANIMS[this.animKey] || BOSS_ANIMS.idle;
    this.animTime += dt;
    const rawIdx = Math.floor(this.animTime * spec.fps);
    const framePos = spec.loop
      ? rawIdx % spec.frames.length
      : Math.min(spec.frames.length - 1, rawIdx);
    const frameIdx = spec.frames[framePos];
    const sheetArr = this.frames[spec.sheet];
    if (sheetArr && sheetArr[frameIdx]) {
      this.mainSpr.texture = sheetArr[frameIdx];
    }

    const anc = BOSS_CFG.anchors[spec.sheet] || BOSS_CFG.anchors.boss_idle;
    this.mainSpr.anchor.set(anc.x, anc.y);

    // 原图朝左（AS-05），facing = +1 朝右需翻转 scale.x
    const flipSign = -this.facing;
    const sx = (spec.sx || 1) * BOSS_CFG.baseScale;
    const sy = (spec.sy || 1) * BOSS_CFG.baseScale;
    this.mainSpr.scale.set(flipSign * sx, sy);

    const bob = spec.bobAmp ? Math.sin(gameTime * spec.bobFreq) * spec.bobAmp : 0;
    this.mainSpr.position.set(0, (spec.offsetY || 0) + this.sinkOffsetY + bob);

    // 倾角 / M6 旋转
    if (this.customRot !== 0) {
      this.mainSpr.rotation = this.customRot;
    } else {
      this.mainSpr.rotation = (spec.lean || 0) * this.facing;
    }

    // 染色（AS-07：受击 #FFB8C4 0.12s，否则 P3 #FFE8C8，其余不染色）
    if (this.hurtTintTimer > 0) {
      this.mainSpr.tint = 0xffb8c4;
    } else if (this.phase === 3) {
      this.mainSpr.tint = 0xffe8c8;
    } else {
      this.mainSpr.tint = 0xffffff;
    }

    // 透明度
    let alpha = 1;
    if (this.spriteAlphaOverride >= 0) {
      alpha = this.spriteAlphaOverride;
    } else if (this.state === 'dying' && this.outroTime >= 3.0) {
      alpha = clamp(1 - (this.outroTime - 3.0) / 0.65, 0, 1);
    }
    this.mainSpr.alpha = alpha;

    if (this.fadeTimer > 0) {
      this.fadeTimer = Math.max(0, this.fadeTimer - dt);
      const fk = this.fadeTimer / this.fadeDuration;
      this.fadeSpr.alpha = fk * alpha;
      if (this.fadeTimer <= 0) this.fadeSpr.visible = false;
    }
  }
}
