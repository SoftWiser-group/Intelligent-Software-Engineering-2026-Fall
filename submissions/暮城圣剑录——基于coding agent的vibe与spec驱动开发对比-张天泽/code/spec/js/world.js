// 世界、房间、背景、相机、地形、机关、装饰与光晕（WD, CAM, BG, MEC, AR, BR, AS-09 ~ AS-13）
import { CANVAS_W, CANVAS_H, BG_GROUPS, FONT_MAIN, FONT_WORLD, parseColor } from './constants.js';
import { clamp, pointInRect, rectOverlap, smoothstep, randRange } from './physics.js';

export class World {
  constructor(stage, levelData, textures, frames, app) {
    this.stage = stage;
    this.data = levelData;
    this.textures = textures;
    this.frames = frames;
    this.app = app;

    // 相机状态
    this.camX = 0;
    this.camY = 0;
    this.shakeStrength = 0;
    this.shakeTime = 0;
    this.camMode = 'follow'; // 'follow', 'boss_intro_in', 'boss_intro_hold', 'boss_intro_out', 'boss_outro'
    this.camLerpTime = 0;
    this.camStartX = 0;
    this.camStartY = 0;

    // 背景状态
    this.currentBgRoomId = 'R1';
    this.currentBgGroup = BG_GROUPS.R1;
    this.bgVeilAlpha = 0;
    this.lastRoomId = null;
    this.discoveredRooms = new Set(['R1']);

    // 动态物件状态
    this.movingPlatforms = [];
    this.springs = [];
    this.breakableWalls = [];
    this.arenas = [];
    this.bossGateClosed = false;
    this.currentBenchId = 'bench_start';

    // 渲染层级按 AS-13 严格顺序构建
    this.bgLayer = new PIXI.Container();
    this.worldLayer = new PIXI.Container();
    this.flashLayer = new PIXI.Container();
    this.hudLayer = new PIXI.Container();
    this.mapLayer = new PIXI.Container();

    stage.addChild(this.bgLayer, this.worldLayer, this.flashLayer, this.hudLayer, this.mapLayer);

    // worldLayer 内部子层（AS-13 第 2~5 步）
    this.subVeilLayer = new PIXI.Graphics();
    this.backStructuresLayer = new PIXI.Container();
    this.arenaArchLayer = new PIXI.Container();
    this.propsBackLayer = new PIXI.Container();
    this.npcLayer = new PIXI.Container();
    this.solidsLayer = new PIXI.Container();
    this.oneWaysLayer = new PIXI.Container();
    this.mechLayer = new PIXI.Container();
    this.waterfallsGfx = new PIXI.Graphics();
    this.breakableGfx = new PIXI.Graphics();
    this.benchMarkerGfx = new PIXI.Graphics();
    this.hazardsGfx = new PIXI.Graphics();
    this.arenaGatesGfx = new PIXI.Graphics();
    this.bossGateGfx = new PIXI.Graphics();
    this.haloLayer = new PIXI.Container();
    this.promptLayer = new PIXI.Container();

    this.bossHazardLayer = new PIXI.Container();
    this.bossAuraLayer = new PIXI.Container();
    this.bossLayer = new PIXI.Container();
    this.playerLayer = new PIXI.Container();
    this.enemiesLayer = new PIXI.Container();
    this.projectileLayer = new PIXI.Container();
    this.coinLayer = new PIXI.Container();
    this.vfxLayer = new PIXI.Container();

    this.worldLayer.addChild(
      this.subVeilLayer,
      this.backStructuresLayer,
      this.arenaArchLayer,
      this.propsBackLayer,
      this.npcLayer,
      this.solidsLayer,
      this.oneWaysLayer,
      this.mechLayer,
      this.waterfallsGfx,
      this.breakableGfx,
      this.benchMarkerGfx,
      this.hazardsGfx,
      this.arenaGatesGfx,
      this.bossGateGfx,
      this.haloLayer,
      this.promptLayer,
      this.bossHazardLayer,
      this.bossAuraLayer,
      this.bossLayer,
      this.playerLayer,
      this.enemiesLayer,
      this.projectileLayer,
      this.coinLayer,
      this.vfxLayer
    );

    this._buildBackgrounds();
    this._buildStaticWorld();
    this._initDynamicObjects();
  }

  // AS-12 背景构建
  _buildBackgrounds() {
    this.bgGroups = {};

    // 古镇
    const town = new PIXI.Container();
    const townSky = new PIXI.TilingSprite(this.textures.bg_town_sky, CANVAS_W, 720);
    townSky.tileScale.set(2.5);
    const townMid = new PIXI.TilingSprite(this.textures.bg_town_mid, CANVAS_W, 720);
    townMid.tileScale.set(2.5);
    town.addChild(townSky, townMid);
    this.bgGroups.town = { container: town, layers: [{ spr: townSky, factor: 0.05 }, { spr: townMid, factor: 0.18 }] };

    // 天空
    const sky = new PIXI.Container();
    const skySky = new PIXI.TilingSprite(this.textures.bg_sky_sky, CANVAS_W, 720);
    skySky.tileScale.set(2.368);
    skySky.tint = 0xf6ecf8;
    const skySea = new PIXI.TilingSprite(this.textures.bg_sky_sea, CANVAS_W, 240);
    skySea.y = 480;
    skySea.tileScale.set(2.5);
    skySea.tint = 0xe8e4f4;
    const skyClouds = new PIXI.TilingSprite(this.textures.bg_sky_clouds, CANVAS_W, 520);
    skyClouds.y = 140;
    skyClouds.tileScale.set(2.2);
    skyClouds.tint = 0xfaf0f5;
    const skyGrounds = new PIXI.TilingSprite(this.textures.bg_sky_grounds, CANVAS_W, 260);
    skyGrounds.y = 460;
    skyGrounds.tileScale.set(2.36);
    skyGrounds.tint = 0xeadff0;
    sky.addChild(skySky, skySea, skyClouds, skyGrounds);
    this.bgGroups.sky = {
      container: sky,
      layers: [
        { spr: skySky, factor: 0.02 },
        { spr: skySea, factor: 0.08 },
        { spr: skyClouds, factor: 0.14 },
        { spr: skyGrounds, factor: 0.24 },
      ],
    };

    // 墓窟
    const cem = new PIXI.Container();
    const cemBg = new PIXI.Graphics();
    cemBg.beginFill(0x16091e).drawRect(0, 0, CANVAS_W, CANVAS_H).endFill();
    const cemSky = new PIXI.Sprite(this.textures.bg_cem_sky);
    cemSky.anchor.set(0.5, 0);
    cemSky.position.set(640, 0);
    cemSky.scale.set(Math.max(CANVAS_W / 384, CANVAS_H / 224));
    const cemMtn = new PIXI.TilingSprite(this.textures.bg_cem_mountains, CANVAS_W, 460);
    cemMtn.y = 260;
    cemMtn.tileScale.set(2.56);
    const cemGrave = new PIXI.TilingSprite(this.textures.bg_cem_graveyard, CANVAS_W, 310);
    cemGrave.y = 410;
    cemGrave.tileScale.set(2.52);
    cem.addChild(cemBg, cemSky, cemMtn, cemGrave);
    this.bgGroups.cem = { container: cem, layers: [{ spr: cemMtn, factor: 0.11 }, { spr: cemGrave, factor: 0.25 }] };

    // 圣堂
    const church = new PIXI.Container();
    const churchBg = new PIXI.Graphics();
    churchBg.beginFill(0x1e192d).drawRect(0, 0, CANVAS_W, CANVAS_H).endFill();
    const churchTile = new PIXI.TilingSprite(this.textures.bg_church, CANVAS_W, 720);
    churchTile.tileScale.set(2.8125);
    church.addChild(churchBg, churchTile);
    this.bgGroups.church = { container: church, layers: [{ spr: churchTile, factor: 0.22 }] };

    // R6 古堡回廊 & R9 暗夜大厅
    const makeArenaBg = (tex, cx, cy, sx, sy) => {
      const c = new PIXI.Container();
      const s = Math.max(CANVAS_W / 1344, CANVAS_H / 756) * 1.22;
      const spr = new PIXI.TilingSprite(tex, CANVAS_W, CANVAS_H);
      spr.tileScale.set(s);
      c.addChild(spr);
      return {
        container: c,
        arenaPan: { spr, slackX: 1344 * s - CANVAS_W, slackY: 756 * s - CANVAS_H, cx, cy, sx, sy },
      };
    };
    this.bgGroups.arena_castle = makeArenaBg(this.textures.bg_arena_castle, 3250, 1240, 1100, 760);
    this.bgGroups.arena_crypt = makeArenaBg(this.textures.bg_arena_crypt, 4350, 2090, 1300, 920);

    for (const g of Object.values(this.bgGroups)) {
      g.container.visible = false;
      this.bgLayer.addChild(g.container);
    }
    this.bgGroups.town.container.visible = true;

    // 切换暗幕 BG-04
    this.bgVeilGfx = new PIXI.Graphics();
    this.bgLayer.addChild(this.bgVeilGfx);

    // 斜光 & P3 光线 AS-12
    this.lightRaysGfx = new PIXI.Graphics();
    this.lightRaysGfx.blendMode = PIXI.BLEND_MODES.ADD;
    this.bgLayer.addChild(this.lightRaysGfx);

    this.p3RaysGfx = new PIXI.Graphics();
    this.p3RaysGfx.blendMode = PIXI.BLEND_MODES.ADD;
    this.bgLayer.addChild(this.p3RaysGfx);
  }

  _buildStaticWorld() {
    const decor = this.data.decor || {};

    // 地下遮罩 subVeil
    for (const v of decor.subVeil || []) {
      this.subVeilLayer.beginFill(parseColor(v.color), v.alpha);
      this.subVeilLayer.drawRect(v.x, v.y, v.w, v.h);
      this.subVeilLayer.endFill();
    }

    // backStructures (AS-11)
    for (const item of decor.backStructures || []) {
      const tex = this.textures[item.tex];
      if (!tex) continue;
      const spr = new PIXI.Sprite(tex);
      spr.anchor.set(0.5, 1);
      spr.position.set(item.x, item.y + 2);
      spr.scale.set(item.scale * (item.flip ? -1 : 1), item.scale);
      spr.tint = parseColor(item.tint);
      spr.alpha = item.alpha ?? 1;
      this.backStructuresLayer.addChild(spr);
    }

    // 试炼场建筑 arenaArchitecture & arenaSetup
    this._buildArenaArchitecture(decor.arenaArchitecture, decor.arenaSetup);

    // 街灯、道具精灵、圣椅 (AS-10, AS-11)
    this.halos = [];
    const addHalo = (x, y, size, tint, alpha, phase) => {
      const spr = new PIXI.Sprite(this.textures.vfx_glow);
      spr.anchor.set(0.5);
      spr.position.set(x, y);
      spr.width = size;
      spr.height = size;
      spr.tint = tint;
      spr.alpha = alpha;
      spr.blendMode = PIXI.BLEND_MODES.ADD;
      this.haloLayer.addChild(spr);
      this.halos.push({ spr, baseAlpha: alpha, phase });
      return spr;
    };

    for (const lamp of (decor.props && decor.props.lamps) || []) {
      const spr = new PIXI.Sprite(this.textures[lamp.tex]);
      spr.anchor.set(0.5, 1);
      spr.position.set(lamp.x, lamp.y + 2);
      spr.scale.set(lamp.scale);
      spr.tint = parseColor(lamp.tint);
      this.propsBackLayer.addChild(spr);
      if (lamp.halo) {
        addHalo(lamp.halo.x, lamp.halo.y, lamp.halo.size, parseColor(lamp.halo.tint), lamp.halo.alpha, lamp.halo.phase);
      }
    }

    for (const candle of (decor.props && decor.props.candles) || []) {
      addHalo(candle.x, candle.y, candle.size, parseColor(candle.tint), candle.alpha, candle.phase);
    }

    for (const item of (decor.props && decor.props.sprites) || []) {
      const tex = this.textures[item.tex];
      if (!tex) continue;
      const spr = new PIXI.Sprite(tex);
      spr.anchor.set(0.5, 1);
      spr.position.set(item.x, item.y + 2);
      spr.scale.set(item.scale * (item.flip ? -1 : 1), item.scale);
      spr.tint = parseColor(item.tint);
      spr.alpha = item.alpha ?? 1;
      this.propsBackLayer.addChild(spr);
    }

    for (const bench of this.data.benches) {
      const spr = new PIXI.Sprite(this.textures.prop_bench);
      spr.anchor.set(0.5, 1);
      spr.position.set(bench.x + bench.w / 2, bench.y + bench.h + 1);
      spr.scale.set(1.9);
      this.propsBackLayer.addChild(spr);
      addHalo(bench.x + bench.w / 2 + 34, bench.y + 2, 105, 0xffdf7a, 0.38, bench.x * 0.09);
    }

    // 村民与商人 (AS-08)
    this.animatedNpcs = [];
    for (const v of decor.villagers || []) {
      const fr = this.frames[v.sheet];
      const spr = new PIXI.Sprite(fr[0]);
      spr.anchor.set(0.5, 1);
      spr.position.set(v.x, v.y);
      spr.scale.set(v.scale * v.facing, v.scale);
      spr.tint = parseColor(v.tint);
      this.npcLayer.addChild(spr);
      this.animatedNpcs.push({ spr, frames: fr, fps: v.fps, phase: randRange(0, 5) });
    }

    const mSpriteMap = new Map((decor.merchantSprites || []).map((m) => [m.merchantId, m]));
    for (const m of this.data.merchants) {
      const ms = mSpriteMap.get(m.id);
      if (!ms) continue;
      const fr = this.frames[ms.sheet];
      const spr = new PIXI.Sprite(fr[0]);
      spr.anchor.set(0.5, 1);
      spr.position.set(m.x + m.w / 2, m.y + m.h + 1);
      spr.scale.set(ms.scale * ms.facing, ms.scale);
      spr.tint = parseColor(ms.tint);
      this.npcLayer.addChild(spr);
      this.animatedNpcs.push({ spr, frames: fr, fps: ms.fps, phase: randRange(0, 5) });
      if (ms.halo) {
        addHalo(ms.halo.x, ms.halo.y, ms.halo.size, parseColor(ms.halo.tint), ms.halo.alpha, ms.halo.phase);
      }
    }

    // 实体地形 AS-09
    this._buildSolids();

    // 单向平台 AS-10
    for (const ow of this.data.oneWays) {
      const tile = new PIXI.TilingSprite(this.textures.tile_wood_top, ow.w, 20);
      tile.position.set(ow.x, ow.y);
      tile.tileScale.set(1.4);
      this.oneWaysLayer.addChild(tile);

      const g = new PIXI.Graphics();
      g.lineStyle(1.5, 0x1a0f24, 0.9);
      g.drawRect(ow.x, ow.y, ow.w, 15);
      g.lineStyle(0);
      g.beginFill(0xe2b870, 0.72);
      g.drawRect(ow.x + 4, ow.y + 1, ow.w - 8, 2);
      g.drawRect(ow.x + 8, ow.y + 6, 4, 4);
      g.drawRect(ow.x + ow.w - 12, ow.y + 6, 4, 4);
      g.endFill();
      this.oneWaysLayer.addChild(g);
    }

    // 石碑 AS-10
    for (const tab of this.data.tablets) {
      const g = new PIXI.Graphics();
      g.beginFill(0x281c2e, 0.82);
      g.drawRect(tab.x + 98, tab.y + 42, 6, 1460 - (tab.y + 42));
      g.endFill();
      g.lineStyle(1.5, 0xdcb872, 0.78);
      g.beginFill(0x1a1024, 0.78);
      g.drawRoundedRect(tab.x - 8, tab.y - 4, 224, 46, 4);
      g.endFill();
      this.mechLayer.addChild(g);

      const t1 = new PIXI.Text(tab.line1, {
        fontFamily: FONT_MAIN,
        fontSize: 10.8,
        fontWeight: 'bold',
        fill: '#F4D8A6',
      });
      t1.position.set(tab.x, tab.y + 3);
      t1.alpha = 0.92;

      const t2 = new PIXI.Text(tab.line2, {
        fontFamily: FONT_MAIN,
        fontSize: 10,
        fontWeight: 'normal',
        fill: '#D8C4AA',
      });
      t2.position.set(tab.x, tab.y + 21);
      t2.alpha = 0.88;
      this.mechLayer.addChild(t1, t2);
    }

    // 尖刺陷阱静态绘制 AS-10
    for (const h of this.data.hazards) {
      this.hazardsGfx.beginFill(0x1c1126, 1);
      this.hazardsGfx.drawRect(h.x, h.y + 10, h.w, h.h - 10);
      this.hazardsGfx.endFill();
      for (let i = 0; i + 16 <= h.w; i += 16) {
        this.hazardsGfx.beginFill(0x8c2848, 1);
        this.hazardsGfx.drawPolygon([h.x + i, h.y + 14, h.x + i + 8, h.y - 7, h.x + i + 16, h.y + 14]);
        this.hazardsGfx.endFill();
        this.hazardsGfx.beginFill(0xf0688c, 1);
        this.hazardsGfx.drawPolygon([h.x + i + 5, h.y + 10, h.x + i + 8, h.y - 7, h.x + i + 9, h.y + 10]);
        this.hazardsGfx.endFill();
      }
    }

    // 世界内交互提示文字（圣椅 & 商人）AS-10
    this.promptText = new PIXI.Text('', {
      fontFamily: FONT_WORLD,
      fontSize: 13,
      fontWeight: 'bold',
      fill: '#FFECC2',
      stroke: '#12081B',
      strokeThickness: 4,
    });
    this.promptText.anchor.set(0.5, 1);
    this.promptText.visible = false;
    this.promptLayer.addChild(this.promptText);

    // 玩家光晕 AS-11
    this.playerHalo = new PIXI.Sprite(this.textures.vfx_glow);
    this.playerHalo.anchor.set(0.5);
    this.playerHalo.width = 210;
    this.playerHalo.height = 210;
    this.playerHalo.blendMode = PIXI.BLEND_MODES.ADD;
    this.haloLayer.addChild(this.playerHalo);
  }

  _buildArenaArchitecture(arch, setup) {
    const g = new PIXI.Graphics();
    const drawRectSpec = (r) => {
      if (r.line) g.lineStyle(r.lineW || 2, parseColor(r.line), r.lineAlpha ?? 1);
      else g.lineStyle(0);
      g.beginFill(parseColor(r.fill), r.fillAlpha ?? 1);
      if (r.r) g.drawRoundedRect(r.x, r.y, r.w, r.h, r.r);
      else g.drawRect(r.x, r.y, r.w, r.h);
      g.endFill();
    };
    const drawGateway = (gw) => {
      const dark = parseColor(gw.dark);
      const fill = parseColor(gw.fill);
      const hi = parseColor(gw.hi);
      g.lineStyle(0);
      g.beginFill(dark, 0.86);
      g.drawRoundedRect(gw.gx - 5, gw.gy - 12, gw.gw + 10, gw.gh + 12, 5);
      g.endFill();
      g.lineStyle(2, dark, 0.95);
      g.beginFill(fill, 0.9);
      g.drawRoundedRect(gw.gx, gw.gy - 8, gw.gw, gw.gh + 8, 4);
      g.endFill();
      g.lineStyle(0);
      g.beginFill(hi, 0.72);
      g.drawRoundedRect(gw.gx - 7, gw.gy - 16, gw.gw + 14, 12, 3);
      g.endFill();
    };

    if (arch && arch.R6) {
      for (const c of arch.R6.cornice || []) drawRectSpec(c);
      if (arch.R6.corbels) {
        const cb = arch.R6.corbels;
        for (const x of cb.xs) {
          drawRectSpec({ ...cb.block, x: x + cb.block.dx });
          drawRectSpec({ ...cb.gem, x: x + cb.gem.dx });
        }
      }
      for (const gw of arch.R6.gateways || []) drawGateway(gw);
    }
    if (arch && arch.R9) {
      for (const p of arch.R9.leftPilaster || []) drawRectSpec(p);
      for (const l of arch.R9.lintels || []) drawRectSpec(l);
      for (const gw of arch.R9.gateways || []) drawGateway(gw);
    }
    this.arenaArchLayer.addChild(g);

    // arenaSetup（_arenaSetup绘制 + AS-11）
    this.arenaVisuals = [];
    for (const st of setup || []) {
      const sideHalos = [];
      for (const wx of st.wings) {
        const bal = new PIXI.Sprite(this.textures.prop_balustrade);
        bal.anchor.set(0.5, 1);
        bal.position.set(wx, st.floorY + 2);
        bal.scale.set(1.5);
        bal.tint = st.crypt ? 0xbeb4d4 : 0xcac0dc;
        this.arenaArchLayer.addChild(bal);

        const sh = new PIXI.Sprite(this.textures.vfx_glow);
        sh.anchor.set(0.5);
        sh.position.set(wx, st.floorY - 72);
        sh.width = 185;
        sh.height = 185;
        sh.blendMode = PIXI.BLEND_MODES.ADD;
        this.arenaArchLayer.addChild(sh);
        sideHalos.push(sh);
      }

      const floorGlow = new PIXI.Sprite(this.textures.vfx_glow);
      floorGlow.anchor.set(0.5);
      floorGlow.position.set(st.cx, st.floorY - 6);
      floorGlow.width = st.diam * 1.2;
      floorGlow.height = st.diam * 0.28;
      floorGlow.blendMode = PIXI.BLEND_MODES.ADD;
      this.arenaArchLayer.addChild(floorGlow);

      const runeHolder = new PIXI.Container();
      runeHolder.position.set(st.cx, st.floorY - 4);
      runeHolder.scale.set(1, 0.24);
      const rune = new PIXI.Sprite(this.textures.vfx_rune_circle);
      rune.anchor.set(0.5);
      rune.width = st.diam;
      rune.height = st.diam;
      rune.blendMode = PIXI.BLEND_MODES.ADD;
      runeHolder.addChild(rune);
      this.arenaArchLayer.addChild(runeHolder);

      this.arenaVisuals.push({
        arenaId: st.arenaId,
        crypt: st.crypt,
        diam: st.diam,
        rune,
        floorGlow,
        sideHalos,
      });
    }
  }

  _buildSolids() {
    for (const s of this.data.solids) {
      const isCavern = s.y >= 2000 && s.x < 4950;
      const isSky = s.y < 800;

      let texKey = 'tile_castle_brick';
      let tileScale = 2.0;
      let tint = 0xffffff;

      if (s.kind === 'astral') {
        texKey = 'tile_church_stone';
        tileScale = 2.0;
        tint = 0xece4f8;
      } else if (s.kind === 'tower') {
        texKey = 'tile_castle_amber';
        tileScale = 1.6;
        tint = 0xf2e4d0;
      } else if (s.kind === 'moss') {
        if (isCavern) {
          texKey = 'tile_dungeon_stone';
          tileScale = 2.0;
          tint = 0xcab8d4;
        } else {
          texKey = 'tile_church_stone';
          tileScale = 1.65;
          tint = isSky ? 0xaba2b8 : 0x7e6878;
        }
      } else if (s.kind === 'stone') {
        const useDungeon = s.y >= 1600 || (s.x >= 2740 && s.x <= 4960);
        texKey = useDungeon ? 'tile_dungeon_stone' : 'tile_castle_brick';
        tileScale = 2.0;
        tint = s.y >= 1600 ? 0xd2c4da : 0xb29eb2;
      }

      const fill = new PIXI.TilingSprite(this.textures[texKey], s.w, s.h);
      fill.position.set(s.x, s.y);
      fill.tileScale.set(tileScale);
      fill.tint = tint;
      this.solidsLayer.addChild(fill);

      // 顶面条
      if (s.y > 0 && s.y < 2540 && s.w <= 3000) {
        if (s.kind === 'astral') {
          const cap = new PIXI.TilingSprite(this.textures.tile_church_cap, s.w, Math.min(s.h, 53));
          cap.position.set(s.x, s.y - 3);
          cap.tileScale.set(1.25);
          this.solidsLayer.addChild(cap);
        } else if (s.kind === 'moss') {
          if (isCavern) {
            const cap = new PIXI.TilingSprite(this.textures.tile_cem_cap, s.w, Math.min(s.h + 10, 64));
            cap.position.set(s.x, s.y - 12);
            cap.tileScale.set(1.45);
            this.solidsLayer.addChild(cap);
          } else {
            const cap = new PIXI.TilingSprite(this.textures.tile_town_cap, s.w, Math.min(s.h + 8, 65));
            cap.position.set(s.x, s.y - 12);
            cap.tileScale.set(1.35);
            if (isSky) cap.tint = 0xe8f4dc;
            this.solidsLayer.addChild(cap);
          }
          if (isSky) {
            const grass = new PIXI.Graphics();
            grass.beginFill(0x66b842, 0.92).drawRect(s.x, s.y, s.w, 5).endFill();
            grass.beginFill(0xb0e864, 0.85).drawRect(s.x, s.y, s.w, 2).endFill();
            this.solidsLayer.addChild(grass);
          }
        } else if (s.kind === 'stone' && s.h <= 220) {
          const cap = new PIXI.TilingSprite(this.textures.tile_dungeon_cap, s.w, Math.min(s.h, 30));
          cap.position.set(s.x, s.y);
          cap.tileScale.set(1.35);
          this.solidsLayer.addChild(cap);
        } else if (s.kind === 'tower') {
          const bar = new PIXI.Graphics();
          bar.beginFill(0xe8be6e, 0.85).drawRect(s.x, s.y, s.w, 3).endFill();
          this.solidsLayer.addChild(bar);
        }
      }

      // 描边
      const edge = new PIXI.Graphics();
      edge.lineStyle(2, 0x160d22, 0.72);
      edge.drawRect(s.x + 1, s.y + 1, s.w - 2, s.h - 2);
      this.solidsLayer.addChild(edge);
    }
  }

  _initDynamicObjects() {
    // 移动平台 MEC-01 + AS-10
    for (const mp of this.data.movingPlatforms) {
      const g = new PIXI.Graphics();
      g.lineStyle(2, 0xe6bf7c, 1);
      g.beginFill(0x3a2e4d, 1);
      g.drawRect(0, 0, mp.w, mp.h);
      g.endFill();
      g.lineStyle(0);
      g.beginFill(0x6b5a88, 1);
      g.drawRect(2, 2, mp.w - 4, 4);
      g.endFill();
      g.beginFill(0x48e0ff, 1);
      g.drawRect(14, mp.h - 5, mp.w - 28, 3);
      g.endFill();
      g.position.set(mp.baseX, mp.baseY);
      this.mechLayer.addChild(g);

      this.movingPlatforms.push({
        ...mp,
        x: mp.baseX,
        y: mp.baseY,
        dx: 0,
        dy: 0,
        gfx: g,
      });
    }

    // 弹簧 MEC-02 + AS-10 + AS-11
    for (const sp of this.data.springs) {
      const spr = new PIXI.Sprite(this.textures.prop_spring);
      spr.anchor.set(0.5, 1);
      spr.position.set(sp.x + sp.w / 2, sp.y + sp.h + 2);
      spr.scale.set(2.15, 2.15);
      this.mechLayer.addChild(spr);

      const halo = new PIXI.Sprite(this.textures.vfx_glow);
      halo.anchor.set(0.5);
      halo.position.set(sp.x + sp.w / 2, sp.y + 10);
      halo.width = 110;
      halo.height = 110;
      halo.tint = 0x48e0ff;
      halo.alpha = 0.34;
      halo.blendMode = PIXI.BLEND_MODES.ADD;
      this.haloLayer.addChild(halo);
      this.halos.push({ spr: halo, baseAlpha: 0.34, phase: sp.x * 0.07 });

      this.springs.push({
        ...sp,
        cooldown: 0,
        spr,
      });
    }

    // 可破坏墙 MEC-04
    this.breakableWalls = this.data.breakableWalls.map((bw) => ({
      ...bw,
      hp: bw.maxHp,
      broken: false,
    }));

    // 试炼场 AR-01
    this.arenas = this.data.arenas.map((a) => ({
      ...a,
      active: false,
      cleared: false,
      waveIndex: -1,
    }));
  }

  resetNewGame() {
    this.discoveredRooms = new Set(['R1']);
    this.lastRoomId = null;
    this.currentBgRoomId = 'R1';
    this.currentBgGroup = BG_GROUPS.R1;
    this.bgVeilAlpha = 0;
    this.currentBenchId = 'bench_start';
    this.bossGateClosed = false;
    this.shakeStrength = 0;
    this.shakeTime = 0;
    this.camMode = 'follow';
    for (const bw of this.breakableWalls) {
      bw.hp = bw.maxHp;
      bw.broken = false;
    }
    for (const a of this.arenas) {
      a.active = false;
      a.cleared = false;
      a.waveIndex = -1;
    }
    for (const sp of this.springs) sp.cooldown = 0;
    this._applyBgVisibility();
  }

  resetOnRevive() {
    this.bossGateClosed = false;
    this.shakeStrength = 0;
    this.shakeTime = 0;
    this.camMode = 'follow';
    for (const a of this.arenas) {
      if (!a.cleared) {
        a.active = false;
        a.waveIndex = -1;
      }
    }
    for (const sp of this.springs) sp.cooldown = 0;
  }

  getActiveSolids() {
    const out = this.data.solids.slice();
    for (const bw of this.breakableWalls) {
      if (!bw.broken) out.push(bw);
    }
    for (const a of this.arenas) {
      if (a.active && !a.cleared) {
        for (const gate of a.gates) out.push(gate);
      }
    }
    if (this.bossGateClosed) {
      out.push(this.data.bossGate);
    }
    return out;
  }

  getAllOneWays() {
    return this.data.oneWays.concat(this.movingPlatforms);
  }

  // WD-04
  getRoomAt(cx, cy) {
    for (const r of this.data.rooms) {
      if (pointInRect(cx, cy, r)) return r;
    }
    return this.data.rooms[0];
  }

  getRoomById(id) {
    return this.data.rooms.find((r) => r.id === id) || this.data.rooms[0];
  }

  triggerShake(strength, duration) {
    if (duration <= 0) return;
    if (strength >= this.shakeStrength || this.shakeTime <= 0) {
      this.shakeStrength = strength;
      this.shakeTime = Math.max(this.shakeTime, duration);
    } else {
      this.shakeTime = Math.max(this.shakeTime, duration);
    }
  }

  startBossIntroCam(player) {
    this.camMode = 'boss_intro_in';
    this.camLerpTime = 0;
    this.camStartX = player.getCenterX();
    this.camStartY = player.getCenterY();
  }

  startBossIntroReturnCam(boss) {
    this.camMode = 'boss_intro_out';
    this.camLerpTime = 0;
    this.camStartX = boss.getCenterX();
    this.camStartY = boss.getCenterY();
  }

  // 相机更新（CAM-01 ~ CAM-04）
  updateCamera(dt, player, boss, bossOutroTime) {
    if (bossOutroTime >= 0) {
      // CAM-03
      const t = bossOutroTime;
      const w = t < 3.55
        ? 0.65 * Math.min(1, t / 0.55)
        : 0.65 * clamp((4.6 - t) / 0.9, 0, 1);
      const tx = player.getCenterX() + (boss.getCenterX() - player.getCenterX()) * w;
      const ty = player.getCenterY() + (boss.getCenterY() - 30 - player.getCenterY()) * w;
      const alpha = Math.min(1, 6 * dt);
      this.camX += (tx - this.camX) * alpha;
      this.camY += (ty - this.camY) * alpha;
    } else if (this.camMode === 'boss_intro_in') {
      this.camLerpTime += dt;
      const k = smoothstep(this.camLerpTime / 0.6);
      this.camX = this.camStartX + (boss.getCenterX() - this.camStartX) * k;
      this.camY = this.camStartY + (boss.getCenterY() - this.camStartY) * k;
      if (this.camLerpTime >= 0.6) {
        this.camMode = 'boss_intro_hold';
      }
    } else if (this.camMode === 'boss_intro_hold') {
      this.camX = boss.getCenterX();
      this.camY = boss.getCenterY();
    } else if (this.camMode === 'boss_intro_out') {
      this.camLerpTime += dt;
      const k = smoothstep(this.camLerpTime / 0.6);
      this.camX = this.camStartX + (player.getCenterX() - this.camStartX) * k;
      this.camY = this.camStartY + (player.getCenterY() - this.camStartY) * k;
      if (this.camLerpTime >= 0.6) {
        this.camMode = 'follow';
      }
    } else {
      // CAM-01
      this.camX = player.getCenterX();
      this.camY = player.getCenterY();
    }

    let ox = 0;
    let oy = 0;
    if (this.shakeTime > 0) {
      this.shakeTime -= dt;
      ox = randRange(-this.shakeStrength, this.shakeStrength);
      oy = randRange(-this.shakeStrength, this.shakeStrength);
      if (this.shakeTime <= 0) {
        this.shakeStrength = 0;
        this.shakeTime = 0;
      }
    }

    this.viewLeft = this.camX - CANVAS_W * 0.5 + ox;
    this.viewTop = this.camY - CANVAS_H * 0.5 + oy;

    // AS-13 位移取整到设备像素
    const res = this.app.renderer.resolution || 1;
    this.worldLayer.x = Math.round(-this.viewLeft * res) / res;
    this.worldLayer.y = Math.round(-this.viewTop * res) / res;
  }

  snapCameraToPlayer(player) {
    this.camMode = 'follow';
    this.camX = player.getCenterX();
    this.camY = player.getCenterY();
    this.viewLeft = this.camX - CANVAS_W * 0.5;
    this.viewTop = this.camY - CANVAS_H * 0.5;
    const res = this.app.renderer.resolution || 1;
    this.worldLayer.x = Math.round(-this.viewLeft * res) / res;
    this.worldLayer.y = Math.round(-this.viewTop * res) / res;
  }

  worldToScreenUV(wx, wy) {
    return {
      u: clamp((wx - this.viewLeft) / CANVAS_W, 0, 1),
      v: clamp((wy - this.viewTop) / CANVAS_H, 0, 1),
    };
  }

  // BG-03, BG-04 房间与背景切换
  updateRoomAndBg(dt, player, prevCenterX, prevCenterY, onRoomChange) {
    const px = player.getCenterX();
    const py = player.getCenterY();

    const curRoom = this.getRoomAt(px, py);
    this.discoveredRooms.add(curRoom.id);
    if (curRoom.id !== this.lastRoomId) {
      this.lastRoomId = curRoom.id;
      if (onRoomChange) onRoomChange(curRoom);
    }

    // BG-03：只要玩家中心仍在当前背景所属房间内，背景不切换
    const bgRoom = this.getRoomById(this.currentBgRoomId);
    if (!pointInRect(px, py, bgRoom)) {
      const nextGroup = BG_GROUPS[curRoom.id] || 'town';
      const oldGroup = this.currentBgGroup;
      this.currentBgRoomId = curRoom.id;
      this.currentBgGroup = nextGroup;
      this._applyBgVisibility();

      if (nextGroup !== oldGroup) {
        const moveDist = Math.hypot(px - prevCenterX, py - prevCenterY);
        if (moveDist <= 220) {
          this.bgVeilAlpha = 0.42;
        }
      }
    }

    if (this.bgVeilAlpha > 0) {
      this.bgVeilAlpha = Math.max(0, this.bgVeilAlpha - 1.9 * dt);
    }
    this.bgVeilGfx.clear();
    if (this.bgVeilAlpha > 0) {
      this.bgVeilGfx.beginFill(0x000000, this.bgVeilAlpha);
      this.bgVeilGfx.drawRect(0, 0, CANVAS_W, CANVAS_H);
      this.bgVeilGfx.endFill();
    }
  }

  forceBgForRoom(roomId) {
    this.currentBgRoomId = roomId;
    this.currentBgGroup = BG_GROUPS[roomId] || 'town';
    this.bgVeilAlpha = 0;
    this._applyBgVisibility();
  }

  _applyBgVisibility() {
    for (const [key, g] of Object.entries(this.bgGroups)) {
      g.container.visible = key === this.currentBgGroup;
    }
  }

  // 更新移动平台与弹簧冷却（顿帧期间不推进）
  updateMechanics(dt, gameTime) {
    for (const mp of this.movingPlatforms) {
      const nx = mp.baseX + Math.sin(gameTime * mp.speed + mp.phase) * mp.ampX;
      const ny = mp.baseY + Math.cos(gameTime * mp.speed + mp.phase) * mp.ampY;
      mp.dx = nx - mp.x;
      mp.dy = ny - mp.y;
      mp.x = nx;
      mp.y = ny;
      mp.gfx.position.set(nx, ny);
    }
    for (const sp of this.springs) {
      if (sp.cooldown > 0) sp.cooldown = Math.max(0, sp.cooldown - dt);
    }
  }

  // 每帧渲染动态世界视觉（背景视差、斜光、瀑布、可破坏墙、圣椅标记、门、光晕、NPC、提示）
  updateVisuals(dt, gameTime, player, boss, nearbyBench, nearbyMerchant) {
    // 1. 背景视差 BG-02 & AS-12
    const activeBg = this.bgGroups[this.currentBgGroup];
    if (activeBg) {
      if (activeBg.layers) {
        for (const l of activeBg.layers) {
          l.spr.tilePosition.x = -this.viewLeft * l.factor;
        }
      } else if (activeBg.arenaPan) {
        const p = activeBg.arenaPan;
        const vcx = this.viewLeft + CANVAS_W * 0.5;
        const vcy = this.viewTop + CANVAS_H * 0.5;
        const fx = clamp(0.5 + (vcx - p.cx) / p.sx, 0, 1);
        const fy = clamp(0.5 + (vcy - p.cy) / p.sy, 0, 1);
        p.spr.tilePosition.set(-fx * p.slackX, -fy * p.slackY);
      }
    }

    // 斜光 AS-12
    this.lightRaysGfx.clear();
    let rayColor = 0xffb8a0;
    let rayBaseA = 0.032;
    if (this.currentBgGroup === 'church') {
      rayColor = 0xc098ff;
      rayBaseA = 0.04;
    } else if (this.currentBgGroup === 'sky') {
      rayColor = 0xfff4d0;
    } else if (this.currentBgGroup === 'cem') {
      rayColor = 0xf068a8;
    }
    for (let i = 0; i < 4; i++) {
      const raw = (380 * i - this.viewLeft * 0.16) % 1520;
      const rx = (raw < 0 ? raw + 1520 : raw) - 140;
      const w = 20 * Math.sin(0.45 * gameTime + 1.4 * i);
      const a = rayBaseA + 0.012 * Math.sin(gameTime + i);
      this.lightRaysGfx.beginFill(rayColor, a);
      this.lightRaysGfx.drawPolygon([
        rx + w, 0,
        rx + 110 + w, 0,
        rx + 340 + 0.5 * w, 720,
        rx + 155 + 0.5 * w, 720,
      ]);
      this.lightRaysGfx.endFill();
    }

    // P3 圣堂光线 AS-12
    this.p3RaysGfx.clear();
    if (boss && boss.phase === 3 && this.currentBgGroup === 'church') {
      const a = 0.32 * (0.5 + 0.3 * Math.sin(3.8 * gameTime));
      this.p3RaysGfx.lineStyle(2, 0xf2c870, a);
      for (let k = -5; k <= 5; k++) {
        this.p3RaysGfx.moveTo(640 + 95 * k, 0);
        this.p3RaysGfx.lineTo(640 + 42 * k, 340 + 20 * Math.sin(2 * gameTime + k));
      }
    }

    // 2. NPC 动画 AS-08
    for (const npc of this.animatedNpcs) {
      const idx = Math.floor((gameTime + npc.phase) * npc.fps) % npc.frames.length;
      npc.spr.texture = npc.frames[idx];
    }

    // 3. 弹簧缩放 AS-10
    for (const sp of this.springs) {
      const mul = sp.cooldown > 0 ? 1.32 : (1 + 0.05 * Math.sin(4.5 * gameTime));
      sp.spr.scale.set(2.15, 2.15 * mul);
    }

    // 4. 瀑布 AS-10
    this.waterfallsGfx.clear();
    for (const wf of this.data.waterfalls) {
      this.waterfallsGfx.beginFill(0x3a6a9c, 0.28);
      this.waterfallsGfx.drawRect(wf.x, wf.y, wf.w, wf.h);
      this.waterfallsGfx.endFill();
      this.waterfallsGfx.lineStyle(2.5, 0xb8dcff, 0.44);
      const maxY = wf.y + wf.h - 40;
      for (let k = 0; k < 4; k++) {
        const lx = wf.x + 14 + k * (wf.w / 4);
        const offset = (220 * gameTime + 90 * k) % 120;
        for (let sy = wf.y + offset - 120; sy < maxY; sy += 120) {
          const y1 = Math.max(wf.y, sy);
          const y2 = Math.min(maxY, sy + 52);
          if (y2 > y1) {
            this.waterfallsGfx.moveTo(lx, y1);
            this.waterfallsGfx.lineTo(lx, y2);
          }
        }
      }
      this.waterfallsGfx.lineStyle(0);
    }

    // 5. 可破坏墙 AS-10
    this.breakableGfx.clear();
    for (const bw of this.breakableWalls) {
      if (bw.broken) continue;
      this.breakableGfx.lineStyle(2.5, 0xe6bf7c, 0.95);
      this.breakableGfx.beginFill(0x523442, 0.96);
      this.breakableGfx.drawRect(bw.x, bw.y, bw.w, bw.h);
      this.breakableGfx.endFill();

      const ca = 0.65 + 0.35 * Math.sin(5 * gameTime);
      this.breakableGfx.lineStyle(2.5, 0xffe89c, ca);
      this.breakableGfx.moveTo(bw.x + 0.16 * bw.w, bw.y + 0.24 * bw.h);
      this.breakableGfx.lineTo(bw.x + 0.5 * bw.w, bw.y + 0.58 * bw.h);
      this.breakableGfx.lineTo(bw.x + 0.84 * bw.w, bw.y + 0.26 * bw.h);
      if (bw.hp <= 2) {
        this.breakableGfx.moveTo(bw.x + 0.35 * bw.w, bw.y + 0.85 * bw.h);
        this.breakableGfx.lineTo(bw.x + 0.52 * bw.w, bw.y + 0.54 * bw.h);
      }
    }

    // 6. 圣椅标记 AS-10
    this.benchMarkerGfx.clear();
    for (const b of this.data.benches) {
      const isCur = b.id === this.currentBenchId;
      const cx = b.x + b.w / 2;
      const by = b.y + b.h;
      this.benchMarkerGfx.beginFill(isCur ? 0xffdc78 : 0x52dcff, isCur ? 0.16 : 0.08);
      this.benchMarkerGfx.drawEllipse(cx, by - 2, 54, 10);
      this.benchMarkerGfx.endFill();

      const orbY = b.y - 26 + 2.5 * Math.sin(3.5 * gameTime + b.x);
      const orbCol = isCur ? 0xffe88c : 0x6ce4ff;
      this.benchMarkerGfx.beginFill(orbCol, 0.26);
      this.benchMarkerGfx.drawCircle(cx, orbY, 10);
      this.benchMarkerGfx.endFill();
      this.benchMarkerGfx.beginFill(orbCol, 1);
      this.benchMarkerGfx.drawPolygon([cx, orbY - 5, cx + 5, orbY, cx, orbY + 5, cx - 5, orbY]);
      this.benchMarkerGfx.endFill();
    }

    // 7. 试炼场门与视觉 AS-10 & AS-11
    this.arenaGatesGfx.clear();
    const sVal = Math.sin(5.4 * gameTime);
    for (const av of this.arenaVisuals) {
      const ar = this.arenas.find((a) => a.id === av.arenaId);
      let rotSpd = 0.28;
      if (ar && ar.active && !ar.cleared) {
        rotSpd = 0.88;
        av.rune.tint = av.crypt ? 0xe868b4 : 0xffe484;
        av.rune.alpha = 0.58 + 0.14 * sVal;
        av.floorGlow.tint = av.crypt ? 0xd058ff : 0xffb84d;
        av.floorGlow.alpha = 0.42 + 0.1 * sVal;
        av.floorGlow.width = av.diam * 1.2 * (1 + 0.05 * sVal);
        av.floorGlow.height = av.diam * 0.28 * (1 + 0.05 * sVal);
        for (const sh of av.sideHalos) {
          sh.tint = av.crypt ? 0xe078ff : 0xffd268;
          sh.alpha = 0.5 + 0.12 * sVal;
          sh.width = 185 * (1.16 + 0.06 * sVal);
          sh.height = 185 * (1.16 + 0.06 * sVal);
        }
      } else if (ar && ar.cleared) {
        rotSpd = 0.16;
        av.rune.tint = 0xffe8b0;
        av.rune.alpha = 0.34;
        av.floorGlow.tint = 0xf4d898;
        av.floorGlow.alpha = 0.26;
        av.floorGlow.width = av.diam * 1.2;
        av.floorGlow.height = av.diam * 0.28;
        for (const sh of av.sideHalos) {
          sh.tint = 0xffe49c;
          sh.alpha = 0.38;
          sh.width = 185;
          sh.height = 185;
        }
      } else {
        rotSpd = 0.28;
        av.rune.tint = av.crypt ? 0xb478ff : 0xf0cf86;
        av.rune.alpha = 0.25;
        av.floorGlow.tint = av.crypt ? 0x9b54ff : 0xffae4a;
        av.floorGlow.alpha = 0.21;
        av.floorGlow.width = av.diam * 1.2;
        av.floorGlow.height = av.diam * 0.28;
        for (const sh of av.sideHalos) {
          sh.tint = av.crypt ? 0x9b54ff : 0xffbe54;
          sh.alpha = 0.32;
          sh.width = 185;
          sh.height = 185;
        }
      }
      av.rune.rotation += rotSpd * dt;
    }

    const gp = 0.72 + 0.28 * Math.sin(7 * gameTime);
    for (const ar of this.arenas) {
      if (!ar.active || ar.cleared) continue;
      for (const gate of ar.gates) {
        const g = this.arenaGatesGfx;
        g.lineStyle(2.5, 0xf0cf86, 0.94 * gp);
        g.beginFill(0x6e2498, 0.36 * gp);
        g.drawRoundedRect(gate.x, gate.y, gate.w, gate.h, 3);
        g.endFill();

        if (gate.h > gate.w) {
          // 竖门
          g.lineStyle(2, 0x241436, 0.9);
          for (let y = gate.y + 20; y < gate.y + gate.h; y += 24) {
            g.moveTo(gate.x, y);
            g.lineTo(gate.x + gate.w, y);
          }
          g.lineStyle(2, 0xffe49c, 0.82 * gp);
          g.moveTo(gate.x + gate.w / 2, gate.y + 10);
          g.lineTo(gate.x + gate.w / 2, gate.y + gate.h - 10);
          g.lineStyle(0);
          g.beginFill(0xffe89c, 0.88 * gp);
          for (let off = 26; off < gate.h - 20; off += 42) {
            const dy = gate.y + off + 3.5 * Math.sin(3.5 * gameTime + off);
            const dx = gate.x + gate.w / 2;
            g.drawPolygon([dx, dy - 5.5, dx + 6, dy, dx, dy + 5.5, dx - 6, dy]);
          }
          g.endFill();
          g.beginFill(0xc89e52, 0.95);
          g.drawRect(gate.x - 2, gate.y, gate.w + 4, 8);
          g.drawRect(gate.x - 2, gate.y + gate.h - 8, gate.w + 4, 8);
          g.endFill();
        } else {
          // 横门
          g.lineStyle(2, 0x241436, 0.9);
          for (let x = gate.x + 24; x < gate.x + gate.w; x += 28) {
            g.moveTo(x, gate.y);
            g.lineTo(x, gate.y + gate.h);
          }
          g.lineStyle(2, 0xffe49c, 0.82 * gp);
          g.moveTo(gate.x + 10, gate.y + gate.h / 2);
          g.lineTo(gate.x + gate.w - 10, gate.y + gate.h / 2);
          g.lineStyle(0);
          g.beginFill(0xffe89c, 0.88 * gp);
          for (let off = 32; off < gate.w - 20; off += 52) {
            const dx = gate.x + off + 3.5 * Math.sin(3.5 * gameTime + off);
            const dy = gate.y + gate.h / 2;
            g.drawPolygon([dx, dy - 5.5, dx + 6, dy, dx, dy + 5.5, dx - 6, dy]);
          }
          g.endFill();
          g.beginFill(0xc89e52, 0.95);
          g.drawRect(gate.x, gate.y - 2, 10, gate.h + 4);
          g.drawRect(gate.x + gate.w - 10, gate.y - 2, 10, gate.h + 4);
          g.endFill();
        }
      }
    }

    // 8. Boss 门 AS-10
    this.bossGateGfx.clear();
    if (this.bossGateClosed) {
      const bg = this.data.bossGate;
      const bp = 0.72 + 0.28 * Math.sin(6 * gameTime);
      this.bossGateGfx.lineStyle(3, 0xe84870, bp);
      this.bossGateGfx.beginFill(0x281238, 0.92);
      this.bossGateGfx.drawRect(bg.x, bg.y, bg.w, bg.h);
      this.bossGateGfx.endFill();
      this.bossGateGfx.lineStyle(2, 0xe6bf7c, 0.78);
      this.bossGateGfx.moveTo(bg.x + bg.w * 0.33, bg.y);
      this.bossGateGfx.lineTo(bg.x + bg.w * 0.33, bg.y + bg.h);
      this.bossGateGfx.moveTo(bg.x + bg.w * 0.67, bg.y);
      this.bossGateGfx.lineTo(bg.x + bg.w * 0.67, bg.y + bg.h);
      for (let y = bg.y + 26; y < bg.y + bg.h; y += 32) {
        this.bossGateGfx.moveTo(bg.x, y);
        this.bossGateGfx.lineTo(bg.x + bg.w, y);
      }
    }

    // 9. 光晕脉冲 AS-11
    for (const h of this.halos) {
      h.spr.alpha = clamp(h.baseAlpha + 0.07 * Math.sin(5.2 * gameTime + h.phase), 0, 1);
    }

    // 玩家光晕 AS-11
    this.playerHalo.position.set(player.getCenterX(), player.getCenterY() - 4);
    if (player.godMode) {
      this.playerHalo.tint = 0xffe070;
      this.playerHalo.alpha = 0.32;
    } else if (player.healing) {
      this.playerHalo.tint = 0xffdc78;
      this.playerHalo.alpha = 0.48;
    } else {
      this.playerHalo.tint = 0xffe6c0;
      this.playerHalo.alpha = 0.22;
    }

    // 10. 世界内提示 AS-10, BN-02, BN-04, SP-02
    if (player.sitting && player.sittingBench) {
      const b = player.sittingBench;
      this.promptText.text = '小憩中 · 按 [E]/[B] 打开背包装备 · ←/→/Z 起身';
      this.promptText.style.fill = '#FFECC2';
      this.promptText.position.set(b.x + b.w / 2, b.y - 46 + 3 * Math.sin(4 * gameTime));
      this.promptText.visible = true;
    } else if (nearbyBench) {
      this.promptText.text = `[↑] 坐下小憩 (${nearbyBench.name})`;
      this.promptText.style.fill = '#FFECC2';
      this.promptText.position.set(nearbyBench.x + nearbyBench.w / 2, nearbyBench.y - 46 + 3 * Math.sin(4 * gameTime));
      this.promptText.visible = true;
    } else if (nearbyMerchant) {
      this.promptText.text = `[↑] 与商人交易 (${nearbyMerchant.name})`;
      this.promptText.style.fill = '#FFDF78';
      this.promptText.position.set(nearbyMerchant.x + nearbyMerchant.w / 2, nearbyMerchant.y - 24 + 3 * Math.sin(4 * gameTime));
      this.promptText.visible = true;
    } else {
      this.promptText.visible = false;
    }
  }

  findNearbyBench(player) {
    const exp = { x: player.x - 16, y: player.y - 10, w: player.w + 32, h: player.h + 16 };
    for (const b of this.data.benches) {
      if (rectOverlap(exp, b)) return b;
    }
    return null;
  }

  findNearbyMerchant(player) {
    if (player.sitting) return null;
    const exp = { x: player.x - 20, y: player.y - 10, w: player.w + 40, h: player.h + 16 };
    for (const m of this.data.merchants) {
      if (rectOverlap(exp, m)) return m;
    }
    return null;
  }

  findNearestSafeSpot(x, y) {
    let best = this.data.safeSpots[0];
    let bestD = Infinity;
    for (const sp of this.data.safeSpots) {
      const d = Math.hypot(sp.x - x, sp.y - y);
      if (d < bestD) {
        bestD = d;
        best = sp;
      }
    }
    return best;
  }
}
