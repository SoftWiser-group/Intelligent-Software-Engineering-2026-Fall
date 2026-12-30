/*
 * Dungeon Explorer — expedition records and achievements.
 * Pure logic with injected timestamps so it can be tested in Node and used
 * from the browser without any storage coupling.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.DungeonProgress = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const VERSION = 3;

  const ACHIEVEMENTS = [
    {
      id: "first-descent",
      name: "初次深入",
      description: "抵达第 II 层",
      icon: "steps",
      check: function (run) {
        return run.depth >= 2;
      }
    },
    {
      id: "ember-sovereign",
      name: "余烬之主",
      description: "完成一次完整远征",
      icon: "crown",
      check: function (run) {
        return Boolean(run.won);
      }
    },
    {
      id: "flawless",
      name: "不染尘埃",
      description: "毫发无伤地完成远征",
      icon: "shield",
      check: function (run) {
        return Boolean(run.won) && run.damage === 0;
      }
    },
    {
      id: "swift",
      name: "疾行提灯者",
      description: "在 4 分钟内完成远征",
      icon: "hourglass",
      check: function (run) {
        return Boolean(run.won) && run.elapsed > 0 && run.elapsed <= 240;
      }
    },
    {
      id: "gold-hoarder",
      name: "拾金者",
      description: "单局拾取 25 枚金币",
      icon: "coin",
      check: function (run) {
        return run.gold >= 25;
      }
    },
    {
      id: "trap-dancer",
      name: "与刃共舞",
      description: "单局触发 3 次尖刺陷阱",
      icon: "skull",
      check: function (run) {
        return run.traps >= 3;
      }
    },
    {
      id: "cartographer",
      name: "深渊制图师",
      description: "单层探索度达到 90%",
      icon: "map",
      check: function (run) {
        return run.explored >= 90;
      }
    },
    {
      id: "wisp-warden",
      name: "避影者",
      description: "抵达第 III 层且未被怪物触碰",
      icon: "ghost",
      check: function (run) {
        return run.depth >= 3 && run.wispHits === 0;
      }
    },
    {
      id: "wisp-slayer",
      name: "熄魂者",
      description: "单局熄灭 2 只游魂",
      icon: "blade",
      check: function (run) {
        return run.wispsSlain >= 2;
      }
    },
    {
      id: "close-call",
      name: "残灯未熄",
      description: "仅剩 1 点生命时完成远征",
      icon: "heart",
      check: function (run) {
        return Boolean(run.won) && run.health === 1;
      }
    },
    {
      id: "weapon-collector",
      name: "拾刃者",
      description: "单局拾取 2 把武器",
      icon: "blade",
      check: function (run) {
        return run.weaponsPicked >= 2;
      }
    },
    {
      id: "bone-breaker",
      name: "碎骨者",
      description: "单局击败 2 只骸骨守卫",
      icon: "shield",
      check: function (run) {
        return run.sentriesSlain >= 2;
      }
    },
    {
      id: "bat-bane",
      name: "驱蝠者",
      description: "单局击落 3 只余烬蝠",
      icon: "ghost",
      check: function (run) {
        return run.batsSlain >= 3;
      }
    }
  ];

  function toCount(value) {
    const number = Number(value);
    if (!Number.isFinite(number) || number < 0) return 0;
    return Math.floor(number);
  }

  function toNumber(value) {
    const number = Number(value);
    if (!Number.isFinite(number) || number < 0) return 0;
    return number;
  }

  function emptyRecords() {
    return {
      version: VERSION,
      bestScore: 0,
      bestTime: 0,
      bestDepth: 0,
      runs: 0,
      victories: 0,
      deaths: 0,
      totalShards: 0,
      totalGold: 0,
      totalWispsSlain: 0,
      totalMonstersSlain: 0,
      achievements: {}
    };
  }

  function sanitizeRecords(raw) {
    const clean = emptyRecords();
    if (!raw || typeof raw !== "object") return clean;

    clean.bestScore = toCount(raw.bestScore);
    clean.bestTime = toCount(raw.bestTime);
    clean.bestDepth = Math.min(3, toCount(raw.bestDepth));
    clean.runs = toCount(raw.runs);
    clean.victories = Math.min(clean.runs, toCount(raw.victories));
    clean.deaths = Math.min(clean.runs - clean.victories, toCount(raw.deaths));
    clean.totalShards = toCount(raw.totalShards);
    clean.totalGold = toCount(raw.totalGold);
    clean.totalWispsSlain = toCount(raw.totalWispsSlain);
    clean.totalMonstersSlain = toCount(raw.totalMonstersSlain);

    const unlocked = raw.achievements;
    if (unlocked && typeof unlocked === "object" && !Array.isArray(unlocked)) {
      ACHIEVEMENTS.forEach(function (achievement) {
        const stamp = toCount(unlocked[achievement.id]);
        if (stamp > 0) clean.achievements[achievement.id] = stamp;
      });
    }
    return clean;
  }

  function normalizeRun(run) {
    const source = run && typeof run === "object" ? run : {};
    return {
      won: Boolean(source.won),
      score: toCount(source.score),
      elapsed: toNumber(source.elapsed),
      depth: Math.min(3, Math.max(1, toCount(source.depth))),
      health: toCount(source.health),
      shards: toCount(source.shards),
      gold: toCount(source.gold),
      damage: toCount(source.damage),
      wispHits: toCount(source.wispHits),
      wispsSlain: toCount(source.wispsSlain),
      sentriesSlain: toCount(source.sentriesSlain),
      batsSlain: toCount(source.batsSlain),
      weaponsPicked: toCount(source.weaponsPicked),
      attacks: toCount(source.attacks),
      traps: toCount(source.traps),
      explored: Math.min(100, toCount(source.explored)),
      floorsCleared: toCount(source.floorsCleared)
    };
  }

  function unlockAchievements(records, run, now) {
    const base = sanitizeRecords(records);
    const context = normalizeRun(run);
    const stamp = toCount(now) || Date.now();
    const unlocked = [];
    ACHIEVEMENTS.forEach(function (achievement) {
      if (base.achievements[achievement.id]) return;
      if (!achievement.check(context)) return;
      base.achievements[achievement.id] = stamp;
      unlocked.push(achievement);
    });
    return { records: base, unlocked: unlocked };
  }

  function applyRun(records, run, now) {
    const before = sanitizeRecords(records);
    const context = normalizeRun(run);
    const next = sanitizeRecords(records);
    const stamp = toCount(now) || Date.now();

    next.runs += 1;
    if (context.won) next.victories += 1;
    else next.deaths += 1;
    next.bestScore = Math.max(next.bestScore, context.score);
    next.bestDepth = Math.max(next.bestDepth, context.depth);
    next.totalShards += context.shards;
    next.totalGold += context.gold;
    next.totalWispsSlain += context.wispsSlain;
    next.totalMonstersSlain += context.wispsSlain + context.sentriesSlain + context.batsSlain;

    const newBestScore = context.score > before.bestScore;
    const newBestTime =
      context.won && context.elapsed > 0 && (before.bestTime === 0 || context.elapsed < before.bestTime);
    if (newBestTime) next.bestTime = Math.floor(context.elapsed);

    const unlockedResult = unlockAchievements(next, context, stamp);
    return {
      records: unlockedResult.records,
      unlocked: unlockedResult.unlocked,
      newBestScore: newBestScore,
      newBestTime: newBestTime
    };
  }

  function unlockedCount(records) {
    const clean = sanitizeRecords(records);
    return ACHIEVEMENTS.filter(function (achievement) {
      return Boolean(clean.achievements[achievement.id]);
    }).length;
  }

  return {
    VERSION: VERSION,
    ACHIEVEMENTS: ACHIEVEMENTS,
    emptyRecords: emptyRecords,
    sanitizeRecords: sanitizeRecords,
    normalizeRun: normalizeRun,
    unlockAchievements: unlockAchievements,
    applyRun: applyRun,
    unlockedCount: unlockedCount
  };
});
