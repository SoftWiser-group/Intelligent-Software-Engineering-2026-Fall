(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Level {
    constructor() {
      this.worldW = SG.CONST.WORLD_W;
      this.worldH = SG.CONST.WORLD_H;
      this.bossGateLocked = false;
      this.checkpointActivated = false;

      // Extended outer bounds & deep subterranean floors so player-centered camera never shows empty voids
      this.solids = [
        // Left boundary wall (deeply extended left/top/bottom)
        { x: -720, y: -560, w: 740, h: 1900, kind: 'stone' },

        // === ZONE 1: 丝绸苏醒台 (x: 0..1400) ===
        { x: 0, y: 610, w: 940, h: 620, kind: 'moss' },
        { x: 380, y: 515, w: 150, h: 95, kind: 'stone' },
        { x: 940, y: 560, w: 460, h: 670, kind: 'moss' },

        // === ZONE 2: 深渊苔阶与滑翔裂谷 (x: 1400..2850) ===
        { x: 1620, y: 575, w: 300, h: 655, kind: 'moss' },
        { x: 2260, y: 600, w: 230, h: 630, kind: 'moss' },
        { x: 2630, y: 470, w: 56, h: 760, kind: 'pillar' },
        { x: 2810, y: 590, w: 360, h: 640, kind: 'stone' },

        // === ZONE 3: 竖壁尖塔 (x: 2850..4350) ===
        { x: 3170, y: 240, w: 72, h: 990, kind: 'tower' },
        { x: 3030, y: 495, w: 95, h: 95, kind: 'stone' },
        { x: 3410, y: 180, w: 74, h: 420, kind: 'tower' },
        { x: 3242, y: 635, w: 390, h: 595, kind: 'stone' },
        { x: 3484, y: 310, w: 260, h: 36, kind: 'stone' },
        { x: 3820, y: 210, w: 60, h: 320, kind: 'tower' },
        { x: 4040, y: 480, w: 340, h: 750, kind: 'stone' },

        // === ZONE 4: 虚空长桥 (x: 4350..6050) ===
        { x: 4380, y: 550, w: 690, h: 680, kind: 'stone' },
        { x: 4680, y: 385, w: 64, h: 165, kind: 'pillar' },
        { x: 5210, y: 520, w: 460, h: 710, kind: 'stone' },
        { x: 5670, y: 600, w: 410, h: 630, kind: 'stone' },

        // === ZONE 5: 深渊之茧 · 失心蕾丝 Boss 房 (x: 6080..7400) ===
        { x: 6080, y: 630, w: 1400, h: 620, kind: 'abyss' },
        { x: 6050, y: -520, w: 2200, h: 566, kind: 'abyss' },
        { x: 7395, y: -520, w: 820, h: 1800, kind: 'abyss' },
        { x: 6050, y: 46, w: 32, h: 394, kind: 'abyss' }
      ];

      this.bossGate = { x: 6050, y: 440, w: 32, h: 190, kind: 'gate' };

      this.oneWays = [
        { x: 640, y: 465, w: 170, h: 16 },
        { x: 1070, y: 430, w: 180, h: 16 },
        { x: 1445, y: 495, w: 120, h: 16 },
        { x: 1710, y: 445, w: 160, h: 16 },
        { x: 2020, y: 480, w: 130, h: 16 },
        { x: 2300, y: 455, w: 150, h: 16 },
        { x: 3260, y: 480, w: 130, h: 16 },
        { x: 3260, y: 340, w: 130, h: 16 },
        { x: 3550, y: 465, w: 140, h: 16 },
        { x: 4120, y: 350, w: 160, h: 16 },
        { x: 4460, y: 410, w: 160, h: 16 },
        { x: 4840, y: 390, w: 180, h: 16 },
        { x: 5310, y: 380, w: 200, h: 16 },
        { x: 6250, y: 470, w: 150, h: 16 },
        { x: 7070, y: 470, w: 150, h: 16 }
      ];

      this.hazards = [
        { x: 1400, y: 690, w: 220, h: 30 },
        { x: 1920, y: 690, w: 340, h: 30 },
        { x: 2490, y: 690, w: 320, h: 30 },
        { x: 3632, y: 690, w: 408, h: 30 },
        { x: 5070, y: 690, w: 140, h: 30 }
      ];

      this.safeSpots = [
        { x: 120, y: 560 },
        { x: 860, y: 560 },
        { x: 1320, y: 510 },
        { x: 1660, y: 525 },
        { x: 1860, y: 525 },
        { x: 2310, y: 550 },
        { x: 2860, y: 540 },
        { x: 3310, y: 585 },
        { x: 3520, y: 260 },
        { x: 4090, y: 430 },
        { x: 4420, y: 500 },
        { x: 5260, y: 470 },
        { x: 5860, y: 550 }
      ];

      this.bench = { x: 5850, y: 562, w: 72, h: 38 };

      this.tablets = [
        { x: 170, y: 540, line1: '← → 移动', line2: 'Z 跳跃 / 二段跳' },
        { x: 640, y: 540, line1: '按住 Z 浮空滑翔', line2: 'X 挥刀  左Shift 冲刺' },
        { x: 1120, y: 490, line1: '↑/↓+X 上下劈弹跳', line2: 'C 凝魂吟唱回血' },
        { x: 2940, y: 520, line1: '贴竖墙自动挂壁', line2: '按住方向+Z 自由蹬墙跳' },
        { x: 5760, y: 530, line1: '虚空长椅 · 存档点', line2: '前方即 失心蕾丝' }
      ];

      this.enemySpawns = [
        { type: 'walker', x: 760, y: 560, minX: 560, maxX: 910 },
        { type: 'swooper', x: 1210, y: 310 },
        { type: 'walker', x: 1740, y: 525, minX: 1630, maxX: 1890 },
        { type: 'spitter', x: 2380, y: 550, minX: 2275, maxX: 2465 },
        { type: 'swooper', x: 2080, y: 300 },
        { type: 'shooter', x: 2660, y: 280 },
        { type: 'spitter', x: 3580, y: 260, minX: 3495, maxX: 3720 },
        { type: 'shooter', x: 3320, y: 205 },
        { type: 'swooper', x: 3930, y: 260 },
        { type: 'walker', x: 4170, y: 430, minX: 4050, maxX: 4350 },
        { type: 'walker', x: 4540, y: 500, minX: 4395, maxX: 4655 },
        { type: 'spitter', x: 4950, y: 500, minX: 4770, maxX: 5045 },
        { type: 'swooper', x: 4860, y: 245 },
        { type: 'shooter', x: 5390, y: 235 },
        { type: 'walker', x: 5400, y: 470, minX: 5225, maxX: 5640 }
      ];

      // PixiJS containers
      this.bgContainer = new PIXI.Container();
      this.worldContainer = new PIXI.Container();
      this.dynamicGfx = new PIXI.Graphics();
      this.bgFarTiling = null;
      this.bgBossTiling = null;
      this.phase3Overlay = null;
    }

    buildPixi(assets) {
      const W = SG.CONST.VIEW_W;
      const H = SG.CONST.VIEW_H;

      // Parallax background tiling sprites
      const farTex = assets.textures.bg_far || PIXI.Texture.EMPTY;
      this.bgFarTiling = new PIXI.TilingSprite(farTex, W, H);
      if (farTex && farTex.width > 1) {
        const scale = Math.max(W / farTex.width, H / farTex.height);
        this.bgFarTiling.tileScale.set(scale, scale);
      }
      this.bgContainer.addChild(this.bgFarTiling);

      const bossTex = assets.textures.bg_boss || PIXI.Texture.EMPTY;
      this.bgBossTiling = new PIXI.TilingSprite(bossTex, W, H);
      if (bossTex && bossTex.width > 1) {
        const scale = Math.max(W / bossTex.width, H / bossTex.height);
        this.bgBossTiling.tileScale.set(scale, scale);
      }
      this.bgBossTiling.alpha = 0;
      this.bgContainer.addChild(this.bgBossTiling);

      // Subtle atmospheric dark vignette so foreground pops
      const scrim = new PIXI.Graphics();
      scrim.beginFill(0x090712, 0.34);
      scrim.drawRect(0, 0, W, H);
      scrim.endFill();
      this.bgContainer.addChild(scrim);

      this.phase3Overlay = new PIXI.Graphics();
      this.bgContainer.addChild(this.phase3Overlay);

      // Build tiled stone platforms & walls
      const stoneTex = assets.textures.tile_stone || PIXI.Texture.EMPTY;
      for (const s of this.solids) {
        if (stoneTex && stoneTex.width > 1) {
          const ts = new PIXI.TilingSprite(stoneTex, s.w, s.h);
          ts.position.set(s.x, s.y);
          ts.tileScale.set(0.22, 0.22);
          ts.tint = s.kind === 'abyss' ? 0x7c689c : s.kind === 'moss' ? 0xb4c7be : 0x9c92b0;
          this.worldContainer.addChild(ts);
        } else {
          const rect = new PIXI.Graphics();
          rect.beginFill(s.kind === 'abyss' ? 0x130e1c : SG.CONST.COLORS.STONE_FILL);
          rect.drawRect(s.x, s.y, s.w, s.h);
          rect.endFill();
          this.worldContainer.addChild(rect);
        }

        // Top moss/stone accent & subtle climbable border
        const edge = new PIXI.Graphics();
        const topColor =
          s.kind === 'moss'
            ? 0x3b6e5f
            : s.kind === 'abyss'
              ? 0x7c46ad
              : 0x625680;
        edge.beginFill(topColor);
        edge.drawRect(s.x, s.y, s.w, 6);
        edge.endFill();
        if (s.h >= 80) {
          edge.lineStyle(2, 0xc8b8e6, 0.28);
          edge.drawRect(s.x + 1, s.y + 1, s.w - 2, s.h - 2);
        }
        this.worldContainer.addChild(edge);
      }

      // One-way platforms
      for (const p of this.oneWays) {
        const g = new PIXI.Graphics();
        g.beginFill(0x362d4c);
        g.drawRoundedRect(p.x, p.y, p.w, p.h, 3);
        g.endFill();
        g.beginFill(0xc6b3e3);
        g.drawRect(p.x, p.y, p.w, 3);
        g.endFill();
        this.worldContainer.addChild(g);
      }

      // Diegetic stone tablets
      for (const t of this.tablets) {
        const tg = new PIXI.Graphics();
        tg.beginFill(0x1f1a2e, 0.92);
        tg.lineStyle(2, 0x7a6a9c, 0.9);
        tg.drawRoundedRect(t.x - 12, t.y - 6, 178, 56, 8);
        tg.endFill();
        this.worldContainer.addChild(tg);

        if (PIXI.Text) {
          const txt1 = new PIXI.Text(t.line1, {
            fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif',
            fontSize: 12,
            fontWeight: 'bold',
            fill: 0xf4e8d5
          });
          txt1.position.set(t.x - 2, t.y + 4);
          this.worldContainer.addChild(txt1);

          const txt2 = new PIXI.Text(t.line2, {
            fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif',
            fontSize: 11,
            fill: 0xc5b8d8
          });
          txt2.position.set(t.x - 2, t.y + 24);
          this.worldContainer.addChild(txt2);
        }
      }

      // Dynamic layer (bench glow, animated void thorns, boss gate)
      this.worldContainer.addChild(this.dynamicGfx);
    }

    updatePixi(camX, camY, time, bossPhase) {
      // Parallax scroll
      if (this.bgFarTiling) {
        this.bgFarTiling.tilePosition.x = -camX * 0.25;
        this.bgFarTiling.tilePosition.y = -camY * 0.12;
      }
      if (this.bgBossTiling) {
        const bossBlend = SG.clamp((camX - 5100) / 550, 0, 1);
        this.bgBossTiling.alpha = bossBlend;
        this.bgBossTiling.tilePosition.x = -camX * 0.2;
        this.bgBossTiling.tilePosition.y = -camY * 0.1;
      }

      // Phase 3 Grand Mother Silk golden aura threads
      if (this.phase3Overlay) {
        const pg = this.phase3Overlay;
        pg.clear();
        if (bossPhase >= 3) {
          const pulse = 0.45 + 0.25 * Math.sin(time * 3.2);
          pg.lineStyle(2, 0xf2cf88, 0.32 * pulse);
          const centerX = SG.CONST.VIEW_W / 2;
          for (let k = -5; k <= 5; k++) {
            pg.moveTo(centerX + k * 95, 0);
            pg.lineTo(centerX + k * 42, 340 + Math.sin(time * 2 + k) * 20);
          }
        }
      }

      // Dynamic world props: Rest Bench, Void Thorns, Boss Gate
      const g = this.dynamicGfx;
      g.clear();

      // Bench
      const b = this.bench;
      g.beginFill(this.checkpointActivated ? 0xf2cf88 : 0xb4a0d2, this.checkpointActivated ? 0.25 : 0.14);
      g.drawCircle(b.x + b.w / 2, b.y - 24, 48);
      g.endFill();
      g.beginFill(0x3b334e);
      g.drawRect(b.x + 8, b.y + 14, 8, b.h - 14);
      g.drawRect(b.x + b.w - 16, b.y + 14, 8, b.h - 14);
      g.drawRect(b.x + b.w / 2 - 2, b.y - 38, 4, 38);
      g.endFill();
      g.beginFill(this.checkpointActivated ? 0xd8b77e : 0x7b6c94);
      g.drawRect(b.x, b.y + 10, b.w, 8);
      g.drawRect(b.x + 4, b.y - 4, b.w - 8, 6);
      g.endFill();
      g.beginFill(this.checkpointActivated ? 0xffe49e : 0xc9b7e2);
      g.drawCircle(b.x + b.w / 2, b.y - 42, 6);
      g.endFill();

      // Void thorn hazards
      for (const h of this.hazards) {
        g.beginFill(0x14081d);
        g.drawRect(h.x, h.y + 10, h.w, h.h - 10);
        g.endFill();
        g.beginFill(0x9b3ae6);
        for (let tx = 0; tx < h.w; tx += 18) {
          const tip = h.y - 4 + Math.sin(time * 4 + tx) * 3;
          g.moveTo(h.x + tx, h.y + 14);
          g.lineTo(h.x + tx + 9, tip);
          g.lineTo(h.x + tx + 18, h.y + 14);
          g.closePath();
        }
        g.endFill();
      }

      // Boss Gate when locked
      if (this.bossGateLocked) {
        const gt = this.bossGate;
        const pulse = 0.68 + 0.32 * Math.sin(time * 6);
        g.beginFill(0x15081e);
        g.lineStyle(3, 0xb54cff, pulse);
        g.drawRect(gt.x, gt.y, gt.w, gt.h);
        g.endFill();
        for (let gy = gt.y + 14; gy < gt.y + gt.h; gy += 28) {
          g.moveTo(gt.x + 4, gy);
          g.lineTo(gt.x + gt.w - 4, gy + 12);
        }
      }
    }

    getSolidRects() {
      if (this.bossGateLocked) {
        return this.solids.concat([this.bossGate]);
      }
      return this.solids;
    }

    getOneWayPlatforms() {
      return this.oneWays;
    }

    getHazards() {
      return this.hazards;
    }

    getNearestSafeSpot(x) {
      let best = this.safeSpots[0];
      let bestDist = Math.abs(x - best.x);
      for (const s of this.safeSpots) {
        const d = Math.abs(x - s.x);
        if (d < bestDist) {
          bestDist = d;
          best = s;
        }
      }
      return best;
    }

    getZoneInfo(x) {
      if (x < 1400) return { id: 1, name: 'Ⅰ · 丝绸苏醒台' };
      if (x < 2850) return { id: 2, name: 'Ⅱ · 深渊苔阶与滑翔裂谷' };
      if (x < 4350) return { id: 3, name: 'Ⅲ · 竖壁尖塔' };
      if (x < 6050) return { id: 4, name: 'Ⅳ · 虚空长桥' };
      return { id: 5, name: 'Ⅴ · 深渊之茧 · 失心蕾丝' };
    }
  }

  SG.Level = Level;
})(window);
