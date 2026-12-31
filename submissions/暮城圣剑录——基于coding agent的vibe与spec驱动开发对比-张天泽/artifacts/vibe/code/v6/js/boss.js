(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class VoidReaverBoss {
    constructor(assets) {
      this.name = '虚空掠夺者';
      this.subName = 'ECLIPSE ARCHMAGE · VOID REAVER';
      this.assets = assets;

      this.w = 38;
      this.h = 58;
      this.maxHp = 560;
      this.hp = this.maxHp;
      this.phase = 1;
      this.active = false;
      this.defeated = false;

      this.arenaLeft = SG.CONST.BOSS_ARENA_LEFT;
      this.arenaRight = SG.CONST.BOSS_ARENA_RIGHT;
      this.floorY = SG.CONST.BOSS_FLOOR_Y;

      this.x = 7100;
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

      this.parryShieldSprite = null;
      if (assets && assets.textures && assets.textures.vfx_rune_circle) {
        this.parryShieldSprite = new PIXI.Sprite(assets.textures.vfx_rune_circle);
        this.parryShieldSprite.anchor.set(0.5, 0.5);
        this.parryShieldSprite.width = 108;
        this.parryShieldSprite.height = 108;
        this.parryShieldSprite.tint = 0xf4dca6;
        this.parryShieldSprite.visible = false;
        if (PIXI.BLEND_MODES) this.parryShieldSprite.blendMode = PIXI.BLEND_MODES.ADD;
        this.vfxSpriteLayer.addChild(this.parryShieldSprite);
      }

      this.rig = assets ? SG.createBossRig(assets) : null;
      this.container = this.rig ? this.rig.root : new PIXI.Container();
    }

    _clearHazardSprites() {
      const detach = (arr) => {
        for (const item of arr) {
          if (item.sprite && item.sprite.parent) item.sprite.parent.removeChild(item.sprite);
          if (item.glow && item.glow.parent) item.glow.parent.removeChild(item.glow);
        }
        arr.length = 0;
      };
      detach(this.tentacles);
      detach(this.orbs);
      detach(this.waves);
      detach(this.gridSlashes);
      this.voidPools.length = 0;
      if (this.parryShieldSprite) this.parryShieldSprite.visible = false;
      this.hazardGfx.clear();
    }

    reset() {
      this.hp = this.maxHp;
      this.phase = 1;
      this.active = false;
      this.defeated = false;
      this.x = 7100;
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
        this.rig.play('idle', 0.01, true);
        this.rig.root.visible = true;
        this.rig.root.position.set(this.x + this.w / 2, this.y + this.h / 2);
      }
    }

    activate(sfx, effects) {
      if (this.active || this.defeated) return;
      this.active = true;
      this.state = 'intro';
      this.stateTimer = 0.85;
      if (this.rig) this.rig.play('scream', 0.05, true);
      if (sfx) sfx.bossScream();
      if (effects) {
        effects.addShake(9, 0.45);
        effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 160, 0xf4dca6, 0.48);
      }
    }

    getRect() {
      if (!this.visible) return { x: -9999, y: -9999, w: 0, h: 0 };
      return { x: this.x, y: this.y, w: this.w, h: this.h };
    }

    _spawnSpike(x, w, maxH, warnTimer, activeTimer) {
      let sprite = null;
      const tex = this.assets && this.assets.textures && this.assets.textures.vfx_void_spike;
      if (tex && tex.width > 1) {
        sprite = new PIXI.Sprite(tex);
        sprite.anchor.set(0.5, 1);
        sprite.position.set(x + w / 2, this.floorY);
        sprite.width = w * 1.5;
        sprite.height = 4;
        sprite.visible = false;
        this.vfxSpriteLayer.addChild(sprite);
      }
      this.tentacles.push({ x, y: this.floorY, w, h: 0, maxH, warnTimer, activeTimer, sprite });
    }

    _spawnWave(startX, dir) {
      let sprite = null;
      const tex = this.assets && this.assets.textures && this.assets.textures.vfx_void_wave;
      if (tex && tex.width > 1) {
        sprite = new PIXI.Sprite(tex);
        sprite.anchor.set(0.5, 1);
        sprite.width = 148;
        sprite.height = 185;
        sprite.scale.x = Math.abs(sprite.scale.x) * (dir >= 0 ? 1 : -1);
        sprite.position.set(startX + 50, this.floorY);
        if (PIXI.BLEND_MODES) sprite.blendMode = PIXI.BLEND_MODES.ADD;
        this.vfxSpriteLayer.addChild(sprite);
      }
      this.waves.push({
        x: startX, y: this.floorY - 160, w: 98, h: 160,
        vx: dir * 515, life: 2.8, sprite
      });
    }

    _spawnOrb(ox, oy, lockTimer) {
      let sprite = null, glow = null;
      const tex = this.assets && this.assets.textures && this.assets.textures.vfx_rune_circle;
      const gTex = this.assets && this.assets.textures && this.assets.textures.vfx_glow;
      if (gTex && gTex.width > 1) {
        glow = new PIXI.Sprite(gTex);
        glow.anchor.set(0.5, 0.5);
        glow.width = 96; glow.height = 96;
        glow.tint = 0xffcf56; glow.alpha = 0.72;
        if (PIXI.BLEND_MODES) glow.blendMode = PIXI.BLEND_MODES.ADD;
        glow.position.set(ox, oy);
        this.vfxSpriteLayer.addChild(glow);
      }
      if (tex && tex.width > 1) {
        sprite = new PIXI.Sprite(tex);
        sprite.anchor.set(0.5, 0.5);
        sprite.width = 68; sprite.height = 68;
        sprite.tint = 0xffcf56;
        sprite.position.set(ox, oy);
        if (PIXI.BLEND_MODES) sprite.blendMode = PIXI.BLEND_MODES.ADD;
        this.vfxSpriteLayer.addChild(sprite);
      }
      this.orbs.push({ x: ox, y: oy, lockTimer, fired: false, sprite, glow });
    }

    _spawnGridSlash(x1, y1, x2, y2, warnTimer, activeTimer) {
      let sprite = null;
      const tex = this.assets && this.assets.textures && this.assets.textures.vfx_slash_arc;
      if (tex && tex.width > 1) {
        sprite = new PIXI.Sprite(tex);
        sprite.anchor.set(0.5, 0.5);
        sprite.position.set((x1 + x2) / 2, (y1 + y2) / 2);
        sprite.width = Math.hypot(x2 - x1, y2 - y1) * 1.05;
        sprite.height = 64;
        sprite.rotation = Math.atan2(y2 - y1, x2 - x1);
        sprite.tint = 0xffcf56;
        sprite.visible = false;
        if (PIXI.BLEND_MODES) sprite.blendMode = PIXI.BLEND_MODES.ADD;
        this.vfxSpriteLayer.addChild(sprite);
      }
      this.gridSlashes.push({ x1, y1, x2, y2, warnTimer, activeTimer, sprite });
    }

    receiveSlash(dmg, player, effects, sfx, postFx) {
      if (!this.active || this.defeated || !this.visible) return 'ignored';

      if (this.state === 'parryStance' && !this.parryTriggered) {
        this.parryTriggered = true;
        if (sfx) sfx.parry();
        if (effects) {
          effects.addHitStop(0.08);
          effects.addShake(8, 0.22);
          effects.spawnHitFlare(this.x + this.w / 2, this.y + this.h / 2, 0xffe478, 160);
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 82, 0xf4dca6, 0.24);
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
        effects.spawnHitFlare(this.x + this.w / 2, this.y + this.h / 2, 0xfff2b2, 110);
        effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 12, { color: 0x42c8ff });
      }

      const ratio = this.hp / this.maxHp;
      if (this.phase === 1 && ratio <= 0.66 && this.hp > 0) {
        this.phase = 2; this.phaseTransitionQueue.push(2);
      } else if (this.phase < 3 && ratio <= 0.33 && this.hp > 0) {
        this.phase = 3; this.phaseTransitionQueue.push(3);
      }

      if (this.hp <= 0) {
        this.defeated = true;
        this.active = false;
        this.attackHitbox = null;
        this._clearHazardSprites();
        this.state = 'defeated';
        if (sfx) sfx.bossScream();
        if (postFx) postFx.triggerShockwave(0.5, 0.5, 1.6, 1.4);
        if (effects) {
          effects.addHitStop(0.14);
          effects.addShake(14, 0.7);
          effects.spawnHitFlare(this.x + this.w / 2, this.y + this.h / 2, 0xffe478, 240);
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 230, 0xf4dca6, 0.65);
          effects.spawnDebris(this.x + this.w / 2, this.y + this.h / 2, 12, { color: 0xa4aab2, speedMax: 420 });
          effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 42, { color: 0xffdf78, speedMax: 520 });
        }
      }
      return 'hit';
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
        if (effects) effects.spawnSmoke(this.x + this.w / 2, this.y + this.h / 2, 3, { color: 0x8c5cff, size: 54 });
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
        this.state = 'phaseScream'; this.stateTimer = 0.85; this.subStep = nextPhase;
        return;
      }

      const pool = ['tripleSlash', 'slidingCharge', 'spinningJumpDive', 'diveEmerge'];
      if (dist < 175) pool.push('parryStance');
      if (this.phase >= 2) pool.push('groundTentacles', 'voidBlobs', 'voidOrchestra');
      if (this.phase >= 3) pool.push('giantVoidWave', 'lostMoulinet');

      const filtered = pool.filter((s) => s !== this.lastSkill);
      const pick = filtered[Math.floor(Math.random() * filtered.length)] || 'tripleSlash';
      this.lastSkill = pick;
      this.subStep = 0;
      this.attackHitbox = null;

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
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);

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
        if (Math.abs(dx) > 215) this.vx = this.facing * 145;
        else if (Math.abs(dx) < 120) this.vx = -this.facing * 115;
        else this.vx *= 0.82;
        this._applyPhysics(dt);
        if (this.stateTimer <= 0) this._chooseNextAction(player);
      } else if (this.state === 'phaseScream') {
        this.vx = 0; this.vy = 0; this.y = this.floorY - this.h; this.visible = true;
        if (this.subStep > 0) {
          if (sfx) sfx.bossScream();
          if (postFx) postFx.triggerShockwave(0.5, 0.5, 1.4, 1.2);
          if (effects) {
            effects.addShake(11, 0.55);
            effects.spawnRing(cx, cy, 240, this.phase >= 3 ? 0xffcf56 : 0x8c4eff, 0.5);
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
            if (effects) effects.spawnSlashArc(cx + this.facing * 28, cy, this.facing, this.facing > 0 ? 0 : 180, 76, 0xffcf56, true);
          }
        } else {
          this.attackHitbox = { x: this.facing > 0 ? this.x + this.w - 8 : this.x - 86, y: this.y - 4, w: 94, h: this.h + 8 };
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
            if (effects) effects.spawnSmoke(cx, this.floorY, 4, { color: 0xe6dac4, size: 46 });
          }
        } else {
          this.attackHitbox = { x: this.x - 10, y: this.y + 8, w: this.w + 20, h: this.h - 8 };
          this.slideTentacleTimer -= dt;
          if (this.slideTentacleTimer <= 0) {
            this.slideTentacleTimer = 0.095;
            this._spawnSpike(cx - 16, 32, 118, 0.24, 0.5);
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
          this.attackHitbox = { x: this.x - 16, y: this.y - 14, w: this.w + 32, h: this.h + 24 };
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
          this.attackHitbox = { x: this.x - 10, y: this.y - 6, w: this.w + 20, h: this.h + 16 };
          if (this.y + this.h >= this.floorY) {
            this.y = this.floorY - this.h; this.vy = 0; this.vx *= 0.35;
            if (effects) {
              effects.addShake(7, 0.18);
              effects.spawnSmoke(cx, this.floorY, 5, { color: 0xe6dac4, size: 52 });
              effects.spawnDebris(cx, this.floorY - 4, 5, { color: 0xa4aab2, speedMax: 280 });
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
            this.visible = false; this.subStep = 1;
            const offset = (Math.random() < 0.5 ? -1 : 1) * (135 + Math.random() * 85);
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
              effects.spawnRing(this.diveTargetX, this.floorY - 12, 72, 0xf4dca6, 0.28);
              effects.spawnSmoke(this.diveTargetX, this.floorY, 4, { color: 0xe6dac4, size: 48 });
              effects.spawnDebris(this.diveTargetX, this.floorY - 4, 4, { color: 0x8a8f96, speedMax: 240 });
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
          if (sfx) sfx.slash();
        } else if (this.subStep === 1) {
          this.x += this.vx * dt; this.y += this.vy * dt;
          this.attackHitbox = { x: this.x - 14, y: this.y - 10, w: this.w + 28, h: this.h + 20 };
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
            effects.spawnDebris(pcx, this.floorY - 6, 4, { color: 0xa4aab2, speedMax: 220 });
          }
          [pcx, pcx - 115, pcx + 115].forEach((tx, idx) => {
            const clampedX = SG.clamp(tx - 20, this.arenaLeft + 20, this.arenaRight - 60);
            this._spawnSpike(clampedX, 40, 165, 0.48 + idx * 0.14, 0.56);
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
                new SG.Projectile(cx, cy, side * (120 + k * 115), -210 - k * 45, {
                  radius: 10, gravity: 960, color: 0xff6838, coreColor: 0xfff0b8, deflectable: false, isVoidBlob: true, glowTex: gTex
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
          [{ dx: -180, dy: -175 }, { dx: 0, dy: -225 }, { dx: 180, dy: -175 }].forEach((o, i) => {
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
          if (effects) effects.spawnRing(this.x + this.w / 2, cy, 98, 0xf4dca6, 0.45);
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
            effects.spawnHitFlare(this.x + this.w / 2, this.floorY - 20, 0xffcf56, 160);
            effects.spawnRing(this.x + this.w / 2, this.floorY - 20, 130, 0x42c8ff, 0.34);
          }
        } else if (this.subStep === 2 && this.stateTimer <= 0) {
          this.state = 'idle'; this.stateTimer = 0.6;
        }
      }

      this._syncPixi(dt);
    }

    _updateHazards(dt, player, spawnProjectile, projectiles, effects, sfx) {
      for (const pr of projectiles) {
        if (pr.isVoidBlob && pr.y + pr.radius >= this.floorY - 4) {
          pr.dead = true;
          this.voidPools.push({
            x: SG.clamp(pr.x - 40, this.arenaLeft + 8, this.arenaRight - 88),
            y: this.floorY - 14, w: 80, h: 14, timer: 2.6
          });
          if (effects) effects.spawnSparks(pr.x, this.floorY - 6, 6, { color: 0xff6838 });
        }
      }

      for (let i = this.tentacles.length - 1; i >= 0; i--) {
        const t = this.tentacles[i];
        if (t.warnTimer > 0) {
          t.warnTimer -= dt;
        } else {
          t.activeTimer -= dt;
          t.h = Math.min(t.maxH, t.h + 1450 * dt);
          if (t.sprite) {
            t.sprite.visible = true;
            t.sprite.height = Math.max(8, t.h * 1.18);
            t.sprite.alpha = Math.min(1, t.activeTimer * 3.5);
          }
          const box = { x: t.x, y: t.y - t.h, w: t.w, h: t.h };
          if (SG.rectsOverlap(player.getRect(), box)) player.takeDamage(1, t.x + t.w / 2, effects, sfx);
          if (t.activeTimer <= 0) {
            if (t.sprite && t.sprite.parent) t.sprite.parent.removeChild(t.sprite);
            this.tentacles.splice(i, 1);
          }
        }
      }

      for (let i = this.voidPools.length - 1; i >= 0; i--) {
        const p = this.voidPools[i];
        p.timer -= dt;
        if (SG.rectsOverlap(player.getRect(), p)) player.takeDamage(1, p.x + p.w / 2, effects, sfx);
        if (p.timer <= 0) this.voidPools.splice(i, 1);
      }

      const pcx = player.x + player.w / 2, pcy = player.y + player.h / 2;
      const gTex = this.assets && this.assets.textures ? this.assets.textures.vfx_glow : null;
      for (let i = this.orbs.length - 1; i >= 0; i--) {
        const o = this.orbs[i];
        o.lockTimer -= dt;
        if (o.sprite) {
          o.sprite.rotation += dt * 4.5;
          const sc = 0.85 + 0.18 * Math.sin(this.animTime * 18);
          o.sprite.width = 70 * sc; o.sprite.height = 70 * sc;
        }
        if (o.lockTimer <= 0 && !o.fired) {
          o.fired = true;
          const ang = Math.atan2(pcy - o.y, pcx - o.x);
          spawnProjectile(
            new SG.Projectile(o.x, o.y, Math.cos(ang) * 475, Math.sin(ang) * 475, {
              radius: 8, color: 0x42c8ff, coreColor: 0xfff5d4, deflectable: true, glowTex: gTex
            })
          );
          if (sfx) sfx.enemyShoot();
          if (o.sprite && o.sprite.parent) o.sprite.parent.removeChild(o.sprite);
          if (o.glow && o.glow.parent) o.glow.parent.removeChild(o.glow);
          this.orbs.splice(i, 1);
        }
      }

      for (let i = this.waves.length - 1; i >= 0; i--) {
        const wv = this.waves[i];
        wv.life -= dt; wv.x += wv.vx * dt;
        if (wv.sprite) wv.sprite.position.set(wv.x + wv.w / 2, this.floorY + 4);
        if (effects && Math.random() < 0.45) {
          effects.spawnSmoke(wv.x + wv.w / 2, this.floorY - 14, 1, { color: 0xf4dca6, size: 42 });
          effects.spawnParticles(wv.x + wv.w / 2, this.floorY - 30 - Math.random() * 110, 1, {
            color: 0x42c8ff, speedMin: 30, speedMax: 120, gravity: -40
          });
        }
        if (SG.rectsOverlap(player.getRect(), wv)) player.takeDamage(1, wv.x + wv.w / 2, effects, sfx);
        if (wv.life <= 0 || wv.x > this.arenaRight + 60 || wv.x + wv.w < this.arenaLeft - 60) {
          if (wv.sprite && wv.sprite.parent) wv.sprite.parent.removeChild(wv.sprite);
          this.waves.splice(i, 1);
        }
      }

      for (let i = this.gridSlashes.length - 1; i >= 0; i--) {
        const gs = this.gridSlashes[i];
        if (gs.warnTimer > 0) gs.warnTimer -= dt;
        else {
          gs.activeTimer -= dt;
          if (gs.sprite) { gs.sprite.visible = true; gs.sprite.alpha = Math.min(1, gs.activeTimer * 6); }
          if (this._lineIntersectsRect(gs.x1, gs.y1, gs.x2, gs.y2, player.getRect(), 15)) {
            player.takeDamage(1, (gs.x1 + gs.x2) / 2, effects, sfx);
          }
          if (gs.activeTimer <= 0) {
            if (gs.sprite && gs.sprite.parent) gs.sprite.parent.removeChild(gs.sprite);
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
        g.beginFill(0x522248, 0.9); g.drawRoundedRect(p.x, p.y, p.w, p.h, 5); g.endFill();
        g.beginFill(0xff8038, 0.88); g.drawRect(p.x + 6, p.y, p.w - 12, 4); g.endFill();
      }
      for (const t of this.tentacles) {
        if (t.warnTimer > 0) {
          const pulse = 0.5 + 0.4 * Math.sin(this.animTime * 28);
          g.beginFill(0xf4dca6, pulse * 0.45); g.lineStyle(2.5, 0xff8038, pulse);
          g.drawEllipse(t.x + t.w / 2, t.y - 4, t.w * 0.85, 9); g.endFill(); g.lineStyle(0);
        }
      }
      for (const gs of this.gridSlashes) {
        if (gs.warnTimer > 0) {
          g.lineStyle(4, 0xf4dca6, 0.52); g.moveTo(gs.x1, gs.y1); g.lineTo(gs.x2, gs.y2);
          g.lineStyle(1.5, 0xffffff, 0.85); g.moveTo(gs.x1, gs.y1); g.lineTo(gs.x2, gs.y2); g.lineStyle(0);
        }
      }
      if (this.state === 'diveEmerge' && this.subStep === 1) {
        g.lineStyle(3.5, 0xf4dca6, 0.92);
        g.drawEllipse(this.diveTargetX, this.floorY - 4, 38 + Math.sin(this.animTime * 30) * 6, 9); g.lineStyle(0);
      }
      if (this.parryShieldSprite) {
        this.parryShieldSprite.visible = this.visible && !this.defeated && this.state === 'parryStance';
        if (this.parryShieldSprite.visible) {
          this.parryShieldSprite.position.set(this.x + this.w / 2, this.y + this.h / 2);
          this.parryShieldSprite.rotation += dt * 5.2;
        }
      }

      if (this.rig) {
        this.rig.root.visible = this.visible && !this.defeated;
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
        this.rig.setTint(this.hurtFlash > 0 ? 0xffd2cc : this.phase >= 3 ? 0xfff3d4 : 0xffffff);
        this.rig.update(dt);
        this.rig.root.position.set(this.x + this.w / 2, this.y + this.h / 2);
      }
    }
  }

  SG.VoidReaverBoss = VoidReaverBoss;
})(window);
