(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Level {
    constructor() {
      this.worldW = SG.CONST.WORLD_W;
      this.worldH = SG.CONST.WORLD_H;
      this.bossGateLocked = false;
      this.activeBenchId = 'bench_start';

      // === 12 Interconnected Box-Garden Rooms ===
      this.rooms = [
        { id: 'R1', name: '晨曦樱庭', x: 0, y: 860, w: 1350, h: 760, type: 'normal', discovered: true },
        { id: 'R2', name: '翡翠水道', x: 1350, y: 860, w: 1400, h: 760, type: 'normal', discovered: false },
        { id: 'R3', name: '晶辉矿脉', x: 700, y: 1620, w: 2050, h: 940, type: 'cavern', discovered: false },
        { id: 'R4', name: '浮空风廊', x: 300, y: 140, w: 1550, h: 720, type: 'sky', discovered: false },
        { id: 'R5', name: '苍穹尖塔', x: 1850, y: 140, w: 1800, h: 720, type: 'sky', discovered: false },
        { id: 'R6', name: '试炼斗技场Ⅰ · 晶石厅', x: 2750, y: 860, w: 1000, h: 760, type: 'arena', discovered: false },
        { id: 'R7', name: '瀑布悬廊', x: 3750, y: 860, w: 1200, h: 760, type: 'normal', discovered: false },
        { id: 'R8', name: '绯樱密阁', x: 4950, y: 860, w: 1100, h: 760, type: 'normal', discovered: false },
        { id: 'R9', name: '试炼斗技场Ⅱ · 虚空前庭', x: 3750, y: 1620, w: 1200, h: 940, type: 'arena', discovered: false },
        { id: 'R10', name: '观星高台', x: 3650, y: 140, w: 1700, h: 720, type: 'sky', discovered: false },
        { id: 'R11', name: '星辉前厅', x: 4950, y: 1620, w: 1090, h: 940, type: 'cavern', discovered: false },
        { id: 'R12', name: '虚空圣殿 · 虚空掠夺者', x: 6040, y: 1600, w: 1420, h: 960, type: 'boss', discovered: false }
      ];

      // === 7 Repeatable Sit-Down Rest Benches ===
      this.benches = [
        { id: 'bench_start', name: '晨曦樱椅', x: 250, y: 1422, w: 74, h: 38, respawnX: 270, respawnY: 1405 },
        { id: 'bench_depths', name: '晶辉矿椅', x: 960, y: 2402, w: 74, h: 38, respawnX: 980, respawnY: 2385 },
        { id: 'bench_spire', name: '苍穹长椅', x: 2320, y: 662, w: 74, h: 38, respawnX: 2340, respawnY: 645 },
        { id: 'bench_falls', name: '瀑畔长椅', x: 3920, y: 1422, w: 74, h: 38, respawnX: 3940, respawnY: 1405 },
        { id: 'bench_sakura', name: '绯樱密椅', x: 5220, y: 1422, w: 74, h: 38, respawnX: 5240, respawnY: 1405 },
        { id: 'bench_star', name: '观星长椅', x: 4220, y: 662, w: 74, h: 38, respawnX: 4240, respawnY: 645 },
        { id: 'bench_boss', name: '圣殿前长椅', x: 5840, y: 2442, w: 74, h: 38, respawnX: 5860, respawnY: 2425 }
      ];

      // === Solid World Geometry ===
      this.solids = [
        // Outer World Enclosure
        { x: -720, y: -500, w: 740, h: 4000, kind: 'stone' },
        { x: 7420, y: -500, w: 900, h: 4000, kind: 'astral' },
        { x: -720, y: -460, w: 9000, h: 600, kind: 'stone' },
        { x: -720, y: 2560, w: 9000, h: 720, kind: 'stone' },

        // R1 · 晨曦樱庭
        { x: 0, y: 1460, w: 1350, h: 160, kind: 'moss' },
        { x: 0, y: 1620, w: 700, h: 940, kind: 'stone' },
        { x: 0, y: 820, w: 920, h: 56, kind: 'stone' },        // Open shaft x: 920..1140 -> R4
        { x: 1140, y: 820, w: 940, h: 56, kind: 'stone' },     // Open shaft x: 2080..2280 -> R5
        { x: 540, y: 1340, w: 150, h: 120, kind: 'stone' },

        // R4 · 浮空风廊 (Sky Left)
        { x: 0, y: 140, w: 300, h: 680, kind: 'stone' },
        { x: 450, y: 680, w: 300, h: 44, kind: 'moss' },
        { x: 1220, y: 580, w: 260, h: 44, kind: 'moss' },
        { x: 1620, y: 470, w: 240, h: 44, kind: 'moss' },

        // R5 · 苍穹尖塔 (Sky Mid)
        { x: 2280, y: 700, w: 480, h: 176, kind: 'moss' },
        { x: 2760, y: 820, w: 760, h: 56, kind: 'stone' },     // Open descent x: 3520..3750 -> R7
        { x: 2880, y: 340, w: 68, h: 320, kind: 'tower' },
        { x: 3140, y: 240, w: 68, h: 370, kind: 'tower' },

        // R10 · 观星高台 (Sky Right)
        { x: 3750, y: 700, w: 720, h: 176, kind: 'moss' },     // Bench #6 platform (open ascent x: 4470..4720 from R7)
        { x: 4720, y: 820, w: 1320, h: 56, kind: 'stone' },    // Ceiling over R8
        { x: 5350, y: 140, w: 2070, h: 680, kind: 'astral' },  // High East Citadel Wall

        // R2 · 翡翠水道 (Mid Courtyard)
        { x: 1350, y: 1460, w: 280, h: 160, kind: 'moss' },    // Open down-shaft x: 1630..1830 -> R3
        { x: 1830, y: 1460, w: 650, h: 160, kind: 'moss' },    // Open east-shaft x: 2480..2660 -> R3
        { x: 2660, y: 1460, w: 110, h: 160, kind: 'stone' },
        { x: 1960, y: 1280, w: 68, h: 180, kind: 'tower' },

        // R3 · 晶辉矿脉 (Lower Cavern)
        { x: 700, y: 2440, w: 580, h: 120, kind: 'moss' },     // Bench #2 floor
        { x: 1480, y: 2360, w: 380, h: 200, kind: 'stone' },
        { x: 2080, y: 2420, w: 670, h: 140, kind: 'stone' },
        { x: 2750, y: 1620, w: 1000, h: 940, kind: 'stone' },  // Bedrock between R3 and R9

        // R6 · 试炼斗技场Ⅰ
        { x: 2770, y: 1460, w: 980, h: 160, kind: 'stone' },
        { x: 2750, y: 876, w: 32, h: 384, kind: 'stone' },
        { x: 3720, y: 876, w: 32, h: 384, kind: 'stone' },

        // R7 · 瀑布悬廊
        { x: 3750, y: 1460, w: 460, h: 160, kind: 'moss' },    // Bench #4 floor (waterfall chasm x: 4210..4620 -> drops to R9!)
        { x: 4620, y: 1460, w: 330, h: 160, kind: 'moss' },    // East ledge into R8

        // R8 · 绯樱密阁 (Eastern Sakura Sanctuary + Shortcut drop to R11)
        { x: 4950, y: 1460, w: 580, h: 160, kind: 'moss' },    // Bench #5 floor (shortcut drop shaft x: 5530..5730 -> R11!)
        { x: 5730, y: 1460, w: 320, h: 160, kind: 'moss' },
        { x: 6040, y: 820, w: 1380, h: 780, kind: 'astral' },  // Grand Boss Temple Roof (y=1600)

        // R9 · 试炼斗技场Ⅱ
        { x: 3750, y: 2480, w: 1200, h: 80, kind: 'stone' },
        { x: 4918, y: 1620, w: 32, h: 660, kind: 'stone' },    // East lintel (door y: 2280..2480)

        // R11 · 星辉前厅 & R12 · 虚空圣殿 Boss 房
        { x: 4950, y: 2480, w: 2470, h: 80, kind: 'astral' },
        { x: 6040, y: 1600, w: 34, h: 670, kind: 'astral' }    // Boss Gate lintel (door y: 2270..2480)
      ];

      this.bossGate = { x: 6040, y: 2270, w: 34, h: 210, kind: 'gate' };

      // === Destructible Crystal Shortcut Barriers (slash 3 times to shatter!) ===
      this.breakableWalls = [
        { id: 'brk_shortcut_r8', x: 5530, y: 1580, w: 200, h: 36, hp: 3, maxHp: 3, broken: false, label: '晶壁捷径 (通往圣殿前厅)' },
        { id: 'brk_cavern_r3', x: 1860, y: 2260, w: 34, h: 160, hp: 3, maxHp: 3, broken: false, label: '晶石屏障' }
      ];

      // === Moving Floating Sky Platforms ===
      this.movingPlatforms = [
        { id: 'mv_r4', baseX: 840, baseY: 560, w: 150, h: 20, ampX: 160, ampY: 0, speed: 1.35, phase: 0, x: 840, y: 560, dx: 0, dy: 0 },
        { id: 'mv_r7', baseX: 4320, baseY: 1360, w: 140, h: 20, ampX: 110, ampY: 40, speed: 1.5, phase: 1.1, x: 4320, y: 1360, dx: 0, dy: 0 },
        { id: 'mv_r10', baseX: 4720, baseY: 540, w: 150, h: 20, ampX: 140, ampY: 0, speed: 1.25, phase: 2.2, x: 4720, y: 540, dx: 0, dy: 0 }
      ];

      // === Bouncy Crystal Spring Pads (launches player sky-high!) ===
      this.springs = [
        { x: 2520, y: 2386, w: 68, h: 34, cooldown: 0 }, // Launches up R3 East Shaft
        { x: 2790, y: 666, w: 68, h: 34, cooldown: 0 },  // Launches up R5 Spire
        { x: 4510, y: 1426, w: 68, h: 34, cooldown: 0 }, // Launches from R7 up to R10 Sky Observatory
        { x: 5340, y: 2446, w: 68, h: 34, cooldown: 0 }  // Launches up R11 -> R8
      ];

      // === Two Multi-Wave Arena Gauntlet Rooms ===
      this.arenas = [
        {
          id: 'arena_1',
          name: '试炼斗技场Ⅰ · 晶石厅',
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
          name: '试炼斗技场Ⅱ · 虚空前庭',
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

      // === One-Way Jump-Through Platforms ===
      this.oneWays = [
        // R1 -> R4 Shaft
        { x: 760, y: 1300, w: 160, h: 16 },
        { x: 940, y: 1140, w: 170, h: 16 },
        { x: 940, y: 980, w: 170, h: 16 },
        { x: 940, y: 810, w: 170, h: 16 },
        // R2 -> R3 & R2 -> R5 Shafts
        { x: 1640, y: 1660, w: 170, h: 16 },
        { x: 1640, y: 1860, w: 170, h: 16 },
        { x: 1640, y: 2060, w: 170, h: 16 },
        { x: 2090, y: 1300, w: 170, h: 16 },
        { x: 2090, y: 1120, w: 170, h: 16 },
        { x: 2090, y: 940, w: 170, h: 16 },
        { x: 2090, y: 760, w: 170, h: 16 },
        // R3 East Climb Shaft
        { x: 1310, y: 2300, w: 140, h: 16 },
        { x: 1900, y: 2260, w: 150, h: 16 },
        { x: 2490, y: 2180, w: 160, h: 16 },
        { x: 2490, y: 1960, w: 160, h: 16 },
        { x: 2490, y: 1740, w: 160, h: 16 },
        // R5 & R10 Sky Platforms
        { x: 2960, y: 540, w: 160, h: 16 },
        { x: 2960, y: 380, w: 160, h: 16 },
        { x: 3300, y: 580, w: 180, h: 16 },
        { x: 3530, y: 1020, w: 180, h: 16 },
        { x: 3530, y: 1220, w: 180, h: 16 },
        { x: 4500, y: 1180, w: 180, h: 16 },
        { x: 4500, y: 960, w: 180, h: 16 },
        { x: 4500, y: 740, w: 180, h: 16 },
        // Arena #1 Perches
        { x: 2960, y: 1290, w: 160, h: 16 },
        { x: 3380, y: 1290, w: 160, h: 16 },
        // R7 -> Arena #2 Descent
        { x: 4320, y: 1820, w: 180, h: 16 },
        { x: 4320, y: 2040, w: 180, h: 16 },
        { x: 4320, y: 2260, w: 180, h: 16 },
        // Arena #2 Perches
        { x: 3940, y: 2290, w: 160, h: 16 },
        { x: 4620, y: 2290, w: 160, h: 16 },
        // R11 Shortcut Shaft & Boss Sanctum Perches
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
        { x: 270, y: 1405 },
        { x: 980, y: 2385 },
        { x: 1620, y: 2300 },
        { x: 2180, y: 2360 },
        { x: 2340, y: 645 },
        { x: 3940, y: 1405 },
        { x: 5240, y: 1405 },
        { x: 5860, y: 2425 }
      ];

      // === Rich Environmental Storytelling Props ===
      this.props = [
        // Sakura Trees
        { kind: 'tree', x: 140, y: 1460, scale: 1.05 },
        { kind: 'tree', x: 1180, y: 1460, scale: 0.92 },
        { kind: 'tree', x: 540, y: 680, scale: 0.95 },
        { kind: 'tree', x: 5080, y: 1460, scale: 1.1 },
        { kind: 'tree', x: 5860, y: 1460, scale: 0.88 },
        { kind: 'tree', x: 4050, y: 700, scale: 0.96 },
        // Glowing Crystal Clusters (Cavern & Spire)
        { kind: 'crystal', x: 820, y: 2440, scale: 1.1 },
        { kind: 'crystal', x: 1560, y: 2360, scale: 0.95 },
        { kind: 'crystal', x: 2260, y: 2420, scale: 1.15 },
        { kind: 'crystal', x: 5120, y: 2480, scale: 1.05 },
        { kind: 'crystal', x: 6180, y: 2480, scale: 1.2 },
        { kind: 'crystal', x: 7280, y: 2480, scale: 1.2 },
        // Ancient Lanterns (with warm additive WebGL light halos!)
        { kind: 'lantern', x: 360, y: 1460 },
        { kind: 'lantern', x: 1440, y: 1460 },
        { kind: 'lantern', x: 2440, y: 700 },
        { kind: 'lantern', x: 3840, y: 1460 },
        { kind: 'lantern', x: 5340, y: 1460 },
        { kind: 'lantern', x: 5750, y: 2480 },
        { kind: 'lantern', x: 6500, y: 2480 },
        { kind: 'lantern', x: 6980, y: 2480 }
      ];

      // Animated Shimmering Waterfalls
      this.waterfalls = [
        { x: 1660, y: 1460, w: 92, h: 980 },
        { x: 4290, y: 1460, w: 120, h: 1020 }
      ];

      this.tablets = [
        { x: 385, y: 1385, line1: '←→ 移动 · Tab 箱庭大地图', line2: '长椅旁按 ↑ 可反复坐下回满血' },
        { x: 760, y: 1385, line1: 'Z 跳/二段跳/按住滑翔', line2: 'X 挥剑破晶壁 · 左Shift 冲刺 · C 回3血' },
        { x: 1850, y: 1385, line1: '↑ 苍穹尖塔   ↓ 晶辉矿脉', line2: '→ 试炼斗技场Ⅰ (3波连战)' }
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
      this.propContainer = new PIXI.Container();
      this.glowLayer = new PIXI.Container();
      this.dynamicGfx = new PIXI.Graphics();
      this.movingSprites = [];
      this.springSprites = [];
      this.lanternGlows = [];
      this.benchPrompt = null;

      this.bgSkyTiling = null;
      this.bgMidTiling = null;
      this.bgCavernTiling = null;
      this.bgBossTiling = null;
      this.phase3Overlay = null;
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
        if (tex && tex.width > 1) {
          const s = Math.max(W / tex.width, H / tex.height);
          ts.tileScale.set(s, s);
        }
        return ts;
      };

      this.bgSkyTiling = makeBg(assets.textures.bg_sky);
      this.bgMidTiling = makeBg(assets.textures.bg_mid);
      this.bgCavernTiling = makeBg(assets.textures.bg_cavern);
      this.bgBossTiling = makeBg(assets.textures.bg_boss);
      this.bgCavernTiling.alpha = 0;
      this.bgBossTiling.alpha = 0;

      this.bgContainer.addChild(this.bgSkyTiling);
      this.bgContainer.addChild(this.bgMidTiling);
      this.bgContainer.addChild(this.bgCavernTiling);
      this.bgContainer.addChild(this.bgBossTiling);

      this.phase3Overlay = new PIXI.Graphics();
      this.bgContainer.addChild(this.phase3Overlay);

      // Decorative Props behind platforms/foreground
      this.worldContainer.addChild(this.propContainer);

      // Build Tiled Stone Platforms & Lush Grass Blades
      const stoneTex = assets.textures.tile_stone || PIXI.Texture.EMPTY;
      for (const s of this.solids) {
        if (stoneTex && stoneTex.width > 1) {
          const ts = new PIXI.TilingSprite(stoneTex, s.w, s.h);
          ts.position.set(s.x, s.y);
          ts.tileScale.set(0.36, 0.36);
          ts.tint = s.kind === 'astral' ? 0xd2c4ff : s.kind === 'moss' ? 0xf5fff9 : 0xeaf2ff;
          this.worldContainer.addChild(ts);
        } else {
          const rect = new PIXI.Graphics();
          rect.beginFill(SG.CONST.COLORS.STONE_FILL);
          rect.drawRect(s.x, s.y, s.w, s.h);
          rect.endFill();
          this.worldContainer.addChild(rect);
        }

        const edge = new PIXI.Graphics();
        const topColor = s.kind === 'moss' ? 0x3ec487 : s.kind === 'astral' ? 0x9b6bff : 0x6ea5e6;
        edge.beginFill(topColor);
        edge.drawRect(s.x, s.y, s.w, 8);
        edge.endFill();
        if (s.kind === 'moss' && s.w <= 1600) {
          // Decorative grass tufts along mossy ledges
          edge.beginFill(0x52de9b);
          for (let gx = s.x + 12; gx < s.x + s.w - 12; gx += 26) {
            edge.moveTo(gx, s.y);
            edge.lineTo(gx + 5, s.y - 7);
            edge.lineTo(gx + 10, s.y);
          }
          edge.endFill();
        }
        edge.lineStyle(2, 0x2b3f63, 0.52);
        edge.drawRect(s.x + 1, s.y + 1, s.w - 2, s.h - 2);
        this.worldContainer.addChild(edge);
      }

      // One-Way Platforms with Hanging Vines
      for (const p of this.oneWays) {
        const g = new PIXI.Graphics();
        g.beginFill(0xe8f2ff);
        g.lineStyle(2, 0x4b70a8, 0.92);
        g.drawRoundedRect(p.x, p.y, p.w, p.h, 4);
        g.endFill();
        g.beginFill(0x4ad192);
        g.drawRect(p.x + 2, p.y, p.w - 4, 4);
        g.endFill();
        g.lineStyle(2, 0x3bb87e, 0.72);
        g.moveTo(p.x + 18, p.y + p.h); g.lineTo(p.x + 14, p.y + p.h + 22);
        g.moveTo(p.x + p.w - 20, p.y + p.h); g.lineTo(p.x + p.w - 16, p.y + p.h + 18);
        this.worldContainer.addChild(g);
      }

      // Place Environmental Props (Sakura Trees, Crystals, Lanterns + Additive Light Halos)
      const glowTex = assets.textures.vfx_glow;
      for (const pr of this.props) {
        if (pr.kind === 'tree' && assets.textures.prop_tree) {
          const sp = new PIXI.Sprite(assets.textures.prop_tree);
          sp.anchor.set(0.5, 1);
          sp.position.set(pr.x, pr.y + 4);
          sp.scale.set(pr.scale || 1);
          this.propContainer.addChild(sp);
        } else if (pr.kind === 'crystal' && assets.textures.prop_crystal) {
          const sp = new PIXI.Sprite(assets.textures.prop_crystal);
          sp.anchor.set(0.5, 1);
          sp.position.set(pr.x, pr.y + 4);
          sp.scale.set((pr.scale || 1) * 0.72);
          this.propContainer.addChild(sp);
          if (glowTex && glowTex.width > 1) {
            const gl = new PIXI.Sprite(glowTex);
            gl.anchor.set(0.5, 0.5);
            gl.position.set(pr.x, pr.y - 38);
            gl.width = 140; gl.height = 140;
            gl.tint = 0x5ce8ff;
            gl.alpha = 0.35;
            if (PIXI.BLEND_MODES) gl.blendMode = PIXI.BLEND_MODES.ADD;
            this.glowLayer.addChild(gl);
            this.lanternGlows.push({ sprite: gl, baseAlpha: 0.35, phase: pr.x });
          }
        } else if (pr.kind === 'lantern' && assets.textures.prop_lantern) {
          const sp = new PIXI.Sprite(assets.textures.prop_lantern);
          sp.anchor.set(0.5, 1);
          sp.position.set(pr.x, pr.y + 2);
          sp.scale.set(0.75);
          this.propContainer.addChild(sp);
          if (glowTex && glowTex.width > 1) {
            const gl = new PIXI.Sprite(glowTex);
            gl.anchor.set(0.5, 0.5);
            gl.position.set(pr.x, pr.y - 68);
            gl.width = 165; gl.height = 165;
            gl.tint = 0xffe48f;
            gl.alpha = 0.42;
            if (PIXI.BLEND_MODES) gl.blendMode = PIXI.BLEND_MODES.ADD;
            this.glowLayer.addChild(gl);
            this.lanternGlows.push({ sprite: gl, baseAlpha: 0.42, phase: pr.x * 0.1 });
          }
        }
      }

      // Spring Pads
      for (const s of this.springs) {
        const sp = new PIXI.Sprite(assets.textures.prop_spring || PIXI.Texture.EMPTY);
        sp.anchor.set(0.5, 1);
        sp.width = s.w;
        sp.height = s.h + 6;
        sp.position.set(s.x + s.w / 2, s.y + s.h);
        this.worldContainer.addChild(sp);
        this.springSprites.push({ data: s, sprite: sp });
      }

      // Moving Sky Platforms
      for (const m of this.movingPlatforms) {
        const g = new PIXI.Graphics();
        g.beginFill(0xeaf5ff);
        g.lineStyle(2.5, 0x58c4f5, 1);
        g.drawRoundedRect(0, 0, m.w, m.h, 6);
        g.endFill();
        g.beginFill(0xffd25a);
        g.drawRect(12, m.h - 5, m.w - 24, 3);
        g.endFill();
        g.position.set(m.x, m.y);
        this.worldContainer.addChild(g);
        this.movingSprites.push({ data: m, gfx: g });
      }

      // Tablets
      for (const t of this.tablets) {
        const tg = new PIXI.Graphics();
        tg.beginFill(0xffffff, 0.92);
        tg.lineStyle(2, 0x5c94d9, 0.95);
        tg.drawRoundedRect(t.x - 10, t.y - 6, 206, 56, 9);
        tg.endFill();
        this.worldContainer.addChild(tg);
        if (PIXI.Text) {
          const txt1 = new PIXI.Text(t.line1, { fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif', fontSize: 12, fontWeight: 'bold', fill: 0x1b335c });
          txt1.position.set(t.x, t.y + 4);
          this.worldContainer.addChild(txt1);
          const txt2 = new PIXI.Text(t.line2, { fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif', fontSize: 11, fill: 0x3d5b8a });
          txt2.position.set(t.x, t.y + 24);
          this.worldContainer.addChild(txt2);
        }
      }

      this.worldContainer.addChild(this.dynamicGfx);
      this.worldContainer.addChild(this.glowLayer);

      if (PIXI.Text) {
        this.benchPrompt = new PIXI.Text('[↑] 坐下休息', {
          fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif',
          fontSize: 13, fontWeight: 'bold', fill: 0xfff8d6, stroke: 0x1b2c4d, strokeThickness: 4
        });
        this.benchPrompt.anchor.set(0.5, 1);
        this.benchPrompt.visible = false;
        this.worldContainer.addChild(this.benchPrompt);
      }
    }

    updateDynamicMechanics(dt, time) {
      for (const m of this.movingPlatforms) {
        const prevX = m.x, prevY = m.y;
        m.x = m.baseX + Math.sin(time * m.speed + m.phase) * m.ampX;
        m.y = m.baseY + Math.cos(time * m.speed + m.phase) * m.ampY;
        m.dx = m.x - prevX;
        m.dy = m.y - prevY;
      }
      for (const s of this.springs) {
        if (s.cooldown > 0) s.cooldown = Math.max(0, s.cooldown - dt);
      }
    }

    updatePixi(camX, camY, time, bossPhase, nearbyBench, playerSitting) {
      if (this.bgSkyTiling) {
        this.bgSkyTiling.tilePosition.x = -camX * 0.14;
        this.bgSkyTiling.tilePosition.y = -camY * 0.06;
      }
      if (this.bgMidTiling) {
        this.bgMidTiling.tilePosition.x = -camX * 0.32;
        this.bgMidTiling.tilePosition.y = -camY * 0.14;
      }
      if (this.bgCavernTiling) {
        const cavBlend = SG.clamp((camY - 1200) / 420, 0, 1);
        this.bgCavernTiling.alpha = cavBlend;
        this.bgCavernTiling.tilePosition.x = -camX * 0.2;
        this.bgCavernTiling.tilePosition.y = -camY * 0.1;
      }
      if (this.bgBossTiling) {
        const bossBlend = camX > 5200 && camY > 1300 ? SG.clamp((camX - 5200) / 550, 0, 1) : 0;
        this.bgBossTiling.alpha = bossBlend;
        this.bgBossTiling.tilePosition.x = -camX * 0.16;
        this.bgBossTiling.tilePosition.y = -camY * 0.08;
      }

      if (this.phase3Overlay) {
        const pg = this.phase3Overlay;
        pg.clear();
        if (bossPhase >= 3) {
          const pulse = 0.5 + 0.28 * Math.sin(time * 3.4);
          pg.lineStyle(2.5, 0x7ef5ff, 0.35 * pulse);
          const centerX = SG.CONST.VIEW_W / 2;
          for (let k = -5; k <= 5; k++) {
            pg.moveTo(centerX + k * 95, 0);
            pg.lineTo(centerX + k * 42, 340 + Math.sin(time * 2 + k) * 20);
          }
        }
      }

      for (const gl of this.lanternGlows) {
        gl.sprite.alpha = gl.baseAlpha + Math.sin(time * 3.2 + gl.phase) * 0.08;
      }
      for (const ms of this.movingSprites) {
        ms.gfx.position.set(ms.data.x, ms.data.y);
      }
      for (const ss of this.springSprites) {
        ss.sprite.scale.y = ss.data.cooldown > 0 ? 1.25 : 1 + Math.sin(time * 4) * 0.05;
      }

      const g = this.dynamicGfx;
      g.clear();

      // Animated Waterfalls
      for (const wf of this.waterfalls) {
        g.beginFill(0x8aefff, 0.28);
        g.drawRect(wf.x, wf.y, wf.w, wf.h);
        g.endFill();
        g.lineStyle(3, 0xffffff, 0.45);
        for (let k = 0; k < 4; k++) {
          const lx = wf.x + 14 + k * (wf.w / 4);
          const offset = (time * 220 + k * 90) % 120;
          for (let sy = wf.y + offset; sy < wf.y + wf.h - 40; sy += 120) {
            g.moveTo(lx, sy);
            g.lineTo(lx, sy + 55);
          }
        }
        g.lineStyle(0);
      }

      // Breakable Crystal Shortcut Walls
      for (const bw of this.breakableWalls) {
        if (bw.broken) continue;
        g.beginFill(0x6e42d9, 0.86);
        g.lineStyle(3, 0x7ef5ff, 0.95);
        g.drawRoundedRect(bw.x, bw.y, bw.w, bw.h, 5);
        g.endFill();
        // Crack lines based on damage
        g.lineStyle(2, 0xffffff, 0.85);
        g.moveTo(bw.x + bw.w * 0.2, bw.y + bw.h * 0.25);
        g.lineTo(bw.x + bw.w * 0.55, bw.y + bw.h * 0.55);
        g.lineTo(bw.x + bw.w * 0.8, bw.y + bw.h * 0.3);
        g.lineStyle(0);
      }

      // 7 Rest Benches
      for (const b of this.benches) {
        const isCurrent = b.id === this.activeBenchId;
        g.beginFill(isCurrent ? 0xffdf78 : 0x8ae8ff, isCurrent ? 0.32 : 0.18);
        g.drawCircle(b.x + b.w / 2, b.y - 20, 46);
        g.endFill();
        g.beginFill(0x573b2c);
        g.drawRect(b.x + 8, b.y + 14, 8, b.h - 14);
        g.drawRect(b.x + b.w - 16, b.y + 14, 8, b.h - 14);
        g.drawRect(b.x + b.w / 2 - 2, b.y - 38, 4, 38);
        g.endFill();
        g.beginFill(isCurrent ? 0xffcf5c : 0xd6a46b);
        g.lineStyle(2, 0x3b261c, 1);
        g.drawRoundedRect(b.x, b.y + 10, b.w, 9, 3);
        g.drawRoundedRect(b.x + 4, b.y - 4, b.w - 8, 7, 3);
        g.endFill();
        g.lineStyle(0);
        g.beginFill(isCurrent ? 0xfff4a8 : 0xbef5ff);
        g.drawCircle(b.x + b.w / 2, b.y - 42, 7);
        g.endFill();
      }

      if (this.benchPrompt) {
        if (nearbyBench) {
          this.benchPrompt.visible = true;
          this.benchPrompt.text = playerSitting ? '休息中 · 按 ←/→/Z 起身' : `[↑] 坐下休息 (${nearbyBench.name})`;
          this.benchPrompt.position.set(nearbyBench.x + nearbyBench.w / 2, nearbyBench.y - 54 + Math.sin(time * 4) * 3);
        } else {
          this.benchPrompt.visible = false;
        }
      }

      for (const h of this.hazards) {
        g.beginFill(0x4b2680); g.drawRect(h.x, h.y + 10, h.w, h.h - 10); g.endFill();
        g.beginFill(0xc66eff);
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
          g.beginFill(0x52d8ff, 0.35 * pulse); g.lineStyle(3, 0x8ef5ff, pulse);
          g.drawRect(gt.x, gt.y, gt.w, gt.h); g.endFill(); g.lineStyle(0);
        }
      }

      if (this.bossGateLocked) {
        const gt = this.bossGate;
        const pulse = 0.7 + 0.3 * Math.sin(time * 6);
        g.beginFill(0x3a186e, 0.85); g.lineStyle(3, 0x7ef5ff, pulse);
        g.drawRect(gt.x, gt.y, gt.w, gt.h); g.endFill(); g.lineStyle(0);
      }
    }

    getSolidRects() {
      const list = this.solids.slice();
      for (const bw of this.breakableWalls) {
        if (!bw.broken) list.push(bw);
      }
      for (const a of this.arenas) {
        if (a.active) { for (const gt of a.gates) list.push(gt); }
      }
      if (this.bossGateLocked) list.push(this.bossGate);
      return list;
    }

    getOneWayPlatforms() {
      return this.oneWays.concat(this.movingPlatforms);
    }

    getHazards() { return this.hazards; }

    getNearbyBench(playerRect) {
      const expanded = { x: playerRect.x - 16, y: playerRect.y - 10, w: playerRect.w + 32, h: playerRect.h + 16 };
      for (const b of this.benches) { if (SG.rectsOverlap(expanded, b)) return b; }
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
        if (x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h) {
          r.discovered = true;
          return r;
        }
      }
      return this.rooms[0];
    }
  }

  SG.Level = Level;
})(window);
