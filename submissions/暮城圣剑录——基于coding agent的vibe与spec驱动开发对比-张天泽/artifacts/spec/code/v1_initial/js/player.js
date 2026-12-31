// 玩家移动、战斗、丝线回血、受击、无敌模式与精灵动画（PL-01 ~ PL-33, AS-05, AS-06, FX-01 ~ FX-06, FX-10）
import { PLAYER_CFG, GRAVITY, MAX_FALL_SPEED, HITSTOP } from './constants.js';
import { clamp, rectOverlap, randRange } from './physics.js';

const PLAYER_ANIMS = {
  idle: { sheet: 'hero_idle', frames: [0, 1, 2, 3], fps: 6, loop: true, anchor: [0.5, 228 / 240], fade: 0.06 },
  run: { sheet: 'hero_run', frames: [0, 1, 2, 3, 4, 5, 6, 7], fps: 12, loop: true, anchor: [0.5, 228 / 240], fade: 0.06 },
  jump: { sheet: 'hero_jump', frames: [0, 1, 2], fps: 12, loop: false, anchor: [0.5, 236 / 256], fade: 0.06 },
  double_jump: { sheet: 'hero_jump', frames: [1, 2, 3], fps: 14, loop: false, anchor: [0.5, 236 / 256], sx: 0.94, sy: 1.07, fade: 0.06 },
  fall: { sheet: 'hero_jump', frames: [3, 4], fps: 8, loop: true, anchor: [0.5, 236 / 256], fade: 0.06 },
  glide: { sheet: 'hero_jump', frames: [2, 4], fps: 6, loop: true, anchor: [0.5, 236 / 256], sx: 1.08, sy: 0.94, lean: 0.08, bobAmp: 2.5, bobFreq: 9, fade: 0.06 },
  wall: { sheet: 'hero_climb', frames: [0, 1], fps: 5, loop: true, anchor: [0.5, 236 / 256], offsetX: -3, fade: 0.06 },
  dash: { sheet: 'hero_run', frames: [1, 2, 5, 6], fps: 16, loop: true, anchor: [0.5, 228 / 240], sx: 1.16, sy: 0.90, lean: 0.14, fade: 0.04 },
  attack: { sheet: 'hero_attack', frames: [0, 1, 1, 2, 3, 4], fps: 26, loop: false, anchor: [160 / 384, 228 / 240], fade: 0.02 },
  attack_up: { sheet: 'hero_jump_attack', frames: [0, 1, 2, 2], fps: 22, loop: false, anchor: [160 / 352, 236 / 256], lean: -0.14, fade: 0.02 },
  attack_down: { sheet: 'hero_jump_attack', frames: [1, 2, 2, 0], fps: 22, loop: false, anchor: [160 / 352, 236 / 256], lean: 0.22, fade: 0.02 },
  sit: { sheet: 'hero_crouch', frames: [0, 1], fps: 4, loop: false, anchor: [0.5, 228 / 240], offsetY: -3, fade: 0.06 },
  heal: { sheet: 'hero_crouch', frames: [0, 1], fps: 5, loop: true, anchor: [0.5, 228 / 240], bobAmp: 1.5, bobFreq: 10, fade: 0.06 },
  hurt: { sheet: 'hero_hurt', frames: [0, 1], fps: 10, loop: false, anchor: [0.5, 228 / 240], lean: -0.10, fade: 0.03 },
};

export class Player {
  constructor(textures, frames, layer, vfx, audio) {
    this.textures = textures;
    this.frames = frames;
    this.vfx = vfx;
    this.audio = audio;

    this.w = PLAYER_CFG.w;
    this.h = PLAYER_CFG.h;
    this.x = 160;
    this.y = 1405;
    this.vx = 0;
    this.vy = 0;
    this.facing = 1;

    // 显示层（AS-05）
    this.root = new PIXI.Container();
    this.shadow = new PIXI.Graphics();
    this.shadow.beginFill(0x090512, 0.38).drawEllipse(0, 1, 19, 5).endFill();

    this.fadeSpr = new PIXI.Sprite(frames.hero_idle[0]);
    this.fadeSpr.visible = false;
    this.mainSpr = new PIXI.Sprite(frames.hero_idle[0]);

    // 回血特效层 FX-03
    this.healGlow = new PIXI.Sprite(textures.vfx_glow);
    this.healGlow.anchor.set(0.5);
    this.healGlow.blendMode = PIXI.BLEND_MODES.ADD;
    this.healGlow.tint = 0xfff0be;
    this.healGlow.visible = false;

    this.healRune = new PIXI.Sprite(textures.vfx_rune_circle);
    this.healRune.anchor.set(0.5);
    this.healRune.blendMode = PIXI.BLEND_MODES.ADD;
    this.healRune.tint = 0xffd77a;
    this.healRune.visible = false;

    this.healArc = new PIXI.Graphics();

    // 无敌模式光环 FX-06
    this.godGlow = new PIXI.Sprite(textures.vfx_glow);
    this.godGlow.anchor.set(0.5);
    this.godGlow.blendMode = PIXI.BLEND_MODES.ADD;
    this.godGlow.tint = 0xffe070;
    this.godGlow.visible = false;

    this.godRune = new PIXI.Sprite(textures.vfx_rune_circle);
    this.godRune.anchor.set(0.5);
    this.godRune.blendMode = PIXI.BLEND_MODES.ADD;
    this.godRune.tint = 0xffe27a;
    this.godRune.visible = false;

    this.godOrbs = new PIXI.Graphics();

    // 磁吸石圆环 FX-10
    this.magnetRing = new PIXI.Graphics();
    this.magnetRing.blendMode = PIXI.BLEND_MODES.ADD;

    this.root.addChild(
      this.shadow,
      this.magnetRing,
      this.godGlow,
      this.godRune,
      this.godOrbs,
      this.healGlow,
      this.healRune,
      this.healArc,
      this.fadeSpr,
      this.mainSpr
    );
    layer.addChild(this.root);

    this.animKey = 'idle';
    this.animTime = 0;
    this.fadeTimer = 0;
    this.fadeDuration = 0.06;

    this.resetNewGame({ x: 160, y: 1405 });
  }

  getCenterX() {
    return this.x + this.w * 0.5;
  }

  getCenterY() {
    return this.y + this.h * 0.5;
  }

  resetNewGame(startPos) {
    this.x = startPos.x;
    this.y = startPos.y;
    this.vx = 0;
    this.vy = 0;
    this.facing = 1;
    this.maxHp = PLAYER_CFG.baseMaxHp;
    this.hp = this.maxHp;
    this.maxSilk = PLAYER_CFG.baseMaxSilk;
    this.silk = PLAYER_CFG.startSilk;
    this.godMode = false;
    this._resetTransient(PLAYER_CFG.respawnInvuln);
  }

  resetOnRevive(respawnPos) {
    this.x = respawnPos.x;
    this.y = respawnPos.y;
    this.vx = 0;
    this.vy = 0;
    this.facing = 1;
    this.hp = this.maxHp;
    this.silk = Math.max(this.silk, PLAYER_CFG.startSilk);
    this._resetTransient(PLAYER_CFG.respawnInvuln);
  }

  _resetTransient(invuln) {
    this.grounded = false;
    this.standingPlatform = null;
    this.coyoteTimer = 0;
    this.jumpBufferTimer = 0;
    this.canDoubleJump = true;
    this.doubleJumpAnimTimer = 0;
    this.canAirDash = true;
    this.dashCooldown = 0;
    this.dashTimer = 0;
    this.dashDir = 1;
    this.dashGhostTimer = 0;
    this.gliding = false;
    this.glidePartTimer = 0;
    this.wallSlideDir = 0; // -1 左墙, +1 右墙
    this.wallCoyoteTimer = 0;
    this.lastWallDir = 0;
    this.wallRegrabTimer = 0;
    this.landSquashTimer = 0;

    this.attackCooldown = 0;
    this.attackActiveTimer = 0;
    this.attackLockTimer = 0;
    this.attackDir = 'side'; // 'side', 'up', 'down'
    this.attackFacing = 1;
    this.attackHitTargets = new Set();
    this.pogoUsedThisSwing = false;

    this.healing = false;
    this.healTimer = 0;
    this.healPartTimer = 0;

    this.sitting = false;
    this.sittingBench = null;

    this.invulnTimer = invuln;
    this.hurtTintTimer = 0;
    this.hurtAnimTimer = 0;
    this.godBlockTimer = 0;

    this.animKey = 'idle';
    this.animTime = 0;
    this.fadeTimer = 0;
    this.fadeSpr.visible = false;
  }

  canHealNow() {
    return this.silk >= PLAYER_CFG.healCost && this.hp < this.maxHp && this.dashTimer <= 0;
  }

  getDamage(economy) {
    return economy.isEquipped('damage_scroll') ? PLAYER_CFG.boostDamage : PLAYER_CFG.baseDamage;
  }

  // PL-16 攻击判定框
  getAttackHitbox() {
    if (this.attackActiveTimer <= 0) return null;
    const cx = this.getCenterX();
    const cy = this.getCenterY();
    if (this.attackDir === 'up') {
      return { x: cx - 32, y: this.y - 72, w: 64, h: 78 };
    }
    if (this.attackDir === 'down') {
      if (this.attackFacing > 0) return { x: cx + 8, y: this.y + this.h - 6, w: 64, h: 76 };
      return { x: cx - 72, y: this.y + this.h - 6, w: 64, h: 76 };
    }
    if (this.attackFacing > 0) return { x: this.x + this.w - 4, y: cy - 28, w: 88, h: 56 };
    return { x: this.x - 84, y: cy - 28, w: 88, h: 56 };
  }

  // PL-18 下劈弹起
  triggerPogoBounce() {
    if (this.attackDir !== 'down' || this.pogoUsedThisSwing) return false;
    this.pogoUsedThisSwing = true;
    this.vy = -PLAYER_CFG.pogoVy;
    this.grounded = false;
    this.canDoubleJump = true;
    this.canAirDash = true;
    this.gliding = false;
    return true;
  }

  // BN-03 坐下
  sitOnBench(bench, world, showToast) {
    this.sitting = true;
    this.sittingBench = bench;
    this.x = bench.x + bench.w * 0.5 - this.w * 0.5;
    this.y = bench.y + bench.h - this.h;
    this.vx = 0;
    this.vy = 0;
    this.dashTimer = 0;
    this.gliding = false;
    this.wallSlideDir = 0;
    this.healing = false;
    this.healTimer = 0;

    this.hp = this.maxHp;
    this.silk = Math.min(this.maxSilk, Math.max(this.silk, PLAYER_CFG.benchMinSilk));
    world.currentBenchId = bench.id;
    this.audio.play('bench');
    this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 64, 0xffe27a, 0.34);
    this.vfx.spawnSparks(this.getCenterX(), this.getCenterY(), 10, 0xffe27a);
    showToast(`◆ 已坐下小憩 (${bench.name}) · 生命全满 · 按 [E]/[B] 打开背包 ◆`, 2.6);
  }

  // PL-27, PL-28, PL-33, IT-03 受伤结算
  takeDamage(amount, srcX, srcY, economy, callbacks) {
    if (amount <= 0) return false;

    // 1. 无敌模式 PL-33
    if (this.godMode) {
      if (this.godBlockTimer <= 0) {
        this.godBlockTimer = PLAYER_CFG.godBlockCooldown;
        this.audio.play('god_block');
        this.vfx.spawnSparks(this.getCenterX(), this.getCenterY(), 8, 0xffe27a);
      }
      return false;
    }

    // 2. 无敌时间
    if (this.invulnTimer > 0) return false;

    // 3. 幸运骰子 IT-03
    if (economy.isEquipped('lucky_dice') && Math.random() < 0.3) {
      this.invulnTimer = 0.65;
      this.audio.play('lucky_dice');
      this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 52, 0xffcf56, 0.28);
      callbacks.showToast('🎲 幸运骰子生效！免疫本次伤害', 1.3);
      return false;
    }

    // 4. 扣血与受击 PL-28
    this.hp = Math.max(0, this.hp - amount);
    this.audio.play('hurt');
    callbacks.triggerHitstop(HITSTOP.PLAYER_HURT);
    callbacks.triggerShake(8, 0.22);

    const awayDir = this.getCenterX() < srcX ? -1 : 1;
    this.vx = awayDir * PLAYER_CFG.hurtKnockVx;
    this.vy = -PLAYER_CFG.hurtKnockVy;
    this.grounded = false;

    this.invulnTimer = PLAYER_CFG.hurtInvuln;
    this.hurtTintTimer = PLAYER_CFG.hurtTintDuration;
    this.hurtAnimTimer = 0.15;

    // 打断冲刺、滞空、回血、坐下
    this.dashTimer = 0;
    this.gliding = false;
    this.healing = false;
    this.healTimer = 0;
    this.sitting = false;
    this.sittingBench = null;

    this.vfx.triggerChroma(1.0);
    this.vfx.spawnFlash(this.getCenterX(), this.getCenterY(), 0xff5a76, 118);
    this.vfx.spawnSparks(this.getCenterX(), this.getCenterY(), 16, 0xffd0d8);
    return true;
  }

  // PL-02 严格顺序更新
  update(dt, input, world, economy, solids, oneWays, controlsLocked, callbacks) {
    // 1. 计时器递减
    if (this.coyoteTimer > 0) this.coyoteTimer = Math.max(0, this.coyoteTimer - dt);
    if (this.jumpBufferTimer > 0) this.jumpBufferTimer = Math.max(0, this.jumpBufferTimer - dt);
    if (this.doubleJumpAnimTimer > 0) this.doubleJumpAnimTimer = Math.max(0, this.doubleJumpAnimTimer - dt);
    if (this.dashCooldown > 0) this.dashCooldown = Math.max(0, this.dashCooldown - dt);
    if (this.wallCoyoteTimer > 0) this.wallCoyoteTimer = Math.max(0, this.wallCoyoteTimer - dt);
    if (this.wallRegrabTimer > 0) this.wallRegrabTimer = Math.max(0, this.wallRegrabTimer - dt);
    if (this.landSquashTimer > 0) this.landSquashTimer = Math.max(0, this.landSquashTimer - dt);
    if (this.attackCooldown > 0) this.attackCooldown = Math.max(0, this.attackCooldown - dt);
    if (this.attackActiveTimer > 0) this.attackActiveTimer = Math.max(0, this.attackActiveTimer - dt);
    if (this.attackLockTimer > 0) this.attackLockTimer = Math.max(0, this.attackLockTimer - dt);
    if (this.invulnTimer > 0) this.invulnTimer = Math.max(0, this.invulnTimer - dt);
    if (this.hurtTintTimer > 0) this.hurtTintTimer = Math.max(0, this.hurtTintTimer - dt);
    if (this.hurtAnimTimer > 0) this.hurtAnimTimer = Math.max(0, this.hurtAnimTimer - dt);
    if (this.godBlockTimer > 0) this.godBlockTimer = Math.max(0, this.godBlockTimer - dt);

    // 无敌模式开关 A（PL-30）
    if (!controlsLocked && input.isPressed('KeyA')) {
      this.godMode = !this.godMode;
      this.audio.play(this.godMode ? 'god_on' : 'god_off');
      callbacks.showToast(
        this.godMode ? '◆ 无敌模式已开启（不掉血 · 按 A 关闭） ◆' : '◆ 无敌模式已关闭 ◆',
        2.2
      );
    }

    // 2. 坐下 / 回血状态处理
    if (this.sitting) {
      this.vx = 0;
      this.vy = 0;
      if (!controlsLocked) {
        const standKeys = ['ArrowLeft', 'ArrowRight', 'ArrowDown', 'KeyZ', 'KeyX', 'ShiftLeft'];
        if (standKeys.some((k) => input.isPressed(k))) {
          this.sitting = false;
          this.sittingBench = null;
          return { openedShop: null };
        }
      }
      return { openedShop: null };
    }

    if (this.healing) {
      this.vx = 0;
      this.vy = 0;
      this.gliding = false;
      this.wallSlideDir = 0;
      this.healTimer += dt;
      this.healPartTimer -= dt;
      if (this.healPartTimer <= 0) {
        this.healPartTimer = 0.07;
        this.vfx.spawnInhale(this.getCenterX(), this.getCenterY(), 48, 2, 0xffe28a, 0.3);
      }
      if (this.healTimer >= PLAYER_CFG.healDuration) {
        this.healing = false;
        this.healTimer = 0;
        this.silk = Math.max(0, this.silk - PLAYER_CFG.healCost);
        this.hp = Math.min(this.maxHp, this.hp + PLAYER_CFG.healAmount);
        this.audio.play('heal_done');
        this.vfx.spawnFlash(this.getCenterX(), this.getCenterY(), 0xfff2b2, 145);
        this.vfx.spawnRays(this.getCenterX(), this.getCenterY(), 220, 0xfff0be, 0.65);
        this.vfx.spawnRing(this.getCenterX(), this.getCenterY(), 74, 0xf0cf86, 0.36);
      }
      return { openedShop: null };
    }

    // 圣椅 / 商人交互（↑ 优先坐圣椅 BN-02 / SP-02）
    let consumedUpForInteract = false;
    if (!controlsLocked && this.grounded && input.isPressed('ArrowUp')) {
      const bench = world.findNearbyBench(this);
      if (bench) {
        this.sitOnBench(bench, world, callbacks.showToast);
        return { openedShop: null };
      }
      const merchant = world.findNearbyMerchant(this);
      if (merchant) {
        return { openedShop: merchant };
      }
    }

    // 3. 读取输入（回血、朝向、跳跃缓冲、冲刺、攻击）
    const leftHeld = !controlsLocked && input.isHeld('ArrowLeft');
    const rightHeld = !controlsLocked && input.isHeld('ArrowRight');
    const dirInput = leftHeld === rightHeld ? 0 : (rightHeld ? 1 : -1);

    // 回血 PL-22
    if (!controlsLocked && input.isPressed('KeyC') && this.canHealNow()) {
      this.healing = true;
      this.healTimer = 0;
      this.healPartTimer = 0;
      this.vx = 0;
      this.vy = 0;
      this.gliding = false;
      this.wallSlideDir = 0;
      this.audio.play('heal_start');
      return { openedShop: null };
    }

    // 朝向 PL-03（挥刀锁定时朝向不变 PL-15）
    if (this.dashTimer <= 0 && this.attackLockTimer <= 0 && dirInput !== 0) {
      this.facing = dirInput;
    }

    // 跳跃缓冲 PL-06
    if (!controlsLocked && input.isPressed('KeyZ')) {
      this.jumpBufferTimer = PLAYER_CFG.jumpBufferTime;
    }

    // 冲刺 PL-09
    if (
      !controlsLocked &&
      input.isPressed('ShiftLeft') &&
      this.dashTimer <= 0 &&
      this.dashCooldown <= 0 &&
      (this.grounded || this.wallSlideDir !== 0 || this.canAirDash)
    ) {
      if (!this.grounded && this.wallSlideDir === 0) {
        this.canAirDash = false;
      }
      let dDir = this.facing;
      if (this.wallSlideDir !== 0 && dirInput === 0) {
        dDir = -this.wallSlideDir;
      } else if (dirInput !== 0) {
        dDir = dirInput;
      }
      this.dashDir = dDir;
      this.facing = dDir;
      this.dashTimer = PLAYER_CFG.dashDuration;
      this.dashCooldown = PLAYER_CFG.dashCooldown;
      this.dashGhostTimer = 0;
      this.vx = dDir * PLAYER_CFG.dashSpeed;
      this.vy = 0;
      this.gliding = false;
      this.wallSlideDir = 0;
      this.invulnTimer = Math.max(this.invulnTimer, PLAYER_CFG.dashInvuln);
      this.audio.play('dash');

      // FX-01 冲刺开始特效
      const fx = this.getCenterX();
      const fy = this.y + this.h;
      for (let i = 0; i < 3; i++) {
        this.vfx.spawnParticle(fx + randRange(-8, 8), fy - randRange(2, 10), {
          color: 0xb8d4f4,
          minSpeed: 20,
          maxSpeed: 80,
          minSize: 7,
          maxSize: 12,
          gravity: -20,
          add: false,
        });
      }
      this.vfx.spawnSparks(fx, fy - 6, 6, 0x62e8ff);
      this.vfx.spawnRing(fx, fy - 12, 30, 0x62e8ff, 0.2);
    }

    // 攻击 PL-15, PL-16
    if (!controlsLocked && input.isPressed('KeyX') && this.attackCooldown <= 0) {
      this.attackCooldown = PLAYER_CFG.attackCooldown;
      this.attackActiveTimer = PLAYER_CFG.attackActive;
      this.attackLockTimer = PLAYER_CFG.attackLock;
      this.attackFacing = this.facing;
      this.attackHitTargets.clear();
      this.pogoUsedThisSwing = false;

      if (!consumedUpForInteract && input.isHeld('ArrowUp')) {
        this.attackDir = 'up';
        this.vfx.spawnSlash(this, 54, -Math.PI / 2, false, 0, -44, 0xfff0b0);
      } else if (!this.grounded && input.isHeld('ArrowDown')) {
        this.attackDir = 'down';
        const ang = this.attackFacing > 0 ? Math.PI / 4 : (3 * Math.PI) / 4;
        this.vfx.spawnSlash(this, 54, ang, this.attackFacing < 0, this.attackFacing * 32, 40, 0xfff0b0);
      } else {
        this.attackDir = 'side';
        const ang = this.attackFacing > 0 ? 0 : Math.PI;
        this.vfx.spawnSlash(this, 58, ang, this.attackFacing < 0, this.attackFacing * 58, -4, 0xfff2be);
      }
      this.audio.play('slash');
    }

    // 4. 水平速度 PL-05 & PL-09
    if (this.dashTimer > 0) {
      this.dashTimer -= dt;
      this.vx = this.dashDir * PLAYER_CFG.dashSpeed;
      this.vy = 0;
      this.dashGhostTimer -= dt;
      if (this.dashGhostTimer <= 0) {
        this.dashGhostTimer = 0.028;
        this.vfx.spawnAfterimage(
          this.mainSpr,
          this.root.x + this.mainSpr.x,
          this.root.y + this.mainSpr.y,
          this.godMode ? 0xffe27a : 0x56dcff
        );
      }
      if (this.dashTimer <= 0) {
        this.dashTimer = 0;
        this.vx = this.dashDir * PLAYER_CFG.dashEndSpeed;
      }
    } else {
      const targetVx = dirInput * PLAYER_CFG.moveSpeed;
      const accel = this.grounded ? PLAYER_CFG.groundAccel : PLAYER_CFG.airAccel;
      if (this.vx < targetVx) {
        this.vx = Math.min(targetVx, this.vx + accel * dt);
      } else if (this.vx > targetVx) {
        this.vx = Math.max(targetVx, this.vx - accel * dt);
      }
    }

    // 5. 跳跃 PL-06, PL-07, PL-08, PL-12
    if (this.dashTimer <= 0) {
      if (this.jumpBufferTimer > 0) {
        if (this.grounded || this.coyoteTimer > 0) {
          // 地面 / 郊狼跳
          this.vy = -PLAYER_CFG.jumpSpeed;
          this.grounded = false;
          this.coyoteTimer = 0;
          this.jumpBufferTimer = 0;
          this.gliding = false;
          this.audio.play('jump');
        } else if (this.wallSlideDir !== 0 || this.wallCoyoteTimer > 0) {
          // 蹬墙跳 PL-12
          const wDir = this.wallSlideDir !== 0 ? this.wallSlideDir : this.lastWallDir;
          this.vy = -PLAYER_CFG.wallJumpVy;
          if (dirInput === 0) {
            this.vx = -wDir * PLAYER_CFG.wallJumpNeutralVx;
            if (this.attackLockTimer <= 0) this.facing = -wDir;
          } else {
            this.vx = dirInput * PLAYER_CFG.wallJumpDirVx;
            if (this.attackLockTimer <= 0) this.facing = dirInput;
          }
          this.wallSlideDir = 0;
          this.wallCoyoteTimer = 0;
          this.wallRegrabTimer = PLAYER_CFG.wallRegrabCooldown;
          this.canDoubleJump = true;
          this.canAirDash = true;
          this.gliding = false;
          this.jumpBufferTimer = 0;
          this.audio.play('wall_jump');
        } else if (this.canDoubleJump) {
          // 二段跳 PL-08
          this.vy = -PLAYER_CFG.doubleJumpSpeed;
          this.canDoubleJump = false;
          this.doubleJumpAnimTimer = 0.26;
          this.gliding = false;
          this.jumpBufferTimer = 0;
          this.audio.play('double_jump');
          this.vfx.spawnRing(this.getCenterX(), this.y + this.h, 38, 0xf0cf86, 0.22);
          this.vfx.spawnSparks(this.getCenterX(), this.y + this.h, 8, 0x56dcff);
        }
      }

      // 可变跳高 PL-07
      if (!controlsLocked && input.isReleased('KeyZ') && this.vy < -PLAYER_CFG.varJumpThreshold) {
        this.vy *= PLAYER_CFG.varJumpCut;
      }
    }

    // 6. 重力、滞空与竖直速度限制 PL-04, PL-10, PL-11
    if (this.dashTimer <= 0) {
      this.vy = Math.min(MAX_FALL_SPEED, this.vy + GRAVITY * dt);

      // 滞空 PL-10
      const wantGlide =
        !controlsLocked &&
        !this.grounded &&
        this.wallSlideDir === 0 &&
        input.isHeld('KeyZ') &&
        this.vy > PLAYER_CFG.glideEnterVy;

      if (wantGlide) {
        if (!this.gliding) {
          this.gliding = true;
          this.glidePartTimer = 0;
          this.audio.play('glide');
        }
        if (this.vy > PLAYER_CFG.glideTargetVy) {
          this.vy = Math.max(PLAYER_CFG.glideTargetVy, this.vy - PLAYER_CFG.glideDecel * dt);
        }
        this.glidePartTimer -= dt;
        if (this.glidePartTimer <= 0) {
          this.glidePartTimer = 0.075;
          this.vfx.spawnParticle(this.getCenterX() + randRange(-8, 8), this.y + 8, {
            color: Math.random() < 0.5 ? 0xe85a72 : 0xffe49c,
            minSpeed: 14,
            maxSpeed: 50,
            minLife: 0.24,
            maxLife: 0.44,
            minSize: 2.7,
            maxSize: 4.8,
            gravity: -38,
          });
        }
      } else {
        this.gliding = false;
      }

      if (this.wallSlideDir !== 0 && this.vy > PLAYER_CFG.wallSlideMaxVy) {
        this.vy = PLAYER_CFG.wallSlideMaxVy;
      }
    }

    // 随移动平台位移（PL-13）
    if (this.grounded && this.standingPlatform && this.standingPlatform.dx !== undefined) {
      this.x += this.standingPlatform.dx;
      this.y += this.standingPlatform.dy;
    }

    // 7. 水平移动并处理实体碰撞
    let collidedWallDir = 0;
    this.x += this.vx * dt;
    for (let i = 0; i < solids.length; i++) {
      const s = solids[i];
      if (rectOverlap(this, s)) {
        if (this.vx > 0) {
          this.x = s.x - this.w;
          this.vx = 0;
          if (s.h >= PLAYER_CFG.wallMinSolidH) collidedWallDir = 1;
        } else if (this.vx < 0) {
          this.x = s.x + s.w;
          this.vx = 0;
          if (s.h >= PLAYER_CFG.wallMinSolidH) collidedWallDir = -1;
        }
      }
    }

    // 8. 竖直移动并处理实体和单向平台碰撞 PL-13, PL-14
    const wasGrounded = this.grounded;
    const prevBottom = this.y + this.h;
    const fallVyBeforeLand = this.vy;
    this.grounded = false;
    this.standingPlatform = null;

    this.y += this.vy * dt;

    for (let i = 0; i < solids.length; i++) {
      const s = solids[i];
      if (rectOverlap(this, s)) {
        if (this.vy > 0) {
          this.y = s.y - this.h;
          this.vy = 0;
          this.grounded = true;
        } else if (this.vy < 0) {
          this.y = s.y + s.h;
          this.vy = 0;
        }
      }
    }

    // 单向平台与移动平台 PL-13
    if (!this.grounded && this.vy >= 0) {
      const curBottom = this.y + this.h;
      let bestTop = null;
      let bestPlat = null;
      for (let i = 0; i < oneWays.length; i++) {
        const ow = oneWays[i];
        if (
          this.x + this.w > ow.x &&
          this.x < ow.x + ow.w &&
          prevBottom <= ow.y + 10 &&
          curBottom >= ow.y
        ) {
          if (bestTop === null || ow.y < bestTop) {
            bestTop = ow.y;
            bestPlat = ow;
          }
        }
      }
      if (bestPlat) {
        this.y = bestTop - this.h;
        this.vy = 0;
        this.grounded = true;
        this.standingPlatform = bestPlat;
      }
    }

    if (this.grounded) {
      this.coyoteTimer = PLAYER_CFG.coyoteTime;
      this.canDoubleJump = true;
      this.canAirDash = true;
      this.gliding = false;
      this.wallSlideDir = 0;
      if (!wasGrounded && fallVyBeforeLand > PLAYER_CFG.landSquashVy) {
        this.landSquashTimer = PLAYER_CFG.landSquashDuration;
      }
    }

    // 9. 贴墙判定 PL-11
    const prevWall = this.wallSlideDir;
    this.wallSlideDir = 0;
    if (!this.grounded && this.dashTimer <= 0 && this.wallRegrabTimer <= 0) {
      const probeY = this.y + 6;
      const probeH = this.h - 12;
      const leftProbe = { x: this.x - 3, y: probeY, w: 3, h: probeH };
      const rightProbe = { x: this.x + this.w, y: probeY, w: 3, h: probeH };

      let touchLeft = collidedWallDir === -1;
      let touchRight = collidedWallDir === 1;
      for (let i = 0; i < solids.length; i++) {
        const s = solids[i];
        if (s.h < PLAYER_CFG.wallMinSolidH) continue;
        if (!touchLeft && rectOverlap(leftProbe, s)) touchLeft = true;
        if (!touchRight && rectOverlap(rightProbe, s)) touchRight = true;
      }

      let candidateWall = 0;
      if (touchRight && (this.vy >= -35 || dirInput === 1)) candidateWall = 1;
      else if (touchLeft && (this.vy >= -35 || dirInput === -1)) candidateWall = -1;

      if (candidateWall !== 0) {
        this.wallSlideDir = candidateWall;
        this.lastWallDir = candidateWall;
        this.wallCoyoteTimer = PLAYER_CFG.wallCoyoteTime;
        this.gliding = false;
        this.canDoubleJump = true;
        this.canAirDash = true;
        if (this.vy > PLAYER_CFG.wallSlideMaxVy) this.vy = PLAYER_CFG.wallSlideMaxVy;
        if (this.attackLockTimer <= 0) this.facing = candidateWall;
      }
    }
    if (prevWall !== 0 && this.wallSlideDir === 0) {
      this.wallCoyoteTimer = PLAYER_CFG.wallCoyoteTime;
      this.lastWallDir = prevWall;
    }

    return { openedShop: null };
  }

  // AS-05, AS-06, FX-03, FX-05, FX-06, FX-10 渲染同步
  updateVisuals(dt, gameTime, economy) {
    // 选择动画优先级（AS-06）
    let nextAnim = 'idle';
    if (this.hurtAnimTimer > 0) nextAnim = 'hurt';
    else if (this.healing) nextAnim = 'heal';
    else if (this.sitting) nextAnim = 'sit';
    else if (this.attackLockTimer > 0) {
      if (this.attackDir === 'up') nextAnim = 'attack_up';
      else if (this.attackDir === 'down') nextAnim = 'attack_down';
      else nextAnim = 'attack';
    } else if (this.dashTimer > 0) nextAnim = 'dash';
    else if (this.wallSlideDir !== 0) nextAnim = 'wall';
    else if (this.doubleJumpAnimTimer > 0) nextAnim = 'double_jump';
    else if (this.gliding) nextAnim = 'glide';
    else if (!this.grounded) nextAnim = this.vy < 0 ? 'jump' : 'fall';
    else if (Math.abs(this.vx) > 20) nextAnim = 'run';

    if (nextAnim !== this.animKey) {
      const cfg = PLAYER_ANIMS[nextAnim];
      this.fadeSpr.texture = this.mainSpr.texture;
      this.fadeSpr.anchor.copyFrom(this.mainSpr.anchor);
      this.fadeSpr.position.copyFrom(this.mainSpr.position);
      this.fadeSpr.scale.copyFrom(this.mainSpr.scale);
      this.fadeSpr.rotation = this.mainSpr.rotation;
      this.fadeSpr.tint = this.mainSpr.tint;
      this.fadeDuration = cfg.fade ?? 0.06;
      this.fadeTimer = this.fadeDuration;
      this.fadeSpr.visible = true;
      this.animKey = nextAnim;
      this.animTime = 0;
    } else {
      this.animTime += dt;
    }

    const cfg = PLAYER_ANIMS[this.animKey];
    const sheetFrames = this.frames[cfg.sheet];
    const rawIdx = Math.floor(this.animTime * cfg.fps);
    const fPos = cfg.loop
      ? rawIdx % cfg.frames.length
      : Math.min(cfg.frames.length - 1, rawIdx);
    const frameTex = sheetFrames[cfg.frames[fPos]];

    const facing = this.attackLockTimer > 0 ? this.attackFacing : this.facing;
    let sqX = 1;
    let sqY = 1;
    if (this.landSquashTimer > 0) {
      const k = this.landSquashTimer / PLAYER_CFG.landSquashDuration;
      sqX = 1 + 0.14 * k;
      sqY = 1 - 0.14 * k;
    }

    const sx = (cfg.sx ?? 1) * sqX;
    const sy = (cfg.sy ?? 1) * sqY;
    const baseScale = 1.65;

    this.root.position.set(this.getCenterX(), this.y + this.h);
    this.shadow.visible = this.grounded || this.sitting;

    this.mainSpr.texture = frameTex;
    this.mainSpr.anchor.set(cfg.anchor[0], cfg.anchor[1]);
    this.mainSpr.scale.set(baseScale * sx * facing, baseScale * sy);
    this.mainSpr.rotation = (cfg.lean ?? 0) * facing;
    const bob = cfg.bobAmp ? cfg.bobAmp * Math.sin(this.animTime * cfg.bobFreq) : 0;
    this.mainSpr.position.set((cfg.offsetX ?? 0) * facing, (cfg.offsetY ?? 0) + bob);

    // 染色与无敌闪烁 FX-05
    let tint = 0xffffff;
    if (this.hurtTintTimer > 0) tint = 0xffa8a8;
    else if (this.healing) tint = 0xfff2bd;
    else if (this.godMode) tint = 0xfff5ce;
    this.mainSpr.tint = tint;

    let alpha = 1;
    if (!this.godMode && this.hurtTintTimer <= 0 && this.invulnTimer > 0) {
      if (Math.floor(this.invulnTimer * 24) % 2 === 1) alpha = 0.52;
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

    // 回血视觉 FX-03
    this.healArc.clear();
    if (this.healing) {
      const p = clamp(this.healTimer / PLAYER_CFG.healDuration, 0, 1);
      const cy = -this.h * 0.5;
      this.healRune.visible = true;
      this.healRune.position.set(0, cy);
      const rSz = 74 + 48 * p;
      this.healRune.width = rSz;
      this.healRune.height = rSz;
      this.healRune.alpha = 0.65 + 0.32 * p;
      this.healRune.rotation += 3 * dt;

      this.healGlow.visible = true;
      this.healGlow.position.set(0, cy);
      const gSz = 115 + 75 * p;
      this.healGlow.width = gSz;
      this.healGlow.height = gSz;
      this.healGlow.alpha = 0.38 + 0.34 * p;

      this.healArc.lineStyle(3, 0xfff0b2, 0.95);
      this.healArc.arc(0, cy, 48, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * p);
    } else {
      this.healRune.visible = false;
      this.healGlow.visible = false;
    }

    // 无敌模式光环 FX-06
    this.godOrbs.clear();
    if (this.godMode) {
      const cy = -this.h * 0.5 - 4;
      const pulse = 1 + 0.06 * Math.sin(5.2 * gameTime);
      this.godGlow.visible = true;
      this.godGlow.position.set(0, cy);
      this.godGlow.width = 112 * pulse;
      this.godGlow.height = 112 * pulse;
      this.godGlow.alpha = 0.24 + 0.08 * Math.sin(6.5 * gameTime);

      this.godRune.visible = true;
      this.godRune.position.set(0, cy);
      this.godRune.width = 76 * pulse;
      this.godRune.height = 76 * pulse;
      this.godRune.alpha = 0.36 + 0.12 * Math.sin(5.2 * gameTime);
      this.godRune.rotation = -1.4 * gameTime;

      this.godOrbs.beginFill(0xfff4c2, 0.95);
      for (let i = 0; i < 2; i++) {
        const ang = 3.8 * gameTime + i * Math.PI;
        const ox = Math.cos(ang) * 32;
        const oy = cy + Math.sin(ang) * 34;
        this.godOrbs.drawRect(ox - 2, oy - 2, 4, 4);
      }
      this.godOrbs.endFill();
    } else {
      this.godGlow.visible = false;
      this.godRune.visible = false;
    }

    // 磁吸石圆环 FX-10
    this.magnetRing.clear();
    if (economy.isEquipped('magnet_stone')) {
      const cy = -this.h * 0.5;
      const pulse = 0.5 + 0.5 * Math.sin(4 * gameTime);
      const r = 26 + 2.5 * Math.sin(3.8 * gameTime);
      this.magnetRing.lineStyle(1.4, 0x56dcff, 0.14 + 0.14 * pulse);
      this.magnetRing.drawCircle(0, cy, r);
    }
  }
}
