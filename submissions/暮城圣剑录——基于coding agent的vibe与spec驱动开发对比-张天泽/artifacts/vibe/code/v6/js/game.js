(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Game {
    constructor(mountEl) {
      this.mountEl = mountEl;
      this.app = null;

      this.sfx = new SG.SoundFX();
      this.input = new SG.Input();
      this.assets = new SG.AssetManager();
      this.postFx = new SG.PostFXController();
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
      this.checkpoint = { x: 270, y: 1405 };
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

      this.effects.setTextures(this.assets);
      this.level.buildPixi(this.assets);
      this.ui.initMapLabels(this.level);

      this.boss = new SG.VoidReaverBoss(this.assets);
      this.player = new SG.Player(160, 1405, this.assets);

      this.worldLayer.addChild(this.level.worldContainer);
      this.worldLayer.addChild(this.boss.hazardContainer);
      this.worldLayer.addChild(this.entityLayer);
      this.worldLayer.addChild(this.projectileLayer);
      this.worldLayer.addChild(this.effects.container);

      this.entityLayer.addChild(this.boss.container);
      this.entityLayer.addChild(this.player.container);

      if (this.app) {
        this.app.stage.addChild(this.level.bgContainer);
        this.app.stage.addChild(this.worldLayer);
        this.app.stage.addChild(this.ui.container);
        if (this.postFx.filter) {
          this.app.stage.filters = [this.postFx.filter];
        }
      }

      this.spawnWorldEnemies();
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
        } else if (e.code === 'Tab' && this.mode === 'playing') {
          e.preventDefault();
          this.ui.toggleMap();
        } else if (e.code === 'Escape') {
          if (this.ui.showMap) this.ui.toggleMap();
          else if (this.mode === 'playing') this.setMode('paused');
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
      if (newMode !== 'playing' && this.ui.showMap) this.ui.toggleMap();
      if (!this.overlays) return;
      for (const [key, el] of Object.entries(this.overlays)) {
        if (!el) continue;
        el.classList.toggle('active', key === newMode);
      }
      if (newMode === 'defeat' && this.defeatInfo) {
        const room = this.level.getRoomAt(this.player.x + this.player.w / 2, this.player.y + this.player.h / 2);
        this.defeatInfo.textContent = `倒在 ${room.name} · 已用时 ${this.elapsedTime.toFixed(1)} 秒`;
      }
      if (newMode === 'victory' && this.victoryStats) {
        this.victoryStats.textContent = `击败虚空掠夺者！用时 ${this.elapsedTime.toFixed(1)} 秒 · 剩余生命 ${this.player.hp}/${this.player.maxHp}`;
      }
    }

    spawnProjectile(pr) {
      this.projectiles.push(pr);
      this.projectileLayer.addChild(pr.container);
    }

    clearProjectiles() {
      for (const pr of this.projectiles) pr.destroy();
      this.projectiles.length = 0;
    }

    _instantiateEnemy(sp, arenaId = null) {
      let enemy = null;
      if (sp.type === 'walker') enemy = new SG.GroundWalker(sp.x, sp.y, sp.minX, sp.maxX, this.assets);
      else if (sp.type === 'spitter') enemy = new SG.GroundSpitter(sp.x, sp.y, sp.minX, sp.maxX, this.assets);
      else if (sp.type === 'swooper') enemy = new SG.FlyingSwooper(sp.x, sp.y, this.assets);
      else if (sp.type === 'shooter') enemy = new SG.FlyingShooter(sp.x, sp.y, this.assets);
      if (enemy) {
        enemy.arenaId = arenaId;
        this.enemies.push(enemy);
        this.entityLayer.addChild(enemy.container);
        enemy.syncRig(0);
      }
      return enemy;
    }

    spawnWorldEnemies() {
      for (const e of this.enemies) e.destroy();
      this.enemies = [];
      for (const sp of this.level.enemySpawns) this._instantiateEnemy(sp, null);
    }

    _spawnArenaWave(arena) {
      const waveDefs = arena.waves[arena.currentWave];
      if (!waveDefs) return;
      for (const sp of waveDefs) {
        this._instantiateEnemy(sp, arena.id);
        this.effects.spawnRing(sp.x + 18, sp.y + 18, 48, 0xf4dca6, 0.32);
      }
      this.ui.showToast(`${arena.name} · 第 ${arena.currentWave + 1}/${arena.waves.length} 波`, 2.0);
    }

    startNewRun() {
      this.sfx.init();
      this.elapsedTime = 0;
      this.checkpoint = { x: 270, y: 1405 };
      this.level.resetDynamicState();
      this.effects.clear();
      this.clearProjectiles();
      this.spawnWorldEnemies();
      this.boss.reset();
      this._prevBossPhase = 1;
      this.player.resetAt(160, 1405, true);
      this._updateCamera();
      this.ui.currentRoomId = '';
      this.ui.showZoneBanner(this.level.getRoomAt(this.player.x, this.player.y));
      this.setMode('playing');
    }

    retryFromCheckpoint() {
      this.sfx.init();
      this.level.bossGateLocked = false;
      for (const a of this.level.arenas) { if (!a.cleared) { a.active = false; a.currentWave = 0; } }
      this.effects.clear();
      this.clearProjectiles();
      this.spawnWorldEnemies();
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
        if (!frozenByHitStop) this.input.endFrame();
      } else {
        this.input.endFrame();
      }
      this._syncScene();
      global.requestAnimationFrame(this._loopBound);
    }

    step(dt) {
      this.elapsedTime += dt;
      this.ui.update(dt);
      this.postFx.update(dt);

      if (this.effects.hitStop > 0) {
        this.effects.hitStop = Math.max(0, this.effects.hitStop - dt);
        this.effects.update(dt, this.level);
        this._updateCamera();
        return;
      }

      this.level.updateDynamicMechanics(dt, this.elapsedTime);

      const nearbyBench = this.level.getNearbyBench(this.player.getRect());
      if (nearbyBench && !this.player.sitting && !this.player.healing && this.player.onGround && this.input.wasPressed('ArrowUp')) {
        this.player.sitOnBench(nearbyBench, this.effects, this.sfx);
        this.level.activeBenchId = nearbyBench.id;
        this.checkpoint = { x: nearbyBench.respawnX, y: nearbyBench.respawnY };
        this.ui.showToast(`◆ 已坐下小憩 (${nearbyBench.name}) · 生命全满并记录 ◆`, 2.4);
      }

      this.player.update(dt, this.input, this.level, this.effects, this.sfx);

      const room = this.level.getRoomAt(this.player.x + this.player.w / 2, this.player.y + this.player.h / 2);
      this.ui.showZoneBanner(room);
      this.effects.spawnBiomeAmbient(dt, this.player.x + this.player.w / 2, this.player.y + this.player.h / 2, room.type);

      for (const sp of this.level.springs) {
        if (sp.cooldown <= 0 && !this.player.sitting && !this.player.healing && SG.rectsOverlap(this.player.getRect(), sp)) {
          sp.cooldown = 0.25;
          this.player.vy = SG.CONST.PLAYER.SPRING_VEL;
          this.player.onGround = false; this.player.canDoubleJump = true; this.player.canAirDash = true;
          this.sfx.spring();
          this.effects.spawnRing(sp.x + sp.w / 2, sp.y + 8, 52, 0x42c8ff, 0.28);
          this.effects.spawnSparks(sp.x + sp.w / 2, sp.y + 8, 12, { color: 0xf4dca6 });
        }
      }

      for (const arena of this.level.arenas) {
        if (arena.cleared) continue;
        if (!arena.active && SG.rectsOverlap(this.player.getRect(), arena.triggerRect)) {
          arena.active = true; arena.currentWave = 0; this.sfx.bossVoid(); this._spawnArenaWave(arena);
        } else if (arena.active) {
          const remaining = this.enemies.some((e) => e.arenaId === arena.id && !e.dead);
          if (!remaining) {
            arena.currentWave++;
            if (arena.currentWave < arena.waves.length) this._spawnArenaWave(arena);
            else {
              arena.active = false; arena.cleared = true; this.sfx.arenaClear();
              this.ui.showToast(`◆ ${arena.name} 已突破！结界解除 ◆`, 2.6);
            }
          }
        }
      }

      if (!this.level.bossGateLocked && !this.boss.defeated && this.player.x > SG.CONST.BOSS_TRIGGER_X && this.player.y > 1600) {
        this.level.bossGateLocked = true;
        this.boss.activate(this.sfx, this.effects);
        this.ui.showToast('虚空掠夺者 · ECLIPSE ARCHMAGE', 2.4);
      }

      const spawnPr = (pr) => this.spawnProjectile(pr);

      for (let i = this.enemies.length - 1; i >= 0; i--) {
        const e = this.enemies[i];
        if (Math.hypot(e.x - this.player.x, e.y - this.player.y) < 1150) {
          e.update(dt, this.player, this.level, spawnPr, this.sfx, this.effects);
        }
        if (e.dead) { e.destroy(); this.enemies.splice(i, 1); }
      }

      this.boss.update(dt, this.player, spawnPr, this.projectiles, this.effects, this.sfx, this.postFx);
      if (this.boss.phase !== this._prevBossPhase) {
        this._prevBossPhase = this.boss.phase;
        this.ui.showToast(this.boss.phase === 2 ? '虚空掠夺者 · 阶段二 日蚀狂潮' : '虚空掠夺者 · 终幕 裂空辉耀', 2.2);
      }

      for (let i = this.projectiles.length - 1; i >= 0; i--) {
        const pr = this.projectiles[i];
        pr.update(dt, this.level);
        if (pr.dead) { pr.destroy(); this.projectiles.splice(i, 1); }
      }

      this._resolveCombat();

      this.effects.update(dt, this.level);
      this._updateCamera();

      if (this.player.hp <= 0) this.setMode('defeat');
      else if (this.boss.defeated) this.setMode('victory');
    }

    _resolveCombat() {
      const pRect = this.player.getRect();
      const slashBox = this.player.getSlashBox();
      const clashedEnemies = new Set();

      if (slashBox) {
        // 1. Interactive Staff/Blade Clash against active enemy strikes
        for (const e of this.enemies) {
          if (e.dead || !e.attackHitbox || this.player.slashHitSet.has(e)) continue;
          if (SG.rectsOverlap(slashBox, e.attackHitbox)) {
            this.player.slashHitSet.add(e);
            clashedEnemies.add(e);
            const knockDir = e.x + e.w / 2 >= this.player.x + this.player.w / 2 ? 1 : -1;
            e.triggerStagger(0.75, knockDir, this.effects, this.sfx);
            this.player.vx = -knockDir * 210;
            this.player.gainSilk(18);
            this.effects.addHitStop(0.065);
            this.effects.addShake(7, 0.2);
            this.postFx.triggerShockwave(0.5, 0.5, 1.0, 0.85);
            this.ui.showToast('◆ 法杖弹反！ ◆', 0.9);
            if (this.player.slashDir === 'down') {
              this.player.vy = SG.CONST.PLAYER.POGO_VEL;
              this.player.canDoubleJump = true;
              this.player.canAirDash = true;
            }
          }
        }

        // 2. Normal Cleave Staff Strike vs Enemies
        for (const e of this.enemies) {
          if (e.dead || this.player.slashHitSet.has(e)) continue;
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

        // 3. Cleave Strike vs Boss
        if (this.boss.active && !this.boss.defeated && !this.player.slashHitSet.has(this.boss)) {
          if (SG.rectsOverlap(slashBox, this.boss.getRect())) {
            this.player.slashHitSet.add(this.boss);
            const res = this.boss.receiveSlash(SG.CONST.PLAYER.SLASH_DAMAGE, this.player, this.effects, this.sfx, this.postFx);
            if (res === 'hit') {
              this.player.gainSilk(SG.CONST.PLAYER.SILK_PER_HIT);
              if (this.player.slashDir === 'down') {
                this.player.vy = SG.CONST.PLAYER.POGO_VEL;
                this.player.canDoubleJump = true;
                this.player.canAirDash = true;
              }
            } else if (res === 'parried') {
              this.ui.showToast('虚空格挡反击！跳跃翻越躲避！', 1.2);
            }
          }
        }

        // 4. Staff Deflect vs Projectiles
        for (const pr of this.projectiles) {
          if (!pr.deflectable || pr.dead) continue;
          if (SG.rectsOverlap(slashBox, pr.getRect())) {
            pr.dead = true;
            this.player.gainSilk(6);
            this.sfx.parry();
            this.effects.spawnHitFlare(pr.x, pr.y, 0xffe478, 86);
            this.effects.spawnSparks(pr.x, pr.y, 8, { color: 0xfff5d4 });
          }
        }

        // 5. Staff Cleave vs Destructible Stone/Brick Walls (spawns tumbling masonry chunks!)
        for (const bw of this.level.breakableWalls) {
          if (bw.broken || this.player.slashHitSet.has(bw)) continue;
          if (SG.rectsOverlap(slashBox, bw)) {
            this.player.slashHitSet.add(bw);
            bw.hp -= 1;
            this.effects.addShake(5, 0.14);
            this.effects.spawnHitFlare(bw.x + bw.w / 2, bw.y + bw.h / 2, 0xfff2b2, 96);
            this.effects.spawnSparks(bw.x + bw.w / 2, bw.y + bw.h / 2, 10, { color: 0x42c8ff });
            this.effects.spawnDebris(bw.x + bw.w / 2, bw.y + bw.h / 2, 5, { color: 0x9a4e42, speedMax: 280 });
            if (bw.hp <= 0) {
              bw.broken = true;
              this.sfx.shatter();
              this.postFx.triggerShockwave(0.5, 0.5, 1.1, 0.9);
              this.effects.addShake(9, 0.26);
              this.effects.spawnRing(bw.x + bw.w / 2, bw.y + bw.h / 2, 95, 0xf4dca6, 0.36);
              this.effects.spawnDebris(bw.x + bw.w / 2, bw.y + bw.h / 2, 14, { color: 0xa4aab2, speedMax: 420 });
              this.ui.showToast(`◆ ${bw.label} 已击碎！捷径开启 ◆`, 2.4);
            } else {
              this.sfx.hit();
            }
          }
        }

        // 6. Pogo vs Hazards
        if (this.player.slashDir === 'down' && !this.player.slashHitSet.has('hazard')) {
          for (const h of this.level.getHazards()) {
            if (SG.rectsOverlap(slashBox, h)) {
              this.player.slashHitSet.add('hazard');
              this.player.vy = SG.CONST.PLAYER.POGO_VEL;
              this.player.canDoubleJump = true;
              this.player.canAirDash = true;
              this.sfx.parry();
              this.effects.spawnSparks(this.player.x + this.player.w / 2, h.y, 6, { color: 0xf4dca6 });
              break;
            }
          }
        }
      }

      for (const e of this.enemies) {
        if (e.dead || clashedEnemies.has(e) || e.staggerTimer > 0) continue;
        if (e.attackHitbox && SG.rectsOverlap(pRect, e.attackHitbox)) {
          if (this.player.takeDamage(1, e.x + e.w / 2, this.effects, this.sfx)) {
            this.postFx.triggerChromatic(0.95);
          }
        } else if (SG.rectsOverlap(pRect, e.getRect())) {
          if (this.player.takeDamage(1, e.x + e.w / 2, this.effects, this.sfx)) {
            this.postFx.triggerChromatic(0.8);
          }
        }
      }

      if (this.boss.active && !this.boss.defeated) {
        if (this.boss.attackHitbox && SG.rectsOverlap(pRect, this.boss.attackHitbox)) {
          if (this.player.takeDamage(1, this.boss.x + this.boss.w / 2, this.effects, this.sfx)) this.postFx.triggerChromatic(1.0);
        } else if (this.boss.visible && SG.rectsOverlap(pRect, this.boss.getRect())) {
          if (this.player.takeDamage(1, this.boss.x + this.boss.w / 2, this.effects, this.sfx)) this.postFx.triggerChromatic(0.85);
        }
      }

      for (const pr of this.projectiles) {
        if (!pr.dead && SG.rectsOverlap(pRect, pr.getRect())) {
          pr.dead = true;
          if (this.player.takeDamage(pr.damage, pr.x, this.effects, this.sfx)) this.postFx.triggerChromatic(0.8);
        }
      }

      for (const h of this.level.getHazards()) {
        if (SG.rectsOverlap(pRect, h)) {
          this.player.takeDamage(1, h.x + h.w / 2, this.effects, this.sfx);
          if (this.player.hp > 0) {
            const safe = this.level.getNearestSafeSpot(this.player.x, this.player.y);
            this.player.x = safe.x; this.player.y = safe.y;
            this.player.vx = 0; this.player.vy = 0;
            this.player.canDoubleJump = true; this.player.canAirDash = true;
          }
          break;
        }
      }
    }

    _updateCamera() {
      this.camX = this.player.x + this.player.w / 2 - SG.CONST.VIEW_W / 2;
      this.camY = this.player.y + this.player.h / 2 - SG.CONST.VIEW_H / 2;
    }

    _syncScene() {
      const shake = this.effects.getShakeOffset();
      const cx = this.camX + shake.x;
      const cy = this.camY + shake.y;

      const nearbyBench = this.player ? this.level.getNearbyBench(this.player.getRect()) : null;
      this.worldLayer.position.set(-cx, -cy);
      this.level.updatePixi(
        cx, cy, this.elapsedTime,
        this.boss && this.boss.active ? this.boss.phase : 1,
        nearbyBench,
        this.player ? this.player.sitting : false,
        this.player
      );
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
        global.__silkGameV6 = game;
        global.__silkGameV5 = game;
        game.initDOM();
      }
    });
  }
})(window);
