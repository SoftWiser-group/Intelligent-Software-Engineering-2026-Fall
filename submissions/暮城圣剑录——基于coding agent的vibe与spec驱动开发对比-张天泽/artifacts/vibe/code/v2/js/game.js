(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Game {
    constructor(mountEl) {
      this.mountEl = mountEl;
      this.app = null;

      this.sfx = new SG.SoundFX();
      this.input = new SG.Input();
      this.assets = new SG.AssetManager();
      this.effects = new SG.Effects();
      this.level = new SG.Level();
      this.ui = new SG.UI();

      this.worldLayer = new PIXI.Container();
      this.entityLayer = new PIXI.Container();
      this.projectileLayer = new PIXI.Container();

      this.boss = null;
      this.player = null;
      this.enemies = [];
      this.projectiles = [];

      this.camX = 0;
      this.camY = 0;
      this.mode = 'start';
      this.elapsedTime = 0;
      this.checkpoint = { x: 95, y: 550 };
      this._prevBossPhase = 1;
      this._lastTs = 0;
      this._loopBound = this._loop.bind(this);
    }

    async init() {
      await this.assets.loadAll();

      if (this.mountEl && typeof PIXI !== 'undefined' && PIXI.Application) {
        this.app = new PIXI.Application({
          width: SG.CONST.VIEW_W,
          height: SG.CONST.VIEW_H,
          backgroundColor: SG.CONST.COLORS.BG_HEX,
          antialias: true,
          resolution: Math.min(2, global.devicePixelRatio || 1),
          autoDensity: true
        });
        this.mountEl.innerHTML = '';
        this.mountEl.appendChild(this.app.view);
      }

      this.level.buildPixi(this.assets);
      this.boss = new SG.LostLaceBoss(this.assets);
      this.player = new SG.Player(95, 550, this.assets);

      // Assemble PixiJS Scene Graph
      this.worldLayer.addChild(this.level.worldContainer);
      this.worldLayer.addChild(this.boss.hazardGfx);
      this.worldLayer.addChild(this.entityLayer);
      this.worldLayer.addChild(this.projectileLayer);
      this.worldLayer.addChild(this.effects.container);

      this.entityLayer.addChild(this.boss.container);
      this.entityLayer.addChild(this.player.container);

      if (this.app) {
        this.app.stage.addChild(this.level.bgContainer);
        this.app.stage.addChild(this.worldLayer);
        this.app.stage.addChild(this.ui.container);
      }

      this.spawnEnemies();
      this._updateCamera();
      this._syncScene();
    }

    async initDOM() {
      await this.init();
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

      this.setMode('start');
      global.requestAnimationFrame(this._loopBound);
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

    spawnProjectile(pr) {
      this.projectiles.push(pr);
      this.projectileLayer.addChild(pr.gfx);
    }

    clearProjectiles() {
      for (const pr of this.projectiles) pr.destroy();
      this.projectiles.length = 0;
    }

    spawnEnemies() {
      for (const e of this.enemies) e.destroy();
      this.enemies = [];
      for (const sp of this.level.enemySpawns) {
        let enemy = null;
        if (sp.type === 'walker') {
          enemy = new SG.GroundWalker(sp.x, sp.y, sp.minX, sp.maxX, this.assets);
        } else if (sp.type === 'spitter') {
          enemy = new SG.GroundSpitter(sp.x, sp.y, sp.minX, sp.maxX, this.assets);
        } else if (sp.type === 'swooper') {
          enemy = new SG.FlyingSwooper(sp.x, sp.y, this.assets);
        } else if (sp.type === 'shooter') {
          enemy = new SG.FlyingShooter(sp.x, sp.y, this.assets);
        }
        if (enemy) {
          this.enemies.push(enemy);
          this.entityLayer.addChild(enemy.container);
          enemy.syncRig(0);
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
      this.clearProjectiles();
      this.spawnEnemies();
      this.boss.reset();
      this._prevBossPhase = 1;
      this.player.resetAt(95, 550, true);
      this._updateCamera();
      this.ui.currentZoneId = 0;
      this.ui.showZoneBanner(this.level.getZoneInfo(this.player.x));
      this.setMode('playing');
    }

    retryFromCheckpoint() {
      this.sfx.init();
      this.level.bossGateLocked = false;
      this.effects.clear();
      this.clearProjectiles();
      this.spawnEnemies();
      this.boss.reset();
      this._prevBossPhase = 1;
      this.player.resetAt(this.checkpoint.x, this.checkpoint.y, true);
      this._updateCamera();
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
      this._syncScene();
      global.requestAnimationFrame(this._loopBound);
    }

    step(dt) {
      this.elapsedTime += dt;
      this.ui.update(dt);

      if (this.effects.hitStop > 0) {
        this.effects.hitStop = Math.max(0, this.effects.hitStop - dt);
        this.effects.update(dt);
        this._updateCamera();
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

      // 3. Boss Room Gate Trigger
      if (!this.level.bossGateLocked && !this.boss.defeated && this.player.x > SG.CONST.BOSS_TRIGGER_X) {
        this.level.bossGateLocked = true;
        this.boss.activate(this.sfx, this.effects);
        this.ui.showToast('失心蕾丝 · LOST LACE', 2.4);
      }

      const spawnPr = (pr) => this.spawnProjectile(pr);

      // 4. Update enemies
      for (let i = this.enemies.length - 1; i >= 0; i--) {
        const e = this.enemies[i];
        if (Math.abs(e.x - this.player.x) < 1100) {
          e.update(dt, this.player, this.level, spawnPr, this.sfx);
        }
        if (e.dead) {
          e.destroy();
          this.enemies.splice(i, 1);
        }
      }

      // 5. Update Boss
      this.boss.update(dt, this.player, spawnPr, this.projectiles, this.effects, this.sfx);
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
          pr.destroy();
          this.projectiles.splice(i, 1);
        }
      }

      // 7. Combat & Hazard Resolution
      this._resolveCombat();

      // 8. Effects & Locked Center Camera
      this.effects.update(dt);
      this._updateCamera();

      // 9. End Conditions
      if (this.player.hp <= 0) {
        this.setMode('defeat');
      } else if (this.boss.defeated) {
        this.setMode('victory');
      }
    }

    _resolveCombat() {
      const pRect = this.player.getRect();
      const slashBox = this.player.getSlashBox();

      if (slashBox) {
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

        for (const pr of this.projectiles) {
          if (!pr.deflectable || pr.dead) continue;
          if (SG.rectsOverlap(slashBox, pr.getRect())) {
            pr.dead = true;
            this.player.gainSilk(5);
            this.sfx.parry();
            this.effects.spawnParticles(pr.x, pr.y, 7, { color: 0xf4ede2, speedMin: 60, speedMax: 180 });
          }
        }

        if (this.player.slashDir === 'down' && !this.player.slashHitSet.has('hazard')) {
          for (const h of this.level.getHazards()) {
            if (SG.rectsOverlap(slashBox, h)) {
              this.player.slashHitSet.add('hazard');
              this.player.vy = SG.CONST.PLAYER.POGO_VEL;
              this.player.canDoubleJump = true;
              this.player.canAirDash = true;
              this.sfx.parry();
              this.effects.spawnParticles(this.player.x + this.player.w / 2, h.y, 6, { color: 0xdf9cff });
              break;
            }
          }
        }
      }

      for (const e of this.enemies) {
        if (!e.dead && SG.rectsOverlap(pRect, e.getRect())) {
          this.player.takeDamage(1, e.x + e.w / 2, this.effects, this.sfx);
        }
      }

      if (this.boss.active && !this.boss.defeated) {
        if (this.boss.attackHitbox && SG.rectsOverlap(pRect, this.boss.attackHitbox)) {
          this.player.takeDamage(1, this.boss.x + this.boss.w / 2, this.effects, this.sfx);
        } else if (this.boss.visible && SG.rectsOverlap(pRect, this.boss.getRect())) {
          this.player.takeDamage(1, this.boss.x + this.boss.w / 2, this.effects, this.sfx);
        }
      }

      for (const pr of this.projectiles) {
        if (!pr.dead && SG.rectsOverlap(pRect, pr.getRect())) {
          pr.dead = true;
          this.player.takeDamage(pr.damage, pr.x, this.effects, this.sfx);
        }
      }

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

      if (this.player.y > this.level.worldH + 100) {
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

    // === FIX 2: Lock player directly to screen center (VIEW_W/2, VIEW_H/2) ===
    _updateCamera() {
      this.camX = this.player.x + this.player.w / 2 - SG.CONST.VIEW_W / 2;
      this.camY = this.player.y + this.player.h / 2 - SG.CONST.VIEW_H / 2;
    }

    _syncScene() {
      const shake = this.effects.getShakeOffset();
      const cx = this.camX + shake.x;
      const cy = this.camY + shake.y;

      this.worldLayer.position.set(-cx, -cy);
      this.level.updatePixi(cx, cy, this.elapsedTime, this.boss.active ? this.boss.phase : 1);
      this.effects.syncPixi(this.player);

      this.ui.container.visible = this.mode === 'playing' || this.mode === 'paused';
      if (this.ui.container.visible) {
        this.ui.syncPixi(this.player, this.boss, this.level, this.sfx.muted, this.elapsedTime);
      }
    }
  }

  SG.Game = Game;

  if (typeof document !== 'undefined') {
    window.addEventListener('DOMContentLoaded', () => {
      const root = document.getElementById('pixi-root');
      if (root) {
        const game = new Game(root);
        global.__silkGameV2 = game;
        game.initDOM();
      }
    });
  }
})(window);
