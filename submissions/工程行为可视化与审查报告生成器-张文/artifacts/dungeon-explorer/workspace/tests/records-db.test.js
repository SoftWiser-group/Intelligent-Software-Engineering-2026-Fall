"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { createRecordStore, RecordStoreError } = require("../server/records-db.js");

function tempDb() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "dungeon-db-"));
  return {
    dir: dir,
    file: path.join(dir, "records.json"),
    cleanup: function () {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  };
}

function identity(name) {
  return {
    id: "p_" + Math.random().toString(16).slice(2, 18).padEnd(16, "0"),
    token: "token-" + Math.random().toString(16).slice(2) + "-0123456789",
    name: name || "测试提灯者"
  };
}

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
      attacks: 0,
      traps: 0,
      explored: 0,
      floorsCleared: 0
    },
    overrides || {}
  );
}

test("profiles are created with a token and protected from impersonation", function () {
  const temp = tempDb();
  try {
    const store = createRecordStore({ filePath: temp.file, now: function () { return 1000; } });
    const me = identity("灰烬");
    const created = store.upsertProfile(me);
    assert.equal(created.created, true);
    assert.equal(created.profile.name, "灰烬");
    assert.equal(created.profile.id, me.id);
    assert.equal(created.profile.tokenHash, undefined);

    const same = store.upsertProfile({ id: me.id, token: me.token, name: "灰烬二代" });
    assert.equal(same.created, false);
    assert.equal(same.profile.name, "灰烬二代");

    assert.throws(function () {
      store.upsertProfile({ id: me.id, token: "wrong-token-long-enough", name: "冒名者" });
    }, function (error) {
      return error instanceof RecordStoreError && error.code === "invalid_token" && error.status === 403;
    });

    assert.throws(function () {
      store.upsertProfile({ name: "no-token" });
    }, function (error) {
      return error instanceof RecordStoreError && error.code === "invalid_token";
    });
  } finally {
    temp.cleanup();
  }
});

test("runs update career totals, bests and leaderboard ranks", function () {
  const temp = tempDb();
  try {
    let tick = 1000;
    const store = createRecordStore({ filePath: temp.file, now: function () { return (tick += 1000); } });
    const a = identity("艾拉");
    const b = identity("布兰");
    store.upsertProfile(a);
    store.upsertProfile(b);

    const first = store.submitRun({
      playerId: a.id,
      token: a.token,
      seed: 42,
      run: run({ won: true, score: 4200, elapsed: 300.6, depth: 3, shards: 9, gold: 20, wispsSlain: 2, attacks: 8 })
    });
    assert.equal(first.profile.runs, 1);
    assert.equal(first.profile.victories, 1);
    assert.equal(first.profile.bestScore, 4200);
    assert.equal(first.profile.bestTime, 300);
    assert.equal(first.profile.totalShards, 9);
    assert.equal(first.profile.totalWispsSlain, 2);
    assert.equal(first.isPersonalBest, true);
    assert.equal(first.ranks.score, 1);

    const second = store.submitRun({
      playerId: b.id,
      token: b.token,
      seed: 43,
      run: run({ won: true, score: 6800, elapsed: 250, depth: 3, shards: 9 })
    });
    assert.equal(second.ranks.score, 1);

    const weaker = store.submitRun({
      playerId: a.id,
      token: a.token,
      run: run({ won: false, score: 900, depth: 2, elapsed: 80 })
    });
    assert.equal(weaker.profile.bestScore, 4200, "a weaker run must not lower the best");
    assert.equal(weaker.profile.runs, 2);
    assert.equal(weaker.ranks.score, 2);
    assert.equal(weaker.ranks.time, 2);
    assert.equal(weaker.isPersonalBest, false);

    const scoreBoard = store.leaderboard({ metric: "score", limit: 10, playerId: a.id });
    assert.equal(scoreBoard.entries.length, 2);
    assert.equal(scoreBoard.entries[0].name, "布兰");
    assert.equal(scoreBoard.entries[0].score, 6800);
    assert.equal(scoreBoard.entries[1].name, "艾拉");
    assert.deepEqual(scoreBoard.playerRanks, { score: 2, time: 2 });

    const timeBoard = store.leaderboard({ metric: "time", limit: 10 });
    assert.equal(timeBoard.entries[0].name, "布兰");
    assert.equal(timeBoard.entries[0].elapsed, 250);
    assert.equal(timeBoard.entries[1].elapsed, 300);

    const stats = store.stats();
    assert.equal(stats.players, 2);
    assert.equal(stats.runs, 3);
    assert.equal(stats.victories, 2);
    assert.equal(stats.shards, 18);
    assert.equal(stats.wispsSlain, 2);
    assert.equal(stats.attacks, 8);
  } finally {
    temp.cleanup();
  }
});

test("profile lookups expose recent runs without secrets", function () {
  const temp = tempDb();
  try {
    let tick = 2000;
    const store = createRecordStore({ filePath: temp.file, now: function () { return (tick += 100); } });
    const me = identity("记录者");
    store.upsertProfile(me);
    for (let i = 0; i < 3; i += 1) {
      store.submitRun({
        playerId: me.id,
        token: me.token,
        run: run({ won: i === 2, score: 100 * (i + 1), depth: i + 1 })
      });
    }
    const profile = store.profile(me.id);
    assert.equal(profile.profile.tokenHash, undefined);
    assert.equal(profile.recentRuns.length, 3);
    assert.equal(profile.recentRuns[0].score, 300, "recent runs are newest first");
    assert.equal(profile.recentRuns[0].won, true);
    assert.equal(store.profile("p_missing00"), null);
  } finally {
    temp.cleanup();
  }
});

test("hostile run payloads are sanitized and capped", function () {
  const temp = tempDb();
  try {
    const store = createRecordStore({ filePath: temp.file, now: function () { return 3000; } });
    const me = identity("<script>alert(1)</script>");
    store.upsertProfile(me);
    assert.equal(store.profile(me.id).profile.name, "scriptalert(1)/scr", "name is stripped of markup");

    const result = store.submitRun({
      playerId: me.id,
      token: me.token,
      run: {
        won: "yes",
        score: -50,
        elapsed: -4,
        depth: 99,
        health: -2,
        shards: 999,
        gold: 9999,
        damage: -1,
        wispHits: 999,
        wispsSlain: 500,
        attacks: 999999,
        traps: 120,
        explored: 400,
        floorsCleared: 99
      }
    });
    assert.equal(result.run.score, 0);
    assert.equal(result.run.elapsed, 0);
    assert.equal(result.run.depth, 3);
    assert.equal(result.run.health, 0);
    assert.equal(result.run.shards, 30);
    assert.equal(result.run.gold, 500);
    assert.equal(result.run.wispHits, 99);
    assert.equal(result.run.explored, 100);
    assert.equal(result.run.floorsCleared, 3);
    assert.equal(result.profile.bestScore, 0);
  } finally {
    temp.cleanup();
  }
});

test("new weapon and monster run fields are sanitized and persist", function () {
  const temp = tempDb();
  try {
    const store = createRecordStore({ filePath: temp.file, now: function () { return 3500; } });
    const me = identity("猎手");
    store.upsertProfile(me);
    const submitted = store.submitRun({
      playerId: me.id,
      token: me.token,
      run: run({
        won: true,
        score: 2400,
        depth: 3,
        wispsSlain: 1,
        sentriesSlain: 3,
        batsSlain: 4,
        weaponsPicked: 2
      })
    });
    assert.equal(submitted.run.sentriesSlain, 3);
    assert.equal(submitted.run.batsSlain, 4);
    assert.equal(submitted.run.weaponsPicked, 2);
    assert.equal(submitted.run.wispsSlain, 1);

    const reloaded = createRecordStore({ filePath: temp.file });
    const profile = reloaded.profile(me.id);
    assert.equal(profile.recentRuns[0].sentriesSlain, 3);
    assert.equal(profile.recentRuns[0].batsSlain, 4);
    assert.equal(profile.recentRuns[0].weaponsPicked, 2);

    const hostile = reloaded.submitRun({
      playerId: me.id,
      token: me.token,
      run: run({ sentriesSlain: 9999, batsSlain: -3, weaponsPicked: "many" })
    });
    assert.equal(hostile.run.sentriesSlain, 99);
    assert.equal(hostile.run.batsSlain, 0);
    assert.equal(hostile.run.weaponsPicked, 0);
  } finally {
    temp.cleanup();
  }
});

test("the archive survives a reload and recovers from corrupt JSON", function () {
  const temp = tempDb();
  try {
    const me = identity("持久者");
    const first = createRecordStore({ filePath: temp.file, now: function () { return 4000; } });
    first.upsertProfile(me);
    first.submitRun({
      playerId: me.id,
      token: me.token,
      run: run({ won: true, score: 1234, depth: 3, elapsed: 120 })
    });
    assert.ok(fs.existsSync(temp.file));

    const second = createRecordStore({ filePath: temp.file });
    const profile = second.profile(me.id);
    assert.equal(profile.profile.name, "持久者");
    assert.equal(profile.profile.bestScore, 1234);
    assert.equal(profile.recentRuns.length, 1);

    fs.writeFileSync(temp.file, "{ not valid json", "utf8");
    const recovered = createRecordStore({ filePath: temp.file });
    assert.equal(recovered.stats().players, 0);
    const backups = fs.readdirSync(temp.dir).filter(function (name) {
      return name.indexOf(".corrupt-") !== -1;
    });
    assert.equal(backups.length, 1, "the damaged archive is kept for recovery");
  } finally {
    temp.cleanup();
  }
});

test("rejects unknown profiles and invalid tokens on submit", function () {
  const temp = tempDb();
  try {
    const store = createRecordStore({ filePath: temp.file });
    assert.throws(function () {
      store.submitRun({ playerId: "p_unknown1", token: "long-enough-token", run: run({}) });
    }, function (error) {
      return error instanceof RecordStoreError && error.code === "profile_not_found";
    });
  } finally {
    temp.cleanup();
  }
});

test("leaderboards share ranks for tied scores and respect the limit", function () {
  const temp = tempDb();
  try {
    let tick = 5000;
    const store = createRecordStore({ filePath: temp.file, now: function () { return (tick += 10); } });
    const a = identity("并列甲");
    const b = identity("并列乙");
    const c = identity("第三名");
    [a, b, c].forEach(function (player) {
      store.upsertProfile(player);
    });
    store.submitRun({ playerId: a.id, token: a.token, run: run({ won: true, score: 3000, elapsed: 200 }) });
    store.submitRun({ playerId: b.id, token: b.token, run: run({ won: true, score: 3000, elapsed: 240 }) });
    store.submitRun({ playerId: c.id, token: c.token, run: run({ won: true, score: 1000, elapsed: 180 }) });

    const board = store.leaderboard({ metric: "score", limit: 2 });
    assert.equal(board.entries.length, 2);
    assert.equal(board.entries[0].rank, 1);
    assert.equal(board.entries[1].rank, 1, "tied scores share a rank");
    const full = store.leaderboard({ metric: "score", limit: 10 });
    assert.equal(full.entries[2].rank, 3, "the next distinct score is rank 3");
    assert.deepEqual(
      full.entries.map(function (entry) { return entry.name; }),
      ["并列甲", "并列乙", "第三名"],
      "ties are ordered by best time"
    );

    const timeBoard = store.leaderboard({ metric: "time", limit: 10 });
    assert.equal(timeBoard.entries[0].name, "第三名");
    assert.equal(timeBoard.entries[0].rank, 1);
  } finally {
    temp.cleanup();
  }
});
