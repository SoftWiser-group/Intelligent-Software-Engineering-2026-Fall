(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Level {
    constructor() {
      this.worldW = SG.CONST.WORLD_W;
      this.worldH = SG.CONST.WORLD_H;
      this.bossGateLocked = false;
      this.activeBenchId = 'bench_start';

      // === 9 Interconnected Box-Garden Rooms (used for Tab Map & Zone Banners) ===
      this.rooms = [
        { id: 'R1', name: '晨曦圣坛', x: 0, y: 820, w: 1300, h: 700, type: 'normal', discovered: true },
        { id: 'R2', name: '翡翠回廊', x: 1300, y: 820, w: 1350, h: 700, type: 'normal', discovered: false },
        { id: 'R3', name: '晶辉地穴', x: 800, y: 1520, w: 1850, h: 760, type: 'normal', discovered: false },
        { id: 'R4', name: '浮空风廊', x: 350, y: 140, w: 1500, h: 680, type: 'normal', discovered: false },
        { id: 'R5', name: '苍穹尖塔', x: 1850, y: 140, w: 1800, h: 680, type: 'normal', discovered: false },
        { id: 'R6', name: '试炼斗技场Ⅰ · 晶石厅', x: 2650, y: 820, w: 1000, h: 700, type: 'arena', discovered: false },
        { id: 'R7', name: '星辉长桥', x: 3650, y: 780, w: 1030, h: 740, type: 'normal', discovered: false },
        { id: 'R8', name: '试炼斗技场Ⅱ · 虚空前庭', x: 3650, y: 1520, w: 1030, h: 760, type: 'arena', discovered: false },
        { id: 'R9', name: '虚空圣殿 · 虚空掠夺者', x: 4680, y: 1480, w: 1670, h: 800, type: 'boss', discovered: false }
      ];

      // === 5 Repeatable Sit-Down Rest Benches (Press ↑ to sit & full heal anytime!) ===
      this.benches = [
        { id: 'bench_start', name: '晨曦长椅', x: 250, y: 1362, w: 74, h: 38, respawnX: 270, respawnY: 1345 },
        { id: 'bench_depths', name: '晶辉长椅', x: 1050, y: 2142, w: 74, h: 38, respawnX: 1070, respawnY: 2125 },
        { id: 'bench_spire', name: '苍穹长椅', x: 2320, y: 662, w: 74, h: 38, respawnX: 2340, respawnY: 645 },
        { id: 'bench_bridge', name: '星辉长椅', x: 3880, y: 1362, w: 74, h: 38, respawnX: 3900, respawnY: 1345 },
        { id: 'bench_boss', name: '圣殿前长椅', x: 4770, y: 2172, w: 74, h: 38, respawnX: 4790, respawnY: 2155 }
      ];

      // === Solid World Geometry (Interconnected Multi-Floor Box-Garden) ===
      this.solids = [
        // Outer World Enclosure (deep padding so player-centered camera has no empty cutoffs)
        { x: -720, y: -500, w: 740, h: 3600, kind: 'stone' },    // Far West Wall
        { x: 6320, y: -500, w: 850, h: 3600, kind: 'astral' },   // Far East Wall (Boss East Wall)
        { x: -720, y: -460, w: 7800, h: 600, kind: 'stone' },    // Sky Ceiling (y=140)
        { x: -720, y: 2280, w: 7800, h: 720, kind: 'stone' },    // Deep Bedrock Floor

        // --- R1 · 晨曦圣坛 (x: 0..1300, y: 820..1520) ---
        { x: 0, y: 1400, w: 1300, h: 140, kind: 'moss' },        // R1 Main Floor
        { x: 0, y: 1540, w: 800, h: 740, kind: 'stone' },        // Solid foundation west of R3
        { x: 0, y: 790, w: 920, h: 55, kind: 'stone' },          // R1 Ceiling (open shaft x: 920..1120 -> R4)
        { x: 1120, y: 790, w: 940, h: 55, kind: 'stone' },       // Ceiling between R1/R2 & R4/R5 (open shaft x: 2060..2260 -> R5)
        { x: 520, y: 1290, w: 150, h: 110, kind: 'stone' },      // R1 Stepping Pillar

        // --- R4 · 浮空风廊 (Upper Left, x: 350..1850, y: 140..820) ---
        { x: 0, y: 140, w: 360, h: 650, kind: 'stone' },         // West bound of R4
        { x: 480, y: 660, w: 280, h: 42, kind: 'moss' },
        { x: 1220, y: 580, w: 260, h: 42, kind: 'moss' },
        { x: 1620, y: 470, w: 240, h: 42, kind: 'moss' },

        // --- R5 · 苍穹尖塔 (Upper Mid, x: 1850..3650, y: 140..820) ---
        { x: 2260, y: 700, w: 460, h: 145, kind: 'moss' },       // Bench #3 Platform + R2/R6 Ceiling divider
        { x: 2720, y: 790, w: 700, h: 55, kind: 'stone' },       // Ceiling above Arena #1 (R6), open descent x: 3420..3650 -> R7
        { x: 2860, y: 340, w: 68, h: 320, kind: 'tower' },       // Wall-jump spire left
        { x: 3110, y: 240, w: 68, h: 370, kind: 'tower' },       // Wall-jump spire right
        { x: 3650, y: 140, w: 1050, h: 640, kind: 'stone' },     // Upper East cliff above R7

        // --- R2 · 翡翠回廊 (Mid, x: 1300..2650, y: 820..1520) ---
        { x: 1300, y: 1400, w: 280, h: 140, kind: 'moss' },      // Floor west of Down-Shaft (open shaft x: 1580..1780 -> R3)
        { x: 1780, y: 1400, w: 620, h: 140, kind: 'moss' },      // Mid R2 Floor (open East-Shaft x: 2400..2580 -> R3)
        { x: 2580, y: 1400, w: 100, h: 140, kind: 'stone' },     // Threshold into Arena #1
        { x: 1920, y: 1230, w: 66, h: 170, kind: 'tower' },      // Climbable central pillar in R2

        // --- R3 · 晶辉地穴 (Lower Wing, x: 800..2650, y: 1520..2280) ---
        { x: 800, y: 2180, w: 540, h: 100, kind: 'moss' },       // Bench #2 floor
        { x: 1520, y: 2120, w: 340, h: 160, kind: 'stone' },     // Mid crystal island
        { x: 2080, y: 2160, w: 570, h: 120, kind: 'stone' },     // East floor leading to climb shaft
        { x: 2650, y: 1540, w: 1000, h: 740, kind: 'stone' },    // Solid bedrock between R3 and R8 (under Arena #1)

        // --- R6 · 试炼斗技场Ⅰ (Arena #1, x: 2650..3650, y: 820..1520) ---
        { x: 2680, y: 1400, w: 970, h: 140, kind: 'stone' },     // Flat Arena #1 Floor
        { x: 2650, y: 845, w: 32, h: 355, kind: 'stone' },       // Arena #1 West upper lintel (door y: 1200..1400)
        { x: 3620, y: 845, w: 32, h: 355, kind: 'stone' },       // Arena #1 East upper lintel (door y: 1200..1400)

        // --- R7 · 星辉长桥 (x: 3650..4680, y: 780..1520) ---
        { x: 3650, y: 1400, w: 670, h: 140, kind: 'moss' },      // Bench #4 floor (open descent shaft x: 4320..4620 -> R8)
        { x: 4620, y: 780, w: 60, h: 760, kind: 'stone' },       // East wall of R7
        { x: 4680, y: 780, w: 1640, h: 720, kind: 'astral' },    // Solid temple roof above Boss Sanctum (y=1500)

        // --- R8 · 试炼斗技场Ⅱ (Arena #2, x: 3650..4680, y: 1520..2280) ---
        { x: 3650, y: 2210, w: 1030, h: 70, kind: 'stone' },     // Flat Arena #2 Floor
        { x: 4648, y: 1520, w: 32, h: 490, kind: 'stone' },      // Arena #2 East upper lintel (door y: 2010..2210)

        // --- R9 · 虚空圣殿 & 虚空掠夺者 Boss 房 (x: 4680..6320, y: 1500..2280) ---
        { x: 4680, y: 2210, w: 1640, h: 70, kind: 'astral' },    // Boss Approach + Boss Arena Floor
        { x: 4950, y: 1500, w: 34, h: 500, kind: 'astral' }      // Boss Gate upper lintel (door y: 2000..2210)
      ];

      // Dynamic Boss Gate (locks when player crosses x > BOSS_TRIGGER_X inside R9)
      this.bossGate = { x: 4950, y: 2000, w: 34, h: 210, kind: 'gate' };

      // === Two Multi-Wave Arena Gauntlet Rooms ===
      this.arenas = [
        {
          id: 'arena_1',
          name: '试炼斗技场Ⅰ · 晶石厅',
          triggerRect: { x: 2770, y: 900, w: 760, h: 490 },
          gates: [
            { x: 2650, y: 1200, w: 32, h: 200, kind: 'arenaGate' },
            { x: 3620, y: 1200, w: 32, h: 200, kind: 'arenaGate' }
          ],
          waves: [
            [
              { type: 'walker', x: 2880, y: 1340, minX: 2700, maxX: 3590 },
              { type: 'walker', x: 3420, y: 1340, minX: 2700, maxX: 3590 },
              { type: 'swooper', x: 3150, y: 1040 }
            ],
            [
              { type: 'spitter', x: 2820, y: 1340, minX: 2700, maxX: 3590 },
              { type: 'spitter', x: 3460, y: 1340, minX: 2700, maxX: 3590 },
              { type: 'swooper', x: 3000, y: 1020 },
              { type: 'swooper', x: 3300, y: 1020 }
            ],
            [
              { type: 'walker', x: 3150, y: 1340, minX: 2700, maxX: 3590 },
              { type: 'shooter', x: 2900, y: 1060 },
              { type: 'shooter', x: 3400, y: 1060 }
            ]
          ],
          active: false,
          cleared: false,
          currentWave: 0
        },
        {
          id: 'arena_2',
          name: '试炼斗技场Ⅱ · 虚空前庭',
          triggerRect: { x: 3740, y: 1680, w: 820, h: 520 },
          gates: [
            { x: 4320, y: 1520, w: 300, h: 28, kind: 'arenaGate' },
            { x: 4648, y: 2010, w: 32, h: 200, kind: 'arenaGate' }
          ],
          waves: [
            [
              { type: 'walker', x: 3860, y: 2150, minX: 3680, maxX: 4610 },
              { type: 'spitter', x: 4460, y: 2150, minX: 3680, maxX: 4610 },
              { type: 'swooper', x: 4160, y: 1800 }
            ],
            [
              { type: 'walker', x: 3820, y: 2150, minX: 3680, maxX: 4610 },
              { type: 'walker', x: 4480, y: 2150, minX: 3680, maxX: 4610 },
              { type: 'shooter', x: 3960, y: 1820 },
              { type: 'shooter', x: 4360, y: 1820 }
            ],
            [
              { type: 'spitter', x: 3800, y: 2150, minX: 3680, maxX: 4610 },
              { type: 'walker', x: 4180, y: 2150, minX: 3680, maxX: 4610 },
              { type: 'swooper', x: 3980, y: 1760 },
              { type: 'shooter', x: 4420, y: 1800 }
            ]
          ],
          active: false,
          cleared: false,
          currentWave: 0
        }
      ];

      // === One-Way Jump-Through Platforms (ensuring every vertical shaft & high ledge is super smooth) ===
      this.oneWays = [
        // R1 & Up-Shaft to R4
        { x: 760, y: 1240, w: 160, h: 16 },
        { x: 930, y: 1100, w: 160, h: 16 },
        { x: 930, y: 940, w: 160, h: 16 },
        { x: 930, y: 780, w: 160, h: 16 },
        // R4 Sky Terraces
        { x: 840, y: 590, w: 170, h: 16 },
        { x: 1020, y: 460, w: 170, h: 16 },
        { x: 1480, y: 400, w: 140, h: 16 },
        // R2 & Up-Shaft to R5 + Down-Shaft to R3
        { x: 1420, y: 1250, w: 150, h: 16 },
        { x: 1600, y: 1560, w: 160, h: 16 },
        { x: 1600, y: 1740, w: 160, h: 16 },
        { x: 1600, y: 1920, w: 160, h: 16 },
        { x: 2070, y: 1240, w: 160, h: 16 },
        { x: 2070, y: 1060, w: 160, h: 16 },
        { x: 2070, y: 880, w: 160, h: 16 },
        { x: 2070, y: 720, w: 160, h: 16 },
        // R3 Crystal Depths & East Climb Shaft
        { x: 1360, y: 2060, w: 130, h: 16 },
        { x: 1890, y: 2040, w: 150, h: 16 },
        { x: 2410, y: 1980, w: 150, h: 16 },
        { x: 2410, y: 1800, w: 150, h: 16 },
        { x: 2410, y: 1620, w: 150, h: 16 },
        // R5 Spire & Descent to R7
        { x: 2945, y: 540, w: 150, h: 16 },
        { x: 2945, y: 380, w: 150, h: 16 },
        { x: 3250, y: 560, w: 170, h: 16 },
        { x: 3440, y: 920, w: 170, h: 16 },
        { x: 3440, y: 1120, w: 170, h: 16 },
        // Arena #1 perches
        { x: 2880, y: 1230, w: 160, h: 16 },
        { x: 3280, y: 1230, w: 160, h: 16 },
        // R7 & Descent to Arena #2
        { x: 4080, y: 1220, w: 170, h: 16 },
        { x: 4360, y: 1640, w: 180, h: 16 },
        { x: 4360, y: 1840, w: 180, h: 16 },
        { x: 4360, y: 2030, w: 180, h: 16 },
        // Arena #2 perches
        { x: 3850, y: 2030, w: 160, h: 16 },
        { x: 4160, y: 1930, w: 160, h: 16 },
        // Boss Room perches
        { x: 5160, y: 2040, w: 160, h: 16 },
        { x: 6000, y: 2040, w: 160, h: 16 }
      ];

      // Crystal thorn hazards in R3 lower chasm
      this.hazards = [
        { x: 1340, y: 2250, w: 180, h: 30 },
        { x: 1860, y: 2250, w: 220, h: 30 }
      ];

      this.safeSpots = [
        { x: 260, y: 1345 },
        { x: 1060, y: 2125 },
        { x: 1620, y: 2060 },
        { x: 2150, y: 2100 },
        { x: 2340, y: 645 },
        { x: 3900, y: 1345 },
        { x: 4790, y: 2155 }
      ];

      this.tablets = [
        { x: 370, y: 1330, line1: '← → 移动 · Tab 查看大地图', line2: '长椅旁按 ↑ 可反复坐下回满血' },
        { x: 760, y: 1330, line1: 'Z 跳/二段跳/长按滑翔', line2: 'X 挥剑 · 左Shift 冲刺 · C 回3血' },
        { x: 1820, y: 1330, line1: '↑ 苍穹尖塔   ↓ 晶辉地穴', line2: '→ 试炼斗技场Ⅰ (多波连战)' }
      ];

      // World exploration enemies (outside arena wave spawns)
      this.enemySpawns = [
        // R1
        { type: 'walker', x: 700, y: 1345, minX: 675, maxX: 1180 },
        // R2
        { type: 'walker', x: 2080, y: 1345, minX: 1995, maxX: 2380 },
        { type: 'swooper', x: 1660, y: 1080 },
        // R3 (Crystal Depths)
        { type: 'spitter', x: 1660, y: 2060, minX: 1535, maxX: 1830 },
        { type: 'walker', x: 2240, y: 2100, minX: 2095, maxX: 2450 },
        { type: 'shooter', x: 1450, y: 1860 },
        // R4 (Skywind Terrace)
        { type: 'swooper', x: 1020, y: 380 },
        { type: 'spitter', x: 1320, y: 520, minX: 1230, maxX: 1450 },
        // R5 (Azure Spire)
        { type: 'shooter', x: 2740, y: 420 },
        { type: 'swooper', x: 3260, y: 360 },
        // R7 (Starlight Bridge)
        { type: 'walker', x: 4100, y: 1345, minX: 3960, maxX: 4300 },
        { type: 'shooter', x: 4160, y: 1020 }
      ];

      this.bgContainer = new PIXI.Container();
      this.worldContainer = new PIXI.Container();
      this.dynamicGfx = new PIXI.Graphics();
      this.benchPrompt = null;
      this.bgSkyTiling = null;
      this.bgBossTiling = null;
      this.phase3Overlay = null;
    }

    resetDynamicState() {
      this.bossGateLocked = false;
      this.activeBenchId = 'bench_start';
      for (const a of this.arenas) {
        a.active = false;
        a.cleared = false;
        a.currentWave = 0;
      }
      for (const r of this.rooms) {
        r.discovered = r.id === 'R1';
      }
    }

    buildPixi(assets) {
      const W = SG.CONST.VIEW_W;
      const H = SG.CONST.VIEW_H;

      const skyTex = assets.textures.bg_sky || PIXI.Texture.EMPTY;
      this.bgSkyTiling = new PIXI.TilingSprite(skyTex, W, H);
      if (skyTex && skyTex.width > 1) {
        const s = Math.max(W / skyTex.width, H / skyTex.height);
        this.bgSkyTiling.tileScale.set(s, s);
      }
      this.bgContainer.addChild(this.bgSkyTiling);

      const bossTex = assets.textures.bg_boss || PIXI.Texture.EMPTY;
      this.bgBossTiling = new PIXI.TilingSprite(bossTex, W, H);
      if (bossTex && bossTex.width > 1) {
        const s = Math.max(W / bossTex.width, H / bossTex.height);
        this.bgBossTiling.tileScale.set(s, s);
      }
      this.bgBossTiling.alpha = 0;
      this.bgContainer.addChild(this.bgBossTiling);

      this.phase3Overlay = new PIXI.Graphics();
      this.bgContainer.addChild(this.phase3Overlay);

      const stoneTex = assets.textures.tile_stone || PIXI.Texture.EMPTY;
      for (const s of this.solids) {
        if (stoneTex && stoneTex.width > 1) {
          const ts = new PIXI.TilingSprite(stoneTex, s.w, s.h);
          ts.position.set(s.x, s.y);
          ts.tileScale.set(0.35, 0.35);
          ts.tint = s.kind === 'astral' ? 0xd2c8ff : s.kind === 'moss' ? 0xf5fff9 : 0xedf4ff;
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
        edge.drawRect(s.x, s.y, s.w, 7);
        edge.endFill();
        edge.lineStyle(2, 0x2d4166, 0.5);
        edge.drawRect(s.x + 1, s.y + 1, s.w - 2, s.h - 2);
        this.worldContainer.addChild(edge);
      }

      for (const p of this.oneWays) {
        const g = new PIXI.Graphics();
        g.beginFill(0xe8f2ff);
        g.lineStyle(2, 0x4b70a8, 0.9);
        g.drawRoundedRect(p.x, p.y, p.w, p.h, 4);
        g.endFill();
        g.beginFill(0x4ad192);
        g.drawRect(p.x + 2, p.y, p.w - 4, 4);
        g.endFill();
        this.worldContainer.addChild(g);
      }

      for (const t of this.tablets) {
        const tg = new PIXI.Graphics();
        tg.beginFill(0xffffff, 0.9);
        tg.lineStyle(2, 0x5c94d9, 0.95);
        tg.drawRoundedRect(t.x - 10, t.y - 6, 198, 56, 9);
        tg.endFill();
        this.worldContainer.addChild(tg);
        if (PIXI.Text) {
          const txt1 = new PIXI.Text(t.line1, {
            fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif',
            fontSize: 12,
            fontWeight: 'bold',
            fill: 0x1b335c
          });
          txt1.position.set(t.x, t.y + 4);
          this.worldContainer.addChild(txt1);
          const txt2 = new PIXI.Text(t.line2, {
            fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif',
            fontSize: 11,
            fill: 0x3d5b8a
          });
          txt2.position.set(t.x, t.y + 24);
          this.worldContainer.addChild(txt2);
        }
      }

      this.worldContainer.addChild(this.dynamicGfx);

      if (PIXI.Text) {
        this.benchPrompt = new PIXI.Text('[↑] 坐下休息', {
          fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif',
          fontSize: 13,
          fontWeight: 'bold',
          fill: 0xfff8d6,
          stroke: 0x1b2c4d,
          strokeThickness: 4
        });
        this.benchPrompt.anchor.set(0.5, 1);
        this.benchPrompt.visible = false;
        this.worldContainer.addChild(this.benchPrompt);
      }
    }

    updatePixi(camX, camY, time, bossPhase, nearbyBench, playerSitting) {
      if (this.bgSkyTiling) {
        this.bgSkyTiling.tilePosition.x = -camX * 0.22;
        this.bgSkyTiling.tilePosition.y = -camY * 0.1;
      }
      if (this.bgBossTiling) {
        const inBossArea = camX > 4100 && camY > 1100 ? SG.clamp((camX - 4100) / 550, 0, 1) : 0;
        this.bgBossTiling.alpha = inBossArea;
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

      const g = this.dynamicGfx;
      g.clear();

      // Render all 5 Rest Benches
      for (const b of this.benches) {
        const isCurrent = b.id === this.activeBenchId;
        g.beginFill(isCurrent ? 0xffdf78 : 0x8ae8ff, isCurrent ? 0.3 : 0.18);
        g.drawCircle(b.x + b.w / 2, b.y - 20, 44);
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

      // Crystal thorn hazards
      for (const h of this.hazards) {
        g.beginFill(0x4b2680);
        g.drawRect(h.x, h.y + 10, h.w, h.h - 10);
        g.endFill();
        g.beginFill(0xc66eff);
        for (let tx = 0; tx < h.w; tx += 18) {
          const tip = h.y - 5 + Math.sin(time * 4 + tx) * 2.5;
          g.moveTo(h.x + tx, h.y + 14);
          g.lineTo(h.x + tx + 9, tip);
          g.lineTo(h.x + tx + 18, h.y + 14);
          g.closePath();
        }
        g.endFill();
      }

      // Active Arena Barriers
      for (const a of this.arenas) {
        if (!a.active) continue;
        const pulse = 0.72 + 0.28 * Math.sin(time * 7);
        for (const gt of a.gates) {
          g.beginFill(0x52d8ff, 0.35 * pulse);
          g.lineStyle(3, 0x8ef5ff, pulse);
          g.drawRect(gt.x, gt.y, gt.w, gt.h);
          g.endFill();
          g.lineStyle(0);
        }
      }

      // Boss Gate when locked
      if (this.bossGateLocked) {
        const gt = this.bossGate;
        const pulse = 0.7 + 0.3 * Math.sin(time * 6);
        g.beginFill(0x3a186e, 0.85);
        g.lineStyle(3, 0x7ef5ff, pulse);
        g.drawRect(gt.x, gt.y, gt.w, gt.h);
        g.endFill();
        g.lineStyle(0);
      }
    }

    getSolidRects() {
      const list = this.solids.slice();
      for (const a of this.arenas) {
        if (a.active) {
          for (const gt of a.gates) list.push(gt);
        }
      }
      if (this.bossGateLocked) list.push(this.bossGate);
      return list;
    }

    getOneWayPlatforms() { return this.oneWays; }
    getHazards() { return this.hazards; }

    getNearbyBench(playerRect) {
      const expanded = {
        x: playerRect.x - 16,
        y: playerRect.y - 10,
        w: playerRect.w + 32,
        h: playerRect.h + 16
      };
      for (const b of this.benches) {
        if (SG.rectsOverlap(expanded, b)) return b;
      }
      return null;
    }

    getNearestSafeSpot(x, y) {
      let best = this.safeSpots[0];
      let bestDist = Math.hypot(x - best.x, y - best.y);
      for (const s of this.safeSpots) {
        const d = Math.hypot(x - s.x, y - s.y);
        if (d < bestDist) {
          bestDist = d;
          best = s;
        }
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
