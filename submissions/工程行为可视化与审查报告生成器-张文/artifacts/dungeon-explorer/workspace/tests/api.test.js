"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { createServer } = require("../server.js");

async function startServer() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "dungeon-api-"));
  const server = createServer({ dbPath: path.join(dir, "records.json") });
  await new Promise(function (resolve) {
    server.listen(0, "127.0.0.1", resolve);
  });
  const address = server.address();
  return {
    server: server,
    base: "http://127.0.0.1:" + address.port,
    cleanup: async function () {
      await new Promise(function (resolve) {
        server.close(resolve);
      });
      fs.rmSync(dir, { recursive: true, force: true });
    }
  };
}

function identity(name) {
  return {
    id: "p_" + Math.random().toString(16).slice(2, 18).padEnd(16, "0"),
    token: "api-token-" + Math.random().toString(16).slice(2) + "-0123456789",
    name: name || "接口提灯者"
  };
}

async function json(base, pathname, options) {
  const response = await fetch(base + pathname, options);
  const text = await response.text();
  return {
    status: response.status,
    headers: response.headers,
    body: text ? JSON.parse(text) : null
  };
}

test("records API supports profile creation, runs, leaderboard and stats", async function (t) {
  const app = await startServer();
  t.after(app.cleanup);

  const health = await json(app.base, "/api/health");
  assert.equal(health.status, 200);
  assert.equal(health.body.ok, true);
  assert.equal(health.body.service, "dungeon-explorer-records");

  const me = identity("接口艾拉");
  const created = await json(app.base, "/api/profiles", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(me)
  });
  assert.equal(created.status, 201);
  assert.equal(created.body.profile.name, "接口艾拉");
  assert.equal(created.body.profile.tokenHash, undefined);

  const renamed = await json(app.base, "/api/profiles", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id: me.id, token: me.token, name: "接口艾拉 II" })
  });
  assert.equal(renamed.status, 200);
  assert.equal(renamed.body.created, false);
  assert.equal(renamed.body.profile.name, "接口艾拉 II");

  const runPayload = {
    playerId: me.id,
    token: me.token,
    seed: 987654,
    run: {
      won: true,
      score: 5120,
      elapsed: 180.4,
      depth: 3,
      health: 2,
      shards: 9,
      gold: 18,
      damage: 1,
      wispHits: 1,
      wispsSlain: 3,
      attacks: 7,
      traps: 2,
      explored: 94,
      floorsCleared: 3
    }
  };
  const submitted = await json(app.base, "/api/runs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(runPayload)
  });
  assert.equal(submitted.status, 201);
  assert.equal(submitted.body.run.score, 5120);
  assert.equal(submitted.body.run.wispsSlain, 3);
  assert.equal(submitted.body.profile.bestScore, 5120);
  assert.equal(submitted.body.profile.bestTime, 180);
  assert.equal(submitted.body.ranks.score, 1);
  assert.equal(submitted.body.ranks.time, 1);

  const board = await json(app.base, "/api/leaderboard?metric=score&limit=5&playerId=" + encodeURIComponent(me.id));
  assert.equal(board.status, 200);
  assert.equal(board.body.entries.length, 1);
  assert.equal(board.body.entries[0].name, "接口艾拉 II");
  assert.equal(board.body.entries[0].rank, 1);
  assert.deepEqual(board.body.playerRanks, { score: 1, time: 1 });

  const timeBoard = await json(app.base, "/api/leaderboard?metric=time&limit=5");
  assert.equal(timeBoard.body.entries[0].elapsed, 180);

  const profile = await json(app.base, "/api/profiles/" + encodeURIComponent(me.id));
  assert.equal(profile.status, 200);
  assert.equal(profile.body.profile.bestScore, 5120);
  assert.equal(profile.body.recentRuns.length, 1);
  assert.equal(profile.body.recentRuns[0].wispsSlain, 3);

  const stats = await json(app.base, "/api/stats");
  assert.equal(stats.status, 200);
  assert.equal(stats.body.stats.players, 1);
  assert.equal(stats.body.stats.runs, 1);
  assert.equal(stats.body.stats.wispsSlain, 3);
});

test("records API rejects invalid identities and malformed requests", async function (t) {
  const app = await startServer();
  t.after(app.cleanup);

  const me = identity("守卫");
  await json(app.base, "/api/profiles", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(me)
  });

  const forged = await json(app.base, "/api/runs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ playerId: me.id, token: "not-the-right-token", run: { score: 9999 } })
  });
  assert.equal(forged.status, 403);
  assert.equal(forged.body.error, "invalid_token");

  const malformed = await json(app.base, "/api/profiles", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: "{ bad json"
  });
  assert.equal(malformed.status, 400);
  assert.equal(malformed.body.error, "invalid_json");

  const wrongType = await json(app.base, "/api/profiles", {
    method: "POST",
    headers: { "Content-Type": "text/plain" },
    body: JSON.stringify({ id: me.id, token: me.token, name: "plain" })
  });
  assert.equal(wrongType.status, 415);
  assert.equal(wrongType.body.error, "unsupported_media_type");

  const missingProfile = await json(app.base, "/api/profiles/p_missing00");
  assert.equal(missingProfile.status, 404);
  assert.equal(missingProfile.body.error, "profile_not_found");

  const wrongMethod = await json(app.base, "/api/profile", { method: "GET" });
  assert.equal(wrongMethod.status, 404);

  const badApi = await json(app.base, "/api/nope");
  assert.equal(badApi.status, 404);
  assert.equal(badApi.body.error, "api_not_found");
});

test("server exposes only the browser client, never the database or server code", async function (t) {
  const app = await startServer();
  t.after(app.cleanup);

  const index = await fetch(app.base + "/");
  assert.equal(index.status, 200);
  assert.match(index.headers.get("content-type"), /text\/html/);
  assert.match(await index.text(), /Dungeon Explorer/);

  const css = await fetch(app.base + "/css/style.css");
  assert.equal(css.status, 200);

  const game = await fetch(app.base + "/js/game.js");
  assert.equal(game.status, 200);

  for (const pathname of [
    "/server.js",
    "/server/records-db.js",
    "/data/dungeon-records.json",
    "/tests/api.test.js",
    "/package.json",
    "/README.md",
    "/%2e%2e/server.js"
  ]) {
    const response = await fetch(app.base + pathname);
    assert.ok(response.status === 404 || response.status === 403, pathname + " should not be public");
    await response.text();
  }
});
