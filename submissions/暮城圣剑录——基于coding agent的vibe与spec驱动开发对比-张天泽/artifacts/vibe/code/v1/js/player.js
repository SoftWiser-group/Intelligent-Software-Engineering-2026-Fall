(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Player {
    constructor(x, y) {
      const C = SG.CONST.PLAYER;
      this.x = x;
      this.y = y;
      this.w = C.W;
      this.h = C.H;
      this.vx = 0;
      this.vy = 0;
      this.facing = 1; // 1 = right, -1 = left

      this.hp = C.MAX_HP;
      this.maxHp = C.MAX_HP;
      this.silk = 30;
      this.maxSilk = C.MAX_SILK;

      this.onGround = false;
      this.canDoubleJump = true;
      this.canAirDash = true;
      this.gliding = false;
      this.wallSliding = false;
      this.wallDir = 0; // -1 wall on left, +1 wall on right
      this.lastWallDir = 0;
      this.wallCoyoteTimer = 0;
      this.wallJumpLockTimer = 0;

      this.coyoteTimer = 0;
      this.jumpBufferTimer = 0;
      this.jumpConsumeLock = false;

      // Dash
      this.dashing = false;
      this.dashTimer = 0;
      this.dashCooldown = 0;
      this.dashDir = 1;
      this.afterimageTimer = 0;

      // Slash
      this.slashCooldown = 0;
      this.slashTimer = 0;
      this.slashDir = 'front'; // 'front' | 'up' | 'down'
      this.slashFacing = 1;
      this.slashHitSet = new Set();

      // Invulnerability / hurt
      this.invulnTimer = 0;
      this.hurtFlashTimer = 0;
      this.glideParticleTimer = 0;
      this.animTime = 0;
    }

    resetAt(x, y, fullRestore = true) {
      this.x = x;
      this.y = y;
      this.vx = 0;
      this.vy = 0;
      this.onGround = false;
      this.canDoubleJump = true;
      this.canAirDash = true;
      this.gliding = false;
      this.wallSliding = false;
      this.wallDir = 0;
      this.wallCoyoteTimer = 0;
      this.wallJumpLockTimer = 0;
      this.dashing = false;
      this.dashTimer = 0;
      this.dashCooldown = 0;
      this.slashTimer = 0;
      this.invulnTimer = 0.5;
      if (fullRestore) {
        this.hp = this.maxHp;
        this.silk = 35;
      }
    }

    getRect() {
      return { x: this.x, y: this.y, w: this.w, h: this.h };
    }

    getSlashBox() {
      if (this.slashTimer <= 0) return null;
      const cx = this.x + this.w / 2;
      const cy = this.y + this.h / 2;
      if (this.slashDir === 'up') {
        return { x: cx - 28, y: this.y - 68, w: 56, h: 74 };
      }
      if (this.slashDir === 'down') {
        return { x: cx - 28, y: this.y + this.h - 6, w: 56, h: 72 };
      }
      if (this.slashFacing > 0) {
        return { x: this.x + this.w - 4, y: cy - 24, w: 80, h: 48 };
      }
      return { x: this.x - 76, y: cy - 24, w: 80, h: 48 };
    }

    gainSilk(amount) {
      this.silk = SG.clamp(this.silk + amount, 0, this.maxSilk);
    }

    takeDamage(amount, sourceX, effects, sfx) {
      if (this.invulnTimer > 0 || this.hp <= 0) return false;
      this.hp = Math.max(0, this.hp - amount);
      this.invulnTimer = SG.CONST.PLAYER.HURT_INVULN;
      this.hurtFlashTimer = 0.25;
      this.dashing = false;
      this.gliding = false;

      const knockDir = this.x + this.w / 2 < sourceX ? -1 : 1;
      this.vx = knockDir * 250;
      this.vy = -290;

      if (sfx) sfx.hurt();
      if (effects) {
        effects.addHitStop(0.06);
        effects.addShake(8, 0.22);
        effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 16, {
          color: '#f4ede2',
          speedMin: 80,
          speedMax: 290,
          lifeMin: 0.25,
          lifeMax: 0.55
        });
      }
      return true;
    }

    update(dt, input, level, effects, sfx) {
      const C = SG.CONST.PLAYER;
      this.animTime += dt;

      if (this.invulnTimer > 0) this.invulnTimer = Math.max(0, this.invulnTimer - dt);
      if (this.hurtFlashTimer > 0) this.hurtFlashTimer = Math.max(0, this.hurtFlashTimer - dt);
      if (this.dashCooldown > 0) this.dashCooldown = Math.max(0, this.dashCooldown - dt);
      if (this.slashCooldown > 0) this.slashCooldown = Math.max(0, this.slashCooldown - dt);
      if (this.wallJumpLockTimer > 0) this.wallJumpLockTimer = Math.max(0, this.wallJumpLockTimer - dt);

      if (this.slashTimer > 0) {
        this.slashTimer = Math.max(0, this.slashTimer - dt);
      }

      const left = input.isDown('ArrowLeft');
      const right = input.isDown('ArrowRight');
      const up = input.isDown('ArrowUp');
      const down = input.isDown('ArrowDown');
      const moveInput = (right ? 1 : 0) - (left ? 1 : 0);

      if (!this.dashing && this.wallJumpLockTimer <= 0 && moveInput !== 0) {
        this.facing = moveInput;
      }

      // Silk Bind Heal (C)
      if (input.wasPressed('KeyC') && this.silk >= C.HEAL_COST && this.hp < this.maxHp) {
        this.silk -= C.HEAL_COST;
        this.hp = Math.min(this.maxHp, this.hp + 1);
        if (sfx) sfx.heal();
        if (effects) {
          effects.spawnRing(this.x + this.w / 2, this.y + this.h / 2, 54, '#f4ede2', 0.28);
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 14, {
            color: '#f2cf88',
            speedMin: 40,
            speedMax: 160,
            gravity: -90
          });
        }
      }

      // Jump buffer
      if (input.wasPressed('KeyZ')) {
        this.jumpBufferTimer = C.JUMP_BUFFER;
      } else if (this.jumpBufferTimer > 0) {
        this.jumpBufferTimer = Math.max(0, this.jumpBufferTimer - dt);
      }

      // Left Shift Dash
      if (
        input.wasPressed('ShiftLeft') &&
        !this.dashing &&
        this.dashCooldown <= 0 &&
        (this.onGround || this.wallSliding || this.canAirDash)
      ) {
        this.dashing = true;
        this.gliding = false;
        this.dashTimer = C.DASH_DURATION;
        this.dashCooldown = C.DASH_COOLDOWN;
        // If wall-sliding, dash away from the wall unless player explicitly holds away/toward
        if (this.wallSliding && this.wallDir !== 0) {
          this.dashDir = -this.wallDir;
          this.facing = this.dashDir;
        } else {
          this.dashDir = moveInput !== 0 ? moveInput : this.facing;
          this.facing = this.dashDir;
        }
        if (!this.onGround && !this.wallSliding) {
          this.canAirDash = false;
        }
        this.wallSliding = false;
        this.invulnTimer = Math.max(this.invulnTimer, 0.14);
        this.vx = this.dashDir * C.DASH_SPEED;
        this.vy = 0;
        if (sfx) sfx.dash();
        if (effects) {
          effects.spawnParticles(this.x + this.w / 2, this.y + this.h / 2, 10, {
            color: '#d13448',
            speedMin: 60,
            speedMax: 220,
            gravity: 0
          });
        }
      }

      // Attack (X)
      if (input.wasPressed('KeyX') && this.slashCooldown <= 0) {
        this.slashCooldown = C.SLASH_COOLDOWN;
        this.slashTimer = C.SLASH_ACTIVE;
        this.slashHitSet.clear();
        this.slashFacing = this.facing;

        if (up) {
          this.slashDir = 'up';
        } else if (down && !this.onGround) {
          this.slashDir = 'down';
        } else {
          this.slashDir = 'front';
        }

        if (sfx) sfx.slash();
        if (effects) {
          const cx = this.x + this.w / 2;
          const cy = this.y + this.h / 2;
          if (this.slashDir === 'up') {
            effects.spawnSlashArc(cx, cy - 18, 1, -90, 52, '#f6f2eb');
          } else if (this.slashDir === 'down') {
            effects.spawnSlashArc(cx, cy + 18, 1, 90, 52, '#f6f2eb');
          } else {
            effects.spawnSlashArc(cx + this.slashFacing * 18, cy, this.slashFacing, this.slashFacing > 0 ? 0 : 180, 56, '#f6f2eb');
          }
        }
      }

      // Movement & Vertical Physics
      if (this.dashing) {
        this.dashTimer -= dt;
        this.vx = this.dashDir * C.DASH_SPEED;
        this.vy = 0;
        this.afterimageTimer -= dt;
        if (this.afterimageTimer <= 0) {
          this.afterimageTimer = 0.032;
          if (effects) {
            effects.spawnAfterimage(this.x, this.y, this.w, this.h, this.facing, 'rgba(209, 52, 72, 0.52)');
          }
        }
        if (this.dashTimer <= 0) {
          this.dashing = false;
          this.vx = this.dashDir * C.MOVE_SPEED * 0.72;
        }
      } else {
        // Horizontal acceleration
        if (this.wallJumpLockTimer <= 0) {
          const targetVx = moveInput * C.MOVE_SPEED;
          const accel = this.onGround ? C.GROUND_ACCEL : C.AIR_ACCEL;
          if (this.vx < targetVx) {
            this.vx = Math.min(targetVx, this.vx + accel * dt);
          } else if (this.vx > targetVx) {
            this.vx = Math.max(targetVx, this.vx - accel * dt);
          }
        }

        // Coyote timers
        if (this.onGround) {
          this.coyoteTimer = C.COYOTE_TIME;
          this.canDoubleJump = true;
          this.canAirDash = true;
        } else {
          this.coyoteTimer = Math.max(0, this.coyoteTimer - dt);
        }

        if (this.wallSliding) {
          this.wallCoyoteTimer = C.WALL_COYOTE_TIME;
          this.lastWallDir = this.wallDir;
        } else {
          this.wallCoyoteTimer = Math.max(0, this.wallCoyoteTimer - dt);
        }

        // Jump execution (priority: ground/coyote -> wall jump -> double jump)
        if (this.jumpBufferTimer > 0) {
          if (this.coyoteTimer > 0) {
            this.vy = C.JUMP_VEL;
            this.onGround = false;
            this.coyoteTimer = 0;
            this.jumpBufferTimer = 0;
            this.gliding = false;
            if (sfx) sfx.jump();
            if (effects) {
              effects.spawnParticles(this.x + this.w / 2, this.y + this.h, 7, {
                color: '#d8cfe4',
                speedMin: 30,
                speedMax: 120,
                angleMin: -Math.PI,
                angleMax: 0,
                lifeMin: 0.15,
                lifeMax: 0.3
              });
            }
          } else if (this.wallSliding || this.wallCoyoteTimer > 0) {
            const wDir = this.wallSliding ? this.wallDir : this.lastWallDir;
            this.vx = -wDir * C.WALL_JUMP_VX;
            this.vy = C.WALL_JUMP_VY;
            this.facing = -wDir;
            this.wallSliding = false;
            this.wallCoyoteTimer = 0;
            this.wallJumpLockTimer = C.WALL_JUMP_LOCK;
            this.jumpBufferTimer = 0;
            this.gliding = false;
            this.canDoubleJump = true;
            this.canAirDash = true;
            if (sfx) sfx.wallJump();
            if (effects) {
              effects.spawnParticles(
                wDir > 0 ? this.x + this.w : this.x,
                this.y + this.h * 0.5,
                9,
                { color: '#f4ede2', speedMin: 50, speedMax: 170, lifeMin: 0.16, lifeMax: 0.32 }
              );
            }
          } else if (this.canDoubleJump) {
            this.canDoubleJump = false;
            this.vy = C.DOUBLE_JUMP_VEL;
            this.jumpBufferTimer = 0;
            this.gliding = false;
            if (sfx) sfx.doubleJump();
            if (effects) {
              effects.spawnRing(this.x + this.w / 2, this.y + this.h, 34, '#f4ede2', 0.22);
              effects.spawnParticles(this.x + this.w / 2, this.y + this.h, 10, {
                color: '#d13448',
                speedMin: 50,
                speedMax: 160,
                angleMin: 0.2,
                angleMax: Math.PI - 0.2,
                lifeMin: 0.18,
                lifeMax: 0.35
              });
            }
          }
        }

        // Variable jump cut on Z release
        if (input.wasReleased('KeyZ') && this.vy < -150) {
          this.vy *= 0.48;
        }

        // Gravity
        this.vy += SG.CONST.GRAVITY * dt;

        // Hold Z to Float/Glide when descending in mid-air
        const holdingJump = input.isDown('KeyZ');
        if (!this.onGround && !this.wallSliding && holdingJump && this.vy > 30) {
          if (!this.gliding && sfx) sfx.glideStart();
          this.gliding = true;
          if (this.vy > C.GLIDE_MAX_FALL) {
            // Smoothly cushion into glide speed
            this.vy = Math.max(C.GLIDE_MAX_FALL, this.vy - 2800 * dt);
          }
          this.glideParticleTimer -= dt;
          if (this.glideParticleTimer <= 0) {
            this.glideParticleTimer = 0.08;
            if (effects) {
              effects.spawnParticles(this.x + this.w / 2, this.y + 8, 2, {
                color: '#e55c6e',
                speedMin: 15,
                speedMax: 55,
                lifeMin: 0.22,
                lifeMax: 0.4,
                sizeMin: 1.5,
                sizeMax: 3,
                gravity: -40
              });
            }
          }
        } else {
          this.gliding = false;
        }

        if (this.vy > SG.CONST.MAX_FALL_SPEED) {
          this.vy = SG.CONST.MAX_FALL_SPEED;
        }
      }

      // Resolve collisions with solid & one-way platforms
      const solids = level.getSolidRects();
      const oneWays = level.getOneWayPlatforms();
      const prevBottom = this.y + this.h;

      // X axis move & resolve
      this.x += this.vx * dt;
      let touchedWallDir = 0;
      for (const s of solids) {
        if (SG.rectsOverlap(this, s)) {
          if (this.vx > 0) {
            this.x = s.x - this.w;
            this.vx = 0;
            if (s.h >= 48) touchedWallDir = 1;
          } else if (this.vx < 0) {
            this.x = s.x + s.w;
            this.vx = 0;
            if (s.h >= 48) touchedWallDir = -1;
          }
        }
      }

      // Y axis move & resolve
      this.y += this.vy * dt;
      this.onGround = false;
      for (const s of solids) {
        if (SG.rectsOverlap(this, s)) {
          if (this.vy > 0) {
            this.y = s.y - this.h;
            this.vy = 0;
            this.onGround = true;
          } else if (this.vy < 0) {
            this.y = s.y + s.h;
            this.vy = 0;
          }
        }
      }

      // One-way platform landing
      if (this.vy >= 0) {
        for (const p of oneWays) {
          if (
            this.x + this.w > p.x &&
            this.x < p.x + p.w &&
            prevBottom <= p.y + 8 &&
            this.y + this.h >= p.y
          ) {
            this.y = p.y - this.h;
            this.vy = 0;
            this.onGround = true;
          }
        }
      }

      // Wall-cling detection (probe 3px left/right against climbable solid walls)
      this.wallSliding = false;
      this.wallDir = 0;
      if (!this.onGround && !this.dashing) {
        const probeLeft = { x: this.x - 3, y: this.y + 6, w: 3, h: this.h - 12 };
        const probeRight = { x: this.x + this.w, y: this.y + 6, w: 3, h: this.h - 12 };
        let wallOnLeft = false;
        let wallOnRight = false;
        for (const s of solids) {
          if (s.h < 48) continue;
          if (SG.rectsOverlap(probeLeft, s)) wallOnLeft = true;
          if (SG.rectsOverlap(probeRight, s)) wallOnRight = true;
        }

        const clingDir = wallOnRight ? 1 : wallOnLeft ? -1 : touchedWallDir;
        if (clingDir !== 0 && (this.vy >= -35 || moveInput === clingDir)) {
          this.wallSliding = true;
          this.wallDir = clingDir;
          this.gliding = false;
          this.canDoubleJump = true;
          this.canAirDash = true;
          if (this.vy > C.WALL_SLIDE_MAX_FALL) {
            this.vy = C.WALL_SLIDE_MAX_FALL;
          }
        }
      }
    }

    render(ctx, camX, camY) {
      if (this.invulnTimer > 0 && Math.floor(this.invulnTimer * 24) % 2 === 1 && this.hurtFlashTimer <= 0) {
        // Subtle blink during post-hit i-frames
        ctx.save();
        ctx.globalAlpha = 0.55;
        this._drawCharacter(ctx, camX, camY);
        ctx.restore();
        return;
      }
      this._drawCharacter(ctx, camX, camY);
    }

    _drawCharacter(ctx, camX, camY) {
      const sx = this.x - camX;
      const sy = this.y - camY;
      const cx = sx + this.w / 2;
      const cy = sy + this.h / 2;

      ctx.save();
      ctx.translate(cx, cy);
      if (this.hurtFlashTimer > 0) {
        ctx.filter = 'brightness(2.2)';
      }

      const dir = this.wallSliding ? -this.wallDir : this.facing;
      const runSway = this.onGround && Math.abs(this.vx) > 25 ? Math.sin(this.animTime * 16) * 2.5 : 0;

      // Crimson Cloak (billows wide like a parachute bell during glide!)
      ctx.fillStyle = SG.CONST.COLORS.SILK_CLOAK_DARK;
      ctx.beginPath();
      if (this.gliding) {
        const flutter = Math.sin(this.animTime * 14) * 3;
        ctx.moveTo(0, -6);
        ctx.quadraticCurveTo(-24, 4, -27, 17 + flutter);
        ctx.lineTo(27, 17 - flutter);
        ctx.quadraticCurveTo(24, 4, 0, -6);
      } else {
        ctx.moveTo(0, -8);
        ctx.lineTo(-14 - dir * 4, 21 + runSway * 0.4);
        ctx.lineTo(14 - dir * 4, 21 - runSway * 0.4);
      }
      ctx.closePath();
      ctx.fill();

      // Outer crimson silk highlight
      ctx.fillStyle = SG.CONST.COLORS.SILK_CRIMSON;
      ctx.beginPath();
      if (this.gliding) {
        ctx.moveTo(0, -8);
        ctx.quadraticCurveTo(-19, 3, -22, 14);
        ctx.lineTo(22, 14);
        ctx.quadraticCurveTo(19, 3, 0, -8);
      } else {
        ctx.moveTo(0, -9);
        ctx.lineTo(-11 - dir * 2, 17);
        ctx.lineTo(11 - dir * 2, 17);
      }
      ctx.closePath();
      ctx.fill();

      // Slender dark legs
      ctx.strokeStyle = '#15121e';
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(-4, 15);
      ctx.lineTo(-5 + runSway, 24);
      ctx.moveTo(4, 15);
      ctx.lineTo(5 - runSway, 24);
      ctx.stroke();

      // Pale Ivory Horned Mask (Hornet-inspired)
      ctx.fillStyle = SG.CONST.COLORS.IVORY;
      ctx.beginPath();
      // Left & right sweeping horns
      ctx.moveTo(-8, -8);
      ctx.quadraticCurveTo(-13, -24, -4, -30);
      ctx.quadraticCurveTo(-5, -18, 0, -14);
      ctx.quadraticCurveTo(5, -18, 4, -30);
      ctx.quadraticCurveTo(13, -24, 8, -8);
      ctx.quadraticCurveTo(9, -1, 0, 1);
      ctx.quadraticCurveTo(-9, -1, -8, -8);
      ctx.closePath();
      ctx.fill();

      // Dark almond eyes
      ctx.fillStyle = '#0c0912';
      const eyeOffsetX = dir * 3;
      ctx.beginPath();
      ctx.ellipse(eyeOffsetX - 3.2, -7, 2.1, 3.6, -0.15, 0, Math.PI * 2);
      ctx.ellipse(eyeOffsetX + 3.2, -7, 2.1, 3.6, 0.15, 0, Math.PI * 2);
      ctx.fill();

      // Needle weapon held in hand
      ctx.strokeStyle = SG.CONST.COLORS.NEEDLE;
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      if (this.slashTimer > 0) {
        if (this.slashDir === 'up') {
          ctx.moveTo(0, -4);
          ctx.lineTo(0, -48);
        } else if (this.slashDir === 'down') {
          ctx.moveTo(0, 4);
          ctx.lineTo(0, 48);
        } else {
          ctx.moveTo(0, 2);
          ctx.lineTo(this.slashFacing * 52, 2);
        }
      } else {
        ctx.moveTo(-dir * 8, 6);
        ctx.lineTo(dir * 24, -2);
      }
      ctx.stroke();

      ctx.restore();
    }
  }

  SG.Player = Player;
})(window);
