/*
 * Dungeon Explorer — persistent user records database.
 *
 * A deliberately small, dependency-free JSON store. It is loaded once at
 * startup, validated on read, and written atomically with a temp file +
 * rename so a crash cannot leave a half-written archive. The store owns
 * player identities, aggregate career stats and the latest expedition runs;
 * leaderboards are derived from the player aggregates.
 */
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const progress = require("../js/progress.js");

const DB_VERSION = 1;
const MAX_NAME_LENGTH = 18;
const MAX_RUNS = 500;
const MAX_PLAYERS = 5000;
const DEFAULT_NAME = "无名提灯者";
const TOKEN_MIN_LENGTH = 16;

const PLAYER_ID_PATTERN = /^[A-Za-z0-9_-]{6,64}$/;
const TOKEN_HASH_PATTERN = /^[a-f0-9]{64}$/;

class RecordStoreError extends Error {
  constructor(code, message, status) {
    super(message || code);
    this.name = "RecordStoreError";
    this.code = code;
    this.status = status || 400;
  }
}

function clampNumber(value, min, max) {
  const number = Number(value);
  if (!Number.isFinite(number)) return min;
  return Math.max(min, Math.min(max, number));
}

function toCount(value) {
  return Math.floor(clampNumber(value, 0, Number.MAX_SAFE_INTEGER));
}

function sanitizeName(value) {
  const text = String(value === undefined || value === null ? "" : value)
    .replace(/[\u0000-\u001f\u007f]/g, " ")
    .replace(/[<>&"'`]/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, MAX_NAME_LENGTH);
  return text || DEFAULT_NAME;
}

function isValidPlayerId(value) {
  return typeof value === "string" && PLAYER_ID_PATTERN.test(value);
}

function hashToken(token) {
  return crypto.createHash("sha256").update(String(token), "utf8").digest("hex");
}

function safeToken(token) {
  return typeof token === "string" && token.length >= TOKEN_MIN_LENGTH && token.length <= 256;
}

function emptyDatabase() {
  return {
    version: DB_VERSION,
    createdAt: 0,
    updatedAt: 0,
    players: {},
    runs: [],
    totals: {
      runs: 0,
      victories: 0,
      shards: 0,
      gold: 0,
      wispsSlain: 0,
      attacks: 0
    }
  };
}

function emptyPlayer(id, name, tokenHash, now) {
  return {
    id: id,
    name: sanitizeName(name),
    tokenHash: tokenHash,
    createdAt: now,
    updatedAt: now,
    runs: 0,
    victories: 0,
    bestScore: 0,
    bestTime: 0,
    bestDepth: 0,
    totalShards: 0,
    totalGold: 0,
    totalWispsSlain: 0,
    lastRunAt: 0
  };
}

function sanitizePlayer(raw, fallbackId) {
  if (!raw || typeof raw !== "object") return null;
  const id = isValidPlayerId(raw.id) ? raw.id : fallbackId;
  if (!isValidPlayerId(id)) return null;
  if (typeof raw.tokenHash !== "string" || !TOKEN_HASH_PATTERN.test(raw.tokenHash)) return null;
  const created = toCount(raw.createdAt);
  const player = emptyPlayer(id, raw.name, raw.tokenHash, created);
  player.updatedAt = toCount(raw.updatedAt) || created;
  player.runs = toCount(raw.runs);
  player.victories = Math.min(player.runs, toCount(raw.victories));
  player.bestScore = toCount(raw.bestScore);
  player.bestTime = toCount(raw.bestTime);
  player.bestDepth = Math.min(3, toCount(raw.bestDepth));
  player.totalShards = toCount(raw.totalShards);
  player.totalGold = toCount(raw.totalGold);
  player.totalWispsSlain = toCount(raw.totalWispsSlain);
  player.lastRunAt = toCount(raw.lastRunAt);
  return player;
}

function sanitizeRun(raw, fallbackId) {
  if (!raw || typeof raw !== "object") return null;
  const playerId = isValidPlayerId(raw.playerId) ? raw.playerId : fallbackId;
  if (!isValidPlayerId(playerId)) return null;
  const clean = progress.normalizeRun(raw);
  const id = typeof raw.id === "string" && /^r_[A-Za-z0-9_-]{6,64}$/.test(raw.id)
    ? raw.id
    : "r_" + crypto.randomBytes(8).toString("hex");
  return {
    id: id,
    playerId: playerId,
    name: sanitizeName(raw.name),
    won: Boolean(clean.won),
    score: Math.min(5000000, clean.score),
    elapsed: Math.min(86400, Math.round(clean.elapsed * 10) / 10),
    depth: clean.depth,
    health: Math.min(99, clean.health),
    shards: Math.min(30, clean.shards),
    gold: Math.min(500, clean.gold),
    damage: Math.min(99, clean.damage),
    wispHits: Math.min(99, clean.wispHits),
    wispsSlain: Math.min(99, clean.wispsSlain),
    sentriesSlain: Math.min(99, clean.sentriesSlain),
    batsSlain: Math.min(99, clean.batsSlain),
    weaponsPicked: Math.min(99, clean.weaponsPicked),
    attacks: Math.min(9999, clean.attacks),
    traps: Math.min(99, clean.traps),
    explored: clean.explored,
    floorsCleared: Math.min(3, clean.floorsCleared),
    seed: Number(raw.seed) >>> 0,
    submittedAt: toCount(raw.submittedAt)
  };
}

function sanitizeDatabase(raw) {
  const clean = emptyDatabase();
  if (!raw || typeof raw !== "object") return clean;
  clean.createdAt = toCount(raw.createdAt);
  clean.updatedAt = toCount(raw.updatedAt);

  const players = raw.players && typeof raw.players === "object" ? raw.players : {};
  let playerCount = 0;
  Object.keys(players).forEach(function (id) {
    if (playerCount >= MAX_PLAYERS) return;
    const player = sanitizePlayer(players[id], id);
    if (player) {
      clean.players[player.id] = player;
      playerCount += 1;
    }
  });

  if (Array.isArray(raw.runs)) {
    raw.runs.forEach(function (item) {
      const run = sanitizeRun(item, item && item.playerId);
      if (!run || !clean.players[run.playerId]) return;
      clean.runs.push(run);
    });
    clean.runs.sort(function (a, b) {
      return a.submittedAt - b.submittedAt;
    });
    if (clean.runs.length > MAX_RUNS) clean.runs = clean.runs.slice(-MAX_RUNS);
  }

  const totals = raw.totals && typeof raw.totals === "object" ? raw.totals : {};
  clean.totals.runs = toCount(totals.runs);
  clean.totals.victories = Math.min(clean.totals.runs, toCount(totals.victories));
  clean.totals.shards = toCount(totals.shards);
  clean.totals.gold = toCount(totals.gold);
  clean.totals.wispsSlain = toCount(totals.wispsSlain);
  clean.totals.attacks = toCount(totals.attacks);
  return clean;
}

function publicPlayer(player) {
  if (!player) return null;
  return {
    id: player.id,
    name: player.name,
    createdAt: player.createdAt,
    updatedAt: player.updatedAt,
    runs: player.runs,
    victories: player.victories,
    bestScore: player.bestScore,
    bestTime: player.bestTime,
    bestDepth: player.bestDepth,
    totalShards: player.totalShards,
    totalGold: player.totalGold,
    totalWispsSlain: player.totalWispsSlain,
    lastRunAt: player.lastRunAt
  };
}

function compareScore(a, b) {
  if (b.bestScore !== a.bestScore) return b.bestScore - a.bestScore;
  const aTime = a.bestTime > 0 ? a.bestTime : Number.POSITIVE_INFINITY;
  const bTime = b.bestTime > 0 ? b.bestTime : Number.POSITIVE_INFINITY;
  if (aTime !== bTime) return aTime - bTime;
  return a.createdAt - b.createdAt;
}

function compareTime(a, b) {
  if (a.bestTime !== b.bestTime) return a.bestTime - b.bestTime;
  return b.bestScore - a.bestScore;
}

function rankOf(players, playerId, metric) {
  const mine = players[playerId];
  if (!mine) return null;
  if (metric === "time") {
    if (!mine.bestTime) return null;
    let better = 0;
    Object.keys(players).forEach(function (id) {
      if (id === playerId) return;
      const other = players[id];
      if (other.bestTime > 0 && other.bestTime < mine.bestTime) better += 1;
    });
    return better + 1;
  }
  if (!mine.bestScore) return null;
  let better = 0;
  Object.keys(players).forEach(function (id) {
    if (id === playerId) return;
    if (players[id].bestScore > mine.bestScore) better += 1;
  });
  return better + 1;
}

function createRecordStore(options) {
  const opts = options || {};
  const filePath = opts.filePath || path.join(__dirname, "..", "data", "dungeon-records.json");
  const maxRuns = Math.max(10, Math.min(MAX_RUNS, opts.maxRuns || MAX_RUNS));
  const clock = typeof opts.now === "function" ? opts.now : function () { return Date.now(); };
  let db = emptyDatabase();
  let loaded = false;

  function now() {
    const value = Number(clock());
    return Number.isFinite(value) && value > 0 ? Math.floor(value) : Date.now();
  }

  function load() {
    loaded = true;
    let text;
    try {
      text = fs.readFileSync(filePath, "utf8");
    } catch (error) {
      db = emptyDatabase();
      db.createdAt = now();
      return db;
    }
    try {
      db = sanitizeDatabase(JSON.parse(text));
    } catch (error) {
      // Keep the damaged archive for forensics instead of silently deleting
      // a user's history, then start with a clean database.
      try {
        fs.renameSync(filePath, filePath + ".corrupt-" + Date.now());
      } catch (renameError) {
        /* A read-only filesystem still gets a safe in-memory database. */
      }
      db = emptyDatabase();
      db.createdAt = now();
    }
    if (!db.createdAt) db.createdAt = now();
    return db;
  }

  function ensureLoaded() {
    if (!loaded) load();
    return db;
  }

  function persist() {
    const parent = path.dirname(filePath);
    fs.mkdirSync(parent, { recursive: true });
    db.updatedAt = now();
    const temp = filePath + ".tmp-" + process.pid + "-" + crypto.randomBytes(4).toString("hex");
    fs.writeFileSync(temp, JSON.stringify(db, null, 2) + "\n", "utf8");
    fs.renameSync(temp, filePath);
    return true;
  }

  function stats() {
    const current = ensureLoaded();
    return {
      players: Object.keys(current.players).length,
      runs: current.totals.runs,
      victories: current.totals.victories,
      shards: current.totals.shards,
      gold: current.totals.gold,
      wispsSlain: current.totals.wispsSlain,
      attacks: current.totals.attacks,
      updatedAt: current.updatedAt
    };
  }

  function getPlayer(playerId) {
    const current = ensureLoaded();
    if (!isValidPlayerId(playerId)) return null;
    return current.players[playerId] || null;
  }

  function requirePlayer(playerId, token) {
    const player = getPlayer(playerId);
    if (!player) throw new RecordStoreError("profile_not_found", "No profile with that id.", 404);
    if (!safeToken(token) || hashToken(token) !== player.tokenHash) {
      throw new RecordStoreError("invalid_token", "The profile token is missing or invalid.", 403);
    }
    return player;
  }

  function upsertProfile(input) {
    const current = ensureLoaded();
    const source = input && typeof input === "object" ? input : {};
    const suppliedId = source.id === undefined || source.id === null || source.id === "" ? null : String(source.id);
    if (suppliedId !== null && !isValidPlayerId(suppliedId)) {
      throw new RecordStoreError("invalid_id", "Player id must be 6-64 letters, digits, _ or -.", 400);
    }
    if (!safeToken(source.token)) {
      throw new RecordStoreError("invalid_token", "A token of at least 16 characters is required.", 400);
    }

    const id = suppliedId || "p_" + crypto.randomBytes(8).toString("hex");
    const tokenHash = hashToken(source.token);
    const existing = current.players[id];
    const stamp = now();

    if (existing) {
      if (existing.tokenHash !== tokenHash) {
        throw new RecordStoreError("invalid_token", "This profile belongs to a different identity.", 403);
      }
      existing.name = sanitizeName(source.name === undefined ? existing.name : source.name);
      existing.updatedAt = stamp;
      persist();
      return { profile: publicPlayer(existing), created: false };
    }

    if (Object.keys(current.players).length >= MAX_PLAYERS) {
      throw new RecordStoreError("archive_full", "The archive has reached its player limit.", 507);
    }
    const player = emptyPlayer(id, source.name, tokenHash, stamp);
    current.players[id] = player;
    persist();
    return { profile: publicPlayer(player), created: true };
  }

  function submitRun(input) {
    const current = ensureLoaded();
    const source = input && typeof input === "object" ? input : {};
    const player = requirePlayer(source.playerId, source.token);
    const clean = sanitizeRun(Object.assign({}, source.run, {
      playerId: player.id,
      name: player.name,
      seed: source.seed,
      submittedAt: now()
    }), player.id);
    if (!clean) {
      throw new RecordStoreError("invalid_run", "The run payload could not be normalized.", 400);
    }

    const stamp = clean.submittedAt;
    const previousBest = player.bestScore;
    const score = clean.score;

    player.runs += 1;
    if (clean.won) player.victories += 1;
    player.bestScore = Math.max(player.bestScore, clean.score);
    player.bestDepth = Math.max(player.bestDepth, clean.depth);
    if (clean.won && clean.elapsed > 0 && (!player.bestTime || clean.elapsed < player.bestTime)) {
      player.bestTime = Math.floor(clean.elapsed);
    }
    player.totalShards += clean.shards;
    player.totalGold += clean.gold;
    player.totalWispsSlain += clean.wispsSlain;
    player.lastRunAt = stamp;
    player.updatedAt = stamp;

    current.runs.push(clean);
    if (current.runs.length > maxRuns) current.runs = current.runs.slice(-maxRuns);

    current.totals.runs += 1;
    if (clean.won) current.totals.victories += 1;
    current.totals.shards += clean.shards;
    current.totals.gold += clean.gold;
    current.totals.wispsSlain += clean.wispsSlain;
    current.totals.attacks += clean.attacks;

    persist();
    return {
      profile: publicPlayer(player),
      run: clean,
      ranks: {
        score: rankOf(current.players, player.id, "score"),
        time: rankOf(current.players, player.id, "time")
      },
      isPersonalBest: score > previousBest,
      personalBest: player.bestScore
    };
  }

  function profile(playerId) {
    const current = ensureLoaded();
    const player = getPlayer(playerId);
    if (!player) return null;
    const recentRuns = current.runs
      .filter(function (run) {
        return run.playerId === player.id;
      })
      .slice(-8)
      .reverse()
      .map(function (run) {
        return Object.assign({}, run);
      });
    return {
      profile: publicPlayer(player),
      ranks: {
        score: rankOf(current.players, player.id, "score"),
        time: rankOf(current.players, player.id, "time")
      },
      recentRuns: recentRuns
    };
  }

  function leaderboard(options) {
    const current = ensureLoaded();
    const opts = options || {};
    const metric = opts.metric === "time" ? "time" : "score";
    const limit = Math.max(1, Math.min(50, toCount(opts.limit) || 10));
    const playerId = typeof opts.playerId === "string" ? opts.playerId : null;
    const players = Object.keys(current.players).map(function (id) {
      return current.players[id];
    });

    let eligible;
    if (metric === "time") {
      eligible = players.filter(function (player) {
        return player.bestTime > 0;
      });
      eligible.sort(compareTime);
    } else {
      eligible = players.filter(function (player) {
        return player.bestScore > 0;
      });
      eligible.sort(compareScore);
    }

    const entries = [];
    let previousValue = null;
    let previousRank = 0;
    eligible.slice(0, limit).forEach(function (player, index) {
      const value = metric === "time" ? player.bestTime : player.bestScore;
      if (previousValue === null || value !== previousValue) {
        previousRank = index + 1;
        previousValue = value;
      }
      entries.push({
        rank: previousRank,
        playerId: player.id,
        name: player.name,
        score: player.bestScore,
        elapsed: player.bestTime,
        depth: player.bestDepth,
        victories: player.victories,
        runs: player.runs,
        updatedAt: player.updatedAt
      });
    });

    return {
      metric: metric,
      entries: entries,
      playerRanks: {
        score: playerId ? rankOf(current.players, playerId, "score") : null,
        time: playerId ? rankOf(current.players, playerId, "time") : null
      },
      stats: stats()
    };
  }

  function snapshot() {
    const current = ensureLoaded();
    return JSON.parse(JSON.stringify(current));
  }

  load();

  return {
    filePath: filePath,
    upsertProfile: upsertProfile,
    submitRun: submitRun,
    profile: profile,
    leaderboard: leaderboard,
    stats: stats,
    getPlayer: getPlayer,
    snapshot: snapshot
  };
}

module.exports = {
  DB_VERSION: DB_VERSION,
  DEFAULT_NAME: DEFAULT_NAME,
  MAX_NAME_LENGTH: MAX_NAME_LENGTH,
  MAX_RUNS: MAX_RUNS,
  RecordStoreError: RecordStoreError,
  createRecordStore: createRecordStore,
  sanitizeName: sanitizeName,
  hashToken: hashToken,
  isValidPlayerId: isValidPlayerId
};
