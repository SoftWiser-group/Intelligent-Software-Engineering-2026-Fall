"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const entities = require("../js/entities.js");

function gridFrom(rows) {
  return rows.map(function (row) {
    return row.split("").map(function (ch) {
      return ch === "#" ? 1 : 0;
    });
  });
}

const ROOM = gridFrom([
  "#########",
  "#.......#",
  "#.......#",
  "#.......#",
  "#########"
]);

const CORRIDOR = gridFrom([
  "###########",
  "#.........#",
  "###########"
]);

function safeOf(cells) {
  return new Set(cells.map(function (cell) {
    return entities.key(cell.x, cell.y);
  }));
}

test("line of sight is blocked by walls", function () {
  const grid = gridFrom([
    "#####",
    "#.#.#",
    "#...#",
    "#####"
  ]);
  assert.equal(entities.lineOfSight(grid, { x: 1, y: 1 }, { x: 3, y: 1 }), false);
  assert.equal(entities.lineOfSight(grid, { x: 1, y: 2 }, { x: 3, y: 2 }), true);
});

test("findPath routes around walls and returns walkable steps", function () {
  const grid = gridFrom([
    "#########",
    "#...#...#",
    "#.#.#.#.#",
    "#.#...#.#",
    "#.#####.#",
    "#.......#",
    "#########"
  ]);
  const path = entities.findPath(grid, { x: 1, y: 1 }, { x: 7, y: 5 });
  assert.ok(path && path.length > 0);
  let previous = { x: 1, y: 1 };
  path.forEach(function (step) {
    assert.equal(grid[step.y][step.x], 0);
    assert.equal(Math.abs(step.x - previous.x) + Math.abs(step.y - previous.y), 1);
    previous = step;
  });
  assert.deepEqual(previous, { x: 7, y: 5 });
});

test("findPath refuses blocked sanctuaries and unreachable goals", function () {
  const blocked = safeOf([{ x: 5, y: 2 }]);
  assert.equal(entities.findPath(ROOM, { x: 1, y: 1 }, { x: 5, y: 2 }, blocked), null);
  assert.equal(entities.findPath(ROOM, { x: 1, y: 1 }, { x: 50, y: 50 }), null);
});

test("createWisp starts at home and is awake", function () {
  const wisp = entities.createWisp({ x: 4, y: 2 }, 0, { speed: 2 });
  assert.deepEqual({ x: wisp.x, y: wisp.y }, { x: 4, y: 2 });
  assert.deepEqual(wisp.home, { x: 4, y: 2 });
  assert.equal(wisp.speed, 2);
  assert.equal(entities.isDormant(wisp, 0), false);
  assert.equal(entities.wispAt([wisp], 4, 2, 0), wisp);
});

test("wisps advance only on their cadence and chase a visible player", function () {
  const wisp = entities.createWisp({ x: 3, y: 1 }, 0, { speed: 2 });
  const context = {
    grid: CORRIDOR,
    player: { x: 8, y: 1 },
    tick: 1,
    now: 0,
    safe: new Set()
  };
  assert.equal(entities.stepWisps([wisp], context).length, 0);
  assert.deepEqual({ x: wisp.x, y: wisp.y }, { x: 3, y: 1 });

  context.tick = 2;
  const events = entities.stepWisps([wisp], context);
  assert.equal(events.length, 2);
  assert.ok(events.some(function (event) {
    return event.type === "alert";
  }));
  assert.ok(events.some(function (event) {
    return event.type === "move";
  }));
  const alertWisp = events.find(function (event) {
    return event.type === "alert";
  });
  assert.equal(alertWisp.wisp, wisp);
  const moved = entities.stepWisps([wisp], Object.assign({}, context, { tick: 4 }));
  assert.ok(moved.some(function (event) {
    return event.type === "move";
  }));
  // The chase should decrease the gap to the player.
  assert.ok(Math.abs(wisp.x - 8) + Math.abs(wisp.y - 1) < 5);
});

test("a wisp that reaches the player strikes and retreats to its lair", function () {
  const wisp = entities.createWisp({ x: 3, y: 2 }, 1, { speed: 2 });
  const events = entities.stepWisps([wisp], {
    grid: ROOM,
    player: { x: 4, y: 2 },
    tick: 2,
    now: 10,
    safe: new Set()
  });
  const strike = events.find(function (event) {
    return event.type === "strike";
  });
  assert.ok(strike);
  assert.equal(strike.from.x, 3, "the strike originates from the wisp's tile");
  assert.equal(strike.from.y, 2);
  assert.deepEqual({ x: wisp.x, y: wisp.y }, { x: 3, y: 2 });
  assert.equal(entities.isDormant(wisp, 10), true);
  assert.equal(entities.isDormant(wisp, 20), false);
  assert.equal(wisp.strikes, 1);
});

test("invulnerable players are not struck and wisps wait", function () {
  const wisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
  const events = entities.stepWisps([wisp], {
    grid: ROOM,
    player: { x: 4, y: 2 },
    tick: 1,
    now: 0,
    safe: new Set(),
    invulnerable: true
  });
  assert.equal(events.some(function (event) {
    return event.type === "strike";
  }), false);
  assert.deepEqual({ x: wisp.x, y: wisp.y }, { x: 3, y: 2 });
});

test("wisps will not enter torch sanctuaries or strike a sheltered player", function () {
  const safe = safeOf([{ x: 4, y: 2 }]);
  const wisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
  for (let tick = 1; tick <= 30; tick += 1) {
    const events = entities.stepWisps([wisp], {
      grid: ROOM,
      player: { x: 4, y: 2 },
      tick: tick,
      now: tick,
      safe: safe
    });
    assert.equal(events.some(function (event) {
      return event.type === "strike";
    }), false);
    assert.equal(safe.has(entities.key(wisp.x, wisp.y)), false);
    assert.equal(ROOM[wisp.y][wisp.x], 0);
  }
});

test("dormant wisps neither move nor collide", function () {
  const wisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
  entities.banish(wisp, 5, 4);
  assert.equal(entities.isDormant(wisp, 6), true);
  const events = entities.stepWisps([wisp], {
    grid: ROOM,
    player: { x: 4, y: 2 },
    tick: 1,
    now: 6,
    safe: new Set()
  });
  assert.equal(events.length, 0);
  assert.deepEqual({ x: wisp.x, y: wisp.y }, wisp.home);
});

test("wisps stay on floor tiles and never share a tile", function () {
  const wisps = [
    entities.createWisp({ x: 2, y: 1 }, 0, { speed: 1 }),
    entities.createWisp({ x: 6, y: 3 }, 1, { speed: 1 })
  ];
  for (let tick = 1; tick <= 120; tick += 1) {
    entities.stepWisps(wisps, {
      grid: ROOM,
      player: { x: 5, y: 2 },
      tick: tick,
      now: tick,
      safe: safeOf([{ x: 1, y: 1 }, { x: 7, y: 3 }])
    });
    const seen = new Set();
    wisps.forEach(function (wisp) {
      assert.equal(ROOM[wisp.y][wisp.x], 0, "wisp walked into a wall");
      const k = entities.key(wisp.x, wisp.y);
      assert.equal(seen.has(k), false, "two wisps share a tile");
      seen.add(k);
    });
  }
});
