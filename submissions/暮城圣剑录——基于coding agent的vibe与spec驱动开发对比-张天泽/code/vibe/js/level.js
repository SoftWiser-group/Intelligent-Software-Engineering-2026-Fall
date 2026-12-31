(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Level {
    constructor() {
      this.worldW = SG.CONST.WORLD_W;
      this.worldH = SG.CONST.WORLD_H;
      this.bossGateLocked = false;
      this.activeBenchId = 'bench_start';

      this.rooms = [
        { id: 'R1', name: '暮光古镇 · 守夜长街', x: 0, y: 860, w: 1350, h: 760, type: 'normal', discovered: true },
        { id: 'R2', name: '钟楼石径', x: 1350, y: 860, w: 1400, h: 760, type: 'normal', discovered: false },
        { id: 'R3', name: '血月墓窟', x: 700, y: 1620, w: 2050, h: 940, type: 'cavern', discovered: false },
        { id: 'R4', name: '苍穹悬崖', x: 300, y: 140, w: 1550, h: 720, type: 'sky', discovered: false },
        { id: 'R5', name: '风蚀古塔', x: 1850, y: 140, w: 1800, h: 720, type: 'sky', discovered: false },
        { id: 'R6', name: '试炼结界Ⅰ · 古堡回廊', x: 2750, y: 860, w: 1000, h: 760, type: 'arena', discovered: false },
        { id: 'R7', name: '旧桥驿道', x: 3750, y: 860, w: 1200, h: 760, type: 'normal', discovered: false },
        { id: 'R8', name: '圣堂外庭', x: 4950, y: 860, w: 1100, h: 760, type: 'normal', discovered: false },
        { id: 'R9', name: '试炼结界Ⅱ · 暗夜大厅', x: 3750, y: 1620, w: 1200, h: 940, type: 'arena', discovered: false },
        { id: 'R10', name: '圣光云台', x: 3650, y: 140, w: 1700, h: 720, type: 'sky', discovered: false },
        { id: 'R11', name: '血月古道', x: 4950, y: 1620, w: 1090, h: 940, type: 'cavern', discovered: false },
        { id: 'R12', name: '血月圣堂 · 虚空掠夺者', x: 6040, y: 1600, w: 1420, h: 960, type: 'boss', discovered: false }
      ];

      this.benches = [
        { id: 'bench_start', name: '古镇圣椅', x: 250, y: 1422, w: 74, h: 38, respawnX: 270, respawnY: 1405 },
        { id: 'bench_depths', name: '墓窟圣椅', x: 960, y: 2402, w: 74, h: 38, respawnX: 980, respawnY: 2385 },
        { id: 'bench_spire', name: '古塔圣椅', x: 2320, y: 662, w: 74, h: 38, respawnX: 2340, respawnY: 645 },
        { id: 'bench_falls', name: '旧桥圣椅', x: 3920, y: 1422, w: 74, h: 38, respawnX: 3940, respawnY: 1405 },
        { id: 'bench_sakura', name: '外庭圣椅', x: 5220, y: 1422, w: 74, h: 38, respawnX: 5240, respawnY: 1405 },
        { id: 'bench_star', name: '云台圣椅', x: 4220, y: 662, w: 74, h: 38, respawnX: 4240, respawnY: 645 },
        { id: 'bench_boss', name: '圣堂前圣椅', x: 5840, y: 2442, w: 74, h: 38, respawnX: 5860, respawnY: 2425 }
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
        { x: 2080, y: 2420, w: 670, h: 140, kind: 'moss' },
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
        { id: 'brk_shortcut_r8', x: 5530, y: 1580, w: 200, h: 36, hp: 3, maxHp: 3, broken: false, label: '裂纹古石封板 (通往圣堂前厅)' },
        { id: 'brk_cavern_r3', x: 1860, y: 2260, w: 34, h: 160, hp: 3, maxHp: 3, broken: false, label: '墓窟风化砖墙' }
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
          name: '试炼结界Ⅰ · 古堡回廊',
          triggerRect: { x: 2860, y: 940, w: 780, h: 510 },
          gates: [
            { x: 2750, y: 1260, w: 32, h: 200, kind: 'arenaGate' },
            { x: 3720, y: 1260, w: 32, h: 200, kind: 'arenaGate' }
          ],
          waves: [
            [
              { type: 'walker', variant: 'ghoul', x: 2940, y: 1400, minX: 2800, maxX: 3690 },
              { type: 'walker', variant: 'skeleton', x: 3500, y: 1400, minX: 2800, maxX: 3690 },
              { type: 'swooper', x: 3250, y: 1090 }
            ],
            [
              { type: 'spitter', x: 2890, y: 1400, minX: 2800, maxX: 3690 },
              { type: 'spitter', x: 3540, y: 1400, minX: 2800, maxX: 3690 },
              { type: 'swooper', x: 3080, y: 1060 },
              { type: 'swooper', x: 3400, y: 1060 }
            ],
            [
              { type: 'walker', variant: 'ghoul', x: 3250, y: 1400, minX: 2800, maxX: 3690 },
              { type: 'shooter', x: 2980, y: 1100 },
              { type: 'shooter', x: 3500, y: 1100 }
            ]
          ],
          active: false, cleared: false, currentWave: 0
        },
        {
          id: 'arena_2',
          name: '试炼结界Ⅱ · 暗夜大厅',
          triggerRect: { x: 3860, y: 1750, w: 960, h: 720 },
          gates: [
            { x: 4210, y: 1620, w: 410, h: 28, kind: 'arenaGate' },
            { x: 4918, y: 2280, w: 32, h: 200, kind: 'arenaGate' }
          ],
          waves: [
            [
              { type: 'walker', variant: 'skeleton', x: 3960, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'spitter', x: 4720, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'swooper', x: 4340, y: 2020 }
            ],
            [
              { type: 'walker', variant: 'ghoul', x: 3920, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'walker', variant: 'skeleton', x: 4740, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'shooter', x: 4120, y: 2040 },
              { type: 'shooter', x: 4580, y: 2040 }
            ],
            [
              { type: 'spitter', x: 3920, y: 2420, minX: 3790, maxX: 4880 },
              { type: 'walker', variant: 'ghoul', x: 4360, y: 2420, minX: 3790, maxX: 4880 },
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

      // Background gothic buildings, trees, columns, arches (rendered softly behind gameplay)
      this.backStructures = [
        // R1 Twilight Gothic Town
        { tex: 'prop_house_b', x: 210, y: 1460, scale: 1.65, tint: 0xd0bcc8 },
        { tex: 'prop_house_c', x: 960, y: 1460, scale: 1.65, tint: 0xcab6c4 },
        // R2 Belltower path
        { tex: 'prop_house_a', x: 1470, y: 1460, scale: 1.55, tint: 0xc8b4c4 },
        { tex: 'prop_house_b', x: 2260, y: 1460, scale: 1.55, tint: 0xc6b2c2 },
        // R7 & R8 Courtyard
        { tex: 'prop_house_a', x: 3920, y: 1460, scale: 1.6, tint: 0xc8b4c4 },
        { tex: 'prop_house_c', x: 4780, y: 1460, scale: 1.55, tint: 0xc6b2c2 },
        { tex: 'prop_house_b', x: 5200, y: 1460, scale: 1.65, tint: 0xc4b0c6 },
        { tex: 'prop_church_arch', x: 5890, y: 1460, scale: 2.3, tint: 0xdad0e8 },
        // R3 Blood-Moon Cemetery gnarled trees & pillars
        { tex: 'prop_cem_tree_3', x: 860, y: 2440, scale: 1.7, tint: 0xbda6c4 },
        { tex: 'prop_cem_tree_1', x: 1180, y: 2440, scale: 1.55, tint: 0xb69ec0 },
        { tex: 'prop_cem_tree_2', x: 1680, y: 2360, scale: 1.65, tint: 0xb69ec0 },
        { tex: 'prop_cem_tree_3', x: 2350, y: 2420, scale: 1.75, tint: 0xbda6c4 },
        { tex: 'prop_cem_pillar', x: 1520, y: 2360, scale: 1.8, tint: 0xd0c0dc },
        { tex: 'prop_cem_pillar', x: 2140, y: 2420, scale: 1.85, tint: 0xd0c0dc },
        // R6 & R9 Arena rooms use dedicated cohesive panoramic backdrops (kept unobstructed in center)
        { tex: 'prop_wagon', x: 465, y: 1460, scale: 1.5, tint: 0xd8c6d6 },
        // R11 Crypt approach
        { tex: 'prop_cem_tree_2', x: 5180, y: 2480, scale: 1.75, tint: 0xb8a2ca },
        { tex: 'prop_church_niche', x: 5620, y: 2480, scale: 2.25, tint: 0xe0d6f0 },
        { tex: 'prop_church_arch', x: 5940, y: 2480, scale: 2.4, tint: 0xe2d8f4 },
        // R12 Boss Sanctum: towering cathedral columns & ornate candle balustrades
        { tex: 'prop_church_column', x: 6160, y: 2480, scale: 2.6, tint: 0xd2c4ea },
        { tex: 'prop_church_column', x: 6740, y: 2480, scale: 2.6, tint: 0xc4b6dc },
        { tex: 'prop_church_column', x: 7320, y: 2480, scale: 2.6, tint: 0xd2c4ea },
        { tex: 'prop_balustrade', x: 6360, y: 2480, scale: 1.65, tint: 0xded4ee },
        { tex: 'prop_balustrade', x: 6560, y: 2480, scale: 1.65, tint: 0xded4ee },
        { tex: 'prop_balustrade', x: 6920, y: 2480, scale: 1.65, tint: 0xded4ee },
        { tex: 'prop_balustrade', x: 7120, y: 2480, scale: 1.65, tint: 0xded4ee },
        // Sky cliffs ruins
        { tex: 'prop_cem_pillar', x: 520, y: 680, scale: 1.7, tint: 0xdce4f0 },
        { tex: 'prop_house_a', x: 2560, y: 700, scale: 1.45, tint: 0xe4e0ec },
        { tex: 'prop_cem_pillar', x: 3920, y: 700, scale: 1.8, tint: 0xe0e6f4 },
        { tex: 'prop_cem_pillar', x: 4380, y: 700, scale: 1.8, tint: 0xe0e6f4 }
      ];

      // Foreground/midground props & flickering lamps
      this.props = [
        // Street lamps with glowing warm halos
        { kind: 'lamp', x: 350, y: 1460 },
        { kind: 'lamp', x: 1180, y: 1460 },
        { kind: 'lamp', x: 1430, y: 1460 },
        { kind: 'lamp', x: 2410, y: 1460 },
        { kind: 'lamp', x: 2440, y: 700 },
        { kind: 'lamp', x: 3840, y: 1460 },
        { kind: 'lamp', x: 5340, y: 1460 },
        { kind: 'lamp', x: 5750, y: 2480 },
        // Boss arena candle halos along balustrades & columns
        { kind: 'candle', x: 6416, y: 2400 },
        { kind: 'candle', x: 6616, y: 2400 },
        { kind: 'candle', x: 6976, y: 2400 },
        { kind: 'candle', x: 7176, y: 2400 },
        { kind: 'candle', x: 2940, y: 1390 },
        { kind: 'candle', x: 3560, y: 1390 },
        { kind: 'candle', x: 4000, y: 2410 },
        { kind: 'candle', x: 4700, y: 2410 },
        // Town dressing (shifted slightly from merchant corner at x=425)
        { kind: 'sprite', tex: 'prop_barrel', x: 518, y: 1460, scale: 1.5 },
        { kind: 'sprite', tex: 'prop_crate_stack', x: 565, y: 1460, scale: 1.35 },
        { kind: 'sprite', tex: 'prop_well', x: 1100, y: 1460, scale: 1.45 },
        { kind: 'sprite', tex: 'prop_wagon', x: 2180, y: 1460, scale: 1.45 },
        { kind: 'sprite', tex: 'prop_crate', x: 1560, y: 1460, scale: 1.45 },
        { kind: 'sprite', tex: 'prop_barrel', x: 4060, y: 1460, scale: 1.5 },
        { kind: 'sprite', tex: 'prop_crate_stack', x: 4120, y: 1460, scale: 1.35 },
        { kind: 'sprite', tex: 'prop_well', x: 5440, y: 1460, scale: 1.45 },
        { kind: 'sprite', tex: 'prop_crate', x: 2630, y: 700, scale: 1.35 },
        // Cemetery / Crypt statues, headstones, bushes
        { kind: 'sprite', tex: 'prop_cem_statue', x: 800, y: 2440, scale: 1.65 },
        { kind: 'sprite', tex: 'prop_cem_stone_1', x: 900, y: 2440, scale: 1.5 },
        { kind: 'sprite', tex: 'prop_cem_stone_2', x: 1120, y: 2440, scale: 1.5 },
        { kind: 'sprite', tex: 'prop_cem_bush_large', x: 1210, y: 2440, scale: 1.45 },
        { kind: 'sprite', tex: 'prop_cem_stone_3', x: 1600, y: 2360, scale: 1.5 },
        { kind: 'sprite', tex: 'prop_cem_bush_small', x: 1760, y: 2360, scale: 1.5 },
        { kind: 'sprite', tex: 'prop_cem_statue', x: 2220, y: 2420, scale: 1.65 },
        { kind: 'sprite', tex: 'prop_cem_stone_4', x: 2420, y: 2420, scale: 1.5 },
        { kind: 'sprite', tex: 'prop_cem_statue', x: 5080, y: 2480, scale: 1.75 },
        { kind: 'sprite', tex: 'prop_cem_stone_2', x: 5260, y: 2480, scale: 1.55 },
        { kind: 'sprite', tex: 'prop_cem_stone_1', x: 5500, y: 2480, scale: 1.55 }
      ];

      // Animated peaceful GothicVania villager NPCs resting near town benches
      this.npcDefs = [
        { sheet: 'npc_oldman', x: 196, y: 1460, scale: 1.5, facing: 1, fps: 5 },
        { sheet: 'npc_hatman', x: 1145, y: 1460, scale: 1.48, facing: -1, fps: 4.5 },
        { sheet: 'npc_woman', x: 3870, y: 1460, scale: 1.48, facing: 1, fps: 5.5 },
        { sheet: 'npc_bearded', x: 5165, y: 1460, scale: 1.5, facing: 1, fps: 5 }
      ];

      // Animated GothicVania merchants (marked on parchment map)
      this.merchants = [
        {
          id: 'merchant_town',
          name: '巴伦',
          title: '暮光古镇行商 · 老巴伦',
          greeting: '「长夜漫漫，带几件秘宝与圣药再深入墓窟吧！买下道具后可在圣椅坐下按 E/B 装备。」',
          x: 425, y: 1368, w: 92, h: 92,
          sheet: 'npc_bearded', scale: 1.55, facing: 1, fps: 5,
          stock: ['magnet_stone', 'lucky_dice', 'damage_scroll', 'hp_upgrade', 'mana_upgrade']
        },
        {
          id: 'merchant_crypt',
          name: '乌鸦',
          title: '血月古道秘商 · 乌鸦',
          greeting: '「前方即是虚空掠夺者的血月圣堂……趁金币充裕，强化圣血与秘宝再迎战吧。」',
          x: 5600, y: 2388, w: 92, h: 92,
          sheet: 'npc_oldman', scale: 1.55, facing: -1, fps: 4.5,
          stock: ['lucky_dice', 'damage_scroll', 'magnet_stone', 'hp_upgrade', 'mana_upgrade']
        }
      ];

      this.waterfalls = [
        { x: 1660, y: 1460, w: 92, h: 980 },
        { x: 4290, y: 1460, w: 120, h: 1020 }
      ];

      this.tablets = [
        { x: 295, y: 1298, line1: '←→ 移动 · Tab 舆图 · A 无敌模式', line2: '圣椅↑休息(E 装备) · 商人↑交易' },
        { x: 855, y: 1326, line1: 'Z 跳/二段跳/披风滑翔 · 杀怪掉金币', line2: 'X 圣剑裂空斩 · Shift 瞬步 · C 回3血' },
        { x: 1850, y: 1326, line1: '↑ 苍穹悬崖/古塔   ↓ 血月墓窟', line2: '→ 试炼结界Ⅰ (3波连战)' }
      ];

      this.enemySpawns = [
        { type: 'walker', variant: 'ghoul', x: 720, y: 1405, minX: 695, maxX: 1250 },
        { type: 'walker', variant: 'ghoul', x: 2120, y: 1405, minX: 2040, maxX: 2440 },
        { type: 'swooper', x: 1680, y: 1120 },
        { type: 'spitter', x: 1650, y: 2300, minX: 1500, maxX: 1820 },
        { type: 'walker', variant: 'skeleton', x: 2240, y: 2360, minX: 2100, maxX: 2480 },
        { type: 'shooter', x: 1420, y: 2080 },
        { type: 'swooper', x: 1040, y: 380 },
        { type: 'spitter', x: 1320, y: 520, minX: 1230, maxX: 1450 },
        { type: 'shooter', x: 2740, y: 420 },
        { type: 'swooper', x: 3280, y: 360 },
        { type: 'walker', variant: 'ghoul', x: 4040, y: 1405, minX: 3820, maxX: 4190 },
        { type: 'shooter', x: 4380, y: 1080 },
        { type: 'walker', variant: 'skeleton', x: 5360, y: 1405, minX: 5000, maxX: 5510 },
        { type: 'swooper', x: 4860, y: 420 },
        { type: 'shooter', x: 5220, y: 2180 }
      ];

      this.bgContainer = new PIXI.Container();
      this.worldContainer = new PIXI.Container();
      this.backLayer = new PIXI.Container();
      this.arenaArchContainer = new PIXI.Container();
      this.propContainer = new PIXI.Container();
      this.npcContainer = new PIXI.Container();
      this.glowLayer = new PIXI.Container();
      this.dynamicGfx = new PIXI.Graphics();
      this.moonRaysGfx = new PIXI.Graphics();

      this.movingSprites = [];
      this.springSprites = [];
      this.benchSprites = [];
      this.npcSprites = [];
      this.lightHalos = [];
      this.arenaDecorRefs = [];
      this.playerGlow = null;
      this.benchPrompt = null;
      this.merchantPrompt = null;

      this.bgGroups = {};
      this.bgArena1Tiling = null;
      this.bgArena2Tiling = null;
      this._arena1Blend = 0;
      this._arena2Blend = 0;
      this._activeRoom = this.rooms[0];
      this._activeBiome = 'town';
      this._bgVeilAlpha = 0;
      this._lastBgTime = null;
      this._lastProbePos = null;
      this.bgTransitionVeil = null;
      this.phase3Overlay = null;
    }

    resetDynamicState() {
      this.bossGateLocked = false;
      this.activeBenchId = 'bench_start';
      this._activeRoom = this.rooms[0];
      this._activeBiome = 'town';
      this._bgVeilAlpha = 0;
      this._lastProbePos = null;
      for (const a of this.arenas) { a.active = false; a.cleared = false; a.currentWave = 0; }
      for (const r of this.rooms) { r.discovered = r.id === 'R1'; }
      for (const bw of this.breakableWalls) { bw.broken = false; bw.hp = bw.maxHp; }
    }

    _makeStrip(tex, h, yPos = 0, scaleOverride = null, tint = 0xffffff) {
      const W = SG.CONST.VIEW_W;
      const ts = new PIXI.TilingSprite(tex || PIXI.Texture.EMPTY, W, h);
      ts.position.set(0, yPos);
      ts.tint = tint;
      if (tex && tex.width > 1 && tex.height > 1) {
        const s = scaleOverride !== null ? scaleOverride : h / tex.height;
        ts.tileScale.set(s, s);
      }
      return ts;
    }

    buildPixi(assets) {
      const W = SG.CONST.VIEW_W, H = SG.CONST.VIEW_H;
      const T = assets.textures;

      // === 1. TOWN BIOME (Dusk rose-violet medieval village) ===
      const townGrp = new PIXI.Container();
      const townSky = this._makeStrip(T.bg_town_sky, H, 0, H / 288);
      const townMid = this._makeStrip(T.bg_town_mid, H, 0, H / 288);
      townGrp.addChild(townSky);
      townGrp.addChild(townMid);
      this.bgContainer.addChild(townGrp);
      this.bgGroups.town = { grp: townGrp, layers: [{ ts: townSky, speed: 0.05 }, { ts: townMid, speed: 0.18 }] };

      // === 2. SKY CLIFFS BIOME (Highland sunlit clouds & ocean) ===
      const skyGrp = new PIXI.Container();
      skyGrp.alpha = 0;
      skyGrp.visible = false;
      const skyBase = this._makeStrip(T.bg_sky_sky, H, 0, H / 304, 0xf6ecf8);
      const skySea = this._makeStrip(T.bg_sky_sea, 240, H - 240, 2.5, 0xe8e4f4);
      const skyClouds = this._makeStrip(T.bg_sky_clouds, 520, H - 580, 2.2, 0xfaf0f5);
      const skyGrounds = this._makeStrip(T.bg_sky_grounds, 260, H - 260, 2.36, 0xeadff0);
      skyGrp.addChild(skyBase);
      skyGrp.addChild(skySea);
      skyGrp.addChild(skyClouds);
      skyGrp.addChild(skyGrounds);
      this.bgContainer.addChild(skyGrp);
      this.bgGroups.sky = {
        grp: skyGrp,
        layers: [
          { ts: skyBase, speed: 0.02 },
          { ts: skySea, speed: 0.08 },
          { ts: skyClouds, speed: 0.14 },
          { ts: skyGrounds, speed: 0.24 }
        ]
      };

      // === 3. BLOOD-MOON CEMETERY BIOME (Subterranean crypts R3 / R11) ===
      const cemGrp = new PIXI.Container();
      cemGrp.alpha = 0;
      cemGrp.visible = false;
      const cemBackdrop = new PIXI.Graphics();
      cemBackdrop.beginFill(0x16091e); cemBackdrop.drawRect(0, 0, W, H); cemBackdrop.endFill();
      cemGrp.addChild(cemBackdrop);
      // Centered single Blood Moon sky painting (no duplicate moon seam!)
      let cemMoon = null;
      if (T.bg_cem_sky && T.bg_cem_sky.width > 1) {
        cemMoon = new PIXI.Sprite(T.bg_cem_sky);
        const ms = Math.max(W / T.bg_cem_sky.width, H / T.bg_cem_sky.height);
        cemMoon.scale.set(ms, ms);
        cemMoon.anchor.set(0.5, 0);
        cemMoon.position.set(W / 2, 0);
        cemGrp.addChild(cemMoon);
      }
      const cemMtn = this._makeStrip(T.bg_cem_mountains, 460, H - 460, 2.56);
      const cemYard = this._makeStrip(T.bg_cem_graveyard, 310, H - 310, 2.52);
      cemGrp.addChild(cemMtn);
      cemGrp.addChild(cemYard);
      this.bgContainer.addChild(cemGrp);
      this.bgGroups.cem = { grp: cemGrp, moon: cemMoon, layers: [{ ts: cemMtn, speed: 0.11 }, { ts: cemYard, speed: 0.25 }] };

      // === 4. DEDICATED PANORAMIC TRIAL ARENA BACKDROPS (R6 Castle Gallery & R9 Crypt Hall) ===
      const makeBg = (tex) => {
        const ts = new PIXI.TilingSprite(tex || PIXI.Texture.EMPTY, W, H);
        ts._slackX = 0; ts._slackY = 0;
        if (tex && tex.width > 1) {
          const s = Math.max(W / tex.width, H / tex.height) * 1.22;
          ts.tileScale.set(s, s);
          ts._slackX = tex.width * s - W;
          ts._slackY = tex.height * s - H;
        }
        return ts;
      };
      this.bgArena1Tiling = makeBg(T.bg_arena_castle);
      this.bgArena2Tiling = makeBg(T.bg_arena_crypt);
      this.bgArena1Tiling.alpha = 0;
      this.bgArena1Tiling.visible = false;
      this.bgArena2Tiling.alpha = 0;
      this.bgArena2Tiling.visible = false;
      this.bgContainer.addChild(this.bgArena1Tiling);
      this.bgContainer.addChild(this.bgArena2Tiling);

      // === 5. BOSS CATHEDRAL SANCTUM BIOME (R12) ===
      const chGrp = new PIXI.Container();
      chGrp.alpha = 0;
      chGrp.visible = false;
      const chFill = new PIXI.Graphics();
      chFill.beginFill(0x1e192d); chFill.drawRect(0, 0, W, H); chFill.endFill();
      chGrp.addChild(chFill);
      const chBg = this._makeStrip(T.bg_church, H, 0, H / 256);
      chGrp.addChild(chBg);
      this.bgContainer.addChild(chGrp);
      this.bgGroups.church = { grp: chGrp, layers: [{ ts: chBg, speed: 0.22 }] };

      // Brief dark veil pulse ONLY upon crossing room boundaries (prevents stacking two scene backdrops)
      this.bgTransitionVeil = new PIXI.Graphics();
      this.bgTransitionVeil.beginFill(0x0c0614, 1);
      this.bgTransitionVeil.drawRect(0, 0, W, H);
      this.bgTransitionVeil.endFill();
      this.bgTransitionVeil.alpha = 0;
      this.bgTransitionVeil.visible = false;
      this.bgContainer.addChild(this.bgTransitionVeil);

      // Atmospheric subtle twilight diagonal rays
      if (PIXI.BLEND_MODES) this.moonRaysGfx.blendMode = PIXI.BLEND_MODES.ADD;
      this.bgContainer.addChild(this.moonRaysGfx);

      this.phase3Overlay = new PIXI.Graphics();
      this.bgContainer.addChild(this.phase3Overlay);

      // Soft subterranean shadow transition beneath R1-R2 floor (prevents bright dusk sky & vertical seam under cobbles)
      const subVeil = new PIXI.Graphics();
      subVeil.beginFill(0x160c20, 0.92);
      subVeil.drawRect(690, 1600, 2080, 160);
      subVeil.endFill();
      subVeil.beginFill(0x160c20, 0.52);
      subVeil.drawRect(690, 1760, 2080, 110);
      subVeil.endFill();
      subVeil.beginFill(0x160c20, 0.22);
      subVeil.drawRect(690, 1870, 2080, 90);
      subVeil.endFill();
      this.worldContainer.addChild(subVeil);

      // Background architecture (houses, gnarled trees, cathedral columns, balustrades)
      this.worldContainer.addChild(this.backLayer);
      for (const st of this.backStructures) {
        const tex = T[st.tex];
        if (!tex || tex.width <= 1) continue;
        const sp = new PIXI.Sprite(tex);
        sp.anchor.set(0.5, 1);
        sp.position.set(st.x, st.y + 2);
        sp.scale.set(st.scale, st.scale);
        sp.tint = st.tint || 0xffffff;
        this.backLayer.addChild(sp);
      }

      // World-space Gothic Trial Arena architectural framing behind props
      this.worldContainer.addChild(this.arenaArchContainer);
      this._buildArenaArchitecture(assets);

      // Midground props & animated NPCs / Merchants
      this.worldContainer.addChild(this.propContainer);
      this.worldContainer.addChild(this.npcContainer);

      for (const nd of this.npcDefs) {
        const frames = assets.getFrames(nd.sheet);
        if (!frames || !frames.length || frames[0].width <= 1) continue;
        const sp = new PIXI.Sprite(frames[0]);
        sp.anchor.set(0.5, 1);
        sp.position.set(nd.x, nd.y);
        sp.scale.set(nd.scale * nd.facing, nd.scale);
        sp.tint = 0xe8d8e6;
        this.npcContainer.addChild(sp);
        this.npcSprites.push({ sprite: sp, frames, fps: nd.fps, phase: Math.random() * 5 });
      }

      // === SOLID GEOMETRY WITH AUTHENTIC PIXEL-ART TILESETS ===
      for (const s of this.solids) {
        const isCrypt = s.y >= 2000 && s.x < 4950;
        const isSky = s.y < 800;
        let fillTex = T.tile_castle_brick;
        let tileS = 2.0;
        let tint = 0xffffff;

        if (s.kind === 'astral') {
          fillTex = T.tile_church_stone;
          tileS = 2.0;
          tint = 0xece4f8;
        } else if (s.kind === 'tower') {
          fillTex = T.tile_castle_amber;
          tileS = 1.6;
          tint = 0xf2e4d0;
        } else if (s.kind === 'moss') {
          if (isCrypt) {
            fillTex = T.tile_dungeon_stone;
            tileS = 2.0;
            tint = 0xcab8d4;
          } else {
            fillTex = T.tile_church_stone;
            tileS = 1.65;
            tint = isSky ? 0xaba2b8 : 0x7e6878;
          }
        } else {
          // stone
          fillTex = (s.y >= 1600 || (s.x >= 2740 && s.x <= 4960)) ? T.tile_dungeon_stone : T.tile_castle_brick;
          tileS = 2.0;
          tint = s.y >= 1600 ? 0xd2c4da : 0xb29eb2;
        }

        if (fillTex && fillTex.width > 1) {
          const ts = new PIXI.TilingSprite(fillTex, s.w, s.h);
          ts.position.set(s.x, s.y);
          ts.tileScale.set(tileS, tileS);
          ts.tint = tint;
          this.worldContainer.addChild(ts);
        } else {
          const rect = new PIXI.Graphics();
          rect.beginFill(SG.CONST.COLORS.STONE_FILL);
          rect.drawRect(s.x, s.y, s.w, s.h);
          rect.endFill();
          this.worldContainer.addChild(rect);
        }

        // Crisp pixel-art top floor cap overlay (only for visible walkable surfaces inside world bounds)
        const isWalkableCap = s.y > 0 && s.y < 2540 && s.w <= 3000;
        if (isWalkableCap) {
          if (s.kind === 'astral' && T.tile_church_cap && T.tile_church_cap.width > 1) {
            const cs = 1.25;
            const cap = new PIXI.TilingSprite(T.tile_church_cap, s.w, Math.min(s.h, Math.round(42 * cs)));
            cap.position.set(s.x, s.y - 3);
            cap.tileScale.set(cs, cs);
            this.worldContainer.addChild(cap);
          } else if (s.kind === 'moss' && isCrypt && T.tile_cem_cap && T.tile_cem_cap.width > 1) {
            const cs = 1.45;
            const cap = new PIXI.TilingSprite(T.tile_cem_cap, s.w, Math.min(s.h + 10, Math.round(44 * cs)));
            cap.position.set(s.x, s.y - 12);
            cap.tileScale.set(cs, cs);
            this.worldContainer.addChild(cap);
          } else if (s.kind === 'moss' && T.tile_town_cap && T.tile_town_cap.width > 1) {
            const cs = 1.35;
            const cap = new PIXI.TilingSprite(T.tile_town_cap, s.w, Math.min(s.h + 8, Math.round(48 * cs)));
            cap.position.set(s.x, s.y - 12);
            cap.tileScale.set(cs, cs);
            if (isSky) cap.tint = 0xe8f4dc;
            this.worldContainer.addChild(cap);
          } else if (s.kind === 'stone' && s.h <= 220 && T.tile_dungeon_cap && T.tile_dungeon_cap.width > 1) {
            const cs = 1.35;
            const cap = new PIXI.TilingSprite(T.tile_dungeon_cap, s.w, Math.min(s.h, Math.round(22 * cs)));
            cap.position.set(s.x, s.y);
            cap.tileScale.set(cs, cs);
            this.worldContainer.addChild(cap);
          }
        }

        // Crisp dark outline & top highlight for instant platform readability
        const edge = new PIXI.Graphics();
        if (s.kind === 'tower') {
          edge.beginFill(0xe8be6e, 0.85); edge.drawRect(s.x, s.y, s.w, 3); edge.endFill();
        } else if (s.kind === 'moss' && isSky) {
          edge.beginFill(0x66b842, 0.92); edge.drawRect(s.x, s.y, s.w, 5); edge.endFill();
          edge.beginFill(0xb0e864, 0.85); edge.drawRect(s.x, s.y, s.w, 2); edge.endFill();
        }
        edge.lineStyle(2, 0x160d22, 0.72);
        edge.drawRect(s.x + 1, s.y + 1, s.w - 2, s.h - 2);
        this.worldContainer.addChild(edge);
      }

      // === ONE-WAY TIMBER SCAFFOLD PLATFORMS (GothicVania Town sliced wood) ===
      const woodTop = T.tile_wood_top;
      for (const p of this.oneWays) {
        if (woodTop && woodTop.width > 1) {
          const ts = new PIXI.TilingSprite(woodTop, p.w, 20);
          ts.position.set(p.x, p.y);
          ts.tileScale.set(1.4, 1.4);
          this.worldContainer.addChild(ts);
          const trim = new PIXI.Graphics();
          trim.lineStyle(1.5, 0x1a0f24, 0.9);
          trim.drawRect(p.x, p.y, p.w, 15);
          trim.lineStyle(0);
          trim.beginFill(0xe2b870, 0.72);
          trim.drawRect(p.x + 4, p.y + 1, p.w - 8, 2);
          trim.drawRect(p.x + 8, p.y + 6, 4, 4);
          trim.drawRect(p.x + p.w - 12, p.y + 6, 4, 4);
          trim.endFill();
          this.worldContainer.addChild(trim);
        } else {
          const g = new PIXI.Graphics();
          g.beginFill(0x5a3b30); g.lineStyle(2, 0x1d1224, 1);
          g.drawRect(p.x, p.y, p.w, p.h); g.endFill();
          this.worldContainer.addChild(g);
        }
      }

      // === PROPS & WARM LANTERN / CANDLE HALOS ===
      const glowTex = T.vfx_glow;
      const addHalo = (x, y, size, color, alpha, phase) => {
        if (!glowTex || glowTex.width <= 1) return;
        const gl = new PIXI.Sprite(glowTex);
        gl.anchor.set(0.5, 0.5);
        gl.position.set(x, y);
        gl.width = size; gl.height = size;
        gl.tint = color; gl.alpha = alpha;
        if (PIXI.BLEND_MODES) gl.blendMode = PIXI.BLEND_MODES.ADD;
        this.glowLayer.addChild(gl);
        this.lightHalos.push({ sprite: gl, baseAlpha: alpha, phase });
      };

      for (const pr of this.props) {
        if (pr.kind === 'lamp' && T.prop_street_lamp && T.prop_street_lamp.width > 1) {
          const sp = new PIXI.Sprite(T.prop_street_lamp);
          sp.anchor.set(0.5, 1);
          sp.position.set(pr.x, pr.y + 2);
          sp.scale.set(1.55, 1.55);
          this.propContainer.addChild(sp);
          addHalo(pr.x, pr.y - 128, 190, 0xffd278, 0.42, pr.x * 0.05);
        } else if (pr.kind === 'candle') {
          addHalo(pr.x, pr.y, 120, 0xffae4a, 0.36, pr.x * 0.13);
        } else if (pr.kind === 'sprite' && T[pr.tex] && T[pr.tex].width > 1) {
          const sp = new PIXI.Sprite(T[pr.tex]);
          sp.anchor.set(0.5, 1);
          sp.position.set(pr.x, pr.y + 2);
          sp.scale.set(pr.scale || 1.5, pr.scale || 1.5);
          this.propContainer.addChild(sp);
        }
      }

      // Soft player light halo so hero always reads clearly in dark crypts & cathedral
      if (glowTex && glowTex.width > 1) {
        this.playerGlow = new PIXI.Sprite(glowTex);
        this.playerGlow.anchor.set(0.5, 0.5);
        this.playerGlow.width = 210; this.playerGlow.height = 210;
        this.playerGlow.tint = 0xffe8c2; this.playerGlow.alpha = 0.20;
        if (PIXI.BLEND_MODES) this.playerGlow.blendMode = PIXI.BLEND_MODES.ADD;
        this.glowLayer.addChild(this.playerGlow);
      }

      // Rune Jump Springs
      for (const s of this.springs) {
        const tex = T.prop_spring || PIXI.Texture.EMPTY;
        const sp = new PIXI.Sprite(tex);
        sp.anchor.set(0.5, 1);
        const sc = 2.15;
        if (tex.width > 1) sp.scale.set(sc, sc);
        sp.position.set(s.x + s.w / 2, s.y + s.h + 2);
        this.worldContainer.addChild(sp);
        this.springSprites.push({ data: s, sprite: sp, baseSy: sc });
        addHalo(s.x + s.w / 2, s.y + 10, 110, 0x48e0ff, 0.34, s.x * 0.07);
      }

      // Gothic Sanctuary Benches
      const benchTex = T.prop_bench;
      if (benchTex && benchTex.width > 1) {
        for (const b of this.benches) {
          const sp = new PIXI.Sprite(benchTex);
          sp.anchor.set(0.5, 1);
          sp.scale.set(1.9, 1.9);
          sp.position.set(b.x + b.w / 2, b.y + b.h + 1);
          this.propContainer.addChild(sp);
          this.benchSprites.push(sp);
          addHalo(b.x + b.w / 2 + 34, b.y + 2, 105, 0xffdf7a, 0.38, b.x * 0.09);
        }
      }

      // Animated GothicVania Traveling Merchants + Lantern Halos
      for (const m of this.merchants) {
        const frames = assets.getFrames(m.sheet);
        if (frames && frames.length && frames[0].width > 1) {
          const sp = new PIXI.Sprite(frames[0]);
          sp.anchor.set(0.5, 1);
          sp.position.set(m.x + m.w / 2, m.y + m.h + 1);
          sp.scale.set((m.scale || 1.55) * (m.facing || 1), m.scale || 1.55);
          sp.tint = 0xf4e4ec;
          this.npcContainer.addChild(sp);
          this.npcSprites.push({ sprite: sp, frames, fps: m.fps || 5, phase: Math.random() * 5 });
        }
        addHalo(m.x + m.w / 2, m.y + m.h - 46, 175, 0xffcf56, 0.38, m.x * 0.05);
      }

      // Moving Gothic Stone Platforms
      for (const m of this.movingPlatforms) {
        const g = new PIXI.Graphics();
        g.beginFill(0x3a2e4d); g.lineStyle(2, 0xe6bf7c, 1);
        g.drawRect(0, 0, m.w, m.h); g.endFill();
        g.lineStyle(0);
        g.beginFill(0x6b5a88); g.drawRect(2, 2, m.w - 4, 4); g.endFill();
        g.beginFill(0x48e0ff); g.drawRect(14, m.h - 5, m.w - 28, 3); g.endFill();
        g.position.set(m.x, m.y);
        this.worldContainer.addChild(g);
        this.movingSprites.push({ data: m, gfx: g });
      }

      // Compact semi-transparent Gothic guidepost tablets (placed slightly above walking sightline)
      for (const t of this.tablets) {
        const tg = new PIXI.Graphics();
        tg.beginFill(0x281c2e, 0.82); tg.drawRect(t.x + 98, t.y + 42, 6, 1460 - (t.y + 42)); tg.endFill();
        tg.beginFill(0x1a1024, 0.78); tg.lineStyle(1.5, 0xdcb872, 0.78);
        tg.drawRoundedRect(t.x - 8, t.y - 4, 224, 46, 4); tg.endFill();
        tg.lineStyle(0);
        this.worldContainer.addChild(tg);
        if (PIXI.Text) {
          const serifFont = '"Palatino Linotype", "Book Antiqua", Georgia, "Noto Serif SC", "Microsoft YaHei", serif';
          const txt1 = new PIXI.Text(t.line1, { fontFamily: serifFont, fontSize: 10.8, fontWeight: 'bold', fill: 0xf4d8a6 });
          txt1.alpha = 0.92;
          txt1.position.set(t.x, t.y + 3); this.worldContainer.addChild(txt1);
          const txt2 = new PIXI.Text(t.line2, { fontFamily: serifFont, fontSize: 10, fill: 0xd8c4aa });
          txt2.alpha = 0.88;
          txt2.position.set(t.x, t.y + 21); this.worldContainer.addChild(txt2);
        }
      }

      this.worldContainer.addChild(this.dynamicGfx);
      this.worldContainer.addChild(this.glowLayer);

      if (PIXI.Text) {
        this.benchPrompt = new PIXI.Text('[↑] 坐下小憩', {
          fontFamily: '"Palatino Linotype", "Book Antiqua", Georgia, "Microsoft YaHei", serif',
          fontSize: 13, fontWeight: 'bold', fill: 0xffecc2, stroke: 0x12081b, strokeThickness: 4
        });
        this.benchPrompt.anchor.set(0.5, 1); this.benchPrompt.visible = false;
        this.worldContainer.addChild(this.benchPrompt);

        this.merchantPrompt = new PIXI.Text('[↑] 交易', {
          fontFamily: '"Palatino Linotype", "Book Antiqua", Georgia, "Microsoft YaHei", serif',
          fontSize: 13, fontWeight: 'bold', fill: 0xffdf78, stroke: 0x12081b, strokeThickness: 4
        });
        this.merchantPrompt.anchor.set(0.5, 1); this.merchantPrompt.visible = false;
        this.worldContainer.addChild(this.merchantPrompt);
      }
    }

    _buildArenaArchitecture(assets) {
      const T = (assets && assets.textures) || {};
      const arch = new PIXI.Graphics();
      const glowTex = T.vfx_glow;
      const runeTex = T.vfx_rune_circle;
      const balTex = T.prop_balustrade;

      const drawGothicGateway = (gx, gy, gw, gh, fill = 0x342848, dark = 0x191026, hi = 0xb89660) => {
        arch.beginFill(dark, 0.86);
        arch.drawRoundedRect(gx - 5, gy - 12, gw + 10, gh + 12, 5);
        arch.endFill();
        arch.beginFill(fill, 0.9);
        arch.lineStyle(2, dark, 0.95);
        arch.drawRoundedRect(gx, gy - 8, gw, gh + 8, 4);
        arch.endFill();
        // Gothic stone arch voussoir & tarnished gold keystone cap
        arch.beginFill(hi, 0.72);
        arch.drawRoundedRect(gx - 7, gy - 16, gw + 14, 12, 3);
        arch.endFill();
        arch.lineStyle(0);
      };

      // --- R6 (arena_1: 2750..3750, 876..1460): Gothic Castle Gallery Framing ---
      arch.beginFill(0x281c38, 0.88);
      arch.lineStyle(2, 0x140b20, 0.92);
      arch.drawRect(2782, 876, 938, 22);
      arch.endFill();
      arch.beginFill(0x7c6894, 0.45);
      arch.drawRect(2782, 876, 938, 5);
      arch.endFill();
      for (let rx = 2890; rx <= 3630; rx += 180) {
        arch.beginFill(0x3a2a50, 0.84);
        arch.lineStyle(1.5, 0x180e26, 0.9);
        arch.drawRoundedRect(rx - 18, 894, 36, 20, 4);
        arch.endFill();
        arch.beginFill(0xe6bf7c, 0.65);
        arch.drawRect(rx - 5, 898, 10, 6);
        arch.endFill();
      }
      arch.lineStyle(0);
      drawGothicGateway(2746, 1246, 40, 214);
      drawGothicGateway(3716, 1246, 40, 214);

      // --- R9 (arena_2: 3750..4950, 1620..2480): Subterranean Crypt Hall Framing ---
      arch.beginFill(0x241a34, 0.88);
      arch.lineStyle(2, 0x120a1c, 0.92);
      arch.drawRect(3750, 1620, 26, 860);
      arch.endFill();
      arch.beginFill(0x6c5c88, 0.42);
      arch.drawRect(3770, 1620, 6, 860);
      arch.endFill();
      // Waterfall skylight lintel cornices flanking 4210..4620
      arch.beginFill(0x281e3a, 0.88);
      arch.lineStyle(2, 0x140c22, 0.92);
      arch.drawRect(3750, 1620, 462, 22);
      arch.drawRect(4618, 1620, 332, 22);
      arch.endFill();
      drawGothicGateway(4914, 2266, 40, 214, 0x2c2240, 0x140b20, 0xc8a468);
      arch.lineStyle(0);
      this.arenaArchContainer.addChild(arch);

      const addArenaSetup = (arenaId, cx, floorY, diam, wingPositions, isCrypt) => {
        const halos = [];
        for (const wx of wingPositions) {
          if (balTex && balTex.width > 1) {
            const bsp = new PIXI.Sprite(balTex);
            bsp.anchor.set(0.5, 1);
            bsp.position.set(wx, floorY + 2);
            bsp.scale.set(1.5, 1.5);
            bsp.tint = isCrypt ? 0xbeb4d4 : 0xcac0dc;
            this.arenaArchContainer.addChild(bsp);
          }
          if (glowTex) {
            const gl = new PIXI.Sprite(glowTex);
            gl.anchor.set(0.5, 0.5);
            gl.position.set(wx, floorY - 72);
            gl.width = 185;
            gl.height = 185;
            gl.tint = isCrypt ? 0x9b54ff : 0xffbe54;
            gl.alpha = 0.34;
            if (PIXI.BLEND_MODES) gl.blendMode = PIXI.BLEND_MODES.ADD;
            this.glowLayer.addChild(gl);
            halos.push({ sprite: gl, baseSize: 185, phase: wx * 0.05, crypt: isCrypt });
          }
        }

        const runeWrap = new PIXI.Container();
        runeWrap.position.set(cx, floorY - 4);
        runeWrap.scale.set(1, 0.24);
        this.arenaArchContainer.addChild(runeWrap);

        const runeSprite = new PIXI.Sprite(runeTex && runeTex.width > 1 ? runeTex : PIXI.Texture.EMPTY);
        runeSprite.width = diam;
        runeSprite.height = diam;
        runeSprite.anchor.set(0.5, 0.5);
        runeSprite.alpha = 0.26;
        runeSprite.tint = isCrypt ? 0xb478ff : 0xf0cf86;
        if (PIXI.BLEND_MODES) runeSprite.blendMode = PIXI.BLEND_MODES.ADD;
        runeWrap.addChild(runeSprite);

        let floorGlow = null;
        if (glowTex) {
          floorGlow = new PIXI.Sprite(glowTex);
          floorGlow.anchor.set(0.5, 0.5);
          floorGlow.position.set(cx, floorY - 6);
          floorGlow.width = diam * 1.2;
          floorGlow.height = diam * 0.28;
          floorGlow.tint = isCrypt ? 0x9b54ff : 0xffae4a;
          floorGlow.alpha = 0.22;
          if (PIXI.BLEND_MODES) floorGlow.blendMode = PIXI.BLEND_MODES.ADD;
          this.glowLayer.addChild(floorGlow);
        }

        this.arenaDecorRefs.push({
          arenaId,
          isCrypt,
          halos,
          runeSprite,
          floorGlow,
          baseGlowW: diam * 1.2,
          baseGlowH: diam * 0.28
        });
      };

      addArenaSetup('arena_1', 3250, 1460, 320, [2885, 3615], false);
      addArenaSetup('arena_2', 4340, 2480, 400, [3905, 4795], true);
    }

    _updateArenaDecor(time) {
      for (const ref of this.arenaDecorRefs) {
        const arena = this.arenas.find((a) => a.id === ref.arenaId);
        const active = !!(arena && arena.active);
        const cleared = !!(arena && arena.cleared);
        const pulse = Math.sin(time * (active ? 5.4 : 2.5));

        if (ref.runeSprite) {
          ref.runeSprite.rotation = time * (active ? 0.88 : cleared ? 0.16 : 0.28);
          if (active) {
            ref.runeSprite.tint = ref.isCrypt ? 0xe868b4 : 0xffe484;
            ref.runeSprite.alpha = 0.58 + 0.14 * pulse;
          } else if (cleared) {
            ref.runeSprite.tint = 0xffe8b0;
            ref.runeSprite.alpha = 0.34 + 0.04 * pulse;
          } else {
            ref.runeSprite.tint = ref.isCrypt ? 0xb478ff : 0xf0cf86;
            ref.runeSprite.alpha = 0.25 + 0.05 * pulse;
          }
        }

        if (ref.floorGlow) {
          if (active) {
            ref.floorGlow.tint = ref.isCrypt ? 0xd058ff : 0xffb84d;
            ref.floorGlow.alpha = 0.42 + 0.1 * pulse;
            const s = 1 + 0.05 * pulse;
            ref.floorGlow.width = ref.baseGlowW * s;
            ref.floorGlow.height = ref.baseGlowH * s;
          } else if (cleared) {
            ref.floorGlow.tint = 0xf4d898;
            ref.floorGlow.alpha = 0.26 + 0.04 * pulse;
            ref.floorGlow.width = ref.baseGlowW;
            ref.floorGlow.height = ref.baseGlowH;
          } else {
            ref.floorGlow.tint = ref.isCrypt ? 0x9b54ff : 0xffae4a;
            ref.floorGlow.alpha = 0.21 + 0.04 * pulse;
            ref.floorGlow.width = ref.baseGlowW;
            ref.floorGlow.height = ref.baseGlowH;
          }
        }

        for (const h of ref.halos) {
          const hpulse = Math.sin(time * (active ? 4.8 : 3.2) + h.phase);
          if (active) {
            h.sprite.tint = h.crypt ? 0xe078ff : 0xffd268;
            h.sprite.alpha = 0.5 + 0.12 * hpulse;
            const sz = h.baseSize * (1.16 + 0.06 * hpulse);
            h.sprite.width = sz;
            h.sprite.height = sz;
          } else if (cleared) {
            h.sprite.tint = 0xffe49c;
            h.sprite.alpha = 0.38 + 0.05 * hpulse;
            h.sprite.width = h.baseSize;
            h.sprite.height = h.baseSize;
          } else {
            h.sprite.tint = h.crypt ? 0x9b54ff : 0xffbe54;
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

    getBiomeForRoom(room) {
      if (!room) return 'town';
      if (room.id === 'R6') return 'arena1';
      if (room.id === 'R9') return 'arena2';
      if (room.type === 'sky') return 'sky';
      if (room.type === 'cavern') return 'cem';
      if (room.type === 'boss') return 'church';
      return 'town';
    }

    _updateActiveBiome(px, py, dt) {
      const r = this._activeRoom;
      const insideCurrent = r && px >= r.x && px <= r.x + r.w && py >= r.y && py <= r.y + r.h;
      const jumped = this._lastProbePos && Math.hypot(px - this._lastProbePos.x, py - this._lastProbePos.y) > 220;

      if (!insideCurrent || jumped) {
        const nextRoom = this.getRoomAt(px, py);
        this._activeRoom = nextRoom;
        const nextBiome = this.getBiomeForRoom(nextRoom);
        if (nextBiome !== this._activeBiome) {
          this._activeBiome = nextBiome;
          if (this._lastProbePos && !jumped) {
            this._bgVeilAlpha = 0.42;
          }
        }
      }

      if (this._bgVeilAlpha > 0) {
        this._bgVeilAlpha = Math.max(0, this._bgVeilAlpha - dt * 1.9);
      }
      this._lastProbePos = { x: px, y: py };
    }

    updatePixi(camX, camY, time, bossPhase, nearbyBench, playerSitting, player, nearbyMerchant = null) {
      const scrollGroup = (entry) => {
        if (!entry) return;
        for (const l of entry.layers) {
          l.ts.tilePosition.x = -camX * l.speed;
        }
      };
      const panRoom = (ts, cx, cy, centerX, centerY, spanX, spanY) => {
        if (!ts) return;
        const fx = SG.clamp(0.5 + (cx - centerX) / spanX, 0, 1);
        const fy = SG.clamp(0.5 + (cy - centerY) / spanY, 0, 1);
        ts.tilePosition.x = -fx * (ts._slackX || 0);
        ts.tilePosition.y = -fy * (ts._slackY || 0);
      };

      const centerX = camX + SG.CONST.VIEW_W / 2;
      const centerY = camY + SG.CONST.VIEW_H / 2;

      const dtBg = this._lastBgTime === null ? 0 : SG.clamp(time - this._lastBgTime, 0, 0.1);
      this._lastBgTime = time;
      const probeX = player ? player.x + player.w / 2 : centerX;
      const probeY = player ? player.y + player.h / 2 : centerY;
      this._updateActiveBiome(probeX, probeY, dtBg);

      const active = this._activeBiome;
      const setLayer = (node, on) => {
        if (!node) return;
        node.alpha = on ? 1 : 0;
        node.visible = !!on;
      };

      setLayer(this.bgGroups.town && this.bgGroups.town.grp, active === 'town');
      if (active === 'town') scrollGroup(this.bgGroups.town);

      setLayer(this.bgGroups.sky && this.bgGroups.sky.grp, active === 'sky');
      if (active === 'sky') scrollGroup(this.bgGroups.sky);

      setLayer(this.bgGroups.cem && this.bgGroups.cem.grp, active === 'cem');
      if (active === 'cem') scrollGroup(this.bgGroups.cem);

      this._arena1Blend = active === 'arena1' ? 1 : 0;
      this._arena2Blend = active === 'arena2' ? 1 : 0;
      setLayer(this.bgArena1Tiling, active === 'arena1');
      panRoom(this.bgArena1Tiling, centerX, centerY, 3250, 1240, 1100, 760);

      setLayer(this.bgArena2Tiling, active === 'arena2');
      panRoom(this.bgArena2Tiling, centerX, centerY, 4350, 2090, 1300, 920);

      setLayer(this.bgGroups.church && this.bgGroups.church.grp, active === 'church');
      if (active === 'church') scrollGroup(this.bgGroups.church);

      if (this.bgTransitionVeil) {
        this.bgTransitionVeil.alpha = this._bgVeilAlpha;
        this.bgTransitionVeil.visible = this._bgVeilAlpha > 0.005;
      }

      // Step animated peaceful Town NPC villagers
      for (const npc of this.npcSprites) {
        const idx = Math.floor((time + npc.phase) * npc.fps) % npc.frames.length;
        const tex = npc.frames[idx];
        if (tex && npc.sprite.texture !== tex) npc.sprite.texture = tex;
      }

      // Subtle atmospheric twilight/moonlight diagonal rays
      if (this.moonRaysGfx) {
        const rg = this.moonRaysGfx;
        rg.clear();
        const rayCol = active === 'church' ? 0xc098ff : active === 'sky' ? 0xfff4d0 : active === 'cem' ? 0xf068a8 : 0xffb8a0;
        const baseA = active === 'church' ? 0.04 : 0.032;
        for (let i = 0; i < 4; i++) {
          const rx = ((i * 380 - camX * 0.16) % 1520 + 1520) % 1520 - 140;
          const sway = Math.sin(time * 0.45 + i * 1.4) * 20;
          rg.beginFill(rayCol, baseA + 0.012 * Math.sin(time + i));
          rg.moveTo(rx + sway, 0);
          rg.lineTo(rx + 110 + sway, 0);
          rg.lineTo(rx + 340 + sway * 0.5, SG.CONST.VIEW_H);
          rg.lineTo(rx + 155 + sway * 0.5, SG.CONST.VIEW_H);
          rg.closePath();
          rg.endFill();
        }
      }

      if (this.phase3Overlay) {
        const pg = this.phase3Overlay; pg.clear();
        if (bossPhase >= 3 && active === 'church') {
          const pulse = 0.5 + 0.3 * Math.sin(time * 3.8);
          pg.lineStyle(2, 0xf2c870, 0.32 * pulse);
          const cx = SG.CONST.VIEW_W / 2;
          for (let k = -5; k <= 5; k++) {
            pg.moveTo(cx + k * 95, 0);
            pg.lineTo(cx + k * 42, 340 + Math.sin(time * 2 + k) * 20);
          }
        }
      }

      if (this.playerGlow && player) {
        this.playerGlow.position.set(player.x + player.w / 2, player.y + player.h / 2 - 4);
        this.playerGlow.tint = player.godMode ? 0xffe070 : player.healing ? 0xffdc78 : 0xffe6c0;
        this.playerGlow.alpha = player.healing ? 0.48 : player.godMode ? 0.32 : 0.22;
      }

      for (const gl of this.lightHalos) {
        gl.sprite.alpha = gl.baseAlpha + Math.sin(time * 5.2 + gl.phase) * 0.07;
      }
      this._updateArenaDecor(time);
      for (const ms of this.movingSprites) ms.gfx.position.set(ms.data.x, ms.data.y);
      for (const ss of this.springSprites) {
        const sy = ss.baseSy * (ss.data.cooldown > 0 ? 1.32 : 1 + Math.sin(time * 4.5) * 0.05);
        ss.sprite.scale.y = sy;
      }

      const g = this.dynamicGfx;
      g.clear();

      // Moonlit cascades / subterranean waterfalls
      for (const wf of this.waterfalls) {
        g.beginFill(0x3a6a9c, 0.28); g.drawRect(wf.x, wf.y, wf.w, wf.h); g.endFill();
        g.lineStyle(2.5, 0xb8dcff, 0.44);
        for (let k = 0; k < 4; k++) {
          const lx = wf.x + 14 + k * (wf.w / 4);
          const offset = (time * 220 + k * 90) % 120;
          for (let sy = wf.y + offset; sy < wf.y + wf.h - 40; sy += 120) {
            g.moveTo(lx, sy); g.lineTo(lx, sy + 52);
          }
        }
        g.lineStyle(0);
      }

      // Cracked destructible shortcut walls with golden fracture glow
      for (const bw of this.breakableWalls) {
        if (bw.broken) continue;
        g.beginFill(0x523442, 0.96); g.lineStyle(2.5, 0xe6bf7c, 0.95);
        g.drawRect(bw.x, bw.y, bw.w, bw.h); g.endFill();
        const crackPulse = 0.65 + 0.35 * Math.sin(time * 5);
        g.lineStyle(2.5, 0xffe89c, crackPulse);
        g.moveTo(bw.x + bw.w * 0.16, bw.y + bw.h * 0.24);
        g.lineTo(bw.x + bw.w * 0.50, bw.y + bw.h * 0.58);
        g.lineTo(bw.x + bw.w * 0.84, bw.y + bw.h * 0.26);
        if (bw.hp <= 2) {
          g.moveTo(bw.x + bw.w * 0.35, bw.y + bw.h * 0.85);
          g.lineTo(bw.x + bw.w * 0.52, bw.y + bw.h * 0.54);
        }
        g.lineStyle(0);
      }

      // Active bench glowing flame diamond marker
      for (const b of this.benches) {
        const isCurrent = b.id === this.activeBenchId;
        g.beginFill(isCurrent ? 0xffdc78 : 0x52dcff, isCurrent ? 0.16 : 0.08);
        g.drawEllipse(b.x + b.w / 2, b.y + b.h - 2, 54, 10); g.endFill();
        if (this.benchSprites.length === 0) {
          g.beginFill(0x70493c); g.lineStyle(2, 0x160d20, 1);
          g.drawRect(b.x, b.y + 10, b.w, 9); g.endFill(); g.lineStyle(0);
        }
        const bead = isCurrent ? 0xffe88c : 0x6ce4ff;
        const by = b.y - 26 + Math.sin(time * 3.5 + b.x) * 2.5;
        g.beginFill(bead, 0.26); g.drawCircle(b.x + b.w / 2, by, 10); g.endFill();
        g.beginFill(bead);
        g.moveTo(b.x + b.w / 2, by - 5);
        g.lineTo(b.x + b.w / 2 + 5, by);
        g.lineTo(b.x + b.w / 2, by + 5);
        g.lineTo(b.x + b.w / 2 - 5, by);
        g.closePath();
        g.endFill();
      }

      if (this.benchPrompt) {
        if (nearbyBench) {
          this.benchPrompt.visible = true;
          this.benchPrompt.text = playerSitting ? '小憩中 · 按 [E]/[B] 打开背包装备 · ←/→/Z 起身' : `[↑] 坐下小憩 (${nearbyBench.name})`;
          this.benchPrompt.position.set(nearbyBench.x + nearbyBench.w / 2, nearbyBench.y - 46 + Math.sin(time * 4) * 3);
        } else {
          this.benchPrompt.visible = false;
        }
      }

      if (this.merchantPrompt) {
        if (nearbyMerchant && !playerSitting) {
          this.merchantPrompt.visible = true;
          this.merchantPrompt.text = `[↑] 与商人交易 (${nearbyMerchant.name})`;
          this.merchantPrompt.position.set(nearbyMerchant.x + nearbyMerchant.w / 2, nearbyMerchant.y - 24 + Math.sin(time * 4) * 3);
        } else {
          this.merchantPrompt.visible = false;
        }
      }

      // Gothic iron-and-blood crystal spikes
      for (const h of this.hazards) {
        g.beginFill(0x1c1126); g.drawRect(h.x, h.y + 10, h.w, h.h - 10); g.endFill();
        for (let tx = 0; tx < h.w; tx += 16) {
          const tip = h.y - 7;
          g.beginFill(0x8c2848);
          g.moveTo(h.x + tx, h.y + 14); g.lineTo(h.x + tx + 8, tip); g.lineTo(h.x + tx + 16, h.y + 14); g.closePath();
          g.endFill();
          g.beginFill(0xf0688c);
          g.moveTo(h.x + tx + 5, h.y + 10); g.lineTo(h.x + tx + 8, tip); g.lineTo(h.x + tx + 9, h.y + 10); g.closePath();
          g.endFill();
        }
      }

      // Ornate Gothic iron-and-arcane rune barrier gates
      for (const a of this.arenas) {
        if (!a.active) continue;
        const pulse = 0.72 + 0.28 * Math.sin(time * 7);
        for (const gt of a.gates) {
          const isHoriz = gt.w > gt.h;
          g.beginFill(0x6e2498, 0.36 * pulse);
          g.lineStyle(2.5, 0xf0cf86, 0.94 * pulse);
          g.drawRoundedRect(gt.x, gt.y, gt.w, gt.h, 3);
          g.endFill();
          g.lineStyle(2, 0x241436, 0.9);
          if (isHoriz) {
            for (let bx = gt.x + 24; bx < gt.x + gt.w; bx += 28) { g.moveTo(bx, gt.y); g.lineTo(bx, gt.y + gt.h); }
            const my = gt.y + gt.h / 2;
            g.lineStyle(2, 0xffe49c, 0.82 * pulse);
            g.moveTo(gt.x + 10, my); g.lineTo(gt.x + gt.w - 10, my);
            g.lineStyle(0);
            for (let offset = 32; offset < gt.w - 20; offset += 52) {
              const bx = gt.x + offset + Math.sin(time * 3.5 + offset) * 3.5;
              g.beginFill(0xffe89c, 0.88 * pulse);
              g.moveTo(bx, my - 5.5); g.lineTo(bx + 6, my); g.lineTo(bx, my + 5.5); g.lineTo(bx - 6, my); g.closePath();
              g.endFill();
            }
            g.beginFill(0xc89e52, 0.95);
            g.drawRect(gt.x, gt.y - 2, 10, gt.h + 4);
            g.drawRect(gt.x + gt.w - 10, gt.y - 2, 10, gt.h + 4);
            g.endFill();
          } else {
            for (let by = gt.y + 20; by < gt.y + gt.h; by += 24) { g.moveTo(gt.x, by); g.lineTo(gt.x + gt.w, by); }
            const mx = gt.x + gt.w / 2;
            g.lineStyle(2, 0xffe49c, 0.82 * pulse);
            g.moveTo(mx, gt.y + 10); g.lineTo(mx, gt.y + gt.h - 10);
            g.lineStyle(0);
            for (let offset = 26; offset < gt.h - 20; offset += 42) {
              const by = gt.y + offset + Math.sin(time * 3.5 + offset) * 3.5;
              g.beginFill(0xffe89c, 0.88 * pulse);
              g.moveTo(mx, by - 5.5); g.lineTo(mx + 6, by); g.lineTo(mx, by + 5.5); g.lineTo(mx - 6, by); g.closePath();
              g.endFill();
            }
            g.beginFill(0xc89e52, 0.95);
            g.drawRect(gt.x - 2, gt.y, gt.w + 4, 8);
            g.drawRect(gt.x - 2, gt.y + gt.h - 8, gt.w + 4, 8);
            g.endFill();
          }
          g.lineStyle(0);
        }
      }

      // Boss Sanctum Iron Portcullis Gate
      if (this.bossGateLocked) {
        const gt = this.bossGate;
        const pulse = 0.72 + 0.28 * Math.sin(time * 6);
        g.beginFill(0x281238, 0.92); g.lineStyle(3, 0xe84870, pulse);
        g.drawRect(gt.x, gt.y, gt.w, gt.h); g.endFill();
        g.lineStyle(2, 0xe6bf7c, 0.78);
        g.moveTo(gt.x + gt.w * 0.33, gt.y); g.lineTo(gt.x + gt.w * 0.33, gt.y + gt.h);
        g.moveTo(gt.x + gt.w * 0.67, gt.y); g.lineTo(gt.x + gt.w * 0.67, gt.y + gt.h);
        for (let by = gt.y + 26; by < gt.y + gt.h; by += 32) {
          g.moveTo(gt.x, by); g.lineTo(gt.x + gt.w, by);
        }
        g.lineStyle(0);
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

    getRoomTeleportSpot(roomId) {
      const spots = {
        R1: { x: 270, y: 1405 },
        R2: { x: 2150, y: 1405 },
        R3: { x: 980, y: 2385 },
        R4: { x: 580, y: 625 },
        R5: { x: 2340, y: 645 },
        R6: { x: 3234, y: 1405 },
        R7: { x: 3940, y: 1405 },
        R8: { x: 5240, y: 1405 },
        R9: { x: 4324, y: 2425 },
        R10: { x: 4240, y: 645 },
        R11: { x: 5860, y: 2425 },
        R12: { x: 6160, y: 2425 }
      };
      return spots[roomId] ? { x: spots[roomId].x, y: spots[roomId].y } : { x: 270, y: 1405 };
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
