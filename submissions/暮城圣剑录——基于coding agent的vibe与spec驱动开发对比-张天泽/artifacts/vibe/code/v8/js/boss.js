(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class VoidReaverBoss {
    constructor(assets) {
      this.name = '虚空掠夺者';
      this.subName = 'VOID REAVER · 渊翼魔君';
      this.assets = assets;

      this.w = 50;
      this.h = 72;
      this.maxHp = 560;
      this.hp = this.maxHp;
      this.phase = 1;
      this.active = false;
      this.defeated = false;

      // Multi-stage defeat cinematic state (prevents instant Victory screen at 0 HP)
      this.dying = false;
      this.deathTimer = 0;
      this.deathDuration = 4.6;
      this.deathStage = 0;
      this._deathPopTimer = 0;
      this._bolt1Fired = false;
      this._bolt2Fired = false;
      this._deathShatterFired = false;
      this._fanfareFired = false;
      this.justShattered = false;
      this.deathOriginX = 7100;
      this.deathOriginY = SG.CONST.BOSS_FLOOR_Y - 72;

      this.arenaLeft = SG.CONST.BOSS_ARENA_LEFT;
      this.arenaRight = SG.CONST.BOSS_ARENA_RIGHT;
      this.floorY = SG.CONST.BOSS_FLOOR_Y;

      this.x = 7080;
      this.y = this.floorY - this.h;
      this.vx = 0;
      this.vy = 0;
      this.facing = -1;

      this.state = 'dormant';
      this.stateTimer = 0;
      this.subStep = 0;
      this.hurtFlash = 0;
      this.animTime = 0;
      this.visible = true;
      this.parryTriggered = false;
      this.lastSkill = '';
      this.attackHitbox = null;

      this.tentacles = [];
      this.voidPools = [];
      this.orbs = [];
      this.waves = [];
      this.gridSlashes = [];

      this.diveTargetX = 6750;
      this.slideTentacleTimer = 0;
      this.phaseTransitionQueue = [];

      this.hazardContainer = new PIXI.Container();
      this.hazardGfx = new PIXI.Graphics();
      this.vfxSpriteLayer = new PIXI.Container();
      this.hazardContainer.addChild(this.hazardGfx);
      this.hazardContainer.addChild(this.vfxSpriteLayer);

      this.fx = null;
      this.auraTimer = 0;
      this.afterimageTimer = 0;

      // Persistent aura & parry seal behind boss sprite
      this.auraSprite = this._sprite('vfx_glow', true);
      if (this.auraSprite) { this.auraSprite.width = 210; this.auraSprite.height = 230; this.auraSprite.alpha = 0; }
      this.parryGlow = this._sprite('vfx_glow', true);
      if (this.parryGlow) { this.parryGlow.visible = false; this.parryGlow.tint = 0xffe08a; }
      this.parryShieldSprite = this._sprite('vfx_rune_circle', true);
      if (this.parryShieldSprite) {
        this.parryShieldSprite.width = 148;
        this.parryShieldSprite.height = 148;
        this.parryShieldSprite.tint = 0xf0cf86;
        this.parryShieldSprite.visible = false;
      }

      this.rig = assets ? SG.createBossRig(assets) : null;
      this.container = this.rig ? this.rig.root : new PIXI.Container();
    }

    _frames(key) {
      const f = this.assets && this.assets.sheets && this.assets.sheets[key];
      return (f && f.length && f[0] && f[0].width > 1) ? f : null;
    }

    _sprite(key, additive = true, anchorY = 0.5) {
      const tex = this.assets && this.assets.textures && this.assets.textures[key];
      if (!tex || tex.width <= 1) return null;
      const sp = new PIXI.Sprite(tex);
      sp.anchor.set(0.5, anchorY);
      if (additive && PIXI.BLEND_MODES) sp.blendMode = PIXI.BLEND_MODES.ADD;
      this.vfxSpriteLayer.addChild(sp);
      return sp;
    }

    _frameSprite(sheetKey, additive = true, anchorY = 0.5) {
      const frames = this._frames(sheetKey);
      if (!frames) return null;
      const sp = new PIXI.Sprite(frames[0]);
      sp.anchor.set(0.5, anchorY);
      if (additive && PIXI.BLEND_MODES) sp.blendMode = PIXI.BLEND_MODES.ADD;
      this.vfxSpriteLayer.addChild(sp);
      return sp;
    }

    _detachItem(item) {
      for (const k of ['sprite', 'glow', 'rune', 'core', 'core2']) {
        if (item[k] && item[k].parent) item[k].parent.removeChild(item[k]);
      }
    }

    _clearHazardSprites() {
      const detach = (arr) => {
        for (const item of arr) this._detachItem(item);
        arr.length = 0;
      };
      for (const p of this.voidPools) this._detachItem(p);
      detach(this.tentacles);
      detach(this.orbs);
      detach(this.waves);
      detach(this.gridSlashes);
      this.voidPools.length = 0;
      if (this.parryShieldSprite) this.parryShieldSprite.visible = false;
      if (this.parryGlow) this.parryGlow.visible = false;
      if (this.auraSprite) this.auraSprite.alpha = 0;
      this.hazardGfx.clear();
    }

    reset() {
      this.hp = this.maxHp;
      this.phase = 1;
      this.active = false;
      this.defeated = false;
      this.dying = false;
      this.deathTimer = 0;
      this.deathStage = 0;
      this._deathPopTimer = 0;
      this._bolt1Fired = false;
      this._bolt2Fired = false;
      this._deathShatterFired = false;
      this._fanfareFired = false;
      this.justShattered = false;

      this.x = 7080;
      this.y = this.floorY - this.h;
      this.vx = 0;
      this.vy = 0;
      this.facing = -1;
      this.state = 'dormant';
      this.stateTimer = 0;
      this.subStep = 0;
      this.hurtFlash = 0;
      this.visible = true;
      this.parryTriggered = false;
      this.attackHitbox = null;
      this.phaseTransitionQueue.length = 0;
      this._clearHazardSprites();
      if (this.rig) {
        this.rig.extraScaleX = 1;
        this.rig.extraScaleY = 1;
        this.rig.extraRot = 0;
        this.rig.extraOffsetX = 0;
        this.rig.extraOffsetY = 0;
        this.rig.spriteAlpha = 1;
        this.rig.shadow.visible = true;
        this.rig.play('idle', 0.01, true);
        this.rig.root.visible = true;
        this.rig.root.alpha = 1;
        this.rig.placeAt(this.x + this.w / 2, this.y + this.h / 2);
      }
    }

    activate(sfx, effects) {
      if (this.active || this.defeated || this.dying) return;
      this.active = true;
      this.state = 'intro';
      this.stateTimer = 0.9;
      if (this.rig) this.rig.play('scream', 0.05, true);
      if (sfx) sfx.bossScream();
      if (effects) {
        const cx = this.x + this.w / 2, cy = this.y + this.h / 2;
        effects.addShake(9, 0.45);
        effects.spawnRing(cx, cy, 175, 0xc878ff, 0.48);
        effects.spawnAnimFx('fx_dark_bolt', cx, this.floorY + 4, { scale: 2.6, anchorY: 1, duration: 0.55, additive: true });
      }
    }

    getRect() {
      if (!this.visible || this.dying || this.defeated) return { x: -9999, y: -9999, w: 0, h: 0 };
      return { x: this.x, y: this.y, w: this.w, h: this.h };
    }

    // Erupting dark-lightning spike: spinning rune decal -> Magic Pack 9 Dark-Bolt eruption!
    _spawnSpike(x, w, maxH, warnTimer, activeTimer) {
      const cx = x + w / 2;
      const rune = this._sprite('vfx_rune_circle', true);
      if (rune) { rune.position.set(cx, this.floorY - 2); rune.width = w * 2.8; rune.height = w * 0.85; rune.tint = 0xd67aff; rune.alpha = 0; }
      const glow = this._sprite('vfx_glow', true, 0.85);
      if (glow) { glow.position.set(cx, this.floorY); glow.width = w * 3.2; glow.height = 10; glow.tint = 0xb45eff; glow.visible = false; }
      const sprite = this._frameSprite('fx_dark_bolt', true, 1);
      if (sprite) { sprite.position.set(cx, this.floorY + 6); sprite.scale.set(2.2, Math.max(2.0, maxH / 64)); sprite.visible = false; }
      this.tentacles.push({
        x, y: this.floorY, w, h: 0, maxH,
        warnTimer, warnMax: warnTimer, activeTimer, activeMax: activeTimer,
        sprite, glow, rune, erupted: false, frames: this._frames('fx_dark_bolt')
      });
    }

    // Giant hellfire tide: layered animated Demon breath-fire waves!
    _spawnWave(startX, dir) {
      const frames = this._frames('fx_hell_fire');
      const sprite = this._frameSprite('fx_hell_fire', true, 1);
      const core2 = this._frameSprite('fx_hell_fire', false, 1);
      const glow = this._sprite('vfx_glow', true, 0.8);
      const sx = dir >= 0 ? -1 : 1; // raw breath-fire leans left
      if (sprite) { sprite.scale.set(1.55 * sx, 2.35); sprite.tint = 0xd888ff; sprite.alpha = 0.88; }
      if (core2) { core2.scale.set(1.25 * sx, 1.85); core2.tint = 0xffe4a8; core2.alpha = 0.95; }
      if (glow) { glow.width = 270; glow.height = 110; glow.tint = 0xff7838; glow.alpha = 0.78; }
      this.waves.push({ x: startX, y: this.floorY - 160, w: 98, h: 160, dir: dir >= 0 ? 1 : -1, vx: dir * 515, life: 2.8, age: 0, sprite, core2, glow, frames });
      if (this.fx) {
        this.fx.spawnRing(startX + 50, this.floorY - 40, 145, 0xff9a44, 0.45, 0.45);
        this.fx.spawnAnimFx('fx_fire_bomb', startX + 50, this.floorY - 56, { scale: 2.4, startFrame: 7, duration: 0.42, additive: true });
        this.fx.spawnEmbers(startX + 50, this.floorY - 20, 14, { speedMax: 300 });
      }
    }

    // Floating arcane orb: glow + spinning gothic seal + animated pixel fireball core
    _spawnOrb(ox, oy, lockTimer) {
      const glow = this._sprite('vfx_glow', true);
      if (glow) { glow.position.set(ox, oy); glow.width = 116; glow.height = 116; glow.tint = 0xffa840; glow.alpha = 0.72; }
      const sprite = this._sprite('vfx_rune_circle', true);
      if (sprite) { sprite.position.set(ox, oy); sprite.width = 86; sprite.height = 86; sprite.tint = 0xffd27a; }
      const core = this._frameSprite('fx_fireball', true);
      if (core) { core.position.set(ox, oy); core.scale.set(1.7, 1.7); core.tint = 0xfff0c4; }
      this.orbs.push({ x: ox, y: oy, lockTimer, lockMax: lockTimer, fired: false, sprite, glow, core, frames: this._frames('fx_fireball') });
      if (this.fx) this.fx.spawnBurst(ox, oy, { color: 0xffcf56, accent: 0xc078ff, size: 0.62, ring: true });
    }

    // Grid slash: pulsing telegraph line + endpoint runes -> blazing pixel streak + lightning flash
    _spawnGridSlash(x1, y1, x2, y2, warnTimer, activeTimer) {
      const len = Math.hypot(x2 - x1, y2 - y1), rot = Math.atan2(y2 - y1, x2 - x1);
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      const sprite = this._sprite('vfx_streak', true);
      const core = this._sprite('vfx_streak', true);
      for (const sp of [sprite, core]) {
        if (!sp) continue;
        sp.position.set(mx, my); sp.rotation = rot; sp.visible = false;
      }
      if (sprite) { sprite.width = len * 1.08; sprite.height = 68; sprite.tint = 0xc860ff; }
      if (core) { core.width = len * 1.04; core.height = 20; core.tint = 0xfff4d0; }
      const rune = this._sprite('vfx_rune_circle', true);
      if (rune) { rune.position.set(x1, y1); rune.width = 48; rune.height = 48; rune.tint = 0xffcf56; }
      const glow = this._sprite('vfx_rune_circle', true);
      if (glow) { glow.position.set(x2, y2); glow.width = 48; glow.height = 48; glow.tint = 0xffcf56; }
      this.gridSlashes.push({ x1, y1, x2, y2, len, warnTimer, warnMax: warnTimer, activeTimer, activeMax: activeTimer, sprite, core, rune, glow, fired: false });
    }

    receiveSlash(dmg, player, effects, sfx, postFx) {
      if (!this.active || this.defeated || this.dying || !this.visible) return 'ignored';

      if (this.state === 'parryStance' && !this.parryTriggered) {
        this.parryTriggered = true;
        if (sfx) sfx.parry();
        if (effects) {
          effects.addHitStop(0.08);
          effects.addShake(8, 0.22);
          effects.spawnHitFlare(this.x + this.w / 2, this.y + this.h / 2, 0xffe478, 160);
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 86, 0xf0cf86, 0.24);
          effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 18, { color: 0xffcf56 });
        }
        if (postFx) postFx.triggerShockwave(0.5, 0.5, 1.2, 1.0);
        this._enterParryCounter(player, sfx, effects);
        return 'parried';
      }

      this.hp = Math.max(0, this.hp - dmg);
      this.hurtFlash = 0.12;
      if (sfx) sfx.hit();
      if (effects) {
        effects.addHitStop(0.035);
        effects.spawnHitFlare(this.x + this.w / 2, this.y + this.h / 2, 0xfff0b0, 110);
        effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 12, { color: 0x56dcff });
      }

      const ratio = this.hp / this.maxHp;
      if (this.phase === 1 && ratio <= 0.66 && this.hp > 0) {
        this.phase = 2; this.phaseTransitionQueue.push(2);
      } else if (this.phase < 3 && ratio <= 0.33 && this.hp > 0) {
        this.phase = 3; this.phaseTransitionQueue.push(3);
      }

      if (this.hp <= 0) {
        this.startDefeatSequence(effects, sfx, postFx, player);
      }
      return 'hit';
    }

    // Triggers the 4-stage ~4.6s cinematic defeat animation instead of instant Victory overlay!
    startDefeatSequence(effects, sfx, postFx, player = null) {
      if (this.dying || this.defeated) return;
      this.hp = 0;
      this.dying = true;
      this.defeated = false;
      this.deathTimer = 0;
      this.deathStage = 1;
      this._deathPopTimer = 0.12;
      this._bolt1Fired = false;
      this._bolt2Fired = false;
      this._deathShatterFired = false;
      this._fanfareFired = false;
      this.justShattered = false;

      this.visible = true;
      this.state = 'dying';
      this.attackHitbox = null;
      this.phaseTransitionQueue.length = 0;
      this._clearHazardSprites();

      const knock = player ? (this.x + this.w / 2 >= player.x + player.w / 2 ? 1 : -1) : 1;
      this.vx = knock * 140;
      this.vy = Math.min(this.vy, -120);
      this.deathOriginX = this.x + this.w / 2;
      this.deathOriginY = this.y + this.h / 2;

      if (this.rig) this.rig.play('dyingCollapse', 0.04, true);
      if (sfx) sfx.bossScream();
      if (postFx) postFx.triggerShockwave(0.5, 0.5, 1.5, 1.3);
      if (effects) {
        const cx = this.x + this.w / 2, cy = this.y + this.h / 2 - 14;
        effects.addHitStop(0.18);
        effects.addShake(12, 0.65);
        effects.triggerScreenFlash(0xfff4e0, 0.55, 0.32);
        effects.spawnHitFlare(cx, cy, 0xffffff, 220);
        effects.spawnRing(cx, cy, 200, 0xf0cf86, 0.55);
        effects.spawnSparks(cx, cy, 26, { color: 0xffe27a, speedMax: 480 });
      }
    }

    _updateDying(dt, effects, sfx, postFx) {
      this.deathTimer += dt;
      const t = this.deathTimer;
      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2 - 22;

      // Keep demon grounded inside arena during collapse
      this.vx *= Math.pow(0.86, dt * 60);
      this.vy = Math.min(SG.CONST.MAX_FALL_SPEED, this.vy + SG.CONST.GRAVITY * 0.72 * dt);
      this.x += this.vx * dt;
      this.y += this.vy * dt;
      if (this.y + this.h >= this.floorY) {
        if (this.vy > 180 && effects) {
          effects.spawnSmoke(cx, this.floorY, 5, { color: 0x9c88b8, size: 46 });
          effects.spawnDebris(cx, this.floorY - 4, 6, { color: 0x6a5a82, speedMax: 240 });
          effects.addShake(7, 0.2);
        }
        this.y = this.floorY - this.h;
        this.vy = 0;
      }
      this._clampArena();
      this.deathOriginX = cx;
      this.deathOriginY = cy;

      if (t < 1.4) {
        // === STAGE 1: Stagger, Collapse & Fracturing ===
        this.deathStage = 1;
        const p = t / 1.4;
        this._deathPopTimer -= dt;
        if (this._deathPopTimer <= 0) {
          this._deathPopTimer = 0.22 - p * 0.06;
          const ox = cx + (Math.random() - 0.5) * 145;
          const oy = cy + (Math.random() - 0.5) * 110;
          if (sfx && sfx.bossDeathPulse) sfx.bossDeathPulse(p * 0.35);
          if (effects) {
            effects.spawnAnimFx(Math.random() < 0.65 ? 'fx_enemy_death' : 'fx_soul_death', ox, oy, {
              scale: 1.15 + Math.random() * 0.6,
              duration: 0.38,
              tint: Math.random() < 0.5 ? 0xffffff : 0xc898ff,
              additive: true
            });
            effects.spawnSparks(ox, oy, 7, { color: 0xffe08a, speedMax: 280 });
            effects.addShake(4 + p * 3.5, 0.16);
          }
        }
        if (effects && Math.random() < 0.55) {
          effects.spawnEmbers(cx + (Math.random() - 0.5) * 90, this.floorY - Math.random() * 100, 1, {
            color: [0x52e0ff, 0xc870ff, 0xff9a44], speedMin: 40, speedMax: 130, gravity: -90
          });
        }
        if (this.rig) {
          this.rig.play('dyingCollapse', 0.04);
          this.rig.extraOffsetX = (Math.random() * 2 - 1) * (3 + p * 5);
          this.rig.extraOffsetY = 0;
          this.rig.extraScaleX = 1;
          this.rig.extraScaleY = 1;
          this.rig.spriteAlpha = 1;
          this.rig.setTint(Math.floor(t * 20) % 2 === 0 ? 0xffc6d4 : 0xd0b4ff);
        }
      } else if (t < 3.0) {
        // === STAGE 2: Core Destabilization & Accelerating Chain Explosions ===
        this.deathStage = 2;
        const p = (t - 1.4) / 1.6;
        this._deathPopTimer -= dt;
        if (this._deathPopTimer <= 0) {
          this._deathPopTimer = SG.lerp(0.18, 0.075, p);
          const ox = cx + (Math.random() - 0.5) * 175;
          const oy = cy + (Math.random() - 0.5) * 135;
          if (sfx && sfx.bossDeathPulse) sfx.bossDeathPulse(0.35 + p * 0.65);
          if (effects) {
            const roll = Math.random();
            if (roll < 0.48) {
              effects.spawnAnimFx('fx_fire_bomb', ox, oy, { scale: 1.5 + p * 1.1, startFrame: 6, duration: 0.42, additive: true });
            } else if (roll < 0.78) {
              effects.spawnAnimFx('fx_enemy_death', ox, oy, { scale: 1.4 + p * 0.9, duration: 0.36, additive: true });
            } else {
              effects.spawnAnimFx('fx_dark_bolt', ox, this.floorY + 4, { scale: 2.0 + p * 0.6, anchorY: 1, startFrame: 3, duration: 0.38, additive: true });
            }
            effects.spawnRing(ox, oy, 55 + p * 45, roll < 0.5 ? 0xffcf56 : 0xb870ff, 0.25);
            effects.spawnSparks(ox, oy, 9, { color: roll < 0.5 ? 0xffe48a : 0x56dcff, speedMax: 360 });
            effects.addShake(6.5 + p * 6.5, 0.16);
          }
        }
        // Two dramatic celestial lightning strikes hammering the demon!
        if (!this._bolt1Fired && t >= 1.92) {
          this._bolt1Fired = true;
          if (sfx) sfx.shatter();
          if (postFx) postFx.triggerChromatic(1.1);
          if (effects) {
            effects.triggerScreenFlash(0xe8dcff, 0.32, 0.18);
            effects.spawnAnimFx('fx_lightning', cx - 28, this.floorY + 6, { scale: 2.9, anchorY: 1, duration: 0.52, additive: true });
            effects.spawnRays(cx, cy, 420, 0xc890ff, 0.75);
          }
        }
        if (!this._bolt2Fired && t >= 2.52) {
          this._bolt2Fired = true;
          if (sfx) sfx.bossScream();
          if (postFx) postFx.triggerShockwave(0.5, 0.5, 1.3, 1.2);
          if (effects) {
            effects.triggerScreenFlash(0xfff2c8, 0.42, 0.22);
            effects.spawnAnimFx('fx_lightning', cx + 32, this.floorY + 6, { scale: 3.2, anchorY: 1, duration: 0.52, additive: true });
            effects.spawnRays(cx, cy, 560, 0xffe290, 0.8);
          }
        }
        if (effects) {
          if (Math.random() < 0.8) effects.spawnChargeIn(cx, cy, 150 - p * 40, 2, p > 0.5 ? 0xffe48a : 0x56dcff, 0.32);
        }
        if (this.auraSprite) {
          this.auraSprite.position.set(cx, cy);
          this.auraSprite.width = 220 + p * 220;
          this.auraSprite.height = 220 + p * 220;
          this.auraSprite.tint = p > 0.55 ? 0xffe28a : 0xc870ff;
          this.auraSprite.alpha = 0.45 + p * 0.48;
        }
        if (this.rig) {
          this.rig.play('dyingOverload', 0.04);
          this.rig.extraOffsetX = (Math.random() * 2 - 1) * (5 + p * 9);
          this.rig.extraOffsetY = -p * 12;
          const pulse = 1 + Math.sin(t * 36) * 0.07 * (0.4 + p);
          this.rig.extraScaleX = pulse;
          this.rig.extraScaleY = 1 / pulse;
          this.rig.spriteAlpha = 1;
          const f = Math.floor(t * 28) % 3;
          this.rig.setTint(f === 0 ? 0xffffff : f === 1 ? 0xffe6a0 : 0xff7ca8);
        }
      } else if (t < 3.65) {
        // === STAGE 3: Cataclysmic Final Shatter & Sprite Dissolve ===
        this.deathStage = 3;
        const p = (t - 3.0) / 0.65;
        if (!this._deathShatterFired) {
          this._deathShatterFired = true;
          this.justShattered = true; // Game unlocks boss gate with visual flair
          if (sfx && sfx.bossDeathBoom) sfx.bossDeathBoom();
          if (postFx) postFx.triggerShockwave(0.5, 0.5, 2.0, 1.8);
          if (effects) {
            effects.addHitStop(0.11);
            effects.addShake(16, 0.72);
            effects.triggerScreenFlash(0xfff8e6, 0.88, 0.72);
            effects.spawnRays(cx, cy, 820, 0xfff0be, 1.45);
            effects.spawnRing(cx, cy, 340, 0xffe48a, 0.72);
            effects.spawnRing(cx, cy, 240, 0x56dcff, 0.55);
            effects.spawnRing(cx, this.floorY - 4, 380, 0xc878ff, 0.7, 0.25);

            // Multi-layered Fire-bomb, Enemy-death, Lightning & Dark-bolt cataclysm!
            const offsets = [[0, 0, 3.6], [-72, -32, 2.5], [76, -24, 2.5], [-46, 38, 2.2], [52, 34, 2.2]];
            for (const [ox, oy, sc] of offsets) {
              effects.spawnAnimFx('fx_fire_bomb', cx + ox, cy + oy, { scale: sc, startFrame: 7, duration: 0.62, additive: true });
            }
            effects.spawnAnimFx('fx_enemy_death', cx, cy, { scale: 3.1, duration: 0.65, additive: true });
            effects.spawnAnimFx('fx_lightning', cx, this.floorY + 6, { scale: 3.6, anchorY: 1, duration: 0.62, additive: true });
            effects.spawnAnimFx('fx_lightning', cx - 85, this.floorY + 6, { scale: 2.6, anchorY: 1, duration: 0.52, additive: true });
            effects.spawnAnimFx('fx_lightning', cx + 85, this.floorY + 6, { scale: 2.6, anchorY: 1, duration: 0.52, additive: true });
            effects.spawnAnimFx('fx_dark_bolt', cx - 45, this.floorY + 6, { scale: 2.7, anchorY: 1, startFrame: 4, duration: 0.55, additive: true });
            effects.spawnAnimFx('fx_dark_bolt', cx + 45, this.floorY + 6, { scale: 2.7, anchorY: 1, startFrame: 4, duration: 0.55, additive: true });

            effects.spawnSparks(cx, cy, 52, { color: 0xffe27a, speedMin: 180, speedMax: 580, lifeMin: 0.45, lifeMax: 0.95 });
            effects.spawnEmbers(cx, cy, 34, { color: [0x56dcff, 0xffe27a, 0xc878ff, 0xffffff], speedMin: 90, speedMax: 340, lifeMin: 0.9, lifeMax: 1.8 });
            effects.spawnDebris(cx, cy, 20, { color: 0x3a2648, speedMax: 460, sizeMin: 9, sizeMax: 18 });
            effects.spawnSparkles(cx, cy, 22, { color: [0xffffff, 0xffe69c, 0x62ecff], speedMax: 280, lifeMin: 0.6, lifeMax: 1.4 });
          }
        }
        if (effects && Math.random() < 0.75) {
          effects.spawnEmbers(cx + (Math.random() - 0.5) * 120 * (1 - p * 0.5), cy + (Math.random() - 0.5) * 140, 2, {
            color: [0xfff6d8, 0x56dcff, 0xffd27a], speedMin: 40, speedMax: 140, gravity: -120, lifeMin: 0.7, lifeMax: 1.3
          });
        }
        if (this.auraSprite) {
          this.auraSprite.alpha = Math.max(0, (1 - p) * 0.9);
          this.auraSprite.width = 440 + p * 180;
          this.auraSprite.height = 440 + p * 180;
        }
        if (this.rig) {
          this.rig.play('dyingShatter', 0.02);
          this.rig.extraOffsetX = (Math.random() * 2 - 1) * (1 - p) * 14;
          this.rig.extraOffsetY = -p * 38;
          this.rig.extraScaleX = Math.max(0.12, 1 - p * 0.78);
          this.rig.extraScaleY = 1 + p * 0.62;
          this.rig.spriteAlpha = Math.max(0, 1 - p * 1.15);
          this.rig.shadow.visible = p < 0.5;
          this.rig.setTint(0xffffff);
        }
      } else {
        // === STAGE 4: Serene Afterglow & Vanquished Banner -> Victory ===
        this.deathStage = 4;
        this.visible = false;
        if (this.auraSprite) this.auraSprite.alpha = 0;
        if (this.rig) {
          this.rig.root.visible = false;
          this.rig.spriteAlpha = 0;
        }
        if (effects && Math.random() < 0.45) {
          effects.spawnEmbers(cx + (Math.random() - 0.5) * 260, this.floorY - Math.random() * 80, 1, {
            color: [0xffe89c, 0x72ecff, 0xd8a8ff], speedMin: 20, speedMax: 65, gravity: -45, lifeMin: 0.9, lifeMax: 1.6
          });
        }
      }

      if (!this._fanfareFired && t >= 3.28) {
        this._fanfareFired = true;
        if (sfx && sfx.victoryFanfare) sfx.victoryFanfare();
      }

      if (this.rig && this.visible) {
        this.rig.setFacing(this.facing);
        this.rig.update(dt);
        this.rig.placeAt(this.x + this.w / 2, this.y + this.h / 2);
      }

      if (t >= this.deathDuration) {
        this.dying = false;
        this.defeated = true;
        this.active = false;
        this.visible = false;
        this.state = 'defeated';
        if (this.rig) this.rig.root.visible = false;
      }
    }

    _enterParryCounter(player, sfx, effects) {
      const pcx = player.x + player.w / 2;
      this.attackHitbox = null;
      if (Math.random() < 0.5) {
        this.state = 'parryCounterThrust';
        this.facing = pcx >= this.x + this.w / 2 ? 1 : -1;
        this.stateTimer = 0.26;
      } else {
        this.state = 'parryCounterBlink';
        this.stateTimer = 0.16;
        this.subStep = 0;
        if (effects) {
          effects.spawnAnimFx('fx_ghost_vanish', this.x + this.w / 2, this.y + this.h / 2, { scale: 2.2, duration: 0.34, tint: 0xb870ff });
        }
        if (sfx) sfx.bossVoid();
      }
    }

    _chooseNextAction(player) {
      const pcx = player.x + player.w / 2;
      const cx = this.x + this.w / 2;
      const dist = Math.abs(pcx - cx);
      this.facing = pcx >= cx ? 1 : -1;

      if (this.phaseTransitionQueue.length > 0) {
        const nextPhase = this.phaseTransitionQueue.shift();
        this.state = 'phaseScream'; this.stateTimer = 0.88; this.subStep = nextPhase;
        return;
      }

      const pool = ['tripleSlash', 'slidingCharge', 'spinningJumpDive', 'diveEmerge'];
      if (dist < 185) pool.push('parryStance');
      if (this.phase >= 2) pool.push('groundTentacles', 'voidBlobs', 'voidOrchestra');
      if (this.phase >= 3) pool.push('giantVoidWave', 'lostMoulinet');

      const filtered = pool.filter((s) => s !== this.lastSkill);
      const pick = filtered[Math.floor(Math.random() * filtered.length)] || 'tripleSlash';
      this.lastSkill = pick;
      this.subStep = 0;
      this.attackHitbox = null;
      if (this.fx) {
        const wx = cx + this.facing * 36, wy = this.y - 10;
        this.fx.spawnTelegraphGlint(wx, wy, this.phase >= 3 ? 0xffcf56 : 0xc978ff);
        this.fx.spawnChargeIn(cx, this.y + this.h / 2 - 12, 82, 9, this.phase >= 3 ? 0xffd27a : 0xc978ff, 0.35);
      }

      switch (pick) {
        case 'tripleSlash': this.state = 'tripleSlash'; this.stateTimer = 0.26; break;
        case 'slidingCharge': this.state = 'slidingCharge'; this.stateTimer = 0.42; this.slideTentacleTimer = 0; break;
        case 'spinningJumpDive':
          this.state = 'spinningJumpDive'; this.stateTimer = 0.36;
          this.vx = this.facing * 260; this.vy = -610; break;
        case 'diveEmerge': this.state = 'diveEmerge'; this.stateTimer = 0.34; break;
        case 'parryStance': this.state = 'parryStance'; this.parryTriggered = false; this.stateTimer = 0.65; break;
        case 'groundTentacles': this.state = 'groundTentacles'; this.stateTimer = 0.32; break;
        case 'voidBlobs':
          this.state = 'voidBlobs'; this.stateTimer = 0.36;
          this.vx = (6750 - cx) * 1.1; this.vy = -640; break;
        case 'voidOrchestra': this.state = 'voidOrchestra'; this.stateTimer = 0.42; break;
        case 'giantVoidWave': this.state = 'giantVoidWave'; this.stateTimer = 0.22; break;
        case 'lostMoulinet': this.state = 'lostMoulinet'; this.stateTimer = 0.28; break;
      }
    }

    update(dt, player, spawnProjectile, projectiles, effects, sfx, postFx) {
      this.fx = effects;
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);

      if (this.dying) {
        this._updateDying(dt, effects, sfx, postFx);
        return;
      }

      this._updateHazards(dt, player, spawnProjectile, projectiles, effects, sfx);

      if (!this.active || this.defeated) {
        this._syncPixi(dt);
        return;
      }

      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2;
      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      const cadenceMult = this.phase === 1 ? 1 : this.phase === 2 ? 0.85 : 0.72;
      this.attackHitbox = null;

      if (this.state === 'intro') {
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) { this.state = 'idle'; this.stateTimer = 0.35; }
      } else if (this.state === 'idle') {
        this.stateTimer -= dt;
        this.facing = pcx >= cx ? 1 : -1;
        const dx = pcx - cx;
        if (Math.abs(dx) > 225) this.vx = this.facing * 145;
        else if (Math.abs(dx) < 125) this.vx = -this.facing * 115;
        else this.vx *= 0.82;
        this._applyPhysics(dt);
        if (this.stateTimer <= 0) this._chooseNextAction(player);
      } else if (this.state === 'phaseScream') {
        this.vx = 0; this.vy = 0; this.y = this.floorY - this.h; this.visible = true;
        if (this.subStep > 0) {
          if (sfx) sfx.bossScream();
          if (postFx) postFx.triggerShockwave(0.5, 0.5, 1.4, 1.2);
          if (effects) {
            const pc = this.phase >= 3 ? 0xffcf56 : 0xc070ff;
            effects.addShake(11, 0.55);
            effects.triggerScreenFlash(pc, 0.25, 0.25);
            effects.spawnAnimFx(this.phase >= 3 ? 'fx_lightning' : 'fx_dark_bolt', cx, this.floorY + 6, { scale: 3.1, anchorY: 1, duration: 0.58, additive: true });
            effects.spawnAnimFx('fx_fire_bomb', cx, cy - 16, { scale: 2.6, startFrame: 7, duration: 0.5, additive: true, tint: pc });
            effects.spawnRays(cx, cy - 16, 520, pc, 0.9);
            effects.spawnRing(cx, cy, 240, pc, 0.5);
            effects.spawnRing(cx, this.floorY - 4, 300, 0xfff0be, 0.6, 0.28);
            effects.spawnBurst(cx, cy, { color: pc, accent: 0xffffff, size: 1.6, embers: 18 });
          }
          this.subStep = 0;
        }
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) { this.state = 'idle'; this.stateTimer = 0.25; }
      } else if (this.state === 'tripleSlash') {
        this.stateTimer -= dt;
        if (this.subStep % 2 === 0) {
          this.vx *= 0.7;
          this.facing = pcx >= cx ? 1 : -1;
          if (this.stateTimer <= 0) {
            this.subStep++; this.stateTimer = 0.14;
            this.vx = this.facing * 560;
            if (sfx) sfx.slash();
            if (effects) {
              effects.spawnSlashArc(cx + this.facing * 42, cy - 4, this.facing, this.facing > 0 ? 0 : 180, 74, this.phase >= 3 ? 0xffe08a : 0xff7aa8, true);
            }
          }
        } else {
          this.attackHitbox = { x: this.facing > 0 ? this.x + this.w - 8 : this.x - 86, y: this.y, w: 94, h: this.h };
          if (effects && Math.random() < 0.55 && this.rig) {
            effects.spawnAfterimage(this.x, this.y, this.w, this.h, this.facing, 0xb858ff, this.rig.getCurrentSnapshot());
          }
          if (this.stateTimer <= 0) {
            this.subStep++;
            if (this.subStep >= 6) { this.vx = 0; this.state = 'idle'; this.stateTimer = 0.45 * cadenceMult; }
            else this.stateTimer = 0.16 * cadenceMult;
          }
        }
        this._applyPhysics(dt);
      } else if (this.state === 'slidingCharge') {
        this.stateTimer -= dt;
        if (this.subStep === 0) {
          this.vx = 0;
          this.facing = pcx >= cx ? 1 : -1;
          if (this.stateTimer <= 0) {
            this.subStep = 1; this.stateTimer = 0.58;
            this.vx = this.facing * 690;
            if (sfx) sfx.bossVoid();
            if (effects) effects.spawnSmoke(cx, this.floorY, 4, { color: 0xb89ad8, size: 46 });
          }
        } else {
          this.attackHitbox = { x: this.x - 10, y: this.y + 8, w: this.w + 20, h: this.h - 8 };
          if (effects && Math.random() < 0.6 && this.rig) {
            effects.spawnAfterimage(this.x, this.y, this.w, this.h, this.facing, 0xc460ff, this.rig.getCurrentSnapshot());
          }
          this.slideTentacleTimer -= dt;
          if (this.slideTentacleTimer <= 0) {
            this.slideTentacleTimer = 0.095;
            this._spawnSpike(cx - 16, 32, 124, 0.24, 0.5);
          }
          if (this.stateTimer <= 0 || this.x <= this.arenaLeft + 8 || this.x + this.w >= this.arenaRight - 8) {
            this.vx *= 0.25; this.state = 'idle'; this.stateTimer = 0.52 * cadenceMult;
          }
        }
        this._applyPhysics(dt);
      } else if (this.state === 'spinningJumpDive') {
        if (this.subStep === 0) {
          this.vy += SG.CONST.GRAVITY * 0.85 * dt;
          this.x += this.vx * dt; this.y += this.vy * dt;
          this.attackHitbox = { x: this.x - 14, y: this.y - 10, w: this.w + 28, h: this.h + 18 };
          this.stateTimer -= dt;
          if (this.stateTimer <= 0 || this.vy >= -40) { this.subStep = 1; this.stateTimer = 0.20; this.vx = 0; this.vy = 0; }
        } else if (this.subStep === 1) {
          this.facing = pcx >= cx ? 1 : -1;
          this.stateTimer -= dt;
          if (this.stateTimer <= 0) {
            this.subStep = 2;
            const ang = Math.atan2(pcy - cy, pcx - cx);
            this.vx = Math.cos(ang) * 760;
            this.vy = Math.max(240, Math.sin(ang) * 760);
            this.stateTimer = 0.7;
            if (sfx) sfx.slash();
            if (effects) effects.spawnSlashArc(cx, cy, this.facing, (ang * 180) / Math.PI, 72, 0xffcf56, true);
          }
        } else {
          this.x += this.vx * dt; this.y += this.vy * dt;
          this.attackHitbox = { x: this.x - 10, y: this.y - 4, w: this.w + 20, h: this.h + 10 };
          if (effects && Math.random() < 0.65 && this.rig) {
            effects.spawnAfterimage(this.x, this.y, this.w, this.h, this.facing, 0xff7098, this.rig.getCurrentSnapshot());
          }
          if (this.y + this.h >= this.floorY) {
            this.y = this.floorY - this.h; this.vy = 0; this.vx *= 0.35;
            if (effects) {
              effects.addShake(7, 0.18);
              effects.spawnAnimFx('fx_fire_bomb', cx, this.floorY - 26, { scale: 2.0, startFrame: 8, duration: 0.38, additive: true });
              effects.spawnDebris(cx, this.floorY - 4, 6, { color: 0x7c6e96, speedMax: 280 });
              effects.spawnSparks(cx, this.floorY, 14, { color: 0xffcf56 });
            }
            this.state = 'idle'; this.stateTimer = 0.45 * cadenceMult;
          }
        }
        this._clampArena();
      } else if (this.state === 'diveEmerge') {
        this.stateTimer -= dt;
        if (this.subStep === 0) {
          this.vx = 0;
          if (this.stateTimer <= 0) {
            if (effects) effects.spawnAnimFx('fx_ghost_vanish', cx, cy, { scale: 2.3, duration: 0.36, tint: 0xb870ff });
            this.visible = false; this.subStep = 1;
            const offset = (Math.random() < 0.5 ? -1 : 1) * (145 + Math.random() * 85);
            this.diveTargetX = SG.clamp(pcx + offset, this.arenaLeft + 60, this.arenaRight - 60);
            this.stateTimer = 0.46 * cadenceMult;
            if (sfx) sfx.bossVoid();
          }
        } else if (this.subStep === 1) {
          if (this.stateTimer <= 0) {
            this.x = this.diveTargetX - this.w / 2; this.y = this.floorY - this.h;
            this.visible = true; this.facing = pcx >= this.diveTargetX ? 1 : -1;
            this.vy = -340; this.vx = this.facing * 90;
            this.subStep = 2; this.stateTimer = 0.35;
            if (effects) {
              effects.spawnAnimFx('fx_dark_bolt', this.diveTargetX, this.floorY + 6, { scale: 2.3, anchorY: 1, startFrame: 4, duration: 0.4, additive: true });
              effects.spawnRing(this.diveTargetX, this.floorY - 12, 76, 0xc878ff, 0.28);
              effects.spawnDebris(this.diveTargetX, this.floorY - 4, 5, { color: 0x7a6c94, speedMax: 240 });
            }
          }
        } else {
          this._applyPhysics(dt);
          if (this.y + this.h >= this.floorY && this.stateTimer <= 0) { this.state = 'idle'; this.stateTimer = 0.3 * cadenceMult; }
        }
      } else if (this.state === 'parryStance') {
        this.vx *= 0.8; this.facing = pcx >= cx ? 1 : -1;
        this._applyPhysics(dt);
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) { this.state = 'idle'; this.stateTimer = 0.3 * cadenceMult; }
      } else if (this.state === 'parryCounterThrust') {
        this.stateTimer -= dt;
        this.vx = this.facing * 590;
        this.attackHitbox = { x: this.facing > 0 ? this.x + this.w - 6 : this.x - 86, y: this.y, w: 92, h: this.h };
        this._applyPhysics(dt);
        if (this.stateTimer <= 0) { this.vx = 0; this.state = 'idle'; this.stateTimer = 0.45; }
      } else if (this.state === 'parryCounterBlink') {
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          const behindDir = player.facing;
          this.x = SG.clamp(pcx - behindDir * 110 - this.w / 2, this.arenaLeft + 20, this.arenaRight - this.w - 20);
          this.y = Math.max(1660, pcy - 145);
          this.facing = pcx >= this.x + this.w / 2 ? 1 : -1;
          const ang = Math.atan2(pcy - (this.y + this.h / 2), pcx - (this.x + this.w / 2));
          this.vx = Math.cos(ang) * 760; this.vy = Math.sin(ang) * 760;
          this.subStep = 1; this.stateTimer = 0.45;
          if (effects) effects.spawnAnimFx('fx_ghost_appear', this.x + this.w / 2, this.y + this.h / 2, { scale: 2.2, duration: 0.28, tint: 0xffe08a });
          if (sfx) sfx.slash();
        } else if (this.subStep === 1) {
          this.x += this.vx * dt; this.y += this.vy * dt;
          this.attackHitbox = { x: this.x - 12, y: this.y - 8, w: this.w + 24, h: this.h + 16 };
          if (this.y + this.h >= this.floorY || this.stateTimer <= 0) {
            this.y = Math.min(this.y, this.floorY - this.h); this.vx = 0; this.vy = 0;
            this.state = 'idle'; this.stateTimer = 0.45;
          }
          this._clampArena();
        }
      } else if (this.state === 'groundTentacles') {
        this.vx *= 0.8; this._applyPhysics(dt);
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          this.subStep = 1; this.stateTimer = 0.65;
          if (sfx) sfx.bossVoid();
          if (effects) {
            effects.addShake(6, 0.25);
            effects.spawnDebris(pcx, this.floorY - 6, 4, { color: 0x807298, speedMax: 220 });
          }
          [pcx, pcx - 120, pcx + 120].forEach((tx, idx) => {
            const clampedX = SG.clamp(tx - 20, this.arenaLeft + 20, this.arenaRight - 60);
            this._spawnSpike(clampedX, 40, 168, 0.48 + idx * 0.14, 0.56);
          });
        } else if (this.subStep === 1 && this.stateTimer <= 0) {
          this.state = 'idle'; this.stateTimer = 0.55 * cadenceMult;
        }
      } else if (this.state === 'voidBlobs') {
        this.vy += SG.CONST.GRAVITY * dt;
        this.x += this.vx * dt; this.y += this.vy * dt;
        this._clampArena();
        this.stateTimer -= dt;
        if (this.subStep === 0 && (this.stateTimer <= 0 || this.vy >= 0)) {
          this.subStep = 1; this.vx = 0;
          if (sfx) sfx.bossVoid();
          const gTex = this.assets && this.assets.textures ? this.assets.textures.vfx_glow : null;
          for (const side of [-1, 1]) {
            for (let k = 1; k <= 3; k++) {
              spawnProjectile(
                new SG.Projectile(cx, cy - 10, side * (120 + k * 115), -210 - k * 45, {
                  radius: 10, gravity: 960, color: 0xff6838, coreColor: 0xfff0b8, useRawFire: true, deflectable: false, isVoidBlob: true, glowTex: gTex
                })
              );
            }
          }
        }
        if (this.y + this.h >= this.floorY) {
          this.y = this.floorY - this.h; this.vy = 0;
          this.state = 'idle'; this.stateTimer = 0.55 * cadenceMult;
        }
      } else if (this.state === 'voidOrchestra') {
        this.vx *= 0.85; this._applyPhysics(dt);
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          this.subStep = 1; this.stateTimer = 0.72;
          if (sfx) sfx.bossVoid();
          [{ dx: -185, dy: -180 }, { dx: 0, dy: -230 }, { dx: 185, dy: -180 }].forEach((o, i) => {
            const ox = SG.clamp(cx + o.dx, this.arenaLeft + 60, this.arenaRight - 60);
            const oy = Math.max(1700, this.floorY + o.dy);
            this._spawnOrb(ox, oy, 0.58 + i * 0.18);
          });
        } else if (this.subStep === 1 && this.stateTimer <= 0) {
          this.state = 'idle'; this.stateTimer = 0.55 * cadenceMult;
        }
      } else if (this.state === 'giantVoidWave') {
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          const spawnLeft = pcx > 6750;
          this.x = spawnLeft ? this.arenaLeft + 24 : this.arenaRight - this.w - 24;
          this.y = this.floorY - this.h;
          this.facing = spawnLeft ? 1 : -1;
          this.subStep = 1; this.stateTimer = 0.62;
          if (sfx) sfx.bossScream();
          if (effects) effects.spawnRing(this.x + this.w / 2, cy, 108, 0xff9a44, 0.45);
        } else if (this.subStep === 1 && this.stateTimer <= 0) {
          this.subStep = 2; this.stateTimer = 0.55;
          if (sfx) sfx.bossWave();
          if (postFx) postFx.triggerShockwave(0.5, 0.6, 1.3, 0.9);
          if (effects) effects.addShake(10, 0.45);
          const dir = this.facing;
          const startX = dir > 0 ? this.arenaLeft + 10 : this.arenaRight - 110;
          this._spawnWave(startX, dir);
        } else if (this.subStep === 2 && this.stateTimer <= 0) {
          this.state = 'idle'; this.stateTimer = 0.65;
        }
      } else if (this.state === 'lostMoulinet') {
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          this.subStep = 1; this.stateTimer = 0.66;
          const baseX = SG.clamp(pcx, this.arenaLeft + 200, this.arenaRight - 200);
          [
            { x1: baseX - 250, y1: this.floorY - 230, x2: baseX + 250, y2: this.floorY - 20 },
            { x1: baseX + 250, y1: this.floorY - 230, x2: baseX - 250, y2: this.floorY - 20 },
            { x1: this.arenaLeft + 80, y1: this.floorY - 62, x2: this.arenaRight - 80, y2: this.floorY - 62 }
          ].forEach((l) => this._spawnGridSlash(l.x1, l.y1, l.x2, l.y2, 0.64, 0.24));
          if (sfx) sfx.bossVoid();
        } else if (this.subStep === 1 && this.stateTimer <= 0) {
          this.x = SG.clamp(pcx - this.w / 2, this.arenaLeft + 40, this.arenaRight - this.w - 40);
          this.y = this.floorY - this.h;
          this.subStep = 2; this.stateTimer = 0.35;
          if (sfx) sfx.slash();
          if (effects) {
            effects.addShake(9, 0.25);
            effects.spawnAnimFx('fx_lightning', this.x + this.w / 2, this.floorY + 6, { scale: 2.8, anchorY: 1, duration: 0.45, additive: true });
            effects.spawnHitFlare(this.x + this.w / 2, this.floorY - 24, 0xffcf56, 160);
            effects.spawnRing(this.x + this.w / 2, this.floorY - 20, 130, 0x56dcff, 0.34);
          }
        } else if (this.subStep === 2 && this.stateTimer <= 0) {
          this.state = 'idle'; this.stateTimer = 0.6;
        }
      }

      this._syncPixi(dt);
    }

    _updateHazards(dt, player, spawnProjectile, projectiles, effects, sfx) {
      // Burning blobs hitting the floor explode into animated Fire-bomb + roaring hellfire pools!
      for (const pr of projectiles) {
        if (pr.isVoidBlob && pr.y + pr.radius >= this.floorY - 4) {
          pr.dead = true;
          const px = SG.clamp(pr.x - 40, this.arenaLeft + 8, this.arenaRight - 88);
          const glow = this._sprite('vfx_glow', true);
          if (glow) { glow.position.set(px + 40, this.floorY - 4); glow.width = 148; glow.height = 46; glow.tint = 0xff7030; }
          const sprite = this._frameSprite('fx_hell_fire', true, 1);
          if (sprite) { sprite.position.set(px + 40, this.floorY + 6); sprite.scale.set(0.65, 0.52); sprite.alpha = 0.85; }
          this.voidPools.push({ x: px, y: this.floorY - 14, w: 80, h: 14, timer: 2.6, maxTimer: 2.6, glow, sprite, frames: this._frames('fx_hell_fire') });
          if (effects) {
            effects.spawnAnimFx('fx_fire_bomb', pr.x, this.floorY - 18, { scale: 1.35, startFrame: 7, duration: 0.34, additive: true });
            effects.spawnSparks(pr.x, this.floorY - 6, 8, { color: 0xffa040, angleMin: -Math.PI, angleMax: 0 });
            effects.spawnRing(pr.x, this.floorY - 4, 46, 0xff8a3c, 0.3, 0.32);
          }
        }
      }

      for (let i = this.tentacles.length - 1; i >= 0; i--) {
        const t = this.tentacles[i];
        const cx = t.x + t.w / 2;
        if (t.warnTimer > 0) {
          t.warnTimer -= dt;
          const prog = 1 - t.warnTimer / Math.max(0.01, t.warnMax);
          if (t.rune) {
            t.rune.alpha = 0.35 + 0.55 * prog + 0.1 * Math.sin(this.animTime * 30);
            t.rune.rotation += dt * (2 + prog * 6);
            t.rune.width = t.w * (2.0 + prog * 1.2); t.rune.height = t.rune.width * 0.3;
          }
          if (effects && Math.random() < 0.35) {
            effects.spawnParticles(cx + (Math.random() - 0.5) * t.w * 1.6, this.floorY - 2, 1, {
              color: 0xd888ff, speedMin: 30, speedMax: 90, angleMin: -Math.PI * 0.6, angleMax: -Math.PI * 0.4, gravity: -60, lifeMin: 0.25, lifeMax: 0.45
            });
          }
        } else {
          if (!t.erupted) {
            t.erupted = true;
            if (t.sprite) t.sprite.visible = true;
            if (t.glow) t.glow.visible = true;
            if (effects) {
              effects.spawnDebris(cx, this.floorY - 4, 4, { color: 0x7a6c94, speedMin: 200, speedMax: 380, angleMin: -Math.PI * 0.75, angleMax: -Math.PI * 0.25 });
              effects.spawnEmbers(cx, this.floorY - 10, 6, { color: [0xd888ff, 0xffcf56, 0xffffff], speedMin: 180, speedMax: 360, angleMin: -Math.PI * 0.62, angleMax: -Math.PI * 0.38 });
              effects.spawnRing(cx, this.floorY - 4, 52, 0xd888ff, 0.3, 0.3);
              effects.spawnHitFlare(cx, this.floorY - 10, 0xffe4ff, 88);
            }
          }
          t.activeTimer -= dt;
          t.h = Math.min(t.maxH, t.h + 1500 * dt);
          const prog = 1 - Math.max(0, t.activeTimer) / Math.max(0.01, t.activeMax);
          const lifeT = SG.clamp(t.activeTimer * 3.5, 0, 1);
          if (t.sprite && t.frames) {
            const fi = Math.min(t.frames.length - 1, Math.floor(prog * t.frames.length));
            if (t.sprite.texture !== t.frames[fi]) t.sprite.texture = t.frames[fi];
            t.sprite.alpha = Math.min(1, lifeT * 1.4);
          }
          if (t.glow) { t.glow.height = t.h * 1.5; t.glow.width = t.w * 3.2; t.glow.alpha = 0.65 * lifeT; }
          if (t.rune) { t.rune.alpha = 0.8 * lifeT; t.rune.rotation += dt * 8; }
          const box = { x: t.x, y: t.y - t.h, w: t.w, h: t.h };
          if (SG.rectsOverlap(player.getRect(), box)) player.takeDamage(1, cx, effects, sfx);
          if (t.activeTimer <= 0) {
            if (effects) effects.spawnSparkles(cx, this.floorY - t.h * 0.55, 3, { color: [0xffffff, 0xc9a2ff] });
            this._detachItem(t);
            this.tentacles.splice(i, 1);
          }
        }
      }

      for (let i = this.voidPools.length - 1; i >= 0; i--) {
        const p = this.voidPools[i];
        p.timer -= dt;
        const k = SG.clamp(p.timer / 0.5, 0, 1);
        if (p.glow) p.glow.alpha = (0.62 + 0.15 * Math.sin(this.animTime * 12 + p.x)) * k;
        if (p.sprite && p.frames) {
          const fi = 1 + (Math.floor(this.animTime * 11 + p.x) % 3); // frames 1..3 lively fire cycle
          if (p.sprite.texture !== p.frames[fi]) p.sprite.texture = p.frames[fi];
          p.sprite.alpha = 0.85 * k;
        }
        if (effects && Math.random() < 0.18) {
          effects.spawnEmbers(p.x + Math.random() * p.w, p.y + 4, 1, { speedMin: 30, speedMax: 90, lifeMin: 0.4, lifeMax: 0.8 });
        }
        if (SG.rectsOverlap(player.getRect(), p)) player.takeDamage(1, p.x + p.w / 2, effects, sfx);
        if (p.timer <= 0) { this._detachItem(p); this.voidPools.splice(i, 1); }
      }

      const pcx = player.x + player.w / 2, pcy = player.y + player.h / 2;
      for (let i = this.orbs.length - 1; i >= 0; i--) {
        const o = this.orbs[i];
        o.lockTimer -= dt;
        const prog = 1 - o.lockTimer / Math.max(0.01, o.lockMax);
        if (o.sprite) {
          o.sprite.rotation += dt * (3 + prog * 7);
          const sc = 86 * (1.12 - prog * 0.36);
          o.sprite.width = sc; o.sprite.height = sc;
        }
        if (o.core && o.frames) {
          const fi = Math.floor(this.animTime * 16 + i) % o.frames.length;
          if (o.core.texture !== o.frames[fi]) o.core.texture = o.frames[fi];
          const cs = 1.4 + prog * 0.85;
          o.core.scale.set(cs, cs);
        }
        if (o.glow) o.glow.alpha = 0.55 + prog * 0.4;
        if (effects && Math.random() < 0.4) effects.spawnChargeIn(o.x, o.y, 54, 1, 0xffd27a, 0.3);
        if (o.lockTimer <= 0 && !o.fired) {
          o.fired = true;
          const ang = Math.atan2(pcy - o.y, pcx - o.x);
          spawnProjectile(new SG.Projectile(o.x, o.y, Math.cos(ang) * 475, Math.sin(ang) * 475, {
            radius: 9, color: 0xffb84a, coreColor: 0xfff5d4, useRawFire: true, deflectable: true
          }));
          if (sfx) sfx.enemyShoot();
          if (effects) effects.spawnBurst(o.x, o.y, { color: 0xffcf56, accent: 0xffffff, size: 0.82 });
          this._detachItem(o);
          this.orbs.splice(i, 1);
        }
      }

      for (let i = this.waves.length - 1; i >= 0; i--) {
        const wv = this.waves[i];
        wv.life -= dt; wv.age += dt; wv.x += wv.vx * dt;
        const bx = wv.x + wv.w / 2;
        const rise = SG.clamp(wv.age / 0.16, 0, 1);
        const fi = wv.frames ? (1 + (Math.floor(wv.age * 13) % 3)) : 0;
        if (wv.sprite && wv.frames) {
          if (wv.sprite.texture !== wv.frames[fi]) wv.sprite.texture = wv.frames[fi];
          wv.sprite.position.set(bx - wv.dir * 8, this.floorY + 12);
          wv.sprite.scale.y = 2.35 * rise;
        }
        if (wv.core2 && wv.frames) {
          const fi2 = 1 + ((fi + 1) % 3);
          if (wv.core2.texture !== wv.frames[fi2]) wv.core2.texture = wv.frames[fi2];
          wv.core2.position.set(bx + wv.dir * 12, this.floorY + 8);
          wv.core2.scale.y = 1.85 * rise;
        }
        if (wv.glow) wv.glow.position.set(bx, this.floorY - 12);
        if (effects) {
          if (Math.random() < 0.8) {
            effects.spawnEmbers(bx - wv.dir * 20, this.floorY - Math.random() * 165 * rise, 1, {
              color: [0xffcf56, 0xc978ff, 0xff7038], speedMin: 40, speedMax: 140,
              angleMin: wv.dir > 0 ? Math.PI * 0.85 : -Math.PI * 0.15,
              angleMax: wv.dir > 0 ? Math.PI * 1.15 : Math.PI * 0.15, gravity: -80, lifeMin: 0.4, lifeMax: 0.7
            });
          }
          if (Math.random() < 0.35) {
            effects.spawnSparks(bx + wv.dir * 30, this.floorY - 4, 1, { color: 0xffd27a, angleMin: -Math.PI * 0.9, angleMax: -Math.PI * 0.1, speedMin: 120, speedMax: 260 });
          }
        }
        if (SG.rectsOverlap(player.getRect(), wv)) player.takeDamage(1, bx, effects, sfx);
        if (wv.life <= 0 || wv.x > this.arenaRight + 60 || wv.x + wv.w < this.arenaLeft - 60) {
          this._detachItem(wv);
          this.waves.splice(i, 1);
        }
      }

      for (let i = this.gridSlashes.length - 1; i >= 0; i--) {
        const gs = this.gridSlashes[i];
        if (gs.warnTimer > 0) {
          gs.warnTimer -= dt;
          const prog = 1 - gs.warnTimer / Math.max(0.01, gs.warnMax);
          for (const r of [gs.rune, gs.glow]) { if (r) { r.rotation += dt * 6; r.alpha = 0.4 + 0.6 * prog; } }
        } else {
          gs.activeTimer -= dt;
          if (!gs.fired) {
            gs.fired = true;
            if (gs.sprite) gs.sprite.visible = true;
            if (gs.core) gs.core.visible = true;
            if (effects) {
              for (let k = 0; k <= 6; k++) {
                const t = k / 6;
                const px = gs.x1 + (gs.x2 - gs.x1) * t, py = gs.y1 + (gs.y2 - gs.y1) * t;
                effects.spawnSparks(px, py, 2, { color: 0xffe08a, speedMin: 120, speedMax: 300 });
                if (k % 2 === 0) effects.spawnSparkles(px, py, 1, { color: [0xffffff, 0xc978ff] });
              }
              effects.spawnHitFlare((gs.x1 + gs.x2) / 2, (gs.y1 + gs.y2) / 2, 0xfff0be, 170);
            }
          }
          const k = SG.clamp(gs.activeTimer / Math.max(0.01, gs.activeMax), 0, 1);
          if (gs.sprite) { gs.sprite.alpha = k; gs.sprite.height = 68 * (0.6 + 0.4 * k); }
          if (gs.core) { gs.core.alpha = k; gs.core.height = 20 * (0.5 + 0.5 * k); }
          for (const r of [gs.rune, gs.glow]) { if (r) r.alpha = k; }
          if (this._lineIntersectsRect(gs.x1, gs.y1, gs.x2, gs.y2, player.getRect(), 15)) {
            player.takeDamage(1, (gs.x1 + gs.x2) / 2, effects, sfx);
          }
          if (gs.activeTimer <= 0) {
            this._detachItem(gs);
            this.gridSlashes.splice(i, 1);
          }
        }
      }
    }

    _lineIntersectsRect(x1, y1, x2, y2, rect, thickness) {
      const steps = 16;
      for (let i = 0; i <= steps; i++) {
        const t = i / steps;
        const px = x1 + (x2 - x1) * t, py = y1 + (y2 - y1) * t;
        if (px >= rect.x - thickness && px <= rect.x + rect.w + thickness && py >= rect.y - thickness && py <= rect.y + rect.h + thickness) return true;
      }
      return false;
    }

    _applyPhysics(dt) {
      this.vy = Math.min(SG.CONST.MAX_FALL_SPEED, this.vy + SG.CONST.GRAVITY * dt);
      this.x += this.vx * dt; this.y += this.vy * dt;
      if (this.y + this.h >= this.floorY) { this.y = this.floorY - this.h; this.vy = 0; }
      this._clampArena();
    }

    _clampArena() {
      this.x = SG.clamp(this.x, this.arenaLeft + 10, this.arenaRight - this.w - 10);
      if (this.y < 1640) this.y = 1640;
      if (this.y + this.h > this.floorY) { this.y = this.floorY - this.h; this.vy = 0; }
    }

    _syncPixi(dt) {
      const g = this.hazardGfx;
      g.clear();

      for (const p of this.voidPools) {
        const k = SG.clamp(p.timer / 0.5, 0, 1);
        if (!p.sprite) {
          g.beginFill(0x522248, 0.9 * k); g.drawRect(p.x, p.y, p.w, p.h); g.endFill();
        }
        g.beginFill(0xff9c42, 0.8 * k); g.drawRect(p.x + 6, p.y + 8, p.w - 12, 4); g.endFill();
      }
      for (const t of this.tentacles) {
        if (t.warnTimer > 0 && !t.rune) {
          const pulse = 0.5 + 0.4 * Math.sin(this.animTime * 28);
          g.beginFill(0xd888ff, pulse * 0.45); g.lineStyle(2.5, 0xff8038, pulse);
          g.drawEllipse(t.x + t.w / 2, t.y - 4, t.w * 0.85, 9); g.endFill(); g.lineStyle(0);
        }
      }
      for (const gs of this.gridSlashes) {
        if (gs.warnTimer > 0) {
          const prog = 1 - gs.warnTimer / Math.max(0.01, gs.warnMax || 1);
          const pulse = 0.45 + 0.35 * Math.sin(this.animTime * 26);
          g.lineStyle(6, 0xc860ff, 0.18 + 0.22 * prog); g.moveTo(gs.x1, gs.y1); g.lineTo(gs.x2, gs.y2);
          g.lineStyle(2, 0xfff0be, pulse); g.moveTo(gs.x1, gs.y1); g.lineTo(gs.x2, gs.y2);
          g.lineStyle(0);
          for (let k = 0; k < 3; k++) {
            const t = ((this.animTime * 1.6 + k / 3) % 1);
            g.beginFill(0xfff6d8, 0.92);
            g.drawRect(gs.x1 + (gs.x2 - gs.x1) * t - 2.5, gs.y1 + (gs.y2 - gs.y1) * t - 2.5, 5, 5);
            g.endFill();
          }
        }
      }
      if (this.state === 'diveEmerge' && this.subStep === 1) {
        const r = 42 + Math.sin(this.animTime * 30) * 6;
        g.lineStyle(3, 0xf0cf86, 0.92); g.drawEllipse(this.diveTargetX, this.floorY - 4, r, 9);
        g.lineStyle(1.5, 0xc978ff, 0.8); g.drawEllipse(this.diveTargetX, this.floorY - 4, r * 1.4, 13);
        g.lineStyle(0);
        if (this.fx && Math.random() < 0.6) {
          this.fx.spawnParticles(this.diveTargetX + (Math.random() - 0.5) * 70, this.floorY - 4, 1, {
            color: [0xffd27a, 0xc978ff], speedMin: 40, speedMax: 120, angleMin: -Math.PI * 0.6, angleMax: -Math.PI * 0.4, gravity: -40
          });
        }
      }

      const bcx = this.x + this.w / 2, bcy = this.y + this.h / 2;
      const shieldOn = this.visible && !this.defeated && !this.dying && this.state === 'parryStance';
      if (this.parryShieldSprite) {
        this.parryShieldSprite.visible = shieldOn;
        if (shieldOn) {
          this.parryShieldSprite.position.set(bcx, bcy - 18);
          this.parryShieldSprite.rotation += dt * 5.2;
          this.parryShieldSprite.alpha = 0.75 + 0.25 * Math.sin(this.animTime * 16);
        }
      }
      if (this.parryGlow) {
        this.parryGlow.visible = shieldOn;
        if (shieldOn) { this.parryGlow.position.set(bcx, bcy - 18); this.parryGlow.width = 180; this.parryGlow.height = 180; this.parryGlow.alpha = 0.45; }
      }

      if (this.auraSprite) {
        const on = this.visible && !this.defeated && !this.dying && (this.active || this.state === 'dormant');
        this.auraSprite.position.set(bcx, bcy - 28);
        this.auraSprite.width = 220;
        this.auraSprite.height = 240;
        this.auraSprite.tint = this.phase >= 3 ? 0xffb84a : this.phase === 2 ? 0xc860ff : 0x52dcff;
        const target = on ? (this.active ? 0.36 + 0.08 * Math.sin(this.animTime * 4) : 0.22) : 0;
        this.auraSprite.alpha += (target - this.auraSprite.alpha) * Math.min(1, dt * 6);
      }
      if (this.fx && this.active && this.visible && !this.defeated && !this.dying) {
        this.auraTimer -= dt;
        if (this.auraTimer <= 0) {
          this.auraTimer = this.phase >= 3 ? 0.05 : this.phase === 2 ? 0.1 : 0.18;
          this.fx.spawnEmbers(bcx + (Math.random() - 0.5) * 80, this.y + this.h, 1, {
            color: this.phase >= 3 ? [0xffcf56, 0xff7040] : [0x52dcff, 0xc878ff], speedMin: 30, speedMax: 90,
            angleMin: -Math.PI * 0.6, angleMax: -Math.PI * 0.4, gravity: -50, lifeMin: 0.6, lifeMax: 1.1
          });
        }
      }

      if (this.rig) {
        this.rig.root.visible = this.visible && !this.defeated;
        this.rig.extraOffsetX = 0;
        this.rig.extraOffsetY = 0;
        this.rig.extraScaleX = 1;
        this.rig.extraScaleY = 1;
        this.rig.spriteAlpha = 1;
        this.rig.setFacing(this.facing);
        let anim = 'idle';
        if (this.state === 'phaseScream' || this.state === 'intro') anim = 'scream';
        else if (this.state === 'tripleSlash' || this.state === 'parryCounterThrust') anim = 'tripleSlash';
        else if (this.state === 'slidingCharge') anim = 'slidingCharge';
        else if (this.state === 'spinningJumpDive' && this.subStep === 0) anim = 'spinJump';
        else if (this.state === 'spinningJumpDive' || this.state === 'parryCounterBlink') anim = 'dive';
        else if (this.state === 'parryStance') anim = 'parry';
        else if (this.state === 'groundTentacles' || this.state === 'voidOrchestra' || this.state === 'giantVoidWave' || this.state === 'lostMoulinet') anim = 'castVoid';

        this.rig.play(anim, 0.06);
        this.rig.setTint(this.hurtFlash > 0 ? 0xffb8c4 : this.phase >= 3 ? 0xffe8c8 : 0xffffff);
        this.rig.update(dt);
        this.rig.placeAt(bcx, bcy);
      }
    }
  }

  SG.VoidReaverBoss = VoidReaverBoss;
})(window);
