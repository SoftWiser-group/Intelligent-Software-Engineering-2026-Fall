(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Level {
    constructor() {
      this.worldW = SG.CONST.WORLD_W;
      this.worldH = SG.CONST.WORLD_H;
      this.bossGateLocked = false;
      this.checkpointActivated = false;

      // Solid geometry (full collision on all 4 sides; vertical faces >= 48px tall allow wall-cling)
      this.solids = [
        // Left boundary wall
        { x: -40, y: 0, w: 60, h: 720, kind: 'stone' },

        // === ZONE 1: 丝绸苏醒台 (x: 0..1400) ===
        { x: 0, y: 610, w: 940, h: 120, kind: 'moss' },
        { x: 380, y: 515, w: 150, h: 95, kind: 'stone' }, // step block (wall-clingable left/right)
        { x: 940, y: 560, w: 460, h: 170, kind: 'moss' },

        // === ZONE 2: 深渊苔阶与滑翔裂谷 (x: 1400..2850) ===
        // Chasm 1 (x: 1400..1620 -> 220px gap, easy jump + glide)
        { x: 1620, y: 575, w: 300, h: 155, kind: 'moss' },
        // Chasm 2 (x: 1920..2260 -> 340px gap, double-jump or hold-Z glide)
        { x: 2260, y: 600, w: 230, h: 130, kind: 'moss' },
        // Chasm 3 (x: 2490..2810 -> 320px gap with elevated central pillar to hop or wall-cling)
        { x: 2630, y: 470, w: 56, h: 250, kind: 'pillar' },
        { x: 2810, y: 590, w: 360, h: 140, kind: 'stone' },

        // === ZONE 3: 竖壁尖塔 (x: 2850..4350) ===
        // Tall vertical wall-jump chimney & stepped towers
        { x: 3170, y: 240, w: 72, h: 480, kind: 'tower' }, // Left wall of chimney (climb from right or jump onto step)
        { x: 3030, y: 495, w: 95, h: 95, kind: 'stone' },  // Stepping block before tower
        // Chimney right wall (gap between 3242 and 3410 = 168px; player kicks back & forth!)
        { x: 3410, y: 180, w: 74, h: 420, kind: 'tower' },
        // High bridge after climbing chimney (top at y=240 or pass through gap at y=600)
        { x: 3242, y: 635, w: 390, h: 95, kind: 'stone' }, // Safety lower floor under chimney
        { x: 3484, y: 310, w: 260, h: 36, kind: 'stone' }, // Elevated upper corridor
        // Second vertical wall-cling chasm (x: 3744..4040)
        { x: 3820, y: 210, w: 60, h: 320, kind: 'tower' }, // Mid-air cling wall
        { x: 4040, y: 480, w: 340, h: 250, kind: 'stone' },

        // === ZONE 4: 虚空长桥 (x: 4350..6050) ===
        { x: 4380, y: 550, w: 690, h: 180, kind: 'stone' },
        { x: 4680, y: 385, w: 64, h: 165, kind: 'pillar' }, // Wall-cling / cover pillar
        { x: 5210, y: 520, w: 460, h: 210, kind: 'stone' }, // After small gap (5070..5210)
        // Approach & Checkpoint bench platform
        { x: 5670, y: 600, w: 410, h: 130, kind: 'stone' },

        // === ZONE 5: 深渊之茧 · 失心蕾丝 Boss 房 (x: 6080..7400) ===
        { x: 6080, y: 630, w: 1340, h: 100, kind: 'abyss' },
        // Boss room ceiling and right wall (walls are climbable!)
        { x: 6050, y: 0, w: 1450, h: 46, kind: 'abyss' },
        { x: 7395, y: 0, w: 110, h: 720, kind: 'abyss' },
        // Upper lintel above boss entrance (player walks under y=440..600 before gate locks)
        { x: 6050, y: 46, w: 32, h: 394, kind: 'abyss' }
      ];

      // Dynamic boss gate (slides shut across x: 6050..6082, y: 440..630 when triggered)
      this.bossGate = { x: 6050, y: 440, w: 32, h: 190, kind: 'gate' };

      // One-way platforms (jump through from below, stand on top; hold Down+Jump or drop? We allow standard jump-through from below)
      this.oneWays = [
        // Zone 1
        { x: 640, y: 465, w: 170, h: 16 },
        { x: 1070, y: 430, w: 180, h: 16 },
        // Zone 2
        { x: 1445, y: 495, w: 120, h: 16 },
        { x: 1710, y: 445, w: 160, h: 16 },
        { x: 2020, y: 480, w: 130, h: 16 },
        { x: 2300, y: 455, w: 150, h: 16 },
        // Zone 3
        { x: 3260, y: 480, w: 130, h: 16 },
        { x: 3260, y: 340, w: 130, h: 16 },
        { x: 3550, y: 465, w: 140, h: 16 },
        { x: 4120, y: 350, w: 160, h: 16 },
        // Zone 4
        { x: 4460, y: 410, w: 160, h: 16 },
        { x: 4840, y: 390, w: 180, h: 16 },
        { x: 5310, y: 380, w: 200, h: 16 },
        // Zone 5 (Boss chamber side perches — useful for aerial evasion!)
        { x: 6250, y: 470, w: 150, h: 16 },
        { x: 7070, y: 470, w: 150, h: 16 }
      ];

      // Abyss void-thorn hazards in chasm bottoms (deals 1 mask & teleports to safe spot; can also be pogoed!)
      this.hazards = [
        { x: 1400, y: 690, w: 220, h: 30 },
        { x: 1920, y: 690, w: 340, h: 30 },
        { x: 2490, y: 690, w: 320, h: 30 },
        { x: 3632, y: 690, w: 408, h: 30 },
        { x: 5070, y: 690, w: 140, h: 30 }
      ];

      // Safe ground recovery spots (sorted ascending by x)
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

      // Rest bench / Checkpoint right outside Boss Room
      this.bench = { x: 5850, y: 562, w: 72, h: 38 };

      // Diegetic stone tablets showing controls
      this.tablets = [
        { x: 170, y: 540, line1: '← → 移动', line2: 'Z 跳跃 / 二段跳' },
        { x: 640, y: 540, line1: '按住 Z 浮空滑翔', line2: 'X 挥刀  左Shift 冲刺' },
        { x: 1120, y: 490, line1: '↑/↓+X 上劈与下劈弹跳', line2: 'C 消耗丝绸回血' },
        { x: 2940, y: 520, line1: '贴竖墙自动挂壁', line2: '再按 Z 蹬墙跳攀登' },
        { x: 5760, y: 530, line1: '虚空长椅 · 存档点', line2: '前方即 失心蕾丝' }
      ];

      // Enemy spawn blueprints (instantiated cleanly on reset)
      this.enemySpawns = [
        // Zone 1 (Intro)
        { type: 'walker', x: 760, y: 560, minX: 560, maxX: 910 },
        { type: 'swooper', x: 1210, y: 310 },
        // Zone 2 (Chasms & Platforms)
        { type: 'walker', x: 1740, y: 525, minX: 1630, maxX: 1890 },
        { type: 'spitter', x: 2380, y: 550, minX: 2275, maxX: 2465 },
        { type: 'swooper', x: 2080, y: 300 },
        { type: 'shooter', x: 2660, y: 280 },
        // Zone 3 (Vertical Wall Towers)
        { type: 'spitter', x: 3580, y: 260, minX: 3495, maxX: 3720 },
        { type: 'shooter', x: 3320, y: 205 },
        { type: 'swooper', x: 3930, y: 260 },
        { type: 'walker', x: 4170, y: 430, minX: 4050, maxX: 4350 },
        // Zone 4 (Void Bridge Gauntlet — all 4 archetypes)
        { type: 'walker', x: 4540, y: 500, minX: 4395, maxX: 4655 },
        { type: 'spitter', x: 4950, y: 500, minX: 4770, maxX: 5045 },
        { type: 'swooper', x: 4860, y: 245 },
        { type: 'shooter', x: 5390, y: 235 },
        { type: 'walker', x: 5400, y: 470, minX: 5225, maxX: 5640 }
      ];

      // Ambient background pillars & hanging silk strands
      this.bgPillars = [];
      for (let px = 140; px < this.worldW; px += 260) {
        this.bgPillars.push({
          x: px,
          w: 44 + (px % 5) * 14,
          alpha: 0.12 + ((px / 260) % 3) * 0.05
        });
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

    renderBackground(ctx, camX, camY, time, bossPhase) {
      const W = SG.CONST.VIEW_W;
      const H = SG.CONST.VIEW_H;

      // Sky gradient shifts subtly deeper violet in boss chamber / phase 3
      const grad = ctx.createLinearGradient(0, 0, 0, H);
      if (camX > 5600) {
        grad.addColorStop(0, '#07050e');
        grad.addColorStop(0.55, bossPhase >= 3 ? '#1e0d2e' : '#140c24');
        grad.addColorStop(1, '#261032');
      } else {
        grad.addColorStop(0, SG.CONST.COLORS.BG_TOP);
        grad.addColorStop(0.55, SG.CONST.COLORS.BG_MID);
        grad.addColorStop(1, SG.CONST.COLORS.BG_BOTTOM);
      }
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, W, H);

      // Far parallax cathedral arches & spires
      ctx.save();
      for (const p of this.bgPillars) {
        const sx = p.x - camX * 0.35;
        if (sx < -120 || sx > W + 120) continue;
        ctx.fillStyle = `rgba(38, 30, 58, ${p.alpha})`;
        ctx.fillRect(sx, 0, p.w, H);
        ctx.fillStyle = `rgba(110, 88, 146, ${p.alpha * 0.4})`;
        ctx.fillRect(sx, 0, 2, H);
      }
      ctx.restore();

      // Mid-ground hanging silk filaments
      ctx.save();
      for (let i = 0; i < 28; i++) {
        const wx = i * 280 + 90;
        const sx = wx - camX * 0.65;
        if (sx < -40 || sx > W + 40) continue;
        const sway = Math.sin(time * 1.1 + i) * 6;
        const len = 140 + (i % 4) * 55;
        ctx.strokeStyle =
          wx > 6050 && bossPhase >= 3
            ? 'rgba(242, 207, 136, 0.35)'
            : 'rgba(220, 206, 232, 0.14)';
        ctx.lineWidth = wx > 6050 && bossPhase >= 3 ? 2 : 1.2;
        ctx.beginPath();
        ctx.moveTo(sx, 0);
        ctx.quadraticCurveTo(sx + sway, len * 0.5, sx + sway * 1.4, len);
        ctx.stroke();
      }
      ctx.restore();

      // Grand Mother Silk silhouette threads in Phase 3 Boss Fight
      if (camX > 5500 && bossPhase >= 3) {
        ctx.save();
        const arenaCenterX = 6740 - camX;
        const pulse = 0.45 + 0.2 * Math.sin(time * 3);
        const aura = ctx.createRadialGradient(arenaCenterX, 130, 20, arenaCenterX, 180, 340);
        aura.addColorStop(0, `rgba(242, 207, 136, ${0.24 * pulse})`);
        aura.addColorStop(0.5, `rgba(181, 76, 255, ${0.14 * pulse})`);
        aura.addColorStop(1, 'rgba(0, 0, 0, 0)');
        ctx.fillStyle = aura;
        ctx.fillRect(0, 0, W, H);

        ctx.strokeStyle = `rgba(245, 224, 178, ${0.32 * pulse})`;
        ctx.lineWidth = 2;
        for (let k = -4; k <= 4; k++) {
          ctx.beginPath();
          ctx.moveTo(arenaCenterX + k * 75, 46);
          ctx.lineTo(arenaCenterX + k * 28, 320 + Math.sin(time * 2 + k) * 18);
          ctx.stroke();
        }
        ctx.restore();
      }
    }

    renderForeground(ctx, camX, camY, time) {
      const W = SG.CONST.VIEW_W;

      // Render diegetic stone tablets
      for (const t of this.tablets) {
        const sx = t.x - camX;
        if (sx < -220 || sx > W + 220) continue;
        const sy = t.y - camY;
        ctx.save();
        ctx.fillStyle = '#252035';
        ctx.strokeStyle = '#6e608e';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.roundRect(sx - 12, sy - 6, 168, 56, 8);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = '#f2e6d3';
        ctx.font = 'bold 12px "Segoe UI", "Microsoft YaHei", sans-serif';
        ctx.fillText(t.line1, sx - 2, sy + 16);
        ctx.fillStyle = '#c5b8d8';
        ctx.font = '11px "Segoe UI", "Microsoft YaHei", sans-serif';
        ctx.fillText(t.line2, sx - 2, sy + 36);
        ctx.restore();
      }

      // Render Rest Bench Checkpoint
      {
        const b = this.bench;
        const sx = b.x - camX;
        const sy = b.y - camY;
        if (sx > -120 && sx < W + 120) {
          ctx.save();
          // Glow lantern
          const glowColor = this.checkpointActivated
            ? 'rgba(242, 207, 136, 0.36)'
            : 'rgba(180, 160, 210, 0.22)';
          const g = ctx.createRadialGradient(sx + b.w / 2, sy - 16, 4, sx + b.w / 2, sy - 16, 65);
          g.addColorStop(0, glowColor);
          g.addColorStop(1, 'rgba(0,0,0,0)');
          ctx.fillStyle = g;
          ctx.fillRect(sx - 40, sy - 80, b.w + 80, 120);

          // Bench metal legs & seat
          ctx.fillStyle = '#3b334e';
          ctx.fillRect(sx + 8, sy + 14, 8, b.h - 14);
          ctx.fillRect(sx + b.w - 16, sy + 14, 8, b.h - 14);
          ctx.fillStyle = this.checkpointActivated ? '#d8b77e' : '#7b6c94';
          ctx.fillRect(sx, sy + 10, b.w, 8);
          ctx.fillRect(sx + 4, sy - 4, b.w - 8, 6);

          // Lantern post
          ctx.fillStyle = '#53476e';
          ctx.fillRect(sx + b.w / 2 - 2, sy - 38, 4, 38);
          ctx.fillStyle = this.checkpointActivated ? '#ffe49e' : '#c9b7e2';
          ctx.beginPath();
          ctx.arc(sx + b.w / 2, sy - 42, 6, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
        }
      }

      // Render Void Hazards (thorns at chasm bottoms)
      for (const h of this.hazards) {
        const sx = h.x - camX;
        if (sx + h.w < -20 || sx > W + 20) continue;
        const sy = h.y - camY;
        ctx.save();
        ctx.fillStyle = '#14081d';
        ctx.fillRect(sx, sy + 10, h.w, h.h - 10);
        ctx.fillStyle = '#9235d9';
        for (let tx = 0; tx < h.w; tx += 18) {
          const tip = sy - 4 + Math.sin(time * 4 + tx) * 3;
          ctx.beginPath();
          ctx.moveTo(sx + tx, sy + 14);
          ctx.lineTo(sx + tx + 9, tip);
          ctx.lineTo(sx + tx + 18, sy + 14);
          ctx.closePath();
          ctx.fill();
        }
        ctx.restore();
      }

      // Render Solid Platforms & Walls
      const solids = this.getSolidRects();
      for (const s of solids) {
        const sx = s.x - camX;
        if (sx + s.w < -40 || sx > W + 40) continue;
        const sy = s.y - camY;

        ctx.save();
        if (s.kind === 'gate') {
          const pulse = 0.7 + 0.3 * Math.sin(time * 6);
          ctx.fillStyle = '#15081e';
          ctx.fillRect(sx, sy, s.w, s.h);
          ctx.strokeStyle = `rgba(181, 76, 255, ${pulse})`;
          ctx.lineWidth = 3;
          ctx.strokeRect(sx + 1, sy + 1, s.w - 2, s.h - 2);
          for (let gy = sy + 12; gy < sy + s.h; gy += 28) {
            ctx.beginPath();
            ctx.moveTo(sx + 4, gy);
            ctx.lineTo(sx + s.w - 4, gy + 12);
            ctx.stroke();
          }
        } else {
          ctx.fillStyle = s.kind === 'abyss' ? '#130e1c' : SG.CONST.COLORS.STONE_FILL;
          ctx.fillRect(sx, sy, s.w, s.h);

          // Top trim
          ctx.fillStyle =
            s.kind === 'moss'
              ? SG.CONST.COLORS.MOSS_ACCENT
              : s.kind === 'abyss'
                ? '#5e3582'
                : SG.CONST.COLORS.STONE_EDGE;
          ctx.fillRect(sx, sy, s.w, 5);

          // Side wall-cling grip notches for tall walls
          if (s.h >= 80 && (s.kind === 'tower' || s.kind === 'pillar' || s.kind === 'stone' || s.kind === 'abyss')) {
            ctx.strokeStyle = 'rgba(205, 190, 232, 0.22)';
            ctx.lineWidth = 2;
            ctx.strokeRect(sx + 1, sy + 1, s.w - 2, s.h - 2);
          }
        }
        ctx.restore();
      }

      // Render One-Way Platforms
      for (const p of this.oneWays) {
        const sx = p.x - camX;
        if (sx + p.w < -20 || sx > W + 20) continue;
        const sy = p.y - camY;
        ctx.save();
        ctx.fillStyle = '#382f4d';
        ctx.fillRect(sx, sy, p.w, p.h);
        ctx.fillStyle = '#b9a6d6';
        ctx.fillRect(sx, sy, p.w, 3);
        ctx.restore();
      }
    }
  }

  SG.Level = Level;
})(window);
