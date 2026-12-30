import assert from 'node:assert/strict';
import { writeFileSync, readFileSync } from 'node:fs';
import { loadGame } from './vm-harness.mjs';
import { damageFor } from './expectations.mjs';

const results = [];
function test(name, fn) { try { fn(); results.push({ name, pass: true }); console.log('PASS ' + name); } catch (error) { results.push({ name, pass: false, error: error.stack }); console.log('FAIL ' + name + ': ' + error.message); } }
function setup() {
  const game = loadGame(); game.api.start(42);
  const s = game.api.state; s.enemies = []; s.pickups = []; s.wave = 0; s.player.invulnerableUntil = 1e9;
  return game;
}
const target = (api, x, y, type = 'melee', props = {}) => api.debug.spawnEnemy(type, x, y, { hp: 1000, maxHp: 1000, speed: 0, nextAttack: 1e9, nextSkill: 1e9, nextBurst: 1e9, ...props });
const distance = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);

test('initial menu stays frozen until actual confirmed new-game buttons', () => {
  const g = loadGame(); assert.equal(g.api.state.mode, 'menu');
  const before = JSON.stringify(g.api.getState()); g.api.step(20); assert.equal(JSON.stringify(g.api.getState()), before);
  g.events('newGameButton', 'click'); assert.equal(g.api.getUI().confirmNew,true); g.events('confirmNewGameButton', 'click'); assert.equal(g.api.state.mode, 'playing'); assert.equal(g.api.state.wave, 1); assert.equal(g.api.state.enemies.length, 4);
});
test('movement, diagonal normalization, central wall and boundary collision', () => {
  const { api } = setup(); const p = api.state.player;
  api.actions.move(1, 1); const start = { ...p }; api.step(.2); assert.ok(Math.abs(distance(p, start) - 45) < .01);
  api.debug.setPlayer({ x: 380, y: 350 }); api.actions.move(1, 0); api.step(2); assert.ok(p.x <= 413.001 && p.x >= 408);
  api.debug.setPlayer({ x: 50, y: 60 }); api.actions.move(-1, -1); api.step(2); assert.ok(p.x >= 24 + p.r && p.y >= 24 + p.r);
});
test('melee frontal cone and cooldown', () => {
  const { api } = setup(); const front = target(api, 240, 350); const back = target(api, 80, 350);
  api.actions.aim(400, 350); assert.equal(api.actions.melee(), true); assert.equal(front.hp, 1000-damageFor(api,'melee')); assert.equal(back.hp, 1000); assert.equal(api.actions.melee(), false);
  api.step(.33); assert.equal(api.actions.melee(), true); assert.equal(front.hp, 1000-2*damageFor(api,'melee'));
});
test('ranged projectile hits target and stops at walls', () => {
  const { api } = setup(); const e = target(api, 350, 350); api.actions.aim(350, 350); api.actions.ranged(); api.step(.35); assert.equal(e.hp, 1000-damageFor(api,'ranged'));
  api.state.enemies = []; api.debug.setPlayer({ x: 380, y: 350 }); const blocked = target(api, 750, 350); api.actions.aim(750, 350); api.step(.4); api.actions.ranged(); api.step(1); assert.equal(blocked.hp, 1000); assert.equal(api.state.projectiles.length, 0);
});
test('whirlwind radial hits and obstruction', () => {
  const { api } = setup(); const a = target(api, 245, 350); const b = target(api, 80, 350); api.actions.whirlwind(); assert.equal(a.hp, 1000-damageFor(api,'whirlwind')); assert.equal(b.hp, 1000-damageFor(api,'whirlwind')); assert.equal(api.actions.whirlwind(), false);
  api.restart(42); api.state.enemies = []; api.state.wave = 0; api.debug.setPlayer({ x: 190, y: 177 }); const hidden = target(api, 335, 177); api.actions.whirlwind(); assert.equal(hidden.hp, 1000);
});
test('pierce passes through two targets, hits each once', () => {
  const { api } = setup(); const a = target(api, 265, 350); const b = target(api, 350, 350); api.actions.aim(400, 350); assert.equal(api.actions.pierce(), true); api.step(.35); assert.equal(a.hp, 1000-damageFor(api,'pierce')); assert.equal(b.hp, 1000-damageFor(api,'pierce')); assert.equal(api.actions.pierce(), false);
});
test('dash blocks damage and cannot tunnel through central wall', () => {
  const { api } = setup(); api.debug.setPlayer({ x: 380, y: 350, invulnerableUntil: 0 }); api.actions.move(1, 0); api.actions.dash(); assert.equal(api.debug.damagePlayer(100), false); api.step(.2); assert.ok(api.state.player.x <= 413.001); assert.equal(api.state.player.hp, 160);
});
test('probabilistic health drops and automatic healing capped at max HP', () => {
  const { api } = setup(); for (let i = 0; i < 100; i++) { const e = target(api, 1000, 100); api.debug.damageEnemy(e.id, 10000); }
  assert.ok(api.state.pickups.length > 0 && api.state.pickups.length < 100);
  const item = api.state.pickups[0]; api.debug.setPlayer({ x: item.x, y: item.y, hp: 150 }); api.step(.01); assert.equal(api.state.player.hp, 160); assert.ok(!api.state.pickups.some(x => x.id === item.id));
});
test('melee pursuit reaches and attacks player', () => {
  const { api } = setup(); api.debug.setPlayer({ x: 160, y: 350, invulnerableUntil: 0 }); const e = target(api, 360, 350, 'melee', { speed: 119, nextAttack: 0 }); api.step(2); assert.ok(distance(e, api.state.player) < 60); assert.ok(api.state.player.hp < 160);
});
test('ranged AI keeps distance, retreats and shoots', () => {
  const { api } = setup(); api.debug.setPlayer({ x: 160, y: 100 }); const e = target(api, 260, 100, 'ranged', { speed: 108, nextAttack: 0 }); api.step(2); const d = distance(e, api.state.player); assert.ok(d >= 204 && d <= 292, String(d)); assert.ok(e.nextAttack > 2); 
  e.x = 550; e.y = 100; e.spawnX = 550; api.step(1.5); assert.ok(distance(e, api.state.player) <= 292);
});
test('disengaged enemy returns home, heals and can reengage', () => {
  const { api } = setup(); api.debug.setPlayer({ x: 100, y: 600 }); const e = target(api, 850, 100, 'melee', { speed: 119, hp: 100, maxHp: 200, spawnX: 1000, spawnY: 100 }); api.step(2); assert.ok(distance(e, { x: 1000, y: 100 }) < 11); assert.ok(e.hp > 160); assert.equal(e.mode, 'guard');
  api.debug.setPlayer({ x: 850, y: 100 }); api.step(.1); assert.equal(e.mode, 'chase');
});
test('AI routes around central obstacle without entering walls', () => {
  const { api } = setup(); api.debug.setPlayer({ x: 780, y: 350 }); const e = target(api, 380, 350, 'melee', { speed: 119 }); let wentAround = false;
  for (let i = 0; i < 720; i++) { api.step(1/60); if (e.y < 231 || e.y > 469) wentAround = true; for (const o of api.state.obstacles) assert.equal(api.debug.circleRect(e.x, e.y, e.r, o), false); }
  assert.ok(wentAround); assert.ok(distance(e, api.state.player) < 75, `distance ${distance(e, api.state.player)}`);
});
test('three waves increase count/HP; Boss victory and reset', () => {
  const { api } = loadGame(); api.start(42); api.state.player.invulnerableUntil = 1e9; const rows = [];
  for (let wave = 1; wave <= 3; wave++) {
    assert.equal(api.state.wave, wave); rows.push({ count: api.state.enemies.length, hp: api.state.enemies.find(e => e.type === 'melee').maxHp });
    for (const e of [...api.state.enemies]) api.debug.damageEnemy(e.id, 10000); api.step(2.3);
  }
  assert.deepEqual(rows.map(x => x.count), [4, 6, 8]); assert.ok(rows[0].hp < rows[1].hp && rows[1].hp < rows[2].hp); assert.equal(api.state.wave, 4);
  const boss = api.state.enemies.find(e => e.type === 'boss'); assert.ok(boss); api.debug.damageEnemy(boss.id, 10000); assert.equal(api.state.mode, 'bossDying'); api.step(1.51); assert.equal(api.state.mode, 'victory');
  const frozen = JSON.stringify(api.getState()); api.step(20); assert.equal(JSON.stringify(api.getState()), frozen); api.restart(42); assert.equal(api.state.mode, 'playing'); assert.equal(api.state.wave, 1); assert.equal(api.state.time, 0); assert.equal(api.state.kills, 0);
});
test('defeat freezes simulation and actual restart button resets', () => {
  const g = setup(); g.api.state.player.invulnerableUntil = 0; g.api.debug.damagePlayer(999); assert.equal(g.api.state.mode, 'defeat');
  const before = JSON.stringify(g.api.getState()); g.api.step(10); assert.equal(JSON.stringify(g.api.getState()), before); g.events('primaryButton', 'click'); assert.equal(g.api.state.mode, 'playing'); assert.equal(g.api.state.player.hp, 160);
});
test('hit feedback creates damage text and red flash; fifth hit crits', () => {
  const { api } = setup(); const e = target(api, 300, 350); for (let i = 0; i < 5; i++) api.debug.damageEnemy(e.id, 10); assert.ok(api.state.texts.some(t => t.big && t.text.includes('暴击'))); assert.ok(e.flashUntil > api.state.time);
  api.state.player.invulnerableUntil = 0; api.debug.damagePlayer(13); assert.ok(api.state.screenFlashUntil > api.state.time); assert.ok(api.state.player.flashUntil > api.state.time); assert.ok(api.state.texts.some(t => t.color === '#ff6b8f' && t.text.includes('13')));
});
test('pause freezes all state, rejects attacks and restart resets cooldowns/effects', () => {
  const { api } = setup(); api.actions.ranged(); api.actions.whirlwind(); api.state.warnings.push({ id: 999, x: 160, y: 350, r: 98, born: 0, detonateAt: .5, damage: 30 }); api.actions.move(1, 0); api.togglePause();
  const before = JSON.stringify(api.getState()); api.step(100); assert.equal(api.actions.melee(), false); assert.equal(api.actions.pierce(), false); assert.equal(JSON.stringify(api.getState()), before);
  api.restart(42); assert.equal(api.state.time, 0); assert.equal(api.state.mode, 'playing'); assert.equal(api.state.player.cooldowns.whirlwind, 0); assert.equal(api.state.warnings.length, 0); assert.equal(api.state.projectiles.length, 0); assert.equal(api.state.effects.length, 0);
});
test('P hold repeat does not oscillate; blur automatically pauses', () => {
  const g = setup(); g.events('window', 'keydown', { code: 'KeyP', repeat: false }); assert.equal(g.api.state.mode, 'paused');
  for (let i = 0; i < 5; i++) g.events('window', 'keydown', { code: 'KeyP', repeat: true }); assert.equal(g.api.state.mode, 'paused');
  g.events('window', 'keyup', { code: 'KeyP' }); g.events('window', 'keydown', { code: 'KeyP', repeat: false }); assert.equal(g.api.state.mode, 'playing'); g.events('window', 'blur'); assert.equal(g.api.state.mode, 'paused');
});
test('mouse maps resized canvas coordinates to world aim', () => {
  const g = setup(); g.elements.get('game').rect = { left: 100, top: 80, width: 560, height: 350 };
  g.events('game', 'pointermove', { clientX: 100 + 80, clientY: 80 + 125 }); assert.ok(Math.abs(g.api.state.player.aim + Math.PI / 2) < .001);
  g.events('window', 'resize'); g.frame(16.7);
});
test('same seed and input replay produce exactly identical snapshots', () => {
  function replay() { const { api } = loadGame(); api.start(8675309); api.actions.move(1, 0); api.actions.aim(900, 350); for (let i = 0; i < 60; i++) { if (i % 22 === 0) api.actions.ranged(); api.step(1/60); } return JSON.stringify(api.getState()); }
  assert.equal(replay(), replay());
});

test('wave-three fallback spawn points never overlap (QA-002)', () => {
  const { api } = setup(); api.debug.setPlayer({ x: 1000, y: 590 }); api.debug.spawnWave(3); api.step(2);
  for (let i = 0; i < api.state.enemies.length; i++) for (let j = i + 1; j < api.state.enemies.length; j++) assert.ok(distance(api.state.enemies[i], api.state.enemies[j]) > 1, `enemies ${i}/${j} duplicate spawn`);
});
test('Boss spawn provides one second before contact damage', () => {
  const { api } = setup(); api.debug.setPlayer({ x: 950, y: 150, hp: 160, invulnerableUntil: 0 }); api.debug.spawnWave(4); api.step(1); assert.equal(api.state.player.hp, 160); api.step(.2); assert.equal(api.state.player.hp, 139);
});
test('actual abilities complete all waves and Boss without debug cheats', () => {
  const { api } = loadGame(); api.start(42);
  const corners = [[160,100],[960,100],[960,600],[160,600]]; let corner = 0;
  for (let i = 0; i < 60 * 180 && ['playing','bossDying'].includes(api.state.mode); i++) {
    const s = api.state, p = s.player, goal = corners[corner];
    if (Math.hypot(p.x-goal[0],p.y-goal[1]) < 30) corner = (corner+1) % corners.length;
    api.actions.move(goal[0]-p.x, goal[1]-p.y);
    const e = s.enemies.filter(e => e.hp > 0).sort((a,b) => distance(a,p)-distance(b,p))[0];
    if (e) { api.actions.aim(e.x,e.y); api.actions.ranged(); api.actions.pierce(); api.actions.melee(); api.actions.whirlwind(); }
    api.step(1/60);
  }
  assert.equal(api.state.mode, 'victory'); assert.equal(api.state.wave, 4); assert.equal(api.state.kills, 19); assert.ok(api.state.player.hp > 0);
});
test('natural enemy attacks cause defeat with no debug damage', () => {
  const { api } = loadGame(); api.start(42); api.step(120); assert.equal(api.state.mode, 'defeat'); assert.equal(api.state.player.hp, 0);
});
test('pause/resume clears held inputs; hidden document pauses', () => {
  const g = setup(); g.events('window','keydown',{code:'KeyD',repeat:false}); g.api.step(.1); g.api.togglePause(); const x = g.api.state.player.x;
  g.api.togglePause(); g.api.step(.1); assert.equal(g.api.state.player.x,x); g.document.hidden = true; g.events('document','visibilitychange'); assert.equal(g.api.state.mode,'paused');
});
test('AI escapes a valid tight corner start (QA-001 regression)', () => {
  const { api } = setup(); api.debug.setPlayer({ x: 780, y: 350 });
  const e = target(api, 424.8948, 231.6761, 'melee', { speed: 119 });
  api.step(12); assert.ok(distance(e, api.state.player) < 75, `distance ${distance(e,api.state.player)}`);
});
test('full HP does not consume a health pickup', () => {
  const { api } = setup(); const p = api.state.player; api.state.pickups.push({ id: 999, x: p.x, y: p.y, r: 12, heal: 32, born: 0, expiresAt: 22 });
  api.step(.1); assert.equal(api.state.pickups.length,1); api.debug.setPlayer({hp:100}); api.step(.1); assert.equal(api.state.player.hp,132); assert.equal(api.state.pickups.length,0);
});
test('tutorial visibility follows state with explicit hidden CSS (QA-003 static/DOM)', () => {
  const g = loadGame(); assert.equal(g.elements.get('tutorialGrid').hidden,true); g.api.openTutorial(); assert.equal(g.elements.get('tutorialGrid').hidden,false); g.api.closeTutorial(); g.api.start(42); assert.equal(g.elements.get('tutorialGrid').hidden,true); g.api.togglePause(); assert.equal(g.elements.get('tutorialGrid').hidden,true);
  const css = readFileSync(new URL('../dist/styles.css', import.meta.url),'utf8'); assert.match(css,/\[hidden\]\s*\{\s*display:\s*none\s*!important\s*;/);
});
test('AI escapes legal position 0.5px from flat wall (QA-001 regression)', () => {
  const { api } = setup(); api.debug.setPlayer({ x: 780, y: 350 });
  const e = target(api, 410.5, 350, 'melee', { speed: 119 });
  api.step(12); assert.ok(distance(e, api.state.player) < 75, `distance ${distance(e,api.state.player)}`);
});
test('pause snapshot stays frozen through RAF and pointer events; visible reset works', () => {
  const g = setup(); g.api.actions.ranged(); g.api.togglePause(); const snapshot = JSON.stringify(g.api.getState());
  g.events('game','pointermove',{clientX:600,clientY:100}); g.frame(10000); g.frame(20000); assert.equal(JSON.stringify(g.api.getState()),snapshot);
  assert.equal(g.elements.get('restartButton').hidden,false); g.events('restartButton','click'); assert.equal(g.api.state.mode,'playing'); assert.equal(g.api.state.time,0); assert.equal(g.api.state.projectiles.length,0);
});
const summary = { environment: 'Node VM + DOM/Canvas stub (not a real browser or human play)', total: results.length, passed: results.filter(x => x.pass).length, failed: results.filter(x => !x.pass).length, results };
writeFileSync(new URL('./results.json', import.meta.url), JSON.stringify(summary, null, 2));
console.log(JSON.stringify({ total: summary.total, passed: summary.passed, failed: summary.failed }));
if (summary.failed) process.exitCode = 1;









