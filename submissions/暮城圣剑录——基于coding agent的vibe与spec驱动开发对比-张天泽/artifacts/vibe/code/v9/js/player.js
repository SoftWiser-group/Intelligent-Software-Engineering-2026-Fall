(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Player {
    constructor(x, y, assets) {
      const C = SG.CONST.PLAYER;
      this.x = x; this.y = y; this.w = C.W; this.h = C.H;
      this.vx = 0; this.vy = 0; this.facing = 1;

      this.hp = C.MAX_HP; this.maxHp = C.MAX_HP;
      this.silk = 45; this.maxSilk = C.MAX_SILK;

      this.gold = 0;
      this.inventory = [];
      this.equipped = [];
      this.maxEquipSlots = 3;
      this.hpUpgrades = 0;
      this.manaUpgrades = 0;
      this.randomFn = () => Math.random();

      this.onGround = false;
      this.canDoubleJump = true;
      this.canAirDash = true;
      this.gliding = false;
      this.wallSliding = false;
      this.wallDir = 0;
      this.lastWallDir = 0;
      this.wallCoyoteTimer = 0;
      this.wallReattachTimer = 0;

      this.coyoteTimer = 0;
      this.jumpBufferTimer = 0;

      this.dashing = false;
      this.dashTimer = 0;
      this.dashCooldown = 0;
      this.dashDir = 1;
      this.afterimageTimer = 0;

      this.slashCooldown = 0;
      this.slashTimer = 0;
      this.slashDir = 'front';
      this.slashFacing = 1;
      this.slashHitSet = new Set();

      this.healing = false;
      this.healTimer = 0;
      this.healParticleTimer = 0;

      this.sitting = false;
      this.sittingBench = null;

      this.invulnTimer = 0;
      this.hurtFlashTimer = 0;
      this.glideParticleTimer = 0;
      this.doubleJumpAnimTimer = 0;

      this.rig = assets ? SG.createPlayerRig(assets) : null;
      this.container = this.rig ? this.rig.root : new PIXI.Container();
    }

    resetAt(x, y, fullRestore = true) {
      this.x = x; this.y = y; this.vx = 0; this.vy = 0;
      this.onGround = false; this.canDoubleJump = true; this.canAirDash = true;
      this.gliding = false; this.wallSliding = false; this.wallDir = 0;
      this.wallCoyoteTimer = 0; this.wallReattachTimer = 0;
      this.dashing = false; this.dashTimer = 0; this.dashCooldown = 0;
      this.slashTimer = 0; this.healing = false; this.healTimer = 0;
      this.sitting = false; this.sittingBench = null; this.invulnTimer = 0.5;
      if (fullRestore) { this.hp = this.maxHp; this.silk = Math.min(this.maxSilk, Math.max(this.silk, 45)); }
      if (this.rig) this.rig.play('idle', 0.01, true);
    }

    resetProgression() {
      this.gold = 0;
      this.inventory = [];
      this.equipped = [];
      this.hpUpgrades = 0;
      this.manaUpgrades = 0;
      this.maxHp = SG.CONST.PLAYER.MAX_HP;
      this.maxSilk = SG.CONST.PLAYER.MAX_SILK;
      this.hp = this.maxHp;
      this.silk = 45;
    }

    hasOwned(itemId) { return this.inventory.includes(itemId); }
    hasEquipped(itemId) { return this.equipped.includes(itemId); }

    addItem(itemId) {
      if (!this.inventory.includes(itemId)) this.inventory.push(itemId);
    }

    toggleEquip(itemId) {
      if (!this.hasOwned(itemId)) return { ok: false, reason: 'not_owned' };
      const idx = this.equipped.indexOf(itemId);
      if (idx >= 0) {
        this.equipped.splice(idx, 1);
        return { ok: true, action: 'unequipped' };
      }
      if (this.equipped.length >= this.maxEquipSlots) {
        return { ok: false, reason: 'full' };
      }
      this.equipped.push(itemId);
      return { ok: true, action: 'equipped' };
    }

    applyStatUpgrade(stat, amount) {
      if (stat === 'hp') {
        this.hpUpgrades += 1;
        this.maxHp += amount;
        this.hp = Math.min(this.maxHp, this.hp + amount);
      } else if (stat === 'mana') {
        this.manaUpgrades += 1;
        this.maxSilk += amount;
        this.silk = Math.min(this.maxSilk, this.silk + amount);
      }
    }

    getSlashDamage() {
      const base = SG.CONST.PLAYER.SLASH_DAMAGE;
      return this.hasEquipped('damage_scroll') ? Math.round(base * 1.5) : base;
    }

    sitOnBench(bench, effects, sfx) {
      this.sitting = true; this.sittingBench = bench;
      this.healing = false; this.dashing = false; this.gliding = false; this.wallSliding = false;
      this.vx = 0; this.vy = 0;
      this.x = bench.x + bench.w / 2 - this.w / 2;
      this.y = bench.y + bench.h - this.h;
      this.hp = this.maxHp; this.silk = Math.max(this.silk, 65);
      if (sfx) sfx.benchRest();
      if (effects) {
        effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 64, 0xf4dca6, 0.38);
        effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 14, { color: 0xffe484, gravity: -60 });
      }
      if (this.rig) this.rig.play('sit', 0.06, true);
    }

    standUp() { this.sitting = false; this.sittingBench = null; }
    getRect() { return { x: this.x, y: this.y, w: this.w, h: this.h }; }

    getSlashBox() {
      if (this.slashTimer <= 0) return null;
      const cx = this.x + this.w / 2, cy = this.y + this.h / 2;
      if (this.slashDir === 'up') return { x: cx - 30, y: this.y - 70, w: 60, h: 76 };
      if (this.slashDir === 'down') return { x: cx - 30, y: this.y + this.h - 6, w: 60, h: 74 };
      if (this.slashFacing > 0) return { x: this.x + this.w - 4, y: cy - 26, w: 84, h: 52 };
      return { x: this.x - 80, y: cy - 26, w: 84, h: 52 };
    }

    gainSilk(amount) { this.silk = SG.clamp(this.silk + amount, 0, this.maxSilk); }

    takeDamage(amount, sourceX, effects, sfx, opts = {}) {
      if (this.invulnTimer > 0 || this.hp <= 0) return false;
      if (!opts.ignoreLucky && this.hasEquipped('lucky_dice') && this.randomFn() < 0.30) {
        this.invulnTimer = 0.65;
        if (sfx) sfx.luckyDodge();
        if (effects) {
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 58, 0xffe478, 0.32);
          effects.spawnHitFlare(this.x + this.w / 2, this.y + this.h / 2, 0xfff2b2, 125);
          effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 12, { color: 0xffcf56 });
        }
        return 'immune';
      }
      this.hp = Math.max(0, this.hp - amount);
      this.invulnTimer = SG.CONST.PLAYER.HURT_INVULN;
      this.hurtFlashTimer = 0.25;
      this.dashing = false; this.gliding = false;
      this.sitting = false; this.sittingBench = null;
      if (this.healing) { this.healing = false; this.healTimer = 0; }

      const knockDir = this.x + this.w / 2 < sourceX ? -1 : 1;
      this.vx = knockDir * 250; this.vy = -290;

      if (this.rig) this.rig.play('hurt', 0.03, true);
      if (sfx) sfx.hurt();
      if (effects) {
        effects.addHitStop(0.06);
        effects.addShake(8, 0.22);
        effects.spawnHitFlare(this.x + this.w / 2, this.y + this.h / 2, 0xff7088, 120);
        effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 16, { color: 0xffffff });
      }
      return true;
    }

    update(dt, input, level, effects, sfx) {
      const C = SG.CONST.PLAYER;

      if (this.invulnTimer > 0) this.invulnTimer = Math.max(0, this.invulnTimer - dt);
      if (this.hurtFlashTimer > 0) this.hurtFlashTimer = Math.max(0, this.hurtFlashTimer - dt);
      if (this.dashCooldown > 0) this.dashCooldown = Math.max(0, this.dashCooldown - dt);
      if (this.slashCooldown > 0) this.slashCooldown = Math.max(0, this.slashCooldown - dt);
      if (this.wallReattachTimer > 0) this.wallReattachTimer = Math.max(0, this.wallReattachTimer - dt);
      if (this.doubleJumpAnimTimer > 0) this.doubleJumpAnimTimer = Math.max(0, this.doubleJumpAnimTimer - dt);
      if (this.slashTimer > 0) this.slashTimer = Math.max(0, this.slashTimer - dt);

      if (this.sitting) {
        this.vx = 0; this.vy = 0;
        if (
          input.wasPressed('ArrowLeft') || input.wasPressed('ArrowRight') ||
          input.wasPressed('ArrowDown') || input.wasPressed('KeyZ') ||
          input.wasPressed('KeyX') || input.wasPressed('ShiftLeft')
        ) {
          this.standUp();
        } else {
          this._updateAnimation(dt);
          return;
        }
      }

      if (this.healing) {
        this.vx = 0; this.vy = 0;
        this.gliding = false; this.wallSliding = false; this.dashing = false;
        this.slashTimer = 0; this.jumpBufferTimer = 0;

        this.healTimer -= dt;
        this.healParticleTimer -= dt;
        if (this.healParticleTimer <= 0 && effects) {
          this.healParticleTimer = 0.07;
          const cx = this.x + this.w / 2, cy = this.y + this.h / 2;
          const ang = Math.random() * Math.PI * 2;
          effects.spawnParticles(cx + Math.cos(ang) * 48, cy + Math.sin(ang) * 48, 2, {
            color: 0xf4dca6, speedMin: 20, speedMax: 55,
            angleMin: ang + Math.PI - 0.3, angleMax: ang + Math.PI + 0.3,
            gravity: 0, lifeMin: 0.2, lifeMax: 0.35
          });
        }

        if (this.healTimer <= 0) {
          this.healing = false; this.healTimer = 0;
          this.silk = Math.max(0, this.silk - C.HEAL_COST);
          this.hp = Math.min(this.maxHp, this.hp + C.HEAL_AMOUNT);
          if (sfx) sfx.heal();
          if (effects) {
            const hx = this.x + this.w / 2, hy = this.y + this.h / 2;
            effects.spawnHitFlare(hx, hy, 0xfff2b2, 150);
            effects.spawnRays(hx, hy, 230, 0xfff0be, 0.7);
            effects.spawnRing(hx, hy, 74, 0xf4dca6, 0.36);
            effects.spawnSparkles(hx, hy, 8, { color: [0xffffff, 0xfff2b2, 0x9fe4ff], speedMax: 150 });
            effects.spawnPetals(hx, hy, 6, { speedMax: 180 });
          }
        }
        this._updateAnimation(dt);
        return;
      }

      const left = input.isDown('ArrowLeft');
      const right = input.isDown('ArrowRight');
      const up = input.isDown('ArrowUp');
      const down = input.isDown('ArrowDown');
      const moveInput = (right ? 1 : 0) - (left ? 1 : 0);

      if (input.wasPressed('KeyC') && !this.dashing && this.silk >= C.HEAL_COST && this.hp < this.maxHp) {
        this.healing = true; this.healTimer = C.HEAL_DURATION; this.healParticleTimer = 0;
        this.vx = 0; this.vy = 0; this.gliding = false; this.wallSliding = false; this.slashTimer = 0;
        if (sfx) sfx.healCast();
        if (this.rig) this.rig.play('heal', 0.05, true);
        this._updateAnimation(dt);
        return;
      }

      if (!this.dashing && moveInput !== 0) this.facing = moveInput;

      if (input.wasPressed('KeyZ')) this.jumpBufferTimer = C.JUMP_BUFFER;
      else if (this.jumpBufferTimer > 0) this.jumpBufferTimer = Math.max(0, this.jumpBufferTimer - dt);

      if (
        input.wasPressed('ShiftLeft') && !this.dashing && this.dashCooldown <= 0 &&
        (this.onGround || this.wallSliding || this.canAirDash)
      ) {
        this.dashing = true; this.gliding = false;
        this.dashTimer = C.DASH_DURATION; this.dashCooldown = C.DASH_COOLDOWN;
        if (this.wallSliding && this.wallDir !== 0 && moveInput === 0) this.dashDir = -this.wallDir;
        else this.dashDir = moveInput !== 0 ? moveInput : this.facing;
        this.facing = this.dashDir;
        if (!this.onGround && !this.wallSliding) this.canAirDash = false;
        this.wallSliding = false;
        this.invulnTimer = Math.max(this.invulnTimer, 0.14);
        this.vx = this.dashDir * C.DASH_SPEED; this.vy = 0;
        if (sfx) sfx.dash();
        if (effects) {
          effects.spawnSmoke(this.x + this.w / 2, this.y + this.h - 4, 3, { color: 0xe6eefc, size: 38 });
          effects.spawnSparks(this.x + this.w / 2, this.y + this.h / 2, 6, { color: 0x9fe4ff });
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 30, 0x9fe4ff, 0.2);
        }
      }

      if (input.wasPressed('KeyX') && this.slashCooldown <= 0) {
        this.slashCooldown = C.SLASH_COOLDOWN;
        this.slashTimer = C.SLASH_ACTIVE;
        this.slashHitSet.clear();
        this.slashFacing = this.facing;

        if (up) { this.slashDir = 'up'; if (this.rig) this.rig.play('slashUp', 0.02, true); }
        else if (down && !this.onGround) { this.slashDir = 'down'; if (this.rig) this.rig.play('slashDown', 0.02, true); }
        else { this.slashDir = 'front'; if (this.rig) this.rig.play('slashFront', 0.02, true); }

        if (sfx) sfx.slash();
        if (effects) {
          const cx = this.x + this.w / 2, cy = this.y + this.h / 2;
          if (this.slashDir === 'up') effects.spawnSlashArc(cx, cy - 22, 1, -90, 58, 0xfff2b2);
          else if (this.slashDir === 'down') effects.spawnSlashArc(cx, cy + 22, 1, 90, 58, 0xfff2b2);
          else effects.spawnSlashArc(cx + this.slashFacing * 24, cy, this.slashFacing, this.slashFacing > 0 ? 0 : 180, 62, 0xfff2b2);
        }
      }

      if (this.dashing) {
        this.dashTimer -= dt;
        this.vx = this.dashDir * C.DASH_SPEED; this.vy = 0;
        this.afterimageTimer -= dt;
        if (this.afterimageTimer <= 0) {
          this.afterimageTimer = 0.032;
          if (effects) effects.spawnAfterimage(this.x, this.y, this.w, this.h, this.facing, 0x42c8ff);
        }
        if (this.dashTimer <= 0) { this.dashing = false; this.vx = this.dashDir * C.MOVE_SPEED * 0.72; }
      } else {
        const targetVx = moveInput * C.MOVE_SPEED;
        const accel = this.onGround ? C.GROUND_ACCEL : C.AIR_ACCEL;
        if (this.vx < targetVx) this.vx = Math.min(targetVx, this.vx + accel * dt);
        else if (this.vx > targetVx) this.vx = Math.max(targetVx, this.vx - accel * dt);

        if (this.onGround) {
          this.coyoteTimer = C.COYOTE_TIME; this.canDoubleJump = true; this.canAirDash = true;
        } else {
          this.coyoteTimer = Math.max(0, this.coyoteTimer - dt);
        }

        if (this.wallSliding) {
          this.wallCoyoteTimer = C.WALL_COYOTE_TIME; this.lastWallDir = this.wallDir;
        } else {
          this.wallCoyoteTimer = Math.max(0, this.wallCoyoteTimer - dt);
        }

        if (this.jumpBufferTimer > 0) {
          if (this.coyoteTimer > 0) {
            this.vy = C.JUMP_VEL; this.onGround = false; this.coyoteTimer = 0; this.jumpBufferTimer = 0; this.gliding = false;
            if (sfx) sfx.jump();
            if (effects) effects.spawnSmoke(this.x + this.w / 2, this.y + this.h, 2, { color: 0xf2ebe0, size: 30 });
          } else if (this.wallSliding || this.wallCoyoteTimer > 0) {
            const wDir = this.wallSliding ? this.wallDir : this.lastWallDir;
            this.vy = C.WALL_JUMP_VY;
            if (moveInput !== 0) {
              this.vx = moveInput * C.MOVE_SPEED; this.facing = moveInput;
              if (moveInput === wDir) this.x -= wDir * 2;
            } else {
              this.vx = -wDir * C.WALL_JUMP_NEUTRAL_VX; this.facing = -wDir;
            }
            this.wallSliding = false; this.wallCoyoteTimer = 0; this.wallReattachTimer = C.WALL_REATTACH_COOLDOWN;
            this.jumpBufferTimer = 0; this.gliding = false; this.canDoubleJump = true; this.canAirDash = true;
            if (sfx) sfx.wallJump();
            if (effects) effects.spawnSparks(wDir > 0 ? this.x + this.w : this.x, this.y + this.h * 0.5, 8, { color: 0xf4dca6 });
          } else if (this.canDoubleJump) {
            this.canDoubleJump = false; this.vy = C.DOUBLE_JUMP_VEL; this.jumpBufferTimer = 0;
            this.gliding = false; this.doubleJumpAnimTimer = 0.26;
            if (sfx) sfx.doubleJump();
            if (effects) {
              effects.spawnRing(this.x + this.w / 2, this.y + this.h, 38, 0xf4dca6, 0.22);
              effects.spawnSparks(this.x + this.w / 2, this.y + this.h, 8, { color: 0x42c8ff });
            }
          }
        }

        if (input.wasReleased('KeyZ') && this.vy < -150) this.vy *= 0.48;
        this.vy += SG.CONST.GRAVITY * dt;

        const holdingJump = input.isDown('KeyZ');
        if (!this.onGround && !this.wallSliding && holdingJump && this.vy > 30) {
          if (!this.gliding && sfx) sfx.glideStart();
          this.gliding = true;
          if (this.vy > C.GLIDE_MAX_FALL) this.vy = Math.max(C.GLIDE_MAX_FALL, this.vy - 2800 * dt);
          this.glideParticleTimer -= dt;
          if (this.glideParticleTimer <= 0) {
            this.glideParticleTimer = 0.08;
            if (effects) {
              if (Math.random() < 0.5) effects.spawnPetals(this.x + this.w / 2, this.y + 10, 1, { sizeMin: 7, sizeMax: 10, speedMin: 20, speedMax: 60, lifeMin: 0.6, lifeMax: 1.0 });
              effects.spawnParticles(this.x + this.w / 2, this.y + 8, 1, {
                color: 0xffe89c, speedMin: 15, speedMax: 55, lifeMin: 0.25, lifeMax: 0.45, sizeMin: 1.8, sizeMax: 3.0, gravity: -40
              });
            }
          }
        } else {
          this.gliding = false;
        }

        if (this.vy > SG.CONST.MAX_FALL_SPEED) this.vy = SG.CONST.MAX_FALL_SPEED;
      }

      const solids = level.getSolidRects();
      const oneWays = level.getOneWayPlatforms();
      const prevBottom = this.y + this.h;
      const wasOnGround = this.onGround;
      const impactVy = this.vy;

      this.x += this.vx * dt;
      let touchedWallDir = 0;
      for (const s of solids) {
        if (SG.rectsOverlap(this, s)) {
          if (this.vx > 0) { this.x = s.x - this.w; this.vx = 0; if (s.h >= 48) touchedWallDir = 1; }
          else if (this.vx < 0) { this.x = s.x + s.w; this.vx = 0; if (s.h >= 48) touchedWallDir = -1; }
        }
      }

      this.y += this.vy * dt;
      this.onGround = false;
      for (const s of solids) {
        if (SG.rectsOverlap(this, s)) {
          if (this.vy > 0) { this.y = s.y - this.h; this.vy = 0; this.onGround = true; }
          else if (this.vy < 0) { this.y = s.y + s.h; this.vy = 0; }
        }
      }

      if (this.vy >= 0) {
        for (const p of oneWays) {
          if (this.x + this.w > p.x && this.x < p.x + p.w && prevBottom <= p.y + 10 && this.y + this.h >= p.y) {
            this.y = p.y - this.h; this.vy = 0; this.onGround = true;
            if (p.dx) this.x += p.dx;
            if (p.dy) this.y += p.dy;
          }
        }
      }

      if (!wasOnGround && this.onGround && impactVy > 420 && effects) {
        effects.spawnSmoke(this.x + this.w / 2, this.y + this.h, 3, { color: 0xe8e4d8, size: 32 });
      }

      this.wallSliding = false; this.wallDir = 0;
      if (!this.onGround && !this.dashing && this.wallReattachTimer <= 0) {
        const probeLeft = { x: this.x - 3, y: this.y + 6, w: 3, h: this.h - 12 };
        const probeRight = { x: this.x + this.w, y: this.y + 6, w: 3, h: this.h - 12 };
        let wallOnLeft = false, wallOnRight = false;
        for (const s of solids) {
          if (s.h < 48) continue;
          if (SG.rectsOverlap(probeLeft, s)) wallOnLeft = true;
          if (SG.rectsOverlap(probeRight, s)) wallOnRight = true;
        }
        const clingDir = wallOnRight ? 1 : wallOnLeft ? -1 : touchedWallDir;
        if (clingDir !== 0 && (this.vy >= -35 || moveInput === clingDir)) {
          this.wallSliding = true; this.wallDir = clingDir; this.gliding = false;
          this.canDoubleJump = true; this.canAirDash = true;
          if (this.vy > C.WALL_SLIDE_MAX_FALL) this.vy = C.WALL_SLIDE_MAX_FALL;
        }
      }

      this._updateAnimation(dt);
    }

    _updateAnimation(dt) {
      if (!this.rig) return;
      const dir = this.wallSliding ? -this.wallDir : this.facing;
      this.rig.setFacing(dir);

      if (this.sitting) this.rig.play('sit', 0.08);
      else if (this.healing) this.rig.play('heal', 0.05);
      else if (this.hurtFlashTimer > 0.1) this.rig.play('hurt', 0.03);
      else if (this.slashTimer > 0) { /* already playing slash */ }
      else if (this.dashing) this.rig.play('dash', 0.03);
      else if (this.wallSliding) this.rig.play('wallSlide', 0.06);
      else if (this.gliding) this.rig.play('glide', 0.08);
      else if (!this.onGround) {
        if (this.doubleJumpAnimTimer > 0) this.rig.play('doubleJump', 0.04);
        else if (this.vy < 0) this.rig.play('jump', 0.05);
        else this.rig.play('fall', 0.08);
      } else if (Math.abs(this.vx) > 25) this.rig.play('run', 0.06);
      else this.rig.play('idle', 0.1);

      this.rig.update(dt);
      this.rig.placeAt(this.x + this.w / 2, this.y + this.h / 2);
      this.rig.root.alpha =
        this.invulnTimer > 0 && Math.floor(this.invulnTimer * 24) % 2 === 1 && this.hurtFlashTimer <= 0
          ? 0.52
          : 1;
      this.rig.setTint(this.hurtFlashTimer > 0 ? 0xffbbbb : this.healing ? 0xfff5cc : 0xffffff);
    }
  }

  SG.Player = Player;
})(window);
