(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class LostLaceBoss {
    constructor(assets) {
      this.w = 34;
      this.h = 54;
      this.maxHp = 520;
      this.hp = this.maxHp;
      this.phase = 1;
      this.active = false;
      this.defeated = false;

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

      this.diveTargetX = 6740;
      this.slideTentacleTimer = 0;
      this.phaseTransitionQueue = [];

      // PixiJS containers
      this.hazardGfx = new PIXI.Graphics();
      this.rig = assets ? SG.createBossRig(assets) : null;
      this.container = this.rig ? this.rig.root : new PIXI.Container();
    }

    reset() {
      this.hp = this.maxHp;
      this.phase = 1;
      this.active = false;
      this.defeated = false;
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
      this.tentacles.length = 0;
      this.voidPools.length = 0;
      this.orbs.length = 0;
      this.waves.length = 0;
      this.gridSlashes.length = 0;
      this.phaseTransitionQueue.length = 0;
      this.hazardGfx.clear();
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
        effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 130, 0xb54cff, 0.45);
      }
    }

    getRect() {
      if (!this.visible) return { x: -9999, y: -9999, w: 0, h: 0 };
      return { x: this.x, y: this.y, w: this.w, h: this.h };
    }

    receiveSlash(dmg, player, effects, sfx) {
      if (!this.active || this.defeated || !this.visible) return 'ignored';

      if (this.state === 'parryStance' && !this.parryTriggered) {
        this.parryTriggered = true;
        if (sfx) sfx.parry();
        if (effects) {
          effects.addHitStop(0.08);
          effects.addShake(7, 0.2);
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 68, 0xffffff, 0.22);
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 16, {
            color: 0xf5e7c4,
            speedMin: 120,
            speedMax: 340
          });
        }
        this._enterParryCounter(player, sfx, effects);
        return 'parried';
      }

      this.hp = Math.max(0, this.hp - dmg);
      this.hurtFlash = 0.12;
      if (sfx) sfx.hit();
      if (effects) {
        effects.addHitStop(0.035);
        effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 9, {
          color: 0xd482ff,
          speedMin: 70,
          speedMax: 240
        });
      }

      const ratio = this.hp / this.maxHp;
      if (this.phase === 1 && ratio <= 0.66 && this.hp > 0) {
        this.phase = 2;
        this.phaseTransitionQueue.push(2);
      } else if (this.phase < 3 && ratio <= 0.33 && this.hp > 0) {
        this.phase = 3;
        this.phaseTransitionQueue.push(3);
      }

      if (this.hp <= 0) {
        this.defeated = true;
        this.active = false;
        this.attackHitbox = null;
        this.tentacles.length = 0;
        this.voidPools.length = 0;
        this.orbs.length = 0;
        this.waves.length = 0;
        this.gridSlashes.length = 0;
        this.state = 'defeated';
        if (sfx) sfx.bossScream();
        if (effects) {
          effects.addHitStop(0.14);
          effects.addShake(14, 0.7);
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 210, 0xf2cf88, 0.65);
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 42, {
            color: 0xe6c2ff,
            speedMin: 80,
            speedMax: 420,
            lifeMin: 0.4,
            lifeMax: 1.0
          });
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
        this.subStep = 0;
      } else {
        this.state = 'parryCounterBlink';
        this.stateTimer = 0.16;
        this.subStep = 0;
        if (effects) {
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 12, {
            color: 0x9e3cff,
            speedMin: 50,
            speedMax: 200
          });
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
        this.state = 'phaseScream';
        this.stateTimer = 0.85;
        this.subStep = nextPhase;
        return;
      }

      const pool = ['tripleSlash', 'slidingCharge', 'spinningJumpDive', 'diveEmerge'];
      if (dist < 170) pool.push('parryStance');
      if (this.phase >= 2) pool.push('groundTentacles', 'voidBlobs', 'voidOrchestra');
      if (this.phase >= 3) pool.push('giantVoidWave', 'lostMoulinet');

      const filtered = pool.filter((s) => s !== this.lastSkill);
      const pick = filtered[Math.floor(Math.random() * filtered.length)] || 'tripleSlash';
      this.lastSkill = pick;

      this.subStep = 0;
      this.attackHitbox = null;

      switch (pick) {
        case 'tripleSlash':
          this.state = 'tripleSlash';
          this.stateTimer = 0.26;
          break;
        case 'slidingCharge':
          this.state = 'slidingCharge';
          this.stateTimer = 0.42;
          this.slideTentacleTimer = 0;
          break;
        case 'spinningJumpDive':
          this.state = 'spinningJumpDive';
          this.stateTimer = 0.36;
          this.vx = this.facing * 260;
          this.vy = -610;
          break;
        case 'diveEmerge':
          this.state = 'diveEmerge';
          this.stateTimer = 0.34;
          break;
        case 'parryStance':
          this.state = 'parryStance';
          this.parryTriggered = false;
          this.stateTimer = 0.65;
          break;
        case 'groundTentacles':
          this.state = 'groundTentacles';
          this.stateTimer = 0.32;
          break;
        case 'voidBlobs':
          this.state = 'voidBlobs';
          this.stateTimer = 0.36;
          this.vx = (6740 - cx) * 1.1;
          this.vy = -640;
          break;
        case 'voidOrchestra':
          this.state = 'voidOrchestra';
          this.stateTimer = 0.42;
          break;
        case 'giantVoidWave':
          this.state = 'giantVoidWave';
          this.stateTimer = 0.22;
          break;
        case 'lostMoulinet':
          this.state = 'lostMoulinet';
          this.stateTimer = 0.28;
          break;
      }
    }

    update(dt, player, spawnProjectile, projectiles, effects, sfx) {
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
        if (this.stateTimer <= 0) {
          this.state = 'idle';
          this.stateTimer = 0.35;
        }
      } else if (this.state === 'idle') {
        this.stateTimer -= dt;
        this.facing = pcx >= cx ? 1 : -1;
        const desiredDist = 175;
        const dx = pcx - cx;
        if (Math.abs(dx) > desiredDist + 40) {
          this.vx = this.facing * 140;
        } else if (Math.abs(dx) < desiredDist - 55) {
          this.vx = -this.facing * 115;
        } else {
          this.vx *= 0.82;
        }
        this._applyPhysics(dt);
        if (this.stateTimer <= 0) {
          this._chooseNextAction(player);
        }
      } else if (this.state === 'phaseScream') {
        this.vx = 0;
        this.vy = 0;
        this.y = this.floorY - this.h;
        this.visible = true;
        if (this.subStep > 0) {
          if (sfx) sfx.bossScream();
          if (effects) {
            effects.addShake(11, 0.55);
            effects.spawnRing(cx, cy, 240, this.phase >= 3 ? 0xf2cf88 : 0xb54cff, 0.5);
          }
          this.subStep = 0;
        }
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) {
          this.state = 'idle';
          this.stateTimer = 0.25;
        }
      } else if (this.state === 'tripleSlash') {
        this.stateTimer -= dt;
        if (this.subStep % 2 === 0) {
          this.vx *= 0.7;
          this.facing = pcx >= cx ? 1 : -1;
          if (this.stateTimer <= 0) {
            this.subStep++;
            this.stateTimer = 0.14;
            this.vx = this.facing * 560;
            if (sfx) sfx.slash();
            if (effects) {
              effects.spawnSlashArc(cx + this.facing * 26, cy, this.facing, this.facing > 0 ? 0 : 180, 68, 0xf4ede2, true);
            }
          }
        } else {
          this.attackHitbox = {
            x: this.facing > 0 ? this.x + this.w - 8 : this.x - 84,
            y: this.y - 4,
            w: 92,
            h: this.h + 8
          };
          if (this.stateTimer <= 0) {
            this.subStep++;
            if (this.subStep >= 6) {
              this.vx = 0;
              this.state = 'idle';
              this.stateTimer = 0.45 * cadenceMult;
            } else {
              this.stateTimer = 0.16 * cadenceMult;
            }
          }
        }
        this._applyPhysics(dt);
      } else if (this.state === 'slidingCharge') {
        this.stateTimer -= dt;
        if (this.subStep === 0) {
          this.vx = 0;
          this.facing = pcx >= cx ? 1 : -1;
          if (this.stateTimer <= 0) {
            this.subStep = 1;
            this.stateTimer = 0.58;
            this.vx = this.facing * 690;
            if (sfx) sfx.bossVoid();
          }
        } else {
          this.attackHitbox = { x: this.x - 10, y: this.y + 8, w: this.w + 20, h: this.h - 8 };
          this.slideTentacleTimer -= dt;
          if (this.slideTentacleTimer <= 0) {
            this.slideTentacleTimer = 0.085;
            this.tentacles.push({
              x: cx - 14,
              y: this.floorY,
              w: 28,
              h: 0,
              maxH: 105,
              warnTimer: 0.24,
              activeTimer: 0.48
            });
          }
          if (this.stateTimer <= 0 || this.x <= this.arenaLeft + 8 || this.x + this.w >= this.arenaRight - 8) {
            this.vx *= 0.25;
            this.state = 'idle';
            this.stateTimer = 0.52 * cadenceMult;
          }
        }
        this._applyPhysics(dt);
      } else if (this.state === 'spinningJumpDive') {
        if (this.subStep === 0) {
          this.vy += SG.CONST.GRAVITY * 0.85 * dt;
          this.x += this.vx * dt;
          this.y += this.vy * dt;
          this.attackHitbox = { x: this.x - 16, y: this.y - 14, w: this.w + 32, h: this.h + 24 };
          this.stateTimer -= dt;
          if (this.stateTimer <= 0 || this.vy >= -40) {
            this.subStep = 1;
            this.stateTimer = 0.20;
            this.vx = 0;
            this.vy = 0;
          }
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
          }
        } else {
          this.x += this.vx * dt;
          this.y += this.vy * dt;
          this.attackHitbox = { x: this.x - 10, y: this.y - 6, w: this.w + 20, h: this.h + 16 };
          if (this.y + this.h >= this.floorY) {
            this.y = this.floorY - this.h;
            this.vy = 0;
            this.vx *= 0.35;
            if (effects) {
              effects.addShake(6, 0.16);
              effects.spawnParticles(cx, this.floorY, 10, { color: 0xb54cff, speedMin: 60, speedMax: 220 });
            }
            this.state = 'idle';
            this.stateTimer = 0.45 * cadenceMult;
          }
        }
        this._clampArena();
      } else if (this.state === 'diveEmerge') {
        this.stateTimer -= dt;
        if (this.subStep === 0) {
          this.vx = 0;
          if (this.stateTimer <= 0) {
            this.visible = false;
            this.subStep = 1;
            const offset = (Math.random() < 0.5 ? -1 : 1) * (130 + Math.random() * 90);
            this.diveTargetX = SG.clamp(pcx + offset, this.arenaLeft + 60, this.arenaRight - 60);
            this.stateTimer = 0.46 * cadenceMult;
            if (sfx) sfx.bossVoid();
          }
        } else if (this.subStep === 1) {
          if (this.stateTimer <= 0) {
            this.x = this.diveTargetX - this.w / 2;
            this.y = this.floorY - this.h;
            this.visible = true;
            this.facing = pcx >= this.diveTargetX ? 1 : -1;
            this.vy = -340;
            this.vx = this.facing * 90;
            this.subStep = 2;
            this.stateTimer = 0.35;
            if (effects) effects.spawnRing(this.diveTargetX, this.floorY - 12, 58, 0xb54cff, 0.28);
          }
        } else {
          this._applyPhysics(dt);
          if (this.y + this.h >= this.floorY && this.stateTimer <= 0) {
            this.state = 'idle';
            this.stateTimer = 0.3 * cadenceMult;
          }
        }
      } else if (this.state === 'parryStance') {
        this.vx *= 0.8;
        this.facing = pcx >= cx ? 1 : -1;
        this._applyPhysics(dt);
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) {
          this.state = 'idle';
          this.stateTimer = 0.3 * cadenceMult;
        }
      } else if (this.state === 'parryCounterThrust') {
        this.stateTimer -= dt;
        this.vx = this.facing * 590;
        this.attackHitbox = {
          x: this.facing > 0 ? this.x + this.w - 6 : this.x - 86,
          y: this.y,
          w: 92,
          h: this.h
        };
        this._applyPhysics(dt);
        if (this.stateTimer <= 0) {
          this.vx = 0;
          this.state = 'idle';
          this.stateTimer = 0.45;
        }
      } else if (this.state === 'parryCounterBlink') {
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          const behindDir = player.facing;
          this.x = SG.clamp(pcx - behindDir * 110 - this.w / 2, this.arenaLeft + 20, this.arenaRight - this.w - 20);
          this.y = Math.max(120, pcy - 140);
          this.facing = pcx >= this.x + this.w / 2 ? 1 : -1;
          const ang = Math.atan2(pcy - (this.y + this.h / 2), pcx - (this.x + this.w / 2));
          this.vx = Math.cos(ang) * 760;
          this.vy = Math.sin(ang) * 760;
          this.subStep = 1;
          this.stateTimer = 0.45;
          if (sfx) sfx.slash();
        } else if (this.subStep === 1) {
          this.x += this.vx * dt;
          this.y += this.vy * dt;
          this.attackHitbox = { x: this.x - 14, y: this.y - 10, w: this.w + 28, h: this.h + 20 };
          if (this.y + this.h >= this.floorY || this.stateTimer <= 0) {
            this.y = Math.min(this.y, this.floorY - this.h);
            this.vx = 0;
            this.vy = 0;
            this.state = 'idle';
            this.stateTimer = 0.45;
          }
          this._clampArena();
        }
      } else if (this.state === 'groundTentacles') {
        this.vx *= 0.8;
        this._applyPhysics(dt);
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          this.subStep = 1;
          this.stateTimer = 0.65;
          if (sfx) sfx.bossVoid();
          if (effects) effects.addShake(6, 0.25);
          [pcx, pcx - 105, pcx + 105].forEach((tx, idx) => {
            const clampedX = SG.clamp(tx - 18, this.arenaLeft + 20, this.arenaRight - 56);
            this.tentacles.push({
              x: clampedX,
              y: this.floorY,
              w: 36,
              h: 0,
              maxH: 155,
              warnTimer: 0.48 + idx * 0.14,
              activeTimer: 0.55
            });
          });
        } else if (this.subStep === 1 && this.stateTimer <= 0) {
          this.state = 'idle';
          this.stateTimer = 0.55 * cadenceMult;
        }
      } else if (this.state === 'voidBlobs') {
        this.vy += SG.CONST.GRAVITY * dt;
        this.x += this.vx * dt;
        this.y += this.vy * dt;
        this._clampArena();
        this.stateTimer -= dt;
        if (this.subStep === 0 && (this.stateTimer <= 0 || this.vy >= 0)) {
          this.subStep = 1;
          this.vx = 0;
          if (sfx) sfx.bossVoid();
          for (const side of [-1, 1]) {
            for (let k = 1; k <= 3; k++) {
              spawnProjectile(
                new SG.Projectile(cx, cy, side * (120 + k * 115), -210 - k * 45, {
                  radius: 9,
                  gravity: 960,
                  color: 0x8f2be0,
                  coreColor: 0xf3d4ff,
                  deflectable: false,
                  isVoidBlob: true
                })
              );
            }
          }
        }
        if (this.y + this.h >= this.floorY) {
          this.y = this.floorY - this.h;
          this.vy = 0;
          this.state = 'idle';
          this.stateTimer = 0.55 * cadenceMult;
        }
      } else if (this.state === 'voidOrchestra') {
        this.vx *= 0.85;
        this._applyPhysics(dt);
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          this.subStep = 1;
          this.stateTimer = 0.72;
          if (sfx) sfx.bossVoid();
          [
            { dx: -170, dy: -165 },
            { dx: 0, dy: -215 },
            { dx: 170, dy: -165 }
          ].forEach((o, i) => {
            const ox = SG.clamp(cx + o.dx, this.arenaLeft + 50, this.arenaRight - 50);
            const oy = Math.max(150, this.floorY + o.dy);
            this.orbs.push({ x: ox, y: oy, lockTimer: 0.58 + i * 0.18, fired: false });
          });
        } else if (this.subStep === 1 && this.stateTimer <= 0) {
          this.state = 'idle';
          this.stateTimer = 0.55 * cadenceMult;
        }
      } else if (this.state === 'giantVoidWave') {
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          const spawnLeft = pcx > 6740;
          this.x = spawnLeft ? this.arenaLeft + 24 : this.arenaRight - this.w - 24;
          this.y = this.floorY - this.h;
          this.facing = spawnLeft ? 1 : -1;
          this.subStep = 1;
          this.stateTimer = 0.62;
          if (sfx) sfx.bossScream();
          if (effects) effects.spawnRing(this.x + this.w / 2, cy, 90, 0xd982ff, 0.45);
        } else if (this.subStep === 1 && this.stateTimer <= 0) {
          this.subStep = 2;
          this.stateTimer = 0.55;
          if (sfx) sfx.bossWave();
          if (effects) effects.addShake(10, 0.45);
          const dir = this.facing;
          const startX = dir > 0 ? this.arenaLeft + 10 : this.arenaRight - 100;
          this.waves.push({
            x: startX,
            y: this.floorY - 155,
            w: 92,
            h: 155,
            vx: dir * 510,
            life: 2.8
          });
        } else if (this.subStep === 2 && this.stateTimer <= 0) {
          this.state = 'idle';
          this.stateTimer = 0.65;
        }
      } else if (this.state === 'lostMoulinet') {
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          this.subStep = 1;
          this.stateTimer = 0.66;
          const baseX = SG.clamp(pcx, this.arenaLeft + 180, this.arenaRight - 180);
          [
            { x1: baseX - 240, y1: this.floorY - 220, x2: baseX + 240, y2: this.floorY - 20 },
            { x1: baseX + 240, y1: this.floorY - 220, x2: baseX - 240, y2: this.floorY - 20 },
            { x1: this.arenaLeft + 80, y1: this.floorY - 60, x2: this.arenaRight - 80, y2: this.floorY - 60 }
          ].forEach((l) => {
            this.gridSlashes.push({
              x1: l.x1,
              y1: l.y1,
              x2: l.x2,
              y2: l.y2,
              warnTimer: 0.64,
              activeTimer: 0.22
            });
          });
          if (sfx) sfx.bossVoid();
        } else if (this.subStep === 1 && this.stateTimer <= 0) {
          this.x = SG.clamp(pcx - this.w / 2, this.arenaLeft + 40, this.arenaRight - this.w - 40);
          this.y = this.floorY - this.h;
          this.subStep = 2;
          this.stateTimer = 0.35;
          if (sfx) sfx.slash();
          if (effects) {
            effects.addShake(9, 0.25);
            effects.spawnRing(this.x + this.w / 2, this.floorY - 20, 120, 0xdf9cff, 0.32);
          }
        } else if (this.subStep === 2 && this.stateTimer <= 0) {
          this.state = 'idle';
          this.stateTimer = 0.6;
        }
      }

      this._syncPixi(dt);
    }

    _updateHazards(dt, player, spawnProjectile, projectiles, effects, sfx) {
      for (const pr of projectiles) {
        if (pr.isVoidBlob && pr.y + pr.radius >= this.floorY - 4) {
          pr.dead = true;
          this.voidPools.push({
            x: SG.clamp(pr.x - 36, this.arenaLeft + 8, this.arenaRight - 80),
            y: this.floorY - 14,
            w: 72,
            h: 14,
            timer: 2.6
          });
          if (effects) {
            effects.spawnParticles(pr.x, this.floorY - 6, 6, { color: 0xb54cff, speedMin: 40, speedMax: 130 });
          }
        }
      }

      for (let i = this.tentacles.length - 1; i >= 0; i--) {
        const t = this.tentacles[i];
        if (t.warnTimer > 0) {
          t.warnTimer -= dt;
        } else {
          t.activeTimer -= dt;
          t.h = Math.min(t.maxH, t.h + 1350 * dt);
          const box = { x: t.x, y: t.y - t.h, w: t.w, h: t.h };
          if (SG.rectsOverlap(player.getRect(), box)) {
            player.takeDamage(1, t.x + t.w / 2, effects, sfx);
          }
          if (t.activeTimer <= 0) this.tentacles.splice(i, 1);
        }
      }

      for (let i = this.voidPools.length - 1; i >= 0; i--) {
        const p = this.voidPools[i];
        p.timer -= dt;
        if (SG.rectsOverlap(player.getRect(), p)) {
          player.takeDamage(1, p.x + p.w / 2, effects, sfx);
        }
        if (p.timer <= 0) this.voidPools.splice(i, 1);
      }

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      for (let i = this.orbs.length - 1; i >= 0; i--) {
        const o = this.orbs[i];
        o.lockTimer -= dt;
        if (o.lockTimer <= 0 && !o.fired) {
          o.fired = true;
          const ang = Math.atan2(pcy - o.y, pcx - o.x);
          const spd = 465;
          spawnProjectile(
            new SG.Projectile(o.x, o.y, Math.cos(ang) * spd, Math.sin(ang) * spd, {
              radius: 7,
              color: 0xe6b8ff,
              coreColor: 0xffffff,
              deflectable: true
            })
          );
          if (sfx) sfx.enemyShoot();
          this.orbs.splice(i, 1);
        }
      }

      for (let i = this.waves.length - 1; i >= 0; i--) {
        const wv = this.waves[i];
        wv.life -= dt;
        wv.x += wv.vx * dt;
        if (SG.rectsOverlap(player.getRect(), wv)) {
          player.takeDamage(1, wv.x + wv.w / 2, effects, sfx);
        }
        if (wv.life <= 0 || wv.x > this.arenaRight + 60 || wv.x + wv.w < this.arenaLeft - 60) {
          this.waves.splice(i, 1);
        }
      }

      for (let i = this.gridSlashes.length - 1; i >= 0; i--) {
        const g = this.gridSlashes[i];
        if (g.warnTimer > 0) {
          g.warnTimer -= dt;
        } else {
          g.activeTimer -= dt;
          if (this._lineIntersectsRect(g.x1, g.y1, g.x2, g.y2, player.getRect(), 14)) {
            player.takeDamage(1, (g.x1 + g.x2) / 2, effects, sfx);
          }
          if (g.activeTimer <= 0) this.gridSlashes.splice(i, 1);
        }
      }
    }

    _lineIntersectsRect(x1, y1, x2, y2, rect, thickness) {
      const steps = 16;
      for (let i = 0; i <= steps; i++) {
        const t = i / steps;
        const px = x1 + (x2 - x1) * t;
        const py = y1 + (y2 - y1) * t;
        if (
          px >= rect.x - thickness &&
          px <= rect.x + rect.w + thickness &&
          py >= rect.y - thickness &&
          py <= rect.y + rect.h + thickness
        ) {
          return true;
        }
      }
      return false;
    }

    _applyPhysics(dt) {
      this.vy = Math.min(SG.CONST.MAX_FALL_SPEED, this.vy + SG.CONST.GRAVITY * dt);
      this.x += this.vx * dt;
      this.y += this.vy * dt;
      if (this.y + this.h >= this.floorY) {
        this.y = this.floorY - this.h;
        this.vy = 0;
      }
      this._clampArena();
    }

    _clampArena() {
      this.x = SG.clamp(this.x, this.arenaLeft + 10, this.arenaRight - this.w - 10);
      if (this.y < 60) this.y = 60;
      if (this.y + this.h > this.floorY) {
        this.y = this.floorY - this.h;
        this.vy = 0;
      }
    }

    _syncPixi(dt) {
      // Draw hazards
      const g = this.hazardGfx;
      g.clear();

      for (const p of this.voidPools) {
        g.beginFill(0x180824);
        g.drawRect(p.x, p.y, p.w, p.h);
        g.endFill();
        g.beginFill(0xc566ff);
        g.drawRect(p.x + 4, p.y, p.w - 8, 4);
        g.endFill();
      }

      for (const t of this.tentacles) {
        if (t.warnTimer > 0) {
          const pulse = 0.45 + 0.4 * Math.sin(this.animTime * 28);
          g.beginFill(0xb54cff, pulse);
          g.drawRect(t.x, t.y - 10, t.w, 10);
          g.endFill();
          g.lineStyle(2, 0xe8afff, pulse * 0.6);
          g.moveTo(t.x + t.w / 2, t.y);
          g.lineTo(t.x + t.w / 2, t.y - t.maxH);
          g.lineStyle(0);
        } else {
          g.beginFill(0x100718);
          g.lineStyle(2, 0xc56eff, 1);
          g.moveTo(t.x, t.y);
          g.lineTo(t.x + t.w * 0.28, t.y - t.h * 0.72);
          g.lineTo(t.x + t.w * 0.5, t.y - t.h);
          g.lineTo(t.x + t.w * 0.72, t.y - t.h * 0.72);
          g.lineTo(t.x + t.w, t.y);
          g.closePath();
          g.endFill();
          g.lineStyle(0);
        }
      }

      for (const o of this.orbs) {
        g.beginFill(0xb54cff, 0.35);
        g.drawCircle(o.x, o.y, 18 + Math.sin(this.animTime * 20) * 3);
        g.endFill();
        g.beginFill(0xf2dcff, 1);
        g.drawCircle(o.x, o.y, 11);
        g.endFill();
      }

      for (const wv of this.waves) {
        g.beginFill(0x6a18ad, 0.92);
        g.lineStyle(3, 0xf5dcff, 0.95);
        g.moveTo(wv.x, wv.y + wv.h);
        g.quadraticCurveTo(wv.x + wv.w * 0.5, wv.y - 24, wv.x + wv.w, wv.y + wv.h);
        g.closePath();
        g.endFill();
        g.lineStyle(0);
      }

      for (const gs of this.gridSlashes) {
        if (gs.warnTimer > 0) {
          g.lineStyle(3, 0xdf9cff, 0.65);
        } else {
          g.lineStyle(14, 0xffffff, 0.95);
        }
        g.moveTo(gs.x1, gs.y1);
        g.lineTo(gs.x2, gs.y2);
        g.lineStyle(0);
      }

      if (this.state === 'diveEmerge' && this.subStep === 1) {
        g.lineStyle(3, 0xd482ff, 0.9);
        g.drawEllipse(this.diveTargetX, this.floorY - 4, 34 + Math.sin(this.animTime * 30) * 6, 8);
        g.lineStyle(0);
      }

      // Parry shield ring & sliding telegraph glint
      if (this.visible && !this.defeated) {
        const cx = this.x + this.w / 2;
        const cy = this.y + this.h / 2;
        if (this.state === 'parryStance') {
          g.lineStyle(2.5, 0xffeead, 0.9);
          g.drawCircle(cx, cy, 38);
          g.lineStyle(0);
        } else if (this.state === 'slidingCharge' && this.subStep === 0) {
          g.lineStyle(2.5, 0xffffff, 0.95);
          g.moveTo(cx + this.facing * 16 - 16, cy - 6);
          g.lineTo(cx + this.facing * 16 + 16, cy - 6);
          g.moveTo(cx + this.facing * 16, cy - 22);
          g.lineTo(cx + this.facing * 16, cy + 10);
          g.lineStyle(0);
        }
      }

      // Sync Boss Skeletal Rig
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
        this.rig.setTint(this.hurtFlash > 0 ? 0xffbbff : this.phase >= 3 ? 0xfff3d6 : 0xffffff);
        this.rig.update(dt);
        this.rig.root.position.set(this.x + this.w / 2, this.y + this.h / 2);
      }
    }
  }

  SG.LostLaceBoss = LostLaceBoss;
})(window);
