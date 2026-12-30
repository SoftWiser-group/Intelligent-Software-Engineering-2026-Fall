"use strict";

const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const { createRecordStore, RecordStoreError } = require("./server/records-db.js");

const root = __dirname;
const DEFAULT_PORT = 4173;
const DEFAULT_HOST = "127.0.0.1";
const MAX_BODY_BYTES = 64 * 1024;

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".woff2": "font/woff2",
  ".txt": "text/plain; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon"
};

// Only the browser client is public. Server code, tests and the JSON archive
// are never reachable over HTTP.
const PUBLIC_FILES = new Set(["index.html"]);
const PUBLIC_PREFIXES = ["css/", "js/", "assets/"];

function isPublicPath(relative) {
  if (PUBLIC_FILES.has(relative)) return true;
  return PUBLIC_PREFIXES.some(function (prefix) {
    return relative.startsWith(prefix);
  });
}

function securityHeaders(extra) {
  return Object.assign(
    {
      "X-Content-Type-Options": "nosniff",
      "Referrer-Policy": "no-referrer",
      "X-Frame-Options": "DENY"
    },
    extra || {}
  );
}

function sendJson(response, status, payload) {
  const body = JSON.stringify(payload);
  response.writeHead(
    status,
    securityHeaders({
      "Content-Type": "application/json; charset=utf-8",
      "Content-Length": Buffer.byteLength(body),
      "Cache-Control": "no-store"
    })
  );
  response.end(body);
}

function sendText(response, status, text, extra) {
  response.writeHead(
    status,
    securityHeaders(
      Object.assign(
        {
          "Content-Type": "text/plain; charset=utf-8",
          "Content-Length": Buffer.byteLength(text),
          "Cache-Control": "no-store"
        },
        extra || {}
      )
    )
  );
  response.end(text);
}

function readJsonBody(request, limit) {
  return new Promise(function (resolve, reject) {
    let size = 0;
    const chunks = [];
    let settled = false;

    function fail(error) {
      if (settled) return;
      settled = true;
      reject(error);
    }

    request.on("data", function (chunk) {
      size += chunk.length;
      if (size > limit) {
        const error = new Error("Request body is too large.");
        error.status = 413;
        error.code = "body_too_large";
        fail(error);
        return;
      }
      chunks.push(chunk);
    });

    request.on("end", function () {
      if (settled) return;
      settled = true;
      if (!chunks.length) {
        resolve({});
        return;
      }
      try {
        const parsed = JSON.parse(Buffer.concat(chunks).toString("utf8"));
        if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
          const error = new Error("A JSON object is required.");
          error.status = 400;
          error.code = "invalid_json";
          reject(error);
          return;
        }
        resolve(parsed);
      } catch (parseError) {
        const error = new Error("Malformed JSON body.");
        error.status = 400;
        error.code = "invalid_json";
        reject(error);
      }
    });

    request.on("error", function (error) {
      fail(error);
    });
  });
}

function queryOptions(url) {
  return {
    metric: url.searchParams.get("metric") === "time" ? "time" : "score",
    limit: Number(url.searchParams.get("limit")) || 10,
    playerId: url.searchParams.get("playerId") || null
  };
}

function methodNotAllowed(response, allowed) {
  response.writeHead(
    405,
    securityHeaders({
      Allow: allowed,
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store"
    })
  );
  response.end(JSON.stringify({ error: "method_not_allowed", allowed: allowed }));
}

async function handleApi(request, response, url, store) {
  const pathname = url.pathname;
  const method = request.method || "GET";

  try {
    if ((pathname === "/api/profiles" || pathname === "/api/runs") && method === "POST") {
      const contentType = String(request.headers["content-type"] || "");
      if (!/^application\/json(?:\s*;|$)/i.test(contentType)) {
        sendJson(response, 415, {
          error: "unsupported_media_type",
          message: "POST bodies must use application/json."
        });
        return;
      }
    }

    if (pathname === "/api/health") {
      if (method !== "GET" && method !== "HEAD") return methodNotAllowed(response, "GET, HEAD");
      sendJson(response, 200, {
        ok: true,
        service: "dungeon-explorer-records",
        time: Date.now(),
        players: store.stats().players
      });
      return;
    }

    if (pathname === "/api/stats") {
      if (method !== "GET" && method !== "HEAD") return methodNotAllowed(response, "GET, HEAD");
      sendJson(response, 200, { ok: true, stats: store.stats() });
      return;
    }

    if (pathname === "/api/leaderboard") {
      if (method !== "GET" && method !== "HEAD") return methodNotAllowed(response, "GET, HEAD");
      sendJson(response, 200, Object.assign({ ok: true }, store.leaderboard(queryOptions(url))));
      return;
    }

    if (pathname === "/api/profiles") {
      if (method !== "POST") return methodNotAllowed(response, "POST");
      const body = await readJsonBody(request, MAX_BODY_BYTES);
      const result = store.upsertProfile(body);
      sendJson(response, result.created ? 201 : 200, { ok: true, profile: result.profile, created: result.created });
      return;
    }

    const profileMatch = pathname.match(/^\/api\/profiles\/([^/]+)$/);
    if (profileMatch) {
      if (method !== "GET") return methodNotAllowed(response, "GET");
      let id;
      try {
        id = decodeURIComponent(profileMatch[1]);
      } catch (error) {
        sendJson(response, 400, { error: "invalid_id" });
        return;
      }
      const data = store.profile(id);
      if (!data) {
        sendJson(response, 404, { error: "profile_not_found" });
        return;
      }
      sendJson(response, 200, Object.assign({ ok: true }, data));
      return;
    }

    if (pathname === "/api/runs") {
      if (method !== "POST") return methodNotAllowed(response, "POST");
      const body = await readJsonBody(request, MAX_BODY_BYTES);
      const result = store.submitRun(body);
      sendJson(response, 201, Object.assign({ ok: true }, result));
      return;
    }

    sendJson(response, 404, { error: "api_not_found" });
  } catch (error) {
    if (error instanceof RecordStoreError) {
      sendJson(response, error.status, { error: error.code, message: error.message });
      return;
    }
    if (error && (error.status === 400 || error.status === 413)) {
      sendJson(response, error.status, { error: error.code || "invalid_request", message: error.message });
      return;
    }
    console.error("Dungeon Explorer API error:", error);
    sendJson(response, 500, { error: "internal_error" });
  }
}

function serveStatic(request, response, pathname) {
  const method = request.method || "GET";
  if (method !== "GET" && method !== "HEAD") {
    methodNotAllowed(response, "GET, HEAD");
    return;
  }

  const relative = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
  if (!isPublicPath(relative)) {
    sendText(response, 404, "Not found");
    return;
  }

  const filePath = path.resolve(root, relative);
  if (filePath !== root && !filePath.startsWith(root + path.sep)) {
    sendText(response, 403, "Forbidden");
    return;
  }

  fs.stat(filePath, function (statError, stats) {
    if (statError || !stats.isFile()) {
      sendText(response, 404, "Not found");
      return;
    }

    const ext = path.extname(filePath).toLowerCase();
    const headers = securityHeaders({
      "Content-Type": MIME[ext] || "application/octet-stream",
      "Content-Length": stats.size,
      "Cache-Control": "no-cache"
    });
    response.writeHead(200, headers);
    if (method === "HEAD") {
      response.end();
      return;
    }
    const stream = fs.createReadStream(filePath);
    stream.on("error", function () {
      response.destroy();
    });
    stream.pipe(response);
  });
}

function createServer(options) {
  const opts = options || {};
  const store =
    opts.store ||
    createRecordStore({
      filePath: opts.dbPath || process.env.DUNGEON_DB || path.join(root, "data", "dungeon-records.json")
    });

  const server = http.createServer(function (request, response) {
    let url;
    try {
      url = new URL(request.url, "http://localhost");
    } catch (error) {
      sendText(response, 400, "Bad request");
      return;
    }

    if (url.pathname === "/api" || url.pathname.startsWith("/api/")) {
      handleApi(request, response, url, store).catch(function (error) {
        console.error("Unhandled records API failure:", error);
        if (!response.headersSent) {
          sendJson(response, 500, { error: "internal_error" });
        } else {
          response.destroy();
        }
      });
      return;
    }

    let pathname;
    try {
      pathname = decodeURIComponent(url.pathname);
    } catch (error) {
      sendText(response, 400, "Bad request");
      return;
    }

    serveStatic(request, response, pathname);
  });

  server.recordStore = store;
  return server;
}

if (require.main === module) {
  const port = Number(process.env.PORT) || DEFAULT_PORT;
  const host = process.env.HOST || DEFAULT_HOST;
  const server = createServer();
  server.listen(port, host, function () {
    console.log("Dungeon Explorer is running at http://" + host + ":" + port);
    console.log("Records archive: " + server.recordStore.filePath);
  });
}

module.exports = {
  createServer: createServer,
  root: root,
  MAX_BODY_BYTES: MAX_BODY_BYTES
};
