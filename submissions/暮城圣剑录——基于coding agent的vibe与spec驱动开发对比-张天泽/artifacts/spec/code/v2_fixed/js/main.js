// 主程序入口、PixiJS 初始化、固定步长循环、顿帧调度与全系统集成（ENV-04 ~ ENV-07, RS-01, TM-01, FL-01, FL-02）
import {
  CANVAS_W, CANVAS_H, FIXED_DT, MAX_FRAME_DT, MAX_SUBSTEPS,
  GAME_STATES, HITSTOP, PLAYER_CFG,
} from './constants.js';
import { clamp, rectOverlap } from './physics.js';
import { AudioEngine } from './audio.js';
import { InputManager } from './input.js';
import { loadAllAssets } from './assets.js';
import { VFXManager, ProjectileManager } from './vfx.js';
import { World } from './world.js';
import { EconomyManager, CoinManager } from './economy.js';
import { Player } from './player.js';
import { EnemyManager } from './enemies.js';
import { Boss } from './boss.js';
import { HudAndMap } from './hud.js';
import { UIController } from './ui.js';

class Game {
  constructor() {
    this.state = GAME_STATES.START;
    this.elapsedTime = 0;
    this.gameTime = 0;
    this.hitstopTimer = 0;
    this.toast = { text: '', remaining: 0 };

    this.app = null;
    this.audio = new AudioEngine();
    this.economy = new EconomyManager();
    this.input = null;
    this.world = null;
    this.vfx = null;
    this.projectiles = null;
    this.coins = null;
    this.player = null;
    this.enemies = null;
    this.boss = null;
    this.hud = null;
    this.ui = null;
  }

  async init() {
    let loaded;
    try {
      loaded = await loadAllAssets();
    } catch (err) {
      console.error('[暮城圣剑录] 资源或关卡数据加载失败:', err);
      return;
    }

    const { levelData, textures, frames } = loaded;
    this.levelData = levelData;

    // ENV-04 PixiJS 初始化
    this.app = new PIXI.Application({
      width: CANVAS_W,
      height: CANVAS_H,
      backgroundColor: 0x261830,
      antialias: true,
      autoDensity: true,
      resolution: 1,
    });

    const mount = document.getElementById('canvas-mount');
    mount.appendChild(this.app.view);
    this._updateResolution();
    window.addEventListener('resize', () => this._updateResolution());
    this.app.view.addEventListener('pointerdown', (e) => this._handleCanvasPointerDown(e));

    // 构建各子系统
    this.world = new World(this.app.stage, levelData, textures, frames, this.app);
    this.vfx = new VFXManager(textures, frames, this.world.vfxLayer, this.world.flashLayer);
    this.projectiles = new ProjectileManager(textures, frames, this.world.projectileLayer, this.vfx);
    this.coins = new CoinManager(textures, this.world.coinLayer, this.vfx, this.audio);
    this.player = new Player(textures, frames, this.world.playerLayer, this.vfx, this.audio);
    this.enemies = new EnemyManager(frames, this.world.enemiesLayer, this.vfx, this.audio, this.projectiles, this.coins);
    this.boss = new Boss(
      textures, frames,
      this.world.bossHazardLayer, this.world.bossAuraLayer, this.world.bossLayer,
      this.vfx, this.audio, this.projectiles
    );
    this.hud = new HudAndMap(textures, this.world.hudLayer, this.world.mapLayer, levelData);

    // 全局后期滤镜 AS-14
    this.app.stage.filterArea = new PIXI.Rectangle(0, 0, CANVAS_W, CANVAS_H);
    this.app.stage.filters = [this.vfx.postFilter];

    this.ui = new UIController({
      onStartGame: () => this.startNewGame(),
      onResumeGame: () => this.setGameState(GAME_STATES.PLAYING),
      onReviveAtBench: () => this.reviveAtBench(),
      onClosePanel: () => this.closePanel(),
      onShopBuy: (id) => this.handleShopBuy(id),
      onBackpackToggle: (id) => this.handleBackpackToggle(id),
      onBackpackUnequipSlot: (idx) => this.handleBackpackUnequipSlot(idx),
    });

    // 补充 3：界面键在 keydown 事件中即时处理，不受顿帧影响
    this.input = new InputManager(
      () => this.state,
      (code) => this.handleUiKeyDown(code)
    );

    // UI-02：进入开始界面，渲染新游戏初始场景
    this._prepareInitialScene();
    this.setGameState(GAME_STATES.START);

    // ENV-05 固定步长主循环
    this._lastTime = performance.now();
    this._accumulator = 0;
    requestAnimationFrame((now) => this._loop(now));
  }

  _updateResolution() {
    if (!this.app) return;
    const container = document.getElementById('game-container');
    const rect = container.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const target = clamp((rect.width / CANVAS_W) * dpr, 1, 3);
    if (Math.abs(target - this.app.renderer.resolution) >= 0.02) {
      this.app.renderer.resolution = target;
      this.app.renderer.resize(CANVAS_W, CANVAS_H);
    }
  }

  _prepareInitialScene() {
    this.elapsedTime = 0;
    this.gameTime = 0;
    this.hitstopTimer = 0;
    this.toast = { text: '', remaining: 0 };

    this.economy.resetNewGame();
    this.world.resetNewGame();
    this.vfx.clear();
    this.projectiles.clear();
    this.coins.clear();
    this.player.resetNewGame(this.levelData.playerStart);
    this.enemies.clearAll();
    this.enemies.spawnFieldEnemies(this.levelData.enemySpawns);
    this.boss.reset(this.levelData.bossArena.bossSpawnX);
    this.hud.reset();

    this.world.forceBgForRoom('R1');
    this.world.snapCameraToPlayer(this.player);
    this.player.updateVisuals(0, 0, this.economy);
    this.world.updateVisuals(0, 0, this.player, this.boss, null, null);
  }

  // RS-01 开始新游戏
  startNewGame() {
    this.audio.initOrResume();
    this._prepareInitialScene();
    this.input.clearAll();
    this.setGameState(GAME_STATES.PLAYING);
  }

  // RS-01 在圣椅苏醒
  reviveAtBench() {
    this.audio.initOrResume();
    const bench = this.levelData.benches.find((b) => b.id === this.world.currentBenchId) || this.levelData.benches[0];
    this.hitstopTimer = 0;
    this.world.resetOnRevive();
    this.vfx.clear();
    this.projectiles.clear();
    this.enemies.clearArenaEnemies();
    this.boss.reset(this.levelData.bossArena.bossSpawnX);
    this.player.resetOnRevive({ x: bench.respawnX, y: bench.respawnY });
    const room = this.world.getRoomAt(this.player.getCenterX(), this.player.getCenterY());
    this.world.forceBgForRoom(room.id);
    this.world.snapCameraToPlayer(this.player);
    this.input.clearAll();
    this.setGameState(GAME_STATES.PLAYING);
    this.showToast(`◆ 已在「${bench.name}」苏醒 ◆`, 2.0);
  }

  setGameState(nextState, extra = {}) {
    this.state = nextState;
    if (nextState !== GAME_STATES.PLAYING) {
      this.hud.setMapOpen(false);
    }
    this.ui.setState(nextState, extra);
    this.ui.syncPanelToast(nextState, this.toast);
  }

  openShop(merchant) {
    this.input.clearAll();
    this.setGameState(GAME_STATES.SHOP, { merchant, economy: this.economy });
  }

  openBackpack() {
    this.input.clearAll();
    this.setGameState(GAME_STATES.BACKPACK, { economy: this.economy, player: this.player });
  }

  closePanel() {
    this.input.clearAll();
    this.setGameState(GAME_STATES.PLAYING);
  }

  showToast(text, duration = 2.0) {
    this.toast.text = text;
    this.toast.remaining = duration;
    this.ui.syncPanelToast(this.state, this.toast);
  }

  handleShopBuy(id) {
    const res = this.economy.buyItem(id, this.player);
    if (res.sound) this.audio.play(res.sound);
    if (res.message) this.showToast(res.message, res.duration);
    this.ui.renderShop(this.economy);
  }

  handleBackpackToggle(id) {
    const res = this.economy.toggleEquip(id, this.coins);
    if (res.playSound) this.audio.play('equip');
    if (res.message) this.showToast(res.message, res.duration);
    this.ui.renderBackpack(this.economy, this.player);
  }

  handleBackpackUnequipSlot(slotIndex) {
    const res = this.economy.unequipSlot(slotIndex, this.coins);
    if (!res) return;
    if (res.playSound) this.audio.play('equip');
    if (res.message) this.showToast(res.message, res.duration);
    this.ui.renderBackpack(this.economy, this.player);
  }

  // 补充 3 + FL-01：界面键即时处理
  handleUiKeyDown(code) {
    // M 静音在除开始界面以外的所有状态有效（FL-01）
    if (code === 'KeyM' && this.state !== GAME_STATES.START) {
      this.audio.toggleMute();
      return;
    }

    if (this.state === GAME_STATES.START) {
      if (code === 'Enter') this.startNewGame();
      return;
    }

    if (this.state === GAME_STATES.PAUSED) {
      if (code === 'Escape') this.setGameState(GAME_STATES.PLAYING);
      return;
    }

    if (this.state === GAME_STATES.DEFEAT) {
      if (code === 'KeyR') this.reviveAtBench();
      return;
    }

    if (this.state === GAME_STATES.SHOP) {
      this.ui.handleShopKey(code, this.economy);
      return;
    }

    if (this.state === GAME_STATES.BACKPACK) {
      this.ui.handleBackpackKey(code, this.economy, this.player);
      return;
    }

    if (this.state === GAME_STATES.PLAYING) {
      if (code === 'Tab') {
        this.hud.setMapOpen(!this.hud.mapOpen);
        return;
      }
      if (code === 'Escape') {
        if (this.hud.mapOpen) this.hud.setMapOpen(false);
        else this.setGameState(GAME_STATES.PAUSED);
        return;
      }
      if (code === 'KeyE' || code === 'KeyB' || code === 'KeyI') {
        if (!this.hud.mapOpen && this.player.sitting) {
          this.openBackpack();
        }
        return;
      }
      if (code === 'KeyK' && !this.hud.mapOpen) {
        this._cheatClearArenaWave();
      }
    }
  }

  _cheatClearArenaWave() {
    const ar = this.world.arenas.find((a) => a.active && !a.cleared);
    if (!ar) return;
    const solids = this.world.getActiveSolids();
    let killed = 0;
    for (const e of this.enemies.list) {
      if (e.isArena && e.arenaId === ar.id && !e.dead) {
        this.enemies.damageEnemy(e, e.hp + 9999, this.player, solids);
        killed++;
      }
    }
    if (killed > 0) {
      this.showToast(`◆ [测试] 已清除「${ar.name}」本波怪物 (${killed}) ◆`, 1.8);
    }
  }

  _handleCanvasPointerDown(e) {
    if (this.state !== GAME_STATES.PLAYING || !this.hud.mapOpen) return;
    const rect = this.app.view.getBoundingClientRect();
    const cx = ((e.clientX - rect.left) / rect.width) * CANVAS_W;
    const cy = ((e.clientY - rect.top) / rect.height) * CANVAS_H;
    const room = this.hud.getRoomAtCanvasPoint(cx, cy);
    if (room) {
      this._teleportToRoom(room);
    }
  }

  _teleportToRoom(room) {
    const inRoom = (x, y) => x >= room.x && x <= room.x + room.w && y >= room.y && y <= room.y + room.h;
    let tx = room.x + room.w * 0.5 - this.player.w * 0.5;
    let ty = room.y + room.h * 0.5 - this.player.h * 0.5;

    const bench = this.levelData.benches.find((b) => inRoom(b.x + b.w * 0.5, b.y + b.h * 0.5));
    if (bench) {
      tx = bench.respawnX;
      ty = bench.respawnY;
    } else if (room.type === 'boss') {
      tx = this.levelData.bossArena.left + 80;
      ty = this.levelData.bossArena.floorY - this.player.h - 2;
    } else {
      const safe = this.levelData.safeSpots.find((s) => inRoom(s.x, s.y));
      if (safe) {
        tx = safe.x;
        ty = safe.y;
      } else {
        const floor = this.levelData.solids.find(
          (s) => s.w >= 60 && s.x + s.w > room.x + 20 && s.x < room.x + room.w - 20 && s.y > room.y + 60 && s.y < room.y + room.h
        );
        if (floor) {
          tx = clamp(room.x + room.w * 0.5, floor.x + 12, floor.x + floor.w - this.player.w - 12);
          ty = floor.y - this.player.h - 2;
        }
      }
    }

    this.player.x = tx;
    this.player.y = ty;
    this.player.vx = 0;
    this.player.vy = 0;
    this.player.sitting = false;
    this.player.sittingBench = null;
    this.player.healing = false;
    this.player.dashTimer = 0;

    this.world.discoveredRooms.add(room.id);
    this.world.forceBgForRoom(room.id);
    this.world.snapCameraToPlayer(this.player);
    this.hud.setMapOpen(false);
    this.hud.showRoomBanner(room.name);
    this.showToast(`◆ [测试] 已传送至「${room.name}」 ◆`, 2.0);
  }

  _loop(now) {
    const rawDt = (now - this._lastTime) / 1000;
    this._lastTime = now;
    const frameDt = Math.min(MAX_FRAME_DT, Math.max(0, rawDt));

    if (this.state === GAME_STATES.SHOP || this.state === GAME_STATES.BACKPACK) {
      // 补充 1：商店或背包打开期间，提示倒计时照常按每帧 dt 递减
      if (this.toast.remaining > 0) {
        this.toast.remaining = Math.max(0, this.toast.remaining - frameDt);
      }
      this.ui.syncPanelToast(this.state, this.toast);
    } else if (this.state === GAME_STATES.PLAYING) {
      this._accumulator += frameDt;
      let steps = 0;
      while (this._accumulator >= FIXED_DT && steps < MAX_SUBSTEPS) {
        this._fixedUpdate(FIXED_DT);
        this._accumulator -= FIXED_DT;
        steps += 1;
      }
      if (steps === MAX_SUBSTEPS && this._accumulator > FIXED_DT) {
        this._accumulator = 0;
      }
    } else {
      this._accumulator = 0;
    }

    // 同步 HUD（非开始界面始终可见 HUD-01）
    const isPanelOpen = this.state === GAME_STATES.SHOP || this.state === GAME_STATES.BACKPACK;
    this.hud.update(
      this.state === GAME_STATES.PLAYING ? frameDt : 0,
      this.gameTime,
      this.state !== GAME_STATES.START,
      this.player,
      this.economy,
      this.world,
      this.boss,
      this.audio,
      this.elapsedTime,
      this.toast,
      isPanelOpen
    );

    requestAnimationFrame((t) => this._loop(t));
  }

  _fixedUpdate(dt) {
    // 计时器推进 TM-01（Boss 终结演出期间暂停）
    this.gameTime += dt;
    if (this.boss.state !== 'dying') {
      this.elapsedTime += dt;
    }
    if (this.toast.remaining > 0) {
      this.toast.remaining = Math.max(0, this.toast.remaining - dt);
    }

    // ENV-06 顿帧：特效、震屏、滤镜照常推进；游戏逻辑暂停且不清空输入
    if (this.hitstopTimer > 0) {
      this.hitstopTimer = Math.max(0, this.hitstopTimer - dt);
      this.vfx.update(dt);
      this.world.updateCamera(dt, this.player, this.boss, this.boss.outroTime);
      return;
    }

    const prevCenterX = this.player.getCenterX();
    const prevCenterY = this.player.getCenterY();

    // 1. 机关更新（移动平台、弹簧冷却）
    this.world.updateMechanics(dt, this.gameTime);

    const solids = this.world.getActiveSolids();
    const oneWays = this.world.getAllOneWays();
    const controlsLocked = this.boss.isControlsLocked() || this.hud.mapOpen;

    const callbacks = {
      showToast: (t, d) => this.showToast(t, d),
      triggerHitstop: (d) => { this.hitstopTimer = Math.max(this.hitstopTimer, d); },
      triggerShake: (s, d) => this.world.triggerShake(s, d),
      onBossDyingStart: () => {},
      onBossVanquishedBanner: () => this.hud.showVanquished(),
      onBossVictoryComplete: () => {
        this.setGameState(GAME_STATES.VICTORY, {
          summary: {
            elapsed: this.elapsedTime,
            discovered: this.world.discoveredRooms.size,
            totalRooms: this.levelData.rooms.length,
            gold: this.economy.gold,
            maxHp: this.player.maxHp,
            maxSilk: this.player.maxSilk,
          },
        });
      },
    };

    const onPlayerHit = (dmg, sx, sy) => {
      if (this.boss.state === 'dying') return;
      const took = this.player.takeDamage(dmg, sx, sy, this.economy, callbacks);
      if (took && this.player.hp <= 0) {
        const bench = this.levelData.benches.find((b) => b.id === this.world.currentBenchId) || this.levelData.benches[0];
        this.setGameState(GAME_STATES.DEFEAT, { benchName: bench.name });
      }
    };

    // 2. 玩家更新
    const pRes = this.player.update(dt, this.input, this.world, this.economy, solids, oneWays, controlsLocked, callbacks);
    if (pRes && pRes.openedShop) {
      this.input.endFrame();
      this.openShop(pRes.openedShop);
      return;
    }

    // 3. 弹簧与尖刺陷阱（MEC-02, MEC-03）
    this._updateSpringsAndHazards(onPlayerHit);
    if (this.state !== GAME_STATES.PLAYING) {
      this.input.endFrame();
      return;
    }

    // 4. 玩家挥刀判定（敌人、弹体、尖刺下劈、可破坏墙、Boss）
    this._resolvePlayerAttack(solids, callbacks);

    // 5. 试炼场逻辑（AR-01 ~ AR-07）
    this._updateArenas();

    // 6. Boss 触发与更新（BR-02, 05_Boss战）
    const ba = this.levelData.bossArena;
    if (
      !this.boss.active &&
      !this.boss.defeated &&
      this.player.getCenterX() >= ba.triggerX &&
      this.player.getCenterY() >= ba.triggerMinY
    ) {
      this.boss.startIntro(this.world, this.player);
    }

    // 7. 小怪、Boss、弹体、金币、特效更新
    this.enemies.update(dt, this.player, solids, this.boss.state !== 'dying', onPlayerHit, (s, d) => this.world.triggerShake(s, d));
    this.boss.update(dt, this.gameTime, this.player, this.world, onPlayerHit, callbacks);
    this.projectiles.update(dt, solids, this.player, onPlayerHit);
    this.coins.update(dt, this.gameTime, solids, oneWays, this.player, this.economy);
    this.vfx.update(dt);

    // 8. 房间、背景、相机、视觉同步
    this.world.updateRoomAndBg(dt, this.player, prevCenterX, prevCenterY, (room) => {
      if (this.boss.state !== 'dying') {
        this.hud.showRoomBanner(room.name);
      }
    });
    this.world.updateCamera(dt, this.player, this.boss, this.boss.outroTime);

    const nearbyBench = this.player.grounded ? this.world.findNearbyBench(this.player) : null;
    const nearbyMerchant = this.player.grounded && !nearbyBench ? this.world.findNearbyMerchant(this.player) : null;
    this.player.updateVisuals(dt, this.gameTime, this.economy);
    this.world.updateVisuals(dt, this.gameTime, this.player, this.boss, nearbyBench, nearbyMerchant);

    this.input.endFrame();
  }

  _updateSpringsAndHazards(onPlayerHit) {
    // 弹簧 MEC-02
    for (const sp of this.world.springs) {
      if (sp.cooldown <= 0 && rectOverlap(this.player, sp)) {
        sp.cooldown = 0.25;
        this.player.vy = -880;
        this.player.grounded = false;
        this.player.canDoubleJump = true;
        this.player.canAirDash = true;
        this.player.gliding = false;
        this.audio.play('spring');
        this.vfx.spawnRing(sp.x + sp.w * 0.5, sp.y + 8, 56, 0x48e0ff, 0.28);
        this.vfx.spawnSparks(sp.x + sp.w * 0.5, sp.y + 8, 10, 0x62e8ff);
      }
    }

    // 尖刺陷阱 MEC-03 & PL-33
    for (const h of this.levelData.hazards) {
      if (rectOverlap(this.player, h)) {
        if (this.player.godMode) {
          this.player.vy = -PLAYER_CFG.godSpikeVy;
          this.player.grounded = false;
          this.player.canDoubleJump = true;
          this.player.canAirDash = true;
          if (this.player.godBlockTimer <= 0) {
            this.player.godBlockTimer = PLAYER_CFG.godBlockCooldown;
            this.audio.play('god_block');
            this.vfx.spawnSparks(this.player.getCenterX(), this.player.y + this.player.h, 8, 0xffe27a);
          }
        } else {
          const prevHp = this.player.hp;
          onPlayerHit(1, h.x + h.w * 0.5, h.y);
          if (this.player.hp > 0 && this.player.hp < prevHp) {
            const spot = this.world.findNearestSafeSpot(this.player.x, this.player.y);
            this.player.x = spot.x;
            this.player.y = spot.y;
            this.player.vx = 0;
            this.player.vy = 0;
            this.player.invulnTimer = Math.max(this.player.invulnTimer, 1.0);
          }
        }
        break;
      }
    }
  }

  _resolvePlayerAttack(solids, callbacks) {
    const hb = this.player.getAttackHitbox();
    if (!hb) return;

    const dmg = this.player.getDamage(this.economy);

    // 1. 弹体消除 PL-19
    for (const p of this.projectiles.list) {
      if (p.dead || !p.parryable) continue;
      const pBox = { x: p.x - p.radius, y: p.y - p.radius, w: p.radius * 2, h: p.radius * 2 };
      if (rectOverlap(hb, pBox)) {
        p.dead = true;
        this.player.silk = Math.min(this.player.maxSilk, this.player.silk + PLAYER_CFG.parrySilk);
        this.audio.play('parry');
        this.vfx.spawnFlash(p.x, p.y, 0x52dcff, 76);
        this.vfx.spawnSparks(p.x, p.y, 8, 0xfff5d0);
        this.player.triggerPogoBounce();
      }
    }

    // 2. 尖刺下劈弹起 PL-18
    if (this.player.attackDir === 'down') {
      for (const h of this.levelData.hazards) {
        if (rectOverlap(hb, h)) {
          if (this.player.triggerPogoBounce()) {
            this.audio.play('parry');
            this.vfx.spawnSparks(this.player.getCenterX(), h.y, 8, 0xffe49c);
          }
          break;
        }
      }
    }

    // 3. 可破坏墙 PL-20 & MEC-04
    for (const bw of this.world.breakableWalls) {
      if (bw.broken || this.player.attackHitTargets.has(bw.id)) continue;
      if (rectOverlap(hb, bw)) {
        this.player.attackHitTargets.add(bw.id);
        bw.hp -= 1;
        this.player.triggerPogoBounce();
        const cx = bw.x + bw.w * 0.5;
        const cy = bw.y + bw.h * 0.5;
        if (bw.hp <= 0) {
          bw.broken = true;
          this.audio.play('break');
          this.world.triggerShake(7, 0.22);
          this.vfx.spawnStoneChunks(cx, cy, 12);
          this.vfx.spawnFlash(cx, cy, 0xffe49c, 120);
          this.showToast(`◆ 已击碎「${bw.label}」 ◆`, 2.2);
        } else {
          this.audio.play('hit');
          this.vfx.spawnSparks(cx, cy, 8, 0xffe49c);
        }
      }
    }

    // 4. 小怪命中 PL-17, PL-18, PL-21, EN-09
    for (const e of this.enemies.list) {
      if (e.dead || this.player.attackHitTargets.has(e.id)) continue;
      if (rectOverlap(hb, e)) {
        this.player.attackHitTargets.add(e.id);
        this.player.silk = Math.min(this.player.maxSilk, this.player.silk + PLAYER_CFG.hitSilk);
        this.hitstopTimer = Math.max(this.hitstopTimer, HITSTOP.HIT_ENEMY);
        this.enemies.damageEnemy(e, dmg, this.player, solids);
        this.player.triggerPogoBounce();
      }
    }

    // 5. Boss 命中
    if (this.boss.active && this.boss.hittable && !this.player.attackHitTargets.has('BOSS')) {
      if (rectOverlap(hb, this.boss)) {
        this.player.attackHitTargets.add('BOSS');
        const res = this.boss.onPlayerHit(dmg, this.player, this.world, callbacks);
        if (res.hit) {
          if (!res.parried) {
            this.player.silk = Math.min(this.player.maxSilk, this.player.silk + PLAYER_CFG.hitSilk);
          }
          this.player.triggerPogoBounce();
        }
      }
    }
  }

  _updateArenas() {
    for (const ar of this.world.arenas) {
      if (ar.cleared) continue;

      if (!ar.active) {
        if (rectOverlap(this.player, ar.triggerRect)) {
          ar.active = true;
          ar.waveIndex = 0;
          this.enemies.spawnArenaWave(ar.id, ar.waves[0]);
          this.audio.play('boss_void');
          this.world.triggerShake(5, 0.22);
          this.showToast(`◆ ${ar.name} 开启 · 第 1/${ar.waves.length} 波 ◆`, 2.4);
        }
      } else {
        if (this.enemies.countArenaAlive(ar.id) === 0) {
          ar.waveIndex += 1;
          if (ar.waveIndex < ar.waves.length) {
            this.enemies.spawnArenaWave(ar.id, ar.waves[ar.waveIndex]);
            this.audio.play('boss_void');
            this.showToast(`◆ ${ar.name} · 第 ${ar.waveIndex + 1}/${ar.waves.length} 波 ◆`, 2.2);
          } else {
            ar.cleared = true;
            ar.active = false;
            this.audio.play('arena_clear');
            this.world.triggerShake(6, 0.26);
            this.showToast(`◆ ${ar.name} 通关！结界已解除 ◆`, 2.6);
          }
        }
      }
    }
  }
}

const game = new Game();
game.init();
