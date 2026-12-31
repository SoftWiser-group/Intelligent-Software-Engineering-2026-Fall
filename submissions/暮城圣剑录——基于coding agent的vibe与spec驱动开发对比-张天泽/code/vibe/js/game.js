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
      this.drops = new SG.DropManager();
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
      this.activeMerchant = null;
      this.shopCursor = 0;
      this.invCursor = 0;
      this.listeningAction = null;
      this._prevBossPhase = 1;
      this._bossDyingCleared = false;
      this._lastTs = 0;
      this._loopBound = this._loop.bind(this);
    }

    async init() {
      await this.assets.loadAll();

      if (this.mountEl && typeof PIXI !== 'undefined' && PIXI.Application) {
        this.renderRes = this._computeResolution();
        this.app = new PIXI.Application({
          width: SG.CONST.VIEW_W,
          height: SG.CONST.VIEW_H,
          backgroundColor: SG.CONST.COLORS.BG_HEX,
          antialias: true, // smooth 4x HD remastered edges
          resolution: this.renderRes,
          autoDensity: true,
          powerPreference: 'high-performance'
        });
        this.mountEl.innerHTML = '';
        this.mountEl.appendChild(this.app.view);
        global.addEventListener('resize', () => this._applyResolution());
      }

      SG.Projectile.textures = this.assets.textures;
      SG.Projectile.sheets = this.assets.sheets;

      this.effects.setTextures(this.assets);
      this.level.buildPixi(this.assets);
      this.ui.initMapLabels(this.level);
      this.ui.updateKeyLabels(this.input);

      this.boss = new SG.VoidReaverBoss(this.assets);
      this.player = new SG.Player(160, 1405, this.assets);

      this.worldLayer.addChild(this.level.worldContainer);
      this.worldLayer.addChild(this.boss.hazardContainer);
      this.worldLayer.addChild(this.entityLayer);
      this.worldLayer.addChild(this.projectileLayer);
      this.worldLayer.addChild(this.drops.container);
      this.worldLayer.addChild(this.effects.container);

      this.entityLayer.addChild(this.boss.container);
      this.entityLayer.addChild(this.player.container);

      if (this.app) {
        this.app.stage.addChild(this.level.bgContainer);
        this.app.stage.addChild(this.worldLayer);
        this.app.stage.addChild(this.effects.screenFlashGfx);
        this.app.stage.addChild(this.ui.container);
        if (this.postFx.filter) {
          this.postFx.filter.resolution = this.renderRes;
          this.app.stage.filterArea = this.app.screen;
          this.app.stage.filters = [this.postFx.filter];
        }
      }

      this.spawnWorldEnemies();
      this._updateCamera();
      this._syncScene();
    }

    _computeResolution() {
      const dpr = global.devicePixelRatio || 1;
      let cssW = SG.CONST.VIEW_W;
      if (this.mountEl && this.mountEl.clientWidth) cssW = this.mountEl.clientWidth;
      return SG.clamp((cssW / SG.CONST.VIEW_W) * dpr, 1, 3);
    }

    _applyResolution() {
      if (!this.app) return;
      const r = this._computeResolution();
      if (Math.abs(r - this.renderRes) < 0.02) return;
      this.renderRes = r;
      this.app.renderer.resolution = r;
      this.app.renderer.resize(SG.CONST.VIEW_W, SG.CONST.VIEW_H);
      if (this.postFx.filter) this.postFx.filter.resolution = r;
    }

    async initDOM() {
      await this.init();
      this.input.attach(global);

      this.overlays = {
        start: document.getElementById('overlay-start'),
        paused: document.getElementById('overlay-pause'),
        keybinds: document.getElementById('overlay-keybinds'),
        quit: document.getElementById('overlay-quit'),
        defeat: document.getElementById('overlay-defeat'),
        victory: document.getElementById('overlay-victory'),
        shop: document.getElementById('overlay-shop'),
        inventory: document.getElementById('overlay-inventory')
      };
      this.defeatInfo = document.getElementById('defeat-info');
      this.victoryStats = document.getElementById('victory-stats');

      document.getElementById('btn-start').addEventListener('click', () => this.startNewRun());
      document.getElementById('btn-resume').addEventListener('click', () => this.resumeGame());
      const openKeybindsBtn = document.getElementById('btn-open-keybinds');
      if (openKeybindsBtn) openKeybindsBtn.addEventListener('click', () => this.openKeybinds());
      document.getElementById('btn-restart-pause').addEventListener('click', () => this.startNewRun());
      const quitBtn = document.getElementById('btn-quit-game');
      if (quitBtn) quitBtn.addEventListener('click', () => this.quitGame());
      const quitReturnBtn = document.getElementById('btn-quit-return');
      if (quitReturnBtn) quitReturnBtn.addEventListener('click', () => this.openPauseMenu());
      const keybindsResetBtn = document.getElementById('btn-keybinds-reset');
      if (keybindsResetBtn) keybindsResetBtn.addEventListener('click', () => this.resetKeybinds());
      const keybindsBackBtn = document.getElementById('btn-keybinds-back');
      if (keybindsBackBtn) keybindsBackBtn.addEventListener('click', () => this.closeKeybinds());

      const bgmSlider = document.getElementById('slider-bgm');
      if (bgmSlider) {
        bgmSlider.addEventListener('input', (e) => {
          this.sfx.init();
          this.sfx.setBgmVolume(Number(e.target.value) / 100);
          if (this.sfx.getBgmVolume() > 0 && !this.sfx.bgmPlaying) this.sfx.startBgm();
          this.syncAudioSlidersDOM();
        });
      }
      const sfxSlider = document.getElementById('slider-sfx');
      if (sfxSlider) {
        sfxSlider.addEventListener('input', (e) => {
          this.sfx.init();
          this.sfx.setSfxVolume(Number(e.target.value) / 100);
          this.syncAudioSlidersDOM();
        });
        sfxSlider.addEventListener('change', () => {
          this.sfx.init();
          this.sfx.coinPickup();
        });
      }
      this.syncAudioSlidersDOM();

      document.getElementById('btn-retry-checkpoint').addEventListener('click', () => this.retryFromCheckpoint());
      document.getElementById('btn-restart-full').addEventListener('click', () => this.startNewRun());
      document.getElementById('btn-victory-replay').addEventListener('click', () => this.startNewRun());
      const shopClose = document.getElementById('btn-shop-close');
      if (shopClose) shopClose.addEventListener('click', () => this.closeShop());
      const invClose = document.getElementById('btn-inv-close');
      if (invClose) invClose.addEventListener('click', () => this.closeInventory());

      global.addEventListener('keydown', (e) => {
        if (this.mode === 'keybinds') {
          if (this.listeningAction) {
            e.preventDefault();
            e.stopPropagation();
            if (e.code === 'Escape') {
              this.listeningAction = null;
              this.renderKeybindsDOM();
            } else {
              this.applyKeybind(this.listeningAction, e.code);
              this.sfx.equipToggle();
            }
            return;
          }
          if (e.code === 'Escape') {
            e.preventDefault();
            this.closeKeybinds();
          }
          return;
        }

        if (this.mode === 'quit') {
          if (e.code === 'Escape') {
            e.preventDefault();
            this.openPauseMenu();
          }
          return;
        }

        if (this.mode === 'shop') {
          const stock = this.activeMerchant ? this.activeMerchant.stock : [];
          if (e.code === 'ArrowUp') {
            e.preventDefault();
            if (stock.length) { this.shopCursor = (this.shopCursor - 1 + stock.length) % stock.length; this.renderShopDOM(); }
          } else if (e.code === 'ArrowDown') {
            e.preventDefault();
            if (stock.length) { this.shopCursor = (this.shopCursor + 1) % stock.length; this.renderShopDOM(); }
          } else if (e.code === 'Enter' || e.code === 'KeyZ') {
            e.preventDefault();
            if (stock[this.shopCursor]) this.buyShopItem(stock[this.shopCursor]);
          } else if (e.code === 'Escape') {
            e.preventDefault();
            this.closeShop();
          }
          return;
        }

        if (this.mode === 'inventory') {
          const owned = this.player ? this.player.inventory : [];
          const invCode = this.input.getKey('inventory');
          if (e.code === 'ArrowUp') {
            e.preventDefault();
            if (owned.length) { this.invCursor = (this.invCursor - 1 + owned.length) % owned.length; this.renderInventoryDOM(); }
          } else if (e.code === 'ArrowDown') {
            e.preventDefault();
            if (owned.length) { this.invCursor = (this.invCursor + 1) % owned.length; this.renderInventoryDOM(); }
          } else if (e.code === 'Enter' || e.code === 'KeyZ') {
            e.preventDefault();
            if (owned[this.invCursor]) this.toggleEquipItem(owned[this.invCursor]);
          } else if (e.code === 'Escape' || e.code === invCode || e.code === 'KeyB' || e.code === 'KeyI') {
            e.preventDefault();
            this.closeInventory();
          }
          return;
        }

        const boundCodes = new Set(Object.values(this.input.bindings));
        const mapKey = this.input.getKey('map');
        const invKey = this.input.getKey('inventory');
        const isInvFallback = (e.code === 'KeyB' || e.code === 'KeyI') && !boundCodes.has(e.code);

        if (e.code === 'Enter' && this.mode === 'start') {
          this.startNewRun();
        } else if (e.code === mapKey && this.mode === 'playing') {
          e.preventDefault();
          const open = this.ui.toggleMap();
          if (!open) this._setCanvasCursor('default');
        } else if ((e.code === invKey || isInvFallback) && this.mode === 'playing') {
          e.preventDefault();
          if (this.ui.showMap) { this.ui.toggleMap(); this._setCanvasCursor('default'); }
          if (this.player && this.player.sitting) this.openInventory();
          else this.ui.showToast(`请先在圣椅旁按 ${this.input.getKeyLabel('moveUp')} 坐下，再按 [${this.input.getKeyLabel('inventory')}] 打开背包装备道具`, 2.0);
        } else if (e.code === 'Escape') {
          e.preventDefault();
          if (this.ui.showMap) { this.ui.toggleMap(); this._setCanvasCursor('default'); }
          else if (this.mode === 'playing') this.openPauseMenu();
          else if (this.mode === 'paused') this.resumeGame();
        } else if (e.code === 'KeyR' && this.mode === 'defeat' && !boundCodes.has('KeyR')) {
          this.retryFromCheckpoint();
        } else if (e.code === 'KeyM' && !boundCodes.has('KeyM')) {
          this.sfx.toggleMute();
        }
      });

      const pointerEl = (this.app && this.app.view) || this.mountEl;
      if (pointerEl && typeof pointerEl.addEventListener === 'function') {
        pointerEl.addEventListener('mousemove', (e) => {
          if (this.mode !== 'playing' || !this.ui.showMap) {
            this.ui.hoveredMapRoomId = null;
            this._setCanvasCursor('default');
            return;
          }
          const pt = this._eventToStageCoords(e, pointerEl);
          const room = this.ui.getMapRoomAt(pt.x, pt.y, this.level);
          this.ui.hoveredMapRoomId = room ? room.id : null;
          this._setCanvasCursor(room ? 'pointer' : 'default');
        });
        pointerEl.addEventListener('click', (e) => {
          if (this.mode !== 'playing' || !this.ui.showMap) return;
          const pt = this._eventToStageCoords(e, pointerEl);
          const room = this.ui.getMapRoomAt(pt.x, pt.y, this.level);
          if (room) this.teleportToRoom(room);
        });
      }

      this.setMode('start');
      global.requestAnimationFrame(this._loopBound);
    }

    _setCanvasCursor(cursor) {
      const el = (this.app && this.app.view) || this.mountEl;
      if (el && el.style) el.style.cursor = cursor;
    }

    _eventToStageCoords(e, el) {
      const target = el || (this.app && this.app.view) || this.mountEl;
      if (!target || typeof target.getBoundingClientRect !== 'function') {
        return { x: e.clientX || 0, y: e.clientY || 0 };
      }
      const rect = target.getBoundingClientRect();
      const rw = rect.width || SG.CONST.VIEW_W;
      const rh = rect.height || SG.CONST.VIEW_H;
      return {
        x: ((e.clientX - rect.left) / rw) * SG.CONST.VIEW_W,
        y: ((e.clientY - rect.top) / rh) * SG.CONST.VIEW_H
      };
    }

    cheatKillTrialWave() {
      const activeArena = this.level.arenas.find((a) => a.active && !a.cleared);
      if (!activeArena) {
        this.ui.showToast('当前不在试炼连战中（进入试炼结界Ⅰ/Ⅱ后按 K 秒杀本轮全部怪物）', 2.0);
        return { ok: false, killed: 0 };
      }
      const targets = this.enemies.filter((e) => e.arenaId === activeArena.id && !e.dead);
      for (const e of targets) {
        const ex = e.x + e.w / 2;
        const ey = e.y + e.h / 2;
        e.invuln = 0;
        e.hp = 0;
        e.dead = true;
        this.effects.spawnAnimFx('fx_lightning', ex, ey - 28, { scale: 1.5, duration: 0.34, tint: 0xffe88c, additive: true });
        this.effects.spawnAnimFx('fx_enemy_death', ex, ey, { scale: 1.4, duration: 0.32, tint: 0xffe49c, additive: true });
        this.effects.spawnRing(ex, ey, 48, 0xffe27a, 0.28);
      }
      this.clearProjectiles();
      this.sfx.shatter();
      this.effects.triggerScreenFlash(0xffeaa0, 0.32, 0.22);
      this.effects.addShake(7, 0.18);
      this.ui.showToast(`◆ [作弊] 秒杀 ${activeArena.name} 第 ${activeArena.currentWave + 1} 轮全部 ${targets.length} 只怪物！ ◆`, 2.2);
      return { ok: true, arenaId: activeArena.id, wave: activeArena.currentWave, killed: targets.length };
    }

    teleportToRoom(roomOrId) {
      const room = typeof roomOrId === 'string'
        ? this.level.rooms.find((r) => r.id === roomOrId)
        : roomOrId;
      if (!room || !this.player) return { ok: false, reason: 'invalid_room' };

      const spot = this.level.getRoomTeleportSpot(room.id);
      const arenaRoomMap = { arena_1: 'R6', arena_2: 'R9' };
      for (const a of this.level.arenas) {
        if (a.active && !a.cleared && arenaRoomMap[a.id] !== room.id) {
          a.active = false;
          a.currentWave = 0;
          for (let i = this.enemies.length - 1; i >= 0; i--) {
            if (this.enemies[i].arenaId === a.id) {
              this.enemies[i].destroy();
              this.enemies.splice(i, 1);
            }
          }
        }
      }
      if (room.id !== 'R12' && this.level.bossGateLocked && !this.boss.defeated && !this.boss.dying) {
        this.level.bossGateLocked = false;
        this.boss.reset();
        this._prevBossPhase = 1;
      }

      this.clearProjectiles();
      this.input.clearAll();

      const p = this.player;
      p.x = spot.x;
      p.y = spot.y;
      p.vx = 0;
      p.vy = 0;
      p.dashing = false;
      p.dashTimer = 0;
      p.healing = false;
      p.healTimer = 0;
      p.sitting = false;
      p.sittingBench = null;
      p.wallSliding = false;
      p.gliding = false;
      p.canDoubleJump = true;
      p.canAirDash = true;
      p.invulnTimer = Math.max(p.invulnTimer, 0.35);

      room.discovered = true;
      if (this.ui.showMap) this.ui.toggleMap();
      this._setCanvasCursor('default');

      this._updateCamera();
      this._syncScene();

      const cx = p.x + p.w / 2;
      const cy = p.y + p.h / 2;
      this.sfx.spring();
      this.effects.spawnRing(cx, cy, 68, 0x56dcff, 0.34);
      this.effects.spawnHitFlare(cx, cy, 0xfff0b2, 110);
      this.effects.spawnSparkles(cx, cy, 8, { color: [0xffffff, 0x56dcff, 0xffe27a], speedMax: 160 });
      this.ui.showZoneBanner(room);
      this.ui.showToast(`◆ 已传送至 ${room.name} ◆`, 2.0);
      return { ok: true, roomId: room.id, x: spot.x, y: spot.y };
    }

    setMode(newMode) {
      this.mode = newMode;
      if (newMode !== 'playing' && this.ui.showMap) this.ui.toggleMap();
      if (newMode !== 'playing') this._setCanvasCursor('default');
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
        const modeTag = this.player.godMode ? ' · (无敌模式开启)' : '';
        this.victoryStats.textContent = `讨伐虚空掠夺者成功！用时 ${this.elapsedTime.toFixed(1)} 秒 · 剩余生命 ${this.player.hp}/${this.player.maxHp}${modeTag}`;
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
      if (sp.type === 'walker') enemy = new SG.GroundWalker(sp.x, sp.y, sp.minX, sp.maxX, this.assets, sp.variant || 'ghoul');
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
        this.effects.spawnAnimFx('fx_ghost_appear', sp.x + 18, sp.y + 18, { scale: 1.5, duration: 0.34, tint: 0xe6bf7c });
        this.effects.spawnRing(sp.x + 18, sp.y + 18, 48, 0xf0cf86, 0.32);
      }
      this.ui.showToast(`${arena.name} · 第 ${arena.currentWave + 1}/${arena.waves.length} 波`, 2.0);
    }

    startNewRun() {
      this.sfx.init();
      this.sfx.startBgm();
      this.elapsedTime = 0;
      this.checkpoint = { x: 270, y: 1405 };
      this.activeMerchant = null;
      this.level.resetDynamicState();
      this.effects.clear();
      this.drops.clear();
      this.clearProjectiles();
      this.spawnWorldEnemies();
      this.boss.reset();
      this._prevBossPhase = 1;
      this._bossDyingCleared = false;
      this.player.resetProgression();
      this.player.resetAt(160, 1405, true, true);
      this._updateCamera();
      this.ui.currentRoomId = '';
      this.ui.showZoneBanner(this.level.getRoomAt(this.player.x, this.player.y));
      this.setMode('playing');
    }

    retryFromCheckpoint() {
      this.sfx.init();
      this.sfx.startBgm();
      this.level.bossGateLocked = false;
      for (const a of this.level.arenas) { if (!a.cleared) { a.active = false; a.currentWave = 0; } }
      this.effects.clear();
      this.drops.clear();
      this.clearProjectiles();
      this.spawnWorldEnemies();
      this.boss.reset();
      this._prevBossPhase = 1;
      this._bossDyingCleared = false;
      this.player.resetAt(this.checkpoint.x, this.checkpoint.y, true, false); // keep godMode & relics across retry
      this._updateCamera();
      this.setMode('playing');
    }

    openPauseMenu() {
      this.listeningAction = null;
      this.input.clearAll();
      this.setMode('paused');
      this.syncAudioSlidersDOM();
    }

    resumeGame() {
      this.listeningAction = null;
      this.input.clearAll();
      this.setMode('playing');
    }

    openKeybinds() {
      this.listeningAction = null;
      this.input.clearAll();
      this.setMode('keybinds');
      this.renderKeybindsDOM();
    }

    closeKeybinds() {
      this.listeningAction = null;
      this.input.clearAll();
      this.setMode('paused');
      this.syncAudioSlidersDOM();
    }

    startListeningKeybind(actionId) {
      this.listeningAction = actionId;
      this.renderKeybindsDOM();
    }

    applyKeybind(actionId, newCode) {
      const res = this.input.rebind(actionId, newCode);
      this.listeningAction = null;
      if (res && res.ok) {
        this.ui.updateKeyLabels(this.input);
        const def = (SG.ACTION_DEFS || []).find((d) => d.id === actionId);
        const swapDef = res.swappedAction ? (SG.ACTION_DEFS || []).find((d) => d.id === res.swappedAction) : null;
        if (swapDef) {
          this.ui.showToast(`「${def ? def.label : actionId}」设为 [${this.input.getKeyLabel(actionId)}]（已与「${swapDef.label}」互换）`, 2.0);
        } else {
          this.ui.showToast(`「${def ? def.label : actionId}」已绑定为 [${this.input.getKeyLabel(actionId)}]`, 1.8);
        }
      }
      this.renderKeybindsDOM();
      return res;
    }

    resetKeybinds() {
      this.listeningAction = null;
      this.input.resetBindings();
      this.ui.updateKeyLabels(this.input);
      if (this.sfx && this.sfx.equipToggle) this.sfx.equipToggle();
      this.ui.showToast('◆ 已恢复全部默认按键 ◆', 1.8);
      this.renderKeybindsDOM();
    }

    syncAudioSlidersDOM() {
      if (typeof document === 'undefined') return;
      const bgmPct = Math.round(this.sfx.getBgmVolume() * 100);
      const sfxPct = Math.round(this.sfx.getSfxVolume() * 100);
      const bgmEl = document.getElementById('slider-bgm');
      const sfxEl = document.getElementById('slider-sfx');
      const bgmValEl = document.getElementById('val-bgm');
      const sfxValEl = document.getElementById('val-sfx');
      if (bgmEl) bgmEl.value = String(bgmPct);
      if (sfxEl) sfxEl.value = String(sfxPct);
      if (bgmValEl) bgmValEl.textContent = `${bgmPct}%`;
      if (sfxValEl) sfxValEl.textContent = `${sfxPct}%`;
    }

    renderKeybindsDOM() {
      if (typeof document === 'undefined') return;
      const listEl = document.getElementById('keybind-list');
      const noteEl = document.getElementById('keybind-status');
      if (noteEl) {
        if (this.listeningAction) {
          const activeDef = (SG.ACTION_DEFS || []).find((d) => d.id === this.listeningAction);
          noteEl.textContent = `正在修改「${activeDef ? activeDef.label : this.listeningAction}」：请直接按下目标键盘按键（按 Esc 取消）...`;
        } else {
          noteEl.textContent = '点击右侧按键按钮即可改键；若与已有按键冲突将自动互换';
        }
      }
      if (!listEl || !SG.ACTION_DEFS) return;
      listEl.innerHTML = '';
      for (const def of SG.ACTION_DEFS) {
        const isListening = this.listeningAction === def.id;
        const row = document.createElement('div');
        row.className = 'keybind-row' + (isListening ? ' listening' : '');
        const lbl = document.createElement('span');
        lbl.className = 'keybind-label';
        lbl.textContent = def.label;
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'keybind-btn' + (isListening ? ' listening' : '');
        btn.textContent = isListening ? '请按键...' : this.input.getKeyLabel(def.id);
        btn.addEventListener('click', () => this.startListeningKeybind(def.id));
        row.appendChild(lbl);
        row.appendChild(btn);
        listEl.appendChild(row);
      }
    }

    quitGame() {
      this.listeningAction = null;
      this.input.clearAll();
      this.sfx.stopBgm();
      this.setMode('quit');
      try { global.open('', '_self'); } catch (e) {}
      try { global.close(); } catch (e) {}
      try {
        if (typeof window !== 'undefined' && window.close && window !== global) {
          window.close();
        }
      } catch (e) {}
    }

    openShop(merchant) {
      if (!merchant) return;
      this.activeMerchant = merchant;
      this.shopCursor = 0;
      this.input.held.clear();
      this.input.endFrame();
      this.setMode('shop');
      this.renderShopDOM();
    }

    closeShop() {
      this.activeMerchant = null;
      this.input.held.clear();
      this.input.endFrame();
      this.setMode('playing');
    }

    openInventory() {
      if (!this.player || !this.player.sitting) {
        this.ui.showToast('需在圣椅休息状态下才可更换道具栏装备', 2.0);
        return { ok: false, reason: 'not_sitting' };
      }
      this.invCursor = 0;
      this.input.held.clear();
      this.input.endFrame();
      this.setMode('inventory');
      this.renderInventoryDOM();
      return { ok: true };
    }

    closeInventory() {
      this.input.held.clear();
      this.input.endFrame();
      this.setMode('playing');
    }

    buyShopItem(itemId) {
      const def = SG.ITEMS && SG.ITEMS[itemId];
      if (!def || !this.player) return { ok: false, reason: 'invalid_item' };

      if (def.kind === 'charm') {
        if (this.player.hasOwned(itemId)) {
          this.sfx.buyFail();
          this.ui.showToast(`已拥有「${def.name}」`, 1.4);
          return { ok: false, reason: 'already_owned' };
        }
        const cost = def.price;
        if (this.player.gold < cost) {
          this.sfx.buyFail();
          this.ui.showToast(`金币不足（需 ${cost}G）`, 1.4);
          return { ok: false, reason: 'no_gold' };
        }
        this.player.gold -= cost;
        this.player.addItem(itemId);
        this.sfx.buySuccess();
        this.ui.showToast(`◆ 购得「${def.name}」！坐上圣椅按 E/B 装备 ◆`, 2.2);
        this.renderShopDOM();
        return { ok: true, price: cost };
      }

      const bought = def.stat === 'hp' ? this.player.hpUpgrades : this.player.manaUpgrades;
      if (bought >= def.maxPurchases) {
        this.sfx.buyFail();
        this.ui.showToast(`「${def.name}」已强化至上限`, 1.4);
        return { ok: false, reason: 'maxed' };
      }
      const cost = SG.getUpgradePrice(def, bought);
      if (this.player.gold < cost) {
        this.sfx.buyFail();
        this.ui.showToast(`金币不足（需 ${cost}G）`, 1.4);
        return { ok: false, reason: 'no_gold' };
      }
      this.player.gold -= cost;
      this.player.applyStatUpgrade(def.stat, def.amount);
      this.sfx.buySuccess();
      this.ui.showToast(`◆ 购得「${def.name}」！${def.stat === 'hp' ? '生命上限 +1' : '灵力上限 +25'} ◆`, 2.2);
      this.renderShopDOM();
      return { ok: true, price: cost };
    }

    toggleEquipItem(itemId) {
      if (!this.player || !this.player.sitting) {
        this.ui.showToast('必须在圣椅休息时才可更换道具栏装备', 1.8);
        return { ok: false, reason: 'not_sitting' };
      }
      const res = this.player.toggleEquip(itemId);
      if (res.ok) {
        this.sfx.equipToggle();
        const def = SG.ITEMS && SG.ITEMS[itemId];
        this.ui.showToast(res.action === 'equipped' ? `◆ 已装备「${def ? def.name : itemId}」 ◆` : `已卸下「${def ? def.name : itemId}」`, 1.6);
      } else if (res.reason === 'full') {
        this.ui.showToast('道具栏已满（最多装备 3 件），请先卸下一件', 1.8);
      }
      this.renderInventoryDOM();
      return res;
    }

    renderShopUI() { return this.renderShopDOM(); }
    renderInventoryUI() { return this.renderInventoryDOM(); }

    renderShopDOM() {
      if (typeof document === 'undefined' || !this.activeMerchant) return;
      const m = this.activeMerchant;
      const titleEl = document.getElementById('shop-title');
      const greetEl = document.getElementById('shop-greeting');
      const goldEl = document.getElementById('shop-gold');
      const listEl = document.getElementById('shop-list');
      if (titleEl) titleEl.textContent = m.title;
      if (greetEl) greetEl.textContent = m.greeting;
      if (goldEl) goldEl.textContent = `当前持有金币：${this.player.gold} G`;
      if (!listEl) return;

      listEl.innerHTML = '';
      m.stock.forEach((itemId, idx) => {
        const def = SG.ITEMS[itemId];
        if (!def) return;
        const owned = def.kind === 'charm' && this.player.hasOwned(itemId);
        const tierCount = def.stat === 'hp' ? this.player.hpUpgrades : def.stat === 'mana' ? this.player.manaUpgrades : 0;
        const maxed = def.kind === 'upgrade' && tierCount >= def.maxPurchases;
        const price = def.kind === 'upgrade' ? SG.getUpgradePrice(def, tierCount) : def.price;
        const affordable = this.player.gold >= price;

        const card = document.createElement('div');
        card.className = 'shop-card' + (idx === this.shopCursor ? ' selected' : '');
        const tag = def.kind === 'charm' ? (owned ? '已拥有' : '圣物护符') : `强化 (${tierCount}/${def.maxPurchases})`;
        card.innerHTML = `
          <div class="card-badge" style="border-color:${def.hex};color:${def.hex}">${def.shortLabel}</div>
          <div class="card-info">
            <div class="card-title">${def.name} <span class="card-tag">${tag}</span></div>
            <div class="card-desc">${def.desc}</div>
          </div>
          <button class="buy-btn" ${owned || maxed || !affordable ? 'disabled' : ''}>
            ${owned ? '已购入' : maxed ? '已满级' : `${price} G · 购买`}
          </button>
        `;
        card.addEventListener('mouseenter', () => { this.shopCursor = idx; });
        const btn = card.querySelector('button');
        if (btn) btn.addEventListener('click', () => this.buyShopItem(itemId));
        listEl.appendChild(card);
      });
    }

    renderInventoryDOM() {
      if (typeof document === 'undefined' || !this.player) return;
      const slotsEl = document.getElementById('inv-slots');
      const statsEl = document.getElementById('inv-stats');
      const bagEl = document.getElementById('inv-bag');
      if (statsEl) {
        const dodge = this.player.hasEquipped('lucky_dice') ? '30% 免疫' : '0%';
        const mag = this.player.hasEquipped('magnet_stone') ? '自动磁吸开启' : '未启用';
        statsEl.textContent = `金币 ${this.player.gold} G  |  圣剑伤害 ${this.player.getSlashDamage()}  |  生命上限 ${this.player.maxHp}  |  灵力上限 ${this.player.maxSilk}  |  幸运骰子:${dodge}  |  磁吸:${mag}`;
      }
      if (slotsEl) {
        slotsEl.innerHTML = '';
        for (let i = 0; i < this.player.maxEquipSlots; i++) {
          const itemId = this.player.equipped[i];
          const def = itemId ? SG.ITEMS[itemId] : null;
          const slot = document.createElement('div');
          slot.className = 'equip-slot' + (def ? ' filled' : '');
          if (def) {
            slot.innerHTML = `<span class="slot-glyph" style="border-color:${def.hex};color:${def.hex}">${def.shortLabel}</span><span>${def.name}</span>`;
            slot.title = '点击卸下';
            slot.addEventListener('click', () => this.toggleEquipItem(itemId));
          } else {
            slot.innerHTML = `<span class="slot-empty">空道具栏 ${i + 1}</span>`;
          }
          slotsEl.appendChild(slot);
        }
      }
      if (bagEl) {
        bagEl.innerHTML = '';
        if (this.player.inventory.length === 0) {
          bagEl.innerHTML = `<div class="bag-empty">行囊空空如也——先去暮光古镇行商「巴伦」或血月古道秘商「乌鸦」处购买秘宝吧！</div>`;
          return;
        }
        this.player.inventory.forEach((itemId, idx) => {
          const def = SG.ITEMS[itemId];
          if (!def) return;
          const isEq = this.player.hasEquipped(itemId);
          const card = document.createElement('div');
          card.className = 'shop-card' + (idx === this.invCursor ? ' selected' : '') + (isEq ? ' equipped' : '');
          card.innerHTML = `
            <div class="card-badge" style="border-color:${def.hex};color:${def.hex}">${def.shortLabel}</div>
            <div class="card-info">
              <div class="card-title">${def.name} <span class="card-tag">${isEq ? '已装备' : '背包中'}</span></div>
              <div class="card-desc">${def.desc}</div>
            </div>
            <button class="buy-btn">${isEq ? '卸下' : '装备'}</button>
          `;
          const btn = card.querySelector('button');
          if (btn) btn.addEventListener('click', () => this.toggleEquipItem(itemId));
          bagEl.appendChild(card);
        });
      }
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
        this._updateCamera(dt);
        return;
      }

      // Toggle Invincibility Mode via custom godMode key (placed after hitStop guard so input.endFrame clears it once)
      if (this.input.wasActionPressed('godMode')) {
        const enabled = this.player.toggleGodMode(this.effects, this.sfx);
        this.ui.showToast(enabled ? `◆ 无敌模式已开启（不掉血 · 按 ${this.input.getKeyLabel('godMode')} 关闭） ◆` : '◆ 无敌模式已关闭 ◆', 2.2);
      }

      this.level.updateDynamicMechanics(dt, this.elapsedTime);

      const nearbyBench = this.level.getNearbyBench(this.player.getRect());
      const nearbyMerchant = this.level.getNearbyMerchant(this.player.getRect());
      const upKey = this.input.getKeyLabel('moveUp');
      const invKey = this.input.getKeyLabel('inventory');
      if (nearbyBench && !this.player.sitting && !this.player.healing && this.player.onGround && this.input.wasActionPressed('moveUp')) {
        this.player.sitOnBench(nearbyBench, this.effects, this.sfx);
        this.level.activeBenchId = nearbyBench.id;
        this.checkpoint = { x: nearbyBench.respawnX, y: nearbyBench.respawnY };
        this.ui.showToast(`◆ 已坐下小憩 (${nearbyBench.name}) · 生命全满 · 按 [${invKey}] 打开背包 ◆`, 2.6);
      } else if (nearbyMerchant && !this.player.sitting && !this.player.healing && this.player.onGround && this.input.wasActionPressed('moveUp')) {
        this.openShop(nearbyMerchant);
        return;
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
          this.effects.spawnRing(sp.x + sp.w / 2, sp.y + 8, 52, 0x56dcff, 0.28);
          this.effects.spawnSparks(sp.x + sp.w / 2, sp.y + 8, 12, { color: 0xf0cf86 });
        }
      }

      if (this.input.wasActionPressed('cheatClearWave')) {
        this.cheatKillTrialWave();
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

      if (!this.level.bossGateLocked && !this.boss.defeated && !this.boss.dying && this.player.x > SG.CONST.BOSS_TRIGGER_X && this.player.y > 1600) {
        this.level.bossGateLocked = true;
        this.boss.activate(this.sfx, this.effects);
        this.ui.showToast('虚空掠夺者 · 渊翼魔君', 2.4);
      }

      const spawnPr = (pr) => this.spawnProjectile(pr);

      const coinTex = this.assets && this.assets.textures ? this.assets.textures.prop_coin : null;
      for (let i = this.enemies.length - 1; i >= 0; i--) {
        const e = this.enemies[i];
        if (!e.dead && Math.hypot(e.x - this.player.x, e.y - this.player.y) < 1150) {
          e.update(dt, this.player, this.level, spawnPr, this.sfx, this.effects);
        }
        if (e.dead) {
          this.drops.spawnCoins(e.x + e.w / 2, e.y + e.h / 2, e.coinDropCount || 4, e.coinDropValue || 6, coinTex);
          e.destroy();
          this.enemies.splice(i, 1);
        }
      }
      SG.separateFlyers(this.enemies, this.level);

      this.boss.update(dt, this.player, spawnPr, this.projectiles, this.effects, this.sfx, this.postFx);
      if (this.boss.dying && !this._bossDyingCleared) {
        this._bossDyingCleared = true;
        this.clearProjectiles();
        this.ui.showToast('◆ 终结一击！魔君核心正在崩解！ ◆', 2.4);
      }
      if (this.boss.justShattered) {
        this.boss.justShattered = false;
        this.level.bossGateLocked = false;
        const gt = this.level.bossGate;
        this.effects.spawnDebris(gt.x + gt.w / 2, gt.y + gt.h / 2, 10, { color: 0x6a5a82, speedMax: 300 });
        this.effects.spawnRing(gt.x + gt.w / 2, gt.y + gt.h / 2, 85, 0xf0cf86, 0.4);
      }
      if (this.boss.phase !== this._prevBossPhase) {
        this._prevBossPhase = this.boss.phase;
        this.ui.showToast(this.boss.phase === 2 ? '虚空掠夺者 · 阶段二 暗雷狂潮' : '虚空掠夺者 · 终幕 血月灾厄', 2.2);
      }

      for (let i = this.projectiles.length - 1; i >= 0; i--) {
        const pr = this.projectiles[i];
        pr.update(dt, this.level);
        this.effects.emitProjectileTrail(pr);
        if (pr.dead) {
          this.effects.spawnSparks(pr.x, pr.y, 4, { color: pr.color, speedMin: 80, speedMax: 200 });
          this.effects.spawnParticles(pr.x, pr.y, 3, { color: pr.color, speedMin: 30, speedMax: 90, gravity: 0, lifeMin: 0.2, lifeMax: 0.35 });
          pr.destroy(); this.projectiles.splice(i, 1);
        }
      }

      this._resolveCombat();

      this.drops.update(dt, this.player, this.level, this.effects, this.sfx);
      this.effects.update(dt, this.level);
      this._updateCamera(dt);

      if (this.player.hp <= 0) this.setMode('defeat');
      else if (this.boss.defeated && !this.boss.dying) this.setMode('victory');
    }

    _resolveCombat() {
      const pRect = this.player.getRect();
      const slashBox = this.player.getSlashBox();
      const slashDmg = this.player.getSlashDamage();

      if (slashBox) {
        // 1. Normal Sword Strike vs Enemies (blade clash/parry removed)
        for (const e of this.enemies) {
          if (e.dead || this.player.slashHitSet.has(e)) continue;
          if (SG.rectsOverlap(slashBox, e.getRect())) {
            this.player.slashHitSet.add(e);
            const knockDir = e.x + e.w / 2 >= this.player.x + this.player.w / 2 ? 1 : -1;
            e.takeDamage(slashDmg, knockDir, this.effects, this.sfx);
            this.player.gainSilk(SG.CONST.PLAYER.SILK_PER_HIT);
            this.effects.addHitStop(0.03);
            if (this.player.slashDir === 'down') {
              this.player.vy = SG.CONST.PLAYER.POGO_VEL;
              this.player.canDoubleJump = true;
              this.player.canAirDash = true;
            }
          }
        }

        // 2. Sword Strike vs Boss (ignored during dying cinematic)
        if (this.boss.active && !this.boss.defeated && !this.boss.dying && !this.player.slashHitSet.has(this.boss)) {
          if (SG.rectsOverlap(slashBox, this.boss.getRect())) {
            this.player.slashHitSet.add(this.boss);
            const res = this.boss.receiveSlash(slashDmg, this.player, this.effects, this.sfx, this.postFx);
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

        // 3. Sword Destroy vs Projectiles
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

        // 4. Sword Cleave vs Destructible Walls
        for (const bw of this.level.breakableWalls) {
          if (bw.broken || this.player.slashHitSet.has(bw)) continue;
          if (SG.rectsOverlap(slashBox, bw)) {
            this.player.slashHitSet.add(bw);
            bw.hp -= 1;
            this.effects.addShake(5, 0.14);
            this.effects.spawnHitFlare(bw.x + bw.w / 2, bw.y + bw.h / 2, 0xfff0b0, 96);
            this.effects.spawnSparks(bw.x + bw.w / 2, bw.y + bw.h / 2, 10, { color: 0x56dcff });
            this.effects.spawnDebris(bw.x + bw.w / 2, bw.y + bw.h / 2, 6, { color: 0x7c5a6c, speedMax: 280 });
            if (bw.hp <= 0) {
              bw.broken = true;
              this.sfx.shatter();
              this.postFx.triggerShockwave(0.5, 0.5, 1.1, 0.9);
              this.effects.addShake(9, 0.26);
              this.effects.spawnAnimFx('fx_fire_bomb', bw.x + bw.w / 2, bw.y + bw.h / 2, { scale: 1.8, startFrame: 8, duration: 0.4, additive: true });
              this.effects.spawnRing(bw.x + bw.w / 2, bw.y + bw.h / 2, 95, 0xf0cf86, 0.36);
              this.effects.spawnDebris(bw.x + bw.w / 2, bw.y + bw.h / 2, 14, { color: 0x8e80a4, speedMax: 420 });
              this.ui.showToast(`◆ ${bw.label} 已击碎！捷径开启 ◆`, 2.4);
            } else {
              this.sfx.hit();
            }
          }
        }

        // 6. Down-Slash Pogo vs Spikes
        if (this.player.slashDir === 'down' && !this.player.slashHitSet.has('hazard')) {
          for (const h of this.level.getHazards()) {
            if (SG.rectsOverlap(slashBox, h)) {
              this.player.slashHitSet.add('hazard');
              this.player.vy = SG.CONST.PLAYER.POGO_VEL;
              this.player.canDoubleJump = true;
              this.player.canAirDash = true;
              this.sfx.parry();
              this.effects.spawnSparks(this.player.x + this.player.w / 2, h.y, 6, { color: 0xf0cf86 });
              break;
            }
          }
        }
      }

      // Player cannot take stray damage during Boss defeat cinematic
      if (this.boss && this.boss.dying) return;

      for (const e of this.enemies) {
        if (e.dead) continue;
        if (e.attackHitbox && SG.rectsOverlap(pRect, e.attackHitbox)) {
          const res = this.player.takeDamage(1, e.x + e.w / 2, this.effects, this.sfx);
          if (res === true) this.postFx.triggerChromatic(0.95);
          else if (res === 'immune') this.ui.showToast('🎲 幸运骰子生效！免疫本次伤害', 1.3);
        } else if (SG.rectsOverlap(pRect, e.getRect())) {
          const res = this.player.takeDamage(1, e.x + e.w / 2, this.effects, this.sfx);
          if (res === true) this.postFx.triggerChromatic(0.8);
          else if (res === 'immune') this.ui.showToast('🎲 幸运骰子生效！免疫本次伤害', 1.3);
        }
      }

      if (this.boss.active && !this.boss.defeated && !this.boss.dying) {
        if (this.boss.attackHitbox && SG.rectsOverlap(pRect, this.boss.attackHitbox)) {
          const res = this.player.takeDamage(1, this.boss.x + this.boss.w / 2, this.effects, this.sfx);
          if (res === true) this.postFx.triggerChromatic(1.0);
          else if (res === 'immune') this.ui.showToast('🎲 幸运骰子生效！免疫本次伤害', 1.3);
        } else if (this.boss.visible && SG.rectsOverlap(pRect, this.boss.getRect())) {
          const res = this.player.takeDamage(1, this.boss.x + this.boss.w / 2, this.effects, this.sfx);
          if (res === true) this.postFx.triggerChromatic(0.85);
          else if (res === 'immune') this.ui.showToast('🎲 幸运骰子生效！免疫本次伤害', 1.3);
        }
      }

      for (const pr of this.projectiles) {
        if (!pr.dead && SG.rectsOverlap(pRect, pr.getRect())) {
          pr.dead = true;
          const res = this.player.takeDamage(pr.damage, pr.x, this.effects, this.sfx);
          if (res === true) this.postFx.triggerChromatic(0.8);
          else if (res === 'immune') this.ui.showToast('🎲 幸运骰子生效！免疫本次伤害', 1.3);
        }
      }

      for (const h of this.level.getHazards()) {
        if (SG.rectsOverlap(pRect, h)) {
          if (this.player.godMode) {
            // Invincible bounce safely out of spike pit with ZERO HP loss
            this.player.takeDamage(1, h.x + h.w / 2, this.effects, this.sfx);
            this.player.y = h.y - this.player.h - 2;
            this.player.vy = -520;
            this.player.canDoubleJump = true;
            this.player.canAirDash = true;
          } else {
            const res = this.player.takeDamage(1, h.x + h.w / 2, this.effects, this.sfx);
            if (res === 'immune') this.ui.showToast('🎲 幸运骰子生效！免疫本次伤害', 1.3);
            if (this.player.hp > 0) {
              const safe = this.level.getNearestSafeSpot(this.player.x, this.player.y);
              this.player.x = safe.x; this.player.y = safe.y;
              this.player.vx = 0; this.player.vy = 0;
              this.player.canDoubleJump = true; this.player.canAirDash = true;
            }
          }
          break;
        }
      }
    }

    _updateCamera(dt = 0.016) {
      const targetPlayerX = this.player.x + this.player.w / 2 - SG.CONST.VIEW_W / 2;
      const targetPlayerY = this.player.y + this.player.h / 2 - SG.CONST.VIEW_H / 2;
      if (this.boss && this.boss.dying) {
        // Dramatic focus pull during Boss defeat cinematic (blends smoothly back to player in stage 4)
        const bx = this.boss.deathOriginX - SG.CONST.VIEW_W / 2;
        const by = (this.boss.deathOriginY - 30) - SG.CONST.VIEW_H / 2;
        const w = this.boss.deathTimer < 3.55
          ? SG.clamp(this.boss.deathTimer / 0.55, 0, 1) * 0.65
          : SG.clamp((this.boss.deathDuration - this.boss.deathTimer) / 0.9, 0, 1) * 0.65;
        const gx = SG.lerp(targetPlayerX, bx, w);
        const gy = SG.lerp(targetPlayerY, by, w);
        const smooth = Math.min(1, dt * 6);
        this.camX = SG.lerp(this.camX, gx, smooth);
        this.camY = SG.lerp(this.camY, gy, smooth);
      } else {
        // Strict player-centered locked camera during normal exploration & combat
        this.camX = targetPlayerX;
        this.camY = targetPlayerY;
      }
    }

    _syncScene() {
      const shake = this.effects.getShakeOffset();
      const cx = this.camX + shake.x;
      const cy = this.camY + shake.y;

      const nearbyBench = this.player ? this.level.getNearbyBench(this.player.getRect()) : null;
      const nearbyMerchant = this.player ? this.level.getNearbyMerchant(this.player.getRect()) : null;
      const r = this.renderRes || 1;
      this.worldLayer.position.set(Math.round(-cx * r) / r, Math.round(-cy * r) / r);
      this.level.updatePixi(
        cx, cy, this.elapsedTime,
        this.boss && this.boss.active ? this.boss.phase : 1,
        nearbyBench,
        this.player ? this.player.sitting : false,
        this.player,
        nearbyMerchant
      );
      this.effects.syncPixi(this.player, this.elapsedTime);

      this.ui.container.visible = this.mode === 'playing' || this.mode === 'paused' || this.mode === 'keybinds' || this.mode === 'shop' || this.mode === 'inventory';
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
        global.__silkGameV17 = game;
        game.initDOM();
      }
    });
  }
})(window);
