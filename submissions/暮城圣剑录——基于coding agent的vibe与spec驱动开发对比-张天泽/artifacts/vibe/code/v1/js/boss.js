(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class LostLaceBoss {
    constructor() {
      this.w = 34;
      this.h = 54;
      this.maxHp = 520;
      this.hp = this.maxHp;
      this.phase = 1; // 1 -> 2 (<= 66%) -> 3 (<= 33%)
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

      // Active damage hitboxes tied to boss melee moves
      this.attackHitbox = null;

      // Sub-hazards
      this.tentacles = [];   // { x, y, w, h, warnTimer, activeTimer, maxH }
      this.voidPools = [];   // { x, y, w, h, timer }
      this.orbs = [];        // { x, y, targetX, targetY, lockTimer, fireTimer }
      this.waves = [];       // { x, y, w, h, vx, life }
      this.gridSlashes = []; // { x1, y1, x2, y2, warnTimer, activeTimer, dashed }

      this.diveTargetX = 6740;
      this.slideTentacleTimer = 0;
      this.moulinetQueue = [];
      this.spinAngle = 0;
      this.phaseTransitionQueue = [];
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
      this.moulinetQueue.length = 0;
      this.phaseTransitionQueue.length = 0;
    }

    activate(sfx, effects) {
      if (this.active || this.defeated) return;
      this.active = true;
      this.state = 'intro';
      this.stateTimer = 0.85;
      if (sfx) sfx.bossScream();
      if (effects) {
        effects.addShake(9, 0.45);
        effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 130, '#b54cff', 0.45);
      }
    }

    getRect() {
      if (!this.visible) return { x: -9999, y: -9999, w: 0, h: 0 };
      return { x: this.x, y: this.y, w: this.w, h: this.h };
    }

    // Returns 'hit' | 'parried' | 'ignored'
    receiveSlash(dmg, player, effects, sfx) {
      if (!this.active || this.defeated || !this.visible) return 'ignored';

      // Parry Stance! Counterattack if struck
      if (this.state === 'parryStance' && !this.parryTriggered) {
        this.parryTriggered = true;
        if (sfx) sfx.parry();
        if (effects) {
          effects.addHitStop(0.08);
          effects.addShake(7, 0.2);
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 68, '#ffffff', 0.22);
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 16, {
            color: '#f5e7c4',
            speedMin: 120,
            speedMax: 340
          });
        }
        // Trigger immediate counterattack!
        this._enterParryCounter(player, sfx, effects);
        return 'parried';
      }

      this.hp = Math.max(0, this.hp - dmg);
      this.hurtFlash = 0.12;
      if (sfx) sfx.hit();
      if (effects) {
        effects.addHitStop(0.035);
        effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 9, {
          color: '#d482ff',
          speedMin: 70,
          speedMax: 240
        });
      }

      // Check Phase Escalation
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
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 210, '#f2cf88', 0.65);
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 42, {
            color: '#e6c2ff',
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
        // Counter 1: rapid forward thrust flurry
        this.state = 'parryCounterThrust';
        this.facing = pcx >= this.x + this.w / 2 ? 1 : -1;
        this.stateTimer = 0.26;
        this.subStep = 0;
      } else {
        // Counter 2: void blink behind & above player, diagonal slash down
        this.state = 'parryCounterBlink';
        this.stateTimer = 0.16;
        this.subStep = 0;
        if (effects) {
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 12, {
            color: '#9e3cff',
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

      if (this.phase >= 2) {
        pool.push('groundTentacles', 'voidBlobs', 'voidOrchestra');
      }
      if (this.phase >= 3) {
        pool.push('giantVoidWave', 'lostMoulinet');
      }

      // Avoid repeating the exact same skill back-to-back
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
          this.stateTimer = 0.42; // crouch telegraph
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

    update(dt, player, projectiles, effects, sfx) {
      this.animTime += dt;
      if (this.hurtFlash > 0) this.hurtFlash = Math.max(0, this.hurtFlash - dt);

      this._updateHazards(dt, player, projectiles, effects, sfx);

      if (!this.active || this.defeated) return;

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
        // Subtle fencing footwork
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
            effects.spawnRing(cx, cy, 240, this.phase >= 3 ? '#f2cf88' : '#b54cff', 0.5);
          }
          this.subStep = 0;
        }
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) {
          this.state = 'idle';
          this.stateTimer = 0.25;
        }
      } else if (this.state === 'tripleSlash') {
        // subStep 0,2,4: brief windup -> subStep 1,3,5: lunging slash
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
              effects.spawnSlashArc(cx + this.facing * 26, cy, this.facing, this.facing > 0 ? 0 : 180, 68, '#f4ede2', true);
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
          // Telegraph crouch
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
        this.spinAngle += dt * 22;
        if (this.subStep === 0) {
          // Rising spinning slash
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
          // Apex hover & aim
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
          // Diagonal plunge to floor
          this.x += this.vx * dt;
          this.y += this.vy * dt;
          this.attackHitbox = { x: this.x - 10, y: this.y - 6, w: this.w + 20, h: this.h + 16 };
          if (this.y + this.h >= this.floorY) {
            this.y = this.floorY - this.h;
            this.vy = 0;
            this.vx *= 0.35;
            if (effects) {
              effects.addShake(6, 0.16);
              effects.spawnParticles(cx, this.floorY, 10, { color: '#b54cff', speedMin: 60, speedMax: 220 });
            }
            this.state = 'idle';
            this.stateTimer = 0.45 * cadenceMult;
          }
        }
        this._clampArena();
      } else if (this.state === 'diveEmerge') {
        this.stateTimer -= dt;
        if (this.subStep === 0) {
          // Sinking into void floor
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
          // Hidden, telegraphing ripples at diveTargetX
          if (this.stateTimer <= 0) {
            this.x = this.diveTargetX - this.w / 2;
            this.y = this.floorY - this.h;
            this.visible = true;
            this.facing = pcx >= this.diveTargetX ? 1 : -1;
            this.vy = -340;
            this.vx = this.facing * 90;
            this.subStep = 2;
            this.stateTimer = 0.35;
            if (effects) {
              effects.spawnRing(this.diveTargetX, this.floorY - 12, 58, '#b54cff', 0.28);
            }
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
          // 3 staggered tentacles targeting player X & flanking
          const targets = [pcx, pcx - 105, pcx + 105];
          targets.forEach((tx, idx) => {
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
          // Launch 6 arcing void blobs (3 left, 3 right)
          for (const side of [-1, 1]) {
            for (let k = 1; k <= 3; k++) {
              projectiles.push(
                new SG.Projectile(cx, cy, side * (120 + k * 115), -210 - k * 45, {
                  radius: 9,
                  gravity: 960,
                  color: '#8f2be0',
                  coreColor: '#f3d4ff',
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
          const offsets = [
            { dx: -170, dy: -165 },
            { dx: 0, dy: -215 },
            { dx: 170, dy: -165 }
          ];
          offsets.forEach((o, i) => {
            const ox = SG.clamp(cx + o.dx, this.arenaLeft + 50, this.arenaRight - 50);
            const oy = Math.max(150, this.floorY + o.dy);
            this.orbs.push({
              x: ox,
              y: oy,
              lockTimer: 0.58 + i * 0.18,
              fired: false
            });
          });
        } else if (this.subStep === 1 && this.stateTimer <= 0) {
          this.state = 'idle';
          this.stateTimer = 0.55 * cadenceMult;
        }
      } else if (this.state === 'giantVoidWave') {
        this.stateTimer -= dt;
        if (this.subStep === 0 && this.stateTimer <= 0) {
          // Teleport to far edge opposite player
          const spawnLeft = pcx > 6740;
          this.x = spawnLeft ? this.arenaLeft + 24 : this.arenaRight - this.w - 24;
          this.y = this.floorY - this.h;
          this.facing = spawnLeft ? 1 : -1;
          this.subStep = 1;
          this.stateTimer = 0.62;
          if (sfx) sfx.bossScream();
          if (effects) effects.spawnRing(this.x + this.w / 2, cy, 90, '#d982ff', 0.45);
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
          this.moulinetQueue = [];
          const baseX = SG.clamp(pcx, this.arenaLeft + 180, this.arenaRight - 180);
          const lines = [
            { x1: baseX - 240, y1: this.floorY - 220, x2: baseX + 240, y2: this.floorY - 20 },
            { x1: baseX + 240, y1: this.floorY - 220, x2: baseX - 240, y2: this.floorY - 20 },
            { x1: this.arenaLeft + 80, y1: this.floorY - 60, x2: this.arenaRight - 80, y2: this.floorY - 60 }
          ];
          for (const l of lines) {
            this.gridSlashes.push({
              x1: l.x1,
              y1: l.y1,
              x2: l.x2,
              y2: l.y2,
              warnTimer: 0.64,
              activeTimer: 0.22
            });
          }
          if (sfx) sfx.bossVoid();
        } else if (this.subStep === 1 && this.stateTimer <= 0) {
          // Blitz teleport through final point and crash land
          this.x = SG.clamp(pcx - this.w / 2, this.arenaLeft + 40, this.arenaRight - this.w - 40);
          this.y = this.floorY - this.h;
          this.subStep = 2;
          this.stateTimer = 0.35;
          if (sfx) sfx.slash();
          if (effects) {
            effects.addShake(9, 0.25);
            effects.spawnRing(this.x + this.w / 2, this.floorY - 20, 120, '#df9cff', 0.32);
          }
        } else if (this.subStep === 2 && this.stateTimer <= 0) {
          this.state = 'idle';
          this.stateTimer = 0.6;
        }
      }
    }

    _updateHazards(dt, player, projectiles, effects, sfx) {
      // Convert landed void blobs into hazard pools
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
            effects.spawnParticles(pr.x, this.floorY - 6, 6, { color: '#b54cff', speedMin: 40, speedMax: 130 });
          }
        }
      }

      // Tentacles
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
          if (t.activeTimer <= 0) {
            this.tentacles.splice(i, 1);
          }
        }
      }

      // Void pools
      for (let i = this.voidPools.length - 1; i >= 0; i--) {
        const p = this.voidPools[i];
        p.timer -= dt;
        if (SG.rectsOverlap(player.getRect(), p)) {
          player.takeDamage(1, p.x + p.w / 2, effects, sfx);
        }
        if (p.timer <= 0) this.voidPools.splice(i, 1);
      }

      // Void Orchestra Orbs
      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      for (let i = this.orbs.length - 1; i >= 0; i--) {
        const o = this.orbs[i];
        o.lockTimer -= dt;
        if (o.lockTimer <= 0 && !o.fired) {
          o.fired = true;
          const ang = Math.atan2(pcy - o.y, pcx - o.x);
          const spd = 465;
          projectiles.push(
            new SG.Projectile(o.x, o.y, Math.cos(ang) * spd, Math.sin(ang) * spd, {
              radius: 7,
              color: '#e6b8ff',
              coreColor: '#ffffff',
              deflectable: true
            })
          );
          if (sfx) sfx.enemyShoot();
          this.orbs.splice(i, 1);
        }
      }

      // Giant Void Waves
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

      // Grid Slashes (Lost Moulinet)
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
      // Sample along segment for crisp, exact collision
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

    render(ctx, camX, camY) {
      // Render Sub-Hazards first
      // 1. Void Pools
      for (const p of this.voidPools) {
        const sx = p.x - camX;
        const sy = p.y - camY;
        ctx.save();
        ctx.fillStyle = '#180824';
        ctx.fillRect(sx, sy, p.w, p.h);
        ctx.fillStyle = '#c566ff';
        ctx.fillRect(sx + 4, sy, p.w - 8, 4);
        ctx.restore();
      }

      // 2. Void Tentacles
      for (const t of this.tentacles) {
        const sx = t.x - camX;
        const sy = t.y - camY;
        ctx.save();
        if (t.warnTimer > 0) {
          const pulse = 0.45 + 0.4 * Math.sin(this.animTime * 28);
          ctx.fillStyle = `rgba(181, 76, 255, ${pulse})`;
          ctx.fillRect(sx, sy - 10, t.w, 10);
          ctx.strokeStyle = `rgba(232, 175, 255, ${pulse * 0.6})`;
          ctx.setLineDash([5, 5]);
          ctx.beginPath();
          ctx.moveTo(sx + t.w / 2, sy);
          ctx.lineTo(sx + t.w / 2, sy - t.maxH);
          ctx.stroke();
        } else {
          ctx.fillStyle = '#100718';
          ctx.strokeStyle = '#c56eff';
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(sx, sy);
          ctx.lineTo(sx + t.w * 0.28, sy - t.h * 0.72);
          ctx.lineTo(sx + t.w * 0.5, sy - t.h);
          ctx.lineTo(sx + t.w * 0.72, sy - t.h * 0.72);
          ctx.lineTo(sx + t.w, sy);
          ctx.closePath();
          ctx.fill();
          ctx.stroke();
        }
        ctx.restore();
      }

      // 3. Void Orchestra Orbs & Sightlines
      for (const o of this.orbs) {
        const sx = o.x - camX;
        const sy = o.y - camY;
        ctx.save();
        ctx.fillStyle = '#f2dcff';
        ctx.shadowColor = '#b54cff';
        ctx.shadowBlur = 14;
        ctx.beginPath();
        ctx.arc(sx, sy, 12 + Math.sin(this.animTime * 20) * 2, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      // 4. Giant Void Waves
      for (const wv of this.waves) {
        const sx = wv.x - camX;
        const sy = wv.y - camY;
        ctx.save();
        const grad = ctx.createLinearGradient(sx, sy, sx, sy + wv.h);
        grad.addColorStop(0, '#df9cff');
        grad.addColorStop(0.25, '#6a18ad');
        grad.addColorStop(1, '#0d0516');
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.moveTo(sx, sy + wv.h);
        ctx.quadraticCurveTo(sx + wv.w * 0.5, sy - 24, sx + wv.w, sy + wv.h);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = '#f5dcff';
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.restore();
      }

      // 5. Grid Slashes (Lost Moulinet)
      for (const g of this.gridSlashes) {
        ctx.save();
        if (g.warnTimer > 0) {
          ctx.strokeStyle = 'rgba(223, 156, 255, 0.65)';
          ctx.lineWidth = 3;
          ctx.setLineDash([10, 8]);
        } else {
          ctx.strokeStyle = '#ffffff';
          ctx.shadowColor = '#c55bff';
          ctx.shadowBlur = 16;
          ctx.lineWidth = 14;
        }
        ctx.beginPath();
        ctx.moveTo(g.x1 - camX, g.y1 - camY);
        ctx.lineTo(g.x2 - camX, g.y2 - camY);
        ctx.stroke();
        ctx.restore();
      }

      // Dive ripple telegraph
      if (this.state === 'diveEmerge' && this.subStep === 1) {
        const tx = this.diveTargetX - camX;
        const ty = this.floorY - camY;
        ctx.save();
        ctx.strokeStyle = '#d482ff';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.ellipse(tx, ty - 4, 34 + Math.sin(this.animTime * 30) * 6, 8, 0, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      if (!this.visible || this.defeated) return;

      // Render Lost Lace body
      const sx = this.x - camX;
      const sy = this.y - camY;
      const cx = sx + this.w / 2;
      const cy = sy + this.h / 2;

      ctx.save();
      ctx.translate(cx, cy);
      if (this.hurtFlash > 0) ctx.filter = 'brightness(2.5)';

      if (this.state === 'spinningJumpDive' && this.subStep === 0) {
        ctx.rotate(this.spinAngle);
      }

      // Void aura
      const auraColor = this.phase >= 3 ? 'rgba(242, 207, 136, 0.35)' : 'rgba(181, 76, 255, 0.32)';
      ctx.fillStyle = auraColor;
      ctx.beginPath();
      ctx.arc(0, 0, 30, 0, Math.PI * 2);
      ctx.fill();

      // Void-corrupted silk dress & twin-bun silhouette
      ctx.fillStyle = '#0e0817';
      ctx.strokeStyle = this.phase >= 2 ? '#df9cff' : '#9c52d4';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(0, -14);
      ctx.lineTo(15, 22);
      ctx.lineTo(6, 26);
      ctx.lineTo(0, 20);
      ctx.lineTo(-6, 26);
      ctx.lineTo(-15, 22);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Void-tainted head + croissant twin buns
      ctx.fillStyle = '#1d1229';
      ctx.beginPath();
      ctx.arc(-11, -18, 7, 0, Math.PI * 2);
      ctx.arc(11, -18, 7, 0, Math.PI * 2);
      ctx.arc(0, -16, 10, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Glowing void eyes
      ctx.fillStyle = this.phase >= 3 ? '#ffe8a3' : '#e49eff';
      ctx.beginPath();
      ctx.ellipse(this.facing * 4 - 3, -15, 2.4, 3.6, 0, 0, Math.PI * 2);
      ctx.ellipse(this.facing * 4 + 3, -15, 2.4, 3.6, 0, 0, Math.PI * 2);
      ctx.fill();

      // Pin/Needle weapon or Parry Guard Stance
      ctx.strokeStyle = this.state === 'parryStance' ? '#fff3c4' : '#e6d8ff';
      ctx.lineWidth = this.state === 'parryStance' ? 3.5 : 2.5;
      ctx.beginPath();
      if (this.state === 'parryStance') {
        ctx.moveTo(this.facing * 12, -26);
        ctx.lineTo(this.facing * 16, 14);
      } else {
        ctx.moveTo(-this.facing * 10, 4);
        ctx.lineTo(this.facing * 36, -6);
      }
      ctx.stroke();

      // Parry shield ring cue
      if (this.state === 'parryStance') {
        ctx.strokeStyle = 'rgba(255, 238, 173, 0.85)';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(0, 0, 32, -Math.PI * 0.6, Math.PI * 0.6);
        ctx.stroke();
      }

      // Sliding charge telegraph glint
      if (this.state === 'slidingCharge' && this.subStep === 0) {
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.moveTo(this.facing * 14 - 16, -6);
        ctx.lineTo(this.facing * 14 + 16, -6);
        ctx.moveTo(this.facing * 14, -22);
        ctx.lineTo(this.facing * 14, 10);
        ctx.stroke();
      }

      ctx.restore();
    }
  }

  SG.LostLaceBoss = LostLaceBoss;
})(window);
