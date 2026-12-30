/*
 * Dungeon Explorer — game loop, state, input, HUD, overlays and archive sync.
 * Canvas painting lives in js/renderer.js; pure rules live in js/weapons.js,
 * js/entities.js, js/maze.js and js/progress.js. Classic script so the game can
 * also be opened directly from disk without a build step.
 */
(function () {
  "use strict";

  const mazeApi = window.DungeonMaze;
  const entitiesApi = window.DungeonEntities;
  const progressApi = window.DungeonProgress;
  const weaponsApi = window.DungeonWeapons || null;
  const rendererApi = window.DungeonRenderer || null;
  const apiClient = window.DungeonApi
    ? window.DungeonApi.createClient({ baseUrl: "", timeout: 6500 })
    : null;
  const board = document.getElementById("gameCanvas");
  if (!mazeApi || !board) {
    console.error("Dungeon Explorer could not start: maze module or canvas missing.");
    return;
  }
  if (!entitiesApi || !progressApi || !weaponsApi || !rendererApi) {
    console.warn("Dungeon Explorer: an optional rules or renderer module is missing; running in fallback mode.");
  }

  const minimap = document.getElementById("minimapCanvas");

  const $ = function (id) {
    return document.getElementById(id);
  };

  const ui = {
    app: $("app"),
    boardFrame: $("boardFrame"),
    boardDepth: $("boardDepth"),
    boardFloor: $("boardFloor"),
    boardState: $("boardState"),
    boardStateText: $("boardStateText"),
    compactHealth: $("compactHealth"),
    compactShards: $("compactShards"),
    compactScore: $("compactScore"),
    compactWeapon: $("compactWeapon"),
    levelBanner: $("levelBanner"),
    levelBannerTitle: $("levelBannerTitle"),
    toast: $("toast"),
    bestScore: $("bestScore"),
    recordsButton: $("recordsButton"),
    soundButton: $("soundButton"),
    soundLabel: $("soundLabel"),
    helpButton: $("helpButton"),
    pauseButton: $("pauseButton"),
    runCode: $("runCode"),
    depthNumeral: $("depthNumeral"),
    depthName: $("depthName"),
    scoreValue: $("scoreValue"),
    hearts: $("hearts"),
    timeValue: $("timeValue"),
    shardPips: $("shardPips"),
    slainValue: $("slainValue"),
    weaponCard: $("weaponCard"),
    weaponIconUse: $("weaponIconUse"),
    weaponName: $("weaponName"),
    weaponCharges: $("weaponCharges"),
    weaponTag: $("weaponTag"),
    attackButton: $("attackButton"),
    archiveStatus: $("archiveStatus"),
    archiveStatusText: $("archiveStatusText"),
    objectiveCount: $("objectiveCount"),
    objectiveTitle: $("objectiveTitle"),
    objectiveDesc: $("objectiveDesc"),
    objectiveBar: $("objectiveBar"),
    inlineObjective: $("inlineObjective"),
    inlineProgress: $("inlineProgress"),
    exploredValue: $("exploredValue"),
    eventLog: $("eventLog"),
    footerSeed: $("footerSeed"),
    overlayRoot: $("overlayRoot"),
    overlayContent: $("overlayContent"),
    liveRegion: $("liveRegion"),
    mobileControls: $("mobileControls")
  };

  const BEST_KEY = "dungeon-explorer:best";
  const RECORDS_KEY = "dungeon-explorer:records";
  const PROFILE_KEY = "dungeon-explorer:profile";
  const ATTACK_ANIM = 0.28;
  const MAX_HEALTH = 3;
  const TOTAL_FLOORS = 3;
  const TURN_CADENCE = 0.118;
  const MOVE_REPEAT_DELAY = 0.235;
  const WISP_GRACE_SECONDS = 1.5;
  const REDUCED_MOTION = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const MOBILE_QUERY = window.matchMedia ? window.matchMedia("(max-width: 820px)") : { matches: false };

  // All scoring lives in one table so balance changes stay in one place.
  const SCORING = {
    shard: function (floor) {
      return 200 + floor * 75;
    },
    gold: function (floor) {
      return 25 + (floor - 1) * 10;
    },
    potionWhenFull: 75,
    weaponPickup: 60,
    floorClear: function (floor, health) {
      return 500 + floor * 150 + health * 100;
    },
    wispSlain: function (floor) {
      return 150 + floor * 50;
    },
    sentrySlain: function (floor) {
      return 240 + floor * 60;
    },
    batSlain: function (floor) {
      return 120 + floor * 40;
    },
    trapDisarm: 30,
    trapHitPenalty: 50
  };

  const DIRECTIONS = {
    up: { x: 0, y: -1 },
    right: { x: 1, y: 0 },
    down: { x: 0, y: 1 },
    left: { x: -1, y: 0 }
  };

  const noop = function () {};
  const audio = window.DungeonAudio
    ? new window.DungeonAudio()
    : {
        muted: true,
        unlock: noop,
        setMuted: noop,
        click: noop,
        step: noop,
        bump: noop,
        gold: noop,
        shard: noop,
        shardsComplete: noop,
        potion: noop,
        trap: noop,
        blade: noop,
        weaponPickup: noop,
        weaponBreak: noop,
        wispSlain: noop,
        portal: noop,
        floorClear: noop,
        death: noop,
        victory: noop,
        wispWhisper: noop,
        wispAlert: noop,
        wispStrike: noop,
        wispBanish: noop,
        sentryAlert: noop,
        sentryCrack: noop,
        sentryStrike: noop,
        batAlert: noop,
        batStrike: noop,
        achievement: noop
      };

  const state = {
    phase: "menu",
    preview: true,
    runSeed: 0,
    runCode: "01",
    floor: 1,
    maze: null,
    seen: [],
    seenFloorCount: 0,
    exploredPercent: 0,
    special: new Set(),
    player: { x: 1, y: 1, renderX: 1, renderY: 1, facing: "down", walk: 0, bump: 0 },
    weapon: weaponsApi ? weaponsApi.createWeaponState() : { id: "ember", charges: null, maxCharges: null },
    wisps: [],
    sentries: [],
    bats: [],
    safeCells: new Set(),
    // Legacy `wisp*` names now track every monster kind; keeping them preserves
    // debug snapshots and save-facing behaviour from earlier rounds.
    wispGraceUntil: 0,
    wispThreat: false,
    wispTipShown: false,
    sentryTipShown: false,
    batTipShown: false,
    lastWispSound: -10,
    health: MAX_HEALTH,
    score: 0,
    shards: 0,
    totalShards: 0,
    goldCollected: 0,
    damageTaken: 0,
    wispHits: 0,
    wispsSlain: 0,
    sentriesSlain: 0,
    batsSlain: 0,
    weaponsPicked: 0,
    attacks: 0,
    trapsTriggered: 0,
    floorsCleared: 0,
    deepest: 1,
    maxExplored: 0,
    moves: 0,
    turns: 0,
    elapsed: 0,
    exitOpen: false,
    clock: 0,
    attackAnim: 0,
    attackDir: "down",
    attackTarget: { x: 0, y: 0 },
    attackCells: [],
    attackWeapon: "ember",
    attackReadyAt: 0,
    attackCooldownTimer: 0,
    attackTipShown: false,
    particles: [],
    dust: [],
    held: new Map(),
    lastDir: null,
    nextMoveAt: 0,
    shake: 0,
    flash: 0,
    log: [],
    timers: [],
    toastTimer: 0,
    bannerTimer: 0,
    endShown: false,
    endWon: false,
    newBest: false,
    newBestTime: false,
    helpReturn: "menu",
    recordsReturn: "menu",
    runUnlocks: [],
    syncStarted: false,
    syncToken: null,
    lastSync: null,
    endSyncText: "",
    endSyncTone: "",
    lastMapDraw: 0,
    lastHudTick: 0,
    lastBumpAt: 0,
    lastSealHint: 0,
    portalEmit: 0,
    mapDirty: true,
    camera: { x: 0, y: 0 }
  };

  const view = {
    w: 0,
    h: 0,
    dpr: 1,
    tile: 32,
    ox: 0,
    oy: 0,
    ready: false,
    mobile: false
  };

  const mapView = { w: 0, h: 0, dpr: 1, ready: false };

  const renderer = rendererApi
    ? rendererApi.createRenderer({
        canvas: board,
        ctx: board.getContext("2d"),
        minimap: minimap,
        mctx: minimap ? minimap.getContext("2d") : null,
        getState: function () {
          return state;
        },
        getView: function () {
          return view;
        },
        getMapView: function () {
          return mapView;
        },
        entitiesApi: entitiesApi,
        weaponsApi: weaponsApi,
        clamp: clamp,
        hash2: hash2,
        cellKey: cellKey,
        attackAnim: ATTACK_ANIM
      })
    : null;

  let records = loadRecords();
  let best = Math.max(records.bestScore, readBest());
  let playerProfile = loadProfile();
  const archive = {
    online: false,
    known: false,
    profile: null,
    stats: null,
    lastError: null
  };
  let profileRequest = null;
  let archiveRefreshToken = 0;

  /* ------------------------------------------------------------------ */
  /* Small helpers                                                      */
  /* ------------------------------------------------------------------ */

  function readBest() {
    try {
      const value = Number(window.localStorage.getItem(BEST_KEY));
      return Number.isFinite(value) && value > 0 ? Math.floor(value) : 0;
    } catch (error) {
      return 0;
    }
  }

  function writeBest(value) {
    try {
      window.localStorage.setItem(BEST_KEY, String(value));
    } catch (error) {
      /* Ignore unavailable storage. */
    }
  }

  function loadRecords() {
    let raw = null;
    try {
      raw = JSON.parse(window.localStorage.getItem(RECORDS_KEY) || "null");
    } catch (error) {
      raw = null;
    }
    const clean = progressApi
      ? progressApi.sanitizeRecords(raw)
      : {
          version: 1,
          bestScore: readBest(),
          bestTime: 0,
          bestDepth: 0,
          runs: 0,
          victories: 0,
          deaths: 0,
          totalShards: 0,
          totalGold: 0,
          achievements: {}
        };
    // Migrate the first-round best-score key so existing players keep their
    // record when the fuller records object appears.
    clean.bestScore = Math.max(clean.bestScore, readBest());
    return clean;
  }

  function persistRecords() {
    try {
      window.localStorage.setItem(RECORDS_KEY, JSON.stringify(records));
    } catch (error) {
      /* Ignore unavailable storage. */
    }
    if (records.bestScore > 0) writeBest(records.bestScore);
  }

  function fallbackIdentity() {
    const hex = function (length) {
      let text = "";
      for (let i = 0; i < length; i += 1) text += Math.floor(Math.random() * 16).toString(16);
      return text;
    };
    return { id: "p_" + hex(16), token: hex(32) };
  }

  function loadProfile() {
    let raw = null;
    try {
      raw = JSON.parse(window.localStorage.getItem(PROFILE_KEY) || "null");
    } catch (error) {
      raw = null;
    }
    const source = raw && typeof raw === "object" ? raw : {};
    const validId = typeof source.id === "string" && /^[A-Za-z0-9_-]{6,64}$/.test(source.id);
    const validToken = typeof source.token === "string" && source.token.length >= 16;
    let identity;
    if (validId && validToken) {
      identity = { id: source.id, token: source.token };
    } else if (window.DungeonApi) {
      identity = window.DungeonApi.generateIdentity();
    } else {
      identity = fallbackIdentity();
    }
    const fallbackName = "提灯者-" + identity.id.slice(-4).toUpperCase();
    const name = window.DungeonApi
      ? window.DungeonApi.sanitizeName(source.name || fallbackName)
      : String(source.name || fallbackName).slice(0, 18);
    const profile = { id: identity.id, token: identity.token, name: name };
    if (!raw || source.id !== profile.id || source.token !== profile.token || source.name !== profile.name) {
      persistProfile(profile);
    }
    return profile;
  }

  function persistProfile(profile) {
    try {
      window.localStorage.setItem(
        PROFILE_KEY,
        JSON.stringify({ id: profile.id, token: profile.token, name: profile.name })
      );
    } catch (error) {
      /* The archive still works for this session. */
    }
  }

  function updateArchiveStatus(text, tone) {
    if (!ui.archiveStatus || !ui.archiveStatusText) return;
    ui.archiveStatus.classList.remove("is-online", "is-offline", "is-pending");
    if (tone) ui.archiveStatus.classList.add("is-" + tone);
    ui.archiveStatusText.textContent = text;
  }

  function archiveChip(text, tone) {
    const chip = ui.overlayContent && ui.overlayContent.querySelector("#archiveStatusChip");
    if (!chip) return;
    chip.textContent = text;
    chip.className = "archive-chip" + (tone ? " is-" + tone : "");
  }

  function probeArchive() {
    if (!apiClient) {
      updateArchiveStatus("地窟档案 · 离线", "offline");
      return Promise.resolve(false);
    }
    updateArchiveStatus("地窟档案 · 连接中", "pending");
    return apiClient
      .stats()
      .then(function (data) {
        archive.online = true;
        archive.known = true;
        archive.stats = data.stats || null;
        archive.lastError = null;
        updateArchiveStatus("地窟档案 · 在线", "online");
        return true;
      })
      .catch(function (error) {
        archive.online = false;
        archive.lastError = error;
        updateArchiveStatus("地窟档案 · 离线", "offline");
        return false;
      });
  }

  function ensureProfile(force) {
    if (!apiClient) return Promise.reject(new Error("api_unavailable"));
    if (!force && archive.profile && archive.profile.id === playerProfile.id) {
      return Promise.resolve(archive.profile);
    }
    if (profileRequest) return profileRequest;
    profileRequest = apiClient
      .saveProfile(playerProfile)
      .then(function (result) {
        archive.online = true;
        archive.known = true;
        archive.lastError = null;
        archive.profile = result.profile;
        updateArchiveStatus("地窟档案 · 在线", "online");
        return archive.profile;
      })
      .catch(function (error) {
        archive.online = false;
        archive.lastError = error;
        updateArchiveStatus("地窟档案 · 离线", "offline");
        throw error;
      })
      .finally(function () {
        profileRequest = null;
      });
    return profileRequest;
  }

  function escapeHtml(value) {
    return String(value === undefined || value === null ? "" : value).replace(/[&<>"']/g, function (char) {
      return {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
      }[char];
    });
  }

  function formatRecordStamp(stamp) {
    const date = new Date(Number(stamp));
    if (Number.isNaN(date.getTime())) return "—";
    return (
      formatRecordDate(stamp) +
      " " +
      String(date.getHours()).padStart(2, "0") +
      ":" +
      String(date.getMinutes()).padStart(2, "0")
    );
  }

  function setArchiveNote(text, tone) {
    const note = ui.overlayContent && ui.overlayContent.querySelector("#archiveNote");
    if (!note) return;
    note.textContent = text;
    note.className = "archive-note" + (tone ? " is-" + tone : "");
  }

  function setEndSync(text, tone) {
    state.endSyncText = text;
    state.endSyncTone = tone || "";
    const line = ui.overlayContent && ui.overlayContent.querySelector("#endSync");
    if (!line) return;
    line.textContent = text;
    line.className = "end-sync" + (tone ? " is-" + tone : "");
  }

  function syncRunToServer(context, seed) {
    if (!apiClient) {
      setEndSync("本地档案已保存 · 地窟档案同步未启用", "offline");
      return;
    }
    if (state.syncStarted) return;
    state.syncStarted = true;
    const syncToken = {};
    state.syncToken = syncToken;
    setEndSync("正在同步至地窟档案…", "pending");
    ensureProfile(false)
      .then(function () {
        return apiClient.submitRun({
          playerId: playerProfile.id,
          token: playerProfile.token,
          run: context,
          seed: seed
        });
      })
      .then(function (result) {
        archive.online = true;
        archive.profile = result.profile;
        if (state.syncToken !== syncToken) return;
        state.lastSync = result;
        const rank = result.ranks ? result.ranks.score : null;
        const best = result.isPersonalBest ? " · 新的个人最佳" : "";
        setEndSync(
          "已铭刻于地窟档案" + (rank ? " · 最佳分数第 " + rank + " 名" : "") + best,
          "online"
        );
        updateArchiveStatus("地窟档案 · 已同步", "online");
      })
      .catch(function () {
        archive.online = false;
        if (state.syncToken !== syncToken) return;
        setEndSync("地窟档案离线 · 本局已保存在本机", "offline");
        updateArchiveStatus("地窟档案 · 离线", "offline");
      });
  }

  function renderLeaderboard(metric, board) {
    const list = ui.overlayContent && ui.overlayContent.querySelector('[data-board="' + metric + '"]');
    if (!list) return;
    const entries = board && Array.isArray(board.entries) ? board.entries : [];
    if (!entries.length) {
      list.innerHTML = '<li class="leaderboard-empty">尚无记录，等待第一位提灯者。</li>';
      return;
    }
    list.innerHTML = entries
      .map(function (entry) {
        const mine = entry.playerId === playerProfile.id;
        const value = metric === "time" ? formatTime(entry.elapsed) : formatScore(entry.score);
        return (
          '<li class="leaderboard-row' +
          (mine ? " is-you" : "") +
          '"><span class="leaderboard-rank">' +
          entry.rank +
          '</span><span class="leaderboard-name">' +
          escapeHtml(entry.name) +
          '</span><span class="leaderboard-value">' +
          value +
          "</span></li>"
        );
      })
      .join("");
  }

  function renderRecentRuns(runs) {
    const list = ui.overlayContent && ui.overlayContent.querySelector("#recentRuns");
    if (!list) return;
    if (!runs || !runs.length) {
      list.innerHTML = '<li class="leaderboard-empty">完成一次远征并保持在线，足迹会留在这里。</li>';
      return;
    }
    list.innerHTML = runs
      .map(function (run) {
        return (
          '<li class="recent-run' +
          (run.won ? " is-victory" : " is-defeat") +
          '"><span class="recent-run-state">' +
          (run.won ? "通关" : "陨落") +
          '</span><span class="recent-run-depth">第 ' +
          ["I", "II", "III"][Math.max(0, Math.min(2, run.depth - 1))] +
          ' 层</span><span class="recent-run-score">' +
          formatScore(run.score) +
          '</span><span class="recent-run-date">' +
          formatRecordStamp(run.submittedAt) +
          "</span></li>"
        );
      })
      .join("");
  }

  function renderArchiveSummary(data, me, scoreBoard, timeBoard) {
    const stats = (data && data.stats) || archive.stats || null;
    const statsEl = ui.overlayContent && ui.overlayContent.querySelector("#archiveStats");
    if (statsEl) {
      statsEl.textContent = stats
        ? stats.players + " 位提灯者 · " + stats.runs + " 次远征 · " + stats.wispsSlain + " 只游魂熄灭"
        : "—";
    }
    const scoreRank = scoreBoard && scoreBoard.playerRanks ? scoreBoard.playerRanks.score : null;
    const timeRank = timeBoard && timeBoard.playerRanks ? timeBoard.playerRanks.time : null;
    const rankEl = ui.overlayContent && ui.overlayContent.querySelector("#archiveRank");
    if (rankEl) {
      if (!me) {
        rankEl.textContent = "尚未同步远征记录";
      } else {
        rankEl.textContent =
          "你的最佳 · 分数 " +
          (scoreRank ? "第 " + scoreRank + " 名" : "未上榜") +
          " · 速度 " +
          (timeRank ? "第 " + timeRank + " 名" : "未上榜");
      }
    }
    const scoreRankEl = ui.overlayContent && ui.overlayContent.querySelector("#scoreRank");
    if (scoreRankEl) scoreRankEl.textContent = scoreRank ? "你 · 第 " + scoreRank + " 名" : "未上榜";
    const timeRankEl = ui.overlayContent && ui.overlayContent.querySelector("#timeRank");
    if (timeRankEl) timeRankEl.textContent = timeRank ? "你 · 第 " + timeRank + " 名" : "未上榜";
    const identityEl = ui.overlayContent && ui.overlayContent.querySelector("#archiveIdentity");
    if (identityEl) identityEl.textContent = playerProfile.id;
  }

  function refreshArchivePanels(noteOverride) {
    if (!ui.overlayContent) return;
    if (!apiClient) {
      archiveChip("离线", "offline");
      setArchiveNote("地窟档案同步模块不可用 · 本地记录仍然完整", "offline");
      renderLeaderboard("score", null);
      renderLeaderboard("time", null);
      renderRecentRuns([]);
      return;
    }
    const token = (archiveRefreshToken += 1);
    archiveChip("读取中", "pending");
    setArchiveNote("正在读取地窟档案…", "pending");
    Promise.all([
      apiClient.leaderboard({ metric: "score", limit: 5, playerId: playerProfile.id }),
      apiClient.leaderboard({ metric: "time", limit: 5, playerId: playerProfile.id }),
      apiClient.getProfile(playerProfile.id).catch(function (error) {
        if (error && error.status === 404) return null;
        throw error;
      })
    ])
      .then(function (results) {
        if (token !== archiveRefreshToken) return;
        const scoreBoard = results[0];
        const timeBoard = results[1];
        const me = results[2];
        archive.online = true;
        archive.stats = scoreBoard.stats || archive.stats;
        if (me && me.profile) archive.profile = me.profile;
        renderLeaderboard("score", scoreBoard);
        renderLeaderboard("time", timeBoard);
        renderRecentRuns(me ? me.recentRuns : []);
        renderArchiveSummary(scoreBoard, me, scoreBoard, timeBoard);
        archiveChip("在线", "online");
        setArchiveNote(
          noteOverride ||
            (me && me.recentRuns.length
              ? "已连接地窟档案 · 最近远征已同步"
              : "已连接地窟档案 · 完成远征后足迹会出现在这里"),
          "online"
        );
        updateArchiveStatus("地窟档案 · 在线", "online");
      })
      .catch(function () {
        if (token !== archiveRefreshToken) return;
        archive.online = false;
        renderLeaderboard("score", null);
        renderLeaderboard("time", null);
        renderRecentRuns([]);
        archiveChip("离线", "offline");
        setArchiveNote("无法连接地窟档案服务器 · 本机档案仍可使用", "offline");
        updateArchiveStatus("地窟档案 · 离线", "offline");
      });
  }

  function saveProfileName() {
    const input = ui.overlayContent && ui.overlayContent.querySelector("#playerName");
    if (!input) return;
    const name = window.DungeonApi
      ? window.DungeonApi.sanitizeName(input.value)
      : String(input.value || "").trim().slice(0, 18) || "无名提灯者";
    playerProfile.name = name;
    persistProfile(playerProfile);
    input.value = name;
    setArchiveNote("正在保存署名…", "pending");
    if (!apiClient) {
      setArchiveNote("署名已保存在本机 · 地窟档案同步不可用", "offline");
      return;
    }
    ensureProfile(true)
      .then(function () {
        setArchiveNote("署名已保存并同步至地窟档案", "online");
        archiveChip("在线", "online");
        updateArchiveStatus("地窟档案 · 在线", "online");
        refreshArchivePanels("署名已保存并同步至地窟档案");
      })
      .catch(function () {
        setArchiveNote("地窟档案离线 · 署名已保存在本机", "offline");
      });
  }

  function makeRunSeed() {
    if (window.crypto && window.crypto.getRandomValues) {
      const buffer = new Uint32Array(1);
      window.crypto.getRandomValues(buffer);
      return buffer[0] >>> 0;
    }
    return Math.floor(Math.random() * 0xffffffff) >>> 0;
  }

  function runCodeFor(seed) {
    return String((seed % 89) + 10).padStart(2, "0");
  }

  function seedLabel(seed) {
    return (seed >>> 0).toString(16).toUpperCase().padStart(8, "0").slice(-6);
  }

  function clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
  }

  function formatScore(value) {
    return Math.max(0, Math.floor(value)).toLocaleString("en-US");
  }

  function formatTime(seconds) {
    const total = Math.max(0, Math.floor(seconds));
    const minutes = Math.floor(total / 60);
    const secs = total % 60;
    return String(minutes).padStart(2, "0") + ":" + String(secs).padStart(2, "0");
  }

  function makeGrid(width, height, value) {
    return Array.from({ length: height }, function () {
      return new Array(width).fill(value);
    });
  }

  function cellKey(x, y) {
    return x + "," + y;
  }

  function hash2(x, y, salt) {
    const s = salt >>> 0;
    let h = Math.imul((x + 1) | 0, 374761393) ^ Math.imul((y + 1) | 0, 668265263) ^ Math.imul(s + 1, 1442695041);
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
  }

  function iconMarkup(symbol, extraClass) {
    return (
      '<svg class="icon' +
      (extraClass ? " " + extraClass : "") +
      '" aria-hidden="true"><use href="#i-' +
      symbol +
      '"></use></svg>'
    );
  }

  function makeSvgIcon(symbol, className) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", className || "icon");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", "#i-" + symbol);
    use.setAttributeNS("http://www.w3.org/1999/xlink", "xlink:href", "#i-" + symbol);
    svg.appendChild(use);
    return svg;
  }

  function setIconUse(use, symbol) {
    if (!use) return;
    use.setAttribute("href", "#i-" + symbol);
    if (use.setAttributeNS) {
      use.setAttributeNS("http://www.w3.org/1999/xlink", "xlink:href", "#i-" + symbol);
    }
  }

  function announce(message) {
    if (ui.liveRegion) ui.liveRegion.textContent = message;
  }

  function isInteractiveElement(target) {
    if (!target || !target.tagName) return false;
    return /^(BUTTON|A|INPUT|TEXTAREA|SELECT)$/.test(target.tagName);
  }

  function trapOverlayFocus(event) {
    if (event.key !== "Tab" || !ui.overlayRoot || ui.overlayRoot.hidden) return false;
    const focusable = ui.overlayRoot.querySelectorAll(
      'button:not([disabled]), a[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
    );
    const list = Array.prototype.filter.call(focusable, function (element) {
      return element.offsetParent !== null || element === document.activeElement;
    });
    if (!list.length) return false;
    const first = list[0];
    const last = list[list.length - 1];
    const active = document.activeElement;
    if (event.shiftKey) {
      if (active === first || !ui.overlayRoot.contains(active)) {
        event.preventDefault();
        last.focus();
        return true;
      }
    } else if (active === last || !ui.overlayRoot.contains(active)) {
      event.preventDefault();
      first.focus();
      return true;
    }
    return false;
  }

  /* ------------------------------------------------------------------ */
  /* Persisted UI / audio chrome                                        */
  /* ------------------------------------------------------------------ */

  function updateBestUI() {
    if (ui.bestScore) ui.bestScore.textContent = best > 0 ? formatScore(best) : "—";
  }

  function updateSoundUI() {
    if (!ui.soundButton) return;
    const muted = Boolean(audio.muted);
    ui.soundButton.classList.toggle("is-muted", muted);
    ui.soundButton.setAttribute("aria-pressed", String(!muted));
    ui.soundButton.setAttribute("aria-label", muted ? "开启音效" : "关闭音效");
    if (ui.soundLabel) ui.soundLabel.textContent = muted ? "静音" : "音效";
  }

  function toggleSound() {
    audio.unlock();
    const nextMuted = !audio.muted;
    audio.setMuted(nextMuted);
    if (!nextMuted) audio.click();
    updateSoundUI();
  }

  /* ------------------------------------------------------------------ */
  /* Floor setup, world state and progression                           */
  /* ------------------------------------------------------------------ */

  function buildFloor(floorNumber, options) {
    const opts = options || {};
    const layout = mazeApi.generate(state.runSeed, floorNumber);
    state.floor = floorNumber;
    state.maze = layout;
    state.exitOpen = false;
    state.shards = 0;
    state.seen = makeGrid(layout.width, layout.height, false);
    state.seenFloorCount = 0;
    state.exploredPercent = 0;
    state.mapDirty = true;
    state.particles = [];
    state.portalEmit = 0;
    state.special = new Set();
    state.special.add(cellKey(layout.start.x, layout.start.y));
    state.special.add(cellKey(layout.exit.x, layout.exit.y));
    layout.shards.forEach(function (item) {
      state.special.add(cellKey(item.x, item.y));
    });
    layout.gold.forEach(function (item) {
      state.special.add(cellKey(item.x, item.y));
    });
    layout.potions.forEach(function (item) {
      state.special.add(cellKey(item.x, item.y));
    });
    layout.traps.forEach(function (item) {
      state.special.add(cellKey(item.x, item.y));
    });
    (layout.weapons || []).forEach(function (item) {
      state.special.add(cellKey(item.x, item.y));
    });

    state.wisps = entitiesApi
      ? (layout.wisps || []).map(function (home, index) {
          return entitiesApi.createWisp(home, index, { speed: layout.wispSpeed || 2 });
        })
      : [];
    state.sentries = entitiesApi
      ? (layout.sentries || []).map(function (home, index) {
          return entitiesApi.createSentry(home, index);
        })
      : [];
    state.bats = entitiesApi
      ? (layout.bats || []).map(function (home, index) {
          return entitiesApi.createBat(home, index);
        })
      : [];
    state.safeCells = new Set(
      (layout.sanctuaries || []).map(function (cell) {
        return cellKey(cell.x, cell.y);
      })
    );
    state.wispGraceUntil = 0;
    state.wispThreat = false;
    state.lastWispSound = -10;
    state.deepest = Math.max(state.deepest || 1, floorNumber);

    state.player = {
      x: layout.start.x,
      y: layout.start.y,
      renderX: layout.start.x,
      renderY: layout.start.y,
      facing: "down",
      walk: 0,
      bump: 0
    };

    state.preview = Boolean(opts.preview);
    state.held.clear();
    state.lastDir = null;
    state.nextMoveAt = 0;
    revealAround();
    state.player.renderX = state.player.x;
    state.player.renderY = state.player.y;
    state.mapDirty = true;
    computeLayout();
    updateHUD(true);
    if (renderer) renderer.drawMinimap(state.clock);
  }

  function resetRunStats() {
    state.health = MAX_HEALTH;
    state.score = 0;
    state.shards = 0;
    state.totalShards = 0;
    state.goldCollected = 0;
    state.damageTaken = 0;
    state.wispHits = 0;
    state.wispsSlain = 0;
    state.sentriesSlain = 0;
    state.batsSlain = 0;
    state.weaponsPicked = 0;
    state.weapon = weaponsApi ? weaponsApi.createWeaponState() : { id: "ember", charges: null, maxCharges: null };
    state.attacks = 0;
    state.trapsTriggered = 0;
    state.floorsCleared = 0;
    state.deepest = 1;
    state.maxExplored = 0;
    state.moves = 0;
    state.turns = 0;
    state.elapsed = 0;
    state.exitOpen = false;
    state.shake = 0;
    state.flash = 0;
    state.attackAnim = 0;
    state.attackCells = [];
    state.attackWeapon = "ember";
    state.attackReadyAt = 0;
    state.attackTipShown = false;
    state.endShown = false;
    state.endWon = false;
    state.newBest = false;
    state.newBestTime = false;
    state.runUnlocks = [];
    state.syncStarted = false;
    state.syncToken = {};
    state.lastSync = null;
    state.endSyncText = "";
    state.endSyncTone = "";
    state.wispThreat = false;
    state.wispTipShown = false;
    state.sentryTipShown = false;
    state.batTipShown = false;
    state.log = [];
    state.held.clear();
    state.lastDir = null;
    state.lastMapDraw = 0;
    state.lastHudTick = 0;
    state.lastSealHint = -100;
    window.clearTimeout(state.attackCooldownTimer);
    state.attackCooldownTimer = 0;
    if (ui.attackButton) {
      ui.attackButton.classList.remove("is-cooling", "is-hit");
    }
  }

  function initMenuScene() {
    clearTimers();
    hideBanner();
    resetRunStats();
    state.phase = "menu";
    state.preview = true;
    state.runSeed = makeRunSeed();
    state.runCode = runCodeFor(state.runSeed);
    buildFloor(1, { preview: true });
    state.log = [
      { text: "风穿过无人看守的长廊", tone: "", time: "--:--" },
      { text: "三枚余烬碎片仍在地窟深处沉睡", tone: "shard", time: "--:--" },
      { text: "等待下一位提灯者", tone: "teal", time: "--:--" }
    ];
    renderLog();
    updateBestUI();
    updateHUD(true);
    updateControls();
    showStartOverlay();
    announce("Dungeon Explorer。按回车键开始远征。");
  }

  function startRun() {
    audio.unlock();
    audio.click();
    clearTimers();
    hideBanner();
    hideOverlay();
    resetRunStats();
    state.phase = "playing";
    state.preview = false;
    state.runSeed = makeRunSeed();
    state.runCode = runCodeFor(state.runSeed);
    buildFloor(1, { preview: false });
    addLog("第 I 层 · 灰烬前厅", "teal");
    addLog("提灯已点亮，愿火光指引你", "");
    updateHUD(true);
    updateControls();
    state.lastMapDraw = 0;
    state.lastHudTick = 0;
    showToast("WASD / 方向键移动 · 收集碎片并拾取地窟武器", 4300);
    announce("远征开始。第 I 层，灰烬前厅。收集三枚余烬碎片，留意地窟深处的武器。");
    audio.portal();
    state.nextMoveAt = performance.now() / 1000;
    ensureProfile(false).catch(noop);
  }

  function enterFloor(floorNumber) {
    const healed = state.health < MAX_HEALTH;
    if (healed) state.health += 1;
    state.phase = "playing";
    state.preview = false;
    buildFloor(floorNumber, { preview: false });
    hideBanner();
    updateHUD(true);
    updateControls();
    addLog("第 " + state.maze.numeral + " 层 · " + state.maze.name, "teal");
    if (healed) addLog("余烬微光愈合了 1 点生命", "teal");
    showToast("第 " + state.maze.numeral + " 层 · " + state.maze.name, 3000);
    announce("进入第 " + state.maze.numeral + " 层，" + state.maze.name + "。");
    audio.portal();
    checkAchievements();
  }

  function runContext(won) {
    return {
      won: Boolean(won),
      score: state.score,
      elapsed: state.elapsed,
      depth: state.deepest,
      health: state.health,
      shards: state.totalShards,
      gold: state.goldCollected,
      damage: state.damageTaken,
      wispHits: state.wispHits,
      wispsSlain: state.wispsSlain,
      sentriesSlain: state.sentriesSlain,
      batsSlain: state.batsSlain,
      weaponsPicked: state.weaponsPicked,
      attacks: state.attacks,
      traps: state.trapsTriggered,
      explored: state.maxExplored,
      floorsCleared: state.floorsCleared
    };
  }

  function announceUnlocks(unlocked) {
    (unlocked || []).forEach(function (achievement) {
      if (
        state.runUnlocks.some(function (item) {
          return item.id === achievement.id;
        })
      ) {
        return;
      }
      state.runUnlocks.push(achievement);
      addLog("成就解锁 · " + achievement.name, "shard");
      showToast("成就解锁 · " + achievement.name, 2800, "achievement");
      announce("成就解锁：" + achievement.name + "。" + achievement.description);
      audio.achievement();
    });
  }

  function checkAchievements() {
    if (!progressApi || !state.maze || state.phase === "menu") return [];
    const result = progressApi.unlockAchievements(records, runContext(false), Date.now());
    if (!result.unlocked.length) return [];
    records = result.records;
    persistRecords();
    updateBestUI();
    announceUnlocks(result.unlocked);
    return result.unlocked;
  }

  function finishRun(won) {
    if (state.endShown) return;
    clearHeld();
    hideBanner();
    state.phase = won ? "victory" : "gameover";
    state.preview = false;
    state.endWon = Boolean(won);
    const previousBest = best;
    state.newBest = state.score > previousBest;
    const context = runContext(won);
    const runSeed = state.runSeed;

    if (progressApi) {
      const result = progressApi.applyRun(records, context, Date.now());
      records = result.records;
      best = records.bestScore;
      persistRecords();
      state.newBestTime = result.newBestTime;
      announceUnlocks(result.unlocked);
    } else if (state.newBest) {
      best = state.score;
      writeBest(best);
    }

    updateBestUI();
    updateHUD(true);
    updateControls();
    if (won) {
      addLog("你带着余烬宝库的秘密重返地面", "teal");
      audio.victory();
      announce("远征完成。最终得分 " + formatScore(state.score) + "。");
    } else {
      addLog("提灯熄灭于第 " + state.maze.numeral + " 层", "danger");
      announce("远征结束。最终得分 " + formatScore(state.score) + "。");
    }
    state.endShown = true;
    showEndOverlay(won);
    syncRunToServer(context, runSeed);
  }

  function goToMenu() {
    audio.click();
    state.endShown = false;
    hideOverlay();
    initMenuScene();
    updateSoundUI();
  }

  /* ------------------------------------------------------------------ */
  /* Game events                                                        */
  /* ------------------------------------------------------------------ */

  const MONSTER_META = {
    wisp: {
      name: "余烬游魂",
      short: "游魂",
      verb: "熄灭",
      palette: ["#8fe3d0", "#ffe1a8", "#f2b55c", "#e9dfcc"],
      strikePalette: ["#8fe3d0", "#6b8f9c", "#f3d192"],
      moteColors: ["#8fe3d0", "#6b8f9c"],
      collision: "撞入余烬游魂 · 生命 -1",
      strike: "余烬游魂抽走 1 点生命",
      toast: "余烬游魂 · 生命 -1",
      alertLog: "余烬游魂注意到了你"
    },
    sentry: {
      name: "骸骨守卫",
      short: "骨卫",
      verb: "击碎",
      palette: ["#ffe0b0", "#d8c7a2", "#b06a4c", "#f2b55c"],
      strikePalette: ["#e8dcc2", "#b08a5c", "#d56b53"],
      moteColors: ["#d8c7a2", "#b08a5c"],
      collision: "撞入骸骨守卫 · 生命 -1",
      strike: "骸骨守卫挥剑劈中了你",
      toast: "骸骨守卫 · 生命 -1",
      alertLog: "骸骨守卫苏醒了"
    },
    bat: {
      name: "余烬蝠",
      short: "余烬蝠",
      verb: "击落",
      palette: ["#ffd0a8", "#ff9b6b", "#8b5a45", "#ffe1a8"],
      strikePalette: ["#ffb07a", "#c77b56", "#f3d192"],
      moteColors: ["#ffb07a", "#8b5a45"],
      collision: "撞入余烬蝠 · 生命 -1",
      strike: "余烬蝠扑过来夺走 1 点生命",
      toast: "余烬蝠 · 生命 -1",
      alertLog: "余烬蝠俯冲而来"
    }
  };

  function allMonsters() {
    return [].concat(state.wisps || [], state.sentries || [], state.bats || []);
  }

  function monsterMeta(monster) {
    return MONSTER_META[(monster && monster.kind) || "wisp"] || MONSTER_META.wisp;
  }

  function banishToLair(monster) {
    if (!entitiesApi || !monster) return;
    const occupied = new Set();
    allMonsters().forEach(function (other) {
      if (other === monster) return;
      if (entitiesApi.isActive(other, state.elapsed)) occupied.add(cellKey(other.x, other.y));
    });
    const retreat = entitiesApi.freeLairCell(monster, state.maze.grid, occupied, state.safeCells);
    entitiesApi.banish(monster, state.elapsed, undefined, retreat);
  }

  /* ---- Cell pickups and hazards ---- */

  function collectGoldAt(x, y) {
    let picked = false;
    state.maze.gold.forEach(function (item) {
      if (item.collected || item.x !== x || item.y !== y) return;
      item.collected = true;
      state.goldCollected += 1;
      state.score += SCORING.gold(state.floor);
      audio.gold();
      spawnBurst(x, y, ["#f3cf84", "#d9a250", "#fff1c1"], 7, 0.8);
      picked = true;
    });
    return picked;
  }

  function collectPotionAt(x, y) {
    let picked = false;
    state.maze.potions.forEach(function (item) {
      if (item.collected || item.x !== x || item.y !== y) return;
      item.collected = true;
      picked = true;
      if (state.health < MAX_HEALTH) {
        state.health += 1;
        showToast("饮下余烬药剂 · 生命 +1", 1900);
        addLog("饮下余烬药剂 · 生命 +1", "teal");
        announce("饮下药剂，生命恢复一点。");
      } else {
        state.score += SCORING.potionWhenFull;
        showToast("生命已满 · 药剂化为 " + SCORING.potionWhenFull + " 分", 1900);
        addLog("药剂化为余烬 · +" + SCORING.potionWhenFull + " 分", "teal");
      }
      audio.potion();
      spawnBurst(x, y, ["#78d8bb", "#d9f5df", "#4aa38f"], 13, 1.1);
    });
    return picked;
  }

  function collectShardAt(x, y) {
    const layout = state.maze;
    let picked = false;
    layout.shards.forEach(function (item) {
      if (item.collected || item.x !== x || item.y !== y) return;
      item.collected = true;
      picked = true;
      state.shards += 1;
      state.totalShards += 1;
      state.score += SCORING.shard(state.floor);
      state.exitOpen = state.shards >= layout.shards.length;
      audio.shard();
      spawnBurst(x, y, ["#ffe4a1", "#f2b55c", "#fff8da", "#c98337"], 22, 1.35);
      addLog("拾得余烬碎片（" + state.shards + " / " + layout.shards.length + "）", "shard");
      if (state.exitOpen) {
        showToast("三枚碎片共鸣 · 传送门已经开启", 3300, "shard");
        addLog("碎片共鸣 · 传送门已开启", "teal");
        audio.shardsComplete();
        announce("三枚余烬碎片集齐，传送门已经开启。");
      } else {
        showToast("余烬碎片 · " + state.shards + " / " + layout.shards.length, 1900, "shard");
        announce("拾得余烬碎片，已收集 " + state.shards + " 枚，共 3 枚。");
      }
    });
    return picked;
  }

  function collectWeaponAt(x, y) {
    const layout = state.maze;
    let picked = false;
    (layout.weapons || []).forEach(function (item) {
      if (item.collected || item.x !== x || item.y !== y) return;
      item.collected = true;
      picked = true;
      state.weaponsPicked += 1;
      state.score += SCORING.weaponPickup;
      const weapon = weaponsApi
        ? weaponsApi.getWeapon(item.id)
        : { name: "余烬兵刃", charges: 1, palette: ["#ffe1a8", "#f2b55c"] };
      state.weapon = weaponsApi ? weaponsApi.equipWeapon(state.weapon, item.id) : state.weapon;
      const charges = weaponsApi ? weaponsApi.chargesText(state.weapon) : "1 次";
      audio.weaponPickup();
      spawnBurst(x, y, weapon.palette, 16, 1.15);
      addLog("拾得武器 · " + weapon.name + "（" + charges + "）", "shard");
      showToast("拾得 " + weapon.name + " · " + charges, 2600, "shard");
      announce("拾得武器 " + weapon.name + "，" + charges + "。");
    });
    return picked;
  }

  function triggerTrapAt(x, y) {
    let triggered = false;
    state.maze.traps.forEach(function (trap) {
      if (trap.spent || trap.x !== x || trap.y !== y) return;
      trap.spent = true;
      triggered = true;
      state.health = Math.max(0, state.health - 1);
      state.damageTaken += 1;
      state.trapsTriggered += 1;
      state.score = Math.max(0, state.score - SCORING.trapHitPenalty);
      state.shake = 13;
      state.flash = 1;
      audio.trap();
      spawnBurst(x, y, ["#d56b53", "#f0a078", "#7b3025"], 17, 1.5);
      addLog("触发尖刺陷阱 · 生命 -1", "danger");
      if (state.health <= 0) {
        showToast("生命耗尽 · 提灯正在熄灭", 2600, "warning");
        updateHUD();
        checkAchievements();
        die();
        return;
      }
      showToast("尖刺陷阱 · 生命 -1", 1900, "warning");
      announce("触发陷阱，剩余生命 " + state.health + " 点。");
      updateHUD();
      checkAchievements();
    });
    return triggered;
  }

  function checkExitAt(x, y) {
    const layout = state.maze;
    if (x !== layout.exit.x || y !== layout.exit.y) return;
    if (state.exitOpen) {
      completeFloor();
      return;
    }
    const now = performance.now() / 1000;
    if (now - state.lastSealHint > 1.8) {
      state.lastSealHint = now;
      audio.bump();
      const missing = layout.shards.length - state.shards;
      showToast("传送门仍被封印 · 还需 " + missing + " 枚碎片", 1900);
      announce("传送门尚未开启，还需要 " + missing + " 枚碎片。");
    }
  }

  function resolveCell(x, y) {
    let dirtyHud = false;
    if (collectGoldAt(x, y)) dirtyHud = true;
    if (collectPotionAt(x, y)) dirtyHud = true;
    if (collectShardAt(x, y)) dirtyHud = true;
    if (collectWeaponAt(x, y)) dirtyHud = true;
    if (triggerTrapAt(x, y)) dirtyHud = true;
    if (state.phase !== "playing") {
      if (dirtyHud) updateHUD();
      return;
    }
    checkExitAt(x, y);
    if (dirtyHud) updateHUD();
  }

  function completeFloor() {
    if (state.phase !== "playing") return;
    clearHeld();
    hideToast();
    state.phase = "transition";
    const bonus = SCORING.floorClear(state.floor, state.health);
    state.score += bonus;
    state.floorsCleared += 1;
    audio.floorClear();
    addLog("第 " + state.maze.numeral + " 层完成 · 奖励 +" + bonus, "shard");
    updateHUD(true);
    updateControls();
    checkAchievements();
    announce("第 " + state.maze.numeral + " 层完成，奖励 " + bonus + " 分。");

    if (state.floor >= TOTAL_FLOORS) {
      showBanner("THE EMBER VAULT · +" + bonus, "余烬之门为你开启");
      schedule(function () {
        finishRun(true);
      }, 1900);
      return;
    }

    showBanner("DEPTH " + state.maze.numeral + " CLEARED · +" + bonus, "深入下一层");
    schedule(function () {
      if (state.phase !== "transition") return;
      hideBanner();
      enterFloor(state.floor + 1);
    }, 2000);
  }

  function die() {
    if (state.phase !== "playing") return;
    state.phase = "dying";
    clearHeld();
    hideToast();
    state.preview = false;
    state.shake = Math.max(state.shake, 10);
    state.flash = 1;
    audio.death();
    updateHUD(true);
    updateControls();
    announce("生命耗尽，提灯熄灭。");
    schedule(function () {
      finishRun(false);
    }, 1050);
  }

  /* ------------------------------------------------------------------ */
  /* Movement and visibility                                            */
  /* ------------------------------------------------------------------ */

  function tryMove(direction) {
    if (state.phase !== "playing" || !state.maze) return;
    const delta = DIRECTIONS[direction];
    if (!delta) return;
    const player = state.player;
    player.facing = direction;

    const nx = player.x + delta.x;
    const ny = player.y + delta.y;
    const layout = state.maze;
    const blocked =
      nx < 0 ||
      ny < 0 ||
      nx >= layout.width ||
      ny >= layout.height ||
      layout.grid[ny][nx] === 1;

    if (blocked) {
      const now = performance.now() / 1000;
      if (now - state.lastBumpAt > 0.18) {
        state.lastBumpAt = now;
        audio.bump();
        player.bump = 0.14;
        state.shake = Math.max(state.shake, 1.7);
      }
      return;
    }

    player.x = nx;
    player.y = ny;
    player.walk += 0.62;
    player.bump = 0;
    state.moves += 1;
    state.turns += 1;
    audio.step();
    spawnDust(nx, ny);

    // Walking into a monster is painful for both parties: it drains a heart
    // and is banished back to its lair, clearing the tile the player entered.
    const collided = entitiesApi
      ? entitiesApi.monsterAt(allMonsters(), nx, ny, state.elapsed)
      : null;
    if (collided) {
      banishToLair(collided);
      const meta = monsterMeta(collided);
      spawnBurst(nx, ny, meta.strikePalette, 18, 1.35);
      monsterStrike(collided, "collision");
      if (state.phase !== "playing") {
        updateHUD();
        return;
      }
    }

    revealAround();
    resolveCell(nx, ny);
    if (state.phase !== "playing") {
      updateHUD();
      return;
    }

    advanceMonsters();
    if (state.phase !== "playing") {
      updateHUD();
      return;
    }
    updateHUD();
    checkAchievements();
  }

  /**
   * Award score, effects and logs for the monsters struck by one swing.
   * `hits` comes from entities.resolveAttack() and may contain several targets
   * for the glaive (line) or maul (cleave).
   */
  function resolveBladeHits(hits) {
    const floor = state.floor;
    const kills = [];
    let cracked = 0;

    hits.forEach(function (hit) {
      const monster = hit.monster || hit.wisp;
      const kind = hit.kind || (monster && monster.kind) || "wisp";
      const meta = MONSTER_META[kind] || MONSTER_META.wisp;
      const cell = hit.target;

      if (!hit.killed) {
        // Only the armoured sentry survives a first hit.
        cracked += 1;
        state.shake = Math.max(state.shake, 4);
        audio.sentryCrack();
        spawnBurst(cell.x, cell.y, ["#e8dcc2", "#b08a5c", "#ff9b6b"], 14, 1.1);
        addLog("击裂骸骨守卫的护甲 · 它被激怒了", "teal");
        return;
      }

      let gain = 0;
      if (kind === "sentry") {
        state.sentriesSlain += 1;
        gain = SCORING.sentrySlain(floor);
      } else if (kind === "bat") {
        state.batsSlain += 1;
        gain = SCORING.batSlain(floor);
      } else {
        state.wispsSlain += 1;
        gain = SCORING.wispSlain(floor);
      }
      state.score += gain;
      state.shake = Math.max(state.shake, 5.5);
      audio.wispSlain();
      spawnBurst(cell.x, cell.y, meta.palette, 24, 1.45);
      addLog("余烬之刃" + meta.verb + meta.name + " · +" + gain + " 分", "shard");
      kills.push({ kind: kind, meta: meta, gain: gain });
    });

    if (kills.length === 1) {
      const kill = kills[0];
      showToast(kill.meta.verb + kill.meta.name + " · +" + kill.gain + " 分", 1900, "shard");
      announce("余烬之刃" + kill.meta.verb + "了一只" + kill.meta.name + "。");
    } else if (kills.length > 1) {
      const total = kills.reduce(function (sum, kill) {
        return sum + kill.gain;
      }, 0);
      showToast("横扫命中 " + kills.length + " 个目标 · +" + total + " 分", 2200, "shard");
      announce("余烬之刃同时击倒 " + kills.length + " 个目标。");
    } else if (cracked > 0) {
      showToast("击裂护甲 · 骸骨守卫被激怒了", 2100, "warning");
      announce("你击裂了骸骨守卫的护甲，它被激怒了。");
    }
  }

  function performAttack() {
    if (state.phase !== "playing" || !state.maze) return false;
    const now = performance.now() / 1000;
    if (now < state.attackReadyAt) return false;
    const player = state.player;
    const layout = state.maze;
    const facing = player.facing || "down";
    const weapon = weaponsApi
      ? weaponsApi.getWeapon(state.weapon && state.weapon.id)
      : { id: "ember", name: "余烬之刃", pattern: "single", range: 1, cooldown: 0.5, power: 1 };
    state.attackReadyAt = now + weapon.cooldown;
    state.attacks += 1;
    state.turns += 1;
    state.attackAnim = ATTACK_ANIM;
    state.attackDir = facing;
    state.attackWeapon = weapon.id;
    state.attackTarget = entitiesApi
      ? entitiesApi.attackTarget(player)
      : {
          x: player.x + (facing === "left" ? -1 : facing === "right" ? 1 : 0),
          y: player.y + (facing === "up" ? -1 : facing === "down" ? 1 : 0)
        };
    const cells = weaponsApi
      ? weaponsApi.getAttackCells(player, facing, layout.grid, weapon.id)
      : layout.grid[state.attackTarget.y] && layout.grid[state.attackTarget.y][state.attackTarget.x] === 0
        ? [state.attackTarget]
        : [];
    // The renderer lights every tile in the swing, including a wall the blade
    // bounced off, so keep the front tile as a fallback.
    state.attackCells = cells.length ? cells : [state.attackTarget];
    audio.blade(weapon.id);

    // A swing spends one charge even if it misses; a shattered blade still
    // lands its final blow.
    let shattered = null;
    if (weaponsApi) {
      const spent = weaponsApi.spendCharge(state.weapon);
      state.weapon = spent.state;
      if (spent.broke) shattered = spent.shattered;
    }

    let hit = false;
    let monsterHits = [];
    if (entitiesApi) {
      const result = entitiesApi.resolveAttack(allMonsters(), {
        grid: layout.grid,
        player: player,
        now: state.elapsed,
        cells: cells,
        power: weapon.power || 1
      });
      monsterHits = result.hits || [];
      if (monsterHits.length) {
        hit = true;
        resolveBladeHits(monsterHits);
      }
    }

    // Blades also spring traps harmlessly in every struck tile.
    let disarmed = 0;
    cells.forEach(function (cell) {
      const trap = layout.traps.find(function (item) {
        return !item.spent && item.x === cell.x && item.y === cell.y;
      });
      if (!trap) return;
      trap.spent = true;
      disarmed += 1;
      hit = true;
      state.score += SCORING.trapDisarm;
      spawnBurst(cell.x, cell.y, ["#d9b06b", "#877257", "#f0d09a"], 12, 1.0);
    });
    if (disarmed) {
      const gain = disarmed * SCORING.trapDisarm;
      addLog(
        "挥刃拆解尖刺陷阱" + (disarmed > 1 ? " ×" + disarmed : "") + " · +" + gain + " 分",
        "teal"
      );
      if (!monsterHits.length) {
        showToast(
          "拆解尖刺陷阱" + (disarmed > 1 ? " ×" + disarmed : "") + " · +" + gain + " 分",
          1800,
          "shard"
        );
        announce("你挥刃拆解了尖刺陷阱。");
      }
    }

    if (shattered) {
      const brokenName = weaponsApi ? weaponsApi.getWeapon(shattered).name : "兵刃";
      audio.weaponBreak();
      addLog(brokenName + " 碎裂 · 换回余烬之刃", "danger");
      if (!monsterHits.length && !disarmed) {
        showToast(brokenName + " 碎裂 · 换回余烬之刃", 2200, "warning");
      }
    }

    if (!hit) {
      const target = state.attackTarget;
      if (!layout.grid[target.y] || layout.grid[target.y][target.x] === 1) {
        spawnBurst(target.x, target.y, ["#a58a62", "#e0c08c"], 6, 0.55);
        state.shake = Math.max(state.shake, 1.1);
      }
      if (!state.attackTipShown) {
        state.attackTipShown = true;
        showToast("挥刃只命中面前的格子", 1700);
      }
    }

    if (ui.attackButton) {
      ui.attackButton.classList.remove("is-cooling", "is-hit");
      void ui.attackButton.offsetWidth;
      ui.attackButton.classList.add("is-cooling");
      if (hit) ui.attackButton.classList.add("is-hit");
      window.clearTimeout(state.attackCooldownTimer);
      state.attackCooldownTimer = window.setTimeout(function () {
        ui.attackButton.classList.remove("is-cooling", "is-hit");
      }, weapon.cooldown * 1000);
    }

    // Like a step, a swing gives the dungeon a turn. Missing is not free.
    advanceMonsters();
    if (state.phase !== "playing") {
      updateHUD();
      return hit;
    }
    updateHUD();
    checkAchievements();
    return hit;
  }

  function updateMonsterThreat() {
    if (!entitiesApi || !state.maze) {
      state.wispThreat = false;
      return;
    }
    const player = state.player;
    state.wispThreat = allMonsters().some(function (monster) {
      if (!entitiesApi.isActive(monster, state.elapsed)) return false;
      if (Math.abs(monster.x - player.x) + Math.abs(monster.y - player.y) > 5) return false;
      return hasLineOfSight(player.x, player.y, monster.x, monster.y);
    });
  }

  function monsterStrike(monster, cause) {
    if (state.phase !== "playing") return false;
    const now = performance.now() / 1000;
    if (now < state.wispGraceUntil) return false;
    const kind = (monster && monster.kind) || "wisp";
    const meta = MONSTER_META[kind] || MONSTER_META.wisp;
    state.wispGraceUntil = now + WISP_GRACE_SECONDS;
    state.health = Math.max(0, state.health - 1);
    state.damageTaken += 1;
    state.wispHits += 1;
    state.shake = Math.max(state.shake, 11);
    state.flash = Math.max(state.flash, 0.82);
    if (kind === "sentry") audio.sentryStrike();
    else if (kind === "bat") audio.batStrike();
    else audio.wispStrike();
    audio.wispBanish();
    spawnBurst(state.player.x, state.player.y, meta.strikePalette, 20, 1.4);
    addLog(cause === "collision" ? meta.collision : meta.strike, "danger");
    showToast(meta.toast, 2000, "warning");
    announce(meta.name + "触碰了你，剩余生命 " + state.health + " 点。");
    updateHUD();
    checkAchievements();
    if (state.health <= 0) {
      die();
    }
    return true;
  }

  function advanceMonsters() {
    if (!entitiesApi || state.phase !== "playing") return;
    const monsters = allMonsters();
    if (!monsters.length) return;
    const events = entitiesApi.stepMonsters(monsters, {
      grid: state.maze.grid,
      player: state.player,
      tick: state.turns,
      now: state.elapsed,
      safe: state.safeCells,
      invulnerable: performance.now() / 1000 < state.wispGraceUntil
    });

    events.forEach(function (event) {
      const kind = event.kind || "wisp";
      const meta = MONSTER_META[kind] || MONSTER_META.wisp;
      if (event.type === "alert") {
        if (kind === "sentry") audio.sentryAlert();
        else if (kind === "bat") audio.batAlert();
        else audio.wispAlert();
        addLog(meta.alertLog, "danger");
        if (kind === "wisp") {
          announce("游魂注意到了你。火把照亮的砖石是安全的。");
          if (!state.wispTipShown) {
            state.wispTipShown = true;
            showToast("余烬游魂察觉了你 · 火把旁的砖石是安全的", 3200, "warning");
          }
        } else if (kind === "sentry") {
          announce("骸骨守卫注意到了你，它需要两次斩击才能击倒。");
          if (!state.sentryTipShown) {
            state.sentryTipShown = true;
            showToast("骸骨守卫披着骨甲 · 需要两次斩击，重锤可一击碎甲", 3400, "warning");
          }
        } else {
          announce("余烬蝠注意到了你。");
          if (!state.batTipShown) {
            state.batTipShown = true;
            showToast("余烬蝠行动飞快 · 它只有 1 点生命", 3000, "warning");
          }
        }
      } else if (event.type === "move") {
        spawnMonsterMote(kind, event.from.x, event.from.y);
      } else if (event.type === "strike") {
        spawnBurst(event.from.x, event.from.y, meta.strikePalette, 14, 1.15);
        monsterStrike(event.wisp, "strike");
      }
    });

    if (state.phase !== "playing") return;
    updateMonsterThreat();
    if (state.wispThreat && state.elapsed - state.lastWispSound > 4.2) {
      state.lastWispSound = state.elapsed;
      audio.wispWhisper();
    }
    updateBoardStatus();
  }

  function spawnMonsterMote(kind, x, y) {
    const meta = MONSTER_META[kind] || MONSTER_META.wisp;
    const life = 0.4 + Math.random() * 0.35;
    state.particles.push({
      x: x + 0.5 + (Math.random() - 0.5) * 0.4,
      y: y + 0.5 + (Math.random() - 0.5) * 0.4,
      vx: (Math.random() - 0.5) * 0.2,
      vy: -0.15 - Math.random() * 0.2,
      gravity: kind === "sentry" ? 0.12 : -0.04,
      life: life,
      maxLife: life,
      size: 0.016 + Math.random() * 0.02,
      color: meta.moteColors[Math.random() > 0.45 ? 0 : 1]
    });
  }

  function revealAround() {
    if (!state.maze) return;
    const layout = state.maze;
    const player = state.player;
    const radius = 5.8;
    const radiusSq = radius * radius;
    const visible = [];
    const minX = Math.max(0, Math.floor(player.x - radius));
    const maxX = Math.min(layout.width - 1, Math.ceil(player.x + radius));
    const minY = Math.max(0, Math.floor(player.y - radius));
    const maxY = Math.min(layout.height - 1, Math.ceil(player.y + radius));

    for (let y = minY; y <= maxY; y += 1) {
      for (let x = minX; x <= maxX; x += 1) {
        const dx = x - player.x;
        const dy = y - player.y;
        if (dx * dx + dy * dy > radiusSq) continue;
        if (!hasLineOfSight(player.x, player.y, x, y)) continue;
        visible.push({ x: x, y: y });
      }
    }

    // Walls directly bordering visible floors are always remembered so the
    // explored map reads as architecture rather than floating tiles.
    const wallAdds = [];
    visible.forEach(function (cell) {
      for (let oy = -1; oy <= 1; oy += 1) {
        for (let ox = -1; ox <= 1; ox += 1) {
          const x = cell.x + ox;
          const y = cell.y + oy;
          if (x < 0 || y < 0 || x >= layout.width || y >= layout.height) continue;
          if (layout.grid[y][x] !== 1) continue;
          if (!state.seen[y][x]) wallAdds.push({ x: x, y: y });
        }
      }
    });

    let changed = false;
    visible.concat(wallAdds).forEach(function (cell) {
      if (state.seen[cell.y][cell.x]) return;
      state.seen[cell.y][cell.x] = true;
      changed = true;
      if (layout.grid[cell.y][cell.x] === 0) state.seenFloorCount += 1;
    });

    if (changed) {
      state.exploredPercent = Math.min(
        100,
        Math.round((state.seenFloorCount / Math.max(1, layout.floorCount)) * 100)
      );
      state.maxExplored = Math.max(state.maxExplored, state.exploredPercent);
      state.mapDirty = true;
    }
  }

  function hasLineOfSight(x0, y0, x1, y1) {
    const dx = x1 - x0;
    const dy = y1 - y0;
    if (dx === 0 && dy === 0) return true;
    const steps = Math.max(Math.abs(dx), Math.abs(dy)) * 2;
    const grid = state.maze.grid;
    for (let i = 1; i < steps; i += 1) {
      const t = i / steps;
      const x = Math.round(x0 + dx * t);
      const y = Math.round(y0 + dy * t);
      if (x === x1 && y === y1) continue;
      if (grid[y] && grid[y][x] === 1) return false;
    }
    return true;
  }

  /* ------------------------------------------------------------------ */
  /* Input                                                              */
  /* ------------------------------------------------------------------ */

  function pressDirection(token, direction) {
    if (state.phase !== "playing") return;
    state.held.set(token, direction);
    state.lastDir = direction;
    tryMove(direction);
    state.nextMoveAt = performance.now() / 1000 + 0.235;
  }

  function releaseDirection(token) {
    state.held.delete(token);
  }

  function clearHeld() {
    state.held.clear();
    state.lastDir = null;
    if (ui.mobileControls) {
      Array.prototype.forEach.call(ui.mobileControls.querySelectorAll(".dpad-button"), function (button) {
        button.classList.remove("is-pressed");
      });
    }
  }

  function activeDirection() {
    if (!state.held.size) return null;
    if (state.lastDir) {
      let found = false;
      state.held.forEach(function (dir) {
        if (dir === state.lastDir) found = true;
      });
      if (found) return state.lastDir;
    }
    let last = null;
    state.held.forEach(function (dir) {
      last = dir;
    });
    return last;
  }

  function directionFromKey(event) {
    switch (event.key) {
      case "ArrowUp":
      case "w":
      case "W":
        return "up";
      case "ArrowRight":
      case "d":
      case "D":
        return "right";
      case "ArrowDown":
      case "s":
      case "S":
        return "down";
      case "ArrowLeft":
      case "a":
      case "A":
        return "left";
      default:
        return null;
    }
  }

  function handleKeyDown(event) {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    if (trapOverlayFocus(event)) return;
    const isTyping = isInteractiveElement(event.target);
    const key = event.key;

    if ((key === "v" || key === "V") && !event.repeat && !isTyping) {
      if (
        state.phase === "menu" ||
        state.phase === "playing" ||
        state.phase === "paused" ||
        ((state.phase === "victory" || state.phase === "gameover") && state.endShown)
      ) {
        event.preventDefault();
        openRecords();
        return;
      }
    }

    if ((key === "m" || key === "M") && !isTyping) {
      event.preventDefault();
      toggleSound();
      return;
    }

    if (state.phase === "records") {
      if (isTyping) {
        if (key === "Escape") {
          event.preventDefault();
          event.target.blur();
        }
        return;
      }
      if (key === "Escape" || key === "v" || key === "V") {
        event.preventDefault();
        closeRecords();
      }
      return;
    }

    if (state.phase === "playing") {
      if ((key === "j" || key === "J" || key === " " || event.code === "Space") && !event.repeat) {
        event.preventDefault();
        audio.unlock();
        performAttack();
        return;
      }
      const direction = directionFromKey(event);
      if (direction) {
        event.preventDefault();
        if (!event.repeat) pressDirection("key:" + event.code, direction);
        return;
      }
      if (key === "Escape" || key === "p" || key === "P") {
        event.preventDefault();
        if (!event.repeat) pauseGame();
        return;
      }
      if ((key === "h" || key === "H") && !event.repeat) {
        event.preventDefault();
        openHelp();
      }
      return;
    }

    if (state.phase === "menu") {
      if (key === "Enter" && !isTyping) {
        event.preventDefault();
        startRun();
      } else if ((key === "h" || key === "H") && !event.repeat) {
        event.preventDefault();
        openHelp();
      }
      return;
    }

    if (state.phase === "paused") {
      const isEscape = key === "Escape" || key === "p" || key === "P";
      const isEnter = key === "Enter" && !isTyping;
      if (isEscape || isEnter) {
        event.preventDefault();
        if (!event.repeat) resumeGame();
      } else if ((key === "h" || key === "H") && !event.repeat) {
        event.preventDefault();
        openHelp();
      }
      return;
    }

    if (state.phase === "help") {
      if (key === "Escape" || ((key === "h" || key === "H") && !event.repeat)) {
        event.preventDefault();
        closeHelp();
      }
      return;
    }

    if (state.phase === "gameover" || state.phase === "victory") {
      if (!state.endShown) return;
      if (key === "Enter" && !isTyping) {
        event.preventDefault();
        startRun();
      } else if (key === "Escape") {
        event.preventDefault();
        goToMenu();
      }
    }
  }

  function handleKeyUp(event) {
    const direction = directionFromKey(event);
    if (!direction) return;
    releaseDirection("key:" + event.code);
  }

  function setupInput() {
    document.addEventListener("keydown", handleKeyDown);
    document.addEventListener("keyup", handleKeyUp);
    window.addEventListener("blur", clearHeld);

    document.addEventListener("visibilitychange", function () {
      if (document.hidden) {
        clearHeld();
        if (state.phase === "playing") pauseGame();
      }
    });

    if (ui.helpButton) {
      ui.helpButton.addEventListener("click", function () {
        if (state.phase === "menu" || state.phase === "playing" || state.phase === "paused") {
          openHelp();
        }
      });
    }

    if (ui.recordsButton) {
      ui.recordsButton.addEventListener("click", function () {
        if (state.phase === "menu" || state.phase === "playing" || state.phase === "paused") {
          openRecords();
        }
      });
    }

    if (ui.pauseButton) {
      ui.pauseButton.addEventListener("click", function () {
        if (state.phase === "playing") pauseGame();
        else if (state.phase === "paused") resumeGame();
      });
    }

    if (ui.soundButton) {
      ui.soundButton.addEventListener("click", toggleSound);
    }

    if (ui.attackButton) {
      ui.attackButton.addEventListener("pointerdown", function (event) {
        event.preventDefault();
        audio.unlock();
        performAttack();
      });
    }

    if (ui.mobileControls) {
      Array.prototype.forEach.call(ui.mobileControls.querySelectorAll("[data-move]"), function (button) {
        const direction = button.getAttribute("data-move");
        button.addEventListener("pointerdown", function (event) {
          event.preventDefault();
          audio.unlock();
          if (button.setPointerCapture) {
            try {
              button.setPointerCapture(event.pointerId);
            } catch (error) {
              /* Pointer capture is a progressive enhancement. */
            }
          }
          button.classList.add("is-pressed");
          pressDirection("touch", direction);
        });
        const end = function (event) {
          if (event) event.preventDefault();
          button.classList.remove("is-pressed");
          releaseDirection("touch");
        };
        button.addEventListener("pointerup", end);
        button.addEventListener("pointercancel", end);
        button.addEventListener("lostpointercapture", end);
        button.addEventListener("contextmenu", function (event) {
          event.preventDefault();
        });
      });
    }

    // Swipe on the board for one-step movement. The D-pad and keyboard remain
    // available; this simply lowers the barrier on small screens.
    let swipe = null;
    board.addEventListener("pointerdown", function (event) {
      if (event.pointerType === "mouse") return;
      if (state.phase !== "playing") return;
      swipe = { x: event.clientX, y: event.clientY, id: event.pointerId };
      if (board.setPointerCapture) {
        try {
          board.setPointerCapture(event.pointerId);
        } catch (error) {
          /* Ignore unsupported pointer capture. */
        }
      }
    });
    board.addEventListener("pointerup", function (event) {
      if (!swipe || swipe.id !== event.pointerId) {
        swipe = null;
        return;
      }
      const dx = event.clientX - swipe.x;
      const dy = event.clientY - swipe.y;
      swipe = null;
      if (Math.max(Math.abs(dx), Math.abs(dy)) < 18) return;
      audio.unlock();
      tryMove(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : dy > 0 ? "down" : "up");
    });
    board.addEventListener("pointercancel", function () {
      swipe = null;
    });

    // Clicking the canvas is enough to make audio available in browsers that
    // defer AudioContext creation until a gesture.
    board.addEventListener("pointerdown", function () {
      audio.unlock();
    });
  }

  /* ------------------------------------------------------------------ */
  /* Overlay screens                                                    */
  /* ------------------------------------------------------------------ */

  function showOverlay(html) {
    ui.overlayContent.innerHTML = html;
    ui.overlayRoot.hidden = false;
    ui.overlayRoot.scrollTop = 0;
    if (ui.app) ui.app.inert = true;
    if (ui.mobileControls) ui.mobileControls.inert = true;
  }

  function hideOverlay() {
    ui.overlayRoot.hidden = true;
    ui.overlayContent.innerHTML = "";
    if (ui.app) ui.app.inert = false;
    if (ui.mobileControls) ui.mobileControls.inert = false;
  }

  function startOverlayMarkup() {
    return (
      '<div class="start-screen" role="dialog" aria-modal="true" aria-labelledby="start-title">' +
      '<div class="start-embers" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>' +
      '<div class="title-ornament" aria-hidden="true"><span></span><i></i><span></span></div>' +
      '<p class="start-kicker">THE EMBER VAULTS <span aria-hidden="true">·</span> 余烬地窟</p>' +
      '<h2 class="game-title" id="start-title"><span>DUNGEON</span><span class="title-gold">EXPLORER</span></h2>' +
      '<div class="title-rule" aria-hidden="true"><span></span><i></i><span></span></div>' +
      '<p class="start-lede">提灯深入被遗忘的地窟。寻回散落的三枚余烬碎片，拾取遗落的兵刃，<br class="wide-break">熄灭游魂、击碎骨卫、驱散余烬蝠，开启传送门——在黑暗吞没你之前活着离开。</p>' +
      '<div class="start-actions">' +
      '<button class="btn btn-primary" type="button" data-action="start">开始远征 ' + iconMarkup("arrow") + "</button>" +
      '<button class="btn btn-ghost" type="button" data-action="help">玩法说明</button>' +
      '<button class="btn btn-ghost" type="button" data-action="records">' + iconMarkup("trophy") + "远征档案</button>" +
      "</div>" +
      '<div class="start-meta" aria-label="游戏目标">' +
      "<span><b>03</b> 层地窟</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
      "<span><b>03</b> 枚碎片</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
      "<span><b>03</b> 颗生命</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
      "<span><b>04</b> 种武器</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
      "<span><b>J</b> 挥刃</span>" +
      "</div>" +
      '<p class="start-hint"><span class="hint-key">ENTER</span> 开始 <span class="hint-sep"></span> WASD / 方向键 移动 <span class="hint-sep"></span> J / 空格 挥刃 <span class="hint-sep"></span> V 远征档案</p>' +
      "</div>"
    );
  }

  function showStartOverlay() {
    showOverlay(startOverlayMarkup());
    state.preview = true;
    updateBoardStatus();
  }

  function openHelp() {
    if (state.phase === "help") return;
    if (state.phase !== "menu" && state.phase !== "playing" && state.phase !== "paused") return;
    audio.unlock();
    audio.click();
    state.helpReturn = state.phase;
    state.phase = "help";
    clearHeld();
    updateHUD(true);
    updateControls();
    showHelpOverlay();
  }

  function showHelpOverlay() {
    const returnLabel = state.helpReturn === "menu" ? "返回标题" : "返回远征";
    showOverlay(
      '<div class="modal-shell help-modal" role="dialog" aria-modal="true" aria-labelledby="help-title">' +
        '<div class="modal-header">' +
        '<p class="modal-kicker">FIELD NOTES // 生存手册</p>' +
        '<h2 id="help-title">在地窟中活下去</h2>' +
        '<p class="modal-subtitle">地窟每次都会重新排列。提灯只能照亮身边，但走过的路会被地图记住。</p>' +
        '<button class="modal-close" type="button" data-action="close-help" aria-label="关闭玩法说明">' + iconMarkup("close") + "</button>" +
        "</div>" +
        '<div class="help-grid">' +
        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("shard") + "</span>" +
        "<h3>寻回三枚碎片</h3><p>每层散落着 <b>3 枚余烬碎片</b>，找到它们才能解除传送门的封印。</p></article>" +
        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("heart") + "</span>" +
        "<h3>避开危险</h3><p>尖刺会夺走 <b>1 颗生命</b>。红色药剂能恢复生命，满血时则化为分数。</p></article>" +
        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("compass") + "</span>" +
        "<h3>寻找传送门</h3><p>碎片共鸣后，地图上的青色标记会亮起。踏入传送门，深入下一层。</p></article>" +
        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("ghost") + "</span>" +
        "<h3>警惕余烬游魂</h3><p>游魂在暗处巡游，触碰到你会夺走 <b>1 点生命</b>。它们畏惧火光，不敢踏入与火把<b>四向相邻的砖石</b>。被击中后会退回巢穴沉睡片刻。</p></article>" +
        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("blade") + "</span>" +
        "<h3>挥动余烬之刃</h3><p>按 <b>J</b> 或 <b>空格</b> 挥刃，熄灭面前一格的游魂，也能无伤拆解尖刺陷阱。挥刃会消耗一个回合。</p></article>" +
        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("dagger") + "</span>" +
        "<h3>拾取地窟武器</h3><p>地窟深处散落着<b>双子短匕</b>（极快）、<b>余烬长戟</b>（直线贯穿两格）与<b>碎骨重锤</b>（横扫扇面、一击碎甲）。走过即可替换当前武器，每把武器有独立耐久，耗尽后换回余烬之刃。</p></article>" +
        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("shield") + "</span>" +
        "<h3>骸骨守卫</h3><p>缓慢但披着骨甲，需要<b>两次斩击</b>才能击碎；被击裂后会暴怒加速。碎骨重锤可一击碎甲，长戟能隔着同伴贯穿它。</p></article>" +
        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("bat") + "</span>" +
        "<h3>余烬蝠</h3><p>行动飞快、喜欢沿直线俯冲，但只有 <b>1 点生命</b>。被它触碰会失去 1 颗生命，它随后飞回巢穴短暂停歇。火把庇护所对所有怪物都有效。</p></article>" +
        "</div>" +
        '<div class="controls-block"><h3>操作方式</h3><div class="control-table">' +
        '<div class="control-line"><span>移动</span><span><i class="keycap">W</i><i class="keycap">A</i><i class="keycap">S</i><i class="keycap">D</i><i class="keycap wide">↑↓←→</i></span></div>' +
        '<div class="control-line"><span>挥刃</span><span><i class="keycap">J</i><i class="keycap wide">SPACE</i></span></div>' +
        '<div class="control-line"><span>暂停 / 继续</span><span><i class="keycap wide">ESC</i><i class="keycap">P</i></span></div>' +
        '<div class="control-line"><span>开始 / 继续</span><span><i class="keycap wide">ENTER</i></span></div>' +
        '<div class="control-line"><span>音效开关</span><span><i class="keycap">M</i></span></div>' +
        '<div class="control-line"><span>远征档案</span><span><i class="keycap">V</i></span></div>' +
        '<div class="control-line"><span>触屏</span><span>滑动画面或使用方向键，中央按钮挥刃</span></div>' +
        '<div class="control-line"><span>连续移动</span><span>长按方向键</span></div>' +
        "</div></div>" +
        '<p class="control-note">提示：已探索的区域会从黑暗中浮现。金币增加分数，武器有独立的攻击范围、冷却与耐久；挥空同样会让地窟前进一个回合。成就与远征记录保存在远征档案中。</p>' +
        '<div class="modal-actions"><button class="btn btn-primary" type="button" data-action="close-help">' + returnLabel + " " + iconMarkup("arrow") + "</button></div>" +
        "</div>"
    );
  }

  function closeHelp() {
    const returnPhase = state.helpReturn || "menu";
    audio.click();
    if (returnPhase === "playing") {
      state.phase = "playing";
      hideOverlay();
      updateHUD(true);
      updateControls();
      state.nextMoveAt = performance.now() / 1000;
      announce("返回远征。");
    } else if (returnPhase === "paused") {
      state.phase = "paused";
      showPauseOverlay();
      updateHUD(true);
      updateControls();
    } else {
      state.phase = "menu";
      showStartOverlay();
      updateHUD(true);
      updateControls();
    }
  }

  function formatRecordDate(stamp) {
    const date = new Date(stamp);
    if (Number.isNaN(date.getTime())) return "";
    return (
      date.getFullYear() +
      "." +
      String(date.getMonth() + 1).padStart(2, "0") +
      "." +
      String(date.getDate()).padStart(2, "0")
    );
  }

  function showRecordsOverlay() {
    const achievements = progressApi ? progressApi.ACHIEVEMENTS : [];
    const unlockedCount = achievements.filter(function (achievement) {
      return Boolean(records.achievements[achievement.id]);
    }).length;
    const deepest = records.bestDepth > 0 ? ["I", "II", "III"][Math.min(2, records.bestDepth - 1)] : "—";
    const achievementCards = achievements
      .map(function (achievement) {
        const stamp = records.achievements[achievement.id];
        const unlocked = Boolean(stamp);
        return (
          '<article class="achievement-card' +
          (unlocked ? " is-unlocked" : " is-locked") +
          '">' +
          '<span class="achievement-icon">' +
          iconMarkup(achievement.icon) +
          "</span>" +
          "<div class=\"achievement-copy\">" +
          "<h3>" +
          achievement.name +
          "</h3>" +
          "<p>" +
          achievement.description +
          "</p>" +
          '<span class="achievement-state">' +
          (unlocked ? "已解锁 · " + formatRecordDate(stamp) : "尚未达成") +
          "</span>" +
          "</div></article>"
        );
      })
      .join("");

    showOverlay(
      '<div class="modal-shell records-modal" role="dialog" aria-modal="true" aria-labelledby="records-title">' +
        '<div class="modal-header">' +
        '<p class="modal-kicker">HALL OF RECORDS // 远征档案</p>' +
        '<h2 id="records-title">地窟记得每一次远征</h2>' +
        '<p class="modal-subtitle">本机档案与地窟服务器同步。火光会熄灭，但名字会留下。</p>' +
        '<button class="modal-close" type="button" data-action="close-records" aria-label="关闭远征档案">' +
        iconMarkup("close") +
        "</button>" +
        "</div>" +
        '<div class="records-stats">' +
        '<div class="record-stat"><span>最佳分数</span><strong>' +
        (records.bestScore > 0 ? formatScore(records.bestScore) : "—") +
        "</strong></div>" +
        '<div class="record-stat"><span>最快通关</span><strong>' +
        (records.bestTime > 0 ? formatTime(records.bestTime) : "—") +
        "</strong></div>" +
        '<div class="record-stat"><span>通关次数</span><strong>' +
        records.victories +
        "</strong></div>" +
        '<div class="record-stat"><span>远征次数</span><strong>' +
        records.runs +
        "</strong></div>" +
        "</div>" +
        '<p class="records-cumulative">累计拾得 <b>' +
        records.totalShards +
        "</b> 枚碎片 · <b>" +
        records.totalGold +
        "</b> 枚金币 · 熄灭 <b>" +
        (records.totalWispsSlain || 0) +
        "</b> 只游魂 · 击败 <b>" +
        (records.totalMonstersSlain || records.totalWispsSlain || 0) +
        "</b> 只怪物 · 最深抵达 <b>第 " +
        deepest +
        " 层</b></p>" +
        '<section class="archive-panel" aria-labelledby="archive-title">' +
        '<div class="archive-panel-head" id="archive-title"><span>' +
        iconMarkup("archive") +
        " 地窟档案 · ARCHIVE</span><span class=\"archive-chip is-pending\" id=\"archiveStatusChip\">读取中</span></div>" +
        '<p class="archive-note" id="archiveNote">正在读取地窟档案…</p>' +
        '<form class="profile-form" data-form="profile">' +
        '<div class="profile-field"><label for="playerName">提灯者署名</label>' +
        '<input id="playerName" name="playerName" type="text" maxlength="18" autocomplete="nickname" spellcheck="false" value="' +
        escapeHtml(playerProfile.name) +
        '"></div>' +
        '<button class="btn btn-ghost btn-compact" type="submit">保存署名</button>' +
        "</form>" +
        '<p class="archive-identity">档案编号 <b id="archiveIdentity">' +
        escapeHtml(playerProfile.id) +
        '</b><span class="archive-short-hint">同机保存 · 凭本地令牌同步</span></p>' +
        '<div class="archive-summary"><span id="archiveStats">—</span><span id="archiveRank">—</span></div>' +
        '<div class="leaderboard-grid">' +
        '<div class="leaderboard-panel"><div class="leaderboard-head"><span>最佳分数 · SCORE</span>' +
        '<span id="scoreRank" class="leaderboard-myrank"></span></div>' +
        '<ol class="leaderboard-list" data-board="score"><li class="leaderboard-empty">正在读取…</li></ol></div>' +
        '<div class="leaderboard-panel"><div class="leaderboard-head"><span>最快通关 · TIME</span>' +
        '<span id="timeRank" class="leaderboard-myrank"></span></div>' +
        '<ol class="leaderboard-list" data-board="time"><li class="leaderboard-empty">正在读取…</li></ol></div>' +
        "</div>" +
        '<div class="recent-runs-panel"><div class="leaderboard-head"><span>最近远征 · RECENT RUNS</span><span>最多 8 条</span></div>' +
        '<ol class="recent-runs" id="recentRuns"><li class="leaderboard-empty">正在读取…</li></ol></div>' +
        '<div class="archive-actions"><button class="btn btn-ghost btn-compact" type="button" data-action="refresh-archive">刷新档案</button></div>' +
        "</section>" +
        '<div class="records-achievements-head"><span>成就 · ACHIEVEMENTS</span><span class="records-achievement-count">' +
        unlockedCount +
        " / " +
        achievements.length +
        "</span></div>" +
        '<div class="achievement-grid">' +
        achievementCards +
        "</div>" +
        '<div class="modal-actions"><button class="btn btn-primary" type="button" data-action="close-records">返回' +
        iconMarkup("arrow") +
        "</button></div>" +
        "</div>"
    );
    window.setTimeout(function () {
      const focusTarget = ui.overlayContent.querySelector('[data-action="close-records"]');
      if (focusTarget) focusTarget.focus({ preventScroll: true });
    }, 60);
  }

  function openRecords() {
    if (state.phase === "records" || state.phase === "help") return;
    if (
      state.phase !== "menu" &&
      state.phase !== "playing" &&
      state.phase !== "paused" &&
      state.phase !== "victory" &&
      state.phase !== "gameover"
    ) {
      return;
    }
    if (!progressApi) return;
    audio.unlock();
    audio.click();
    state.recordsReturn = state.phase;
    state.phase = "records";
    clearHeld();
    updateHUD(true);
    updateControls();
    showRecordsOverlay();
    ensureProfile(false)
      .catch(noop)
      .then(function () {
        refreshArchivePanels();
      });
    announce("远征档案。已解锁 " + progressApi.unlockedCount(records) + " / " + progressApi.ACHIEVEMENTS.length + " 项成就。");
  }

  function closeRecords() {
    const returnPhase = state.recordsReturn || "menu";
    audio.click();
    if (returnPhase === "paused") {
      state.phase = "paused";
      showPauseOverlay();
      updateHUD(true);
      updateControls();
    } else if (returnPhase === "playing") {
      state.phase = "playing";
      hideOverlay();
      updateHUD(true);
      updateControls();
      state.nextMoveAt = performance.now() / 1000;
      announce("返回远征。");
    } else if (returnPhase === "victory" || returnPhase === "gameover") {
      state.phase = returnPhase;
      showEndOverlay(state.endWon);
      updateHUD(true);
      updateControls();
    } else {
      state.phase = "menu";
      showStartOverlay();
      updateHUD(true);
      updateControls();
    }
    window.setTimeout(function () {
      if (returnPhase === "victory" || returnPhase === "gameover") {
        const primary = ui.overlayContent.querySelector('[data-action="restart"]');
        if (primary) primary.focus({ preventScroll: true });
      } else if (ui.recordsButton) {
        ui.recordsButton.focus({ preventScroll: true });
      }
    }, 40);
  }

  function pauseGame() {
    if (state.phase !== "playing") return;
    state.phase = "paused";
    clearHeld();
    audio.click();
    updateHUD(true);
    updateControls();
    showPauseOverlay();
    announce("远征已暂停。");
  }

  function resumeGame() {
    if (state.phase !== "paused") return;
    state.phase = "playing";
    hideOverlay();
    updateHUD(true);
    updateControls();
    state.nextMoveAt = performance.now() / 1000;
    announce("继续远征。");
  }

  function showPauseOverlay() {
    showOverlay(
      '<div class="modal-shell pause-modal" role="dialog" aria-modal="true" aria-labelledby="pause-title">' +
        '<div class="pause-emblem" aria-hidden="true">' + iconMarkup("pause") + "</div>" +
        '<div class="modal-header">' +
        '<p class="modal-kicker">THE EXPEDITION WAITS</p>' +
        '<h2 id="pause-title">远征暂停</h2>' +
        '<p class="modal-subtitle">火光暂敛。地窟会耐心地等待你。</p>' +
        '<button class="modal-close" type="button" data-action="resume" aria-label="继续远征">' + iconMarkup("close") + "</button>" +
        "</div>" +
        '<div class="pause-stats">' +
        '<div class="pause-stat"><span>深度</span><strong>第 ' + state.maze.numeral + " 层</strong></div>" +
        '<div class="pause-stat"><span>得分</span><strong>' + formatScore(state.score) + "</strong></div>" +
        '<div class="pause-stat"><span>用时</span><strong>' + formatTime(state.elapsed) + "</strong></div>" +
        "</div>" +
        '<div class="pause-actions">' +
        '<button class="btn btn-primary" type="button" data-action="resume">' + iconMarkup("play") + "继续远征</button>" +
        '<button class="btn btn-ghost" type="button" data-action="help">' + iconMarkup("help") + "玩法说明</button>" +
        '<button class="btn btn-ghost" type="button" data-action="records">' + iconMarkup("trophy") + "远征档案</button>" +
        '<button class="btn btn-ghost" type="button" data-action="restart">' + iconMarkup("restart") + "重新开始</button>" +
        '<button class="btn btn-ghost" type="button" data-action="menu">返回标题</button>' +
        "</div>" +
        "</div>"
    );
  }

  function showEndOverlay(won) {
    const totalPossible = 3 * TOTAL_FLOORS;
    const newBestMark = state.newBest ? " · NEW BEST" : state.newBestTime ? " · FASTEST CLEAR" : "";
    const subtitle = won
      ? "三枚碎片重归余烬王座，古老的大门为你敞开。地窟记住了你的名字。"
      : "提灯在黑暗中熄灭。地窟又一次归于沉寂——但传说不会止步于此。";
    const kicker = won ? "THE VAULTS REMEMBER YOUR NAME" : "THE DARK CLAIMS ANOTHER";
    const title = won ? "远征完成" : "光芒熄灭";
    const emblem = won ? "trophy" : "skull";
    const unlockMarkup = state.runUnlocks.length
      ? '<div class="end-unlocks"><span class="end-unlocks-label">本次解锁 · ACHIEVEMENTS</span><div class="end-unlock-list">' +
        state.runUnlocks
          .map(function (achievement) {
            return (
              '<span class="end-unlock">' +
              iconMarkup(achievement.icon) +
              achievement.name +
              "</span>"
            );
          })
          .join("") +
        "</div></div>"
      : "";
    const syncText =
      state.endSyncText || (apiClient ? "正在连接地窟档案…" : "本机档案已保存");
    const syncTone = state.endSyncTone || (apiClient ? "pending" : "offline");

    showOverlay(
      '<div class="modal-shell end-screen ' + (won ? "is-victory" : "is-defeat") + '" role="dialog" aria-modal="true" aria-labelledby="end-title">' +
        '<div class="end-emblem" aria-hidden="true">' + iconMarkup(emblem) + "</div>" +
        '<p class="modal-kicker">' + kicker + "</p>" +
        '<h2 id="end-title">' + title + "</h2>" +
        '<p class="end-subtitle">' + subtitle + "</p>" +
        '<div class="end-score"><span class="end-score-label">FINAL SCORE' + newBestMark + "</span>" +
        '<strong class="end-score-value">' + formatScore(state.score) + "</strong></div>" +
        '<div class="end-stats">' +
        '<div class="end-stat"><span>最深抵达</span><strong>第 ' + state.maze.numeral + " 层</strong></div>" +
        '<div class="end-stat"><span>余烬碎片</span><strong>' + state.totalShards + " / " + totalPossible + "</strong></div>" +
        '<div class="end-stat"><span>怪物侵扰</span><strong>' + state.wispHits + " 次</strong></div>" +
        '<div class="end-stat"><span>远征用时</span><strong>' + formatTime(state.elapsed) + "</strong></div>" +
        "</div>" +
        '<p class="end-runline">拾得金币 <b>' + state.goldCollected + "</b> · 触发尖刺 <b>" + state.trapsTriggered +
        "</b> · 击败游魂 <b>" + state.wispsSlain + "</b> · 击碎骨卫 <b>" + state.sentriesSlain +
        "</b> · 击落余烬蝠 <b>" + state.batsSlain + "</b> · 拾取武器 <b>" + state.weaponsPicked +
        "</b> · 挥刃 <b>" + state.attacks + "</b> 次 · 移动 <b>" + state.moves + "</b> 步</p>" +
        '<p class="end-sync is-' + syncTone + '" id="endSync">' + escapeHtml(syncText) + "</p>" +
        unlockMarkup +
        '<div class="end-actions">' +
        '<button class="btn btn-primary" type="button" data-action="restart">再次远征 ' + iconMarkup("arrow") + "</button>" +
        '<button class="btn btn-ghost" type="button" data-action="records">远征档案</button>' +
        '<button class="btn btn-ghost" type="button" data-action="menu">返回标题</button>' +
        "</div>" +
        "</div>"
    );
    window.setTimeout(function () {
      const primary = ui.overlayContent.querySelector('[data-action="restart"]');
      if (primary) primary.focus({ preventScroll: true });
    }, 80);
  }

  function performAction(action) {
    switch (action) {
      case "start":
      case "restart":
        startRun();
        break;
      case "help":
        openHelp();
        break;
      case "close-help":
        closeHelp();
        break;
      case "records":
        openRecords();
        break;
      case "refresh-archive":
        audio.click();
        refreshArchivePanels();
        break;
      case "close-records":
        closeRecords();
        break;
      case "resume":
        resumeGame();
        break;
      case "menu":
        goToMenu();
        break;
      default:
        break;
    }
  }

  function setupOverlay() {
    ui.overlayRoot.addEventListener("click", function (event) {
      const trigger = event.target.closest("[data-action]");
      if (!trigger) return;
      const action = trigger.getAttribute("data-action");
      if (action === "veil") return;
      event.preventDefault();
      performAction(action);
    });
    ui.overlayRoot.addEventListener("submit", function (event) {
      const form = event.target.closest("[data-form]");
      if (!form) return;
      event.preventDefault();
      audio.click();
      if (form.getAttribute("data-form") === "profile") saveProfileName();
    });
  }

  /* ------------------------------------------------------------------ */
  /* HUD                                                                */
  /* ------------------------------------------------------------------ */

  function buildVitals() {
    if (ui.hearts && !ui.hearts.children.length) {
      for (let i = 0; i < MAX_HEALTH; i += 1) {
        const heart = makeSvgIcon("heart", "heart");
        heart.setAttribute("aria-hidden", "true");
        ui.hearts.appendChild(heart);
      }
    }
    if (ui.shardPips && !ui.shardPips.children.length) {
      for (let i = 0; i < 3; i += 1) {
        const pip = document.createElement("span");
        pip.className = "shard-pip";
        pip.appendChild(makeSvgIcon("shard", "icon"));
        ui.shardPips.appendChild(pip);
      }
    }
  }

  function updateBoardStatus() {
    if (!ui.boardState || !ui.boardStateText) return;
    let text = "等待启程";
    let mode = "is-idle";
    if (state.phase === "playing") {
      if (state.wispThreat) {
        text = "怪物逼近";
        mode = "is-danger";
      } else {
        text = "探险中";
        mode = "";
      }
    } else if (state.phase === "paused" || state.phase === "help" || state.phase === "records") {
      text = "已暂停";
      mode = "is-paused";
    } else if (state.phase === "transition") {
      text = "传送门开启";
      mode = "is-paused";
    } else if (state.phase === "dying" || state.phase === "gameover") {
      text = "光芒熄灭";
      mode = "is-over";
    } else if (state.phase === "victory") {
      text = "远征完成";
      mode = "is-paused";
    }
    ui.boardStateText.textContent = text;
    ui.boardState.classList.remove("is-idle", "is-paused", "is-over", "is-danger");
    if (mode) ui.boardState.classList.add(mode);
  }

  function updateHUD(force) {
    if (!state.maze) return;
    const layout = state.maze;
    const allShards = state.shards >= layout.shards.length;

    if (ui.boardDepth) ui.boardDepth.textContent = layout.numeral;
    if (ui.boardFloor) ui.boardFloor.textContent = layout.name;
    if (ui.depthNumeral) ui.depthNumeral.textContent = layout.numeral;
    if (ui.depthName) ui.depthName.textContent = layout.name;
    if (ui.runCode) ui.runCode.textContent = state.runCode;
    if (ui.scoreValue) ui.scoreValue.textContent = formatScore(state.score);
    if (ui.timeValue) ui.timeValue.textContent = formatTime(state.elapsed);
    if (ui.compactHealth) ui.compactHealth.textContent = state.health;
    if (ui.compactShards) ui.compactShards.textContent = state.shards;
    if (ui.compactScore) ui.compactScore.textContent = formatScore(state.score);
    const totalSlain = state.wispsSlain + state.sentriesSlain + state.batsSlain;
    if (ui.slainValue) ui.slainValue.textContent = totalSlain;
    if (ui.footerSeed) ui.footerSeed.textContent = seedLabel(state.runSeed);

    const weapon = weaponsApi
      ? weaponsApi.getWeapon(state.weapon && state.weapon.id)
      : { id: "ember", name: "余烬之刃", nameEn: "EMBER BLADE", shortName: "余烬刃", icon: "blade", accent: "#f2b55c" };
    if (ui.weaponName) ui.weaponName.textContent = weapon.name;
    if (ui.weaponCharges) {
      ui.weaponCharges.textContent = weaponsApi ? weaponsApi.chargesText(state.weapon) : "无限耐久";
    }
    if (ui.weaponTag) ui.weaponTag.textContent = weapon.nameEn || "";
    if (ui.compactWeapon) {
      const shortName = weapon.shortName || weapon.name;
      ui.compactWeapon.textContent =
        state.weapon.charges === null || state.weapon.charges === undefined
          ? shortName
          : shortName + " " + state.weapon.charges;
    }
    if (ui.weaponCard) {
      ui.weaponCard.style.setProperty("--weapon-accent", weapon.accent || "#f2b55c");
      ui.weaponCard.classList.toggle("is-upgraded", state.weapon.id !== "ember");
    }
    if (ui.weaponIconUse) setIconUse(ui.weaponIconUse, weapon.icon || "blade");

    if (ui.hearts) {
      const hearts = ui.hearts.children;
      for (let i = 0; i < hearts.length; i += 1) {
        hearts[i].classList.toggle("is-empty", i >= state.health);
      }
      ui.hearts.setAttribute("aria-label", "生命值 " + state.health + " / " + MAX_HEALTH);
    }

    if (ui.shardPips) {
      const pips = ui.shardPips.children;
      for (let i = 0; i < pips.length; i += 1) {
        pips[i].classList.toggle("is-filled", i < state.shards);
      }
      ui.shardPips.setAttribute("aria-label", "已收集 " + state.shards + " / 3 枚碎片");
    }

    const shardTotal = layout.shards.length || 3;
    if (ui.objectiveCount) ui.objectiveCount.textContent = allShards ? "出口已开启" : state.shards + " / " + shardTotal;
    if (ui.objectiveTitle) {
      ui.objectiveTitle.textContent = allShards ? "前往传送门" : "寻回三枚余烬碎片";
    }
    if (ui.objectiveDesc) {
      ui.objectiveDesc.textContent = allShards
        ? "碎片已共鸣。地图上的青色标记就是出口。"
        : "提灯照亮前路，碎片就藏在迷宫深处。";
    }
    if (ui.objectiveBar) {
      ui.objectiveBar.style.width = allShards ? "100%" : (state.shards / shardTotal) * 100 + "%";
      ui.objectiveBar.classList.toggle("is-complete", allShards);
    }
    if (ui.inlineObjective) {
      ui.inlineObjective.textContent = allShards ? "前往已开启的传送门" : "寻回三枚余烬碎片";
    }
    if (ui.inlineProgress) {
      ui.inlineProgress.textContent = allShards ? "传送门开启" : state.shards + " / " + shardTotal;
      ui.inlineProgress.classList.toggle("is-complete", allShards);
    }
    if (ui.exploredValue) ui.exploredValue.textContent = state.exploredPercent;

    updateBoardStatus();
    if (force) updateTimeHud();
  }

  function updateTimeHud() {
    if (ui.timeValue) ui.timeValue.textContent = formatTime(state.elapsed);
  }

  function updateControls() {
    if (ui.pauseButton) {
      ui.pauseButton.disabled = state.phase !== "playing";
      ui.pauseButton.setAttribute("aria-label", state.phase === "paused" ? "继续游戏" : "暂停游戏");
    }
  }

  function renderLog() {
    if (!ui.eventLog) return;
    ui.eventLog.innerHTML = state.log
      .map(function (entry) {
        return (
          '<li class="log-entry' +
          (entry.tone ? " is-" + entry.tone : "") +
          '"><span class="log-mark" aria-hidden="true"></span>' +
          '<span class="log-text">' +
          entry.text +
          '</span><span class="log-time">' +
          entry.time +
          "</span></li>"
        );
      })
      .join("");
  }

  function addLog(text, tone) {
    state.log.unshift({
      text: text,
      tone: tone || "",
      time: state.phase === "menu" ? "--:--" : formatTime(state.elapsed)
    });
    state.log = state.log.slice(0, 4);
    renderLog();
  }

  function hideToast() {
    if (!ui.toast) return;
    window.clearTimeout(state.toastTimer);
    state.toastTimer = 0;
    ui.toast.classList.remove("is-visible");
  }

  function showToast(message, duration, tone) {
    if (!ui.toast) return;
    window.clearTimeout(state.toastTimer);
    ui.toast.textContent = message;
    ui.toast.classList.remove("is-visible", "is-warning", "is-shard", "is-achievement");
    if (tone === "warning") ui.toast.classList.add("is-warning");
    if (tone === "shard") ui.toast.classList.add("is-shard");
    if (tone === "achievement") ui.toast.classList.add("is-achievement");
    // Force a reflow so repeated messages re-run the transition.
    void ui.toast.offsetWidth;
    ui.toast.classList.add("is-visible");
    state.toastTimer = window.setTimeout(function () {
      ui.toast.classList.remove("is-visible");
    }, duration || 2200);
  }

  function showBanner(kicker, title) {
    if (!ui.levelBanner) return;
    const kickerEl = ui.levelBanner.querySelector(".banner-kicker");
    if (kickerEl) kickerEl.textContent = kicker;
    if (ui.levelBannerTitle) ui.levelBannerTitle.textContent = title;
    window.clearTimeout(state.bannerTimer);
    ui.levelBanner.classList.add("is-visible");
  }

  function hideBanner() {
    if (!ui.levelBanner) return;
    window.clearTimeout(state.bannerTimer);
    ui.levelBanner.classList.remove("is-visible");
  }

  /* ------------------------------------------------------------------ */
  /* Timers & particles                                                 */
  /* ------------------------------------------------------------------ */

  function schedule(fn, delay) {
    const id = window.setTimeout(function () {
      state.timers = state.timers.filter(function (timer) {
        return timer !== id;
      });
      fn();
    }, delay);
    state.timers.push(id);
    return id;
  }

  function clearTimers() {
    state.timers.forEach(function (timer) {
      window.clearTimeout(timer);
    });
    state.timers = [];
    window.clearTimeout(state.toastTimer);
    state.toastTimer = 0;
    if (ui.toast) ui.toast.classList.remove("is-visible");
  }

  function spawnBurst(x, y, palette, count, power) {
    const amount = Math.min(count || 12, 36);
    for (let i = 0; i < amount; i += 1) {
      const angle = Math.random() * Math.PI * 2;
      const speed = (0.35 + Math.random() * 0.9) * (power || 1);
      const life = 0.45 + Math.random() * 0.55;
      state.particles.push({
        x: x + 0.5,
        y: y + 0.5,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed - 0.25,
        gravity: 0.9,
        life: life,
        maxLife: life,
        size: 0.025 + Math.random() * 0.045,
        color: palette[Math.floor(Math.random() * palette.length)]
      });
    }
    if (state.particles.length > 240) {
      state.particles.splice(0, state.particles.length - 240);
    }
  }

  function spawnDust(x, y) {
    for (let i = 0; i < 2; i += 1) {
      const life = 0.3 + Math.random() * 0.25;
      state.particles.push({
        x: x + 0.5 + (Math.random() - 0.5) * 0.3,
        y: y + 0.72,
        vx: (Math.random() - 0.5) * 0.28,
        vy: -0.16 - Math.random() * 0.2,
        gravity: 0.25,
        life: life,
        maxLife: life,
        size: 0.018 + Math.random() * 0.018,
        color: "#9f8c6d",
        dust: true
      });
    }
  }

  function updateParticles(dt) {
    for (let i = state.particles.length - 1; i >= 0; i -= 1) {
      const p = state.particles[i];
      p.life -= dt;
      if (p.life <= 0) {
        state.particles.splice(i, 1);
        continue;
      }
      p.vy += p.gravity * dt;
      p.vx *= Math.exp(-1.2 * dt);
      p.x += p.vx * dt;
      p.y += p.vy * dt;
    }
  }

  function emitPortalParticles(dt) {
    if (!state.exitOpen || !state.maze) return;
    const exit = state.maze.exit;
    if (!state.seen[exit.y] || !state.seen[exit.y][exit.x]) return;
    state.portalEmit -= dt;
    if (state.portalEmit > 0) return;
    state.portalEmit = 0.18;
    const angle = Math.random() * Math.PI * 2;
    const radius = 0.22 + Math.random() * 0.17;
    const life = 0.8 + Math.random() * 0.5;
    state.particles.push({
      x: exit.x + 0.5 + Math.cos(angle) * radius,
      y: exit.y + 0.5 + Math.sin(angle) * radius,
      vx: Math.cos(angle) * 0.12,
      vy: -0.28 - Math.random() * 0.25,
      gravity: -0.03,
      life: life,
      maxLife: life,
      size: 0.018 + Math.random() * 0.022,
      color: Math.random() > 0.5 ? "#7ee6cc" : "#f1c77e"
    });
  }

  function buildDust() {
    state.dust = [];
    const count = REDUCED_MOTION ? 10 : 32;
    for (let i = 0; i < count; i += 1) {
      state.dust.push({
        x: hash2(i, 7, state.runSeed + 11),
        y: hash2(i, 13, state.runSeed + 23),
        speed: 0.003 + hash2(i, 5, state.runSeed + 31) * 0.006,
        drift: 0.004 + hash2(i, 9, state.runSeed + 43) * 0.012,
        phase: hash2(i, 3, state.runSeed + 59) * Math.PI * 2,
        alpha: 0.1 + hash2(i, 2, state.runSeed + 67) * 0.28,
        size: 0.5 + hash2(i, 8, state.runSeed + 73) * 1.3
      });
    }
  }

  /* ------------------------------------------------------------------ */
  /* Canvas sizing and layout                                           */
  /* ------------------------------------------------------------------ */

  function resizeCanvas() {
    const rect = board.getBoundingClientRect();
    if (rect.width < 8 || rect.height < 8) return;
    view.dpr = Math.min(2.25, window.devicePixelRatio || 1);
    board.width = Math.max(1, Math.round(rect.width * view.dpr));
    board.height = Math.max(1, Math.round(rect.height * view.dpr));
    view.w = rect.width;
    view.h = rect.height;
    view.ready = true;
    computeLayout();
    syncMinimapSize();
  }

  function syncMinimapSize() {
    if (!minimap) return;
    const rect = minimap.getBoundingClientRect();
    if (rect.width < 4 || rect.height < 4) return;
    mapView.dpr = Math.min(2.25, window.devicePixelRatio || 1);
    minimap.width = Math.max(1, Math.round(rect.width * mapView.dpr));
    minimap.height = Math.max(1, Math.round(rect.height * mapView.dpr));
    mapView.w = rect.width;
    mapView.h = rect.height;
    mapView.ready = true;
    if (renderer) renderer.drawMinimap(state.clock);
  }

  function computeLayout() {
    if (!view.ready || !state.maze) return;
    const layout = state.maze;
    const mobile = MOBILE_QUERY.matches;
    view.mobile = mobile;

    if (state.preview) {
      // The title screen frames the whole dungeon as a quiet backdrop.
      const fit = Math.max(
        10,
        Math.min((view.w - 34) / layout.width, (view.h - 30) / layout.height)
      );
      view.tile = fit;
      view.ox = (view.w - layout.width * fit) / 2;
      view.oy = (view.h - layout.height * fit) / 2;
      return;
    }

    // In play, the camera keeps the lantern at the heart of a detailed,
    // readable slice of the dungeon while the minimap carries the overview.
    let tile;
    const shortLandscape = view.h < view.w && view.h <= 400;
    if (mobile) {
      tile = clamp(Math.min(view.w / 7.6, view.h / 12.6), 26, 78);
    } else if (shortLandscape) {
      // Landscape phones have very little vertical room; favor a wide,
      // readable slice over showing empty letterboxing.
      tile = clamp(Math.max(view.w / 15.5, view.h / 6.2), 28, 96);
    } else {
      tile = Math.max(view.w / 15.5, view.h / 10.2);
      tile = Math.min(tile, view.h / 8.2);
      tile = clamp(tile, 28, 96);
    }
    view.tile = tile;

    const mazeW = layout.width * tile;
    const mazeH = layout.height * tile;
    const playerX = (state.player.renderX + 0.5) * tile;
    const playerY = (state.player.renderY + 0.5) * tile;

    if (mazeW <= view.w) {
      view.ox = (view.w - mazeW) / 2;
    } else {
      view.ox = clamp(view.w / 2 - playerX, view.w - mazeW, 0);
    }
    if (mazeH <= view.h) {
      view.oy = (view.h - mazeH) / 2;
    } else {
      view.oy = clamp(view.h / 2 - playerY, view.h - mazeH, 0);
    }
  }

  /* ------------------------------------------------------------------ */
  /* Update loop                                                        */
  /* ------------------------------------------------------------------ */

  function update(dt) {
    state.clock += dt;
    const now = performance.now() / 1000;

    if (state.phase === "playing") {
      state.elapsed += dt;
      state.lastHudTick += dt;
      const direction = activeDirection();
      if (direction && now >= state.nextMoveAt) {
        tryMove(direction);
        state.nextMoveAt = now + TURN_CADENCE;
      }
      if (state.lastHudTick > 0.22) {
        state.lastHudTick = 0;
        updateTimeHud();
      }
    }

    if (state.player) {
      const player = state.player;
      if (
        state.phase !== "paused" &&
        state.phase !== "help" &&
        state.phase !== "records" &&
        state.phase !== "gameover"
      ) {
        const ease = 1 - Math.exp(-22 * dt);
        player.renderX += (player.x - player.renderX) * ease;
        player.renderY += (player.y - player.renderY) * ease;
        if (Math.abs(player.x - player.renderX) < 0.004) player.renderX = player.x;
        if (Math.abs(player.y - player.renderY) < 0.004) player.renderY = player.y;
        if (player.bump > 0) player.bump = Math.max(0, player.bump - dt);
      }
    }

    const monsters = allMonsters();
    if (monsters.length && state.phase !== "paused" && state.phase !== "help" && state.phase !== "records") {
      const ease = 1 - Math.exp(-19 * dt);
      monsters.forEach(function (monster) {
        monster.renderX += (monster.x - monster.renderX) * ease;
        monster.renderY += (monster.y - monster.renderY) * ease;
        if (Math.abs(monster.x - monster.renderX) < 0.004) monster.renderX = monster.x;
        if (Math.abs(monster.y - monster.renderY) < 0.004) monster.renderY = monster.y;
      });
    }

    if (state.phase === "playing") {
      const wasThreat = state.wispThreat;
      updateMonsterThreat();
      if (wasThreat !== state.wispThreat) updateBoardStatus();
      if (state.wispThreat && state.elapsed - state.lastWispSound > 5.5) {
        state.lastWispSound = state.elapsed;
        audio.wispWhisper();
      }
    }

    if (
      state.phase === "playing" ||
      state.phase === "transition" ||
      state.phase === "menu" ||
      state.phase === "dying"
    ) {
      updateParticles(dt);
      if (state.phase === "playing") emitPortalParticles(dt);
    }

    state.shake *= Math.exp(-7.5 * dt);
    if (state.shake < 0.02) state.shake = 0;
    state.flash = Math.max(0, state.flash - dt * 2.8);
    if (state.attackAnim > 0) state.attackAnim = Math.max(0, state.attackAnim - dt);

    if (state.phase === "playing" && state.maze) {
      computeLayout();
    }
  }

  function frame(nowMs) {
    const now = nowMs / 1000;
    if (!state.lastFrame) state.lastFrame = now;
    let dt = now - state.lastFrame;
    state.lastFrame = now;
    dt = Math.min(0.06, Math.max(0, dt));

    update(dt);
    if (renderer) renderer.renderFrame(now);
    if (now - state.lastMapDraw > 0.085 || state.mapDirty) {
      state.lastMapDraw = now;
      if (renderer) renderer.drawMinimap(now);
    }
    window.requestAnimationFrame(frame);
  }

  /* ------------------------------------------------------------------ */
  /* Boot                                                               */
  /* ------------------------------------------------------------------ */

  function installDebugApi() {
    if (!new URLSearchParams(window.location.search).has("debug")) return;
    window.__dungeon = {
      snapshot: function () {
        return {
          phase: state.phase,
          floor: state.floor,
          health: state.health,
          score: state.score,
          shards: state.shards,
          totalShards: state.totalShards,
          moves: state.moves,
          turns: state.turns,
          elapsed: state.elapsed,
          exitOpen: state.exitOpen,
          player: { x: state.player.x, y: state.player.y, facing: state.player.facing },
          shardPositions: state.maze
            ? state.maze.shards.map(function (s) { return { x: s.x, y: s.y, collected: s.collected }; })
            : [],
          traps: state.maze
            ? state.maze.traps.map(function (t) { return { x: t.x, y: t.y, spent: t.spent }; })
            : [],
          wisps: state.wisps.map(function (w) {
            return {
              x: w.x,
              y: w.y,
              alerted: w.alerted,
              slain: w.slain,
              dormant: entitiesApi ? entitiesApi.isDormant(w, state.elapsed) : false
            };
          }),
          sentries: state.sentries.map(function (s) {
            return {
              x: s.x,
              y: s.y,
              hp: s.hp,
              maxHp: s.maxHp,
              enraged: s.enraged,
              alerted: s.alerted,
              slain: s.slain,
              dormant: entitiesApi ? entitiesApi.isDormant(s, state.elapsed) : false
            };
          }),
          bats: state.bats.map(function (b) {
            return {
              x: b.x,
              y: b.y,
              alerted: b.alerted,
              slain: b.slain,
              dormant: entitiesApi ? entitiesApi.isDormant(b, state.elapsed) : false
            };
          }),
          weapon: {
            id: state.weapon.id,
            name: weaponsApi ? weaponsApi.getWeapon(state.weapon.id).name : state.weapon.id,
            charges: state.weapon.charges,
            maxCharges: state.weapon.maxCharges
          },
          weaponPickups: state.maze
            ? (state.maze.weapons || []).map(function (item) {
                return { x: item.x, y: item.y, id: item.id, collected: item.collected };
              })
            : [],
          damageTaken: state.damageTaken,
          wispHits: state.wispHits,
          wispsSlain: state.wispsSlain,
          sentriesSlain: state.sentriesSlain,
          batsSlain: state.batsSlain,
          weaponsPicked: state.weaponsPicked,
          monstersSlain: state.wispsSlain + state.sentriesSlain + state.batsSlain,
          attacks: state.attacks,
          attackReadyIn: Math.max(0, state.attackReadyAt - performance.now() / 1000),
          wispThreat: state.wispThreat,
          safeCells: Array.from(state.safeCells),
          trapsTriggered: state.trapsTriggered,
          deepest: state.deepest,
          maxExplored: state.maxExplored,
          unlocked: Object.keys(records.achievements),
          exit: state.maze ? { x: state.maze.exit.x, y: state.maze.exit.y } : null,
          best: best,
          records: records,
          archive: {
            online: archive.online,
            profileId: playerProfile.id,
            profileName: playerProfile.name,
            lastSync: state.lastSync ? state.lastSync.run : null
          }
        };
      },
      isFloor: function (x, y) {
        return Boolean(
          state.maze &&
            state.maze.grid[y] !== undefined &&
            state.maze.grid[y][x] === 0
        );
      },
      teleport: function (x, y) {
        if (state.phase !== "playing" || !state.maze) return false;
        if (state.maze.grid[y] === undefined || state.maze.grid[y][x] !== 0) return false;
        state.player.x = x;
        state.player.y = y;
        state.player.renderX = x;
        state.player.renderY = y;
        state.moves += 1;
        state.turns += 1;
        const occupied = entitiesApi ? entitiesApi.monsterAt(allMonsters(), x, y, state.elapsed) : null;
        if (occupied) banishToLair(occupied);
        revealAround();
        resolveCell(x, y);
        updateMonsterThreat();
        updateHUD(true);
        return true;
      },
      attack: function () {
        return performAttack();
      },
      equipWeapon: function (id) {
        if (state.phase !== "playing" || !weaponsApi || !weaponsApi.isWeaponId(id)) return false;
        state.weapon = weaponsApi.equipWeapon(state.weapon, id);
        updateHUD(true);
        return true;
      },
      face: function (direction) {
        if (state.phase !== "playing" || !DIRECTIONS[direction]) return false;
        state.player.facing = direction;
        return true;
      },
      profile: function () {
        return { id: playerProfile.id, name: playerProfile.name, online: archive.online };
      }
    };
  }

  function setupEnvironment() {
    buildVitals();
    setupInput();
    setupOverlay();
    updateBestUI();
    updateSoundUI();
    buildDust();

    if (MOBILE_QUERY.addEventListener) {
      MOBILE_QUERY.addEventListener("change", resizeCanvas);
    } else if (MOBILE_QUERY.addListener) {
      MOBILE_QUERY.addListener(resizeCanvas);
    }

    if ("ResizeObserver" in window) {
      const observer = new ResizeObserver(function () {
        resizeCanvas();
      });
      observer.observe(ui.boardFrame);
      if (minimap) observer.observe(minimap.parentElement);
    }
    window.addEventListener("resize", resizeCanvas);
    window.addEventListener("orientationchange", function () {
      window.setTimeout(resizeCanvas, 120);
    });
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () {
        resizeCanvas();
      });
    }

    resizeCanvas();
    initMenuScene();
    installDebugApi();
    probeArchive();
    window.addEventListener("online", function () {
      probeArchive();
    });
    window.addEventListener("offline", function () {
      archive.online = false;
      updateArchiveStatus("地窟档案 · 离线", "offline");
    });
    window.requestAnimationFrame(frame);
  }

  setupEnvironment();
})();
