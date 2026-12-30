"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const weapons = require("../js/weapons.js");

function gridFrom(rows) {
  return rows.map(function (row) {
    return row.split("").map(function (ch) {
      return ch === "#" ? 1 : 0;
    });
  });
}

const ROOM = gridFrom([
  "##########",
  "#........#",
  "#........#",
  "#........#",
  "##########"
]);

test("weapon catalogue exposes one unlimited starter and three limited pickups", function () {
  assert.deepEqual(weapons.WEAPON_IDS.slice().sort(), ["daggers", "ember", "glaive", "maul"]);
  const starter = weapons.getWeapon("ember");
  assert.equal(starter.id, weapons.DEFAULT_WEAPON);
  assert.equal(starter.charges, null);
  assert.equal(starter.pattern, "single");
  assert.equal(starter.range, 1);
  assert.equal(weapons.chargesText(weapons.createWeaponState()), "无限耐久");

  ["daggers", "glaive", "maul"].forEach(function (id) {
    const weapon = weapons.getWeapon(id);
    assert.equal(weapon.id, id);
    assert.ok(weapon.charges > 0, id + " needs limited charges");
    assert.ok(weapon.cooldown > 0);
    assert.ok(weapon.power >= 1);
    assert.ok(weapon.name.length > 0);
    assert.ok(weapon.description.length > 0);
  });

  // Unknown ids fall back to the starting blade instead of throwing.
  assert.equal(weapons.getWeapon("missing").id, "ember");
  assert.equal(weapons.getWeapon(null).id, "ember");
  assert.equal(weapons.isWeaponId("glaive"), true);
  assert.equal(weapons.isWeaponId("missing"), false);
});

test("single-target weapons only reach the tile directly ahead", function () {
  for (const facing of ["up", "right", "down", "left"]) {
    const cells = weapons.getAttackCells({ x: 4, y: 2 }, facing, ROOM, "ember");
    assert.equal(cells.length, 1);
    const expected = weapons.getAttackArea({ x: 4, y: 2 }, facing, "ember")[0];
    assert.deepEqual(cells[0], expected);
  }
  assert.deepEqual(weapons.getAttackCells({ x: 4, y: 2 }, "up", ROOM, "daggers"), [{ x: 4, y: 1 }]);
  assert.deepEqual(weapons.getAttackCells({ x: 1, y: 1 }, "left", ROOM, "ember"), []);
  assert.deepEqual(weapons.getAttackCells({ x: 1, y: 1 }, "up", ROOM, "ember"), []);
});

test("the glaive pierces two tiles in a line but stops at walls", function () {
  assert.deepEqual(weapons.getAttackCells({ x: 2, y: 2 }, "right", ROOM, "glaive"), [
    { x: 3, y: 2 },
    { x: 4, y: 2 }
  ]);
  // A wall on the second tile limits the thrust to the first tile.
  const partBlocked = gridFrom([
    "#######",
    "#..####",
    "#######"
  ]);
  assert.deepEqual(weapons.getAttackCells({ x: 1, y: 1 }, "right", partBlocked, "glaive"), [
    { x: 2, y: 1 }
  ]);
  // A wall directly ahead blocks the entire line.
  assert.deepEqual(weapons.getAttackCells({ x: 1, y: 1 }, "up", ROOM, "glaive"), []);
  // Near an edge, out-of-bounds tiles are not returned.
  assert.deepEqual(weapons.getAttackCells({ x: 8, y: 2 }, "right", ROOM, "glaive").length, 0);
  // Diagonal walls inside a corridor do not affect a straight line.
  assert.deepEqual(weapons.getAttackCells({ x: 4, y: 2 }, "up", ROOM, "glaive"), [
    { x: 4, y: 1 },
    { x: 4, y: 0 }
  ].filter(function (cell) {
    return ROOM[cell.y][cell.x] === 0;
  }));
});

test("the maul cleaves the front tile and both front diagonals", function () {
  assert.deepEqual(weapons.getAttackCells({ x: 4, y: 2 }, "up", ROOM, "maul"), [
    { x: 4, y: 1 },
    { x: 5, y: 1 },
    { x: 3, y: 1 }
  ]);
  assert.deepEqual(weapons.getAttackCells({ x: 4, y: 2 }, "right", ROOM, "maul"), [
    { x: 5, y: 2 },
    { x: 5, y: 3 },
    { x: 5, y: 1 }
  ]);
  // A wall directly ahead stops the whole sweep.
  assert.deepEqual(weapons.getAttackCells({ x: 1, y: 1 }, "up", ROOM, "maul"), []);

  const pocket = gridFrom([
    "#####",
    "#.#.#",
    "#...#",
    "#####"
  ]);
  // Only the open diagonal is reachable when the front tile is open.
  assert.deepEqual(weapons.getAttackCells({ x: 2, y: 1 }, "left", pocket, "maul"), [
    { x: 1, y: 1 },
    { x: 1, y: 2 }
  ]);
});

test("equipping and spending charges is pure and reverts on shatter", function () {
  const initial = weapons.createWeaponState();
  assert.deepEqual(initial, { id: "ember", charges: null, maxCharges: null });

  const equipped = weapons.equipWeapon(initial, "daggers");
  assert.equal(initial.id, "ember", "equip must not mutate the previous state");
  assert.deepEqual(equipped, { id: "daggers", charges: 10, maxCharges: 10 });
  assert.equal(weapons.chargesText(equipped), "10 / 10 次");

  let state = equipped;
  for (let i = 0; i < 9; i += 1) {
    const spent = weapons.spendCharge(state);
    assert.equal(spent.broke, false);
    state = spent.state;
  }
  assert.equal(state.id, "daggers");
  assert.equal(state.charges, 1);
  assert.equal(weapons.chargesText(state), "1 / 10 次");

  const final = weapons.spendCharge(state);
  assert.equal(final.broke, true);
  assert.equal(final.shattered, "daggers");
  assert.deepEqual(final.state, { id: "ember", charges: null, maxCharges: null });

  // The starter blade never breaks and unknown ids are ignored.
  const starterSpend = weapons.spendCharge(final.state);
  assert.equal(starterSpend.broke, false);
  assert.equal(starterSpend.state.id, "ember");
  const untouched = weapons.equipWeapon(final.state, "nope");
  assert.deepEqual(untouched, { id: "ember", charges: null, maxCharges: null });
});

test("weapon ids cycle through floor pools without repeats", function () {
  const same = function (floor, used) {
    const first = weapons.pickWeaponId(floor, function () { return 0; }, used);
    const second = weapons.pickWeaponId(floor, function () { return 0; }, used);
    assert.equal(first, second, "same rng and used list must be deterministic");
    return first;
  };
  assert.equal(same(0, []), "daggers");
  assert.equal(same(1, []), "daggers");
  assert.equal(same(2, []), "glaive");
  // The starting blade is never generated as a pickup.
  for (let floor = 0; floor < 3; floor += 1) {
    for (let i = 0; i < 20; i += 1) {
      const id = weapons.pickWeaponId(floor, function () { return i / 20; }, []);
      assert.notEqual(id, "ember");
      assert.ok(weapons.PICKUP_POOLS[floor].includes(id));
    }
  }
  // When the first pick is already used, the next pick avoids it.
  assert.equal(weapons.pickWeaponId(0, function () { return 0; }, ["daggers"]), "glaive");
  assert.equal(weapons.pickWeaponId(2, function () { return 0; }, ["glaive"]), "maul");
});
