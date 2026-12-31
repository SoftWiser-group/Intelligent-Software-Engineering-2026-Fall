(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Level {
    constructor() {
      this.worldW = SG.CONST.WORLD_W;
      this.worldH = SG.CONST.WORLD_H;
      this.bossGateLocked = false;
      this.activeBenchId = 'bench_start';

      this.rooms = [
        { id: 'R1', name: '绘境草甸 · 牧歌林径', x: 0, y: 860, w: 1350, h: 760, type: 'normal', discovered: true },
        { id: 'R2', name: '溪畔石堡', x: 1350, y: 860, w: 1400, h: 760, type: 'normal', discovered: false },
        { id: 'R3', name: '沉没巨石窟', x: 700, y: 1620, w: 2050, h: 940, type: 'cavern', discovered: false },
        { id: 'R4', name: '微风花坡', x: 300, y: 140, w: 1550, h: 720, type: 'sky', discovered: false },
        { id: 'R5', name: '古风车高塔', x: 1850, y: 140, w: 1800, h: 720, type: 'sky', discovered: false },
        { id: 'R6', name: '试炼结界Ⅰ · 石柱回廊', x: 2750, y: 860, w: 1000, h: 760, type: 'arena', discovered: false },
        { id: 'R7', name: '清泉拱桥', x: 3750, y: 860, w: 1200, h: 760, type: 'normal', discovered: false },
        { id: 'R8', name: '半木农舍庭院', x: 4950, y: 860, w: 1100, h: 760, type: 'normal', discovered: false },
        { id: 'R9', name: '试炼结界Ⅱ · 断崖遗迹', x: 3750, y: 1620, w: 1200, h: 940, type: 'arena', discovered: false },
        { id: 'R10', name: '晴空列柱台', x: 3650, y: 140, w: 1700, h: 720, type: 'sky', discovered: false },
        { id: 'R11', name: '日蚀古道', x: 4950, y: 1620, w: 1090, h: 940, type: 'cavern', discovered: false },
        { id: 'R12', name: '巨石祭坛 · 虚空掠夺者', x: 6040, y: 1600, w: 1420, h: 960, type: 'boss', discovered: false }
      ];

      this.benches = [
        { id: 'bench_start', name: '草甸木椅', x: 250, y: 1422, w: 74, h: 38, respawnX: 270, respawnY: 1405 },
        { id: 'bench_depths', name: '古窟木椅', x: 960, y: 2402, w: 74, h: 38, respawnX: 980, respawnY: 2385 },
        { id: 'bench_spire', name: '风车木椅', x: 2320, y: 662, w: 74, h: 38, respawnX: 2340, respawnY: 645 },
        { id: 'bench_falls', name: '清泉木椅', x: 3920, y: 1422, w: 74, h: 38, respawnX: 3940, respawnY: 1405 },
        { id: 'bench_sakura', name: '农舍木椅', x: 5220, y: 1422, w: 74, h: 38, respawnX: 5240, respawnY: 1405 },
        { id: 'bench_star', name: '列柱木椅', x: 4220, y: 662, w: 74, h: 38, respawnX: 4240, respawnY: 645 },
        { id: 'bench_boss', name: '祭坛前木椅', x: 5840, y: 2442, w: 74, h: 38, respawnX: 5860, respawnY: 2425 }
      ];

      this.solids = [
        { x: -720, y: -500, w: 740, h: 4000, kind: 'stone' },
        { x: 7420, y: -500, w: 900, h: 4000, kind: 'astral' },
        { x: -720, y: -460, w: 9000, h: 600, kind: 'stone' },
        { x: -720, y: 2560, w: 9000, h: 720, kind: 'stone' },

        { x: 0, y: 1460, w: 1350, h: 160, kind: 'moss' },
        { x: 0, y: 1620, w: 700, h: 940, kind: 'stone' },
        { x: 0, y: 820, w: 920, h: 56, kind: 'stone' },
        { x: 1140, y: 820, w: 940, h: 56, kind: 'stone' },
        { x: 540, y: 1340, w: 150, h: 120, kind: 'tower' },

        { x: 0, y: 140, w: 300, h: 680, kind: 'stone' },
        { x: 450, y: 680, w: 300, h: 44, kind: 'moss' },
        { x: 1220, y: 580, w: 260, h: 44, kind: 'moss' },
        { x: 1620, y: 470, w: 240, h: 44, kind: 'moss' },

        { x: 2280, y: 700, w: 480, h: 176, kind: 'moss' },
        { x: 2760, y: 820, w: 760, h: 56, kind: 'stone' },
        { x: 2880, y: 340, w: 68, h: 320, kind: 'tower' },
        { x: 3140, y: 240, w: 68, h: 370, kind: 'tower' },

        { x: 3750, y: 700, w: 720, h: 176, kind: 'moss' },
        { x: 4720, y: 820, w: 1320, h: 56, kind: 'stone' },
        { x: 5350, y: 140, w: 2070, h: 680, kind: 'astral' },

        { x: 1350, y: 1460, w: 280, h: 160, kind: 'moss' },
        { x: 1830, y: 1460, w: 650, h: 160, kind: 'moss' },
        { x: 2660, y: 1460, w: 110, h: 160, kind: 'stone' },
        { x: 1960, y: 1280, w: 68, h: 180, kind: 'tower' },

        { x: 700, y: 2440, w: 580, h: 120, kind: 'moss' },
        { x: 1480, y: 2360, w: 380, h: 200, kind: 'stone' },
        { x: 2080, y: 2420, w: 670, h: 140, kind: 'stone' },
        { x: 2750, y: 1620, w: 1000, h: 940, kind: 'stone' },

        { x: 2770, y: 1460, w: 980, h: 160, kind: 'stone' },
        { x: 2750, y: 876, w: 32, h: 384, kind: 'stone' },
        { x: 3720, y: 876, w: 32, h: 384, kind: 'stone' },

        { x: 3750, y: 1460, w: 460, h: 160, kind: 'moss' },
        { x: 4620, y: 1460, w: 330, h: 160, kind: 'moss' },

        { x: 4950, y: 1460, w: 580, h: 160, kind: 'moss' },
        { x: 5730, y: 1460, w: 320, h: 160, kind: 'moss' },
        { x: 6040, y: 820, w: 1380, h: 780, kind: 'astral' },

        { x: 3750, y: 2480, w: 1200, h: 80, kind: 'stone' },
        { x: 4918, y: 1620, w: 32, h: 660, kind: 'stone' },

        { x: 4950, y: 2480, w: 2470, h: 80, kind: 'astral' },
        { x: 6040, y: 1600, w: 34, h: 670, kind: 'astral' }
      ];

      this.bossGate = { x: 6040, y: 2270, w: 34, h: 210, kind: 'gate' };

      this.breakableWalls = [
        { id: 'brk_shortcut_r8', x: 5530, y: 1580, w: 200, h: 36, hp: 3, maxHp: 3, broken: false, label: '裂纹巨石墙 (通往祭坛前厅)' },
        { id: 'brk_cavern_r3', x: 1860, y: 2260, w: 34, h: 160, hp: 3, maxHp: 3, broken: false, label: '古堡砖石屏障' }
      ];

      this.movingPlatforms = [
        { id: 'mv_r4', baseX: 840, baseY: 560, w: 150, h: 20, ampX: 160, ampY: 0, speed: 1.35, phase: 0, x: 840, y: 560, dx: 0, dy: 0 },
        { id: 'mv_r7', baseX: 4320, baseY: 1360, w: 140, h: 20, ampX: 110, ampY: 40, speed: 1.5, phase: 1.1, x: 4320, y: 1360, dx: 0, dy: 0 },
        { id: 'mv_r10', baseX: 4720, baseY: 540, w: 150, h: 20, ampX: 140, ampY: 0, speed: 1.25, phase: 2.2, x: 4720, y: 540, dx: 0, dy: 0 }
      ];

      this.springs = [
        { x: 2520, y: 2386, w: 68, h: 34, cooldown: 0 },
        { x: 2790, y: 666, w: 68, h: 34, cooldown: 0 },
        { x: 4510, y: 1426, w: 68, h: 34, cooldown: 0 },
        { x: 5340, y: 2446, w: 68, h: 34, cooldown: 0 }
      ];

      this.arenas = [
        {
          id: 'arena_1',
          name: '试炼结界Ⅰ · 石柱回廊',
          triggerRect: { x: 2860, y: 940, w: 780, h: 510 },
          gates: [
            { x: 2750, y: 1260, w: 32, h: 200, kind: 'arenaGate' },
            { x: 3720, y: 1260, w: 32, h: 200, kind: 'arenaGate' }
          ],
          waves: [
            [
              { type: 'walker', x: 2940, y: 1400, minX: 2800, maxX: 3690 },
              { type: 'walker', x: 3500, y: 1400, minX: 2800, maxX: 3690 },
              { type: 'swooper', x: 3250, y: 1090 }
            ],
            [
              { type: 'spitter', x: 2890, y: 1400, minX: 2800, maxX: 3690 },
              { type: 'spitter', x: 3540, y: 1400, minX: 2800, maxX: 3690 },
              { type: 'swooper', x: 3080, y: 1060 },
              { type: 'swooper', x: 3400, y: 1060 }
            ],
            [
              { type: 'walker', x: 3250, y: 1400, minX: 2800, maxX: 3690 },
              { type: 'shooter', x: 2980, y: 1100 },
              { type: 'shooter', x: 3500, y: 1100 }
            ]
          ],
          active: false, cleared: false, currentWave: 0
        },
        {
          id: 'arena_2',
          name: '试炼结界Ⅱ · 断崖遗迹',
          triggerRect: { x: 3860, y: 1750, w: 960, h: 720 },
          gates: [
            { x: 4210, y: 1620, w: 410, h: 28, kind: 'arenaGate' },
            { x: 4918, y: 2280, w: 32, h: 200, kind: 'arenaGate' }
          ],
          waves: [
            [
              { type: 'walker', x: 3960, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'spitter', x: 4720, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'swooper', x: 4340, y: 2020 }
            ],
            [
              { type: 'walker', x: 3920, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'walker', x: 4740, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'shooter', x: 4120, y: 2040 },
              { type: 'shooter', x: 4580, y: 2040 }
            ],
            [
              { type: 'spitter', x: 3920, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'walker', x: 4360, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'swooper', x: 4120, y: 1960 },
              { type: 'shooter', x: 4620, y: 2000 }
            ]
          ],
          active: false, cleared: false, currentWave: 0
        }
      ];

      this.oneWays = [
        { x: 760, y: 1300, w: 160, h: 16 },
        { x: 940, y: 1140, w: 170, h: 16 },
        { x: 940, y: 980, w: 170, h: 16 },
        { x: 940, y: 810, w: 170, h: 16 },
        { x: 1640, y: 1660, w: 170, h: 16 },
        { x: 1640, y: 1860, w: 170, h: 16 },
        { x: 1640, y: 2060, w: 170, h: 16 },
        { x: 2090, y: 1300, w: 170, h: 16 },
        { x: 2090, y: 1120, w: 170, h: 16 },
        { x: 2090, y: 940, w: 170, h: 16 },
        { x: 2090, y: 760, w: 170, h: 16 },
        { x: 1310, y: 2300, w: 140, h: 16 },
        { x: 1900, y: 2260, w: 150, h: 16 },
        { x: 2490, y: 2180, w: 160, h: 16 },
        { x: 2490, y: 1960, w: 160, h: 16 },
        { x: 2490, y: 1740, w: 160, h: 16 },
        { x: 2960, y: 540, w: 160, h: 16 },
        { x: 2960, y: 380, w: 160, h: 16 },
        { x: 3300, y: 580, w: 180, h: 16 },
        { x: 3530, y: 1020, w: 180, h: 16 },
        { x: 3530, y: 1220, w: 180, h: 16 },
        { x: 4500, y: 1180, w: 180, h: 16 },
        { x: 4500, y: 960, w: 180, h: 16 },
        { x: 4500, y: 740, w: 180, h: 16 },
        { x: 2960, y: 1290, w: 160, h: 16 },
        { x: 3380, y: 1290, w: 160, h: 16 },
        { x: 4320, y: 1820, w: 180, h: 16 },
        { x: 4320, y: 2040, w: 180, h: 16 },
        { x: 4320, y: 2260, w: 180, h: 16 },
        { x: 3940, y: 2290, w: 160, h: 16 },
        { x: 4620, y: 2290, w: 160, h: 16 },
        { x: 5540, y: 2240, w: 180, h: 16 },
        { x: 5540, y: 2000, w: 180, h: 16 },
        { x: 5540, y: 1760, w: 180, h: 16 },
        { x: 6260, y: 2300, w: 160, h: 16 },
        { x: 7080, y: 2300, w: 160, h: 16 }
      ];

      this.hazards = [
        { x: 1280, y: 2530, w: 200, h: 30 },
        { x: 1860, y: 2530, w: 220, h: 30 }
      ];

      this.safeSpots = [
        { x: 270, y: 1405 }, { x: 980, y: 2385 }, { x: 1620, y: 2300 },
        { x: 2180, y: 2360 }, { x: 2340, y: 645 }, { x: 3940, y: 1405 },
        { x: 5240, y: 1405 }, { x: 5860, y: 2425 }
      ];

      this.props = [
        { kind: 'monolith', x: 820, y: 2440, scale: 1.05 },
        { kind: 'monolith', x: 1560, y: 2360, scale: 0.95 },
        { kind: 'monolith', x: 2260, y: 2420, scale: 1.15 },
        { kind: 'monolith', x: 5120, y: 2480, scale: 1.05 },
        { kind: 'monolith', x: 6180, y: 2480, scale: 1.2 },
        { kind: 'monolith', x: 7280, y: 2480, scale: 1.2 },
        { kind: 'lantern', x: 360, y: 1460 },
        { kind: 'lantern', x: 1440, y: 1460 },
        { kind: 'lantern', x: 2440, y: 700 },
        { kind: 'lantern', x: 3840, y: 1460 },
        { kind: 'lantern', x: 5340, y: 1460 },
        { kind: 'lantern', x: 5750, y: 2480 },
        { kind: 'lantern', x: 6500, y: 2480 },
        { kind: 'lantern', x: 6980, y: 2480 }
      ];

      // Landmark rotating windmills in the painted meadow & high tower rooms
      this.windmills = [
        { x: 980, y: 1460, h: 240, scale: 0.95 },
        { x: 2560, y: 700, h: 260, scale: 1.05 },
        { x: 5160, y: 1460, h: 250, scale: 0.98 }
      ];

      // Painted supply crates / barrels dressing the meadow and cottage yard
      this.crates = [
        { x: 565, y: 1460, s: 0.42 }, { x: 1520, y: 1460, s: 0.38 }, { x: 2380, y: 1460, s: 0.4 },
        { x: 4060, y: 1460, s: 0.38 }, { x: 5640, y: 1460, s: 0.44 }, { x: 2400, y: 700, s: 0.36 }
      ];

      this.merchants = [
        {
          id: 'merchant_meadow',
          name: '老梅林',
          title: '绘境草甸行商 · 老梅林',
          greeting: '「旅途漫漫，来挑几件趁手的草甸秘宝吧！买下道具后记得去木椅坐下按 E/B 装备哦。」',
          x: 425, y: 1368, w: 92, h: 92,
          spriteKey: 'prop_merchant_1',
          stock: ['magnet_stone', 'lucky_dice', 'damage_scroll', 'hp_upgrade', 'mana_upgrade']
        },
        {
          id: 'merchant_sanctum',
          name: '星语婆婆',
          title: '日蚀古道奇货商 · 星语婆婆',
          greeting: '「前方即是虚空掠夺者的祭坛……先用金币强化生命、法力与秘宝再迎战吧。」',
          x: 5600, y: 2388, w: 92, h: 92,
          spriteKey: 'prop_merchant_2',
          stock: ['lucky_dice', 'damage_scroll', 'magnet_stone', 'hp_upgrade', 'mana_upgrade']
        }
      ];

      this.waterfalls = [
        { x: 1660, y: 1460, w: 92, h: 980 },
        { x: 4290, y: 1460, w: 120, h: 1020 }
      ];

      this.tablets = [
        { x: 325, y: 1385, line1: '←→ 移动 · Tab 魔导书地图', line2: '木椅按 ↑ 休息(E 装备) · 商人按 ↑ 交易' },
        { x: 760, y: 1385, line1: 'Z 跳/二段跳/长按御风 · 杀怪掉金币', line2: 'X 裂空法杖斩 · Shift 冲刺 · C 回3血' },
        { x: 1850, y: 1385, line1: '↑ 古风车高塔   ↓ 沉没巨石窟', line2: '→ 试炼结界Ⅰ (3波连战)' }
      ];

      this.enemySpawns = [
        { type: 'walker', x: 720, y: 1405, minX: 695, maxX: 1250 },
        { type: 'walker', x: 2120, y: 1405, minX: 2040, maxX: 2440 },
        { type: 'swooper', x: 1680, y: 1120 },
        { type: 'spitter', x: 1650, y: 2300, minX: 1500, maxX: 1820 },
        { type: 'walker', x: 2240, y: 2360, minX: 2100, maxX: 2480 },
        { type: 'shooter', x: 1420, y: 2080 },
        { type: 'swooper', x: 1040, y: 380 },
        { type: 'spitter', x: 1320, y: 520, minX: 1230, maxX: 1450 },
        { type: 'shooter', x: 2740, y: 420 },
        { type: 'swooper', x: 3280, y: 360 },
        { type: 'walker', x: 4040, y: 1405, minX: 3820, maxX: 4190 },
        { type: 'shooter', x: 4380, y: 1080 },
        { type: 'walker', x: 5360, y: 1405, minX: 5000, maxX: 5510 },
        { type: 'swooper', x: 4860, y: 420 },
        { type: 'shooter', x: 5220, y: 2180 }
      ];

      this.bgContainer = new PIXI.Container();
      this.worldContainer = new PIXI.Container();
      this.windmillContainer = new PIXI.Container();
      this.arenaArchContainer = new PIXI.Container();
      this.propContainer = new PIXI.Container();
      this.grassContainer = new PIXI.Container();
      this.glowLayer = new PIXI.Container();
      this.dynamicGfx = new PIXI.Graphics();
      this.godRaysGfx = new PIXI.Graphics();
      this.movingSprites = [];
      this.springSprites = [];
      this.benchSprites = [];
      this.windmillSails = [];
      this.grassStrips = [];
      this.lightHalos = [];
      this.arenaDecorRefs = [];
      this.playerGlow = null;
      this.benchPrompt = null;
      this.merchantPrompt = null;

      this.bgMeadowTiling = null;
      this.bgSkyTiling = null;
      this.bgRuinsTiling = null;
      this.bgArena1Tiling = null;
      this.bgArena2Tiling = null;
      this.bgBossTiling = null;
      this.phase3Overlay = null;
      this._arena1Blend = 0;
      this._arena2Blend = 0;
    }

    resetDynamicState() {
      this.bossGateLocked = false;
      this.activeBenchId = 'bench_start';
      for (const a of this.arenas) { a.active = false; a.cleared = false; a.currentWave = 0; }
      for (const r of this.rooms) { r.discovered = r.id === 'R1'; }
      for (const bw of this.breakableWalls) { bw.broken = false; bw.hp = bw.maxHp; }
    }

    buildPixi(assets) {
      const W = SG.CONST.VIEW_W, H = SG.CONST.VIEW_H;
      const makeBg = (tex) => {
        const ts = new PIXI.TilingSprite(tex || PIXI.Texture.EMPTY, W, H);
        ts._slackX = 0; ts._slackY = 0;
        if (tex && tex.width > 1) {
          // over-cover the view by 22% so parallax can pan inside the painting without ever wrapping a seam
          const s = Math.max(W / tex.width, H / tex.height) * 1.22;
          ts.tileScale.set(s, s);
          ts._slackX = tex.width * s - W;
          ts._slackY = tex.height * s - H;
        }
        return ts;
      };

      this.bgMeadowTiling = makeBg(assets.textures.bg_meadow);
      this.bgSkyTiling = makeBg(assets.textures.bg_sky_colonnade);
      this.bgRuinsTiling = makeBg(assets.textures.bg_ruins);
      this.bgArena1Tiling = makeBg(assets.textures.bg_arena_1);
      this.bgArena2Tiling = makeBg(assets.textures.bg_arena_2);
      this.bgBossTiling = makeBg(assets.textures.bg_boss);
      this.bgSkyTiling.alpha = 0;
      this.bgRuinsTiling.alpha = 0;
      this.bgArena1Tiling.alpha = 0;
      this.bgArena2Tiling.alpha = 0;
      this.bgBossTiling.alpha = 0;

      this.bgContainer.addChild(this.bgMeadowTiling);
      this.bgContainer.addChild(this.bgSkyTiling);
      this.bgContainer.addChild(this.bgRuinsTiling);
      this.bgContainer.addChild(this.bgArena1Tiling);
      this.bgContainer.addChild(this.bgArena2Tiling);
      this.bgContainer.addChild(this.bgBossTiling);

      // Warm golden-hour diagonal sunbeams
      if (PIXI.BLEND_MODES) this.godRaysGfx.blendMode = PIXI.BLEND_MODES.ADD;
      this.bgContainer.addChild(this.godRaysGfx);

      this.phase3Overlay = new PIXI.Graphics();
      this.bgContainer.addChild(this.phase3Overlay);

      // Painted timber windmills behind platforms
      this.worldContainer.addChild(this.windmillContainer);
      const sailsTex = assets.textures.prop_windmill_sails;
      for (const wm of this.windmills) {
        const wg = new PIXI.Graphics();
        const s = wm.scale, top = wm.y - wm.h * s;
        // Fieldstone base
        wg.beginFill(0x8a8f96); wg.lineStyle(2, 0x4a4f58, 0.9);
        wg.drawRoundedRect(wm.x - 48 * s, wm.y - 46 * s, 96 * s, 46 * s, 6);
        wg.endFill(); wg.lineStyle(1.2, 0x5f646c, 0.7);
        for (let k = 0; k < 3; k++) { const yy = wm.y - 46 * s + k * 15 * s; wg.moveTo(wm.x - 48 * s, yy); wg.lineTo(wm.x + 48 * s, yy); }
        // Weathered timber tower with plank seams + sunlit left edge
        wg.lineStyle(2, 0x2b221e, 0.95);
        wg.beginFill(0x5a4a40);
        wg.moveTo(wm.x - 40 * s, wm.y - 44 * s); wg.lineTo(wm.x - 24 * s, top);
        wg.lineTo(wm.x + 24 * s, top); wg.lineTo(wm.x + 40 * s, wm.y - 44 * s); wg.closePath(); wg.endFill();
        wg.lineStyle(0); wg.beginFill(0x7c6656, 0.9);
        wg.moveTo(wm.x - 40 * s, wm.y - 44 * s); wg.lineTo(wm.x - 24 * s, top); wg.lineTo(wm.x - 12 * s, top); wg.lineTo(wm.x - 22 * s, wm.y - 44 * s); wg.closePath(); wg.endFill();
        wg.lineStyle(1, 0x2f2520, 0.55);
        for (let k = 1; k < 9; k++) {
          const t = k / 9, yy = top + (wm.y - 44 * s - top) * t, hw = 24 * s + 16 * s * t;
          wg.moveTo(wm.x - hw, yy); wg.lineTo(wm.x + hw, yy);
        }
        // Pitched shingle cap
        wg.lineStyle(2, 0x3a2620, 1); wg.beginFill(0x8a4a3a);
        wg.moveTo(wm.x - 34 * s, top + 2); wg.lineTo(wm.x, top - 46 * s); wg.lineTo(wm.x + 34 * s, top + 2); wg.closePath(); wg.endFill();
        // Door + glowing window
        wg.lineStyle(2, 0x2e211b, 1); wg.beginFill(0x3a2a22);
        wg.drawRoundedRect(wm.x - 10 * s, wm.y - 74 * s, 20 * s, 30 * s, 8 * s); wg.endFill();
        wg.beginFill(0xffd87a); wg.drawRect(wm.x - 8 * s, top + 60 * s, 16 * s, 20 * s); wg.endFill();
        wg.lineStyle(0);
        this.windmillContainer.addChild(wg);

        if (sailsTex && sailsTex.width > 1) {
          const sp = new PIXI.Sprite(sailsTex);
          sp.anchor.set(0.5, 0.5);
          sp.position.set(wm.x, top + 18 * s);
          sp.width = 230 * s; sp.height = 230 * s;
          this.windmillContainer.addChild(sp);
          this.windmillSails.push({ sprite: sp, speed: 0.48 + (wm.x % 3) * 0.1 });
        }
      }

      const cratesTex = assets.textures.prop_crates;
      if (cratesTex && cratesTex.width > 1) {
        for (const c of this.crates) {
          const sp = new PIXI.Sprite(cratesTex);
          sp.anchor.set(0.5, 1); sp.position.set(c.x, c.y + 3);
          sp.width = cratesTex.width * c.s; sp.height = cratesTex.height * c.s;
          this.windmillContainer.addChild(sp);
        }
      }

      this.worldContainer.addChild(this.arenaArchContainer);
      this._buildArenaArchitecture(assets);
      this.worldContainer.addChild(this.propContainer);

      const ashlarTex = assets.textures.tile_ashlar || PIXI.Texture.EMPTY;
      const cottageTex = assets.textures.tile_cottage || ashlarTex;
      const monolithTex = assets.textures.tile_monolith || ashlarTex;
      const grassTex = assets.textures.prop_grass_strip || PIXI.Texture.EMPTY;

      for (const s of this.solids) {
        const chosenTex = s.kind === 'tower' ? cottageTex : s.kind === 'astral' ? monolithTex : ashlarTex;
        if (chosenTex && chosenTex.width > 1) {
          const ts = new PIXI.TilingSprite(chosenTex, s.w, s.h);
          ts.position.set(s.x, s.y);
          ts.tileScale.set(0.22, 0.22);
          ts.tint = s.kind === 'astral' ? 0xd2c8ee : s.kind === 'moss' ? 0xeef5e8 : s.kind === 'tower' ? 0xf5ebe4 : 0xf4f6f9;
          this.worldContainer.addChild(ts);
        } else {
          const rect = new PIXI.Graphics();
          rect.beginFill(SG.CONST.COLORS.STONE_FILL); rect.drawRect(s.x, s.y, s.w, s.h); rect.endFill();
          this.worldContainer.addChild(rect);
        }

        const edge = new PIXI.Graphics();
        if (s.kind === 'moss') {
          // Sunlit Small Magic emerald-and-chartreuse meadow turf cap
          edge.beginFill(0x286b2a); edge.drawRect(s.x, s.y + 4, s.w, 8); edge.endFill();
          edge.beginFill(0x52b832); edge.drawRect(s.x, s.y, s.w, 7); edge.endFill();
          edge.beginFill(0x8fe032); edge.drawRect(s.x, s.y, s.w, 3); edge.endFill();
          if (grassTex && grassTex.width > 1 && s.w <= 1600) {
            const gs = new PIXI.TilingSprite(grassTex, s.w, 40);
            gs.position.set(s.x, s.y - 34);
            gs.tileScale.set(0.32, 0.32);
            gs.tilePosition.x = -s.x * 0.7;
            this.grassContainer.addChild(gs);
            this.grassStrips.push({ sprite: gs, baseY: s.y - 34, phase: s.x * 0.01 });
          }
        } else if (s.kind === 'tower') {
          edge.beginFill(0x3d2a20); edge.drawRect(s.x, s.y, s.w, 7); edge.endFill();
          edge.beginFill(0xc9a449); edge.drawRect(s.x, s.y, s.w, 2); edge.endFill();
        } else {
          const topColor = s.kind === 'astral' ? 0xf1d9a4 : 0xd4d8df;
          edge.beginFill(topColor); edge.drawRect(s.x, s.y, s.w, 6); edge.endFill();
        }
        edge.lineStyle(2, 0x3b4454, 0.55);
        edge.drawRect(s.x + 1, s.y + 1, s.w - 2, s.h - 2);
        this.worldContainer.addChild(edge);
      }

      // Rustic walnut timber beam one-way platforms with brass bolts & ivy
      for (const p of this.oneWays) {
        const g = new PIXI.Graphics();
        g.beginFill(0x593d2c); g.lineStyle(2, 0x2c1d14, 0.95);
        g.drawRoundedRect(p.x, p.y, p.w, p.h, 4); g.endFill();
        g.beginFill(0x7c5840); g.drawRect(p.x + 3, p.y + 2, p.w - 6, 4); g.endFill();
        g.beginFill(0xc9a449);
        g.drawCircle(p.x + 10, p.y + p.h / 2, 2.5);
        g.drawCircle(p.x + p.w - 10, p.y + p.h / 2, 2.5);
        g.endFill();
        g.lineStyle(2, 0x4ba836, 0.78);
        g.moveTo(p.x + 20, p.y + p.h); g.lineTo(p.x + 16, p.y + p.h + 18);
        g.moveTo(p.x + p.w - 22, p.y + p.h); g.lineTo(p.x + p.w - 18, p.y + p.h + 16);
        this.worldContainer.addChild(g);
      }

      const glowTex = assets.textures.vfx_glow;
      for (const pr of this.props) {
        if (pr.kind === 'monolith' && assets.textures.prop_monolith) {
          const sp = new PIXI.Sprite(assets.textures.prop_monolith);
          sp.anchor.set(0.5, 1); sp.position.set(pr.x, pr.y + 4);
          const mh = 118 * (pr.scale || 1);
          sp.height = mh; sp.width = mh * (assets.textures.prop_monolith.width / Math.max(1, assets.textures.prop_monolith.height));
          this.propContainer.addChild(sp);
          if (glowTex && glowTex.width > 1) {
            const gl = new PIXI.Sprite(glowTex);
            gl.anchor.set(0.5, 0.5); gl.position.set(pr.x, pr.y - 42);
            gl.width = 165; gl.height = 165; gl.tint = 0x52c8ff; gl.alpha = 0.34;
            if (PIXI.BLEND_MODES) gl.blendMode = PIXI.BLEND_MODES.ADD;
            this.glowLayer.addChild(gl);
            this.lightHalos.push({ sprite: gl, baseAlpha: 0.34, phase: pr.x });
          }
        } else if (pr.kind === 'lantern' && assets.textures.prop_lantern) {
          const sp = new PIXI.Sprite(assets.textures.prop_lantern);
          sp.anchor.set(0.5, 1); sp.position.set(pr.x, pr.y + 2);
          sp.height = 124; sp.width = 124 * (assets.textures.prop_lantern.width / Math.max(1, assets.textures.prop_lantern.height));
          this.propContainer.addChild(sp);
          if (glowTex && glowTex.width > 1) {
            const gl = new PIXI.Sprite(glowTex);
            gl.anchor.set(0.5, 0.5); gl.position.set(pr.x + 20, pr.y - 70);
            gl.width = 195; gl.height = 195; gl.tint = 0xffe084; gl.alpha = 0.45;
            if (PIXI.BLEND_MODES) gl.blendMode = PIXI.BLEND_MODES.ADD;
            this.glowLayer.addChild(gl);
            this.lightHalos.push({ sprite: gl, baseAlpha: 0.45, phase: pr.x * 0.1 });
          }
        }
      }

      if (glowTex && glowTex.width > 1) {
        this.playerGlow = new PIXI.Sprite(glowTex);
        this.playerGlow.anchor.set(0.5, 0.5);
        this.playerGlow.width = 210; this.playerGlow.height = 210;
        this.playerGlow.tint = 0xfff0be; this.playerGlow.alpha = 0.22;
        if (PIXI.BLEND_MODES) this.playerGlow.blendMode = PIXI.BLEND_MODES.ADD;
        this.glowLayer.addChild(this.playerGlow);
      }

      for (const s of this.springs) {
        const tex = assets.textures.prop_spring || PIXI.Texture.EMPTY;
        const sp = new PIXI.Sprite(tex);
        sp.anchor.set(0.5, 1);
        sp.width = s.w * 1.35; sp.height = sp.width * (tex.height / Math.max(1, tex.width));
        sp.position.set(s.x + s.w / 2, s.y + s.h + 4);
        this.worldContainer.addChild(sp);
        this.springSprites.push({ data: s, sprite: sp, baseH: sp.height });
      }

      const benchTex = assets.textures.prop_bench;
      if (benchTex && benchTex.width > 1) {
        for (const b of this.benches) {
          const sp = new PIXI.Sprite(benchTex);
          sp.anchor.set(0.5, 1);
          sp.width = b.w * 1.3; sp.height = sp.width * (benchTex.height / benchTex.width);
          sp.position.set(b.x + b.w / 2, b.y + b.h + 2);
          this.propContainer.addChild(sp);
          this.benchSprites.push(sp);
        }
      }

      for (const m of this.merchants) {
        const mTex = assets.textures[m.spriteKey];
        if (mTex && mTex.width > 1) {
          const sp = new PIXI.Sprite(mTex);
          sp.anchor.set(0.5, 1);
          sp.height = 112;
          sp.width = 112 * (mTex.width / Math.max(1, mTex.height));
          sp.position.set(m.x + m.w / 2, m.y + m.h + 2);
          this.propContainer.addChild(sp);
        }
        if (glowTex && glowTex.width > 1) {
          const gl = new PIXI.Sprite(glowTex);
          gl.anchor.set(0.5, 0.5);
          gl.position.set(m.x + m.w / 2, m.y + m.h - 48);
          gl.width = 195; gl.height = 195;
          gl.tint = 0xffe084; gl.alpha = 0.36;
          if (PIXI.BLEND_MODES) gl.blendMode = PIXI.BLEND_MODES.ADD;
          this.glowLayer.addChild(gl);
          this.lightHalos.push({ sprite: gl, baseAlpha: 0.36, phase: m.x * 0.05 });
        }
      }

      for (const m of this.movingPlatforms) {
        const g = new PIXI.Graphics();
        g.beginFill(0x7c828c); g.lineStyle(2.5, 0xf1d9a4, 1);
        g.drawRoundedRect(0, 0, m.w, m.h, 5); g.endFill();
        g.beginFill(0x52c8ff); g.drawRect(14, m.h - 5, m.w - 28, 3); g.endFill();
        g.position.set(m.x, m.y);
        this.worldContainer.addChild(g);
        this.movingSprites.push({ data: m, gfx: g });
      }

      // Small Magic aged-parchment & walnut signpost tablets
      for (const t of this.tablets) {
        const tg = new PIXI.Graphics();
        tg.beginFill(0x3d2a20); tg.drawRect(t.x + 92, t.y + 44, 10, 32); tg.endFill();
        tg.beginFill(0xeadbb9, 0.96); tg.lineStyle(2.5, 0x4e3728, 1);
        tg.drawRoundedRect(t.x - 10, t.y - 6, 224, 56, 7); tg.endFill();
        tg.lineStyle(1, 0xb89658, 0.7);
        tg.drawRoundedRect(t.x - 6, t.y - 2, 216, 48, 5); tg.lineStyle(0);
        this.worldContainer.addChild(tg);
        if (PIXI.Text) {
          const serifFont = '"Palatino Linotype", "Book Antiqua", Georgia, "Noto Serif SC", "Microsoft YaHei", serif';
          const txt1 = new PIXI.Text(t.line1, { fontFamily: serifFont, fontSize: 12, fontWeight: 'bold', fill: 0x35261a });
          txt1.position.set(t.x, t.y + 4); this.worldContainer.addChild(txt1);
          const txt2 = new PIXI.Text(t.line2, { fontFamily: serifFont, fontSize: 11, fill: 0x5c422c });
          txt2.position.set(t.x, t.y + 24); this.worldContainer.addChild(txt2);
        }
      }

      this.worldContainer.addChild(this.grassContainer);
      this.worldContainer.addChild(this.dynamicGfx);
      this.worldContainer.addChild(this.glowLayer);

      if (PIXI.Text) {
        this.benchPrompt = new PIXI.Text('[↑] 坐下小憩', {
          fontFamily: '"Palatino Linotype", "Book Antiqua", Georgia, "Microsoft YaHei", serif',
          fontSize: 13, fontWeight: 'bold', fill: 0xf6ead0, stroke: 0x110c22, strokeThickness: 4
        });
        this.benchPrompt.anchor.set(0.5, 1); this.benchPrompt.visible = false;
        this.worldContainer.addChild(this.benchPrompt);

        this.merchantPrompt = new PIXI.Text('[↑] 交易', {
          fontFamily: '"Palatino Linotype", "Book Antiqua", Georgia, "Microsoft YaHei", serif',
          fontSize: 13, fontWeight: 'bold', fill: 0xffe49c, stroke: 0x110c22, strokeThickness: 4
        });
        this.merchantPrompt.anchor.set(0.5, 1); this.merchantPrompt.visible = false;
        this.worldContainer.addChild(this.merchantPrompt);
      }
    }

    _buildArenaArchitecture(assets) {
      const arch = new PIXI.Graphics();
      const glowTex = assets && assets.textures ? assets.textures.vfx_glow : null;
      const runeTex = assets && assets.textures ? assets.textures.vfx_rune_circle : null;
      const lanternTex = assets && assets.textures ? assets.textures.prop_lantern : null;
      const monolithTex = assets && assets.textures ? assets.textures.prop_monolith : null;

      const drawArchGateway = (gx, gy, gw, gh, fill = 0x7b838f, dark = 0x4b525e, hi = 0xd4d8df) => {
        arch.beginFill(dark, 0.72);
        arch.drawRoundedRect(gx - 6, gy - 12, gw + 12, gh + 12, 6);
        arch.endFill();
        arch.beginFill(fill, 0.88);
        arch.lineStyle(2, dark, 0.9);
        arch.drawRoundedRect(gx, gy - 8, gw, gh + 8, 5);
        arch.endFill();
        // Top voussoir lintel + keystone + moss tufts
        arch.beginFill(hi, 0.85);
        arch.drawRoundedRect(gx - 8, gy - 16, gw + 16, 16, 4);
        arch.endFill();
        arch.beginFill(0x52b832, 0.85);
        arch.drawRoundedRect(gx - 4, gy - 18, gw * 0.45, 5, 2);
        arch.drawRoundedRect(gx + gw * 0.6, gy - 18, gw * 0.35, 5, 2);
        arch.endFill();
        arch.lineStyle(0);
      };

      const drawIvyCluster = (ix, iy, len, seed) => {
        arch.lineStyle(2.2, 0x3b8c2a, 0.85);
        arch.moveTo(ix, iy);
        arch.lineTo(ix + Math.sin(seed) * 6, iy + len * 0.55);
        arch.lineTo(ix - Math.cos(seed) * 5, iy + len);
        arch.lineStyle(0);
        arch.beginFill(0x52b832, 0.88);
        arch.drawEllipse(ix + Math.sin(seed) * 4, iy + len * 0.45, 5, 3);
        arch.drawEllipse(ix - Math.cos(seed) * 3, iy + len * 0.82, 4, 2.5);
        arch.endFill();
      };

      // --- R6 (arena_1): Sunlit Stone Colonnade Framing ---
      // Ceiling frieze beam + vaulted rib brackets (y = 876..918, x = 2782..3720)
      arch.beginFill(0x7c838e, 0.82);
      arch.lineStyle(2, 0x4a515d, 0.85);
      arch.drawRect(2782, 876, 938, 22);
      arch.endFill();
      arch.beginFill(0xcdd2da, 0.72);
      arch.drawRect(2782, 876, 938, 5);
      arch.endFill();
      for (let rx = 2890; rx <= 3630; rx += 180) {
        arch.beginFill(0x6c737f, 0.78);
        arch.lineStyle(1.5, 0x454c57, 0.8);
        arch.drawRoundedRect(rx - 18, 894, 36, 20, 4);
        arch.endFill();
        arch.beginFill(0x52b832, 0.8);
        arch.drawEllipse(rx, 897, 14, 4);
        arch.endFill();
        drawIvyCluster(rx - 8, 902, 34 + (rx % 17), rx * 0.13);
      }
      arch.lineStyle(0);

      // Left & Right doorway gateways bridging R2 <-> R6 <-> R7 seamlessly
      drawArchGateway(2746, 1246, 40, 214);
      drawArchGateway(3716, 1246, 40, 214);

      // Soft background colonnade pilasters anchoring the sanctuary lanterns
      for (const px of [2895, 3605]) {
        arch.beginFill(0x88909c, 0.42);
        arch.drawRect(px - 14, 898, 28, 562);
        arch.endFill();
        arch.beginFill(0xd4d8df, 0.35);
        arch.drawRect(px - 14, 898, 7, 562);
        arch.endFill();
      }

      // --- R9 (arena_2): Sunken Cliffside Amphitheater Framing ---
      // Left cliffside buttress molding + chasm skylight lintels flanking the waterfall
      arch.beginFill(0x656c78, 0.82);
      arch.lineStyle(2, 0x3b424d, 0.85);
      arch.drawRect(3750, 1620, 26, 860);
      arch.endFill();
      arch.beginFill(0x9ca3af, 0.5);
      arch.drawRect(3770, 1620, 6, 860);
      arch.endFill();
      for (let by = 1720; by <= 2340; by += 180) {
        arch.beginFill(0x52b832, 0.78);
        arch.drawEllipse(3772, by, 10, 5);
        arch.endFill();
        drawIvyCluster(3776, by + 4, 38, by * 0.07);
      }

      // Skylight chasm stone cornices flanking R7 waterfall entrance (4210..4620)
      arch.beginFill(0x6d7480, 0.85);
      arch.lineStyle(2, 0x3e4550, 0.85);
      arch.drawRect(3750, 1620, 462, 22);
      arch.drawRect(4618, 1620, 332, 22);
      arch.endFill();
      for (const vx of [3880, 4060, 4190, 4645, 4800]) {
        drawIvyCluster(vx, 1640, 42 + (vx % 23), vx * 0.11);
      }
      drawArchGateway(4914, 2266, 40, 214, 0x6c7382, 0x3d4350, 0xbec5d4);

      this.arenaArchContainer.addChild(arch);

      const addArenaSetup = (arenaId, cx, floorY, diam, pillars, isCliff) => {
        const halos = [];
        for (const p of pillars) {
          if (p.kind === 'lantern' && lanternTex && lanternTex.width > 1) {
            const sp = new PIXI.Sprite(lanternTex);
            sp.anchor.set(0.5, 1);
            sp.position.set(p.x, floorY + 2);
            sp.height = 122;
            sp.width = 122 * (lanternTex.width / Math.max(1, lanternTex.height));
            this.arenaArchContainer.addChild(sp);
          } else if (p.kind === 'monolith' && monolithTex && monolithTex.width > 1) {
            const sp = new PIXI.Sprite(monolithTex);
            sp.anchor.set(0.5, 1);
            sp.position.set(p.x, floorY + 4);
            sp.height = 138;
            sp.width = 138 * (monolithTex.width / Math.max(1, monolithTex.height));
            this.arenaArchContainer.addChild(sp);
          }
          if (glowTex) {
            const gl = new PIXI.Sprite(glowTex);
            gl.anchor.set(0.5, 0.5);
            gl.position.set(p.x + (p.kind === 'lantern' ? 16 : 0), floorY - 68);
            gl.width = p.haloSize || 205;
            gl.height = p.haloSize || 205;
            gl.tint = isCliff ? 0x52c8ff : 0xffe084;
            gl.alpha = 0.34;
            if (PIXI.BLEND_MODES) gl.blendMode = PIXI.BLEND_MODES.ADD;
            this.glowLayer.addChild(gl);
            halos.push({ sprite: gl, baseSize: gl.width, phase: p.x * 0.03, cliff: isCliff });
          }
        }

        const runeWrap = new PIXI.Container();
        runeWrap.position.set(cx, floorY - 4);
        runeWrap.scale.set(1, 0.24);
        this.arenaArchContainer.addChild(runeWrap);

        let runeSprite = null;
        if (runeTex && runeTex.width > 1) {
          runeSprite = new PIXI.Sprite(runeTex);
          runeSprite.width = diam;
          runeSprite.height = diam;
        } else {
          runeSprite = new PIXI.Sprite(PIXI.Texture.EMPTY);
          runeSprite.width = diam;
          runeSprite.height = diam;
        }
        runeSprite.anchor.set(0.5, 0.5);
        runeSprite.alpha = 0.24;
        runeSprite.tint = isCliff ? 0x76d6ff : 0x9be8ff;
        if (PIXI.BLEND_MODES) runeSprite.blendMode = PIXI.BLEND_MODES.ADD;
        runeWrap.addChild(runeSprite);

        let floorGlow = null;
        if (glowTex) {
          floorGlow = new PIXI.Sprite(glowTex);
          floorGlow.anchor.set(0.5, 0.5);
          floorGlow.position.set(cx, floorY - 6);
          floorGlow.width = diam * 1.22;
          floorGlow.height = diam * 0.28;
          floorGlow.tint = isCliff ? 0x52c8ff : 0xffe084;
          floorGlow.alpha = 0.22;
          if (PIXI.BLEND_MODES) floorGlow.blendMode = PIXI.BLEND_MODES.ADD;
          this.glowLayer.addChild(floorGlow);
        }

        this.arenaDecorRefs.push({
          arenaId,
          isCliff,
          halos,
          runeSprite,
          floorGlow,
          baseGlowW: diam * 1.22,
          baseGlowH: diam * 0.28
        });
      };

      addArenaSetup(
        'arena_1',
        3250,
        1460,
        320,
        [
          { kind: 'lantern', x: 2895, haloSize: 205 },
          { kind: 'lantern', x: 3605, haloSize: 205 }
        ],
        false
      );

      addArenaSetup(
        'arena_2',
        4340,
        2480,
        400,
        [
          { kind: 'monolith', x: 3915, haloSize: 220 },
          { kind: 'monolith', x: 4785, haloSize: 220 }
        ],
        true
      );
    }

    _updateArenaDecor(time) {
      for (const ref of this.arenaDecorRefs) {
        const arena = this.arenas.find((a) => a.id === ref.arenaId);
        const active = !!(arena && arena.active);
        const cleared = !!(arena && arena.cleared);
        const pulse = Math.sin(time * (active ? 5.2 : 2.4));

        if (ref.runeSprite) {
          ref.runeSprite.rotation = time * (active ? 0.85 : cleared ? 0.16 : 0.28);
          if (active) {
            ref.runeSprite.tint = ref.isCliff ? 0x62d8ff : 0xffdf80;
            ref.runeSprite.alpha = 0.58 + 0.14 * pulse;
          } else if (cleared) {
            ref.runeSprite.tint = 0xa8f0a4;
            ref.runeSprite.alpha = 0.34 + 0.04 * pulse;
          } else {
            ref.runeSprite.tint = ref.isCliff ? 0x76d6ff : 0x9be8ff;
            ref.runeSprite.alpha = 0.24 + 0.05 * pulse;
          }
        }

        if (ref.floorGlow) {
          if (active) {
            ref.floorGlow.tint = ref.isCliff ? 0x52c8ff : 0xffd27a;
            ref.floorGlow.alpha = 0.42 + 0.1 * pulse;
            const s = 1 + 0.05 * pulse;
            ref.floorGlow.width = ref.baseGlowW * s;
            ref.floorGlow.height = ref.baseGlowH * s;
          } else if (cleared) {
            ref.floorGlow.tint = 0xffe49c;
            ref.floorGlow.alpha = 0.28 + 0.04 * pulse;
            ref.floorGlow.width = ref.baseGlowW;
            ref.floorGlow.height = ref.baseGlowH;
          } else {
            ref.floorGlow.tint = ref.isCliff ? 0x52c8ff : 0xffe084;
            ref.floorGlow.alpha = 0.2 + 0.04 * pulse;
            ref.floorGlow.width = ref.baseGlowW;
            ref.floorGlow.height = ref.baseGlowH;
          }
        }

        for (const h of ref.halos) {
          const hpulse = Math.sin(time * (active ? 4.6 : 2.8) + h.phase);
          if (active) {
            h.sprite.tint = h.cliff ? 0x7be0ff : 0xffdc78;
            h.sprite.alpha = 0.52 + 0.12 * hpulse;
            const sz = h.baseSize * (1.18 + 0.06 * hpulse);
            h.sprite.width = sz;
            h.sprite.height = sz;
          } else if (cleared) {
            h.sprite.tint = 0xffeca8;
            h.sprite.alpha = 0.4 + 0.05 * hpulse;
            h.sprite.width = h.baseSize;
            h.sprite.height = h.baseSize;
          } else {
            h.sprite.tint = h.cliff ? 0x52c8ff : 0xffe084;
            h.sprite.alpha = 0.32 + 0.06 * hpulse;
            h.sprite.width = h.baseSize;
            h.sprite.height = h.baseSize;
          }
        }
      }
    }

    updateDynamicMechanics(dt, time) {
      for (const m of this.movingPlatforms) {
        const prevX = m.x, prevY = m.y;
        m.x = m.baseX + Math.sin(time * m.speed + m.phase) * m.ampX;
        m.y = m.baseY + Math.cos(time * m.speed + m.phase) * m.ampY;
        m.dx = m.x - prevX; m.dy = m.y - prevY;
      }
      for (const s of this.springs) {
        if (s.cooldown > 0) s.cooldown = Math.max(0, s.cooldown - dt);
      }
    }

    updatePixi(camX, camY, time, bossPhase, nearbyBench, playerSitting, player, nearbyMerchant = null) {
      // clamped parallax: pan across the painting proportionally to world position (no texture wrapping)
      const smoothstep = (t) => {
        const c = SG.clamp(t, 0, 1);
        return c * c * (3 - 2 * c);
      };
      const roomBlend = (cx, cy, rx, ry, rw, rh, featherX, featherY) => {
        const dx = Math.max(rx - cx, 0, cx - (rx + rw));
        const dy = Math.max(ry - cy, 0, cy - (ry + rh));
        return smoothstep(1 - dx / featherX) * smoothstep(1 - dy / featherY);
      };
      const pan = (ts, cx, cy) => {
        const fx = SG.clamp(cx / this.worldW, 0, 1);
        const fy = SG.clamp(cy / this.worldH, 0, 1);
        ts.tilePosition.x = -fx * (ts._slackX || 0);
        ts.tilePosition.y = -fy * (ts._slackY || 0);
      };
      const panRoom = (ts, cx, cy, centerX, centerY, spanX, spanY) => {
        const fx = SG.clamp(0.5 + (cx - centerX) / spanX, 0, 1);
        const fy = SG.clamp(0.5 + (cy - centerY) / spanY, 0, 1);
        ts.tilePosition.x = -fx * (ts._slackX || 0);
        ts.tilePosition.y = -fy * (ts._slackY || 0);
      };
      const camCx = camX + 640;
      const camCy = camY + 360;

      if (this.bgMeadowTiling) {
        pan(this.bgMeadowTiling, camCx, camCy);
      }
      if (this.bgSkyTiling) {
        const skyBlend = SG.clamp((640 - camY) / 380, 0, 1);
        this.bgSkyTiling.alpha = skyBlend;
        pan(this.bgSkyTiling, camCx, camCy);
      }
      if (this.bgRuinsTiling) {
        const cavBlend = SG.clamp((camY - 1220) / 420, 0, 1);
        this.bgRuinsTiling.alpha = cavBlend;
        pan(this.bgRuinsTiling, camCx, camCy);
      }

      const arena1Blend = roomBlend(camCx, camCy, 2780, 900, 940, 620, 320, 220);
      const arena2Blend = roomBlend(camCx, camCy, 3780, 1660, 1140, 860, 340, 260);
      this._arena1Blend = arena1Blend;
      this._arena2Blend = arena2Blend;

      if (this.bgArena1Tiling) {
        this.bgArena1Tiling.alpha = arena1Blend;
        panRoom(this.bgArena1Tiling, camCx, camCy, 3250, 1240, 1100, 760);
      }
      if (this.bgArena2Tiling) {
        this.bgArena2Tiling.alpha = arena2Blend;
        panRoom(this.bgArena2Tiling, camCx, camCy, 4350, 2090, 1300, 920);
      }
      if (this.bgBossTiling) {
        const bossBlend = camX > 5200 && camY > 1300 ? SG.clamp((camX - 5200) / 550, 0, 1) : 0;
        this.bgBossTiling.alpha = bossBlend;
        pan(this.bgBossTiling, camCx, camCy);
      }

      for (const wm of this.windmillSails) {
        wm.sprite.rotation += wm.speed * 0.016;
      }
      for (const gs of this.grassStrips) {
        gs.sprite.skew.x = Math.sin(time * 2.2 + gs.phase) * 0.06;
      }

      // Warm golden-hour diagonal sunlight beams
      if (this.godRaysGfx) {
        const rg = this.godRaysGfx;
        rg.clear();
        for (let i = 0; i < 4; i++) {
          const rx = ((i * 380 - camX * 0.22) % 1520 + 1520) % 1520 - 140;
          const sway = Math.sin(time * 0.55 + i * 1.4) * 26;
          rg.beginFill(0xfff0be, 0.048 + 0.018 * Math.sin(time + i));
          rg.moveTo(rx + sway, 0);
          rg.lineTo(rx + 125 + sway, 0);
          rg.lineTo(rx + 370 + sway * 0.5, SG.CONST.VIEW_H);
          rg.lineTo(rx + 165 + sway * 0.5, SG.CONST.VIEW_H);
          rg.closePath();
          rg.endFill();
        }
      }

      if (this.phase3Overlay) {
        const pg = this.phase3Overlay; pg.clear();
        if (bossPhase >= 3) {
          const pulse = 0.5 + 0.28 * Math.sin(time * 3.4);
          pg.lineStyle(2.5, 0xf4dca6, 0.35 * pulse);
          const centerX = SG.CONST.VIEW_W / 2;
          for (let k = -5; k <= 5; k++) {
            pg.moveTo(centerX + k * 95, 0);
            pg.lineTo(centerX + k * 42, 340 + Math.sin(time * 2 + k) * 20);
          }
        }
      }

      if (this.playerGlow && player) {
        this.playerGlow.position.set(player.x + player.w / 2, player.y + player.h / 2);
        this.playerGlow.tint = player.healing ? 0xffe484 : 0xfff0be;
        this.playerGlow.alpha = player.healing ? 0.52 : 0.22;
      }

      for (const gl of this.lightHalos) gl.sprite.alpha = gl.baseAlpha + Math.sin(time * 3.2 + gl.phase) * 0.08;
      this._updateArenaDecor(time);
      for (const ms of this.movingSprites) ms.gfx.position.set(ms.data.x, ms.data.y);
      for (const ss of this.springSprites) ss.sprite.height = (ss.baseH || ss.sprite.height) * (ss.data.cooldown > 0 ? 1.25 : 1 + Math.sin(time * 4) * 0.04);

      const g = this.dynamicGfx;
      g.clear();

      // Small Magic stylized sky-blue meadow streams / waterfalls with crisp white foam
      for (const wf of this.waterfalls) {
        g.beginFill(0x5c9be0, 0.36); g.drawRect(wf.x, wf.y, wf.w, wf.h); g.endFill();
        g.lineStyle(3, 0xe8f5ff, 0.56);
        for (let k = 0; k < 4; k++) {
          const lx = wf.x + 14 + k * (wf.w / 4);
          const offset = (time * 220 + k * 90) % 120;
          for (let sy = wf.y + offset; sy < wf.y + wf.h - 40; sy += 120) {
            g.moveTo(lx, sy); g.lineTo(lx, sy + 55);
          }
        }
        g.lineStyle(0);
      }

      // Cracked Ashlar / Brick Destructible Shortcut Walls with golden Cleave fractures
      for (const bw of this.breakableWalls) {
        if (bw.broken) continue;
        g.beginFill(0x88483c, 0.94); g.lineStyle(3, 0xf1d9a4, 0.95);
        g.drawRoundedRect(bw.x, bw.y, bw.w, bw.h, 5); g.endFill();
        g.lineStyle(2.5, 0xfff2b2, 0.92);
        g.moveTo(bw.x + bw.w * 0.18, bw.y + bw.h * 0.25);
        g.lineTo(bw.x + bw.w * 0.52, bw.y + bw.h * 0.56);
        g.lineTo(bw.x + bw.w * 0.82, bw.y + bw.h * 0.28); g.lineStyle(0);
      }

      // Meadow benches: painted sprite + warm halo + lantern bead marking the active rest point
      for (const b of this.benches) {
        const isCurrent = b.id === this.activeBenchId;
        g.beginFill(isCurrent ? 0xffe488 : 0xf4dca6, isCurrent ? 0.22 : 0.1);
        g.drawEllipse(b.x + b.w / 2, b.y + b.h - 6, 64, 18); g.endFill();
        if (this.benchSprites.length === 0) {
          g.beginFill(0x9b6e44); g.lineStyle(2, 0x2c1d14, 1);
          g.drawRoundedRect(b.x, b.y + 10, b.w, 9, 3);
          g.drawRoundedRect(b.x + 4, b.y - 4, b.w - 8, 7, 3); g.endFill(); g.lineStyle(0);
        }
        const bead = isCurrent ? 0xfff2a8 : 0x98e4ff;
        g.beginFill(bead, 0.25); g.drawCircle(b.x + b.w / 2, b.y - 30, 12 + Math.sin(time * 3 + b.x) * 2); g.endFill();
        g.beginFill(bead); g.drawCircle(b.x + b.w / 2, b.y - 30, 4.5); g.endFill();
      }

      if (this.benchPrompt) {
        if (nearbyBench) {
          this.benchPrompt.visible = true;
          this.benchPrompt.text = playerSitting ? '小憩中 · 按 [E]/[B] 打开背包装备 · ←/→/Z 起身' : `[↑] 坐下小憩 (${nearbyBench.name})`;
          this.benchPrompt.position.set(nearbyBench.x + nearbyBench.w / 2, nearbyBench.y - 54 + Math.sin(time * 4) * 3);
        } else {
          this.benchPrompt.visible = false;
        }
      }

      if (this.merchantPrompt) {
        if (nearbyMerchant && !playerSitting) {
          this.merchantPrompt.visible = true;
          this.merchantPrompt.text = `[↑] 与商人交易 (${nearbyMerchant.name})`;
          this.merchantPrompt.position.set(nearbyMerchant.x + nearbyMerchant.w / 2, nearbyMerchant.y - 26 + Math.sin(time * 4) * 3);
        } else {
          this.merchantPrompt.visible = false;
        }
      }

      // Thorny Bramble-Crystal Hazards
      for (const h of this.hazards) {
        g.beginFill(0x36243e); g.drawRect(h.x, h.y + 10, h.w, h.h - 10); g.endFill();
        g.beginFill(0xe05898);
        for (let tx = 0; tx < h.w; tx += 18) {
          const tip = h.y - 5 + Math.sin(time * 4 + tx) * 2.5;
          g.moveTo(h.x + tx, h.y + 14); g.lineTo(h.x + tx + 9, tip); g.lineTo(h.x + tx + 18, h.y + 14); g.closePath();
        }
        g.endFill();
      }

      for (const a of this.arenas) {
        if (!a.active) continue;
        const pulse = 0.72 + 0.28 * Math.sin(time * 7);
        for (const gt of a.gates) {
          const isHoriz = gt.w > gt.h;
          g.beginFill(0x42c8ff, 0.28 * pulse);
          g.lineStyle(3, 0xf4dca6, 0.92 * pulse);
          g.drawRoundedRect(gt.x, gt.y, gt.w, gt.h, 4);
          g.endFill();

          // Luminous inner arcane ribbon + ornate diamond seal beads
          g.lineStyle(2, 0xe8faff, 0.86 * pulse);
          if (isHoriz) {
            const my = gt.y + gt.h / 2;
            g.moveTo(gt.x + 8, my); g.lineTo(gt.x + gt.w - 8, my);
            g.lineStyle(0);
            for (let offset = 28; offset < gt.w - 20; offset += 48) {
              const bx = gt.x + offset + Math.sin(time * 3.5 + offset) * 4;
              g.beginFill(0xfff2b2, 0.85 * pulse);
              g.moveTo(bx, my - 6); g.lineTo(bx + 7, my); g.lineTo(bx, my + 6); g.lineTo(bx - 7, my); g.closePath();
              g.endFill();
            }
            // Gold stone gate endcaps
            g.beginFill(0xc9a449, 0.95);
            g.drawRect(gt.x, gt.y - 2, 10, gt.h + 4);
            g.drawRect(gt.x + gt.w - 10, gt.y - 2, 10, gt.h + 4);
            g.endFill();
          } else {
            const mx = gt.x + gt.w / 2;
            g.moveTo(mx, gt.y + 8); g.lineTo(mx, gt.y + gt.h - 8);
            g.lineStyle(0);
            for (let offset = 24; offset < gt.h - 18; offset += 40) {
              const by = gt.y + offset + Math.sin(time * 3.5 + offset) * 4;
              g.beginFill(0xfff2b2, 0.85 * pulse);
              g.moveTo(mx, by - 6); g.lineTo(mx + 6, by); g.lineTo(mx, by + 6); g.lineTo(mx - 6, by); g.closePath();
              g.endFill();
            }
            // Gold stone top & bottom seal caps
            g.beginFill(0xc9a449, 0.95);
            g.drawRect(gt.x - 2, gt.y, gt.w + 4, 8);
            g.drawRect(gt.x - 2, gt.y + gt.h - 8, gt.w + 4, 8);
            g.endFill();
          }
          g.lineStyle(0);
        }
      }

      if (this.bossGateLocked) {
        const gt = this.bossGate;
        const pulse = 0.7 + 0.3 * Math.sin(time * 6);
        g.beginFill(0x322658, 0.85); g.lineStyle(3, 0xf4dca6, pulse);
        g.drawRect(gt.x, gt.y, gt.w, gt.h); g.endFill(); g.lineStyle(0);
      }
    }

    getSolidRects() {
      const list = this.solids.slice();
      for (const bw of this.breakableWalls) { if (!bw.broken) list.push(bw); }
      for (const a of this.arenas) { if (a.active) { for (const gt of a.gates) list.push(gt); } }
      if (this.bossGateLocked) list.push(this.bossGate);
      return list;
    }

    getOneWayPlatforms() { return this.oneWays.concat(this.movingPlatforms); }
    getHazards() { return this.hazards; }

    getNearbyBench(playerRect) {
      const expanded = { x: playerRect.x - 16, y: playerRect.y - 10, w: playerRect.w + 32, h: playerRect.h + 16 };
      for (const b of this.benches) { if (SG.rectsOverlap(expanded, b)) return b; }
      return null;
    }

    getNearbyMerchant(playerRect) {
      const expanded = { x: playerRect.x - 20, y: playerRect.y - 10, w: playerRect.w + 40, h: playerRect.h + 16 };
      for (const m of this.merchants) { if (SG.rectsOverlap(expanded, m)) return m; }
      return null;
    }

    getNearestSafeSpot(x, y) {
      let best = this.safeSpots[0], bestDist = Math.hypot(x - best.x, y - best.y);
      for (const s of this.safeSpots) {
        const d = Math.hypot(x - s.x, y - s.y);
        if (d < bestDist) { bestDist = d; best = s; }
      }
      return best;
    }

    getRoomAt(x, y) {
      for (const r of this.rooms) {
        if (x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h) { r.discovered = true; return r; }
      }
      return this.rooms[0];
    }
  }

  SG.Level = Level;
})(window);
