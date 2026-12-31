(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Game {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas ? canvas.getContext('2d') : null;
      this.sfx = new SG.SoundFX();
      this.input = new SG.Input();
      this.effects = new SG.Effects();
      this.level = new SG.Level();
      this.ui = new SG.UI();
      this.boss = new SG.LostLaceBoss();
      this.player = new SG.Player(95, 550);

      this.enemies = [];
      this.projectiles = [];

      this.camX = 0;
      this.camY = 0;
      this.mode = 'start'; // 'start' | 'playing' | 'paused' | 'defeat' | 'victory'
      this.elapsedTime = 0;
      this.checkpoint = { x: 95, y: 550 };

      this._lastTs = 0;
      this._rafId = null;
      this._loopBound = this._loop.bind(this);
      this._prevBossPhase = 1;
    }

    initDOM() {
      this.input.attach(global);

      this.overlays = {
        start: document.getElementById('overlay-start'),
        pause: document.getElementById('overlay-pause'),
        defeat: document.getElementById('overlay-defeat'),
        victory: document.getElementById('overlay-victory')
      };
      this.defeatInfo = document.getElementById('defeat-info');
      this.victoryStats = document.getElementById('victory-stats');

      document.getElementById('btn-start').addEventListener('click', () => this.startNewRun());
      document.getElementById('btn-resume').addEventListener('click', () => this.setMode('playing'));
      document.getElementById('btn-restart-pause').addEventListener('click', () => this.startNewRun());
      document.getElementById('btn-retry-checkpoint').addEventListener('click', () => this.retryFromCheckpoint());
      document.getElementById('btn-restart-full').addEventListener('click', () => this.startNewRun());
      document.getElementById('btn-victory-replay').addEventListener('click', () => this.startNewRun());

      global.addEventListener('keydown', (e) => {
        if (e.code === 'Enter' && this.mode === 'start') {
          this.startNewRun();
        } else if (e.code === 'Escape') {
          if (this.mode === 'playing') this.setMode('paused');
          else if (this.mode === 'paused') this.setMode('playing');
        } else if (e.code === 'KeyR' && this.mode === 'defeat') {
          this.retryFromCheckpoint();
        } else if (e.code === 'KeyM') {
          this.sfx.toggleMute();
        }
      });

      this.spawnEnemies();
      this.setMode('start');
      this._rafId = global.requestAnimationFrame(this._loopBound);
    }

    setMode(newMode) {
      this.mode = newMode;
      if (!this.overlays) return;
      for (const [key, el] of Object.entries(this.overlays)) {
        if (!el) continue;
        el.classList.toggle('active', key === newMode);
      }
      if (newMode === 'defeat' && this.defeatInfo) {
        const zone = this.level.getZoneInfo(this.player.x);
        this.defeatInfo.textContent = `倒在 ${zone.name} · 已用时 ${this.elapsedTime.toFixed(1)} 秒`;
      }
      if (newMode === 'victory' && this.victoryStats) {
        this.victoryStats.textContent = `全程通关用时 ${this.elapsedTime.toFixed(1)} 秒 · 剩余面具 ${this.player.hp}/${this.player.maxHp}`;
      }
    }

    spawnEnemies() {
      this.enemies = [];
      for (const sp of this.level.enemySpawns) {
        if (sp.type === 'walker') {
          this.enemies.push(new SG.GroundWalker(sp.x, sp.y, sp.minX, sp.maxX));
        } else if (sp.type === 'spitter') {
          this.enemies.push(new SG.GroundSpitter(sp.x, sp.y, sp.minX, sp.maxX));
        } else if (sp.type === 'swooper') {
          this.enemies.push(new SG.FlyingSwooper(sp.x, sp.y));
        } else if (sp.type === 'shooter') {
          this.enemies.push(new SG.FlyingShooter(sp.x, sp.y));
        }
      }
    }

    startNewRun() {
      this.sfx.init();
      this.elapsedTime = 0;
      this.checkpoint = { x: 95, y: 550 };
      this.level.bossGateLocked = false;
      this.level.checkpointActivated = false;
      this.effects.clear();
      this.projectiles.length = 0;
      this.spawnEnemies();
      this.boss.reset();
      this._prevBossPhase = 1;
      this.player.resetAt(95, 550, true);
      this.camX = 0;
      this.ui.currentZoneId = 0;
      this.ui.showZoneBanner(this.level.getZoneInfo(this.player.x));
      this.setMode('playing');
    }

    retryFromCheckpoint() {
      this.sfx.init();
      this.level.bossGateLocked = false;
      this.effects.clear();
      this.projectiles.length = 0;
      this.spawnEnemies();
      this.boss.reset();
      this._prevBossPhase = 1;
      this.player.resetAt(this.checkpoint.x, this.checkpoint.y, true);
      this.camX = SG.clamp(this.checkpoint.x - SG.CONST.VIEW_W * 0.35, 0, this.level.worldW - SG.CONST.VIEW_W);
      this.setMode('playing');
    }

    _loop(ts) {
      if (!this._lastTs) this._lastTs = ts;
      const rawDt = (ts - this._lastTs) / 1000;
      this._lastTs = ts;
      const dt = Math.min(rawDt, 0.033);

      if (this.mode === 'playing') {
        const frozenByHitStop = this.effects.hitStop > 0;
        this.step(dt);
        if (!frozenByHitStop) {
          this.input.endFrame();
        }
      } else {
        this.input.endFrame();
      }
      this.render();
      this._rafId = global.requestAnimationFrame(this._loopBound);
    }

    step(dt) {
      this.elapsedTime += dt;
      this.ui.update(dt);

      if (this.effects.hitStop > 0) {
        this.effects.hitStop = Math.max(0, this.effects.hitStop - dt);
        this.effects.update(dt);
        return;
      }

      // 1. Update player
      this.player.update(dt, this.input, this.level, this.effects, this.sfx);

      // 2. Zone banner & checkpoint bench
      this.ui.showZoneBanner(this.level.getZoneInfo(this.player.x));
      if (!this.level.checkpointActivated && SG.rectsOverlap(this.player.getRect(), this.level.bench)) {
        this.level.checkpointActivated = true;
        this.checkpoint = { x: 5865, y: 550 };
        this.player.hp = this.player.maxHp;
        this.player.silk = Math.max(this.player.silk, 60);
        this.sfx.heal();
        this.ui.showToast('✦ 虚空长椅已激活 · 存档并恢复状态 ✦', 2.6);
      }

      // 3. Trigger Boss Room Gate
      if (!this.level.bossGateLocked && !this.boss.defeated && this.player.x > SG.CONST.BOSS_TRIGGER_X) {
        this.level.bossGateLocked = true;
        this.boss.activate(this.sfx, this.effects);
        this.ui.showToast('失心蕾丝 · LOST LACE', 2.4);
      }

      // 4. Update enemies (only active when reasonably close to camera)
      for (let i = this.enemies.length - 1; i >= 0; i--) {
        const e = this.enemies[i];
        if (Math.abs(e.x - this.player.x) < 1100) {
          e.update(dt, this.player, this.level, this.projectiles, this.sfx);
        }
        if (e.dead) {
          this.enemies.splice(i, 1);
        }
      }

      // 5. Update Boss
      this.boss.update(dt, this.player, this.projectiles, this.effects, this.sfx);
      if (this.boss.phase !== this._prevBossPhase) {
        this._prevBossPhase = this.boss.phase;
        this.ui.showToast(
          this.boss.phase === 2 ? '阶段二 · 虚空涌动' : '终幕 · 苍白母丝降临',
          2.2
        );
      }

      // 6. Update Projectiles
      for (let i = this.projectiles.length - 1; i >= 0; i--) {
        const pr = this.projectiles[i];
        pr.update(dt, this.level);
        if (pr.dead) {
          this.projectiles.splice(i, 1);
        }
      }

      // 7. Combat & Hazard Resolution
      this._resolveCombat();

      // 8. Effects & Camera
      this.effects.update(dt);
      this._updateCamera(dt);

      // 9. End conditions
      if (this.player.hp <= 0) {
        this.setMode('defeat');
      } else if (this.boss.defeated) {
        this.setMode('victory');
      }
    }

    _resolveCombat() {
      const pRect = this.player.getRect();
      const slashBox = this.player.getSlashBox();

      // Player Slash interactions
      if (slashBox) {
        // vs Enemies
        for (const e of this.enemies) {
          if (this.player.slashHitSet.has(e)) continue;
          if (SG.rectsOverlap(slashBox, e.getRect())) {
            this.player.slashHitSet.add(e);
            const knockDir = e.x + e.w / 2 >= this.player.x + this.player.w / 2 ? 1 : -1;
            e.takeDamage(SG.CONST.PLAYER.SLASH_DAMAGE, knockDir, this.effects, this.sfx);
            this.player.gainSilk(SG.CONST.PLAYER.SILK_PER_HIT);
            this.effects.addHitStop(0.03);
            if (this.player.slashDir === 'down') {
              this.player.vy = SG.CONST.PLAYER.POGO_VEL;
              this.player.canDoubleJump = true;
              this.player.canAirDash = true;
            }
          }
        }

        // vs Boss
        if (this.boss.active && !this.boss.defeated && !this.player.slashHitSet.has(this.boss)) {
          if (SG.rectsOverlap(slashBox, this.boss.getRect())) {
            this.player.slashHitSet.add(this.boss);
            const res = this.boss.receiveSlash(SG.CONST.PLAYER.SLASH_DAMAGE, this.player, this.effects, this.sfx);
            if (res === 'hit') {
              this.player.gainSilk(SG.CONST.PLAYER.SILK_PER_HIT);
              if (this.player.slashDir === 'down') {
                this.player.vy = SG.CONST.PLAYER.POGO_VEL;
                this.player.canDoubleJump = true;
                this.player.canAirDash = true;
              }
            } else if (res === 'parried') {
              this.ui.showToast('格挡反击！跳跃翻越躲避！', 1.2);
            }
          }
        }

        // vs Projectiles (deflectable bolts)
        for (const pr of this.projectiles) {
          if (!pr.deflectable || pr.dead) continue;
          if (SG.rectsOverlap(slashBox, pr.getRect())) {
            pr.dead = true;
            this.player.gainSilk(5);
            this.sfx.parry();
            this.effects.spawnParticles(pr.x, pr.y, 7, { color: '#f4ede2', speedMin: 60, speedMax: 180 });
          }
        }

        // vs Hazards (pogo bounce on void thorns!)
        if (this.player.slashDir === 'down' && !this.player.slashHitSet.has('hazard')) {
          for (const h of this.level.getHazards()) {
            if (SG.rectsOverlap(slashBox, h)) {
              this.player.slashHitSet.add('hazard');
              this.player.vy = SG.CONST.PLAYER.POGO_VEL;
              this.player.canDoubleJump = true;
              this.player.canAirDash = true;
              this.sfx.parry();
              this.effects.spawnParticles(this.player.x + this.player.w / 2, h.y, 6, { color: '#df9cff' });
              break;
            }
          }
        }
      }

      // Enemy contact damage vs Player
      for (const e of this.enemies) {
        if (!e.dead && SG.rectsOverlap(pRect, e.getRect())) {
          this.player.takeDamage(1, e.x + e.w / 2, this.effects, this.sfx);
        }
      }

      // Boss melee attack & contact vs Player
      if (this.boss.active && !this.boss.defeated) {
        if (this.boss.attackHitbox && SG.rectsOverlap(pRect, this.boss.attackHitbox)) {
          this.player.takeDamage(1, this.boss.x + this.boss.w / 2, this.effects, this.sfx);
        } else if (this.boss.visible && SG.rectsOverlap(pRect, this.boss.getRect())) {
          this.player.takeDamage(1, this.boss.x + this.boss.w / 2, this.effects, this.sfx);
        }
      }

      // Projectiles vs Player
      for (const pr of this.projectiles) {
        if (!pr.dead && SG.rectsOverlap(pRect, pr.getRect())) {
          pr.dead = true;
          this.player.takeDamage(pr.damage, pr.x, this.effects, this.sfx);
        }
      }

      // Abyss void-thorn hazards vs Player (damage + safe ledge recovery)
      for (const h of this.level.getHazards()) {
        if (SG.rectsOverlap(pRect, h)) {
          this.player.takeDamage(1, h.x + h.w / 2, this.effects, this.sfx);
          if (this.player.hp > 0) {
            const safe = this.level.getNearestSafeSpot(this.player.x);
            this.player.x = safe.x;
            this.player.y = safe.y;
            this.player.vx = 0;
            this.player.vy = 0;
            this.player.canDoubleJump = true;
            this.player.canAirDash = true;
          }
          break;
        }
      }

      // Out-of-bounds bottom safety fallback
      if (this.player.y > this.level.worldH + 80) {
        this.player.takeDamage(1, this.player.x, this.effects, this.sfx);
        if (this.player.hp > 0) {
          const safe = this.level.getNearestSafeSpot(this.player.x);
          this.player.x = safe.x;
          this.player.y = safe.y;
          this.player.vx = 0;
          this.player.vy = 0;
        }
      }
    }

    _updateCamera(dt) {
      const lookahead = this.player.facing * 95;
      let targetX = this.player.x + this.player.w / 2 + lookahead - SG.CONST.VIEW_W * 0.44;
      if (this.level.bossGateLocked) {
        targetX = SG.clamp(targetX, 6060, this.level.worldW - SG.CONST.VIEW_W);
      } else {
        targetX = SG.clamp(targetX, 0, this.level.worldW - SG.CONST.VIEW_W);
      }
      this.camX += (targetX - this.camX) * Math.min(1, dt * 7.5);
      this.camY = 0;
    }

    render() {
      if (!this.ctx) return;
      const ctx = this.ctx;
      const shake = this.effects.getShakeOffset();
      const cx = this.camX + shake.x;
      const cy = this.camY + shake.y;

      this.level.renderBackground(ctx, cx, cy, this.elapsedTime, this.boss.active ? this.boss.phase : 1);
      this.level.renderForeground(ctx, cx, cy, this.elapsedTime);

      for (const e of this.enemies) {
        e.render(ctx, cx, cy);
      }
      this.boss.render(ctx, cx, cy);
      for (const pr of this.projectiles) {
        pr.render(ctx, cx, cy);
      }

      this.player.render(ctx, cx, cy);
      this.effects.render(ctx, cx, cy);

      if (this.mode === 'playing' || this.mode === 'paused') {
        this.ui.render(ctx, this.player, this.boss, this.level, this.sfx.muted, this.elapsedTime);
      }
    }
  }

  SG.Game = Game;

  if (typeof document !== 'undefined') {
    window.addEventListener('DOMContentLoaded', () => {
      const canvas = document.getElementById('gameCanvas');
      if (canvas) {
        const game = new Game(canvas);
        global.__silkGame = game;
        game.initDOM();
      }
    });
  }
})(window);
