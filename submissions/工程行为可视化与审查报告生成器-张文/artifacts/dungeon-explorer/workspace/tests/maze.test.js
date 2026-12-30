"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const maze = require("../js/maze.js");

function key(x, y) {
  return x + "," + y;
}

function floorSet(layout) {
  const cells = new Set();
  for (let y = 0; y < layout.height; y += 1) {
    for (let x = 0; x < layout.width; x += 1) {
      if (layout.grid[y][x] === 0) cells.add(key(x, y));
    }
  }
  return cells;
}

test("generates all three levels with the configured dimensions", function () {
  maze.LEVELS.forEach(function (config, i) {
    const layout = maze.generate(123456, i + 1);
    assert.equal(layout.width, config.width);
    assert.equal(layout.height, config.height);
    assert.equal(layout.numeral, config.numeral);
    assert.ok(layout.name.length > 0);
  });
});

test("outer walls are never carved open", function () {
  for (let seed = 1; seed <= 40; seed += 1) {
    for (let floor = 1; floor <= 3; floor += 1) {
      const layout = maze.generate(seed * 997, floor);
      for (let x = 0; x < layout.width; x += 1) {
        assert.equal(layout.grid[0][x], 1);
        assert.equal(layout.grid[layout.height - 1][x], 1);
      }
      for (let y = 0; y < layout.height; y += 1) {
        assert.equal(layout.grid[y][0], 1);
        assert.equal(layout.grid[y][layout.width - 1], 1);
      }
    }
  }
});

test("every floor tile is reachable from the start", function () {
  for (let seed = 1; seed <= 30; seed += 1) {
    for (let floor = 1; floor <= 3; floor += 1) {
      const layout = maze.generate(seed * 4242 + floor, floor);
      const dist = maze.computeDistances(layout.grid, layout.start);
      for (const cell of floorSet(layout)) {
        const [x, y] = cell.split(",").map(Number);
        assert.notEqual(dist[y][x], -1, "unreachable floor at " + cell);
      }
    }
  }
});

test("collectibles, traps and the exit never overlap", function () {
  for (let seed = 1; seed <= 30; seed += 1) {
    for (let floor = 1; floor <= 3; floor += 1) {
      const layout = maze.generate(seed * 77 + 5, floor);
      assert.equal(layout.shards.length, 3);
      const occupied = new Set();
      const groups = [
        [layout.exit],
        layout.shards,
        layout.gold,
        layout.potions,
        layout.traps,
        layout.wisps,
        layout.sentries,
        layout.bats,
        layout.weapons
      ];
      groups.flat().forEach(function (item) {
        const k = key(item.x, item.y);
        assert.equal(occupied.has(k), false, "overlapping item at " + k);
        occupied.add(k);
      });
      assert.equal(occupied.has(key(layout.start.x, layout.start.y)), false);
    }
  }
});

test("all interactive tiles are walkable, in bounds and reachable", function () {
  for (let seed = 1; seed <= 20; seed += 1) {
    const layout = maze.generate(seed * 31, ((seed - 1) % 3) + 1);
    const dist = maze.computeDistances(layout.grid, layout.start);
    const interactive = [layout.exit]
      .concat(
        layout.shards,
        layout.gold,
        layout.potions,
        layout.traps,
        layout.wisps,
        layout.sentries,
        layout.bats,
        layout.weapons
      );
    interactive.forEach(function (item) {
      assert.ok(item.x >= 0 && item.x < layout.width);
      assert.ok(item.y >= 0 && item.y < layout.height);
      assert.equal(layout.grid[item.y][item.x], 0, "item is inside a wall");
      assert.notEqual(dist[item.y][item.x], -1, "item is unreachable");
    });
  }
});

test("generation is deterministic for the same seed and level", function () {
  const a = maze.generate(87654321, 2);
  const b = maze.generate(87654321, 2);
  assert.deepEqual(a.grid, b.grid);
  assert.deepEqual(a.shards, b.shards);
  assert.deepEqual(a.gold, b.gold);
  assert.deepEqual(a.traps, b.traps);
  assert.equal(a.exit.x, b.exit.x);
  assert.equal(a.exit.y, b.exit.y);
});

test("different seeds produce different layouts", function () {
  const layouts = new Set();
  for (let seed = 1; seed <= 12; seed += 1) {
    layouts.add(JSON.stringify(maze.generate(seed, 1).grid));
  }
  assert.ok(layouts.size > 8, "expected varied maze layouts");
});

test("the exit is placed far from the start", function () {
  for (let seed = 1; seed <= 20; seed += 1) {
    const layout = maze.generate(seed, 1);
    const distance = layout.distances[layout.exit.y][layout.exit.x];
    assert.equal(distance, layout.maxDistance);
    assert.ok(distance >= Math.floor(layout.width / 2));
  }
});

test("every level opens with a five-by-three entrance hall", function () {
  for (let floor = 1; floor <= 3; floor += 1) {
    const layout = maze.generate(424242, floor);
    assert.deepEqual(layout.start, { x: 3, y: 2 });
    for (let y = 1; y <= 3; y += 1) {
      for (let x = 1; x <= 5; x += 1) {
        assert.equal(layout.grid[y][x], 0, "entrance hall is not open at " + x + "," + y);
      }
    }
  }
});

test("torches sit on walls beside walkable floor and are spread out", function () {
  for (let seed = 1; seed <= 20; seed += 1) {
    const layout = maze.generate(seed * 17, 2);
    assert.ok(layout.torches.length >= 6);
    const seen = new Set();
    layout.torches.forEach(function (torch) {
      const key = torch.x + "," + torch.y;
      assert.equal(seen.has(key), false, "duplicate torch");
      seen.add(key);
      assert.equal(layout.grid[torch.y][torch.x], 1, "torch must sit on a wall");
      const touchesFloor =
        maze.isFloor(layout.grid, torch.x + 1, torch.y) ||
        maze.isFloor(layout.grid, torch.x - 1, torch.y) ||
        maze.isFloor(layout.grid, torch.x, torch.y + 1) ||
        maze.isFloor(layout.grid, torch.x, torch.y - 1);
      assert.equal(touchesFloor, true, "torch has no adjacent floor");
    });
  }
});

test("traps never spawn in the starting chamber", function () {
  for (let seed = 1; seed <= 30; seed += 1) {
    const layout = maze.generate(seed * 13, 1);
    layout.traps.forEach(function (trap) {
      const distance = Math.abs(trap.x - layout.start.x) + Math.abs(trap.y - layout.start.y);
      assert.ok(distance >= 4, "trap is too close to the start");
    });
  }
});

test("every level spawns the configured number of wisps in the deep maze", function () {
  for (let seed = 1; seed <= 30; seed += 1) {
    for (let floor = 1; floor <= 3; floor += 1) {
      const layout = maze.generate(seed * 311 + floor, floor);
      assert.equal(layout.wisps.length, maze.LEVELS[floor - 1].wisps);
      assert.ok(layout.wispSpeed >= 2);
      const sanctuaries = new Set(layout.sanctuaries.map(function (cell) {
        return key(cell.x, cell.y);
      }));
      layout.wisps.forEach(function (wisp) {
        assert.equal(layout.grid[wisp.y][wisp.x], 0, "wisp lair must be walkable");
        const distance = layout.distances[wisp.y][wisp.x];
        assert.ok(distance >= 5, "wisp lair is too close to the entrance");
        assert.equal(sanctuaries.has(key(wisp.x, wisp.y)), false, "wisp lair is inside a sanctuary");
      });
    }
  }
});

test("every level spawns its sentries, bats and weapon pickups in valid deep tiles", function () {
  const weapons = require("../js/weapons.js");
  for (let seed = 1; seed <= 30; seed += 1) {
    for (let floor = 1; floor <= 3; floor += 1) {
      const config = maze.LEVELS[floor - 1];
      const layout = maze.generate(seed * 211 + floor, floor);
      assert.equal(layout.sentries.length, config.sentries);
      assert.equal(layout.bats.length, config.bats);
      assert.equal(layout.weapons.length, config.weaponDrops);

      const sanctuaries = new Set(layout.sanctuaries.map(function (cell) {
        return key(cell.x, cell.y);
      }));
      const lairs = layout.wisps.concat(layout.sentries, layout.bats);
      lairs.forEach(function (lair) {
        assert.equal(layout.grid[lair.y][lair.x], 0, "lair must be walkable");
        assert.notEqual(layout.distances[lair.y][lair.x], -1, "lair must be reachable");
        assert.equal(sanctuaries.has(key(lair.x, lair.y)), false, "lair is inside a sanctuary");
        assert.notEqual(key(lair.x, lair.y), key(layout.start.x, layout.start.y));
        assert.notEqual(key(lair.x, lair.y), key(layout.exit.x, layout.exit.y));
      });

      const ids = layout.weapons.map(function (item) {
        return item.id;
      });
      assert.equal(new Set(ids).size, ids.length, "a floor never repeats a weapon id");
      ids.forEach(function (id) {
        assert.ok(weapons.isWeaponId(id));
        assert.notEqual(id, weapons.DEFAULT_WEAPON);
      });
      assert.ok(
        layout.weapons.every(function (item) {
          return weapons.PICKUP_POOLS[floor - 1].includes(item.id);
        }),
        "weapon pickup comes from the floor's pool"
      );
    }
  }
});

test("the deeper floors field more monsters and more dangerous weapons", function () {
  const totals = [1, 2, 3].map(function (floor) {
    const layout = maze.generate(90210, floor);
    return layout.wisps.length + layout.sentries.length + layout.bats.length;
  });
  assert.ok(totals[0] < totals[1] && totals[1] < totals[2], "monster count rises with depth");
  assert.equal(totals[0], 2);
  assert.equal(totals[2], 7);
  const vaultWeapons = maze.generate(90210, 3).weapons.map(function (item) {
    return item.id;
  });
  assert.ok(vaultWeapons.includes("maul"), "the vault can offer the heavy maul");
});

test("torch sanctuaries are walkable tiles next to a sconce", function () {
  for (let seed = 1; seed <= 20; seed += 1) {
    const layout = maze.generate(seed * 29, 2);
    assert.ok(layout.sanctuaries.length > 0);
    layout.sanctuaries.forEach(function (cell) {
      assert.equal(layout.grid[cell.y][cell.x], 0, "sanctuary must be a floor tile");
      const touchesTorch = layout.torches.some(function (torch) {
        return Math.abs(torch.x - cell.x) + Math.abs(torch.y - cell.y) === 1;
      });
      assert.equal(touchesTorch, true, "sanctuary must touch a torch");
    });
  }
});
