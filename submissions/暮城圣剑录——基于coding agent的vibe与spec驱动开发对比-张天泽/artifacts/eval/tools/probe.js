// [test harness] probe.js — deterministic frame-by-frame probing of a game build.
// It only (1) reads game state, (2) injects synthetic keyboard events through the real event path,
// and (3) calls the game's own per-frame update to advance simulation time. No game logic is replaced.
(function () {
  'use strict';
  const DT = 1 / 60;
  const G = () => window.__game || window.__silkGameV15;
  const key = (code, type) => window.dispatchEvent(new KeyboardEvent(type, { code: code, key: code, bubbles: true, cancelable: true }));
  const held = {};
  function hold(code, on) {
    on = !!on;
    if (!!held[code] === on) return;
    held[code] = on;
    key(code, on ? 'keydown' : 'keyup');
  }
  function releaseAll() { Object.keys(held).forEach((c) => hold(c, false)); }
  function tapKey(code) { key(code, 'keydown'); key(code, 'keyup'); }

  function mode() { const g = G(); return g ? (g.mode || g.state) : null; }
  function data() { const g = G(); return g.levelData || g.level; }
  function gold() { const g = G(); return g.player.gold !== undefined ? g.player.gold : (g.economy ? g.economy.gold : null); }

  let F = 0;          // total frames stepped by the harness
  let cpuAcc = 0;     // ms spent inside game step (excl. harness)
  function stepGame() {
    const g = G();
    if (g._fixedUpdate) {
      g._fixedUpdate(DT);
      const panel = g.state === 'shop' || g.state === 'backpack';
      g.hud.update(DT, g.gameTime, g.state !== 'start', g.player, g.economy, g.world, g.boss, g.audio, g.elapsedTime, g.toast, panel);
    } else {
      const frozen = g.effects.hitStop > 0;
      g.step(DT);
      if (!frozen) g.input.endFrame();
      g._syncScene();
    }
    F++;
  }

  function snap() {
    const g = G(); const p = g.player;
    return {
      f: F, mode: mode(),
      x: Math.round(p.x), y: Math.round(p.y), vx: Math.round(p.vx), vy: Math.round(p.vy),
      ground: p.grounded !== undefined ? p.grounded : p.onGround,
      dj: p.canDoubleJump,
      dash: p.dashing !== undefined ? p.dashing : p.dashTimer > 0,
      atk: p.attackActiveTimer !== undefined ? (p.attackActiveTimer > 0 ? p.attackDir : null) : (p.slashTimer > 0 ? p.slashDir : null),
      heal: p.healing, sit: p.sitting, glide: p.gliding,
      wall: (p.wallSlideDir || (p.wallSliding ? p.wallDir : 0) || 0),
      hp: p.hp, maxHp: p.maxHp, silk: Math.round(p.silk), god: p.godMode, gold: gold(),
    };
  }
  function bossSnap() {
    const b = G().boss;
    return {
      state: b.state, move: b.currentMove || null, sub: b.subStep, phase: b.phase,
      hp: Math.round(b.hp), x: Math.round(b.x), y: Math.round(b.y), visible: b.visible !== false,
    };
  }
  function teleport(x, y) {
    const p = G().player;
    p.x = x; p.y = y; p.vx = 0; p.vy = 0;
    if (p.dashing !== undefined) p.dashing = false;
    p.dashTimer = 0;
    return snap();
  }

  let samples = []; let sampleOn = false;
  function sample() {
    if (!sampleOn) return;
    const s = snap();
    const k = [s.mode, s.ground, s.dj, s.dash, s.atk, s.heal, s.glide, s.wall, s.hp, s.god, Math.sign(s.vy)].join('|');
    const last = samples[samples.length - 1];
    if (!last || k !== last.k || s.f - last.f >= 15) { s.k = k; samples.push(s); }
  }

  // Advance up to `frames` game frames. sched: [{f, code, type:'down'|'up'|'tap'}] (tap = held 4 frames).
  function run(frames, sched, each) {
    const t0 = performance.now(); let n = 0; let stop = null;
    const byF = {};
    (sched || []).forEach((st) => { (byF[st.f] = byF[st.f] || []).push(st); });
    samples = [];
    for (let f = 0; f < frames; f++) {
      if (mode() !== 'playing') { stop = 'mode:' + mode(); break; }
      const evs = byF[f];
      if (evs) {
        for (const st of evs) {
          if (st.type === 'down') hold(st.code, true);
          else if (st.type === 'up') hold(st.code, false);
          else { hold(st.code, true); const uf = f + (st.hold || 4); (byF[uf] = byF[uf] || []).push({ type: 'up', code: st.code }); }
        }
      }
      if (each && each(f) === false) { stop = 'hook'; break; }
      const a = performance.now(); stepGame(); cpuAcc += performance.now() - a; n++;
      sample();
      if (performance.now() - t0 > 2200) { stop = 'budget'; break; }
    }
    return { n, stop };
  }
  function delta(S) {
    const a = S[0]; const b = S[S.length - 1];
    return {
      dx: b.x - a.x, dyMin: Math.min.apply(null, S.map((s) => s.y)) - a.y, vyMin: Math.min.apply(null, S.map((s) => s.vy)),
      dash: S.some((s) => s.dash), atk: [], heal: S.some((s) => s.heal), glide: S.some((s) => s.glide),
      wall: S.some((s) => s.wall), djLost: S.some((s) => !s.dj), hp: [a.hp, b.hp], silk: [a.sk], god: b.god,
    };
  }
  function D(S) {
    if (!S.length) return null;
    const a = S[0]; const b = S[S.length - 1];
    const atks = []; S.forEach((s) => { if (s.atk && atks.indexOf(s.atk) < 0) atks.push(s.atk); });
    return {
      dx: b.x - a.x, dyMin: Math.min.apply(null, S.map((s) => s.y)) - a.y, vyMin: Math.min.apply(null, S.map((s) => s.vy)),
      vxMin: Math.min.apply(null, S.map((s) => s.vx)), vxMax: Math.max.apply(null, S.map((s) => s.vx)), vyMax: Math.max.apply(null, S.map((s) => s.vy)),
      dash: S.some((s) => s.dash), atk: atks, heal: S.some((s) => s.heal), glide: S.some((s) => s.glide),
      wall: S.some((s) => s.wall), djLost: S.some((s) => !s.dj), hp: [a.hp, b.hp], silk: [a.silk, b.silk], god: b.god, frames: b.f - a.f,
    };
  }

  // openX/openY: an open floor spot away from benches / merchants, where every sub-test restarts.
  function controls(openX, openY) {
    const R = {}; const p = G().player;
    const back = (frames) => { teleport(openX, openY); return run(frames || 12); };
    try {
      sampleOn = true;
      R.start = snap();
      run(12);
      R.idle = snap();
      run(48, [{ f: 0, code: 'ArrowRight', type: 'down' }, { f: 30, code: 'ArrowRight', type: 'up' }]); R.move = D(samples);
      back(14);
      run(60, [{ f: 0, code: 'KeyZ', type: 'tap' }]); R.shortJump = D(samples);
      back(14);
      run(75, [{ f: 0, code: 'KeyZ', type: 'down' }, { f: 34, code: 'KeyZ', type: 'up' }]); R.fullJump = D(samples);
      back(14);
      run(105, [{ f: 0, code: 'KeyZ', type: 'down' }, { f: 30, code: 'KeyZ', type: 'up' }, { f: 34, code: 'KeyZ', type: 'down' }, { f: 70, code: 'KeyZ', type: 'up' }]); R.doubleJump = D(samples);
      back(14);
      run(22, [{ f: 0, code: 'KeyX', type: 'tap' }]); R.attack = D(samples);
      back(20);
      run(22, [{ f: 0, code: 'ArrowUp', type: 'down' }, { f: 0, code: 'KeyX', type: 'tap' }, { f: 8, code: 'ArrowUp', type: 'up' }]); R.attackUp = D(samples);
      back(20);
      run(34, [{ f: 0, code: 'ShiftLeft', type: 'tap' }]); R.dash = D(samples);
      back(50);
      p.hp = p.maxHp - 3;
      run(75, [{ f: 0, code: 'KeyC', type: 'tap' }]); R.heal = D(samples);
      back(6);
      run(12, [{ f: 0, code: 'KeyA', type: 'tap' }]); R.godMode = D(samples);
      run(6);
      run(125, [{ f: 0, code: 'KeyZ', type: 'down' }, { f: 20, code: 'KeyZ', type: 'up' }, { f: 36, code: 'KeyZ', type: 'down' }]); R.glide = D(samples);
      releaseAll(); back(10);
      run(70, [{ f: 0, code: 'KeyZ', type: 'down' }, { f: 14, code: 'KeyZ', type: 'up' }, { f: 16, code: 'ArrowDown', type: 'down' }, { f: 16, code: 'KeyX', type: 'tap' }, { f: 30, code: 'ArrowDown', type: 'up' }]); R.downSlash = D(samples);
      sampleOn = false;
      R.end = snap();
      R.cpuMsPerFrame = +(cpuAcc / F).toFixed(4);
    } catch (e) { R.error = String((e && e.stack) || e); releaseAll(); sampleOn = false; }
    return R;
  }

  // Down-slash bounce on a spike hazard (clear space above it) while gliding down onto it.
  function pogoProbe(idx) {
    const p = G().player; const d = data(); const h = d.hazards[idx || 0]; const out = { hazard: { x: h.x, y: h.y, w: h.w, h: h.h } };
    const god = p.godMode; p.godMode = false;
    teleport(h.x + h.w / 2 - 15, h.y - 150);
    const sched = [{ f: 0, code: 'ArrowDown', type: 'down' }, { f: 0, code: 'KeyZ', type: 'down' }];
    for (let f = 0; f < 200; f += 12) sched.push({ f: f, code: 'KeyX', type: 'tap', hold: 6 });
    sampleOn = true;
    const r = run(200, sched);
    sampleOn = false; releaseAll();
    const bounces = samples.filter((s, i) => i > 0 && s.vy < -350 && s.y > h.y - 130);
    out.frames = r.n;
    out.bounces = bounces.length;
    out.hp = samples.length ? [samples[0].hp, samples[samples.length - 1].hp] : null;
    out.maxY = samples.length ? Math.max.apply(null, samples.map((s) => s.y)) : null;
    out.hazardTop = h.y;
    out.end = snap();
    p.godMode = god;
    return out;
  }

  // Wall slide + neutral wall jump on the left face of a tall solid.
  function wallProbe() {
    const g = G(); const p = g.player; const d = data(); const out = {};
    const solids = (g.level && g.level.getSolidRects) ? g.level.getSolidRects() : d.solids;
    const c = solids.filter((s) => s.h >= 160 && s.w >= 40 && s.y > 200 && s.y + s.h < 2700).sort((a, b) => (a.w - b.w) || (a.x - b.x))[0];
    if (!c) { out.error = 'no wall'; return out; }
    out.wall = { x: c.x, y: c.y, w: c.w, h: c.h };
    teleport(c.x - p.w - 1, c.y + 40);
    sampleOn = true;
    run(26, [{ f: 0, code: 'ArrowRight', type: 'down' }]);
    out.slide = D(samples);
    releaseAll();
    run(3);
    run(30, [{ f: 0, code: 'KeyZ', type: 'tap' }]);
    out.jump = D(samples);
    sampleOn = false; releaseAll();
    out.end = snap();
    return out;
  }

  // ---- autopilot ----
  const auto = { target: 'boss', log: [], trace: [], lastKey: '', endMode: null, startF: 0, endF: 0, nextAtk: 0, upAt: -1, entryX: 0, cpu: 0, arenaLog: [], damage: [] };
  function arenas() { const g = G(); return (g.world && g.world.arenas) ? g.world.arenas : data().arenas; }
  function arenaState() {
    return arenas().map((a) => ({ name: a.name, active: !!a.active, cleared: !!a.cleared, wave: a.currentWave !== undefined ? a.currentWave : a.waveIndex }));
  }
  // Remove the enemies of the currently active arena wave through the game's own damage API
  // (used only to drive the wave-progression flow; counts as a test shortcut, not player skill).
  function killArenaEnemies() {
    const g = G(); const p = g.player; let n = 0;
    if (g.enemies && g.enemies.list) {
      const solids = g.world.getActiveSolids();
      for (const e of g.enemies.list) { if (e.dead || !e.isArena) continue; g.enemies.damageEnemy(e, 99999, p, solids); n++; }
    } else {
      for (const e of (g.enemies || [])) { if (e.dead || e.arenaId == null) continue; e.takeDamage(99999, 1, g.effects, g.sfx); n++; }
    }
    return n;
  }
  function arenaFlow(idx) {
    const out = { log: [], point: null }; const pt = arenaPoint(idx || 0); const startF = F;
    teleport(pt.x, pt.y);
    let last = '';
    const note = () => { const st = JSON.stringify(arenaState()); const same = st === last; last = st; return { arenas: JSON.parse(st), changed: !same }; };
    run(6);
    out.point = { x: pt.x, y: pt.y, rect: pt.rect };
    out.log.push(Object.assign({ f: F - startF, ev: 'enter' }, note()));
    for (let w = 0; w < 8; w++) {
      const st = arenaState();
      if (!st.some((a) => a.active)) break;
      const k = killArenaEnemies();
      run(36);
      out.log.push(Object.assign({ f: F - startF, ev: 'killWave x' + k, toast: toast(), gold: gold() }, note()));
    }
    run(60);
    out.final = arenaState();
    out.endToast = toast();
    out.hp = G().player.hp;
    return out;
  }
  function pilotTick() {
    const g = G(); const p = g.player; const b = g.boss;
    if (auto.target === 'boss') {
      const bs = bossSnap();
      const k = bs.state + '|' + (bs.move || '') + '|' + bs.phase;
      if (k !== auto.lastKey) { auto.lastKey = k; auto.log.push(Object.assign({ f: F - auto.startF }, bs)); }
      if (p.hp < auto.lastPhp) auto.damage.push({ f: F - auto.startF, hp: p.hp, src: (bs.move || bs.state) + ':' + bs.sub, px: Math.round(p.x), py: Math.round(p.y) });
      auto.lastPhp = p.hp;
    } else {
      const st = JSON.stringify(arenaState());
      if (st !== auto.lastKey) { auto.lastKey = st; auto.arenaLog.push({ f: F - auto.startF, arenas: JSON.parse(st), gold: gold(), hp: p.hp }); }
    }
    if (((F - auto.startF) % 60) === 0) {
      auto.trace.push({ sec: (F - auto.startF) / 60, bhp: Math.round(b.hp), ph: b.phase, php: p.hp, x: Math.round(p.x), y: Math.round(p.y), gold: gold() });
    }
    let target = null;
    if (auto.target === 'boss') {
      if (b.active && !b.defeated && !b.dying) target = { cx: b.x + (b.w || 50) / 2 };
    } else {
      const list = g.enemies.list || g.enemies || []; let best = null; let bd = 1e9;
      for (const e of list) { if (e.dead) continue; const d = Math.hypot(e.x - p.x, e.y - p.y); if (d < bd) { bd = d; best = e; } }
      if (best) target = { cx: best.x + best.w / 2, flying: best.y + best.h < p.y - 50 };
    }
    if (auto.target === 'boss' && !b.active) { hold('ArrowRight', p.x + p.w / 2 < auto.entryX); hold('ArrowLeft', false); }
    else if (target) { const dx = target.cx - (p.x + p.w / 2); hold('ArrowRight', dx > 44); hold('ArrowLeft', dx < -44); }
    else { hold('ArrowLeft', false); hold('ArrowRight', false); }
    if (target && target.flying && (F % 48) === 0) hold('KeyZ', true);
    else if ((F % 48) === 24) hold('KeyZ', false);
    if (F >= auto.nextAtk) { auto.nextAtk = F + auto.atkEvery; key('KeyX', 'keydown'); auto.upAt = F + 4; }
    if (F === auto.upAt) key('KeyX', 'keyup');
  }
  function autoStart(opts) {
    opts = opts || {};
    releaseAll();
    auto.target = opts.target || 'boss'; auto.log = []; auto.trace = []; auto.arenaLog = []; auto.damage = [];
    auto.lastKey = ''; auto.endMode = null; auto.startF = F; auto.endF = 0; auto.nextAtk = 0; auto.upAt = -1; auto.cpu = 0; auto.lastPhp = G().player.hp;
    auto.atkEvery = opts.atkEvery || 10;
    const p = G().player; const d = data();
    if (opts.god) p.godMode = true;
    let at = null;
    if (auto.target === 'boss') {
      const ba = d.bossArena || { triggerX: window.SilkGame.CONST.BOSS_TRIGGER_X, floorY: window.SilkGame.CONST.BOSS_FLOOR_Y };
      auto.entryX = ba.triggerX + 50;
      at = teleport(ba.triggerX + 40, ba.floorY - 50 - 2);
    } else if (opts.teleport) {
      at = teleport(opts.teleport.x, opts.teleport.y);
    }
    return { started: true, target: auto.target, mode: mode(), at };
  }
  function pump(maxFrames, budgetMs) {
    const t0 = performance.now(); let n = 0; let stop = null;
    while (n < maxFrames) {
      if (mode() !== 'playing') { stop = 'mode:' + mode(); break; }
      pilotTick();
      const a = performance.now(); stepGame(); auto.cpu += performance.now() - a; n++;
      if (performance.now() - t0 > (budgetMs || 1600)) { stop = 'budget'; break; }
    }
    if (stop && stop.indexOf('mode:') === 0) { auto.endMode = mode(); auto.endF = F - auto.startF; releaseAll(); }
    const g = G();
    return {
      n, frames: F - auto.startF, stop, mode: mode(), endMode: auto.endMode, endSec: +(auto.endF / 60).toFixed(1),
      boss: auto.target === 'boss' ? bossSnap() : null, hp: g.player.hp, gold: gold(),
      moves: [], arena: arenaState(), cpuMsPerFrame: +(auto.cpu / Math.max(1, F - auto.startF)).toFixed(4),
    };
  }
  function fightReport() {
    const seen = {}; auto.log.forEach((l) => { if (l.state) { const nm = l.move ? l.state + ':' + l.move : l.state; (seen[nm] = seen[nm] || []).push(l.f); } });
    const firstSeen = {}; Object.keys(seen).forEach((k) => { firstSeen[k] = +(seen[k][0] / 60).toFixed(1); });
    const ph = {};
    auto.trace.forEach((t) => { if (!ph['p' + t.ph]) ph['p' + t.ph] = t.sec; });
    return { movesSeen: Object.keys(seen).sort(), timesSeen: Object.keys(seen).sort().map((k) => seen[k].length), firstSeenSec: firstSeen, phaseStartSec: ph, endMode: auto.endMode, endSec: +(auto.endF / 60).toFixed(1), hitsTaken: auto.damage, trace: auto.trace.filter((t, i) => i % 3 === 0 || i === auto.trace.length - 1), logLen: auto.log.length, cpuMsPerFrame: +(auto.cpu / Math.max(1, F - auto.startF)).toFixed(4), arenaLog: auto.arenaLog };
  }

  function loadInfo() {
    const res = performance.getEntriesByType('resource');
    const bad = res.filter((r) => (r.responseStatus && r.responseStatus >= 400) || (r.transferSize === 0 && r.decodedBodySize === 0 && r.name.indexOf('data:') < 0));
    const c = document.querySelector('canvas');
    return {
      title: document.title, resources: res.length,
      images: res.filter((r) => /\.(png|jpe?g|webp)(\?|$)/i.test(r.name)).length,
      bad: bad.map((r) => ({ name: r.name.replace(location.origin, ''), status: r.responseStatus })),
      canvas: c ? { w: c.width, h: c.height, cssW: c.clientWidth, cssH: c.clientHeight } : null,
      state: mode(), logs: window.__logs.slice(),
      jsBytes: res.filter((r) => /\.js(\?|$)/i.test(r.name)).reduce((a, r) => a + (r.decodedBodySize || 0), 0),
    };
  }
  function logs() { return window.__logs.slice(); }
  function toast() { const g = G(); return g.toast ? g.toast.text : ((g.ui && g.ui.toastText) || null); }
  function enemiesState() { const g = G(); const l = g.enemies.list || g.enemies || []; return { count: l.length }; }
  function hazards() { return data().hazards.map((h) => ({ x: h.x, y: h.y, w: h.w, h: h.h })); }
  function inventory() { const g = G(); const p = g.player; return { gold: gold(), inv: p.inventory ? p.inventory.slice() : (g.economy && g.economy.owned ? Array.from(g.economy.owned) : null), eq: p.equipped ? p.equipped.slice() : (g.economy && g.economy.equipped ? g.equipmentSlots || g.economy.equipped : null) }; }

  async function shopProbe() {
    const p = G().player; const d = data(); const m = d.merchants[0]; const out = {};
    if (G().economy && G().economy.gold !== undefined) G().economy.gold = 500;
    if (p.gold !== undefined) p.gold = 500;
    teleport(m.x - p.w - 4, m.y + m.h - p.h - 1);
    run(30);
    out.before = snap();
    tapKey('ArrowUp'); run(1);
    out.afterUp = snap();
    out.merchant = { x: m.x, y: m.y, w: m.w, h: m.h, stock: m.stock };
    return out;
  }
  async function benchProbe() {
    const p = G().player; const d = data(); const b = d.benches[0]; const out = {};
    teleport(b.x + b.w / 2 - p.w / 2 - 14, b.y + b.h - p.h - 1);
    run(30);
    out.before = snap();
    tapKey('ArrowUp'); run(1);
    out.afterUp = snap();
    tapKey('KeyE'); run(1);
    out.afterE = snap();
    out.bench = { x: b.x, y: b.y, w: b.w, h: b.h, name: b.name };
    return out;
  }
  async function defeatProbe() {
    const p = G().player; const d = data(); const h = d.hazards[0]; const out = {};
    p.godMode = false; p.hp = 1; if (p.invulnTimer !== undefined) p.invulnTimer = 0;
    teleport(h.x + h.w / 2 - 15, h.y - 24);
    sampleOn = true; run(90); sampleOn = false;
    out.afterHazard = snap(); out.samples = samples.slice(0, 6);
    out.hazard = { x: h.x, y: h.y, w: h.w, h: h.h };
    if (mode() === 'defeat') { tapKey('KeyR'); run(40); out.afterR = snap(); }
    return out;
  }
  function arenaPoint(i) { const a = data().arenas[i || 0].triggerRect; return { x: a.x + a.w / 2 - 15, y: a.y + a.h - 52, rect: a }; }
  function roomPoint(solidsFilter) { return null; }

  window.__probe = {
    DT, G, key, hold, releaseAll, tapKey, mode, data, gold, stepGame, snap, bossSnap, teleport, run, controls, pogoProbe, wallProbe,
    autoStart, pump, fightReport, loadInfo, logs, toast, enemiesState, hazards, inventory,
    shopProbe, benchProbe, defeatProbe, arenaPoint, arenaState, arenaFlow, killArenaEnemies,
  };
})();
