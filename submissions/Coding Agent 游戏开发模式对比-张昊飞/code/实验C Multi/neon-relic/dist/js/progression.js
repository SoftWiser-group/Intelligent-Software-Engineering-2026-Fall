/* Two independent save domains, with a write-ahead journal for interrupted writes. */
(() => {
  'use strict';
  const modules = window.NeonRelicModules = window.NeonRelicModules || {};
  const keys = Object.freeze({
    progress: 'neon-relic.v1.progress',
    character: 'neon-relic.v1.character',
    journal: 'neon-relic.v1.transaction'
  });
  const clone = value => JSON.parse(JSON.stringify(value));
  const validLevel = id => Number.isInteger(id) && id >= 1 && id <= 3;
  const validRevision = revision => Number.isSafeInteger(revision) && revision >= 0;
  const same = (left, right) => JSON.stringify(left) === JSON.stringify(right);
  function emptyPair(revision = 0) {
    return {
      progress: { version: 1, revision, unlockedLevels: [1], clearedLevels: [], lastLevel: 1 },
      character: { version: 1, revision, claimedRewards: [] }
    };
  }
  function prefix(count) {
    return Array.from({ length: count }, (_, index) => index + 1);
  }
  function normalizePair(progress, character) {
    if (!progress || !character || progress.version !== 1 || character.version !== 1) return null;
    if (!validRevision(progress.revision) || progress.revision !== character.revision) return null;
    const cleared = progress.clearedLevels;
    if (!Array.isArray(cleared) || cleared.length > 3 || !same(cleared, prefix(cleared.length))) return null;
    const unlocked = prefix(Math.min(3, cleared.length + 1));
    if (!same(progress.unlockedLevels, unlocked) || !unlocked.includes(progress.lastLevel)) return null;
    if (!same(character.claimedRewards, cleared)) return null;
    return {
      progress: { version: 1, revision: progress.revision, unlockedLevels: unlocked,
        clearedLevels: [...cleared], lastLevel: progress.lastLevel },
      character: { version: 1, revision: character.revision, claimedRewards: [...cleared] }
    };
  }
  function parse(raw) {
    try { return JSON.parse(raw); } catch { return null; }
  }
  function parseJournal(raw) {
    const journal = parse(raw);
    return journal && journal.version === 1 ? normalizePair(journal.progress, journal.character) : null;
  }
  function create(providedStorage) {
    let storage = providedStorage;
    let pair = emptyPair();
    let writeLocked = false;
    const status = { hasSave: false, corrupt: false, persisted: true, storageAvailable: true, message: '' };
    if (providedStorage === undefined) {
      try { storage = window.localStorage; } catch { storage = null; }
    }
    if (!storage || typeof storage.getItem !== 'function' || typeof storage.setItem !== 'function') storage = null;
    function snapshot() {
      return clone({ ...pair, ...status });
    }
    function markWriteFailure() {
      status.persisted = false;
      status.message = '本次进度未保存，刷新后可能丢失；请允许浏览器保存此站点数据。';
    }
    function writePair(target, prepareJournal) {
      if (!storage || writeLocked) { markWriteFailure(); return false; }
      try {
        if (prepareJournal) storage.setItem(keys.journal, JSON.stringify({ version: 1, ...target }));
        storage.setItem(keys.progress, JSON.stringify(target.progress));
        storage.setItem(keys.character, JSON.stringify(target.character));
        storage.removeItem(keys.journal);
        status.persisted = true;
        status.message = '';
        return true;
      } catch {
        markWriteFailure();
        return false;
      }
    }
    function markCorrupt() {
      status.corrupt = true;
      status.hasSave = false;
      status.persisted = false;
      status.message = '存档不可读取，请选择新游戏重置；原数据尚未覆盖。';
    }
    function readAll() {
      if (!storage) {
        status.storageAvailable = false;
        markWriteFailure();
        return;
      }
      let progressRaw, characterRaw, journalRaw;
      try {
        progressRaw = storage.getItem(keys.progress);
        characterRaw = storage.getItem(keys.character);
        journalRaw = storage.getItem(keys.journal);
      } catch {
        writeLocked = true;
        status.storageAvailable = false;
        markWriteFailure();
        return;
      }
      const savedPair = progressRaw !== null && characterRaw !== null
        ? normalizePair(parse(progressRaw), parse(characterRaw)) : null;
      if (journalRaw !== null) {
        const recovery = parseJournal(journalRaw);
        if (!recovery) { markCorrupt(); return; }
        // A stale cleanup record must never roll a newer coherent pair backwards.
        if (savedPair && savedPair.progress.revision > recovery.progress.revision) {
          pair = savedPair;
          status.hasSave = true;
          try { storage.removeItem(keys.journal); } catch { markWriteFailure(); }
          return;
        }
        pair = recovery;
        status.hasSave = true;
        writePair(pair, false);
        return;
      }
      if (progressRaw === null && characterRaw === null) return;
      if (!savedPair) { markCorrupt(); return; }
      pair = savedPair;
      status.hasSave = true;
    }
    function stats() {
      return modules.Levels.getPlayerStats(pair.character.claimedRewards);
    }
    function result(ok, extra = {}) {
      return { ok, persisted: status.persisted, snapshot: snapshot(), ...extra };
    }
    function commit(next) {
      pair = next;
      status.corrupt = false;
      status.hasSave = true;
      writePair(pair, true);
      return result(true);
    }
    function nextRevision() {
      return pair.progress.revision < Number.MAX_SAFE_INTEGER ? pair.progress.revision + 1 : 1;
    }
    function isUnlocked(id) {
      return !status.corrupt && validLevel(id) && pair.progress.unlockedLevels.includes(id);
    }
    function newGame() {
      // Only an explicit, confirmed reset may replace an unreadable existing save.
      writeLocked = false;
      status.storageAvailable = Boolean(storage);
      return commit(emptyPair(nextRevision()));
    }
    function selectLevel(id) {
      if (!isUnlocked(id)) return result(false, { reason: status.corrupt ? 'corrupt' : 'locked' });
      const next = clone(pair);
      next.progress.lastLevel = id;
      next.progress.revision = next.character.revision = nextRevision();
      return commit(next);
    }
    function retrySave() {
      if (status.corrupt || !status.hasSave) return result(false);
      writePair(pair, true);
      return result(true);
    }
    function completeLevel(id) {
      if (!isUnlocked(id)) return result(false, { firstClear: false, reward: null, stats: stats(), reason: 'locked' });
      if (pair.progress.clearedLevels.includes(id)) {
        if (!status.persisted) retrySave();
        return result(true, { firstClear: false, reward: null, stats: stats() });
      }
      const next = clone(pair);
      next.progress.clearedLevels.push(id);
      next.character.claimedRewards.push(id);
      next.progress.unlockedLevels = prefix(Math.min(3, next.progress.clearedLevels.length + 1));
      next.progress.revision = next.character.revision = nextRevision();
      commit(next);
      return result(true, { firstClear: true, reward: modules.Levels.getReward(id), stats: stats() });
    }
    readAll();
    return Object.freeze({
      keys, getSnapshot: snapshot, getPlayerStats: stats, isUnlocked,
      canContinue: () => status.hasSave && !status.corrupt,
      newGame, selectLevel, completeLevel, retrySave
    });
  }
  modules.Progression = Object.freeze({ keys, create });
})();

