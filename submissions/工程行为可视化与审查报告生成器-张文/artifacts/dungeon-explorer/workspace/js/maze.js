/*
 * Dungeon Explorer — procedural maze generation.
 * Pure, dependency-free logic shared by the game and the Node test suite.
 */
(function (root, factory) {
  const weapons =
    root && root.DungeonWeapons
      ? root.DungeonWeapons
      : typeof require === "function"
        ? require("./weapons.js")
        : null;
  const api = factory(weapons);
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.DungeonMaze = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function (weaponsApi) {
  "use strict";

  const LEVELS = [
    {
      numeral: "I",
      name: "灰烬前厅",
      nameEn: "THE ASHEN ANTECHAMBER",
      width: 19,
      height: 13,
      braid: 0.24,
      rooms: 1,
      gold: 12,
      traps: 5,
      potions: 1,
      torches: 7,
      wisps: 1,
      sentries: 0,
      bats: 1,
      weaponDrops: 1,
      wispSpeed: 3
    },
    {
      numeral: "II",
      name: "泣泪长廊",
      nameEn: "THE WEEPING GALLERY",
      width: 21,
      height: 15,
      braid: 0.34,
      rooms: 1,
      gold: 15,
      traps: 8,
      potions: 1,
      torches: 8,
      wisps: 2,
      sentries: 1,
      bats: 1,
      weaponDrops: 2,
      wispSpeed: 2
    },
    {
      numeral: "III",
      name: "余烬宝库",
      nameEn: "THE EMBER VAULT",
      width: 23,
      height: 17,
      braid: 0.42,
      rooms: 2,
      gold: 19,
      traps: 12,
      potions: 2,
      torches: 9,
      wisps: 3,
      sentries: 2,
      bats: 2,
      weaponDrops: 2,
      wispSpeed: 2
    }
  ];

  const CARDINALS = [
    [0, -1],
    [1, 0],
    [0, 1],
    [-1, 0]
  ];

  function makeRng(seed) {
    let a = seed >>> 0;
    return function random() {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function shuffle(list, rng) {
    const out = list.slice();
    for (let i = out.length - 1; i > 0; i -= 1) {
      const j = Math.floor(rng() * (i + 1));
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }

  function shuffleInPlace(list, rng) {
    for (let i = list.length - 1; i > 0; i -= 1) {
      const j = Math.floor(rng() * (i + 1));
      [list[i], list[j]] = [list[j], list[i]];
    }
    return list;
  }

  function makeGrid(width, height, value) {
    return Array.from({ length: height }, function () {
      return Array(width).fill(value);
    });
  }

  function inBounds(grid, x, y) {
    return y >= 0 && y < grid.length && x >= 0 && x < grid[0].length;
  }

  function isFloor(grid, x, y) {
    return inBounds(grid, x, y) && grid[y][x] === 0;
  }

  /**
   * Recursive backtracker, then a handful of small chambers and extra loops.
   * Odd grid coordinates are cells; even coordinates are walls between them.
   */
  function carveMaze(width, height, rng, braidChance, roomCount) {
    const grid = makeGrid(width, height, 1);
    const stack = [{ x: 1, y: 1 }];
    grid[1][1] = 0;

    while (stack.length) {
      const current = stack[stack.length - 1];
      const options = shuffle(CARDINALS, rng).filter(function (dir) {
        const nx = current.x + dir[0] * 2;
        const ny = current.y + dir[1] * 2;
        return nx > 0 && nx < width - 1 && ny > 0 && ny < height - 1 && grid[ny][nx] === 1;
      });

      if (!options.length) {
        stack.pop();
        continue;
      }

      const dir = options[0];
      const nx = current.x + dir[0] * 2;
      const ny = current.y + dir[1] * 2;
      grid[current.y + dir[1]][current.x + dir[0]] = 0;
      grid[ny][nx] = 0;
      stack.push({ x: nx, y: ny });
    }

    // A few open chambers break up the uniform corridor rhythm.
    for (let r = 0; r < roomCount; r += 1) {
      const roomW = rng() > 0.55 ? 5 : 3;
      const roomH = rng() > 0.62 ? 5 : 3;
      const cx = 3 + 2 * Math.floor(rng() * Math.floor((width - 7) / 2));
      const cy = 3 + 2 * Math.floor(rng() * Math.floor((height - 7) / 2));
      for (let y = cy - Math.floor(roomH / 2); y <= cy + Math.floor(roomH / 2); y += 1) {
        for (let x = cx - Math.floor(roomW / 2); x <= cx + Math.floor(roomW / 2); x += 1) {
          if (x > 0 && x < width - 1 && y > 0 && y < height - 1) grid[y][x] = 0;
        }
      }
    }

    // Braid a portion of the dead ends, producing risky loops instead of
    // a single long perfect-maze path.
    if (braidChance > 0) {
      const deadEnds = [];
      for (let y = 1; y < height - 1; y += 1) {
        for (let x = 1; x < width - 1; x += 1) {
          if (grid[y][x] !== 0) continue;
          let openings = 0;
          for (const dir of CARDINALS) {
            if (grid[y + dir[1]][x + dir[0]] === 0) openings += 1;
          }
          if (openings === 1) deadEnds.push({ x: x, y: y });
        }
      }

      for (const cell of shuffleInPlace(deadEnds, rng)) {
        if (rng() > braidChance) continue;
        const walls = shuffle(
          CARDINALS.filter(function (dir) {
            const wx = cell.x + dir[0];
            const wy = cell.y + dir[1];
            const bx = cell.x + dir[0] * 2;
            const by = cell.y + dir[1] * 2;
            return (
              wx > 0 &&
              wx < width - 1 &&
              wy > 0 &&
              wy < height - 1 &&
              grid[wy][wx] === 1 &&
              bx > 0 &&
              bx < width - 1 &&
              by > 0 &&
              by < height - 1 &&
              grid[by][bx] === 0
            );
          }),
          rng
        );
        if (walls.length) {
          const dir = walls[0];
          grid[cell.y + dir[1]][cell.x + dir[0]] = 0;
        }
      }
    }

    return grid;
  }

  function computeDistances(grid, start) {
    const dist = makeGrid(grid[0].length, grid.length, -1);
    const queue = [{ x: start.x, y: start.y }];
    dist[start.y][start.x] = 0;
    for (let i = 0; i < queue.length; i += 1) {
      const cell = queue[i];
      for (const dir of CARDINALS) {
        const nx = cell.x + dir[0];
        const ny = cell.y + dir[1];
        if (isFloor(grid, nx, ny) && dist[ny][nx] === -1) {
          dist[ny][nx] = dist[cell.y][cell.x] + 1;
          queue.push({ x: nx, y: ny });
        }
      }
    }
    return dist;
  }

  function collectFloors(grid, start, exit) {
    const cells = [];
    for (let y = 1; y < grid.length - 1; y += 1) {
      for (let x = 1; x < grid[0].length - 1; x += 1) {
        if (grid[y][x] !== 0) continue;
        if (x === start.x && y === start.y) continue;
        if (x === exit.x && y === exit.y) continue;
        cells.push({ x: x, y: y });
      }
    }
    return cells;
  }

  function keyOf(x, y) {
    return x + "," + y;
  }

  function selectSpaced(pool, count, minSpacing, blocked, rng) {
    const shuffled = shuffle(pool, rng);
    const chosen = [];
    for (const cell of shuffled) {
      if (blocked.has(keyOf(cell.x, cell.y))) continue;
      let spaced = true;
      for (const other of chosen) {
        if (Math.abs(other.x - cell.x) + Math.abs(other.y - cell.y) < minSpacing) {
          spaced = false;
          break;
        }
      }
      if (!spaced) continue;
      chosen.push(cell);
      blocked.add(keyOf(cell.x, cell.y));
      if (chosen.length === count) return chosen;
    }
    // Small mazes may not support the requested spacing. Relax it rather
    // than leaving the level without treasure.
    for (const cell of shuffled) {
      if (blocked.has(keyOf(cell.x, cell.y))) continue;
      chosen.push(cell);
      blocked.add(keyOf(cell.x, cell.y));
      if (chosen.length === count) break;
    }
    return chosen;
  }

  function selectTraps(pool, count, blocked, rng, start) {
    const origin = start || { x: 1, y: 1 };
    const shuffled = shuffle(
      pool.filter(function (cell) {
        return Math.abs(cell.x - origin.x) + Math.abs(cell.y - origin.y) >= 4;
      }),
      rng
    );
    const chosen = [];
    for (const cell of shuffled) {
      if (blocked.has(keyOf(cell.x, cell.y))) continue;
      if (chosen.some(function (t) { return Math.abs(t.x - cell.x) + Math.abs(t.y - cell.y) < 2; })) continue;
      chosen.push({ x: cell.x, y: cell.y, spent: false });
      blocked.add(keyOf(cell.x, cell.y));
      if (chosen.length === count) break;
    }
    return chosen;
  }

  function selectTorches(grid, count, rng, start) {
    const origin = start || { x: 1, y: 1 };
    const candidates = [];
    for (let y = 1; y < grid.length - 1; y += 1) {
      for (let x = 1; x < grid[0].length - 1; x += 1) {
        if (grid[y][x] !== 1) continue;
        let touchesFloor = false;
        let sides = 0;
        for (const dir of CARDINALS) {
          if (isFloor(grid, x + dir[0], y + dir[1])) {
            touchesFloor = true;
            sides += 1;
          }
        }
        if (touchesFloor) candidates.push({ x: x, y: y, sides: sides });
      }
    }

    // Favor wall pieces with floor on more than one side: they read clearly
    // as sconces rather than disappearing into a long wall.
    const favored = candidates.filter(function (c) { return c.sides >= 2; });
    const pool = favored.length >= count ? favored : candidates;
    const ordered = shuffle(pool, rng);
    const picked = [];
    for (const candidate of ordered) {
      if (
        picked.some(function (other) {
          return Math.abs(other.x - candidate.x) + Math.abs(other.y - candidate.y) < 3;
        })
      ) {
        continue;
      }
      picked.push(candidate);
      if (picked.length === count) break;
    }
    if (picked.length < count) {
      for (const candidate of ordered) {
        if (picked.includes(candidate)) continue;
        picked.push(candidate);
        if (picked.length === count) break;
      }
    }
    const torches = picked.map(function (c, i) {
      return { x: c.x, y: c.y, phase: rng() * Math.PI * 2, index: i };
    });

    // The entrance always gets a nearby light. It establishes the visual
    // language immediately instead of leaving the player in a black corner.
    if (!torches.some(function (t) { return Math.abs(t.x - origin.x) + Math.abs(t.y - origin.y) <= 5; })) {
      let nearest = null;
      let nearestDistance = Infinity;
      candidates.forEach(function (candidate) {
        const distance = Math.abs(candidate.x - origin.x) + Math.abs(candidate.y - origin.y);
        if (distance < nearestDistance) {
          nearestDistance = distance;
          nearest = candidate;
        }
      });
      if (nearest) {
        torches.push({
          x: nearest.x,
          y: nearest.y,
          phase: rng() * Math.PI * 2,
          index: torches.length
        });
      }
    }
    return torches;
  }

  /**
   * Floor tiles orthogonally touching a lit sconce. Ember wisps refuse to
   * enter them, which turns torchlight into a small, readable sanctuary.
   */
  function collectSanctuaries(grid, torches) {
    const seen = new Set();
    const cells = [];
    torches.forEach(function (torch) {
      CARDINALS.forEach(function (dir) {
        const x = torch.x + dir[0];
        const y = torch.y + dir[1];
        if (!isFloor(grid, x, y)) return;
        const k = keyOf(x, y);
        if (seen.has(k)) return;
        seen.add(k);
        cells.push({ x: x, y: y });
      });
    });
    return cells;
  }

  /**
   * Pick monster lairs in the deeper half of the maze, away from the
   * entrance, the portal and the torch sanctuaries. Distance tiers keep the
   * count reliable on unusual layouts instead of silently dropping enemies.
   * All kinds share the same `blocked` set, so two lairs never overlap.
   */
  function selectLairs(openCells, count, blocked, sanctuaryKeys, distances, maxDistance, exit, rng, options) {
    if (count <= 0) return [];
    const opts = options || {};
    const spacing = opts.spacing || 5;
    const fallbackDistance = opts.fallbackDistance === undefined ? 4 : opts.fallbackDistance;
    const safeFromExit = function (cell) {
      return Math.abs(cell.x - exit.x) + Math.abs(cell.y - exit.y) >= 2;
    };
    const candidatesAt = function (ratio) {
      const minimum = Math.max(6, Math.floor(maxDistance * ratio));
      return openCells.filter(function (cell) {
        return (
          !blocked.has(keyOf(cell.x, cell.y)) &&
          !sanctuaryKeys.has(keyOf(cell.x, cell.y)) &&
          distances[cell.y][cell.x] >= minimum &&
          safeFromExit(cell)
        );
      });
    };

    let pool = [];
    const tiers = [0.42, 0.3, 0.2];
    for (let i = 0; i < tiers.length; i += 1) {
      pool = candidatesAt(tiers[i]);
      if (pool.length >= count * 3) break;
    }
    if (pool.length < count) {
      pool = openCells.filter(function (cell) {
        return (
          !blocked.has(keyOf(cell.x, cell.y)) &&
          !sanctuaryKeys.has(keyOf(cell.x, cell.y)) &&
          distances[cell.y][cell.x] >= fallbackDistance &&
          safeFromExit(cell)
        );
      });
    }
    if (pool.length < count) {
      pool = openCells.filter(function (cell) {
        return !blocked.has(keyOf(cell.x, cell.y)) && !sanctuaryKeys.has(keyOf(cell.x, cell.y));
      });
    }

    return selectSpaced(pool, count, spacing, blocked, rng).map(function (cell, i) {
      return { x: cell.x, y: cell.y, index: i };
    });
  }

  /**
   * Place collectible weapons on their own spaced tiles and assign each a
   * distinct id from the floor's pool. Determinism comes from the shared rng.
   */
  function selectWeaponPickups(openCells, count, blocked, rng, floorIndex) {
    if (count <= 0 || !weaponsApi) return [];
    const cells = selectSpaced(openCells, count, 4, blocked, rng);
    const used = [];
    return cells.map(function (cell) {
      const id = weaponsApi.pickWeaponId(floorIndex, rng, used);
      used.push(id);
      return { x: cell.x, y: cell.y, id: id, collected: false };
    });
  }

  function generate(seed, floorIndex) {
    const index = Math.max(0, Math.min(LEVELS.length - 1, (floorIndex || 1) - 1));
    const config = LEVELS[index];
    const numericSeed = Number(seed) >>> 0;
    const rng = makeRng((numericSeed ^ Math.imul(index + 1, 0x9e3779b1)) >>> 0);
    const width = config.width;
    const height = config.height;
    const grid = carveMaze(width, height, rng, config.braid, config.rooms);

    // Open a five-by-three entrance hall around the first cell. It gives the
    // lantern somewhere to breathe and makes the opening view feel like a
    // place rather than a single corridor slot.
    for (let y = 1; y <= 3; y += 1) {
      for (let x = 1; x <= 5; x += 1) {
        if (x > 0 && x < width - 1 && y > 0 && y < height - 1) grid[y][x] = 0;
      }
    }

    const start = { x: 3, y: 2 };
    const distances = computeDistances(grid, start);
    let exit = { x: 1, y: 1 };
    let maxDistance = 0;
    for (let y = 1; y < height - 1; y += 1) {
      for (let x = 1; x < width - 1; x += 1) {
        if (distances[y][x] > maxDistance) {
          maxDistance = distances[y][x];
          exit = { x: x, y: y };
        }
      }
    }

    const openCells = collectFloors(grid, start, exit);
    const blocked = new Set([keyOf(start.x, start.y), keyOf(exit.x, exit.y)]);

    const shardPool = openCells.filter(function (cell) {
      return distances[cell.y][cell.x] >= Math.max(3, Math.floor(maxDistance * 0.25));
    });
    const spacing = Math.max(4, Math.floor(Math.min(width, height) / 4));
    const shards = selectSpaced(shardPool, 3, spacing, blocked, rng).map(function (cell, i) {
      return { x: cell.x, y: cell.y, id: i, collected: false };
    });

    const potions = selectSpaced(openCells, config.potions, 3, blocked, rng).map(function (cell) {
      return { x: cell.x, y: cell.y, collected: false };
    });

    const gold = selectSpaced(openCells, config.gold, 1, blocked, rng).map(function (cell) {
      return { x: cell.x, y: cell.y, collected: false };
    });

    const traps = selectTraps(openCells, config.traps, blocked, rng, start);
    const torches = selectTorches(grid, config.torches + (index === 2 ? 1 : 0), rng, start);
    const sanctuaries = collectSanctuaries(grid, torches);
    const sanctuaryKeys = new Set(
      sanctuaries.map(function (cell) {
        return keyOf(cell.x, cell.y);
      })
    );
    const wisps = selectLairs(
      openCells,
      config.wisps || 0,
      blocked,
      sanctuaryKeys,
      distances,
      maxDistance,
      exit,
      rng,
      { spacing: 5, fallbackDistance: 4 }
    );
    const sentries = selectLairs(
      openCells,
      config.sentries || 0,
      blocked,
      sanctuaryKeys,
      distances,
      maxDistance,
      exit,
      rng,
      { spacing: 4, fallbackDistance: 3 }
    );
    const bats = selectLairs(
      openCells,
      config.bats || 0,
      blocked,
      sanctuaryKeys,
      distances,
      maxDistance,
      exit,
      rng,
      { spacing: 3, fallbackDistance: 3 }
    );
    const weapons = selectWeaponPickups(openCells, config.weaponDrops || 0, blocked, rng, index);

    let floorCount = 0;
    for (let y = 0; y < height; y += 1) {
      for (let x = 0; x < width; x += 1) {
        if (grid[y][x] === 0) floorCount += 1;
      }
    }

    return {
      width: width,
      height: height,
      grid: grid,
      start: start,
      exit: { x: exit.x, y: exit.y },
      shards: shards,
      gold: gold,
      potions: potions,
      traps: traps,
      torches: torches,
      sanctuaries: sanctuaries,
      weapons: weapons,
      wisps: wisps,
      sentries: sentries,
      bats: bats,
      wispSpeed: config.wispSpeed || 2,
      distances: distances,
      maxDistance: maxDistance,
      floorCount: floorCount,
      index: index,
      numeral: config.numeral,
      name: config.name,
      nameEn: config.nameEn,
      seed: numericSeed
    };
  }

  return {
    generate: generate,
    LEVELS: LEVELS,
    makeRng: makeRng,
    computeDistances: computeDistances,
    isFloor: isFloor
  };
});
