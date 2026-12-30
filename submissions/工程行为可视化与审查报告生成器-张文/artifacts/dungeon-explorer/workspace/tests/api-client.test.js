"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const api = require("../js/api.js");

function fakeResponse(status, payload) {
  return {
    ok: status >= 200 && status < 300,
    status: status,
    text: function () {
      return Promise.resolve(payload === undefined ? "" : JSON.stringify(payload));
    }
  };
}

test("identity generation produces safe ids and long tokens", function () {
  const first = api.generateIdentity();
  const second = api.generateIdentity();
  assert.match(first.id, /^p_[a-f0-9]{16}$/);
  assert.match(first.token, /^[a-f0-9]{32}$/);
  assert.notEqual(first.id, second.id);
  assert.notEqual(first.token, second.token);
});

test("names are trimmed, stripped of markup and capped", function () {
  assert.equal(api.sanitizeName("  灰烬  行者  "), "灰烬 行者");
  assert.equal(api.sanitizeName("<b>坏</b>"), "b坏/b");
  assert.equal(api.sanitizeName(""), "无名提灯者");
  assert.equal(api.sanitizeName(null), "无名提灯者");
  assert.equal(api.sanitizeName("abcdefghijklmnopqrstuvwxyz").length, api.MAX_NAME_LENGTH);
});

test("client calls the records endpoints and decodes JSON", async function () {
  const calls = [];
  const client = api.createClient({
    baseUrl: "http://example.test/",
    timeout: 2000,
    fetch: function (url, options) {
      calls.push({ url: url, options: options });
      if (url.endsWith("/api/leaderboard?metric=time&limit=5&playerId=p_abc12345")) {
        return Promise.resolve(fakeResponse(200, { ok: true, entries: [] }));
      }
      if (url.endsWith("/api/profiles")) {
        return Promise.resolve(fakeResponse(201, { ok: true, profile: { id: "p_abc12345" } }));
      }
      return Promise.resolve(fakeResponse(200, { ok: true }));
    }
  });

  const board = await client.leaderboard({ metric: "time", limit: 5, playerId: "p_abc12345" });
  assert.deepEqual(board, { ok: true, entries: [] });
  assert.equal(calls[0].url, "http://example.test/api/leaderboard?metric=time&limit=5&playerId=p_abc12345");

  const saved = await client.saveProfile({ id: "p_abc12345", name: "<script>x</script>", token: "token-token-token" });
  assert.equal(saved.profile.id, "p_abc12345");
  const post = calls[1];
  assert.equal(post.options.method, "POST");
  assert.equal(post.options.headers["Content-Type"], "application/json");
  const body = JSON.parse(post.options.body);
  assert.equal(body.name, "scriptx/script");
  assert.equal(body.token, "token-token-token");
});

test("client surfaces API errors with code and status", async function () {
  const client = api.createClient({
    fetch: function () {
      return Promise.resolve(fakeResponse(403, { error: "invalid_token", message: "Nope" }));
    }
  });
  await assert.rejects(
    function () {
      return client.submitRun({ playerId: "p_abc12345", token: "bad", run: {} });
    },
    function (error) {
      return error.code === "invalid_token" && error.status === 403 && /Nope/.test(error.message);
    }
  );
});

test("client reports malformed success payloads and network failures", async function () {
  const malformed = api.createClient({
    fetch: function () {
      return Promise.resolve({
        ok: true,
        status: 200,
        text: function () {
          return Promise.resolve("<html>not json</html>");
        }
      });
    }
  });
  const result = await malformed.health();
  assert.deepEqual(result, { raw: "<html>not json</html>" });

  const offline = api.createClient({
    fetch: function () {
      return Promise.reject(new Error("boom"));
    }
  });
  await assert.rejects(
    function () {
      return offline.stats();
    },
    function (error) {
      return error.code === "network_error" && error.status === 0;
    }
  );
});
