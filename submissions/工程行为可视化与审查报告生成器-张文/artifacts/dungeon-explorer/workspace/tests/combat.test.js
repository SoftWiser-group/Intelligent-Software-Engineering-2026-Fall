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

test("attackTarget follows the explorer's facing", function () {
  assert.deepEqual(entities.attackTarget({ x: 4, y: 2, facing: "up" }), { x: 4, y: 1 });
  assert.deepEqual(entities.attackTarget({ x: 4, y: 2, facing: "right" }), { x: 5, y: 2 });
  assert.deepEqual(entities.attackTarget({ x: 4, y: 2, facing: "down" }), { x: 4, y: 3 });
  assert.deepEqual(entities.attackTarget({ x: 4, y: 2, facing: "left" }), { x: 3, y: 2 });
  assert.deepEqual(entities.attackTarget({ x: 4, y: 2 }), { x: 4, y: 3 });
});

test("a blade swing extinguishes an adjacent wisp permanently", function () {
  const wisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
  const player = { x: 4, y: 2, facing: "left" };
  const result = entities.resolveAttack([wisp], { grid: ROOM, player: player, now: 12 });
  assert.equal(result.hit, true);
  assert.equal(result.reason, "wisp");
  assert.deepEqual(result.target, { x: 3, y: 2 });
  assert.equal(result.wisp, wisp);
  assert.equal(wisp.slain, true);
  assert.equal(entities.isActive(wisp, 12), false);
  assert.equal(entities.wispAt([wisp], 3, 2, 12), null);

  const events = entities.stepWisps([wisp], {
    grid: ROOM,
    player: player,
    tick: 1,
    now: 30,
    safe: new Set()
  });
  assert.equal(events.length, 0, "a slain wisp never moves again");
  entities.banish(wisp, 40, 2);
  assert.equal(wisp.slain, true, "banish cannot revive an extinguished wisp");
  assert.equal(entities.isActive(wisp, 100), false);
});

test("attacks miss walls, empty tiles and sleeping wisps", function () {
  const wisp = entities.createWisp({ x: 4, y: 2 }, 0, { speed: 1 });
  const wallSwing = entities.resolveAttack([wisp], {
    grid: ROOM,
    player: { x: 1, y: 1, facing: "left" },
    now: 0
  });
  assert.equal(wallSwing.hit, false);
  assert.equal(wallSwing.reason, "wall");

  const emptySwing = entities.resolveAttack([wisp], {
    grid: ROOM,
    player: { x: 6, y: 2, facing: "right" },
    now: 0
  });
  assert.equal(emptySwing.hit, false);
  assert.equal(emptySwing.reason, "empty");

  entities.banish(wisp, 10, 5);
  const dormantSwing = entities.resolveAttack([wisp], {
    grid: ROOM,
    player: { x: 4, y: 3, facing: "up" },
    now: 12
  });
  assert.equal(dormantSwing.hit, false);
  assert.equal(dormantSwing.reason, "empty");
  assert.equal(wisp.slain, false);
});

test("attacks only reach one tile and cannot hit through walls", function () {
  const grid = gridFrom([
    "#####",
    "#...#",
    "#.#.#",
    "#...#",
    "#####"
  ]);
  const farWisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
  const result = entities.resolveAttack([farWisp], {
    grid: grid,
    player: { x: 1, y: 2, facing: "right" },
    now: 0
  });
  assert.equal(result.hit, false);
  assert.equal(result.reason, "wall");
  assert.equal(farWisp.slain, false);
});
