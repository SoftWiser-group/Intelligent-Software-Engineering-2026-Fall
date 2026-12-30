/*
 * Dungeon Explorer — canvas world renderer, lighting and minimap.
 * Extracted from game.js to keep game state/UI separate from drawing code.
 * Classic script so the game can also be opened directly from disk.
 */
(function (root) {
  "use strict";

  function createRenderer(options) {
    const opts = options || {};
    const canvas = opts.canvas;
    const ctx = opts.ctx;
    const minimap = opts.minimap;
    const mctx = opts.mctx || (minimap ? minimap.getContext("2d") : null);
    const state = opts.getState();
    const view = opts.getView();
    const mapView = opts.getMapView();
    const entitiesApi = opts.entitiesApi || null;
    const weaponsApi = opts.weaponsApi || null;
    const clamp = opts.clamp;
    const hash2 = opts.hash2;
    const cellKey = opts.cellKey;
    const ATTACK_ANIM = opts.attackAnim || 0.28;

    let lightCanvas = document.createElement("canvas");
    let lightCtx = lightCanvas.getContext("2d");

    function cellToScreen(x, y) {
      return {
        x: view.ox + x * view.tile,
        y: view.oy + y * view.tile
      };
    }

    function worldToScreen(x, y) {
      return cellToScreen(x, y);
    }

  function drawFloorTile(x, y, px, py, tile, layout, seed) {
    const n1 = hash2(x, y, seed + 1);
    const n2 = hash2(x, y, seed + 17);
    const n3 = hash2(x, y, seed + 41);
    const n4 = hash2(x, y, seed + 73);

    // The floor is the lit surface, so it sits a step above the wall stone in
    // value. This keeps corridors readable at a glance while walls recede.
    const baseShade = n1 > 0.72 ? "#4b4032" : n1 > 0.42 ? "#443a2d" : "#3c3327";
    ctx.fillStyle = baseShade;
    ctx.fillRect(px, py, tile, tile);

    const wash = ctx.createLinearGradient(px, py, px + tile, py + tile);
    wash.addColorStop(0, "rgba(255, 226, 172, 0.045)");
    wash.addColorStop(0.55, "rgba(255, 224, 166, 0)");
    wash.addColorStop(1, "rgba(0, 0, 0, 0.09)");
    ctx.fillStyle = wash;
    ctx.fillRect(px, py, tile, tile);

    // Large flagstones are visually cut into four slabs so the scale matches
    // the explorer rather than reading as a single giant tile.
    if (tile > 22) {
      ctx.strokeStyle = "rgba(7, 6, 4, 0.22)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(px + tile * 0.52, py + 1);
      ctx.lineTo(px + tile * 0.52, py + tile - 1);
      ctx.moveTo(px + 1, py + tile * 0.48);
      ctx.lineTo(px + tile - 1, py + tile * 0.48);
      ctx.stroke();
      ctx.strokeStyle = "rgba(255, 224, 166, 0.028)";
      ctx.beginPath();
      ctx.moveTo(px + tile * 0.52 + 1, py + 1);
      ctx.lineTo(px + tile * 0.52 + 1, py + tile - 1);
      ctx.moveTo(px + 1, py + tile * 0.48 + 1);
      ctx.lineTo(px + tile - 1, py + tile * 0.48 + 1);
      ctx.stroke();
    }

    // Soft occlusion where the flagstone meets a wall.
    if (tile > 16) {
      const shade = Math.max(2, tile * 0.16);
      if (y > 0 && layout.grid[y - 1][x] === 1) {
        const g = ctx.createLinearGradient(px, py, px, py + shade);
        g.addColorStop(0, "rgba(0, 0, 0, 0.32)");
        g.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = g;
        ctx.fillRect(px, py, tile, shade);
      }
      if (x > 0 && layout.grid[y][x - 1] === 1) {
        const g = ctx.createLinearGradient(px, py, px + shade, py);
        g.addColorStop(0, "rgba(0, 0, 0, 0.25)");
        g.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = g;
        ctx.fillRect(px, py, shade, tile);
      }
    }

    // A faint stone joint gives the floor a hand-laid rhythm.
    ctx.strokeStyle = "rgba(0, 0, 0, 0.38)";
    ctx.lineWidth = 1;
    ctx.strokeRect(px + 0.5, py + 0.5, tile - 1, tile - 1);

    if (tile > 17) {
      // Hairline highlight on the upper edge.
      ctx.fillStyle = "rgba(238, 207, 154, 0.075)";
      ctx.fillRect(px + 1, py + 1, tile - 2, 1);

      if (n2 > 0.5) {
        const sx = px + 4 + n2 * (tile - 10);
        const sy = py + 4 + n3 * (tile - 10);
        ctx.fillStyle = "rgba(218, 188, 139, 0.19)";
        ctx.fillRect(sx, sy, Math.max(1, tile * 0.03), Math.max(1, tile * 0.025));
      }
      if (n4 > 0.62) {
        ctx.fillStyle = "rgba(0, 0, 0, 0.16)";
        ctx.beginPath();
        ctx.ellipse(
          px + tile * (0.2 + n3 * 0.6),
          py + tile * (0.2 + n2 * 0.58),
          tile * 0.035,
          tile * 0.022,
          n1 * 3,
          0,
          Math.PI * 2
        );
        ctx.fill();
      }

      if (n3 > 0.74) {
        ctx.strokeStyle = "rgba(0, 0, 0, 0.34)";
        ctx.lineWidth = 0.8;
        ctx.beginPath();
        ctx.moveTo(px + tile * 0.2, py + tile * 0.3);
        ctx.lineTo(px + tile * 0.45, py + tile * 0.47);
        ctx.lineTo(px + tile * 0.35, py + tile * 0.67);
        ctx.stroke();
      }

      if (n4 > 0.9) {
        ctx.strokeStyle = "rgba(83, 104, 68, 0.34)";
        ctx.lineWidth = Math.max(1, tile * 0.03);
        ctx.beginPath();
        ctx.moveTo(px + tile * 0.14, py + tile * 0.82);
        ctx.quadraticCurveTo(px + tile * 0.36, py + tile * 0.65, px + tile * 0.44, py + tile * 0.82);
        ctx.stroke();
      }

      if (n2 > 0.92 && !state.special.has(cellKey(x, y))) {
        drawBones(px + tile * 0.5, py + tile * 0.55, tile);
      }
    }
  }

  function drawBones(cx, cy, tile) {
    ctx.save();
    ctx.strokeStyle = "rgba(189, 170, 134, 0.24)";
    ctx.lineWidth = Math.max(1, tile * 0.024);
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(cx - tile * 0.12, cy - tile * 0.04);
    ctx.lineTo(cx + tile * 0.07, cy + tile * 0.07);
    ctx.moveTo(cx - tile * 0.03, cy + tile * 0.08);
    ctx.lineTo(cx + tile * 0.12, cy - tile * 0.03);
    ctx.stroke();
    ctx.fillStyle = "rgba(189, 170, 134, 0.22)";
    ctx.beginPath();
    ctx.arc(cx + tile * 0.11, cy - tile * 0.04, tile * 0.028, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawWallTile(x, y, px, py, tile, layout, seed) {
    const n1 = hash2(x, y, seed + 5);
    const n2 = hash2(x, y, seed + 19);
    const n3 = hash2(x, y, seed + 37);

    const gradient = ctx.createLinearGradient(px, py, px, py + tile);
    gradient.addColorStop(0, n1 > 0.55 ? "#2a2319" : "#251f16");
    gradient.addColorStop(0.45, n1 > 0.5 ? "#211b13" : "#1e1912");
    gradient.addColorStop(1, "#13100b");
    ctx.fillStyle = gradient;
    ctx.fillRect(px, py, tile, tile);

    // Only the cap and floor-facing edges catch the lantern. The wall mass
    // itself stays dark, letting the flagstone corridors lead the eye.
    ctx.fillStyle = "rgba(222, 185, 122, 0.16)";
    ctx.fillRect(px + 1, py + 1, tile - 2, Math.max(1.5, tile * 0.04));
    ctx.fillStyle = "rgba(0, 0, 0, 0.34)";
    ctx.fillRect(px + 1, py + tile - Math.max(1.5, tile * 0.05), tile - 2, Math.max(1.5, tile * 0.04));

    if (tile > 15) {
      ctx.strokeStyle = "rgba(5, 4, 3, 0.42)";
      ctx.lineWidth = Math.max(1, tile * 0.018);
      const split = tile * (0.42 + n2 * 0.16);
      const seam = (n2 + 0.2) * 0.52;
      ctx.beginPath();
      ctx.moveTo(px + tile * (0.46 + n3 * 0.16), py + tile * seam);
      ctx.lineTo(px + tile * (0.46 + n3 * 0.16), py + split);
      ctx.lineTo(px + tile * (0.28 + n2 * 0.54), py + split);
      ctx.stroke();

      if (n3 > 0.68) {
        ctx.strokeStyle = "rgba(4, 3, 2, 0.34)";
        ctx.beginPath();
        ctx.moveTo(px + tile * 0.18, py + tile * 0.2);
        ctx.lineTo(px + tile * 0.4, py + tile * 0.35);
        ctx.lineTo(px + tile * 0.36, py + tile * 0.54);
        ctx.stroke();
      }

      if (n2 > 0.8) {
        ctx.strokeStyle = "rgba(183, 146, 91, 0.11)";
        ctx.beginPath();
        ctx.moveTo(px + tile * 0.65, py + tile * 0.2);
        ctx.lineTo(px + tile * 0.75, py + tile * 0.3);
        ctx.stroke();
      }
    }

    // Edges that touch open floor get a touch of lantern bounce.
    const rightFloor = x + 1 < layout.width && layout.grid[y][x + 1] === 0;
    const leftFloor = x - 1 >= 0 && layout.grid[y][x - 1] === 0;
    const downFloor = y + 1 < layout.height && layout.grid[y + 1][x] === 0;
    const upFloor = y - 1 >= 0 && layout.grid[y - 1][x] === 0;
    if (rightFloor || leftFloor || downFloor || upFloor) {
      ctx.strokeStyle = "rgba(214, 174, 111, 0.13)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      if (rightFloor) {
        ctx.moveTo(px + tile - 0.5, py + 2);
        ctx.lineTo(px + tile - 0.5, py + tile - 2);
      }
      if (leftFloor) {
        ctx.moveTo(px + 0.5, py + 2);
        ctx.lineTo(px + 0.5, py + tile - 2);
      }
      if (downFloor) {
        ctx.moveTo(px + 2, py + tile - 0.5);
        ctx.lineTo(px + tile - 2, py + tile - 0.5);
      }
      if (upFloor) {
        ctx.moveTo(px + 2, py + 0.5);
        ctx.lineTo(px + tile - 2, py + 0.5);
      }
      ctx.stroke();
    }
  }

  function drawMushrooms(px, py, tile, n) {
    const cx = px + tile * (0.24 + n * 0.48);
    const cy = py + tile * (0.64 + n * 0.12);
    const size = tile * 0.035;
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, size * 4);
    glow.addColorStop(0, "rgba(95, 204, 173, 0.13)");
    glow.addColorStop(1, "rgba(95, 204, 173, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(cx, cy, size * 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = "rgba(114, 187, 159, 0.65)";
    ctx.beginPath();
    ctx.ellipse(cx, cy, size * 2.2, size * 1.25, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "rgba(174, 228, 196, 0.5)";
    ctx.fillRect(cx - size * 0.25, cy, Math.max(1, size * 0.5), size * 1.8);
    if (n > 0.62) {
      ctx.beginPath();
      ctx.ellipse(cx + size * 2.3, cy + size * 0.7, size * 1.45, size * 0.9, 0, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawDecor(x, y, px, py, tile, seed) {
    if (state.special.has(cellKey(x, y))) return;
    const n = hash2(x, y, seed + 101);
    if (n > 0.93) drawMushrooms(px, py, tile, n);
    else if (n > 0.82) {
      ctx.fillStyle = "rgba(114, 99, 76, 0.22)";
      const bx = px + tile * (0.26 + hash2(x, y, seed + 7) * 0.45);
      const by = py + tile * (0.35 + hash2(x, y, seed + 8) * 0.4);
      ctx.beginPath();
      ctx.ellipse(bx, by, tile * 0.035, tile * 0.022, 0.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "rgba(86, 74, 56, 0.22)";
      ctx.beginPath();
      ctx.ellipse(bx + tile * 0.08, by + tile * 0.05, tile * 0.025, tile * 0.016, -0.2, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function drawStartSigil(px, py, tile) {
    const cx = px + tile * 0.5;
    const cy = py + tile * 0.5;
    ctx.save();
    ctx.strokeStyle = "rgba(203, 160, 96, 0.18)";
    ctx.lineWidth = Math.max(1, tile * 0.018);
    ctx.setLineDash([tile * 0.06, tile * 0.08]);
    ctx.beginPath();
    ctx.arc(cx, cy, tile * 0.28, 0, Math.PI * 2);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.strokeStyle = "rgba(214, 172, 105, 0.2)";
    ctx.beginPath();
    ctx.moveTo(cx, cy - tile * 0.12);
    ctx.lineTo(cx + tile * 0.1, cy);
    ctx.lineTo(cx, cy + tile * 0.12);
    ctx.lineTo(cx - tile * 0.1, cy);
    ctx.closePath();
    ctx.stroke();
    ctx.restore();
  }

  function drawExit(px, py, tile, time, seen) {
    if (!seen) return;
    const layout = state.maze;
    const cx = px + tile * 0.5;
    const cy = py + tile * 0.5;
    const open = state.exitOpen;
    const pulse = 0.5 + 0.5 * Math.sin(time * 2.6);
    const color = open ? "#72d8c2" : "#a38556";

    ctx.save();
    ctx.translate(cx, cy);
    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.46);
    glow.addColorStop(0, open ? "rgba(91, 222, 199, 0.24)" : "rgba(190, 151, 87, 0.08)");
    glow.addColorStop(1, open ? "rgba(91, 222, 199, 0)" : "rgba(190, 151, 87, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(0, 0, tile * 0.46, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = "rgba(0, 0, 0, 0.3)";
    ctx.lineWidth = Math.max(1, tile * 0.02);
    ctx.beginPath();
    ctx.arc(0, 0, tile * 0.3, 0, Math.PI * 2);
    ctx.stroke();

    ctx.strokeStyle = open
      ? "rgba(112, 221, 199, " + (0.58 + pulse * 0.24) + ")"
      : "rgba(164, 130, 77, 0.45)";
    ctx.lineWidth = Math.max(1.1, tile * 0.027);
    ctx.setLineDash([tile * 0.1, tile * 0.06]);
    ctx.lineDashOffset = open ? -time * tile * 0.16 : time * tile * 0.04;
    ctx.beginPath();
    ctx.arc(0, 0, tile * 0.25, 0, Math.PI * 2);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.rotate(open ? time * 0.65 : time * 0.12);
    ctx.strokeStyle = open ? "rgba(148, 245, 224, 0.7)" : "rgba(154, 121, 71, 0.25)";
    ctx.lineWidth = Math.max(1, tile * 0.018);
    for (let i = 0; i < 3; i += 1) {
      ctx.beginPath();
      ctx.arc(0, 0, tile * 0.19, (i * Math.PI * 2) / 3, (i * Math.PI * 2) / 3 + 0.9);
      ctx.stroke();
    }
    ctx.rotate(open ? -time * 0.65 : -time * 0.12);

    // Three sockets around the seal show whether the floor is complete.
    for (let i = 0; i < 3; i += 1) {
      const angle = -Math.PI / 2 + (i * Math.PI * 2) / 3;
      const sx = Math.cos(angle) * tile * 0.36;
      const sy = Math.sin(angle) * tile * 0.36;
      ctx.save();
      ctx.translate(sx, sy);
      ctx.rotate(Math.PI / 4);
      ctx.fillStyle = i < state.shards || open ? "rgba(241, 191, 105, 0.88)" : "rgba(89, 76, 56, 0.65)";
      ctx.fillRect(-tile * 0.022, -tile * 0.022, tile * 0.044, tile * 0.044);
      ctx.restore();
    }

    ctx.fillStyle = open ? "rgba(182, 255, 236, 0.8)" : "rgba(202, 166, 99, 0.25)";
    ctx.beginPath();
    ctx.arc(0, 0, Math.max(1.4, tile * 0.035), 0, Math.PI * 2);
    ctx.fill();

    if (open) {
      ctx.strokeStyle = "rgba(118, 231, 210, " + (0.12 + pulse * 0.16) + ")";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(0, 0, tile * (0.31 + pulse * 0.07), 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawTrap(px, py, tile, trap) {
    const cx = px + tile * 0.5;
    const cy = py + tile * 0.5;
    const s = tile * 0.3;
    ctx.save();
    ctx.translate(cx, cy);

    const plate = ctx.createLinearGradient(0, -s, 0, s);
    plate.addColorStop(0, "rgba(52, 43, 32, 0.7)");
    plate.addColorStop(1, "rgba(20, 16, 12, 0.78)");
    ctx.fillStyle = plate;
    ctx.fillRect(-s, -s, s * 2, s * 2);
    ctx.strokeStyle = trap.spent ? "rgba(112, 86, 62, 0.26)" : "rgba(193, 111, 78, 0.44)";
    ctx.lineWidth = 1;
    ctx.strokeRect(-s, -s, s * 2, s * 2);
    ctx.strokeStyle = trap.spent ? "rgba(100, 77, 55, 0.2)" : "rgba(157, 80, 55, 0.3)";
    ctx.beginPath();
    ctx.moveTo(-s * 0.82, -s * 0.82);
    ctx.lineTo(s * 0.82, s * 0.82);
    ctx.moveTo(s * 0.82, -s * 0.82);
    ctx.lineTo(-s * 0.82, s * 0.82);
    ctx.stroke();

    if (trap.spent) {
      // Flattened nubs and a dried stain remain after the mechanism fires.
      ctx.fillStyle = "rgba(89, 77, 60, 0.58)";
      for (let i = 0; i < 4; i += 1) {
        const ix = i % 2 === 0 ? -1 : 1;
        const iy = i < 2 ? -1 : 1;
        ctx.beginPath();
        ctx.ellipse(ix * s * 0.34, iy * s * 0.34, s * 0.13, s * 0.075, i * 0.7, 0, Math.PI * 2);
        ctx.fill();
      }
    } else {
      for (let i = 0; i < 4; i += 1) {
        const ix = i % 2 === 0 ? -1 : 1;
        const iy = i < 2 ? -1 : 1;
        const sx = ix * s * 0.38;
        const sy = iy * s * 0.38;
        const spike = ctx.createLinearGradient(sx, sy - s * 0.44, sx, sy + s * 0.26);
        spike.addColorStop(0, "#e0cda6");
        spike.addColorStop(0.45, "#a8916a");
        spike.addColorStop(1, "#584a35");
        ctx.fillStyle = spike;
        ctx.beginPath();
        ctx.moveTo(sx - s * 0.17, sy + s * 0.24);
        ctx.lineTo(sx + s * 0.17, sy + s * 0.24);
        ctx.lineTo(sx, sy - s * 0.44);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = "rgba(35, 25, 18, 0.65)";
        ctx.lineWidth = 0.8;
        ctx.stroke();
        ctx.fillStyle = "rgba(255, 244, 213, 0.35)";
        ctx.beginPath();
        ctx.moveTo(sx - s * 0.03, sy - s * 0.35);
        ctx.lineTo(sx + s * 0.03, sy - s * 0.35);
        ctx.lineTo(sx + s * 0.055, sy + s * 0.18);
        ctx.lineTo(sx + s * 0.015, sy + s * 0.18);
        ctx.closePath();
        ctx.fill();
      }
    }
    ctx.restore();
  }

  function drawGold(px, py, tile, time, item) {
    if (item.collected) return;
    const cx = px + tile * 0.5;
    const cy = py + tile * 0.54;
    const shimmer = 0.65 + 0.35 * Math.sin(time * 3.1 + (item.x + item.y) * 2.3);
    ctx.save();
    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, tile * 0.28);
    glow.addColorStop(0, "rgba(235, 185, 95, 0.12)");
    glow.addColorStop(1, "rgba(235, 185, 95, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(cx, cy, tile * 0.28, 0, Math.PI * 2);
    ctx.fill();

    const coins = [
      { x: -tile * 0.075, y: 0, r: tile * 0.09 },
      { x: tile * 0.07, y: tile * 0.015, r: tile * 0.075 },
      { x: -tile * 0.015, y: -tile * 0.055, r: tile * 0.065 }
    ];
    coins.forEach(function (coin, i) {
      ctx.fillStyle = i === 1 ? "#c88c3e" : "#e0ad5b";
      ctx.beginPath();
      ctx.ellipse(cx + coin.x, cy + coin.y, coin.r, coin.r * 0.42, -0.18, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "rgba(85, 53, 22, 0.45)";
      ctx.lineWidth = 0.75;
      ctx.stroke();
    });
    ctx.globalAlpha = 0.55 * shimmer;
    ctx.fillStyle = "#fff2c6";
    ctx.fillRect(cx + tile * 0.11, cy - tile * 0.09, Math.max(1, tile * 0.018), Math.max(1, tile * 0.018));
    ctx.restore();
  }

  function drawPotion(px, py, tile, time, item) {
    if (item.collected) return;
    const cx = px + tile * 0.5;
    const cy = py + tile * 0.53;
    const bob = Math.sin(time * 2.2 + item.x * 1.7) * tile * 0.008;
    ctx.save();
    ctx.translate(cx, cy + bob);
    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.27);
    glow.addColorStop(0, "rgba(190, 79, 83, 0.15)");
    glow.addColorStop(1, "rgba(190, 79, 83, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(0, 0, tile * 0.27, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = "rgba(224, 186, 134, 0.68)";
    ctx.lineWidth = Math.max(0.9, tile * 0.018);
    ctx.beginPath();
    ctx.moveTo(-tile * 0.04, -tile * 0.15);
    ctx.lineTo(tile * 0.04, -tile * 0.15);
    ctx.stroke();

    ctx.fillStyle = "rgba(26, 21, 17, 0.8)";
    ctx.beginPath();
    ctx.moveTo(-tile * 0.055, -tile * 0.13);
    ctx.lineTo(tile * 0.055, -tile * 0.13);
    ctx.lineTo(tile * 0.115, tile * 0.03);
    ctx.quadraticCurveTo(tile * 0.13, tile * 0.16, 0, tile * 0.17);
    ctx.quadraticCurveTo(-tile * 0.13, tile * 0.16, -tile * 0.115, tile * 0.03);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "rgba(201, 81, 77, 0.85)";
    ctx.beginPath();
    ctx.moveTo(-tile * 0.09, tile * 0.055);
    ctx.quadraticCurveTo(-tile * 0.09, tile * 0.13, 0, tile * 0.14);
    ctx.quadraticCurveTo(tile * 0.09, tile * 0.13, tile * 0.09, tile * 0.055);
    ctx.quadraticCurveTo(0, tile * 0.09, -tile * 0.09, tile * 0.055);
    ctx.fill();
    ctx.fillStyle = "rgba(255, 191, 163, 0.5)";
    ctx.fillRect(-tile * 0.07, -tile * 0.08, Math.max(1, tile * 0.018), tile * 0.035);
    ctx.restore();
  }

  function drawShard(px, py, tile, time, item) {
    if (item.collected) return;
    const cx = px + tile * 0.5;
    const cy = py + tile * 0.49 + Math.sin(time * 2.3 + item.id * 2.1) * tile * 0.04;
    const pulse = 0.72 + 0.28 * Math.sin(time * 2.8 + item.id);
    ctx.save();
    ctx.translate(cx, cy);

    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.62);
    glow.addColorStop(0, "rgba(255, 207, 121, 0.4)");
    glow.addColorStop(0.4, "rgba(238, 174, 82, 0.16)");
    glow.addColorStop(1, "rgba(231, 170, 76, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(0, 0, tile * 0.62, 0, Math.PI * 2);
    ctx.fill();

    // A slow orbit of warm motes and a faint containment ring make the shard
    // legible even when its tile shares the same amber palette as the room.
    const orbit = time * 1.4 + item.id * 2.1;
    ctx.strokeStyle = "rgba(247, 201, 116, 0.18)";
    ctx.lineWidth = Math.max(0.7, tile * 0.01);
    ctx.beginPath();
    ctx.ellipse(0, 0, tile * 0.24, tile * 0.085, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillStyle = "rgba(255, 232, 170, 0.8)";
    for (let i = 0; i < 3; i += 1) {
      const angle = orbit + i * ((Math.PI * 2) / 3);
      ctx.beginPath();
      ctx.arc(
        Math.cos(angle) * tile * 0.24,
        Math.sin(angle) * tile * 0.085 - tile * 0.04,
        Math.max(0.9, tile * 0.016),
        0,
        Math.PI * 2
      );
      ctx.fill();
    }

    ctx.scale(1, 1.12);
    const w = tile * 0.135;
    const h = tile * 0.255;
    const grad = ctx.createLinearGradient(0, -h, 0, h);
    grad.addColorStop(0, "#fff3c9");
    grad.addColorStop(0.35, "#f4c471");
    grad.addColorStop(0.78, "#d18b37");
    grad.addColorStop(1, "#9b5b24");
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(0, -h);
    ctx.lineTo(w, -h * 0.18);
    ctx.lineTo(0, h);
    ctx.lineTo(-w, -h * 0.18);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = "rgba(255, 239, 191, 0.55)";
    ctx.lineWidth = Math.max(0.7, tile * 0.012);
    ctx.stroke();

    ctx.fillStyle = "rgba(255, 249, 219, 0.5)";
    ctx.beginPath();
    ctx.moveTo(0, -h);
    ctx.lineTo(w * 0.42, -h * 0.2);
    ctx.lineTo(0, h * 0.82);
    ctx.lineTo(-w * 0.42, -h * 0.2);
    ctx.closePath();
    ctx.fill();

    ctx.strokeStyle = "rgba(101, 56, 20, 0.44)";
    ctx.lineWidth = 0.7;
    ctx.beginPath();
    ctx.moveTo(0, -h);
    ctx.lineTo(0, h);
    ctx.moveTo(-w, -h * 0.18);
    ctx.lineTo(w, -h * 0.18);
    ctx.stroke();

    ctx.globalAlpha = 0.35 + pulse * 0.4;
    ctx.fillStyle = "#fff2c4";
    ctx.beginPath();
    ctx.arc(w * 1.7, -h * 0.9, Math.max(0.7, tile * 0.014), 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawTorchBase(torch, px, py, tile) {
    const cx = px + tile * 0.5;
    const cy = py + tile * 0.56;
    ctx.save();
    ctx.fillStyle = "rgba(14, 11, 7, 0.55)";
    ctx.beginPath();
    ctx.ellipse(cx, cy + tile * 0.06, tile * 0.08, tile * 0.035, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "rgba(91, 68, 41, 0.7)";
    ctx.lineWidth = Math.max(1, tile * 0.025);
    ctx.beginPath();
    ctx.moveTo(cx, cy + tile * 0.07);
    ctx.lineTo(cx, cy - tile * 0.05);
    ctx.stroke();
    ctx.fillStyle = "rgba(113, 82, 46, 0.8)";
    ctx.fillRect(cx - tile * 0.045, cy - tile * 0.065, tile * 0.09, tile * 0.06);
    ctx.restore();
  }

  function drawTorchFlame(torch, px, py, tile, time) {
    const cx = px + tile * 0.5;
    const cy = py + tile * 0.47;
    const flicker = 0.84 + 0.16 * Math.sin(time * 9.3 + torch.phase) + 0.05 * Math.sin(time * 23 + torch.index);
    const height = tile * 0.13 * flicker;
    const width = tile * 0.055 * (0.9 + 0.1 * Math.sin(time * 7 + torch.phase));

    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, tile * 0.56);
    glow.addColorStop(0, "rgba(255, 164, 67, 0.23)");
    glow.addColorStop(0.4, "rgba(244, 128, 45, 0.08)");
    glow.addColorStop(1, "rgba(244, 128, 45, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(cx, cy, tile * 0.56, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "rgba(255, 130, 42, 0.85)";
    ctx.beginPath();
    ctx.moveTo(cx, cy + tile * 0.04);
    ctx.bezierCurveTo(
      cx - width * 1.6,
      cy + tile * 0.02,
      cx - width * 1.15,
      cy - height * 0.55,
      cx,
      cy - height
    );
    ctx.bezierCurveTo(
      cx + width * 1.45,
      cy - height * 0.58,
      cx + width * 1.3,
      cy + tile * 0.01,
      cx,
      cy + tile * 0.04
    );
    ctx.fill();

    ctx.fillStyle = "rgba(255, 226, 146, 0.92)";
    ctx.beginPath();
    ctx.moveTo(cx, cy + tile * 0.025);
    ctx.bezierCurveTo(
      cx - width * 0.72,
      cy,
      cx - width * 0.5,
      cy - height * 0.42,
      cx,
      cy - height * 0.68
    );
    ctx.bezierCurveTo(
      cx + width * 0.75,
      cy - height * 0.4,
      cx + width * 0.65,
      cy,
      cx,
      cy + tile * 0.025
    );
    ctx.fill();

    ctx.globalAlpha = 0.8;
    ctx.fillStyle = "#fff9df";
    ctx.beginPath();
    ctx.ellipse(cx, cy - height * 0.22, width * 0.3, height * 0.36, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawPlayer(time) {
    if (!state.player) return;
    const player = state.player;
    const tile = view.tile;
    const px = view.ox + (player.renderX + 0.5) * tile;
    const py = view.oy + (player.renderY + 0.5) * tile;
    const walking = Math.abs(player.renderX - player.x) + Math.abs(player.renderY - player.y) > 0.03;
    const walkWave = walking ? Math.sin(time * 18) : Math.sin(time * 2.4) * 0.4;
    const bob = (walking ? Math.abs(Math.sin(time * 18)) : Math.sin(time * 2.4) * 0.25) * tile * 0.025;
    const u = tile * 1.14;
    const facing = player.facing;
    const bump = player.bump > 0 ? Math.sin(time * 55) * tile * 0.025 : 0;

    ctx.save();
    ctx.translate(px + bump * (facing === "left" ? -1 : facing === "right" ? 1 : 0), py + bob);

    // shadow
    ctx.fillStyle = "rgba(0, 0, 0, 0.46)";
    ctx.beginPath();
    ctx.ellipse(0, u * 0.28, u * 0.21, u * 0.075, 0, 0, Math.PI * 2);
    ctx.fill();

    // boots, animated independently of the cloak
    ctx.fillStyle = "#241d15";
    ctx.beginPath();
    ctx.ellipse(
      -u * 0.075 + walkWave * u * 0.025,
      u * 0.218,
      u * 0.055,
      u * 0.035,
      0,
      0,
      Math.PI * 2
    );
    ctx.ellipse(
      u * 0.075 - walkWave * u * 0.025,
      u * 0.218,
      u * 0.055,
      u * 0.035,
      0,
      0,
      Math.PI * 2
    );
    ctx.fill();

    // cloak silhouette
    const cloak = ctx.createLinearGradient(0, -u * 0.28, 0, u * 0.24);
    cloak.addColorStop(0, "#6b867a");
    cloak.addColorStop(0.52, "#49665d");
    cloak.addColorStop(1, "#263a35");
    ctx.fillStyle = cloak;
    ctx.strokeStyle = "rgba(12, 15, 12, 0.82)";
    ctx.lineWidth = Math.max(0.9, u * 0.018);
    ctx.beginPath();
    ctx.moveTo(-u * 0.155, u * 0.225);
    ctx.quadraticCurveTo(-u * 0.27, u * 0.04, -u * 0.14, -u * 0.12);
    ctx.quadraticCurveTo(0, -u * 0.245, u * 0.14, -u * 0.12);
    ctx.quadraticCurveTo(u * 0.27, u * 0.04, u * 0.155, u * 0.225);
    ctx.quadraticCurveTo(0, u * 0.275, -u * 0.155, u * 0.225);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // cape split / rim light
    ctx.strokeStyle = "rgba(219, 198, 151, 0.34)";
    ctx.lineWidth = Math.max(0.75, u * 0.012);
    ctx.beginPath();
    ctx.moveTo(-u * 0.1, u * 0.15);
    ctx.quadraticCurveTo(-u * 0.04, u * 0.04, -u * 0.07, -u * 0.06);
    ctx.stroke();
    ctx.strokeStyle = "rgba(108, 194, 171, 0.18)";
    ctx.beginPath();
    ctx.moveTo(u * 0.11, u * 0.12);
    ctx.lineTo(u * 0.17, u * 0.2);
    ctx.stroke();

    // gold clasp / scarf
    ctx.fillStyle = "#d6a255";
    ctx.beginPath();
    ctx.ellipse(0, -u * 0.075, u * 0.045, u * 0.022, 0, 0, Math.PI * 2);
    ctx.fill();

    // hood
    const hood = ctx.createRadialGradient(-u * 0.03, -u * 0.16, 0, 0, -u * 0.12, u * 0.19);
    hood.addColorStop(0, "#e4d3ad");
    hood.addColorStop(0.65, "#c3ab82");
    hood.addColorStop(1, "#8d7657");
    ctx.fillStyle = hood;
    ctx.strokeStyle = "rgba(48, 36, 24, 0.72)";
    ctx.lineWidth = Math.max(0.8, u * 0.015);
    ctx.beginPath();
    ctx.arc(0, -u * 0.13, u * 0.15, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // face inside the hood
    const faceOffset = facing === "left" ? -u * 0.035 : facing === "right" ? u * 0.035 : 0;
    if (facing !== "up") {
      ctx.fillStyle = "#201913";
      ctx.beginPath();
      ctx.ellipse(faceOffset, -u * 0.105, u * 0.082, u * 0.068, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "rgba(246, 222, 174, 0.8)";
      const eyeY = -u * 0.12;
      const eyeGap = u * 0.026;
      ctx.beginPath();
      ctx.arc(faceOffset - eyeGap, eyeY, Math.max(0.65, u * 0.011), 0, Math.PI * 2);
      ctx.arc(faceOffset + eyeGap, eyeY, Math.max(0.65, u * 0.011), 0, Math.PI * 2);
      ctx.fill();
    } else {
      ctx.strokeStyle = "rgba(79, 61, 41, 0.55)";
      ctx.lineWidth = Math.max(0.7, u * 0.012);
      ctx.beginPath();
      ctx.arc(0, -u * 0.13, u * 0.095, 0.15, Math.PI - 0.15);
      ctx.stroke();
    }

    // hood peak and rim
    ctx.strokeStyle = "rgba(246, 225, 184, 0.35)";
    ctx.lineWidth = Math.max(0.7, u * 0.011);
    ctx.beginPath();
    ctx.arc(0, -u * 0.13, u * 0.15, -2.7, -1.5);
    ctx.stroke();

    // lantern on the side of the facing direction
    const side = facing === "left" ? -1 : 1;
    const lanternX = side * u * 0.22;
    const lanternY = u * 0.02;
    ctx.strokeStyle = "rgba(28, 20, 12, 0.85)";
    ctx.lineWidth = Math.max(0.8, u * 0.014);
    ctx.beginPath();
    ctx.arc(lanternX, lanternY - u * 0.015, u * 0.045, Math.PI, Math.PI * 2);
    ctx.stroke();
    const lanternGlow = ctx.createRadialGradient(lanternX, lanternY + u * 0.02, 0, lanternX, lanternY + u * 0.02, u * 0.28);
    lanternGlow.addColorStop(0, "rgba(255, 193, 96, 0.28)");
    lanternGlow.addColorStop(1, "rgba(255, 163, 65, 0)");
    ctx.fillStyle = lanternGlow;
    ctx.beginPath();
    ctx.arc(lanternX, lanternY + u * 0.02, u * 0.28, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#2b2117";
    ctx.fillRect(lanternX - u * 0.04, lanternY, u * 0.08, u * 0.085);
    ctx.fillStyle = "#f6c36e";
    ctx.fillRect(lanternX - u * 0.026, lanternY + u * 0.018, u * 0.052, u * 0.045);
    ctx.fillStyle = "rgba(255, 249, 217, 0.9)";
    ctx.fillRect(lanternX - u * 0.009, lanternY + u * 0.026, u * 0.018, u * 0.022);
    ctx.strokeStyle = "rgba(92, 58, 25, 0.7)";
    ctx.lineWidth = Math.max(0.65, u * 0.01);
    ctx.strokeRect(lanternX - u * 0.04, lanternY, u * 0.08, u * 0.085);

    // The equipped weapon determines the shape and colour of the swing arc.
    if (state.attackAnim > 0) {
      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
      const weapon = weaponsApi
        ? weaponsApi.getWeapon(state.attackWeapon || (state.weapon && state.weapon.id))
        : null;
      const rgb = weapon ? weapon.glow : "255, 219, 143";
      const pattern = weapon ? weapon.pattern : "single";
      const angle =
        state.attackDir === "right"
          ? 0
          : state.attackDir === "down"
            ? Math.PI / 2
            : state.attackDir === "left"
              ? Math.PI
              : -Math.PI / 2;
      const reach = pattern === "line" ? 1.55 : pattern === "cleave" ? 0.92 : 1;
      const spread = pattern === "cleave" ? 1.28 : pattern === "line" ? 0.42 : 0.95;
      ctx.save();
      ctx.rotate(angle);
      ctx.globalCompositeOperation = "lighter";
      ctx.globalAlpha = Math.max(0, 1 - phase) * 0.92;
      ctx.strokeStyle = "rgba(" + rgb + ", 0.95)";
      ctx.lineWidth = Math.max(1, u * (state.attackWeapon === "maul" ? 0.052 : 0.04));
      ctx.beginPath();
      ctx.arc(u * 0.07, 0, u * (0.32 + phase * 0.2) * reach, -spread, spread);
      ctx.stroke();
      ctx.strokeStyle = "rgba(255, 248, 219, 0.82)";
      ctx.lineWidth = Math.max(0.7, u * 0.016);
      ctx.beginPath();
      ctx.arc(u * 0.07, 0, u * (0.24 + phase * 0.2) * reach, -spread * 0.72, spread * 0.72);
      ctx.stroke();
      // A short thrust line reads as reach for the glaive and as a lunging
      // strike for the other blades.
      ctx.strokeStyle = "rgba(" + rgb + ", 0.58)";
      ctx.lineWidth = Math.max(0.6, u * 0.013);
      ctx.beginPath();
      ctx.moveTo(0, u * 0.02);
      ctx.lineTo(u * (pattern === "line" ? 2.05 : 0.58) * (0.7 + phase * 0.45), u * 0.02);
      ctx.stroke();
      ctx.restore();
    }

    ctx.restore();
  }

  function drawWisp(wisp, time) {
    if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
    const tile = view.tile;
    const cx = view.ox + (wisp.renderX + 0.5) * tile;
    const cy = view.oy + (wisp.renderY + 0.5) * tile;
    const chasing = wisp.alerted;
    const bob = Math.sin(time * 2.15 + wisp.phase) * tile * 0.045;
    const flicker = 0.82 + 0.18 * Math.sin(time * 8.1 + wisp.phase * 2);
    const accent = chasing ? "213, 107, 83" : "126, 220, 198";
    const bodyW = tile * 0.2;

    ctx.save();
    ctx.translate(cx, cy + bob);

    ctx.globalCompositeOperation = "lighter";
    const aura = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * (chasing ? 0.7 : 0.54));
    aura.addColorStop(0, "rgba(" + accent + ", " + (chasing ? 0.24 : 0.16) + ")");
    aura.addColorStop(0.48, "rgba(" + accent + ", 0.07)");
    aura.addColorStop(1, "rgba(" + accent + ", 0)");
    ctx.fillStyle = aura;
    ctx.beginPath();
    ctx.arc(0, 0, tile * (chasing ? 0.7 : 0.54), 0, Math.PI * 2);
    ctx.fill();
    ctx.globalCompositeOperation = "source-over";

    // Rising ribbons of grave-smoke.
    ctx.strokeStyle = "rgba(" + accent + ", " + (chasing ? 0.4 : 0.3) + ")";
    ctx.lineWidth = Math.max(0.8, tile * 0.016);
    ctx.lineCap = "round";
    for (let i = 0; i < 3; i += 1) {
      const drift = Math.sin(time * 2.6 + wisp.phase + i * 1.7) * tile * 0.05;
      const origin = (i - 1) * tile * 0.085;
      ctx.beginPath();
      ctx.moveTo(origin, tile * 0.12);
      ctx.bezierCurveTo(
        origin + drift,
        -tile * 0.02,
        origin - drift * 0.6,
        -tile * 0.22,
        origin + drift * 0.4,
        -tile * 0.38
      );
      ctx.stroke();
    }

    // Tattered cloak silhouette.
    const body = ctx.createLinearGradient(0, -tile * 0.28, 0, tile * 0.2);
    body.addColorStop(0, "rgba(186, 238, 226, 0.9)");
    body.addColorStop(0.4, "rgba(96, 163, 156, 0.85)");
    body.addColorStop(1, "rgba(19, 44, 43, 0.62)");
    ctx.fillStyle = body;
    ctx.strokeStyle = "rgba(" + accent + ", 0.55)";
    ctx.lineWidth = Math.max(0.8, tile * 0.012);
    ctx.beginPath();
    ctx.moveTo(-bodyW, tile * 0.14);
    ctx.quadraticCurveTo(-bodyW * 1.15, -tile * 0.18, 0, -tile * 0.27);
    ctx.quadraticCurveTo(bodyW * 1.15, -tile * 0.18, bodyW, tile * 0.14);
    ctx.lineTo(bodyW * 0.68, tile * 0.08);
    ctx.lineTo(bodyW * 0.5, tile * 0.2);
    ctx.lineTo(bodyW * 0.16, tile * 0.11);
    ctx.lineTo(0, tile * 0.22);
    ctx.lineTo(-bodyW * 0.2, tile * 0.1);
    ctx.lineTo(-bodyW * 0.52, tile * 0.19);
    ctx.lineTo(-bodyW * 0.66, tile * 0.08);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Hollow face and ember eyes.
    ctx.fillStyle = "rgba(9, 19, 19, 0.72)";
    ctx.beginPath();
    ctx.ellipse(0, -tile * 0.115, bodyW * 0.55, tile * 0.075, 0, 0, Math.PI * 2);
    ctx.fill();
    const eyeColor = chasing ? "rgba(255, 160, 120, 0.95)" : "rgba(255, 232, 173, 0.9)";
    ctx.fillStyle = eyeColor;
    ctx.shadowColor = eyeColor;
    ctx.shadowBlur = tile * 0.1;
    const eyeY = -tile * 0.12;
    const eyeX = tile * 0.048;
    ctx.beginPath();
    ctx.arc(-eyeX, eyeY, Math.max(0.9, tile * 0.017), 0, Math.PI * 2);
    ctx.arc(eyeX, eyeY, Math.max(0.9, tile * 0.017), 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;

    // A slow pulse travels down the body when it has noticed the player.
    if (chasing) {
      ctx.globalAlpha = 0.4 + 0.25 * Math.sin(time * 5 + wisp.phase);
      ctx.strokeStyle = "rgba(232, 140, 110, 0.7)";
      ctx.lineWidth = Math.max(0.7, tile * 0.012);
      ctx.beginPath();
      ctx.moveTo(-bodyW * 0.45, -tile * 0.02);
      ctx.quadraticCurveTo(0, tile * 0.04, bodyW * 0.45, -tile * 0.02);
      ctx.stroke();
      ctx.globalAlpha = 1;
    }

    ctx.fillStyle = "rgba(255, 226, 168, " + (0.35 + flicker * 0.3) + ")";
    ctx.beginPath();
    ctx.arc(0, tile * 0.015, Math.max(0.8, tile * 0.018), 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawParticles(tile) {
    state.particles.forEach(function (p) {
      if (p.dust) return;
      const alpha = clamp(p.life / p.maxLife, 0, 1);
      const screen = worldToScreen(p.x, p.y);
      ctx.globalAlpha = alpha;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(screen.x, screen.y, Math.max(0.8, p.size * tile), 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.globalAlpha = 1;
  }

  function drawDust(tile, time) {
    if (!state.dust.length) return;
    const w = view.w;
    const h = view.h;
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    state.dust.forEach(function (mote) {
      const x = ((mote.x * (w + 40) + time * mote.speed * 32) % (w + 40)) - 20;
      const y = mote.y * h + Math.sin(time * 0.35 + mote.phase) * 8;
      ctx.globalAlpha = mote.alpha * (0.6 + 0.4 * Math.sin(time * 0.7 + mote.phase));
      ctx.fillStyle = "#d5b57c";
      ctx.beginPath();
      ctx.arc(x, y, mote.size * Math.max(0.7, tile / 42), 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.restore();
    ctx.globalAlpha = 1;
  }

  function drawParticlesDust(tile) {
    state.particles.forEach(function (p) {
      if (!p.dust) return;
      const alpha = clamp(p.life / p.maxLife, 0, 1) * 0.6;
      const screen = worldToScreen(p.x, p.y);
      ctx.globalAlpha = alpha;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(screen.x, screen.y, Math.max(0.6, p.size * tile), 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.globalAlpha = 1;
  }

  /* ------------------------------------------------------------------ */
  /* Monster and weapon helpers                                         */
  /* ------------------------------------------------------------------ */

  function allMonsters() {
    return [].concat(state.wisps || [], state.sentries || [], state.bats || []);
  }

  function isMonsterAwake(monster) {
    if (!monster || monster.slain) return false;
    if (entitiesApi) return !entitiesApi.isDormant(monster, state.elapsed);
    return !(monster.dormantUntil > state.elapsed);
  }

  function visibleMonsters(preview) {
    return allMonsters().filter(function (monster) {
      if (!isMonsterAwake(monster)) return false;
      if (preview) return true;
      return Boolean(state.seen[monster.y] && state.seen[monster.y][monster.x]);
    });
  }

  function monsterGlowRgb(monster) {
    const kind = monster.kind || "wisp";
    if (kind === "sentry") {
      return monster.enraged ? "240, 124, 86" : monster.alerted ? "232, 170, 96" : "190, 176, 132";
    }
    if (kind === "bat") {
      return monster.alerted ? "255, 146, 98" : "196, 112, 82";
    }
    return monster.alerted ? "226, 116, 89" : "118, 220, 197";
  }

  function drawMonster(monster, time) {
    const kind = monster.kind || "wisp";
    if (kind === "sentry") drawSentry(monster, time);
    else if (kind === "bat") drawBat(monster, time);
    else drawWisp(monster, time);
  }

  function drawWeaponPickup(px, py, tile, time, item) {
    if (item.collected) return;
    const weapon = weaponsApi ? weaponsApi.getWeapon(item.id) : null;
    const accent = weapon ? weapon.accent : "#f2b55c";
    const rgb = weapon ? weapon.glow : "255, 198, 120";
    const icon = weapon ? weapon.icon : "blade";
    const cx = px + tile * 0.5;
    const cy = py + tile * 0.5 + Math.sin(time * 2.1 + item.x * 1.3) * tile * 0.025;
    const pointer = Math.sin(time * 1.7 + item.y) * 0.14 - 0.55;

    ctx.save();
    ctx.translate(cx, cy);

    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.52);
    glow.addColorStop(0, "rgba(" + rgb + ", 0.28)");
    glow.addColorStop(0.52, "rgba(" + rgb + ", 0.08)");
    glow.addColorStop(1, "rgba(" + rgb + ", 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(0, 0, tile * 0.52, 0, Math.PI * 2);
    ctx.fill();

    // A small rune circle on the flagstones marks a weapon as loot, not decor.
    ctx.strokeStyle = "rgba(" + rgb + ", 0.58)";
    ctx.lineWidth = Math.max(1, tile * 0.02);
    ctx.beginPath();
    ctx.ellipse(0, tile * 0.2, tile * 0.23, tile * 0.08, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillStyle = "rgba(" + rgb + ", 0.16)";
    ctx.beginPath();
    ctx.ellipse(0, tile * 0.2, tile * 0.23, tile * 0.08, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.rotate(pointer);
    ctx.lineCap = "round";

    if (icon === "hammer") {
      // Bonebreaker maul: long haft and a heavy squared head.
      ctx.strokeStyle = "#7c5a36";
      ctx.lineWidth = Math.max(1.5, tile * 0.055);
      ctx.beginPath();
      ctx.moveTo(0, tile * 0.27);
      ctx.lineTo(0, -tile * 0.12);
      ctx.stroke();
      const head = ctx.createLinearGradient(-tile * 0.17, 0, tile * 0.17, 0);
      head.addColorStop(0, "#c9b89b");
      head.addColorStop(0.5, accent);
      head.addColorStop(1, "#8f6c4a");
      ctx.fillStyle = head;
      ctx.strokeStyle = "rgba(35, 24, 16, 0.7)";
      ctx.lineWidth = Math.max(0.8, tile * 0.016);
      ctx.beginPath();
      ctx.moveTo(-tile * 0.17 + tile * 0.035, -tile * 0.25);
      ctx.arcTo(tile * 0.17, -tile * 0.25, tile * 0.17, -tile * 0.09, tile * 0.035);
      ctx.arcTo(tile * 0.17, -tile * 0.09, -tile * 0.17, -tile * 0.09, tile * 0.035);
      ctx.arcTo(-tile * 0.17, -tile * 0.09, -tile * 0.17, -tile * 0.25, tile * 0.035);
      ctx.arcTo(-tile * 0.17, -tile * 0.25, tile * 0.17, -tile * 0.25, tile * 0.035);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "rgba(255, 244, 220, 0.35)";
      ctx.fillRect(-tile * 0.12, -tile * 0.23, tile * 0.24, Math.max(1, tile * 0.022));
    } else if (icon === "glaive") {
      // Ashen glaive: a long shaft topped with a curved ember blade.
      ctx.strokeStyle = "#7c5a36";
      ctx.lineWidth = Math.max(1.3, tile * 0.045);
      ctx.beginPath();
      ctx.moveTo(0, tile * 0.3);
      ctx.lineTo(0, -tile * 0.08);
      ctx.stroke();
      const blade = ctx.createLinearGradient(0, -tile * 0.32, 0, -tile * 0.02);
      blade.addColorStop(0, "#fff2cc");
      blade.addColorStop(0.5, accent);
      blade.addColorStop(1, "#b8753a");
      ctx.fillStyle = blade;
      ctx.strokeStyle = "rgba(70, 44, 22, 0.65)";
      ctx.lineWidth = Math.max(0.7, tile * 0.014);
      ctx.beginPath();
      ctx.moveTo(0, -tile * 0.34);
      ctx.quadraticCurveTo(tile * 0.2, -tile * 0.2, tile * 0.12, -tile * 0.01);
      ctx.lineTo(0, -tile * 0.07);
      ctx.quadraticCurveTo(-tile * 0.04, -tile * 0.2, 0, -tile * 0.34);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    } else if (icon === "dagger") {
      // Twin fangs: two short blades fanned out from one grip.
      for (let i = -1; i <= 1; i += 2) {
        ctx.save();
        ctx.rotate(i * 0.32);
        const blade = ctx.createLinearGradient(0, -tile * 0.3, 0, tile * 0.06);
        blade.addColorStop(0, "#e9fff8");
        blade.addColorStop(0.45, accent);
        blade.addColorStop(1, "#3f7e71");
        ctx.fillStyle = blade;
        ctx.strokeStyle = "rgba(24, 48, 43, 0.7)";
        ctx.lineWidth = Math.max(0.7, tile * 0.014);
        ctx.beginPath();
        ctx.moveTo(0, -tile * 0.32);
        ctx.lineTo(tile * 0.055, -tile * 0.06);
        ctx.lineTo(0, tile * 0.05);
        ctx.lineTo(-tile * 0.055, -tile * 0.06);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        ctx.strokeStyle = "#6d4c2d";
        ctx.lineWidth = Math.max(1, tile * 0.03);
        ctx.beginPath();
        ctx.moveTo(0, tile * 0.04);
        ctx.lineTo(0, tile * 0.17);
        ctx.stroke();
        ctx.restore();
      }
    } else {
      // Fallback single ember blade.
      ctx.strokeStyle = "#6d4c2d";
      ctx.lineWidth = Math.max(1.2, tile * 0.04);
      ctx.beginPath();
      ctx.moveTo(0, tile * 0.16);
      ctx.lineTo(0, tile * 0.27);
      ctx.stroke();
      ctx.fillStyle = accent;
      ctx.beginPath();
      ctx.moveTo(0, -tile * 0.32);
      ctx.lineTo(tile * 0.06, -tile * 0.05);
      ctx.lineTo(0, tile * 0.15);
      ctx.lineTo(-tile * 0.06, -tile * 0.05);
      ctx.closePath();
      ctx.fill();
    }

    // A drifting glint signals that the weapon can be picked up.
    const glint = 0.45 + 0.55 * Math.sin(time * 4.2 + item.x * 2.7);
    ctx.globalAlpha = 0.35 + glint * 0.55;
    ctx.fillStyle = "#fff8dc";
    ctx.beginPath();
    ctx.arc(tile * 0.16, -tile * 0.22, Math.max(0.8, tile * 0.016), 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = 1;
    ctx.restore();
  }

  function drawSentry(sentry, time) {
    if (!isMonsterAwake(sentry)) return;
    const tile = view.tile;
    const cx = view.ox + (sentry.renderX + 0.5) * tile;
    const cy = view.oy + (sentry.renderY + 0.5) * tile;
    const alert = sentry.alerted;
    const enraged = sentry.enraged;
    const accent = enraged ? "240, 124, 86" : alert ? "232, 170, 96" : "190, 176, 132";
    const u = tile * 1.06;
    const bob = Math.sin(time * 2.2 + sentry.phase) * tile * 0.018;
    const sway = Math.sin(time * 1.6 + sentry.phase) * tile * 0.012;

    ctx.save();
    ctx.translate(cx + sway, cy + bob);

    // Aura.
    ctx.globalCompositeOperation = "lighter";
    const aura = ctx.createRadialGradient(0, -u * 0.04, 0, 0, -u * 0.04, u * 0.62);
    aura.addColorStop(0, "rgba(" + accent + ", " + (alert ? 0.22 : 0.13) + ")");
    aura.addColorStop(0.5, "rgba(" + accent + ", 0.06)");
    aura.addColorStop(1, "rgba(" + accent + ", 0)");
    ctx.fillStyle = aura;
    ctx.beginPath();
    ctx.arc(0, -u * 0.04, u * 0.62, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalCompositeOperation = "source-over";

    // Ground shadow.
    ctx.fillStyle = "rgba(0, 0, 0, 0.46)";
    ctx.beginPath();
    ctx.ellipse(0, u * 0.29, u * 0.22, u * 0.075, 0, 0, Math.PI * 2);
    ctx.fill();

    // Tattered tabard and armoured legs.
    ctx.fillStyle = "#2c2a26";
    ctx.fillRect(-u * 0.11, u * 0.14, u * 0.08, u * 0.15);
    ctx.fillRect(u * 0.03, u * 0.14, u * 0.08, u * 0.15);
    const tabard = ctx.createLinearGradient(0, -u * 0.05, 0, u * 0.25);
    tabard.addColorStop(0, enraged ? "#8e4a36" : "#5b6d63");
    tabard.addColorStop(1, "#252a26");
    ctx.fillStyle = tabard;
    ctx.strokeStyle = "rgba(10, 11, 10, 0.8)";
    ctx.lineWidth = Math.max(0.8, u * 0.016);
    ctx.beginPath();
    ctx.moveTo(-u * 0.12, -u * 0.08);
    ctx.lineTo(u * 0.12, -u * 0.08);
    ctx.lineTo(u * 0.14, u * 0.18);
    ctx.lineTo(u * 0.04, u * 0.24);
    ctx.lineTo(0, u * 0.18);
    ctx.lineTo(-u * 0.05, u * 0.25);
    ctx.lineTo(-u * 0.14, u * 0.18);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Ribcage bars across the tabard.
    ctx.strokeStyle = "rgba(216, 204, 176, " + (enraged ? 0.5 : 0.36) + ")";
    ctx.lineWidth = Math.max(0.7, u * 0.014);
    for (let i = 0; i < 3; i += 1) {
      const yy = u * (-0.02 + i * 0.07);
      ctx.beginPath();
      ctx.moveTo(-u * 0.09, yy);
      ctx.quadraticCurveTo(0, yy + u * 0.025, u * 0.09, yy);
      ctx.stroke();
    }

    // Pauldrons.
    ctx.fillStyle = "#7d7a70";
    ctx.strokeStyle = "rgba(24, 22, 18, 0.8)";
    ctx.lineWidth = Math.max(0.8, u * 0.015);
    ctx.beginPath();
    ctx.ellipse(-u * 0.15, -u * 0.07, u * 0.085, u * 0.06, -0.35, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.ellipse(u * 0.15, -u * 0.07, u * 0.085, u * 0.06, 0.35, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Skull helm.
    const helm = ctx.createRadialGradient(-u * 0.03, -u * 0.18, 0, 0, -u * 0.15, u * 0.16);
    helm.addColorStop(0, "#efe6cd");
    helm.addColorStop(0.62, "#c9bfa4");
    helm.addColorStop(1, "#7e755f");
    ctx.fillStyle = helm;
    ctx.strokeStyle = "rgba(42, 34, 24, 0.78)";
    ctx.lineWidth = Math.max(0.8, u * 0.015);
    ctx.beginPath();
    ctx.arc(0, -u * 0.16, u * 0.125, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Eye sockets and burning gaze.
    ctx.fillStyle = "rgba(12, 10, 8, 0.85)";
    ctx.beginPath();
    ctx.ellipse(-u * 0.045, -u * 0.165, u * 0.032, u * 0.038, 0, 0, Math.PI * 2);
    ctx.ellipse(u * 0.045, -u * 0.165, u * 0.032, u * 0.038, 0, 0, Math.PI * 2);
    ctx.fill();
    const eyeColor = enraged ? "#ff9a72" : alert ? "#ffd58a" : "#d8c28e";
    ctx.fillStyle = eyeColor;
    ctx.shadowColor = eyeColor;
    ctx.shadowBlur = tile * (alert ? 0.14 : 0.08);
    ctx.beginPath();
    ctx.arc(-u * 0.045, -u * 0.165, Math.max(0.8, u * 0.014), 0, Math.PI * 2);
    ctx.arc(u * 0.045, -u * 0.165, Math.max(0.8, u * 0.014), 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;

    // Jaw slit.
    ctx.strokeStyle = "rgba(26, 20, 14, 0.7)";
    ctx.lineWidth = Math.max(0.7, u * 0.012);
    ctx.beginPath();
    ctx.moveTo(-u * 0.05, -u * 0.085);
    ctx.lineTo(u * 0.05, -u * 0.085);
    ctx.stroke();

    // A jagged crack across the breastplate marks the first blade hit.
    if (enraged) {
      ctx.strokeStyle = "rgba(255, 154, 114, 0.85)";
      ctx.lineWidth = Math.max(0.9, u * 0.018);
      ctx.beginPath();
      ctx.moveTo(-u * 0.06, -u * 0.04);
      ctx.lineTo(-u * 0.005, u * 0.02);
      ctx.lineTo(-u * 0.035, u * 0.065);
      ctx.lineTo(u * 0.055, u * 0.12);
      ctx.stroke();
    }

    // Short sword held low at its side.
    ctx.strokeStyle = "#5d5142";
    ctx.lineWidth = Math.max(1.2, u * 0.03);
    ctx.beginPath();
    ctx.moveTo(u * 0.19, u * 0.11);
    ctx.lineTo(u * 0.27, -u * 0.16);
    ctx.stroke();
    ctx.strokeStyle = "rgba(226, 214, 189, 0.8)";
    ctx.lineWidth = Math.max(1.5, u * 0.035);
    ctx.beginPath();
    ctx.moveTo(u * 0.225, u * 0.01);
    ctx.lineTo(u * 0.28, -u * 0.19);
    ctx.stroke();

    ctx.restore();
  }

  function drawBat(bat, time) {
    if (!isMonsterAwake(bat)) return;
    const tile = view.tile;
    const cx = view.ox + (bat.renderX + 0.5) * tile;
    const cy = view.oy + (bat.renderY + 0.5) * tile;
    const alert = bat.alerted;
    const accent = alert ? "255, 146, 98" : "206, 118, 84";
    const flap = Math.sin(time * 15 + bat.phase);
    const bob = Math.sin(time * 5.2 + bat.phase) * tile * 0.05;
    const u = tile * 1.04;

    ctx.save();
    ctx.translate(cx, cy + bob - tile * 0.04);

    // Ground shadow sits beneath the hovering body.
    ctx.fillStyle = "rgba(0, 0, 0, 0.34)";
    ctx.beginPath();
    ctx.ellipse(0, u * 0.34 - bob, u * 0.15, u * 0.05, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.globalCompositeOperation = "lighter";
    const aura = ctx.createRadialGradient(0, 0, 0, 0, 0, u * 0.48);
    aura.addColorStop(0, "rgba(" + accent + ", " + (alert ? 0.22 : 0.12) + ")");
    aura.addColorStop(0.55, "rgba(" + accent + ", 0.05)");
    aura.addColorStop(1, "rgba(" + accent + ", 0)");
    ctx.fillStyle = aura;
    ctx.beginPath();
    ctx.arc(0, 0, u * 0.48, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalCompositeOperation = "source-over";

    // Flapping wings: two leathery membranes hinged at the shoulders.
    const lift = u * (0.17 + flap * 0.075);
    const wingOut = u * 0.31;
    for (let side = -1; side <= 1; side += 2) {
      ctx.save();
      ctx.scale(side, 1);
      const wing = ctx.createLinearGradient(0, -u * 0.08, wingOut, lift);
      wing.addColorStop(0, "rgba(92, 54, 42, 0.95)");
      wing.addColorStop(0.6, "rgba(" + accent + ", 0.55)");
      wing.addColorStop(1, "rgba(30, 20, 16, 0.25)");
      ctx.fillStyle = wing;
      ctx.strokeStyle = "rgba(" + accent + ", 0.62)";
      ctx.lineWidth = Math.max(0.7, u * 0.012);
      ctx.beginPath();
      ctx.moveTo(u * 0.045, -u * 0.05);
      ctx.quadraticCurveTo(wingOut * 0.55, -u * 0.16 - lift, wingOut, -lift);
      ctx.quadraticCurveTo(wingOut * 0.82, u * 0.02, wingOut * 0.52, u * 0.075);
      ctx.quadraticCurveTo(wingOut * 0.32, u * 0.015, u * 0.12, u * 0.065);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      // Wing finger.
      ctx.strokeStyle = "rgba(24, 15, 12, 0.55)";
      ctx.lineWidth = Math.max(0.6, u * 0.01);
      ctx.beginPath();
      ctx.moveTo(u * 0.08, -u * 0.03);
      ctx.lineTo(wingOut * 0.82, -lift * 0.8);
      ctx.stroke();
      ctx.restore();
    }

    // Furry ember body.
    const body = ctx.createLinearGradient(0, -u * 0.16, 0, u * 0.14);
    body.addColorStop(0, alert ? "#c67a55" : "#8b5a45");
    body.addColorStop(0.55, "#5a3528");
    body.addColorStop(1, "#2a1913");
    ctx.fillStyle = body;
    ctx.strokeStyle = "rgba(16, 10, 8, 0.8)";
    ctx.lineWidth = Math.max(0.8, u * 0.014);
    ctx.beginPath();
    ctx.ellipse(0, u * 0.01, u * 0.095, u * 0.125, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Ears.
    ctx.fillStyle = "#4b2c21";
    ctx.beginPath();
    ctx.moveTo(-u * 0.07, -u * 0.1);
    ctx.lineTo(-u * 0.095, -u * 0.2);
    ctx.lineTo(-u * 0.02, -u * 0.13);
    ctx.closePath();
    ctx.fill();
    ctx.beginPath();
    ctx.moveTo(u * 0.07, -u * 0.1);
    ctx.lineTo(u * 0.095, -u * 0.2);
    ctx.lineTo(u * 0.02, -u * 0.13);
    ctx.closePath();
    ctx.fill();

    // Ember eyes.
    const eyeColor = alert ? "#ffd9a0" : "#f2a566";
    ctx.fillStyle = eyeColor;
    ctx.shadowColor = eyeColor;
    ctx.shadowBlur = tile * 0.09;
    ctx.beginPath();
    ctx.arc(-u * 0.032, -u * 0.025, Math.max(0.8, u * 0.014), 0, Math.PI * 2);
    ctx.arc(u * 0.032, -u * 0.025, Math.max(0.8, u * 0.014), 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;

    // Tiny fangs.
    ctx.fillStyle = "rgba(255, 240, 208, 0.8)";
    ctx.beginPath();
    ctx.moveTo(-u * 0.018, u * 0.03);
    ctx.lineTo(-u * 0.006, u * 0.055);
    ctx.lineTo(u * 0.004, u * 0.03);
    ctx.closePath();
    ctx.fill();
    ctx.beginPath();
    ctx.moveTo(u * 0.014, u * 0.03);
    ctx.lineTo(u * 0.026, u * 0.055);
    ctx.lineTo(u * 0.036, u * 0.03);
    ctx.closePath();
    ctx.fill();

    ctx.restore();
  }

  function drawScene(time, shakeX, shakeY) {
    const layout = state.maze;
    if (!layout) return;
    const tile = view.tile;
    const seed = state.runSeed;
    const preview = state.preview;

    ctx.save();
    ctx.translate(shakeX, shakeY);

    // Deep background behind the letterboxed board.
    ctx.fillStyle = "#060504";
    ctx.fillRect(-30, -30, view.w + 60, view.h + 60);

    const ambient = ctx.createRadialGradient(
      view.w * 0.5,
      view.h * 0.42,
      0,
      view.w * 0.5,
      view.h * 0.42,
      Math.max(view.w, view.h) * 0.7
    );
    ambient.addColorStop(0, "rgba(58, 43, 25, 0.16)");
    ambient.addColorStop(1, "rgba(3, 3, 2, 0)");
    ctx.fillStyle = ambient;
    ctx.fillRect(0, 0, view.w, view.h);

    // Only visible/remembered cells are painted. In menu preview mode the
    // complete layout acts as a dim, living backdrop.
    const minX = Math.max(0, Math.floor(-view.ox / tile) - 1);
    const maxX = Math.min(layout.width - 1, Math.ceil((view.w - view.ox) / tile) + 1);
    const minY = Math.max(0, Math.floor(-view.oy / tile) - 1);
    const maxY = Math.min(layout.height - 1, Math.ceil((view.h - view.oy) / tile) + 1);

    for (let y = minY; y <= maxY; y += 1) {
      for (let x = minX; x <= maxX; x += 1) {
        if (!preview && !state.seen[y][x]) continue;
        const px = view.ox + x * tile;
        const py = view.oy + y * tile;
        if (layout.grid[y][x] === 1) {
          drawWallTile(x, y, px, py, tile, layout, seed);
        } else {
          drawFloorTile(x, y, px, py, tile, layout, seed);
          drawDecor(x, y, px, py, tile, seed);
        }
      }
    }

    // Start rune.
    if (preview || state.seen[layout.start.y][layout.start.x]) {
      const start = cellToScreen(layout.start.x, layout.start.y);
      drawStartSigil(start.x, start.y, tile);
    }

    // Traps and the portal.
    layout.traps.forEach(function (trap) {
      if (!preview && !state.seen[trap.y][trap.x]) return;
      const pos = cellToScreen(trap.x, trap.y);
      drawTrap(pos.x, pos.y, tile, trap);
    });

    const exitPos = cellToScreen(layout.exit.x, layout.exit.y);
    drawExit(exitPos.x, exitPos.y, tile, time, preview || state.seen[layout.exit.y][layout.exit.x]);

    // Collectibles.
    layout.gold.forEach(function (item) {
      if (!preview && !state.seen[item.y][item.x]) return;
      const pos = cellToScreen(item.x, item.y);
      drawGold(pos.x, pos.y, tile, time, item);
    });
    layout.potions.forEach(function (item) {
      if (!preview && !state.seen[item.y][item.x]) return;
      const pos = cellToScreen(item.x, item.y);
      drawPotion(pos.x, pos.y, tile, time, item);
    });
    layout.shards.forEach(function (item) {
      if (!preview && !state.seen[item.y][item.x]) return;
      const pos = cellToScreen(item.x, item.y);
      drawShard(pos.x, pos.y, tile, time, item);
    });
    (layout.weapons || []).forEach(function (item) {
      if (item.collected) return;
      if (!preview && !state.seen[item.y][item.x]) return;
      const pos = cellToScreen(item.x, item.y);
      drawWeaponPickup(pos.x, pos.y, tile, time, item);
    });

    // Sconces have a physical bracket below the flames.
    layout.torches.forEach(function (torch) {
      if (!preview && !state.seen[torch.y][torch.x]) return;
      const pos = cellToScreen(torch.x, torch.y);
      drawTorchBase(torch, pos.x, pos.y, tile);
    });

    visibleMonsters(preview).forEach(function (monster) {
      drawMonster(monster, time);
    });

    drawParticlesDust(tile);
    drawPlayer(time);
    ctx.restore();
  }

  function drawLighting(time, shakeX, shakeY) {
    if (!lightCtx || !view.ready) return;
    const tile = view.tile;
    const layout = state.maze;
    const dpr = view.dpr;
    const w = view.w;
    const h = view.h;
    if (lightCanvas.width !== canvas.width || lightCanvas.height !== canvas.height) {
      lightCanvas.width = canvas.width;
      lightCanvas.height = canvas.height;
    }

    lightCtx.setTransform(1, 0, 0, 1, 0, 0);
    lightCtx.clearRect(0, 0, lightCanvas.width, lightCanvas.height);
    lightCtx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const darkness = state.preview ? 0.54 : 0.76;
    lightCtx.globalCompositeOperation = "source-over";
    lightCtx.fillStyle = "rgba(3, 4, 5, " + darkness + ")";
    lightCtx.fillRect(0, 0, w, h);
    lightCtx.globalCompositeOperation = "destination-out";

    function punch(x, y, radius, strength) {
      if (radius <= 0) return;
      const gradient = lightCtx.createRadialGradient(x, y, 0, x, y, radius);
      gradient.addColorStop(0, "rgba(0, 0, 0, " + strength + ")");
      gradient.addColorStop(0.38, "rgba(0, 0, 0, " + strength * 0.78 + ")");
      gradient.addColorStop(0.72, "rgba(0, 0, 0, " + strength * 0.28 + ")");
      gradient.addColorStop(1, "rgba(0, 0, 0, 0)");
      lightCtx.fillStyle = gradient;
      lightCtx.beginPath();
      lightCtx.arc(x, y, radius, 0, Math.PI * 2);
      lightCtx.fill();
    }

    const flicker = 0.92 + 0.055 * Math.sin(time * 6.1) + 0.025 * Math.sin(time * 13.7 + 1.2);
    const playerScreen = worldToScreen(
      state.player.renderX + 0.5,
      state.player.renderY + 0.5
    );
    // A soft outer diffusion reveals remembered stonework beyond the hot core
    // of the lantern without making every corridor equally bright.
    punch(playerScreen.x + shakeX, playerScreen.y + shakeY, tile * 6.8 * flicker, 0.24);
    punch(playerScreen.x + shakeX, playerScreen.y + shakeY, tile * 4.65 * flicker, 0.985);

    if (state.attackAnim > 0) {
      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
      const cells =
        Array.isArray(state.attackCells) && state.attackCells.length
          ? state.attackCells
          : [state.attackTarget];
      cells.forEach(function (cell) {
        const targetPos = worldToScreen(cell.x + 0.5, cell.y + 0.5);
        punch(
          targetPos.x + shakeX,
          targetPos.y + shakeY,
          tile * (0.7 + phase * 0.75),
          0.28 + (1 - phase) * 0.55
        );
      });
    }

    layout.torches.forEach(function (torch) {
      if (!state.preview && !state.seen[torch.y][torch.x]) return;
      const pos = worldToScreen(torch.x + 0.5, torch.y + 0.53);
      punch(
        pos.x + shakeX,
        pos.y + shakeY,
        tile * (2.02 + 0.1 * Math.sin(time * 8 + torch.phase)),
        0.66
      );
    });

    visibleMonsters(state.preview).forEach(function (monster) {
      const pos = worldToScreen(monster.renderX + 0.5, monster.renderY + 0.5);
      const kind = monster.kind || "wisp";
      const base = kind === "sentry" ? 1.28 : kind === "bat" ? 1.0 : 1.02;
      punch(
        pos.x + shakeX,
        pos.y + shakeY,
        tile * (monster.alerted ? base * 1.22 : base),
        monster.alerted ? 0.42 : 0.3
      );
    });

    if (state.shards < 3) {
      layout.shards.forEach(function (item) {
        if (item.collected) return;
        if (!state.preview && !state.seen[item.y][item.x]) return;
        const pos = worldToScreen(item.x + 0.5, item.y + 0.5);
        punch(pos.x + shakeX, pos.y + shakeY, tile * 0.92, 0.4);
      });
    }

    (layout.weapons || []).forEach(function (item) {
      if (item.collected) return;
      if (!state.preview && !state.seen[item.y][item.x]) return;
      const pos = worldToScreen(item.x + 0.5, item.y + 0.5);
      punch(pos.x + shakeX, pos.y + shakeY, tile * 0.78, 0.32);
    });

    const exit = layout.exit;
    if (state.exitOpen && (state.preview || state.seen[exit.y][exit.x])) {
      const pos = worldToScreen(exit.x + 0.5, exit.y + 0.5);
      punch(pos.x + shakeX, pos.y + shakeY, tile * (1.55 + 0.12 * Math.sin(time * 2.5)), 0.62);
    }

    lightCtx.globalCompositeOperation = "source-over";
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(lightCanvas, 0, 0, canvas.width, canvas.height);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function drawPostGlow(time, shakeX, shakeY) {
    const tile = view.tile;
    const layout = state.maze;

    ctx.save();
    ctx.globalCompositeOperation = "lighter";

    // Warm pool around the explorer.
    const playerPos = worldToScreen(state.player.renderX + 0.5, state.player.renderY + 0.5);
    const playerGlow = ctx.createRadialGradient(
      playerPos.x + shakeX,
      playerPos.y + shakeY,
      tile * 0.15,
      playerPos.x + shakeX,
      playerPos.y + shakeY,
      tile * 1.55
    );
    playerGlow.addColorStop(0, "rgba(255, 193, 103, 0.2)");
    playerGlow.addColorStop(0.45, "rgba(255, 163, 70, 0.075)");
    playerGlow.addColorStop(1, "rgba(255, 147, 52, 0)");
    ctx.fillStyle = playerGlow;
    ctx.beginPath();
    ctx.arc(playerPos.x + shakeX, playerPos.y + shakeY, tile * 1.95, 0, Math.PI * 2);
    ctx.fill();

    if (state.attackAnim > 0) {
      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
      const weapon = weaponsApi
        ? weaponsApi.getWeapon(state.attackWeapon || (state.weapon && state.weapon.id))
        : null;
      const rgb = weapon ? weapon.glow : "255, 226, 158";
      const cells =
        Array.isArray(state.attackCells) && state.attackCells.length
          ? state.attackCells
          : [state.attackTarget];
      cells.forEach(function (cell) {
        const targetPos = cellToScreen(cell.x, cell.y);
        const x = targetPos.x + tile * 0.5 + shakeX;
        const y = targetPos.y + tile * 0.5 + shakeY;
        const radius = tile * (0.55 + phase * 0.5);
        const attackGlow = ctx.createRadialGradient(x, y, 0, x, y, radius);
        attackGlow.addColorStop(0, "rgba(" + rgb + ", " + (0.28 * (1 - phase)).toFixed(3) + ")");
        attackGlow.addColorStop(0.55, "rgba(" + rgb + ", " + (0.1 * (1 - phase)).toFixed(3) + ")");
        attackGlow.addColorStop(1, "rgba(" + rgb + ", 0)");
        ctx.fillStyle = attackGlow;
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, Math.PI * 2);
        ctx.fill();
      });
    }

    // Sconce flames and their bloom.
    layout.torches.forEach(function (torch) {
      if (!state.preview && !state.seen[torch.y][torch.x]) return;
      const pos = cellToScreen(torch.x, torch.y);
      const x = pos.x + shakeX;
      const y = pos.y + shakeY;
      const glow = ctx.createRadialGradient(
        x + tile * 0.5,
        y + tile * 0.46,
        0,
        x + tile * 0.5,
        y + tile * 0.46,
        tile * 0.75
      );
      glow.addColorStop(0, "rgba(255, 177, 82, 0.18)");
      glow.addColorStop(0.45, "rgba(255, 136, 52, 0.055)");
      glow.addColorStop(1, "rgba(255, 116, 34, 0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(x + tile * 0.5, y + tile * 0.46, tile * 0.75, 0, Math.PI * 2);
      ctx.fill();
      drawTorchFlame(torch, x, y, tile, time);
    });

    visibleMonsters(state.preview).forEach(function (monster) {
      const pos = cellToScreen(monster.renderX, monster.renderY);
      const x = pos.x + tile * 0.5 + shakeX;
      const y = pos.y + tile * 0.5 + shakeY;
      const pulse = 0.7 + 0.3 * Math.sin(time * 3.4 + monster.phase);
      const rgb = monsterGlowRgb(monster);
      const radius = tile * (monster.kind === "sentry" ? 0.66 : 0.58);
      const glow = ctx.createRadialGradient(x, y, 0, x, y, radius);
      glow.addColorStop(
        0,
        "rgba(" + rgb + ", " + (monster.alerted ? 0.13 : 0.085) * pulse + ")"
      );
      glow.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, Math.PI * 2);
      ctx.fill();
    });

    // Weapon pickups shimmer in their own accent colour.
    (layout.weapons || []).forEach(function (item) {
      if (item.collected) return;
      if (!state.preview && !state.seen[item.y][item.x]) return;
      const weapon = weaponsApi ? weaponsApi.getWeapon(item.id) : null;
      const rgb = weapon ? weapon.glow : "255, 198, 120";
      const pos = cellToScreen(item.x, item.y);
      const x = pos.x + tile * 0.5 + shakeX;
      const y = pos.y + tile * 0.5 + shakeY;
      const pulse = 0.7 + 0.3 * Math.sin(time * 2.4 + item.x * 1.9 + item.y);
      const glow = ctx.createRadialGradient(x, y, 0, x, y, tile * 0.46);
      glow.addColorStop(0, "rgba(" + rgb + ", " + 0.16 * pulse + ")");
      glow.addColorStop(1, "rgba(" + rgb + ", 0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(x, y, tile * 0.46, 0, Math.PI * 2);
      ctx.fill();
    });

    if (state.exitOpen) {
      const exit = layout.exit;
      if (state.preview || state.seen[exit.y][exit.x]) {
        const pos = cellToScreen(exit.x, exit.y);
        const x = pos.x + tile * 0.5 + shakeX;
        const y = pos.y + tile * 0.5 + shakeY;
        const glow = ctx.createRadialGradient(x, y, 0, x, y, tile * 0.9);
        glow.addColorStop(0, "rgba(95, 230, 206, 0.16)");
        glow.addColorStop(1, "rgba(95, 230, 206, 0)");
        ctx.fillStyle = glow;
        ctx.beginPath();
        ctx.arc(x, y, tile * 0.9, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Lantern pinprick.
    const side = state.player.facing === "left" ? -1 : 1;
    const lantern = {
      x: playerPos.x + side * tile * 0.22 + shakeX,
      y: playerPos.y + tile * 0.02 + shakeY
    };
    const lanternGlow = ctx.createRadialGradient(lantern.x, lantern.y, 0, lantern.x, lantern.y, tile * 0.24);
    lanternGlow.addColorStop(0, "rgba(255, 219, 137, 0.34)");
    lanternGlow.addColorStop(1, "rgba(255, 165, 70, 0)");
    ctx.fillStyle = lanternGlow;
    ctx.beginPath();
    ctx.arc(lantern.x, lantern.y, tile * 0.24, 0, Math.PI * 2);
    ctx.fill();

    // Uncollected shards glow faintly through the lantern light.
    layout.shards.forEach(function (item) {
      if (item.collected) return;
      if (!state.preview && !state.seen[item.y][item.x]) return;
      const pos = cellToScreen(item.x, item.y);
      const x = pos.x + tile * 0.5 + shakeX;
      const y = pos.y + tile * 0.5 + shakeY;
      const pulse = 0.7 + 0.3 * Math.sin(time * 2.6 + item.id);
      const glow = ctx.createRadialGradient(x, y, 0, x, y, tile * 0.32);
      glow.addColorStop(0, "rgba(249, 199, 105, " + 0.13 * pulse + ")");
      glow.addColorStop(1, "rgba(249, 199, 105, 0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(x, y, tile * 0.32, 0, Math.PI * 2);
      ctx.fill();
    });

    ctx.restore();
  }

  function drawGhostArchitecture(shakeX, shakeY) {
    if (state.preview || !state.maze) return;
    const layout = state.maze;
    const tile = view.tile;
    const minX = Math.max(0, Math.floor(-view.ox / tile) - 1);
    const maxX = Math.min(layout.width - 1, Math.ceil((view.w - view.ox) / tile) + 1);
    const minY = Math.max(0, Math.floor(-view.oy / tile) - 1);
    const maxY = Math.min(layout.height - 1, Math.ceil((view.h - view.oy) / tile) + 1);

    const player = state.player;
    ctx.save();
    ctx.translate(shakeX, shakeY);
    for (let y = minY; y <= maxY; y += 1) {
      for (let x = minX; x <= maxX; x += 1) {
        if (state.seen[y][x]) continue;
        if (layout.grid[y][x] === 1) continue;
        const distance = Math.hypot(x - player.x, y - player.y);
        const fade = clamp(1 - (distance - 6.5) / 13.5, 0.1, 1);
        const px = view.ox + x * tile;
        const py = view.oy + y * tile;

        // Unexplored corridors are not lit rooms; they are a memory of the
        // floor plan, a thread of warm stone that fades into the dark.
        ctx.globalAlpha = fade;
        ctx.fillStyle = "rgba(62, 51, 36, 0.34)";
        ctx.fillRect(px + 1, py + 1, tile - 2, tile - 2);
        ctx.globalAlpha = fade * 0.62;
        ctx.strokeStyle = "rgba(153, 122, 79, 0.13)";
        ctx.lineWidth = 1;
        ctx.strokeRect(px + 1.5, py + 1.5, tile - 3, tile - 3);
        if (tile > 30 && hash2(x, y, 311) > 0.72) {
          ctx.globalAlpha = fade * 0.48;
          ctx.strokeStyle = "rgba(0, 0, 0, 0.4)";
          ctx.beginPath();
          ctx.moveTo(px + tile * 0.28, py + tile * 0.34);
          ctx.lineTo(px + tile * 0.48, py + tile * 0.54);
          ctx.stroke();
        }
      }
    }
    ctx.globalAlpha = 1;
    ctx.restore();
  }

  function drawVignette() {
    const w = view.w;
    const h = view.h;
    const radius = Math.max(w, h) * 0.72;
    const inner = Math.min(w, h) * 0.18;
    const gradient = ctx.createRadialGradient(w / 2, h / 2, inner, w / 2, h / 2, radius);
    gradient.addColorStop(0, "rgba(0, 0, 0, 0)");
    gradient.addColorStop(0.58, "rgba(0, 0, 0, 0.12)");
    gradient.addColorStop(1, "rgba(0, 0, 0, 0.68)");
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, w, h);

    if (state.wispThreat) {
      const threat = ctx.createRadialGradient(
        w / 2,
        h / 2,
        Math.min(w, h) * 0.3,
        w / 2,
        h / 2,
        radius
      );
      threat.addColorStop(0, "rgba(80, 190, 168, 0)");
      threat.addColorStop(0.62, "rgba(74, 178, 158, 0.035)");
      threat.addColorStop(1, "rgba(57, 150, 134, 0.14)");
      ctx.fillStyle = threat;
      ctx.fillRect(0, 0, w, h);
    }

    if (state.flash > 0) {
      ctx.fillStyle = "rgba(146, 35, 22, " + state.flash * 0.24 + ")";
      ctx.fillRect(0, 0, w, h);
    }

    if (state.shake > 0.15) {
      ctx.fillStyle = "rgba(0, 0, 0, " + state.shake * 0.012 + ")";
      ctx.fillRect(0, 0, w, h);
    }
  }

  function renderFrame(time) {
    if (!view.ready) return;
    const dpr = view.dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, view.w, view.h);

    const shakeX = Math.sin(time * 91) * state.shake * 0.35;
    const shakeY = Math.cos(time * 77) * state.shake * 0.3;

    drawScene(time, shakeX, shakeY);
    drawLighting(time, shakeX, shakeY);
    drawGhostArchitecture(shakeX, shakeY);
    drawPostGlow(time, shakeX, shakeY);
    drawDust(view.tile, time);
    drawParticles(view.tile);
    drawVignette();
  }

  /* ------------------------------------------------------------------ */
  /* Minimap                                                            */
  /* ------------------------------------------------------------------ */

  function drawMinimap(time) {
    if (!mctx || !mapView.ready || !state.maze) return;
    const dpr = mapView.dpr;
    const w = mapView.w;
    const h = mapView.h;
    const layout = state.maze;
    mctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    mctx.clearRect(0, 0, w, h);

    mctx.fillStyle = "#080705";
    mctx.fillRect(0, 0, w, h);

    const pad = 8;
    const cell = Math.min((w - pad * 2) / layout.width, (h - pad * 2) / layout.height);
    const ox = (w - layout.width * cell) / 2;
    const oy = (h - layout.height * cell) / 2;

    const glow = mctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, Math.max(w, h) * 0.58);
    glow.addColorStop(0, "rgba(95, 76, 49, 0.09)");
    glow.addColorStop(1, "rgba(8, 7, 5, 0)");
    mctx.fillStyle = glow;
    mctx.fillRect(0, 0, w, h);

    for (let y = 0; y < layout.height; y += 1) {
      for (let x = 0; x < layout.width; x += 1) {
        if (!state.seen[y][x]) continue;
        const px = ox + x * cell;
        const py = oy + y * cell;
        if (layout.grid[y][x] === 1) {
          mctx.fillStyle = "rgba(77, 65, 47, 0.52)";
          mctx.fillRect(px + 0.2, py + 0.2, Math.max(0.6, cell - 0.4), Math.max(0.6, cell - 0.4));
        } else {
          mctx.fillStyle = "rgba(134, 111, 77, 0.64)";
          mctx.fillRect(px + 0.35, py + 0.35, Math.max(0.7, cell - 0.7), Math.max(0.7, cell - 0.7));
        }
      }
    }

    // Start point.
    if (state.seen[layout.start.y][layout.start.x]) {
      const sx = ox + (layout.start.x + 0.5) * cell;
      const sy = oy + (layout.start.y + 0.5) * cell;
      mctx.strokeStyle = "rgba(210, 174, 117, 0.45)";
      mctx.lineWidth = 1;
      mctx.beginPath();
      mctx.arc(sx, sy, Math.max(1.2, cell * 0.24), 0, Math.PI * 2);
      mctx.stroke();
    }

    layout.shards.forEach(function (item) {
      if (item.collected || !state.seen[item.y][item.x]) return;
      const x = ox + (item.x + 0.5) * cell;
      const y = oy + (item.y + 0.5) * cell;
      mctx.save();
      mctx.translate(x, y);
      mctx.rotate(Math.PI / 4);
      mctx.fillStyle = "#e5b76d";
      mctx.shadowColor = "rgba(229, 183, 109, 0.7)";
      mctx.shadowBlur = 5;
      const size = Math.max(1.3, cell * 0.24);
      mctx.fillRect(-size, -size, size * 2, size * 2);
      mctx.restore();
    });

    (layout.weapons || []).forEach(function (item) {
      if (item.collected || !state.seen[item.y][item.x]) return;
      const x = ox + (item.x + 0.5) * cell;
      const y = oy + (item.y + 0.5) * cell;
      const weapon = weaponsApi ? weaponsApi.getWeapon(item.id) : null;
      const accent = weapon ? weapon.accent : "#f2b55c";
      const size = Math.max(1.2, cell * 0.22);
      mctx.save();
      mctx.translate(x, y);
      mctx.rotate(Math.PI / 4);
      mctx.globalAlpha = 0.42;
      mctx.fillStyle = accent;
      mctx.fillRect(-size, -size, size * 2, size * 2);
      mctx.globalAlpha = 1;
      mctx.strokeStyle = accent;
      mctx.lineWidth = 1;
      mctx.strokeRect(-size, -size, size * 2, size * 2);
      mctx.restore();
    });

    allMonsters().forEach(function (monster) {
      if (!isMonsterAwake(monster)) return;
      if (!state.seen[monster.y] || !state.seen[monster.y][monster.x]) return;
      const x = ox + (monster.renderX + 0.5) * cell;
      const y = oy + (monster.renderY + 0.5) * cell;
      const kind = monster.kind || "wisp";
      if (kind === "sentry") {
        const size = Math.max(1.5, cell * 0.27);
        mctx.save();
        mctx.translate(x, y);
        mctx.rotate(Math.PI / 4);
        mctx.strokeStyle = monster.enraged || monster.alerted ? "rgba(226, 122, 88, 0.92)" : "rgba(224, 170, 100, 0.85)";
        mctx.lineWidth = 1.2;
        mctx.strokeRect(-size, -size, size * 2, size * 2);
        mctx.fillStyle = monster.enraged || monster.alerted ? "rgba(213, 107, 83, 0.55)" : "rgba(224, 170, 100, 0.45)";
        mctx.fillRect(-size * 0.5, -size * 0.5, size, size);
        mctx.restore();
        return;
      }
      if (kind === "bat") {
        const size = Math.max(1.5, cell * 0.26);
        mctx.fillStyle = monster.alerted ? "rgba(255, 152, 104, 0.9)" : "rgba(214, 128, 88, 0.78)";
        mctx.beginPath();
        mctx.moveTo(x, y - size * 0.85);
        mctx.lineTo(x + size, y + size * 0.65);
        mctx.lineTo(x, y + size * 0.15);
        mctx.lineTo(x - size, y + size * 0.65);
        mctx.closePath();
        mctx.fill();
        return;
      }
      mctx.strokeStyle = monster.alerted ? "rgba(221, 122, 99, 0.92)" : "rgba(118, 216, 195, 0.75)";
      mctx.lineWidth = 1;
      mctx.beginPath();
      mctx.arc(x, y, Math.max(1.4, cell * 0.26), 0, Math.PI * 2);
      mctx.stroke();
      mctx.fillStyle = monster.alerted ? "rgba(213, 107, 83, 0.6)" : "rgba(118, 216, 195, 0.4)";
      mctx.beginPath();
      mctx.arc(x, y, Math.max(0.6, cell * 0.1), 0, Math.PI * 2);
      mctx.fill();
    });

    const exit = layout.exit;
    if (state.seen[exit.y][exit.x]) {
      const x = ox + (exit.x + 0.5) * cell;
      const y = oy + (exit.y + 0.5) * cell;
      mctx.strokeStyle = state.exitOpen ? "#6ad5be" : "rgba(137, 117, 84, 0.65)";
      mctx.lineWidth = state.exitOpen ? 1.4 : 1;
      mctx.beginPath();
      mctx.arc(x, y, Math.max(1.7, cell * 0.3), 0, Math.PI * 2);
      mctx.stroke();
      if (state.exitOpen) {
        mctx.fillStyle = "rgba(105, 220, 195, 0.45)";
        mctx.beginPath();
        mctx.arc(x, y, Math.max(0.8, cell * 0.12), 0, Math.PI * 2);
        mctx.fill();
      }
    }

    const px = ox + (state.player.renderX + 0.5) * cell;
    const py = oy + (state.player.renderY + 0.5) * cell;
    const pulse = 0.5 + 0.5 * Math.sin(time * 3.2);
    mctx.strokeStyle = "rgba(242, 213, 160, " + (0.16 + pulse * 0.2) + ")";
    mctx.lineWidth = 1;
    mctx.beginPath();
    mctx.arc(px, py, Math.max(2.2, cell * (0.36 + pulse * 0.12)), 0, Math.PI * 2);
    mctx.stroke();
    mctx.fillStyle = "#f2d398";
    mctx.shadowColor = "rgba(242, 211, 152, 0.9)";
    mctx.shadowBlur = 7;
    mctx.beginPath();
    mctx.arc(px, py, Math.max(1.4, cell * 0.2), 0, Math.PI * 2);
    mctx.fill();
    mctx.shadowBlur = 0;
    state.mapDirty = false;
  }

    return {
      renderFrame: renderFrame,
      drawMinimap: drawMinimap
    };
  }

  root.DungeonRenderer = { createRenderer: createRenderer };
})(typeof globalThis !== "undefined" ? globalThis : this);
