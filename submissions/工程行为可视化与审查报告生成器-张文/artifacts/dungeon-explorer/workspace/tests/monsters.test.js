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

test("monster factories create distinct kinds with the documented stats", function () {
  const wisp = entities.createWisp({ x: 2, y: 2 }, 0, { speed: 2 });
  const sentry = entities.createSentry({ x: 4, y: 2 }, 1);
  const bat = entities.createBat({ x: 6, y: 2 }, 2);
  assert.equal(wisp.kind, "wisp");
  assert.equal(wisp.hp, 1);
  assert.equal(sentry.kind, "sentry");
  assert.equal(sentry.hp, 2);
  assert.equal(sentry.maxHp, 2);
  assert.equal(sentry.speed, 3);
  assert.equal(sentry.enraged, false);
  assert.equal(bat.kind, "bat");
  assert.equal(bat.hp, 1);
  assert.equal(bat.speed, 1);
  assert.equal(entities.isActive(sentry, 0), true);
  assert.equal(entities.monsterAt([wisp, sentry, bat], 4, 2, 0), sentry);
});

test("a sentry needs two weak hits and enrages after its armour cracks", function () {
  const sentry = entities.createSentry({ x: 3, y: 2 }, 0);
  const player = { x: 4, y: 2, facing: "left" };
  const first = entities.resolveAttack([sentry], { grid: ROOM, player: player, now: 5 });
  assert.equal(first.hit, true);
  assert.equal(first.reason, "sentry");
  assert.equal(first.kind, "sentry");
  assert.equal(first.killed, false);
  assert.equal(sentry.hp, 1);
  assert.equal(sentry.enraged, true);
  assert.equal(sentry.alerted, true);
  assert.equal(sentry.speed, 2, "an enraged sentry closes in faster");
  assert.equal(entities.isActive(sentry, 5), true);

  const second = entities.resolveAttack([sentry], { grid: ROOM, player: player, now: 6 });
  assert.equal(second.hit, true);
  assert.equal(second.killed, true);
  assert.equal(sentry.slain, true);
  assert.equal(sentry.hp, 0);
  assert.equal(entities.isActive(sentry, 6), false);
  assert.equal(entities.monsterAt([sentry], 3, 2, 6), null);
});

test("the maul's power shatters a full-health sentry in one blow", function () {
  const sentry = entities.createSentry({ x: 3, y: 2 }, 0);
  const result = entities.resolveAttack([sentry], {
    grid: ROOM,
    player: { x: 4, y: 2, facing: "left" },
    cells: [{ x: 3, y: 2 }],
    power: 2,
    now: 0
  });
  assert.equal(result.hit, true);
  assert.equal(result.hits.length, 1);
  assert.equal(result.hits[0].killed, true);
  assert.equal(sentry.slain, true);
  assert.equal(sentry.enraged, false);
});

test("multi-tile attacks resolve every monster in the swing", function () {
  const wisp = entities.createWisp({ x: 3, y: 2 }, 0);
  const bat = entities.createBat({ x: 4, y: 2 }, 1);
  const sentry = entities.createSentry({ x: 3, y: 1 }, 2);
  const result = entities.resolveAttack([wisp, bat, sentry], {
    grid: ROOM,
    player: { x: 2, y: 2, facing: "right" },
    cells: [
      { x: 3, y: 2 },
      { x: 4, y: 2 },
      { x: 3, y: 1 }
    ],
    power: 1,
    now: 0
  });
  assert.equal(result.hit, true);
  assert.equal(result.hits.length, 3);
  assert.equal(wisp.slain, true);
  assert.equal(bat.slain, true);
  assert.equal(sentry.hp, 1);
  assert.equal(sentry.slain, false);
  assert.equal(result.killed, true);

  // Empty and wall tiles inside the area simply miss.
  const emptyCells = entities.resolveAttack([entities.createSentry({ x: 7, y: 3 }, 0)], {
    grid: ROOM,
    player: { x: 2, y: 2, facing: "right" },
    cells: [{ x: 3, y: 2 }, { x: 2, y: 2 }],
    now: 0
  });
  assert.equal(emptyCells.hit, false);
  assert.equal(emptyCells.hits.length, 0);
});

test("sentries advance on their slow cadence and chase a visible explorer", function () {
  const sentry = entities.createSentry({ x: 2, y: 1 }, 0);
  const context = {
    grid: CORRIDOR,
    player: { x: 7, y: 1 },
    tick: 1,
    now: 0,
    safe: new Set()
  };
  for (const tick of [1, 2]) {
    context.tick = tick;
    assert.equal(entities.stepMonsters([sentry], context).length, 0, "sentry waits for tick 3");
  }
  context.tick = 3;
  const events = entities.stepMonsters([sentry], context);
  assert.ok(events.some(function (event) {
    return event.type === "alert" && event.kind === "sentry";
  }));
  assert.ok(events.some(function (event) {
    return event.type === "move" && event.kind === "sentry";
  }));
  assert.equal(sentry.x, 3, "sentry stepped toward the player");
});

test("bats move every turn and dive along a clear corridor", function () {
  const bat = entities.createBat({ x: 1, y: 1 }, 0);
  const context = {
    grid: CORRIDOR,
    player: { x: 3, y: 1 },
    tick: 1,
    now: 10,
    safe: new Set()
  };
  const first = entities.stepMonsters([bat], context);
  assert.ok(first.some(function (event) {
    return event.type === "alert" && event.kind === "bat";
  }));
  assert.ok(first.some(function (event) {
    return event.type === "move" && event.to.x === 2 && event.to.y === 1;
  }));

  context.tick = 2;
  const second = entities.stepMonsters([bat], context);
  const strike = second.find(function (event) {
    return event.type === "strike";
  });
  assert.ok(strike, "adjacent bat should strike");
  assert.equal(strike.kind, "bat");
  assert.equal(strike.from.x, 2);
  assert.equal(bat.strikes, 1);
  assert.equal(bat.x, 1, "a striking bat retreats to its lair");
  assert.equal(bat.y, 1);
  assert.equal(entities.isDormant(bat, 10), true);
  assert.equal(entities.isDormant(bat, 15), false);
});

test("mixed monsters never share a tile, cross walls or enter sanctuaries", function () {
  const monsters = [
    entities.createWisp({ x: 2, y: 1 }, 0, { speed: 1 }),
    entities.createSentry({ x: 6, y: 3 }, 1, { speed: 1 }),
    entities.createBat({ x: 7, y: 1 }, 2)
  ];
  const safe = safeOf([
    { x: 1, y: 1 },
    { x: 7, y: 3 },
    { x: 4, y: 2 }
  ]);
  for (let tick = 1; tick <= 160; tick += 1) {
    entities.stepMonsters(monsters, {
      grid: ROOM,
      player: { x: 4, y: 2 },
      tick: tick,
      now: tick,
      safe: safe
    });
    const seen = new Set();
    monsters.forEach(function (monster) {
      assert.equal(ROOM[monster.y][monster.x], 0, "monster walked into a wall");
      const k = entities.key(monster.x, monster.y);
      assert.equal(safe.has(k), false, "monster entered a sanctuary");
      assert.equal(seen.has(k), false, "two monsters share a tile");
      seen.add(k);
    });
  }
});

test("banishment never stacks a returning monster on an occupied lair", function () {
  const returning = entities.createWisp({ x: 2, y: 2 }, 0, { speed: 1 });
  returning.x = 5;
  returning.y = 2;
  const guard = entities.createSentry({ x: 2, y: 2 }, 1);
  const occupied = new Set([entities.key(guard.x, guard.y)]);
  const retreat = entities.freeLairCell(returning, ROOM, occupied, new Set());
  assert.notDeepEqual(retreat, { x: 2, y: 2 });
  assert.equal(ROOM[retreat.y][retreat.x], 0);
  assert.equal(occupied.has(entities.key(retreat.x, retreat.y)), false);
  entities.banish(returning, 0, 4, retreat);
  assert.deepEqual({ x: returning.x, y: returning.y }, retreat);
  assert.notDeepEqual({ x: returning.x, y: returning.y }, { x: guard.x, y: guard.y });
  assert.equal(entities.isDormant(returning, 1), true);
  assert.equal(entities.isDormant(returning, 5), false);

  // With a free home tile the normal lair is still preferred.
  const free = entities.createBat({ x: 6, y: 2 }, 2);
  assert.deepEqual(entities.freeLairCell(free, ROOM, new Set(), new Set()), { x: 6, y: 2 });
});

test("sleeping and slain monsters are skipped by the shared stepper", function () {
  const wisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
  const bat = entities.createBat({ x: 2, y: 2 }, 1);
  entities.extinguish(bat, 0);
  entities.banish(wisp, 5, 4);
  const events = entities.stepMonsters([wisp, bat], {
    grid: ROOM,
    player: { x: 4, y: 2 },
    tick: 1,
    now: 6,
    safe: new Set()
  });
  assert.equal(events.length, 0);
  assert.deepEqual({ x: wisp.x, y: wisp.y }, wisp.home);
  assert.equal(bat.slain, true);
});
