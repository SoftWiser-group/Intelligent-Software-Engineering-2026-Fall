/* Independent display preferences. Never touches campaign or character records. */
(() => {
  'use strict';
  const modules = window.NeonRelicModules = window.NeonRelicModules || {};
  const keys = Object.freeze({ settings: 'neon-relic.v1.settings' });
  const defaults = Object.freeze({ version: 1, shakeEnabled: true, shakeStrength: 1, crisisBorderEnabled: true });
  function validValues(value) {
    return value && !Array.isArray(value) && value.version === 1
      && typeof value.shakeEnabled === 'boolean' && typeof value.crisisBorderEnabled === 'boolean'
      && [0.5, 1].includes(value.shakeStrength);
  }
  function create(providedStorage) {
    let storage = providedStorage, values = { ...defaults }, writeLocked = false;
    const status = { persisted: true, storageAvailable: true, corrupt: false, message: '' };
    if (providedStorage === undefined) {
      try { storage = window.localStorage; } catch { storage = null; }
    }
    if (!storage || typeof storage.getItem !== 'function' || typeof storage.setItem !== 'function') storage = null;
    function getValues() { return { ...values }; }
    function getSnapshot() { return { values: getValues(), ...status }; }
    function unavailable() {
      status.persisted = false;
      status.message = '设置仅在本次会话生效，无法保存到当前浏览器。';
    }
    function load() {
      if (!storage) { status.storageAvailable = false; unavailable(); return; }
      let raw;
      try { raw = storage.getItem(keys.settings); }
      catch { writeLocked = true; status.storageAvailable = false; unavailable(); return; }
      if (raw === null) return;
      let parsed;
      try { parsed = JSON.parse(raw); } catch { parsed = null; }
      if (!validValues(parsed)) {
        status.persisted = false;
        status.corrupt = true;
        status.message = '设置不可读取，当前使用默认值；修改设置后会替换原设置。';
        return;
      }
      values = { version: 1, shakeEnabled: parsed.shakeEnabled,
        shakeStrength: parsed.shakeStrength, crisisBorderEnabled: parsed.crisisBorderEnabled };
    }
    function persist() {
      if (!storage || writeLocked) { unavailable(); return; }
      try {
        storage.setItem(keys.settings, JSON.stringify(values));
        status.persisted = true;
        status.storageAvailable = true;
        status.corrupt = false;
        status.message = '';
      } catch { unavailable(); }
    }
    function result(ok) { return { ok, persisted: status.persisted, snapshot: getSnapshot() }; }
    function set(patch) {
      if (!patch || typeof patch !== 'object' || Array.isArray(patch)) return result(false);
      const entries = Object.entries(patch);
      if (!entries.length) return result(true);
      const allowed = ['shakeEnabled', 'shakeStrength', 'crisisBorderEnabled'];
      if (entries.some(([key]) => !allowed.includes(key))) return result(false);
      const next = { ...values, ...patch };
      if (!validValues(next)) return result(false);
      values = next;
      status.corrupt = false;
      persist();
      return result(true);
    }
    function reset() {
      values = { ...defaults };
      writeLocked = false;
      status.corrupt = false;
      persist();
      return result(true);
    }
    load();
    return Object.freeze({ keys, getValues, getSnapshot, set, reset });
  }
  modules.Settings = Object.freeze({ keys, defaults, create });
})();
