'use strict';
// A minimal DOM/canvas harness checks application lifecycle and real input handlers.
// This does not replace visual/browser testing.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const engine = require('../engine.js');

function launch({ storageBlocked = false, coarse = false, reducedMotion = false } = {}) {
  const elements = new Map(), frames = new Map(), events = new Map(), stored = new Map();
  const drawnText = [];
  const textDraws = [], damageFlashes = [], frameRectCounts = [], chargeWarnings = [];
  let model, time = 0, frameId = 0, document;
  const gradient = { addColorStop() {} };
  const context = new Proxy({
    fillText(text, x, y) {
      drawnText.push(String(text));
      textDraws.push({ value:String(text), x, y, alpha:this.globalAlpha, color:this.fillStyle, font:this.font });
    },
    fillRect(x, y, width, height) {
      if (frameRectCounts.length) frameRectCounts[frameRectCounts.length - 1]++;
      if (typeof this.fillStyle === 'string' && this.fillStyle.startsWith('rgba(241,135,97,'))chargeWarnings.push({x,y,width,height});
      if (this.fillStyle === '#d93448' && x === 0 && y === 0 && width === engine.WIDTH && height === engine.HEIGHT)
        damageFlashes.push({ alpha:this.globalAlpha });
    },
    clearRect() { frameRectCounts.push(0); }
  }, { get(target, key) {
    if (key in target) return target[key];
    if (key === 'createRadialGradient' || key === 'createLinearGradient') return () => gradient;
    return () => {};
  } });
  class Element {
    constructor(id = '') {
      this.id = id; this.style = {}; this.dataset = {}; this.attributes = {};
      this.listeners = new Map(); this.parts = new Map(); this.children = [];
      this.textContent = ''; this.width = 1440; this.height = 880;
      const classes = new Set();
      this.classList = { add: value => classes.add(value), remove: value => classes.delete(value),
        contains: value => classes.has(value), toggle(value, state) { state ? classes.add(value) : classes.delete(value); } };
    }
    addEventListener(type, callback) { if (!this.listeners.has(type)) this.listeners.set(type, []); this.listeners.get(type).push(callback); }
    dispatch(type, event = {}) {
      const input = { target: this, preventDefault() {}, ...event };
      return Promise.all((this.listeners.get(type) || []).map(callback => callback(input)));
    }
    getContext() { return context; }
    getBoundingClientRect() { return { left: 0, top: 0, width: 960, height: 960 * 880 / 1440 }; }
    querySelector(selector) { if (!this.parts.has(selector)) this.parts.set(selector, new Element()); return this.parts.get(selector); }
    setAttribute(name, value) { this.attributes[name] = value; }
    focus() { document.activeElement = this; }
    blur() { document.activeElement = null; }
    matches() { return false; }
    append(child) { this.children.push(child); }
    replaceChildren(...children) { this.children = children; }
    setPointerCapture() {}
    set innerHTML(html) { this.html = html; parse(html); }
    get innerHTML() { return this.html || ''; }
  }
  class Button extends Element {}
  function parse(html) {
    for (const match of html.matchAll(/<([a-z][\w-]*)\b([^>]*\bid="([^"]+)"[^>]*)>/g)) {
      const element = match[1] === 'button' ? new Button(match[3]) : new Element(match[3]);
      const action = match[2].match(/data-action="([^"]+)"/);
      if (action) element.dataset.action = action[1];
      elements.set(element.id, element);
    }
  }
  parse(fs.readFileSync(require.resolve('../index.html'), 'utf8'));
  document = {
    activeElement: null, hidden: false,
    getElementById: id => { assert.ok(elements.has(id), `missing DOM id ${id}`); return elements.get(id); },
    createElement: () => new Element(), createTextNode: text => ({ textContent: text }),
    querySelectorAll: () => [...elements.values()].filter(e => e.dataset.action),
    addEventListener(type, callback) { events.set(`document:${type}`, callback); }
  };
  class TrackedArena extends engine.Arena { constructor() { super(() => .5); model = this; } }
  const window = {
    VoidEngine: { ...engine, Arena: TrackedArena }, devicePixelRatio: 2,
    matchMedia: query => ({ matches: coarse && query.includes('pointer: coarse') || reducedMotion && query.includes('prefers-reduced-motion') }),
    addEventListener(type, callback) { events.set(type, callback); }
  };
  const sandbox = { window, document, HTMLButtonElement: Button, console, Set, Map, Math,
    localStorage: {
      getItem(key) { if (storageBlocked) throw new Error('blocked'); return stored.get(key); },
      setItem(key, value) { if (storageBlocked) throw new Error('blocked'); stored.set(key, value); }
    },
    ResizeObserver: class { constructor(callback) { this.callback = callback; } observe() { this.callback(); } },
    requestAnimationFrame(callback) { frames.set(++frameId, callback); return frameId; },
    cancelAnimationFrame(id) { frames.delete(id); }, performance: { now: () => time }
  };
  vm.runInNewContext(fs.readFileSync(require.resolve('../game.js'), 'utf8'), sandbox, { filename: 'game.js' });
  function send(type, values = {}) { return events.get(type)?.({ target: elements.get('arena'), preventDefault() {}, ...values }); }
  function advance(seconds) {
    for (let i = 0; i < Math.ceil(seconds * 60); i++) {
      time += 1000 / 60;
      const callbacks = [...frames.values()]; frames.clear();
      callbacks.forEach(callback => callback(time));
    }
  }
  return { get game() { return model; }, elements, send, advance, stored, drawnText, textDraws, damageFlashes,
    frameRectCounts, chargeWarnings, elapseWithoutFrames(seconds) { time += seconds * 1000; } };
}

test('application starts, renders and accepts all four keyboard attacks', async () => {
  const app = launch(); assert.equal(app.game.state, 'ready');
  app.send('keydown', { code: 'Enter' }); assert.equal(app.game.state, 'running');
  app.game.spawnQueue.forEach(s => { s.delay = 1e6; });
  app.send('keydown', { code: 'KeyJ' }); app.advance(.02); app.send('keyup', { code: 'KeyJ' });
  assert.ok(app.game.cooldowns.melee > 0);
  app.advance(.35);
  app.send('keydown', { code: 'KeyK' }); app.advance(.02); app.send('keyup', { code: 'KeyK' });
  assert.ok(app.game.projectiles.length > 0);
  app.send('keydown', { code: 'KeyQ' }); app.send('keydown', { code: 'KeyE' });
  assert.ok(app.game.cooldowns.spin > 0 && app.game.cooldowns.nova > 0);
  assert.ok(app.game.player.energy < 30);
  app.advance(.5);
  assert.equal(app.elements.get('state-label').textContent, '战斗中');
});

test('opening tutorial explains controls and keeps the game idle until Start is clicked', async () => {
  const app = launch(), html = app.elements.get('overlay-content').innerHTML;
  assert.ok(html.includes('快速上手')); assert.match(html, /id="start-btn">开始/);
  for (const key of ['W', 'A', 'S', 'D', 'J', 'K', 'Q', 'E', 'SPACE', 'P']) assert.ok(html.includes(`<kbd>${key}</kbd>`), key);
  for (const label of ['方向键', '鼠标左键', '鼠标右键', '近战技能', '远程技能']) assert.ok(html.includes(label), label);
  const frozen = JSON.stringify(app.game);
  for (const code of ['KeyW', 'KeyJ', 'KeyK', 'KeyQ', 'KeyE', 'Space', 'KeyP']) app.send('keydown', { code });
  await app.elements.get('action-spin').dispatch('click');
  await app.elements.get('arena').dispatch('pointerdown', { pointerType:'mouse',button:0,clientX:500,clientY:300 });
  app.advance(5);
  assert.equal(app.game.state, 'ready'); assert.equal(JSON.stringify(app.game), frozen);
  assert.equal(app.game.elapsed, 0); assert.equal(app.game.spawnQueue.length, 0);
  assert.equal(app.elements.get('overlay').classList.contains('hidden'), false);
  await app.elements.get('start-btn').dispatch('click');
  assert.equal(app.game.state, 'running'); assert.equal(app.game.wave, 1); assert.equal(app.game.spawnQueue.length, 6);
  assert.equal(app.game.elapsed, 0); assert.equal(app.elements.get('overlay').classList.contains('hidden'), true);
  app.advance(1);
  assert.ok(app.game.enemies.length > 0); assert.ok(app.game.elapsed > .9 && app.game.elapsed < 1.05);
  assert.equal(app.game.player.x, 720); assert.equal(app.game.player.y, 708);
});

test('opening and closing detailed help before starting restores the tutorial and Start action', async () => {
  const app = launch(); await app.elements.get('help-btn').dispatch('click');
  assert.equal(app.game.state, 'ready'); assert.ok(app.elements.get('overlay-content').innerHTML.includes('作战手册'));
  app.elements.get('overlay-content').scrollTop = 100;
  await app.elements.get('close-help').dispatch('click');
  assert.ok(app.elements.get('overlay-content').innerHTML.includes('快速上手'));
  assert.equal(app.elements.get('overlay-content').scrollTop, 0);
  assert.equal(app.game.state, 'ready'); assert.equal(app.game.elapsed, 0);
  await app.elements.get('start-btn').dispatch('click');
  assert.equal(app.game.state, 'running'); assert.equal(app.game.wave, 1);
});

test('keyboard moves the player; blur pauses and releases held keys', () => {
  const app = launch(); app.send('keydown', { code: 'Enter' });
  const x = app.game.player.x;
  app.send('keydown', { code: 'KeyD' }); app.advance(.2); assert.ok(app.game.player.x > x);
  app.send('blur'); assert.equal(app.game.state, 'paused');
  const position = app.game.player.x, elapsed = app.game.elapsed;
  app.advance(.3); assert.equal(app.game.elapsed, elapsed);
  app.send('keydown', { code: 'KeyP' }); app.advance(.1);
  assert.equal(app.game.player.x, position); assert.equal(app.game.state, 'running');
});

test('mouse buttons and clickable cards perform attacks, with correct aim', async () => {
  const app = launch(); await app.elements.get('start-btn').dispatch('click');
  const canvas = app.elements.get('arena');
  await canvas.dispatch('pointerdown', { clientX: 900, clientY: 460, pointerType: 'mouse', button: 2 });
  assert.ok(app.game.projectiles[0].vx > 0); assert.ok(app.game.cooldowns.ranged > 0);
  app.send('pointerup', { button: 2 });
  app.advance(.33);
  await canvas.dispatch('pointerdown', { clientX: 900, clientY: 460, pointerType: 'mouse', button: 0 });
  assert.ok(app.game.cooldowns.melee > 0); app.send('pointerup', { button: 0 });
  await app.elements.get('action-spin').dispatch('click');
  await app.elements.get('action-nova').dispatch('click');
  assert.ok(app.game.cooldowns.spin > 0 && app.game.cooldowns.nova > 0);
  app.advance(.2);
});

test('mixed keyboard and mouse attacks obey mutual exclusion in either order', async () => {
  for (const key of ['KeyJ', 'KeyK']) for (const mouseFirst of [false, true]) {
    const app = launch(); app.send('keydown', { code: 'Enter' });
    app.game.spawnQueue.forEach(spawn => { spawn.delay = 1e6; });
    const attacks = [], present = app.game.onEvent;
    app.game.onEvent = event => {
      if (event.type === 'attack') attacks.push({ name: event.name, time: app.game.elapsed });
      present(event);
    };
    const name = key === 'KeyJ' ? 'melee' : 'ranged';
    const mouseName = key === 'KeyJ' ? 'ranged' : 'melee';
    const button = key === 'KeyJ' ? 2 : 0;
    const pointer = { clientX: 900, clientY: 460, pointerType: 'mouse', button };
    const canvas = app.elements.get('arena');
    if (mouseFirst) {
      await canvas.dispatch('pointerdown', pointer);
      app.send('keydown', { code: key }); app.advance(.02);
    } else {
      app.send('keydown', { code: key }); app.advance(.02);
      await canvas.dispatch('pointerdown', pointer);
    }
    assert.equal(attacks.length, 1);
    assert.equal(attacks[0].name, mouseFirst ? mouseName : name);
    app.advance(1.2);
    assert.ok(attacks.length >= 3);
    for (let i = 1; i < attacks.length; i++) {
      assert.ok(attacks[i].time - attacks[i - 1].time >= engine.ACTIONS[attacks[i - 1].name].cooldown - 1e-8);
    }
    app.send('keyup', { code: key }); app.send('pointerup', { button }); app.advance(.4);
    const previous = attacks.length;
    await canvas.dispatch('pointerdown', pointer);
    assert.equal(attacks.length, previous + 1);
    assert.equal(attacks.at(-1).name, mouseName);
  }
});

test('clicking an attack card cannot bypass the keyboard attack recovery window', async () => {
  const app = launch(); app.send('keydown', { code: 'Enter' });
  app.send('keydown', { code: 'KeyJ' }); app.advance(.02);
  await app.elements.get('action-ranged').dispatch('click');
  assert.equal(app.game.projectiles.length, 0);
  app.send('keyup', { code: 'KeyJ' }); app.advance(.35);
  await app.elements.get('action-ranged').dispatch('click');
  assert.equal(app.game.projectiles.length, 1);
});

test('help safely pauses and restores ready, running, paused and ended screens', async () => {
  const app = launch();
  app.send('keydown', { code: 'KeyH' }); await app.elements.get('close-help').dispatch('click');
  assert.equal(app.game.state, 'ready');
  app.send('keydown', { code: 'Enter' }); app.send('keydown', { code: 'KeyH' });
  assert.equal(app.game.state, 'paused');
  app.send('keydown', { code: 'Escape' }); assert.equal(app.game.state, 'running');
  app.send('keydown', { code: 'KeyP' }); app.send('keydown', { code: 'KeyH' });
  await app.elements.get('close-help').dispatch('click'); assert.equal(app.game.state, 'paused');
  await app.elements.get('resume-btn').dispatch('click');
  app.game.hitPlayer(100); assert.equal(app.game.state, 'dead');
  app.send('keydown', { code: 'KeyH' }); await app.elements.get('close-help').dispatch('click');
  assert.equal(app.game.state, 'dead');
  await app.elements.get('restart-btn').dispatch('click'); assert.equal(app.game.state, 'running');
});

test('score persists at game end; blocked localStorage does not prevent play', () => {
  const app = launch(); app.send('keydown', { code: 'Enter' }); app.game.score = 1200; app.game.hitPlayer(100);
  assert.equal(app.stored.get('void-arena-best'), '1200');
  const privateApp = launch({ storageBlocked: true }); privateApp.send('keydown', { code: 'Enter' });
  privateApp.game.score = 100; privateApp.game.hitPlayer(100);
  assert.equal(privateApp.game.state, 'dead');
});

test('touch joystick moves the player and releases cleanly', async () => {
  const app = launch({ coarse: true }); app.send('keydown', { code: 'Enter' });
  const joystick = app.elements.get('joystick'), rect = joystick.getBoundingClientRect();
  const initial = app.game.player.x;
  await joystick.dispatch('pointerdown', { pointerId: 4, clientX: rect.width / 2 + 29, clientY: rect.height / 2 });
  app.advance(.2); assert.ok(app.game.player.x > initial);
  await joystick.dispatch('pointerup', { pointerId: 4 });
  const stopped = app.game.player.x; app.advance(.2); assert.equal(app.game.player.x, stopped);
});

test('unsupported audio and fullscreen display a notice without breaking the game', async () => {
  const app = launch();
  await app.elements.get('sound-btn').dispatch('click');
  assert.equal(app.elements.get('toast').textContent, '当前浏览器无法播放音效');
  await app.elements.get('fullscreen-btn').dispatch('click');
  assert.ok(app.elements.get('toast').textContent.includes('不支持全屏'));
  app.send('keydown', { code: 'Enter' }); app.advance(.1); assert.equal(app.game.state, 'running');
});

test('player and enemies display health at full HP and after being damaged', () => {
  const app = launch(); app.send('keydown', { code: 'Enter' });
  const enemy = app.game.addEnemy(400, 650);
  app.drawnText.length = 0; app.advance(.02);
  assert.ok(app.drawnText.includes('100 / 100')); assert.ok(app.drawnText.includes('58 / 58'));
  app.game.hitPlayer(25); app.game.hitEnemy(enemy, 20);
  app.drawnText.length = 0; app.advance(.02);
  assert.ok(app.drawnText.includes('75 / 100')); assert.ok(app.drawnText.includes('38 / 58'));
});

test('health packs are labelled and pickup feedback reports the actual HP restored', () => {
  const app = launch(); app.send('keydown', { code: 'Enter' }); app.game.player.hp = 98;
  app.game.drops.push({ x: app.game.player.x + 90, y: app.game.player.y, r: 12, heal: 16, phase: 0, life: 18 });
  app.advance(.02); assert.ok(app.drawnText.includes('血包'));
  app.game.player.x += 90; app.drawnText.length = 0; app.advance(.02);
  assert.equal(app.game.player.hp, 100); assert.equal(app.game.drops.length, 0);
  assert.ok(app.drawnText.includes('+2'));
});

test('enemy labels identify both types and show returning or healing state', () => {
  const app = launch(); app.send('keydown', { code: 'Enter' });
  app.game.player.x = 1340; app.game.player.y = 780;
  const melee = app.game.addEnemy(100, 100, 'melee'); melee.hp = 20;
  const ranged = app.game.addEnemy(100, 100, 'ranged'); ranged.x = 300; ranged.hp = 20;
  app.drawnText.length = 0; app.advance(.02);
  assert.ok(app.drawnText.includes('近战怪 · 回血中'));
  assert.ok(app.drawnText.includes('远程怪 · 返巢中'));
});

test('three-wave UI transitions to the Boss health bar and then victory', () => {
  const app = launch();
  assert.equal(app.elements.get('wave-total').textContent, '/ 03');
  assert.equal(app.elements.get('wave-bars').children.length, 3);
  assert.ok(app.elements.get('overlay-content').innerHTML.includes('3 波'));
  app.send('keydown', { code: 'Enter' });
  for (let wave = 1; wave <= 3; wave++) {
    assert.equal(app.game.wave, wave);
    for (const spawn of app.game.spawnQueue) spawn.delay = .001;
    app.advance(.1);
    assert.equal(app.elements.get('wave-value').textContent, String(wave).padStart(2, '0'));
    assert.equal(app.elements.get('enemy-value').textContent, [6, 10, 14][wave - 1]);
    assert.equal(app.elements.get('wave-bars').children.filter(bar => bar.classList.contains('active')).length, wave);
    for (const enemy of [...app.game.enemies]) app.game.hitEnemy(enemy, 10000);
    app.advance(.1);
    if (wave < 3) app.advance(3.1);
  }
  assert.equal(app.game.state, 'running'); assert.equal(app.game.kills, 30);
  assert.equal(app.elements.get('wave-value').textContent, '03');
  app.advance(3.1);
  assert.equal(app.game.phase, 'boss'); assert.equal(app.game.state, 'running');
  assert.equal(app.elements.get('wave-value').textContent, 'BOSS');
  assert.equal(app.elements.get('boss-hud').hidden, false);
  assert.equal(app.elements.get('boss-hp').textContent, '1200 / 1200');
  assert.equal(app.elements.get('state-label').textContent, 'Boss 战');
  app.game.hitEnemy(app.game.boss, 150);
  app.advance(.1); assert.equal(app.elements.get('boss-hp').textContent, '1050 / 1200');
  app.game.hitEnemy(app.game.boss, 10000);
  assert.equal(app.game.state, 'won'); assert.equal(app.game.kills, 31);
  assert.match(app.elements.get('overlay-content').innerHTML, /全部\s*3\s*波/);
  assert.ok(app.elements.get('overlay-content').innerHTML.includes('击败了裂界守卫'));
  assert.equal(app.elements.get('boss-hud').hidden, true);
  assert.equal(app.elements.get('state-label').textContent, '已通关');
});

test('Boss warning UI, skill effects, failure screen and restart run correctly', async () => {
  const app = launch(); app.send('keydown', { code: 'Enter' });
  app.game.spawnQueue = []; app.game.wave = 3; app.game.startBoss();
  const boss = app.game.boss;
  boss.x = 400; boss.y = 700; app.game.player.x = 530; app.game.player.y = 700;
  boss.nextSkill = 'slam'; boss.skillCooldown = 0;
  app.advance(.1);
  assert.ok(app.elements.get('boss-skill').textContent.includes('裂地震击'));
  assert.ok(app.elements.get('toast').textContent.includes('Boss 技能预警'));
  app.advance(1); assert.equal(app.game.player.hp, 74);
  boss.nextSkill = 'barrage'; boss.skillCooldown = 0; app.advance(.9);
  assert.ok(app.game.projectiles.length > 0);
  app.game.player.invulnerable = 0; app.game.hitPlayer(100);
  assert.equal(app.game.state, 'dead'); assert.equal(app.elements.get('state-label').textContent, '已倒下');
  await app.elements.get('restart-btn').dispatch('click');
  assert.equal(app.game.boss, null); assert.equal(app.elements.get('boss-hud').hidden, true);
  assert.equal(app.elements.get('wave-value').textContent, '01');
});

test('player, both enemy types and Boss show damage above their heads, then float and fade', () => {
  for (const type of ['player', 'melee', 'ranged', 'boss']) {
    const app = launch(); app.send('keydown', { code:'Enter' });
    app.game.spawnQueue.forEach(spawn => { spawn.delay = 1e6; });
    let actor;
    if (type === 'player') {
      actor = app.game.player; app.game.hitPlayer(15);
    } else {
      if (type === 'boss') {
        app.game.spawnQueue = []; app.game.wave = 3; app.game.startBoss(); actor = app.game.boss;
        actor.x = 500; actor.y = 650; actor.skillCooldown = 100;
      } else actor = app.game.addEnemy(500, 650, type);
      actor.speed = 0; app.game.hitEnemy(actor, 15);
    }
    const value = type === 'player' ? '−15' : '15';
    app.textDraws.length = 0; app.advance(.02);
    const initial = app.textDraws.find(draw => draw.value === value);
    assert.ok(initial); assert.ok(initial.y < actor.y - actor.r - 30);
    assert.ok(initial.font.includes('22px'));
    app.textDraws.length = 0; app.advance(.2);
    const floating = app.textDraws.filter(draw => draw.value === value).at(-1);
    assert.ok(floating.y < initial.y);
    app.textDraws.length = 0; app.advance(.45);
    const fading = app.textDraws.filter(draw => draw.value === value).at(-1);
    assert.ok(fading.alpha < initial.alpha);
    app.advance(.4); app.textDraws.length = 0; app.advance(.02);
    assert.ok(!app.textDraws.some(draw => draw.value === value));
  }
});

test('actual player damage triggers a brief red screen flash; attacks, invulnerability and healing do not retrigger it', () => {
  const app = launch(); app.send('keydown', { code:'Enter' });
  app.game.spawnQueue.forEach(spawn => { spawn.delay = 1e6; });
  app.game.action('melee'); app.advance(.02); assert.equal(app.damageFlashes.length, 0);
  app.game.hitPlayer(10); app.advance(.02);
  assert.ok(app.damageFlashes.length > 0);
  const peak = app.damageFlashes.at(-1).alpha;
  app.game.hitPlayer(10); app.damageFlashes.length = 0; app.advance(.1);
  assert.equal(app.game.player.hp, 90);
  assert.ok(app.damageFlashes.at(-1).alpha < peak);
  app.advance(.4); app.damageFlashes.length = 0; app.advance(.05);
  assert.equal(app.damageFlashes.length, 0);
  app.game.drops.push({ x:app.game.player.x, y:app.game.player.y, r:12, heal:16, life:18, phase:0 });
  app.advance(.1); assert.equal(app.game.player.hp, 100); assert.equal(app.damageFlashes.length, 0);
});

test('fatal-hit feedback fades after defeat and restarting clears active feedback', async () => {
  const app = launch(); app.send('keydown', { code:'Enter' });
  app.game.hitPlayer(100); app.advance(.02);
  assert.equal(app.game.state, 'dead'); assert.ok(app.textDraws.some(draw => draw.value === '−100'));
  assert.ok(app.damageFlashes.length > 0);
  app.advance(1); app.textDraws.length = 0; app.damageFlashes.length = 0; app.advance(.05);
  assert.ok(!app.textDraws.some(draw => draw.value === '−100')); assert.equal(app.damageFlashes.length, 0);
  await app.elements.get('restart-btn').dispatch('click');
  app.game.hitPlayer(100);
  await app.elements.get('restart-btn').dispatch('click');
  app.textDraws.length = 0; app.damageFlashes.length = 0; app.advance(.02);
  assert.equal(app.game.player.hp, 100); assert.equal(app.damageFlashes.length, 0);
  assert.ok(!app.textDraws.some(draw => draw.value === '−100'));
});

test('reduced-motion mode keeps damage numbers and uses a gentler red flash', () => {
  const opacity = [];
  for (const reducedMotion of [false, true]) {
    const app = launch({ reducedMotion }); app.send('keydown', { code:'Enter' });
    app.game.hitPlayer(10); app.advance(.02);
    assert.ok(app.textDraws.some(draw => draw.value === '−10'));
    assert.ok(app.damageFlashes.length > 0); opacity.push(app.damageFlashes[0].alpha);
  }
  assert.ok(opacity[1] < opacity[0]);
});

test('P freezes monsters, bullets, cooldowns, Boss warnings and visual effects until pressed again', async () => {
  for (const phase of ['waves', 'boss']) {
    const app = launch(); app.send('keydown', { code:'Enter' });
    app.game.spawnQueue.forEach(spawn => { spawn.delay = 1e6; });
    if (phase === 'waves') app.game.addEnemy(460, 650);
    else {
      app.game.spawnQueue = []; app.game.wave = 3; app.game.startBoss();
      app.game.boss.x = 400; app.game.boss.y = 700; app.game.boss.skillCooldown = 0;
    }
    app.game.hitPlayer(10); app.game.action('ranged'); app.game.action('spin'); app.game.action('nova'); app.game.dash(1, 0);
    app.advance(.02); app.send('keydown', { code:'KeyP' });
    assert.equal(app.game.state, 'paused');
    const snapshot = () => JSON.stringify({ ...app.game, state:undefined,navigation:undefined });
    const frozen = snapshot(), timer = app.elements.get('timer').textContent;
    const cooldown = app.elements.get('action-nova').querySelector('.cooldown-number').textContent;
    app.advance(.02);
    const flash = app.damageFlashes.at(-1).alpha;
    const popup = app.textDraws.filter(draw => draw.value === '−10').at(-1);
    const rectangles = app.frameRectCounts.at(-1), first = app.frameRectCounts.length;
    app.send('keydown', { code:'KeyP',repeat:true });
    app.send('keydown', { code:'KeyQ' }); app.send('keydown', { code:'Space' });
    await app.elements.get('arena').dispatch('pointerdown', { pointerType:'mouse',button:0,clientX:500,clientY:300 });
    app.advance(5);
    assert.equal(app.game.state, 'paused'); assert.equal(snapshot(), frozen);
    assert.equal(app.elements.get('timer').textContent, timer);
    assert.equal(app.elements.get('action-nova').querySelector('.cooldown-number').textContent, cooldown);
    assert.equal(app.damageFlashes.at(-1).alpha, flash);
    const frozenPopup = app.textDraws.filter(draw => draw.value === '−10').at(-1);
    assert.equal(frozenPopup.x, popup.x); assert.equal(frozenPopup.y, popup.y); assert.equal(frozenPopup.alpha, popup.alpha);
    assert.ok(app.frameRectCounts.slice(first).every(count => count === rectangles), 'paused dash keeps spawning particles');
    app.send('keydown', { code:'KeyP' });
    assert.equal(app.game.state, 'running'); assert.equal(snapshot(), frozen);
    app.advance(.1); assert.notEqual(snapshot(), frozen);
    assert.ok(app.game.cooldowns.nova < Number(cooldown));
  }
});

test('resuming after a throttled animation loop never catches up paused wall time', () => {
  const app = launch(); app.send('keydown', { code:'Enter' });
  app.game.action('spin'); app.advance(.1);
  app.send('keydown', { code:'KeyP' });
  const elapsed = app.game.elapsed, cooldown = app.game.cooldowns.spin;
  app.elapseWithoutFrames(120);
  app.send('keydown', { code:'KeyP' });
  assert.equal(app.game.elapsed, elapsed); assert.equal(app.game.cooldowns.spin, cooldown);
  app.advance(1 / 60);
  assert.ok(app.game.elapsed - elapsed <= 1 / 60 + 1e-8);
  assert.ok(cooldown - app.game.cooldowns.spin <= 1 / 60 + 1e-8);
});

test('restart buttons fully reset paused, Boss-paused, failed and victorious runs', async () => {
  for (const outcome of ['paused', 'boss-paused', 'dead', 'won']) {
    const app = launch(); app.send('keydown', { code:'Enter' });
    if (outcome === 'boss-paused' || outcome === 'won') {
      app.game.spawnQueue = []; app.game.wave = 3; app.game.startBoss();
      app.game.boss.skillCooldown = 0;
    } else app.game.addEnemy(500, 650);
    app.game.score = 1200; app.game.kills = 4; app.game.elapsed = 30;
    app.game.player.hp = 60; app.game.hitPlayer(10);
    app.game.action('ranged'); app.game.action('spin'); app.game.action('nova'); app.game.dash(1, 0);
    app.game.drops.push({ x:100,y:100,r:12,heal:16,life:10,phase:0 });
    app.send('keydown', { code:'KeyD' }); app.advance(.02);
    app.game.emit('notice', { text:'旧战斗提示' });
    let button;
    if (outcome === 'dead') {
      app.game.player.invulnerable = 0; app.game.hitPlayer(100); button = 'restart-btn';
    } else if (outcome === 'won') {
      app.game.hitEnemy(app.game.boss, 10000); button = 'restart-btn';
    } else { app.send('keydown', { code:'KeyP' }); button = 'reset-btn'; }
    assert.ok(app.elements.get('overlay-content').innerHTML.includes('重新开始'));
    const best = app.elements.get('best-score').textContent;
    const storedBest = app.stored.get('void-arena-best');
    await app.elements.get(button).dispatch('click');
    const game = app.game;
    assert.equal(game.state, 'running'); assert.equal(game.phase, 'waves'); assert.equal(game.wave, 1);
    assert.equal(game.score, 0); assert.equal(game.kills, 0); assert.equal(game.elapsed, 0);
    assert.equal(game.boss, null); assert.equal(game.betweenWaves, 0);
    assert.equal(game.enemies.length, 0); assert.equal(game.projectiles.length, 0); assert.equal(game.drops.length, 0);
    assert.equal(game.spawnQueue.length, 6);
    assert.equal(game.player.x, 720); assert.equal(game.player.y, 708);
    assert.equal(game.player.hp, 100); assert.equal(game.player.energy, 100);
    assert.equal(game.player.dashTime, 0); assert.equal(game.player.dashCooldown, 0); assert.equal(game.player.invulnerable, 0);
    for (const remaining of Object.values(game.cooldowns)) assert.equal(remaining, 0);
    assert.equal(app.elements.get('overlay').classList.contains('hidden'), true);
    assert.equal(app.elements.get('boss-hud').hidden, true);
    assert.equal(app.elements.get('toast').classList.contains('show'), false); assert.equal(app.elements.get('toast').textContent, '');
    assert.equal(app.elements.get('best-score').textContent, best); assert.equal(app.stored.get('void-arena-best'), storedBest);
    app.damageFlashes.length = 0; app.textDraws.length = 0; app.advance(.1);
    assert.equal(game.player.x, 720); assert.equal(game.player.y, 708);
    assert.equal(app.damageFlashes.length, 0);
    assert.ok(!app.textDraws.some(draw => draw.value === '−10'));
  }
});

test('tutorial UI supports real movement, keyboard/mouse/button hits, completion and formal entry', async () => {
  const app = launch(); await app.elements.get('training-btn').dispatch('click');
  assert.equal(app.game.phase, 'tutorial'); assert.equal(app.game.wave, 0); assert.equal(app.game.spawnQueue.length, 0);
  assert.equal(app.elements.get('training-hud').hidden, false);
  assert.equal(app.elements.get('training-step').textContent, '练习 1 / 5');
  app.advance(.02); assert.ok(app.drawnText.includes('移动到这里'));
  app.send('keydown', { code:'KeyD' }); app.advance(.7); app.send('keyup', { code:'KeyD' });
  app.advance(.9);
  for (let step = 1; step <= 4; step++) {
    app.advance(.2); assert.equal(app.game.tutorial.step, step);
    assert.equal(app.elements.get('training-step').textContent, `练习 ${step+1} / 5`);
    assert.ok(app.drawnText.includes('训练木桩'));
    if (step === 1) {
      app.send('keydown', { code:'KeyJ' }); app.advance(.02); app.send('keyup', { code:'KeyJ' });
    } else if (step === 2) {
      const dummy = app.game.enemies[0];
      await app.elements.get('arena').dispatch('pointerdown', { pointerType:'mouse',button:2,clientX:dummy.x*2/3,clientY:dummy.y*2/3 });
      app.send('pointerup', { button:2 });
    } else await app.elements.get(step === 3 ? 'action-spin' : 'action-nova').dispatch('click');
    for (let i = 0; i < 120 && !app.game.tutorial.pending; i++) app.advance(1 / 60);
    assert.equal(app.game.tutorial.pending, true); app.advance(.9);
  }
  assert.equal(app.game.tutorial.done, true); assert.equal(app.game.state, 'paused');
  assert.ok(app.elements.get('overlay-content').innerHTML.includes('练习完成'));
  assert.equal(app.elements.get('training-hud').hidden, true);
  assert.equal(app.game.score, 0); assert.equal(app.game.kills, 0); assert.equal(app.game.wave, 0);
  app.send('keydown', { code:'KeyP' }); assert.equal(app.game.state, 'paused');
  app.send('keydown', { code:'KeyH' }); await app.elements.get('close-help').dispatch('click');
  assert.ok(app.elements.get('overlay-content').innerHTML.includes('练习完成'));
  await app.elements.get('tutorial-finish').dispatch('click');
  assert.equal(app.game.phase, 'waves'); assert.equal(app.game.tutorial, null); assert.equal(app.game.wave, 1);
  assert.equal(app.game.spawnQueue.length, 6); assert.equal(app.game.elapsed, 0);
  assert.equal(app.game.player.hp, 100); assert.equal(app.game.player.energy, 100);
  assert.equal(app.elements.get('wave-value').textContent, '01');
});

test('touch tutorial movement, pause/restart and skipping all preserve the correct stage', async () => {
  const app = launch({ coarse:true }); await app.elements.get('training-btn').dispatch('click');
  const joystick = app.elements.get('joystick'), rect = joystick.getBoundingClientRect();
  await joystick.dispatch('pointerdown', { pointerId:7,clientX:rect.width/2+29,clientY:rect.height/2 });
  app.advance(.7); await joystick.dispatch('pointerup', { pointerId:7 });
  assert.equal(app.game.tutorial.pending, true);
  app.send('keydown', { code:'KeyP' }); const progress = JSON.stringify(app.game.tutorial);
  app.advance(3); assert.equal(JSON.stringify(app.game.tutorial), progress);
  await app.elements.get('reset-btn').dispatch('click');
  assert.equal(app.game.phase, 'tutorial'); assert.equal(app.game.tutorial.step, 0); assert.equal(app.game.player.x, 320);
  await app.elements.get('training-skip').dispatch('click');
  assert.equal(app.game.phase, 'waves'); assert.equal(app.game.tutorial, null); assert.equal(app.game.wave, 1);
  assert.equal(app.elements.get('training-hud').hidden, true);
  app.advance(.1); assert.equal(app.game.wave, 1); assert.equal(app.game.score, 0);
});

test('combat HUD follows real melee chaining, pauses its timer and resets on restart', async () => {
  const app=launch();app.send('keydown',{code:'Enter'});
  const game=app.game;game.spawnQueue.forEach(spawn=>{spawn.delay=1e6;});
  game.player.x=300;game.player.y=700;
  const enemy=game.addEnemy(375,700);enemy.hp=enemy.maxHp=1000;enemy.speed=0;enemy.cooldown=100;
  app.send('keydown',{code:'KeyJ'});app.advance(.02);app.send('keyup',{code:'KeyJ'});
  app.advance(.1);assert.equal(app.elements.get('combo-value').textContent,'1 / 3');
  assert.ok(Number.parseFloat(app.elements.get('combo-progress').style.width)>70);
  app.send('keydown',{code:'KeyP'});
  const width=Number.parseFloat(app.elements.get('combo-progress').style.width);
  app.advance(3);
  assert.equal(app.elements.get('combo-value').textContent,'1 / 3');
  assert.equal(Number.parseFloat(app.elements.get('combo-progress').style.width),width);
  app.send('keydown',{code:'KeyP'});app.advance(.26);enemy.x=375;enemy.knockX=enemy.knockY=0;
  app.send('keydown',{code:'KeyJ'});app.advance(.02);app.send('keyup',{code:'KeyJ'});
  app.advance(.35);enemy.x=375;enemy.knockX=enemy.knockY=0;
  await app.elements.get('action-melee').dispatch('click');app.advance(.1);
  assert.equal(app.elements.get('combo-value').textContent,'3 / 3 · 重击！');
  app.send('keydown',{code:'Space'});app.advance(.1);
  assert.notEqual(app.elements.get('dash-value').textContent,'就绪');
  app.send('keydown',{code:'KeyP'});await app.elements.get('reset-btn').dispatch('click');
  assert.equal(app.elements.get('combo-value').textContent,'近战命中衔接');
  assert.equal(app.elements.get('dash-value').textContent,'就绪');
});

test('perfect dodge and energy rewards show feedback without flashing the damage screen', () => {
  const app=launch();app.send('keydown',{code:'Enter'});const game=app.game;
  game.spawnQueue.forEach(spawn=>{spawn.delay=1e6;});game.player.x=300;game.player.y=700;game.player.energy=20;
  const enemy=game.addEnemy(600,700);game.hitEnemy(enemy,1000);
  app.advance(.02);assert.ok(app.drawnText.includes('能量 +8'));
  game.projectiles.push({x:307,y:700,vx:0,vy:0,r:7,life:2,enemy:true,damage:12,hitIds:new Set()});
  app.send('keydown',{code:'Space'});app.advance(.03);
  assert.equal(game.player.hp,100);assert.ok(app.elements.get('toast').textContent.includes('精准闪避'));
  assert.ok(app.drawnText.includes('精准闪避'));assert.equal(app.damageFlashes.length,0);
  assert.ok(game.player.energy>40&&game.player.energy<41);
});

test('enemy charge labels, Boss rage HUD and wave rest countdown reflect simulation state', () => {
  const app=launch();app.send('keydown',{code:'Enter'});const game=app.game;
  game.spawnQueue.forEach(spawn=>{spawn.delay=1e6;});game.player.x=650;game.player.y=700;
  const enemy=game.addEnemy(410,700,'ranged');enemy.cooldown=0;
  app.advance(.12);assert.ok(app.drawnText.includes('远程怪 · 蓄力中'));
  app.send('keydown',{code:'KeyP'});const cast=JSON.stringify(enemy.shotCast);app.advance(2);
  assert.equal(JSON.stringify(enemy.shotCast),cast);app.send('keydown',{code:'KeyP'});
  game.enemies=[];game.spawnQueue=[];game.wave=3;app.advance(.1);
  assert.ok(app.elements.get('combat-tip').textContent.includes('3 秒后迎战 Boss'));
  app.advance(3);assert.equal(game.phase,'boss');
  game.hitEnemy(game.boss,700);app.advance(.1);
  assert.ok(app.elements.get('boss-skill').textContent.includes('第二阶段'));
  assert.ok(app.elements.get('boss-hud').classList.contains('enraged'));
  assert.ok(app.elements.get('wave-banner').children[0].textContent.includes('裂界暴走'));
});

test('Boss charge warning and active charge freeze under P, then restart clears them', async () => {
  const app=launch();app.send('keydown',{code:'Enter'});const game=app.game;
  game.spawnQueue=[];game.wave=3;game.startBoss();
  game.player.x=900;game.player.y=700;game.boss.x=300;game.boss.y=700;
  game.boss.nextSkill='charge';game.boss.skillCooldown=0;app.advance(.1);
  assert.ok(app.elements.get('boss-skill').textContent.includes('裂界突进'));
  assert.ok(app.chargeWarnings.some(rect=>rect.width>600&&rect.height===72));
  app.send('keydown',{code:'KeyP'});const warning=JSON.stringify(game.boss.cast);app.advance(2);
  assert.equal(JSON.stringify(game.boss.cast),warning);app.send('keydown',{code:'KeyP'});
  app.advance(.78);assert.ok(game.boss.charge);assert.ok(app.elements.get('boss-skill').textContent.includes('突进中'));
  app.send('keydown',{code:'KeyP'});const charging=JSON.stringify(game.boss);app.advance(2);
  assert.equal(JSON.stringify(game.boss),charging);
  await app.elements.get('reset-btn').dispatch('click');assert.equal(game.boss,null);assert.equal(game.wave,1);
});

test('selecting frost updates hero stats, skill costs and help; mixed inputs still share basic recovery', async () => {
  const app=launch();assert.ok(app.elements.get('overlay-content').innerHTML.includes('选择出战英雄'));
  await app.elements.get('hero-frost').dispatch('click');
  assert.equal(app.game.state,'ready');assert.equal(app.game.heroId,'frost');
  assert.equal(app.elements.get('hero-name').textContent,'霜语者');assert.equal(app.elements.get('hp-value').textContent,90);
  assert.equal(app.elements.get('hp-max').textContent,' / 90');assert.equal(app.elements.get('hp-bar').style.width,'100%');
  assert.equal(app.elements.get('skill-name-ranged').textContent,'碎霜晶核');assert.equal(app.elements.get('skill-cost-spin').textContent,'35 能量');
  app.send('keydown',{code:'KeyH'});assert.ok(app.elements.get('overlay-content').innerHTML.includes('Boss 只减速 15%'));
  assert.ok(!app.elements.get('overlay-content').innerHTML.includes('回旋刃风'));
  await app.elements.get('close-help').dispatch('click');assert.ok(app.elements.get('overlay-content').innerHTML.includes('寒霜领域'));
  app.send('keydown',{code:'Enter'});app.game.spawnQueue.forEach(spawn=>{spawn.delay=1e9;});
  app.game.player.energy=34;await app.elements.get('action-spin').dispatch('click');
  assert.equal(app.game.cooldowns.spin,0);assert.ok(app.elements.get('toast').textContent.includes('35'));
  const attacks=[],present=app.game.onEvent;app.game.onEvent=e=>{if(e.type==='attack')attacks.push(e.name);present(e);};
  app.send('keydown',{code:'KeyJ'});app.advance(.02);app.send('keyup',{code:'KeyJ'});
  await app.elements.get('arena').dispatch('pointerdown',{pointerType:'mouse',button:2,clientX:900,clientY:460});
  app.send('pointerup',{button:2});assert.deepEqual(attacks,['melee']);
  app.advance(.8);await app.elements.get('action-ranged').dispatch('click');assert.deepEqual(attacks,['melee','ranged']);
  assert.equal(app.game.projectiles[0].damage,20);assert.equal(app.game.projectiles[0].frost,true);
  app.game.hitPlayer(10);app.advance(.1);assert.equal(app.elements.get('hp-value').textContent,80);
  assert.ok(Number.parseFloat(app.elements.get('hp-bar').style.width)<90);
});

test('frost freeze visuals pause correctly, restarts retain the hero and change-hero returns to a clean selection', async () => {
  const app=launch();await app.elements.get('hero-frost').dispatch('click');await app.elements.get('start-btn').dispatch('click');
  app.game.spawnQueue.forEach(spawn=>{spawn.delay=1e9;});app.game.player.x=300;app.game.player.y=700;
  const enemy=app.game.addEnemy(410,700,'ranged');enemy.hp=enemy.maxHp=200;enemy.speed=0;enemy.cooldown=100;
  app.send('keydown',{code:'KeyQ'});app.advance(1.6);assert.ok(app.drawnText.includes('远程怪 · 冻结'));
  assert.equal(app.elements.get('skill-name-spin').textContent,'寒霜领域');
  app.send('keydown',{code:'KeyP'});const frozen=JSON.stringify(enemy);app.advance(2);assert.equal(JSON.stringify(enemy),frozen);
  await app.elements.get('reset-btn').dispatch('click');assert.equal(app.game.heroId,'frost');assert.equal(app.game.player.hp,90);
  assert.equal(app.game.enemies.length,0);assert.equal(app.game.cooldowns.spin,0);
  app.send('keydown',{code:'KeyP'});await app.elements.get('change-hero').dispatch('click');
  assert.equal(app.game.state,'ready');assert.equal(app.game.phase,'waves');assert.equal(app.game.wave,0);
  await app.elements.get('hero-wanderer').dispatch('click');assert.equal(app.elements.get('hero-name').textContent,'逐光者');
  assert.equal(app.elements.get('skill-name-spin').textContent,'回旋刃风');assert.equal(app.elements.get('skill-cost-spin').textContent,'30 能量');
  app.send('keydown',{code:'Enter'});assert.equal(app.game.player.hp,100);assert.equal(app.game.player.energy,100);
  app.game.score=432;app.game.hitPlayer(100);const best=app.elements.get('best-score').textContent;
  await app.elements.get('change-hero').dispatch('click');assert.equal(app.game.state,'ready');assert.equal(app.elements.get('best-score').textContent,best);
});

test('touch tutorial uses the selected frost abilities and retains the hero when entering battle', async () => {
  const app=launch({coarse:true});await app.elements.get('hero-frost').dispatch('click');await app.elements.get('training-btn').dispatch('click');
  const joystick=app.elements.get('joystick'),rect=joystick.getBoundingClientRect();
  await joystick.dispatch('pointerdown',{pointerId:8,clientX:rect.width/2+29,clientY:rect.height/2});
  app.advance(.75);await joystick.dispatch('pointerup',{pointerId:8});app.advance(.9);
  for(const [step,name] of ['melee','ranged','spin','nova'].entries()) {
    app.advance(.2);assert.equal(app.game.tutorial.step,step+1);
    assert.ok(app.elements.get('training-hint').textContent.includes(app.game.actions[name].label));
    await app.elements.get(`action-${name}`).dispatch('click');
    for(let i=0;i<120&&!app.game.tutorial.pending;i++)app.advance(1/60);
    assert.equal(app.game.tutorial.pending,true,name);app.advance(.9);
  }
  assert.equal(app.game.tutorial.done,true);await app.elements.get('tutorial-finish').dispatch('click');
  assert.equal(app.game.heroId,'frost');assert.equal(app.game.player.hp,90);assert.equal(app.game.player.energy,100);
  assert.equal(app.game.wave,1);assert.equal(app.elements.get('skill-name-nova').textContent,'冰晶扇');
});

test('frost hammer shows windup and recovery instead of a combo, and dash cancels its pending hit', async () => {
  const app=launch();await app.elements.get('hero-frost').dispatch('click');app.send('keydown',{code:'Enter'});
  const game=app.game;game.spawnQueue.forEach(spawn=>{spawn.delay=1e9;});game.player.x=300;game.player.y=700;
  const enemy=game.addEnemy(375,700);enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
  app.send('keydown',{code:'KeyJ'});app.advance(.1);app.send('keyup',{code:'KeyJ'});
  assert.equal(app.elements.get('skill-name-melee').textContent,'凝霜冰锤');
  assert.equal(app.elements.get('melee-mode-label').textContent,'冰锤重击');
  assert.equal(app.elements.get('combo-value').textContent,'凝冰中');assert.ok(app.drawnText.includes('凝冰'));
  assert.equal(enemy.hp,500);app.send('keydown',{code:'KeyP'});const remaining=game.meleeCast.remaining;
  app.advance(2);assert.equal(game.meleeCast.remaining,remaining);assert.equal(enemy.hp,500);
  app.send('keydown',{code:'KeyP'});app.advance(.2);assert.equal(enemy.hp,448);
  assert.equal(app.elements.get('combo-value').textContent,'恢复中');assert.ok(app.drawnText.includes('52'));
  app.advance(.6);enemy.x=375;enemy.y=700;
  await app.elements.get('action-melee').dispatch('click');assert.ok(game.meleeCast);
  app.send('keydown',{code:'Space'});assert.equal(game.meleeCast,null);app.advance(.3);assert.equal(enemy.hp,448);
  app.send('keydown',{code:'KeyH'});assert.ok(app.elements.get('overlay-content').innerHTML.includes('无三连击'));
});

test('frost ranged splitting and following field expose distinct labels, pulse counters and frozen pause state', async () => {
  const app=launch();await app.elements.get('hero-frost').dispatch('click');app.send('keydown',{code:'Enter'});
  const game=app.game;game.spawnQueue.forEach(spawn=>{spawn.delay=1e9;});game.player.x=300;game.player.y=700;
  await app.elements.get('action-ranged').dispatch('click');app.advance(.62);
  assert.equal(app.elements.get('skill-name-ranged').textContent,'碎霜晶核');assert.equal(game.projectiles.length,3);
  assert.ok(game.projectiles.every(shot=>shot.shard));
  await app.elements.get('action-spin').dispatch('click');app.advance(.55);
  assert.equal(app.elements.get('skill-name-spin').textContent,'寒霜领域');
  assert.ok(app.elements.get('skill-desc-spin').textContent.includes('1/6 脉冲'));
  assert.ok(app.drawnText.some(text=>text.startsWith('寒霜领域 · ')));
  app.send('keydown',{code:'KeyD'});app.advance(.1);app.send('keyup',{code:'KeyD'});
  assert.equal(game.frostField.x,game.player.x);
  app.send('keydown',{code:'KeyP'});const field=JSON.stringify(game.frostField),description=app.elements.get('skill-desc-spin').textContent;
  app.advance(3);assert.equal(JSON.stringify(game.frostField),field);assert.equal(app.elements.get('skill-desc-spin').textContent,description);
  await app.elements.get('change-hero').dispatch('click');assert.equal(game.frostField,null);assert.equal(game.projectiles.length,0);
  await app.elements.get('hero-wanderer').dispatch('click');assert.equal(app.elements.get('skill-name-ranged').textContent,'星芒弹');
  assert.equal(app.elements.get('skill-name-spin').textContent,'回旋刃风');
});

test('phase-two double barrage exposes a delayed ground warning and freezes it under P', () => {
  const app=launch();app.send('keydown',{code:'Enter'});const game=app.game;
  game.spawnQueue=[];game.wave=3;game.startBoss();const boss=game.boss;
  boss.x=400;boss.y=700;game.player.x=1100;game.player.y=700;
  game.hitEnemy(boss,601);boss.nextSkill='barrage';boss.skillCooldown=0;
  const volleys=[],present=game.onEvent;game.onEvent=e=>{if(e.type==='bossSkill'&&e.name==='barrage')volleys.push(e);present(e);};
  app.advance(1);assert.equal(volleys.length,1);assert.equal(boss.pending.length,1);
  assert.ok(app.drawnText.some(text=>text.startsWith('第二环弹幕 · ')));
  assert.ok(app.elements.get('boss-skill').textContent.includes('第二环弹幕'));
  app.send('keydown',{code:'KeyP'});const pending=JSON.stringify(boss.pending);app.advance(3);
  assert.equal(JSON.stringify(boss.pending),pending);app.send('keydown',{code:'KeyP'});
  app.advance(.6);assert.equal(volleys.length,2);assert.equal(boss.pending.length,0);
});

test('phase-two chain and echo warnings identify the follow-up, and restart or defeat clears them', async () => {
  const app=launch();app.send('keydown',{code:'Enter'});const game=app.game;
  game.spawnQueue=[];game.wave=3;game.startBoss();const boss=game.boss;
  boss.x=300;boss.y=700;game.player.x=900;game.player.y=700;
  game.hitEnemy(boss,601);boss.nextSkill='charge';boss.skillCooldown=0;
  app.advance(1.72);assert.equal(boss.cast.chain,2);
  assert.ok(app.elements.get('boss-skill').textContent.includes('裂界连突 2/2'));
  app.send('keydown',{code:'KeyP'});await app.elements.get('reset-btn').dispatch('click');
  assert.equal(game.boss,null);assert.equal(game.wave,1);
  game.spawnQueue=[];game.wave=3;game.startBoss();const next=game.boss;
  next.x=400;next.y=700;game.player.x=530;game.player.y=700;
  game.hitEnemy(next,601);next.speed=0;next.cooldown=100;next.nextSkill='slam';next.skillCooldown=0;
  app.advance(1);assert.equal(next.pending[0].name,'echo');
  assert.ok(app.drawnText.some(text=>text.startsWith('裂地追爆 · ')));
  assert.ok(app.elements.get('boss-skill').textContent.includes('裂地追爆'));
  game.player.invulnerable=0;game.hitPlayer(100);
  assert.equal(game.state,'dead');assert.equal(next.pending.length,0);assert.equal(next.cast,null);assert.equal(next.charge,null);
});
