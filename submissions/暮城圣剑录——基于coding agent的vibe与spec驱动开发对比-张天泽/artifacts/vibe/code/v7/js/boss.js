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

      this.fx = null;
      this.auraTimer = 0;
      // persistent boss aura (behind the rig, since hazards render under entities)
      this.auraSprite = this._sprite('vfx_glow', true);
      if (this.auraSprite) { this.auraSprite.width = 170; this.auraSprite.height = 190; this.auraSprite.alpha = 0; }
      this.parryGlow = this._sprite('vfx_glow', true);
      if (this.parryGlow) { this.parryGlow.visible = false; this.parryGlow.tint = 0xffe08a; }
      this.parryShieldSprite = this._sprite('vfx_rune_circle', true);
      if (this.parryShieldSprite) {
        this.parryShieldSprite.width = 118;
        this.parryShieldSprite.height = 118;
        this.parryShieldSprite.tint = 0xf4dca6;
        this.parryShieldSprite.visible = false;
      }

      this.rig = assets ? SG.createBossRig(assets) : null;
      this.container = this.rig ? this.rig.root : new PIXI.Container();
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
        this.rig.placeAt(this.x + this.w / 2, this.y + this.h / 2);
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

    // Erupting eclipse crystal: ground rune decal (warning) -> crystal pillar + glow column on eruption
    _spawnSpike(x, w, maxH, warnTimer, activeTimer) {
      const cx = x + w / 2;
      const rune = this._sprite('vfx_rune_circle', true);
      if (rune) { rune.position.set(cx, this.floorY - 2); rune.width = w * 2.8; rune.height = w * 0.85; rune.tint = 0xffcf56; rune.alpha = 0; }
      const glow = this._sprite('vfx_glow', true, 0.85);
      if (glow) { glow.position.set(cx, this.floorY); glow.width = w * 3; glow.height = 10; glow.tint = 0xb98cff; glow.visible = false; }
      const sprite = this._sprite('vfx_void_spike', false, 1);
      if (sprite) { sprite.position.set(cx, this.floorY + 4); sprite.width = w * 1.7; sprite.height = 4; sprite.visible = false; }
      this.tentacles.push({ x, y: this.floorY, w, h: 0, maxH, warnTimer, warnMax: warnTimer, activeTimer, activeMax: activeTimer, sprite, glow, rune, erupted: false });
    }

    // Giant eclipse tide: two stacked wave layers + base glow, trailing embers & sparks
    _spawnWave(startX, dir) {
      const sprite = this._sprite('vfx_void_wave', true, 1);
      const core2 = this._sprite('vfx_void_wave', true, 1);
      const glow = this._sprite('vfx_glow', true, 0.8);
      const sx = dir >= 0 ? 1 : -1;
      if (sprite) { sprite.width = 170; sprite.height = 225; sprite.scale.x = Math.abs(sprite.scale.x) * sx; }
      if (core2) { core2.width = 120; core2.height = 160; core2.scale.x = Math.abs(core2.scale.x) * sx; core2.tint = 0xffe7b0; core2.alpha = 0.7; }
      if (glow) { glow.width = 260; glow.height = 90; glow.tint = 0xffb45a; glow.alpha = 0.75; }
      this.waves.push({ x: startX, y: this.floorY - 160, w: 98, h: 160, dir: sx, vx: dir * 515, life: 2.8, age: 0, sprite, core2, glow });
      if (this.fx) {
        this.fx.spawnRing(startX + 50, this.floorY - 40, 140, 0xffcf56, 0.45, 0.45);
        this.fx.spawnEmbers(startX + 50, this.floorY - 20, 14, { speedMax: 300 });
      }
    }

    // Floating solar orb: glow + spinning rune + bright core, charges inward before firing
    _spawnOrb(ox, oy, lockTimer) {
      const glow = this._sprite('vfx_glow', true);
      if (glow) { glow.position.set(ox, oy); glow.width = 110; glow.height = 110; glow.tint = 0xffcf56; glow.alpha = 0.75; }
      const sprite = this._sprite('vfx_rune_circle', true);
      if (sprite) { sprite.position.set(ox, oy); sprite.width = 84; sprite.height = 84; sprite.tint = 0xffd98a; }
      const core = this._sprite('vfx_orb', true);
      if (core) { core.position.set(ox, oy); core.width = 34; core.height = 34; }
      this.orbs.push({ x: ox, y: oy, lockTimer, lockMax: lockTimer, fired: false, sprite, glow, core });
      if (this.fx) this.fx.spawnBurst(ox, oy, { color: 0xffcf56, accent: 0xb98cff, size: 0.6, ring: true });
    }

    // Grid slash: pulsing guide line + endpoint runes, then a blazing streak with sparks along its length
    _spawnGridSlash(x1, y1, x2, y2, warnTimer, activeTimer) {
      const len = Math.hypot(x2 - x1, y2 - y1), rot = Math.atan2(y2 - y1, x2 - x1);
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      const sprite = this._sprite('vfx_streak', true);
      const core = this._sprite('vfx_streak', true);
      for (const sp of [sprite, core]) {
        if (!sp) continue;
        sp.position.set(mx, my); sp.rotation = rot; sp.visible = false;
      }
      if (sprite) { sprite.width = len * 1.08; sprite.height = 70; sprite.tint = 0xb98cff; }
      if (core) { core.width = len * 1.04; core.height = 22; core.tint = 0xfff4cc; }
      const rune = this._sprite('vfx_rune_circle', true);
      if (rune) { rune.position.set(x1, y1); rune.width = 46; rune.height = 46; rune.tint = 0xffcf56; }
      const glow = this._sprite('vfx_rune_circle', true);
      if (glow) { glow.position.set(x2, y2); glow.width = 46; glow.height = 46; glow.tint = 0xffcf56; }
      this.gridSlashes.push({ x1, y1, x2, y2, len, warnTimer, warnMax: warnTimer, activeTimer, activeMax: activeTimer, sprite, core, rune, glow, fired: false });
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
          effects.spawnRays(this.x + this.w / 2, this.y + this.h / 2, 700, 0xfff0be, 1.4);
          effects.spawnBurst(this.x + this.w / 2, this.y + this.h / 2, { color: 0xffe08a, accent: 0xb98cff, size: 2.2, embers: 30, petals: 24 });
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
      if (this.fx) {
        // readable tell before every skill: weapon glint + gathering light
        const wx = cx + this.facing * 26, wy = this.y + 6;
        this.fx.spawnTelegraphGlint(wx, wy, this.phase >= 3 ? 0xffcf56 : 0xc9a2ff);
        this.fx.spawnChargeIn(cx, this.y + this.h / 2, 70, 8, this.phase >= 3 ? 0xffd27a : 0xc9a2ff, 0.35);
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
            const pc = this.phase >= 3 ? 0xffcf56 : 0xb98cff;
            effects.addShake(11, 0.55);
            effects.spawnRays(cx, cy - 10, 520, pc, 0.9);
            effects.spawnRing(cx, cy, 240, pc, 0.5);
            effects.spawnRing(cx, this.floorY - 4, 300, 0xfff0be, 0.6, 0.28);
            effects.spawnBurst(cx, cy, { color: pc, accent: 0xffffff, size: 1.6, embers: 18, petals: 10 });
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
      // Burning blobs that hit the floor become pools of eclipse fire
      for (const pr of projectiles) {
        if (pr.isVoidBlob && pr.y + pr.radius >= this.floorY - 4) {
          pr.dead = true;
          const px = SG.clamp(pr.x - 40, this.arenaLeft + 8, this.arenaRight - 88);
          const glow = this._sprite('vfx_glow', true);
          if (glow) { glow.position.set(px + 40, this.floorY - 4); glow.width = 150; glow.height = 46; glow.tint = 0xff7a3c; }
          this.voidPools.push({ x: px, y: this.floorY - 14, w: 80, h: 14, timer: 2.6, maxTimer: 2.6, glow });
          if (effects) {
            effects.spawnSparks(pr.x, this.floorY - 6, 8, { color: 0xffa040, angleMin: -Math.PI, angleMax: 0 });
            effects.spawnRing(pr.x, this.floorY - 4, 46, 0xff8a3c, 0.3, 0.32);
            effects.spawnSmoke(pr.x, this.floorY - 8, 2, { color: 0x6a4a5a, size: 40, alpha: 0.4 });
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
          if (effects && Math.random() < 0.35) effects.spawnParticles(cx + (Math.random() - 0.5) * t.w * 1.6, this.floorY - 2, 1, { color: 0xffd27a, speedMin: 30, speedMax: 90, angleMin: -Math.PI * 0.6, angleMax: -Math.PI * 0.4, gravity: -60, lifeMin: 0.3, lifeMax: 0.5 });
        } else {
          if (!t.erupted) {
            t.erupted = true;
            if (t.sprite) t.sprite.visible = true;
            if (t.glow) t.glow.visible = true;
            if (effects) {
              effects.spawnDebris(cx, this.floorY - 4, 4, { color: 0x9aa0aa, speedMin: 200, speedMax: 380, angleMin: -Math.PI * 0.75, angleMax: -Math.PI * 0.25 });
              effects.spawnEmbers(cx, this.floorY - 10, 6, { color: [0xffcf56, 0xc9a2ff, 0xffffff], speedMin: 180, speedMax: 360, angleMin: -Math.PI * 0.62, angleMax: -Math.PI * 0.38 });
              effects.spawnRing(cx, this.floorY - 4, 52, 0xffd27a, 0.3, 0.3);
              effects.spawnHitFlare(cx, this.floorY - 10, 0xfff0be, 90);
            }
          }
          t.activeTimer -= dt;
          t.h = Math.min(t.maxH, t.h + 1450 * dt);
          const lifeT = SG.clamp(t.activeTimer * 3.5, 0, 1);
          if (t.sprite) {
            const over = t.h >= t.maxH ? 1 + 0.06 * Math.sin(this.animTime * 40) * lifeT : 1;
            t.sprite.height = Math.max(8, t.h * 1.22 * over);
            t.sprite.alpha = lifeT;
          }
          if (t.glow) { t.glow.height = t.h * 1.6; t.glow.width = t.w * 3.2; t.glow.alpha = 0.7 * lifeT; }
          if (t.rune) { t.rune.alpha = 0.8 * lifeT; t.rune.rotation += dt * 8; }
          const box = { x: t.x, y: t.y - t.h, w: t.w, h: t.h };
          if (SG.rectsOverlap(player.getRect(), box)) player.takeDamage(1, cx, effects, sfx);
          if (t.activeTimer <= 0) {
            if (effects) effects.spawnSparkles(cx, this.floorY - t.h * 0.6, 3, { color: [0xffffff, 0xc9a2ff] });
            this._detachItem(t);
            this.tentacles.splice(i, 1);
          }
        }
      }

      for (let i = this.voidPools.length - 1; i >= 0; i--) {
        const p = this.voidPools[i];
        p.timer -= dt;
        const k = SG.clamp(p.timer / 0.5, 0, 1);
        if (p.glow) p.glow.alpha = (0.65 + 0.15 * Math.sin(this.animTime * 12 + p.x)) * k;
        if (effects && Math.random() < 0.18) effects.spawnEmbers(p.x + Math.random() * p.w, p.y + 4, 1, { speedMin: 30, speedMax: 90, lifeMin: 0.4, lifeMax: 0.8, sizeMin: 8, sizeMax: 12 });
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
          const sc = 84 * (1.1 - prog * 0.35);
          o.sprite.width = sc; o.sprite.height = sc;
        }
        if (o.core) { const cs = 30 + prog * 18 + Math.sin(this.animTime * 24) * 3; o.core.width = cs; o.core.height = cs; }
        if (o.glow) { o.glow.alpha = 0.55 + prog * 0.4; }
        if (effects && Math.random() < 0.4) effects.spawnChargeIn(o.x, o.y, 54, 1, 0xffd27a, 0.3);
        if (o.lockTimer <= 0 && !o.fired) {
          o.fired = true;
          const ang = Math.atan2(pcy - o.y, pcx - o.x);
          spawnProjectile(new SG.Projectile(o.x, o.y, Math.cos(ang) * 475, Math.sin(ang) * 475, { radius: 8, color: 0xffb84a, coreColor: 0xfff5d4, deflectable: true }));
          if (sfx) sfx.enemyShoot();
          if (effects) effects.spawnBurst(o.x, o.y, { color: 0xffcf56, accent: 0xffffff, size: 0.8 });
          this._detachItem(o);
          this.orbs.splice(i, 1);
        }
      }

      for (let i = this.waves.length - 1; i >= 0; i--) {
        const wv = this.waves[i];
        wv.life -= dt; wv.age += dt; wv.x += wv.vx * dt;
        const bx = wv.x + wv.w / 2;
        const rise = SG.clamp(wv.age / 0.18, 0, 1);
        const wob = 1 + 0.05 * Math.sin(this.animTime * 22);
        if (wv.sprite) { wv.sprite.position.set(bx - wv.dir * 10, this.floorY + 6); wv.sprite.height = 225 * rise * wob; }
        if (wv.core2) { wv.core2.position.set(bx + wv.dir * 14, this.floorY + 4); wv.core2.height = 160 * rise / wob; }
        if (wv.glow) wv.glow.position.set(bx, this.floorY);
        if (effects) {
          if (Math.random() < 0.8) effects.spawnEmbers(bx - wv.dir * 20, this.floorY - Math.random() * 170 * rise, 1, { color: [0xffcf56, 0xc9a2ff, 0xfff2b2], speedMin: 40, speedMax: 140, angleMin: wv.dir > 0 ? Math.PI * 0.85 : -Math.PI * 0.15, angleMax: wv.dir > 0 ? Math.PI * 1.15 : Math.PI * 0.15, gravity: -80, lifeMin: 0.4, lifeMax: 0.7 });
          if (Math.random() < 0.35) effects.spawnSparks(bx + wv.dir * 30, this.floorY - 4, 1, { color: 0xffd27a, angleMin: -Math.PI * 0.9, angleMax: -Math.PI * 0.1, speedMin: 120, speedMax: 260 });
          if (Math.random() < 0.25) effects.spawnSmoke(bx - wv.dir * 40, this.floorY - 10, 1, { color: 0xd8c8f0, size: 50, alpha: 0.35 });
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
                if (k % 2 === 0) effects.spawnSparkles(px, py, 1, { color: [0xffffff, 0xc9a2ff] });
              }
              effects.spawnHitFlare((gs.x1 + gs.x2) / 2, (gs.y1 + gs.y2) / 2, 0xfff0be, 170);
            }
          }
          const k = SG.clamp(gs.activeTimer / Math.max(0.01, gs.activeMax), 0, 1);
          if (gs.sprite) { gs.sprite.alpha = k; gs.sprite.height = 70 * (0.6 + 0.4 * k); }
          if (gs.core) { gs.core.alpha = k; gs.core.height = 22 * (0.5 + 0.5 * k); }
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

      // Headless / missing-texture fallbacks + crisp guide lines
      for (const p of this.voidPools) {
        if (p.glow) continue;
        g.beginFill(0x522248, 0.9); g.drawRoundedRect(p.x, p.y, p.w, p.h, 5); g.endFill();
      }
      for (const p of this.voidPools) {
        const k = SG.clamp(p.timer / 0.5, 0, 1);
        g.beginFill(0xffb054, 0.8 * k); g.drawRoundedRect(p.x + 6, p.y + 6, p.w - 12, 4, 2); g.endFill();
      }
      for (const t of this.tentacles) {
        if (t.warnTimer > 0 && !t.rune) {
          const pulse = 0.5 + 0.4 * Math.sin(this.animTime * 28);
          g.beginFill(0xf4dca6, pulse * 0.45); g.lineStyle(2.5, 0xff8038, pulse);
          g.drawEllipse(t.x + t.w / 2, t.y - 4, t.w * 0.85, 9); g.endFill(); g.lineStyle(0);
        }
      }
      for (const gs of this.gridSlashes) {
        if (gs.warnTimer > 0) {
          const prog = 1 - gs.warnTimer / Math.max(0.01, gs.warnMax || 1);
          const pulse = 0.45 + 0.35 * Math.sin(this.animTime * 26);
          g.lineStyle(6, 0xb98cff, 0.18 + 0.2 * prog); g.moveTo(gs.x1, gs.y1); g.lineTo(gs.x2, gs.y2);
          g.lineStyle(1.6, 0xfff0be, pulse); g.moveTo(gs.x1, gs.y1); g.lineTo(gs.x2, gs.y2);
          g.lineStyle(0);
          // travelling light beads show the slash direction
          for (let k = 0; k < 3; k++) {
            const t = ((this.animTime * 1.6 + k / 3) % 1);
            g.beginFill(0xfff6d8, 0.9);
            g.drawCircle(gs.x1 + (gs.x2 - gs.x1) * t, gs.y1 + (gs.y2 - gs.y1) * t, 3);
            g.endFill();
          }
        }
      }
      if (this.state === 'diveEmerge' && this.subStep === 1) {
        const r = 38 + Math.sin(this.animTime * 30) * 6;
        g.lineStyle(3, 0xf4dca6, 0.92); g.drawEllipse(this.diveTargetX, this.floorY - 4, r, 9);
        g.lineStyle(1.5, 0xc9a2ff, 0.8); g.drawEllipse(this.diveTargetX, this.floorY - 4, r * 1.4, 13);
        g.lineStyle(0);
        if (this.fx && Math.random() < 0.6) this.fx.spawnParticles(this.diveTargetX + (Math.random() - 0.5) * 70, this.floorY - 4, 1, { color: [0xffd27a, 0xc9a2ff], speedMin: 40, speedMax: 120, angleMin: -Math.PI * 0.6, angleMax: -Math.PI * 0.4, gravity: -40 });
      }

      const bcx = this.x + this.w / 2, bcy = this.y + this.h / 2;
      const shieldOn = this.visible && !this.defeated && this.state === 'parryStance';
      if (this.parryShieldSprite) {
        this.parryShieldSprite.visible = shieldOn;
        if (shieldOn) {
          this.parryShieldSprite.position.set(bcx, bcy);
          this.parryShieldSprite.rotation += dt * 5.2;
          this.parryShieldSprite.alpha = 0.75 + 0.25 * Math.sin(this.animTime * 16);
        }
      }
      if (this.parryGlow) {
        this.parryGlow.visible = shieldOn;
        if (shieldOn) { this.parryGlow.position.set(bcx, bcy); this.parryGlow.width = 150; this.parryGlow.height = 150; this.parryGlow.alpha = 0.45; }
      }

      // Boss aura: violet in phase 1-2, solar gold in phase 3, with rising embers
      if (this.auraSprite) {
        const on = this.visible && !this.defeated && (this.active || this.state === 'dormant');
        this.auraSprite.position.set(bcx, bcy - 8);
        this.auraSprite.tint = this.phase >= 3 ? 0xffc85a : 0xa58aff;
        const target = on ? (this.active ? 0.38 + 0.08 * Math.sin(this.animTime * 4) : 0.22) : 0;
        this.auraSprite.alpha += (target - this.auraSprite.alpha) * Math.min(1, dt * 6);
      }
      if (this.fx && this.active && this.visible && !this.defeated) {
        this.auraTimer -= dt;
        if (this.auraTimer <= 0) {
          this.auraTimer = this.phase >= 3 ? 0.05 : this.phase === 2 ? 0.1 : 0.18;
          this.fx.spawnEmbers(bcx + (Math.random() - 0.5) * 50, this.y + this.h, 1, {
            color: this.phase >= 3 ? [0xffcf56, 0xfff2b2] : [0xb98cff, 0xffd27a], speedMin: 30, speedMax: 90,
            angleMin: -Math.PI * 0.6, angleMax: -Math.PI * 0.4, gravity: -50, lifeMin: 0.6, lifeMax: 1.1, sizeMin: 8, sizeMax: 13
          });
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
        this.rig.placeAt(bcx, bcy);
      }
    }
  }

  SG.VoidReaverBoss = VoidReaverBoss;
})(window);
