"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const progress = require("../js/progress.js");

function run(overrides) {
  return Object.assign(
    {
      won: false,
      score: 0,
      elapsed: 0,
      depth: 1,
      health: 3,
      shards: 0,
      gold: 0,
      damage: 0,
      wispHits: 0,
      wispsSlain: 0,
      sentriesSlain: 0,
      batsSlain: 0,
      weaponsPicked: 0,
      traps: 0,
      explored: 0,
      floorsCleared: 0
    },
    overrides || {}
  );
}

function unlockedIds(result) {
  return result.unlocked.map(function (item) {
    return item.id;
  });
}

test("empty records have the documented shape", function () {
  const records = progress.emptyRecords();
  assert.equal(records.bestScore, 0);
  assert.equal(records.bestTime, 0);
  assert.equal(records.runs, 0);
  assert.deepEqual(records.achievements, {});
});

test("sanitizeRecords repairs malformed and hostile data", function () {
  const records = progress.sanitizeRecords({
    bestScore: -40,
    bestTime: "nope",
    bestDepth: 99,
    runs: 4,
    victories: 9,
    deaths: 2,
    totalShards: "12",
    totalGold: -3,
    achievements: {
      "first-descent": "1670000000000",
      "ember-sovereign": -1,
      unknown: 50,
      "wisp-warden": "bad"
    }
  });
  assert.equal(records.bestScore, 0);
  assert.equal(records.bestTime, 0);
  assert.equal(records.bestDepth, 3);
  assert.equal(records.runs, 4);
  assert.equal(records.victories, 4, "victories can never exceed runs");
  assert.equal(records.deaths, 0);
  assert.equal(records.totalShards, 12);
  assert.equal(records.totalGold, 0);
  assert.ok(records.achievements["first-descent"] > 0);
  assert.equal(records.achievements["ember-sovereign"], undefined);
  assert.equal(records.achievements.unknown, undefined);
  assert.equal(records.achievements["wisp-warden"], undefined);
  assert.deepEqual(progress.sanitizeRecords(null), progress.emptyRecords());
});

test("applyRun updates bests and career totals", function () {
  const first = progress.applyRun(progress.emptyRecords(), run({
    won: true,
    score: 4200,
    elapsed: 300.7,
    depth: 3,
    health: 2,
    shards: 9,
    gold: 32
  }), 1000);
  assert.equal(first.records.runs, 1);
  assert.equal(first.records.victories, 1);
  assert.equal(first.records.deaths, 0);
  assert.equal(first.records.bestScore, 4200);
  assert.equal(first.records.bestTime, 300);
  assert.equal(first.records.bestDepth, 3);
  assert.equal(first.records.totalShards, 9);
  assert.equal(first.records.totalGold, 32);
  assert.equal(first.newBestScore, true);
  assert.equal(first.newBestTime, true);

  const second = progress.applyRun(first.records, run({ score: 900, depth: 2, elapsed: 50 }), 2000);
  assert.equal(second.records.runs, 2);
  assert.equal(second.records.deaths, 1);
  assert.equal(second.records.bestScore, 4200, "a weaker run must not lower the best score");
  assert.equal(second.records.bestTime, 300, "only winning runs can set the best time");
  assert.equal(second.newBestScore, false);
  assert.equal(second.newBestTime, false);

  const third = progress.applyRun(second.records, run({
    won: true,
    score: 5000,
    elapsed: 240,
    depth: 3
  }), 3000);
  assert.equal(third.records.bestTime, 240);
  assert.equal(third.records.bestScore, 5000);
  assert.equal(third.newBestTime, true);
});

test("achievements unlock once, with a timestamp", function () {
  const first = progress.applyRun(progress.emptyRecords(), run({
    won: true,
    score: 3000,
    elapsed: 210,
    depth: 3,
    health: 1,
    damage: 0,
    gold: 25,
    traps: 3,
    explored: 92
  }), 5555);
  const ids = unlockedIds(first);
  ["first-descent", "ember-sovereign", "flawless", "swift", "gold-hoarder", "trap-dancer", "cartographer", "wisp-warden", "close-call"].forEach(function (id) {
    assert.ok(ids.includes(id), "expected achievement " + id);
    assert.equal(first.records.achievements[id], 5555);
  });

  const replay = progress.applyRun(first.records, run({
    won: true,
    score: 100,
    elapsed: 400,
    depth: 3,
    health: 1,
    gold: 25,
    traps: 3,
    explored: 92
  }), 7777);
  assert.deepEqual(unlockedIds(replay), []);
  assert.equal(replay.records.achievements["swift"], 5555, "unlock timestamps are preserved");
});

test("mid-run unlocks leave end-of-run achievements locked", function () {
  const mid = progress.unlockAchievements(progress.emptyRecords(), run({
    depth: 3,
    wispHits: 0,
    gold: 25,
    traps: 3,
    explored: 90
  }), 1234);
  const ids = unlockedIds(mid);
  assert.ok(ids.includes("first-descent"));
  assert.ok(ids.includes("wisp-warden"));
  assert.ok(ids.includes("gold-hoarder"));
  assert.ok(ids.includes("trap-dancer"));
  assert.ok(ids.includes("cartographer"));
  assert.equal(ids.includes("ember-sovereign"), false);
  assert.equal(ids.includes("flawless"), false);
  assert.equal(ids.includes("swift"), false);
  assert.equal(ids.includes("close-call"), false);
  assert.equal(progress.unlockedCount(mid.records), 5);
});

test("achievement boundaries are exact", function () {
  const cases = [
    { id: "first-descent", match: { depth: 2 }, miss: { depth: 1 } },
    { id: "swift", match: { won: true, elapsed: 240 }, miss: { won: true, elapsed: 240.5 } },
    { id: "gold-hoarder", match: { gold: 25 }, miss: { gold: 24 } },
    { id: "trap-dancer", match: { traps: 3 }, miss: { traps: 2 } },
    { id: "cartographer", match: { explored: 90 }, miss: { explored: 89 } },
    { id: "wisp-warden", match: { depth: 3, wispHits: 0 }, miss: { depth: 3, wispHits: 1 } },
    { id: "flawless", match: { won: true, damage: 0 }, miss: { won: true, damage: 1 } },
    { id: "close-call", match: { won: true, health: 1 }, miss: { won: true, health: 2 } }
  ];
  cases.forEach(function (item) {
    const yes = progress.unlockAchievements(progress.emptyRecords(), run(item.match), 1);
    const no = progress.unlockAchievements(progress.emptyRecords(), run(item.miss), 1);
    assert.ok(unlockedIds(yes).includes(item.id), item.id + " should unlock for a match");
    assert.equal(unlockedIds(no).includes(item.id), false, item.id + " should stay locked");
  });
});

test("blade stats feed the wisp-slayer achievement and career totals", function () {
  const result = progress.applyRun(progress.emptyRecords(), run({
    wispsSlain: 2,
    attacks: 9,
    depth: 3
  }), 4321);
  assert.ok(unlockedIds(result).includes("wisp-slayer"));
  assert.equal(result.records.achievements["wisp-slayer"], 4321);
  assert.equal(result.records.totalWispsSlain, 2);
  assert.equal(progress.normalizeRun({ wispsSlain: 3, attacks: 4 }).wispsSlain, 3);

  const miss = progress.unlockAchievements(progress.emptyRecords(), run({ wispsSlain: 1 }), 1);
  assert.equal(unlockedIds(miss).includes("wisp-slayer"), false);
});

test("weapon and new-monster achievements unlock at their exact boundaries", function () {
  const cases = [
    { id: "weapon-collector", match: { weaponsPicked: 2 }, miss: { weaponsPicked: 1 } },
    { id: "bone-breaker", match: { sentriesSlain: 2 }, miss: { sentriesSlain: 1 } },
    { id: "bat-bane", match: { batsSlain: 3 }, miss: { batsSlain: 2 } }
  ];
  cases.forEach(function (item) {
    const yes = progress.unlockAchievements(progress.emptyRecords(), run(item.match), 1);
    const no = progress.unlockAchievements(progress.emptyRecords(), run(item.miss), 1);
    assert.ok(unlockedIds(yes).includes(item.id), item.id + " should unlock for a match");
    assert.equal(unlockedIds(no).includes(item.id), false, item.id + " should stay locked");
  });
});

test("new monster and weapon stats feed career totals and normalize cleanly", function () {
  const normalized = progress.normalizeRun({
    wispsSlain: 2,
    sentriesSlain: "3",
    batsSlain: 4,
    weaponsPicked: -5
  });
  assert.equal(normalized.wispsSlain, 2);
  assert.equal(normalized.sentriesSlain, 3);
  assert.equal(normalized.batsSlain, 4);
  assert.equal(normalized.weaponsPicked, 0);

  const result = progress.applyRun(progress.emptyRecords(), run({
    wispsSlain: 2,
    sentriesSlain: 2,
    batsSlain: 3,
    weaponsPicked: 2,
    score: 1500
  }), 9000);
  assert.equal(result.records.totalWispsSlain, 2);
  assert.equal(result.records.totalMonstersSlain, 7);
  const ids = unlockedIds(result);
  assert.ok(ids.includes("weapon-collector"));
  assert.ok(ids.includes("bone-breaker"));
  assert.ok(ids.includes("bat-bane"));
  assert.equal(result.records.achievements["bone-breaker"], 9000);
  assert.equal(progress.sanitizeRecords(result.records).totalMonstersSlain, 7);
});

test("zero or missing elapsed values never produce a best time", function () {
  const result = progress.applyRun(progress.emptyRecords(), run({
    won: true,
    elapsed: 0,
    depth: 3
  }), 1);
  assert.equal(result.records.bestTime, 0);
  assert.equal(result.newBestTime, false);
  assert.equal(progress.normalizeRun(null).depth, 1);
});
