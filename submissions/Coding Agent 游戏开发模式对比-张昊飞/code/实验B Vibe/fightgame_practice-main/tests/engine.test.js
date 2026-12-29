'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { Arena, WAVES, WALLS, HEROES, FROST, TYPES, ENEMY_AI, BOSS, BOSS_SKILLS, BOSS_RAGE, COMBAT, HEALTH_PACK, TUTORIAL_STEPS, distance, circleRect, segmentRect } = require('../engine.js');

function seeded() {
  let seed = 86420;
  return () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
}
function arena() {
  const game = new Arena(seeded());
  game.state = 'running'; game.wave = 1;
  game.spawnQueue = [{ x: 100, y: 100, type: 'melee', delay: 1e9 }];
  return game;
}
function run(game, seconds, input = {}) {
  for (let i = 0; i < Math.ceil(seconds * 120); i++) game.update(1 / 120, input);
}

function bossArena() {
  const game = arena(); game.spawnQueue = []; game.wave = WAVES.length;
  assert.equal(game.startBoss(), true);
  return game;
}

test('player moves freely; diagonal speed equals cardinal speed', () => {
  const a = arena(), b = arena();
  a.player.x = b.player.x = 200; a.player.y = b.player.y = 650;
  run(a, .4, { moveX: 1 }); run(b, .4, { moveX: 1, moveY: -1 });
  assert.ok(Math.abs(distance(a.player, { x: 200, y: 650 }) - 98) < .01);
  assert.ok(Math.abs(distance(a.player, { x: 200, y: 650 }) - distance(b.player, { x: 200, y: 650 })) < .01);
});

test('solid walls and map boundaries block movement, including a dash', () => {
  const game = arena();
  game.player.x = 720; game.player.y = 650;
  run(game, 2, { moveY: -1 });
  assert.ok(game.player.y >= 612);
  assert.ok(!WALLS.some(w => circleRect(game.player.x, game.player.y, game.player.r, w)));
  game.dash(0, -1); run(game, .2);
  assert.ok(game.player.y >= 612);
  game.player.x = 100; game.player.y = 100;
  run(game, 3, { moveX: -1, moveY: -1 });
  assert.ok(game.player.x >= 72 && game.player.y >= 72);
});

test('melee is directional, respects range, and cannot hit twice during cooldown', () => {
  const game = arena(); game.player.x = 300; game.player.y = 700; game.player.angle = 0;
  const front = game.addEnemy(375, 700), back = game.addEnemy(225, 700), far = game.addEnemy(450, 700);
  assert.equal(game.action('melee'), true);
  assert.equal(front.hp, 24); assert.equal(back.hp, 58); assert.equal(far.hp, 58);
  assert.equal(game.action('melee'), false); assert.equal(front.hp, 24);
});

test('melee and ranged share a recovery window in either attack order', () => {
  for (const [first, second] of [['melee', 'ranged'], ['ranged', 'melee']]) {
    const game = arena(), attacks = [];
    game.onEvent = event => { if (event.type === 'attack') attacks.push(event.name); };
    assert.equal(game.action(first), true);
    assert.equal(game.action(second), false);
    assert.deepEqual(attacks, [first]);
    run(game, .2); assert.equal(game.action(second), false);
    run(game, .15); assert.equal(game.action(second), true);
    assert.equal(game.action(first), false);
    assert.deepEqual(attacks, [first, second]);
    game.start(); assert.equal(game.cooldowns.melee, 0); assert.equal(game.cooldowns.ranged, 0);
  }
});

test('holding both basic attacks never fires two attacks in one recovery window', () => {
  for (const actions of [new Set(['melee', 'ranged']), new Set(['ranged', 'melee'])]) {
    const game = arena(), attacks = [];
    game.onEvent = event => { if (event.type === 'attack') attacks.push({ name: event.name, time: game.elapsed }); };
    run(game, 1.2, { actions });
    assert.ok(attacks.length >= 3);
    for (let i = 1; i < attacks.length; i++) {
      const cooldown = attacks[i - 1].name === 'melee' ? .34 : .32;
      assert.ok(attacks[i].time - attacks[i - 1].time >= cooldown - 1e-8);
    }
  }
});

test('spin hits enemies around the player but never through a wall', () => {
  const game = arena(); game.player.x = 720; game.player.y = 490;
  const visible = game.addEnemy(650, 450), covered = game.addEnemy(720, 625);
  assert.equal(game.action('spin'), true);
  assert.ok(visible.hp <= 0); assert.equal(covered.hp, 58);
  assert.equal(game.player.energy, 78); assert.equal(game.cooldowns.spin, 4);
});

test('ranged normal attack damages its target and is consumed on contact', () => {
  const game = arena(); game.player.x = 220; game.player.y = 700; game.player.angle = 0;
  const target = game.addEnemy(380, 700); target.speed = 0;
  game.action('ranged'); run(game, .4);
  assert.equal(target.hp, 32); assert.equal(game.projectiles.length, 0);
});

test('fast friendly and hostile projectiles are blocked by cover', () => {
  for (const action of ['ranged', 'nova']) {
    const game = arena(); game.player.x = 720; game.player.y = 650; game.player.angle = -Math.PI / 2;
    const target = game.addEnemy(720, 230); target.speed = 0;
    game.action(action); run(game, .6);
    assert.equal(target.hp, 58); assert.equal(game.projectiles.length, 0);
  }
  const game = arena(); game.player.x = 720; game.player.y = 650;
  game.projectiles.push({ x: 720, y: 240, r: 7, vx: 0, vy: 3000, life: 2, damage: 12, enemy: true });
  game.update(.2);
  assert.equal(game.player.hp, 100); assert.equal(game.projectiles.length, 0);
});

test('nova pierces multiple enemies but damages each enemy only once', () => {
  const game = arena(); game.player.x = 220; game.player.y = 700; game.player.angle = 0;
  const a = game.addEnemy(350, 700, 'ranged'), b = game.addEnemy(460, 700, 'ranged'); a.speed = b.speed = 0;
  a.hp = a.maxHp = b.hp = b.maxHp = 155;
  game.action('nova'); run(game, .6);
  assert.equal(a.hp, 45); assert.equal(b.hp, 45); assert.equal(game.player.energy > 55, true);
});

test('skills require energy, cooldown recovers, and energy regenerates', () => {
  const game = arena(); game.player.energy = 29;
  assert.equal(game.action('spin'), false); assert.equal(game.cooldowns.spin, 0);
  run(game, .2); assert.equal(game.action('spin'), true);
  assert.equal(game.action('spin'), false);
  run(game, 4.1); assert.equal(game.cooldowns.spin, 0); assert.equal(game.action('spin'), true);
});

test('both enemy types navigate around central cover without entering it', () => {
  for (const type of Object.keys(TYPES)) {
    const game = arena(); game.player.hp = 10000; game.player.x = 720; game.player.y = 710;
    const enemy = game.addEnemy(720, 180, type);
    const initial = distance(enemy, game.player);
    for (let i = 0; i < 120 * 16; i++) {
      game.update(1 / 120);
      assert.ok(!WALLS.some(w => circleRect(enemy.x, enemy.y, enemy.r, w)), `${type} entered cover`);
    }
    assert.ok(distance(enemy, game.player) < (type === 'ranged' ? 300 : 70), `${type} stuck at ${enemy.x}, ${enemy.y}; started ${initial} away`);
  }
});

test('every enemy can path from inside the ruins to an outside target', () => {
  for (const type of Object.keys(TYPES)) {
    const game = arena(); game.player.hp = 10000; game.player.x = 1100; game.player.y = 200;
    const enemy = game.addEnemy(720, 440, type);
    run(game, 18);
    assert.ok(distance(enemy, game.player) < (type === 'ranged' ? 300 : 70), `${type} could not leave central ruins`);
  }
});

test('only melee and ranged enemy types are spawned in every wave', () => {
  assert.deepEqual(Object.keys(TYPES).sort(), ['melee', 'ranged']);
  const game = new Arena(seeded()); game.start();
  for (let wave = 1; wave <= WAVES.length; wave++) {
    assert.deepEqual([...new Set(game.spawnQueue.map(spawn => spawn.type))].sort(), ['melee', 'ranged']);
    if (wave < WAVES.length) { game.spawnQueue = []; game.startWave(); }
  }
});

test('melee enemies pursue and deal contact damage without shooting', () => {
  const game = arena(); game.player.x = 500; game.player.y = 700;
  const enemy = game.addEnemy(300, 700, 'melee'); enemy.cooldown = 0;
  run(game, 1); assert.equal(enemy.state, 'combat'); assert.ok(enemy.x > 400);
  run(game, 1); assert.ok(game.player.hp < 100);
  assert.equal(game.projectiles.filter(shot => shot.enemy).length, 0);
});

test('ranged enemies approach, hold or retreat to maintain their firing distance', () => {
  for (const initialDistance of [120, 240, 380]) {
    const game = arena(); game.player.x = 650; game.player.y = 700;
    const enemy = game.addEnemy(650 - initialDistance, 700, 'ranged');
    enemy.cooldown = 100;
    run(game, 2);
    const d = distance(enemy, game.player);
    assert.ok(d >= ENEMY_AI.minRange - 1 && d <= ENEMY_AI.maxRange + 1, `distance ${d}`);
    if (initialDistance === 240) assert.equal(enemy.x, 410);
    assert.equal(enemy.state, 'combat');
  }
});

test('ranged enemies fire aimed bullets at intervals and cannot fire through walls', () => {
  const game = arena(); game.player.x = 650; game.player.y = 700; game.player.hp = 10000;
  const shots = []; game.onEvent = event => { if (event.type === 'enemyShot') shots.push(game.elapsed); };
  const enemy = game.addEnemy(410, 700, 'ranged'); enemy.cooldown = 0;
  game.update(1 / 120);
  assert.equal(shots.length, 0); assert.ok(enemy.shotCast);
  run(game, COMBAT.rangedWindup + .01);
  assert.equal(shots.length, 1); assert.ok(game.projectiles[0].vx > 0);
  assert.ok(Math.abs(game.projectiles[0].vy) < .001);
  run(game, 5); assert.ok(shots.length >= 3);
  for (let i = 1; i < shots.length; i++) assert.ok(shots[i] - shots[i - 1] >= ENEMY_AI.shotCooldown - 1e-8);

  const covered = arena(); covered.player.x = 720; covered.player.y = 650;
  const behindWall = covered.addEnemy(720, 240, 'ranged'); behindWall.speed = 0; behindWall.cooldown = 0;
  run(covered, 1); assert.equal(behindWall.state, 'combat'); assert.equal(covered.projectiles.length, 0);
});

test('enemies outside their sight radius stay at spawn; crossing the boundary engages them', () => {
  for (const type of Object.keys(TYPES)) {
    const game = arena(); game.player.x = 200 + ENEMY_AI.sightRange + 1; game.player.y = 700;
    const enemy = game.addEnemy(200, 700, type); enemy.cooldown = 0;
    run(game, .2); assert.equal(enemy.state, 'idle'); assert.equal(enemy.x, 200);
    assert.equal(game.projectiles.length, 0);
    game.player.x = 200 + ENEMY_AI.sightRange;
    game.update(1 / 120); assert.equal(enemy.state, 'combat'); assert.ok(enemy.x > 200);
  }
});

test('losing sight sends both types home without attacking, then restores health', () => {
  for (const type of Object.keys(TYPES)) {
    const game = arena(); game.player.x = 1368; game.player.y = 700;
    const enemy = game.addEnemy(200, 700, type); enemy.x = 300; enemy.hp = 20; enemy.cooldown = 0; enemy.state = 'combat';
    game.update(1 / 120);
    assert.equal(enemy.state, 'returning'); assert.ok(enemy.x < 300); assert.equal(enemy.hp, 20);
    assert.equal(game.projectiles.length, 0);
    run(game, 10);
    assert.equal(enemy.x, enemy.spawnX); assert.equal(enemy.y, enemy.spawnY);
    assert.equal(enemy.hp, enemy.maxHp); assert.equal(enemy.state, 'idle');
    assert.equal(game.player.hp, 100); assert.equal(game.projectiles.length, 0);
  }
});

test('running beyond sight during combat triggers return-to-spawn', () => {
  const game = arena(); game.player.x = 960; game.player.y = 700;
  const enemy = game.addEnemy(100, 700, 'melee'); enemy.hp = 20;
  run(game, .1); assert.equal(enemy.state, 'combat');
  game.dash(1,0);
  for (let i = 0; i < 3 * 120 && enemy.state === 'combat'; i++) game.update(1 / 120, { moveX: 1 });
  assert.equal(enemy.state, 'returning');
  assert.ok(distance(enemy, game.player) > enemy.loseSightRange);
  run(game, 8); assert.equal(enemy.x, 100); assert.equal(enemy.hp, enemy.maxHp);
});

test('return-to-spawn navigates around central cover for both enemy types', () => {
  for (const type of Object.keys(TYPES)) {
    const game = arena(); game.player.x = 90; game.player.y = 710;
    const enemy = game.addEnemy(900, 200, type); enemy.x = 720; enemy.y = 710; enemy.hp = 20;
    // Isolate return-path navigation while the player stays outside detection.
    enemy.sightRange = enemy.loseSightRange = 600;
    let returned = false;
    for (let i = 0; i < 120 * 15; i++) {
      game.update(1 / 120);
      assert.ok(!WALLS.some(wall => circleRect(enemy.x, enemy.y, enemy.r, wall)));
      if (enemy.state === 'returning') returned = true;
    }
    assert.equal(returned, true); assert.equal(enemy.x, 900); assert.equal(enemy.y, 200);
    assert.equal(enemy.hp, enemy.maxHp);
  }
});

test('home regeneration is gradual, capped, and frozen while paused', () => {
  for (const type of Object.keys(TYPES)) {
    const game = arena(); game.player.x = 1200; game.player.y = 700;
    const enemy = game.addEnemy(200, 700, type); enemy.hp = 20;
    run(game, 1);
    assert.equal(enemy.state, 'healing');
    assert.ok(Math.abs(enemy.hp - (20 + enemy.maxHp * ENEMY_AI.healRate)) < 1e-8);
    const hp = enemy.hp; game.state = 'paused'; run(game, 2); assert.equal(enemy.hp, hp);
    game.state = 'running'; run(game, 5); assert.equal(enemy.hp, enemy.maxHp); assert.equal(enemy.state, 'idle');
  }
});

test('re-entering sight interrupts returning or healing and resumes combat', () => {
  for (const type of Object.keys(TYPES)) for (const state of ['returning', 'healing']) {
    const game = arena(); game.player.x = 1368; game.player.y = 700;
    const enemy = game.addEnemy(200, 700, type); enemy.hp = 20;
    if (state === 'returning') enemy.x = 300;
    run(game, .1); assert.equal(enemy.state, state);
    const hp = enemy.hp;
    game.player.x = enemy.x + 230;
    run(game, .1); assert.equal(enemy.state, 'combat'); assert.equal(enemy.hp, hp);
  }
});

test('new enemies spawn inside detection range and engage a stationary player across the map', () => {
  for (const player of [{ x:720,y:708 }, { x:720,y:440 }, { x:72,y:72 },
    { x:1368,y:72 }, { x:72,y:808 }, { x:1368,y:808 }]) {
    for (const random of [seeded(), () => 0, () => .5, () => .9999]) {
      const game = new Arena(random); game.state = 'running'; Object.assign(game.player, player, { hp:10000 });
      game.startWave();
      for (const spawn of game.spawnQueue) {
        assert.ok(distance(spawn, game.player) > 300);
        assert.ok(distance(spawn, game.player) <= ENEMY_AI.sightRange - 60);
        assert.equal(game.blocked(spawn.x, spawn.y, 18), false);
        spawn.delay = .001;
      }
      game.update(1 / 120); run(game, .2);
      assert.equal(game.enemies.length, 6);
      for (const enemy of game.enemies) {
        assert.equal(enemy.state, 'combat');
        assert.ok(distance(enemy, { x:enemy.spawnX, y:enemy.spawnY }) > 1, `${enemy.type} did not move`);
      }
    }
  }
});

test('detection and disengagement ranges avoid repeated toggling at the boundary', () => {
  for (const type of Object.keys(TYPES)) {
    const game = arena(); game.player.x = 1150; game.player.y = 700;
    const enemy = game.addEnemy(200, 700, type); enemy.x = 300;
    game.update(1 / 120); assert.equal(enemy.state, 'combat');
    game.player.x = enemy.x + 950;
    game.update(1 / 120); assert.equal(enemy.state, 'combat');
    game.player.x = enemy.x + ENEMY_AI.loseSightRange + 1;
    game.update(1 / 120); assert.equal(enemy.state, 'returning');
    game.player.x = enemy.x + 950;
    game.update(1 / 120); assert.equal(enemy.state, 'returning');
    game.player.x = enemy.x + ENEMY_AI.sightRange - 1;
    game.update(1 / 120); assert.equal(enemy.state, 'combat');
  }
});

test('pause freezes the entire simulation and death emits exactly one end', () => {
  const game = arena(); game.action('spin'); game.state = 'paused';
  const snapshot = JSON.stringify({ player: game.player, cooldowns: game.cooldowns, elapsed: game.elapsed });
  run(game, 3, { moveX: 1, actions: new Set(['ranged']) });
  assert.equal(snapshot, JSON.stringify({ player: game.player, cooldowns: game.cooldowns, elapsed: game.elapsed }));
  game.state = 'running'; let ends = 0;
  game.onEvent = e => { if (e.type === 'end') ends++; };
  game.hitPlayer(100); game.hitPlayer(100);
  assert.equal(game.state, 'dead'); assert.equal(ends, 1);
});

test('pause and resume preserve every simulation timer, monster and projectile across all combat stages', () => {
  const snapshot = game => JSON.stringify({ ...game, state:undefined, navigation:undefined },
    (_key, value) => value instanceof Set ? [...value] : value);
  for (const stage of ['waves', 'boss', 'intermission']) {
    const game = stage === 'boss' ? bossArena() : arena();
    if (stage === 'waves') {
      game.addEnemy(500, 650, 'melee'); game.addEnemy(1000, 700, 'ranged').cooldown = 0;
    } else if (stage === 'boss') {
      game.boss.x = 400; game.boss.y = 700; game.boss.skillCooldown = 0;
    } else {
      game.spawnQueue = []; game.update(1 / 120); assert.equal(game.betweenWaves, 3);
    }
    game.action('ranged'); game.action('spin'); game.action('nova'); game.dash(1, 0);
    game.projectiles.push({ x:200,y:700,r:6,vx:120,vy:0,life:3,enemy:true,damage:10,hitIds:new Set() });
    game.drops.push({ x:100,y:100,r:12,heal:16,life:10,phase:0 });
    game.update(.02);
    assert.ok(game.projectiles.some(shot => shot.enemy));
    assert.ok(game.projectiles.some(shot => !shot.enemy));
    assert.ok(game.cooldowns.spin > 0 && game.cooldowns.nova > 0);
    if (stage === 'boss') assert.ok(game.boss.cast);
    const events = []; game.onEvent = event => events.push(event.type);
    assert.equal(game.pause(), true); assert.equal(game.pause(), false);
    const frozen = snapshot(game);
    run(game, 10, { moveX:1,actions:new Set(['melee','ranged','spin','nova']),dash:true });
    assert.equal(game.action('nova'), false); assert.equal(game.dash(1, 0), false);
    game.hitPlayer(100);
    if (game.enemies.length) game.hitEnemy(game.enemies[0], 10000);
    assert.equal(snapshot(game), frozen, stage); assert.deepEqual(events, []);
    assert.equal(game.resume(), true); assert.equal(game.resume(), false);
    assert.equal(snapshot(game), frozen);
    const elapsed = game.elapsed; game.update(.05);
    assert.ok(Math.abs(game.elapsed - elapsed - .05) < 1e-8);
    assert.notEqual(snapshot(game), frozen);
  }
});

test('dash grants brief invulnerability and recovers independently', () => {
  const game = arena(); assert.equal(game.dash(1, 0), true);
  game.hitPlayer(50); assert.equal(game.player.hp, 100); assert.equal(game.dash(1, 0), false);
  run(game, .3); game.hitPlayer(10); assert.equal(game.player.hp, 90);
  run(game, 1.4); assert.equal(game.dash(1, 0), true);
});

test('health packs restore life; restart removes previous run state', () => {
  const game = arena(); game.player.hp = 30; game.player.energy = 20;
  game.drops.push({ x: game.player.x, y: game.player.y, r: HEALTH_PACK.r, heal: HEALTH_PACK.heal, life: 10 });
  game.update(1 / 120); assert.equal(game.player.hp, 46);
  assert.ok(game.player.energy < 21, 'health packs do not restore energy');
  game.score = 500; game.kills = 5; game.start();
  assert.equal(game.score, 0); assert.equal(game.kills, 0); assert.equal(game.player.hp, 100);
  assert.equal(game.wave, 1); assert.equal(game.spawnQueue.length, 6); assert.equal(game.drops.length, 0);
});

test('each enemy type has a 36% health-pack drop threshold and drops at most once', () => {
  for (const type of Object.keys(TYPES)) {
    for (const roll of [0, .3599, .36, .99]) {
      const game = arena(), enemy = game.addEnemy(300, 300, type);
      game.random = () => roll;
      game.hitEnemy(enemy, 10000);
      assert.equal(game.drops.length, roll < .36 ? 1 : 0, `${type}, roll ${roll}`);
      if (game.drops.length) {
        assert.equal(game.drops[0].type, 'health'); assert.equal(game.drops[0].heal, 16);
        assert.equal(game.drops[0].x, 300); assert.equal(game.drops[0].y, 300);
      }
      game.hitEnemy(enemy, 10000);
      assert.equal(game.drops.length, roll < .36 ? 1 : 0);
    }
  }
});

test('walking onto a health pack automatically heals and consumes it only once', () => {
  const game = arena(); game.player.x = 200; game.player.y = 700; game.player.hp = 50;
  game.drops.push({ x: 300, y: 700, r: HEALTH_PACK.r, heal: HEALTH_PACK.heal, life: 18 });
  run(game, .1); assert.equal(game.player.hp, 50); assert.equal(game.drops.length, 1);
  run(game, .4, { moveX: 1 }); assert.equal(game.player.hp, 66); assert.equal(game.drops.length, 0);
  run(game, .2); assert.equal(game.player.hp, 66);
});

test('full-health players preserve a pack; pickup caps HP and reports actual healing', () => {
  const game = arena(), heals = [];
  game.onEvent = event => { if (event.type === 'heal') heals.push(event.amount); };
  game.drops.push({ x: game.player.x, y: game.player.y, r: HEALTH_PACK.r, heal: HEALTH_PACK.heal, life: 18 });
  run(game, .1); assert.equal(game.player.hp, 100); assert.equal(game.drops.length, 1); assert.equal(heals.length, 0);
  game.player.hp = 98; run(game, .1);
  assert.equal(game.player.hp, 100); assert.equal(game.drops.length, 0); assert.deepEqual(heals, [2]);
});

test('expired health packs disappear without healing', () => {
  const game = arena(); game.player.hp = 50;
  game.drops.push({ x: game.player.x, y: game.player.y, r: HEALTH_PACK.r, heal: HEALTH_PACK.heal, life: .001 });
  game.update(1 / 120); assert.equal(game.player.hp, 50); assert.equal(game.drops.length, 0);
});

test('three tougher waves lead to one Boss, and only defeating it awards victory', () => {
  const game = new Arena(seeded()); game.start();
  const events = []; game.onEvent = event => events.push(event.type);
  const expected = [
    { count: 6, melee: 58, ranged: 76 },
    { count: 10, melee: 87, ranged: 114 },
    { count: 14, melee: 116, ranged: 152 }
  ];
  for (let wave = 1; wave <= 3; wave++) {
    assert.equal(game.wave, wave); assert.equal(game.spawnQueue.length, expected[wave - 1].count);
    for (const spawn of game.spawnQueue) spawn.delay = .001;
    game.update(1 / 120);
    assert.equal(game.enemies.length, expected[wave - 1].count);
    for (const enemy of game.enemies) {
      assert.equal(enemy.hp, expected[wave - 1][enemy.type]);
      assert.equal(enemy.maxHp, expected[wave - 1][enemy.type]);
    }
    for (const enemy of [...game.enemies]) game.hitEnemy(enemy, 10000);
    game.update(1 / 120);
    if (wave < 3) {
      assert.equal(game.state, 'running'); assert.equal(game.betweenWaves, 3);
      run(game, 1); assert.equal(game.wave, wave);
      game.state = 'paused'; const remaining = game.betweenWaves;
      run(game, 5); assert.equal(game.betweenWaves, remaining); assert.equal(game.wave, wave);
      game.state = 'running'; run(game, 2.01);
    }
  }
  assert.equal(game.state, 'running'); assert.equal(game.wave, 3); assert.equal(game.kills, 30); assert.equal(game.score, 3540);
  assert.equal(game.boss, null); assert.equal(game.betweenWaves, 3);
  run(game, 3.01);
  assert.equal(game.state, 'running'); assert.equal(game.phase, 'boss'); assert.equal(game.enemies.length, 1);
  assert.equal(game.boss.hp, BOSS.hp); assert.equal(game.startBoss(), false);
  game.hitEnemy(game.boss, 10000);
  assert.equal(game.state, 'won'); assert.equal(game.kills, 31); assert.equal(game.score, 6040);
  const finalScore = game.score; run(game, 10);
  assert.equal(game.startWave(), false); assert.equal(game.wave, 3); assert.equal(game.score, finalScore);
  assert.equal(events.filter(type => type === 'waveClear').length, 3);
  assert.equal(events.filter(type => type === 'bossSpawn').length, 1);
  assert.equal(events.filter(type => type === 'end').length, 1);
});

test('a wave cannot advance while any enemy is alive or any spawn is pending', () => {
  const game = new Arena(seeded()); game.start();
  assert.equal(game.startWave(), false); assert.equal(game.wave, 1);
  game.spawnQueue[0].delay = .001; game.update(1 / 120);
  const first = game.enemies[0]; game.hitEnemy(first, 10000); game.update(1 / 120);
  assert.equal(game.enemies.length, 0); assert.equal(game.spawnQueue.length, 5);
  assert.equal(game.wave, 1); assert.equal(game.betweenWaves, 0);
  assert.equal(game.startWave(), false);
  for (const spawn of game.spawnQueue) spawn.delay = .001;
  game.update(1 / 120);
  for (const enemy of game.enemies.slice(1)) game.hitEnemy(enemy, 10000);
  run(game, 4);
  assert.equal(game.enemies.length, 1); assert.equal(game.wave, 1); assert.equal(game.betweenWaves, 0);
  assert.equal(game.startWave(), false);
  game.hitEnemy(game.enemies[0], 10000); game.update(1 / 120);
  assert.equal(game.betweenWaves, 3);
});

test('Boss cannot spawn early or on top of the player', () => {
  const game = new Arena(seeded()); game.start(); assert.equal(game.startBoss(), false);
  game.wave = 3; assert.equal(game.startBoss(), false);
  game.spawnQueue = []; const enemy = game.addEnemy(200, 700);
  assert.equal(game.startBoss(), false); game.hitEnemy(enemy, 10000);
  assert.equal(game.startBoss(), true); assert.ok(distance(game.boss, game.player) > 300);
  assert.equal(game.blocked(game.boss.x, game.boss.y, game.boss.r), false);
  assert.equal(game.startBoss(), false); assert.equal(game.startWave(), false);
});

test('Boss pursues across central cover without clipping through walls', () => {
  const game = bossArena(); game.player.x = 720; game.player.y = 710; game.player.hp = 10000;
  const boss = game.boss; boss.x = 720; boss.y = 180; boss.skillCooldown = 100;
  for (let i = 0; i < 120 * 14; i++) {
    game.update(1 / 120);
    assert.ok(!WALLS.some(wall => circleRect(boss.x, boss.y, boss.r, wall)));
  }
  assert.ok(distance(boss, game.player) < 65);
});

test('Boss slam warns before damage and hits only after windup', () => {
  const game = bossArena(); game.player.x = 530; game.player.y = 700;
  const boss = game.boss; boss.x = 400; boss.y = 700; boss.nextSkill = 'slam'; boss.skillCooldown = 0;
  const events = []; game.onEvent = event => events.push(event.type);
  game.update(1 / 120); assert.equal(boss.cast.name, 'slam'); assert.equal(game.player.hp, 100);
  run(game, .8); assert.equal(game.player.hp, 100);
  run(game, .12); assert.equal(game.player.hp, 100 - BOSS_SKILLS.slam.damage);
  assert.ok(events.indexOf('bossCast') < events.indexOf('bossSkill'));
});

test('leaving the warning circle, cover, and timed dash each avoid a Boss slam', () => {
  for (const defense of ['move', 'cover', 'dash']) {
    const game = bossArena(), boss = game.boss;
    boss.x = defense === 'cover' ? 720 : 400; boss.y = defense === 'cover' ? 480 : 700;
    game.player.x = defense === 'cover' ? 720 : 530; game.player.y = defense === 'cover' ? 640 : 700;
    boss.nextSkill = 'slam'; boss.skillCooldown = 0;
    game.update(1 / 120); run(game, .75);
    if (defense === 'move') game.player.x = 650;
    if (defense === 'dash') game.dash(1, 0);
    run(game, .18); assert.equal(game.player.hp, 100, defense);
  }
});

test('Boss barrage creates twelve radial enemy bullets after its warning', () => {
  const game = bossArena(), boss = game.boss;
  boss.x = 400; boss.y = 700; game.player.x = 900; game.player.y = 700;
  boss.nextSkill = 'barrage'; boss.skillCooldown = 0;
  game.update(1 / 120); assert.equal(boss.cast.name, 'barrage'); assert.equal(game.projectiles.length, 0);
  run(game, .7); assert.equal(game.projectiles.length, 0);
  run(game, .12); assert.equal(game.projectiles.length, BOSS_SKILLS.barrage.count);
  const angles = new Set(game.projectiles.map(shot => Math.atan2(shot.vy, shot.vx).toFixed(3)));
  assert.equal(angles.size, 12);
  assert.ok(game.projectiles.every(shot => shot.enemy && shot.damage === BOSS_SKILLS.barrage.damage));
});

test('Boss bullets are blocked by central walls', () => {
  const game = bossArena(), boss = game.boss;
  boss.x = 720; boss.y = 640; game.player.x = 720; game.player.y = 200;
  boss.nextSkill = 'barrage'; boss.skillCooldown = 0;
  game.update(1 / 120); run(game, .81);
  const north = game.projectiles.find(shot => Math.abs(shot.vx) < .001 && shot.vy < 0);
  assert.ok(north); run(game, .4);
  assert.ok(!game.projectiles.includes(north)); assert.equal(game.player.hp, 100);
});

test('Boss cycles through skills with recovery, and pausing freezes the warning', () => {
  const game = bossArena(), boss = game.boss;
  boss.x = 400; boss.y = 700; game.player.x = 900; game.player.y = 700;
  boss.skillCooldown = 0; game.update(1 / 120);
  const remaining = boss.cast.remaining; game.state = 'paused'; run(game, 3);
  assert.equal(boss.cast.remaining, remaining);
  game.state = 'running'; run(game, .82); assert.equal(boss.cast, null);
  run(game, 3.3); assert.equal(boss.cast, null);
  run(game, .4); assert.equal(boss.cast.name, 'charge');
});

test('every player attack can defeat the Boss and trigger one victory', () => {
  for (const name of ['melee', 'ranged', 'spin', 'nova']) {
    const game = bossArena(), boss = game.boss, outcomes = [];
    game.player.x = 300; game.player.y = 700; game.player.angle = 0;
    boss.x = 380; boss.y = 700; boss.hp = 1;
    game.onEvent = event => { if (event.type === 'end') outcomes.push(event.won); };
    game.action(name); run(game, .3);
    assert.equal(game.state, 'won', name); assert.deepEqual(outcomes, [true]);
    assert.equal(game.enemies.length, 0); assert.equal(game.projectiles.length, 0);
    const score = game.score; game.hitEnemy(boss, 10000); run(game, 1);
    assert.equal(game.score, score); assert.equal(outcomes.length, 1);
  }
});

test('zero HP fails during waves, Boss preparation, and Boss combat', () => {
  for (const phase of ['waves', 'preparation', 'boss']) {
    const game = phase === 'boss' ? bossArena() : arena();
    if (phase === 'preparation') { game.spawnQueue = []; game.wave = 3; game.betweenWaves = 3; }
    const outcomes = []; game.onEvent = event => { if (event.type === 'end') outcomes.push(event.won); };
    game.player.hp = 0; game.update(1 / 120); run(game, 5);
    assert.equal(game.state, 'dead'); assert.deepEqual(outcomes, [false]);
    assert.equal(game.startBoss(), false);
  }
});

test('a lethal Boss slam causes defeat; restart clears the Boss and its skills', () => {
  const game = bossArena(), boss = game.boss;
  boss.x = 400; boss.y = 700; game.player.x = 530; game.player.y = 700;
  game.player.hp = BOSS_SKILLS.slam.damage; boss.nextSkill = 'slam'; boss.skillCooldown = 0;
  game.update(1 / 120); run(game, 1);
  assert.equal(game.state, 'dead'); assert.equal(game.player.hp, 0); assert.equal(boss.cast, null);
  assert.equal(game.boss.hp, BOSS.hp);
  game.start(); assert.equal(game.phase, 'waves'); assert.equal(game.boss, null);
  assert.equal(game.wave, 1); assert.equal(game.enemies.length, 0); assert.equal(game.spawnQueue.length, 6);
});

test('playable tutorial requires movement and four actual hits before formal combat', () => {
  const game = new Arena(seeded()), events = [];
  game.onEvent = event => events.push(event.type); game.startTutorial();
  assert.equal(game.phase, 'tutorial'); assert.equal(game.wave, 0); assert.equal(game.spawnQueue.length, 0);
  run(game, 2); assert.equal(game.tutorial.step, 0); assert.equal(game.enemies.length, 0);
  run(game, .7, { moveX:1 }); assert.equal(game.tutorial.pending, true);
  run(game, .9); assert.equal(game.tutorial.step, 1);
  for (let step = 1; step < TUTORIAL_STEPS.length; step++) {
    assert.equal(game.tutorial.step, step); run(game, .2);
    const dummy = game.enemies[0]; assert.equal(dummy.type, 'dummy');
    game.aim({ hasAim:true,aimX:dummy.x,aimY:dummy.y });
    assert.equal(game.action(TUTORIAL_STEPS[step].action), true);
    for (let i = 0; i < 240 && !game.tutorial.pending; i++) game.update(1 / 120);
    assert.equal(game.tutorial.pending, true, TUTORIAL_STEPS[step].action);
    run(game, .9);
    assert.equal(game.score, 0); assert.equal(game.kills, 0); assert.equal(game.spawnQueue.length, 0);
  }
  assert.equal(game.tutorial.done, true); assert.equal(game.state, 'paused'); assert.equal(game.resume(), false);
  assert.equal(events.filter(type => type === 'tutorialSuccess').length, 5);
  assert.equal(events.filter(type => type === 'tutorialComplete').length, 1);
  assert.equal(events.filter(type => type === 'end').length, 0);
  game.start(); assert.equal(game.tutorial, null); assert.equal(game.phase, 'waves');
  assert.equal(game.wave, 1); assert.equal(game.spawnQueue.length, 6); assert.equal(game.elapsed, 0);
  assert.equal(game.player.hp, 100); assert.equal(game.player.energy, 100);
});

test('wrong attacks and misses do not complete a lesson, and dummies cannot be farmed', () => {
  const game = new Arena(seeded()); game.startTutorial(); game.player.x = 520;
  game.update(1 / 120); run(game, .9); const dummy = game.enemies[0];
  game.player.angle = 0; game.action('ranged'); run(game, .3);
  assert.equal(game.tutorial.step, 1); assert.equal(game.tutorial.pending, false);
  run(game, .1); game.player.angle = Math.PI; game.action('melee'); run(game, .4);
  assert.equal(game.tutorial.pending, false);
  for (let i = 0; i < 4; i++) game.hitEnemy(dummy, 10000, 0, 'ranged');
  game.hitPlayer(100);
  assert.equal(dummy.hp, 1); assert.equal(game.score, 0); assert.equal(game.kills, 0);
  assert.equal(game.drops.length, 0); assert.equal(game.player.hp, 100); assert.equal(game.tutorial.pending, false);
  game.player.angle = 0; assert.equal(game.action('melee'), true); assert.equal(game.tutorial.pending, true);
});

test('tutorial progress freezes on pause and can be restarted or skipped cleanly', () => {
  const game = new Arena(seeded()); game.startTutorial();
  run(game, .7, { moveX:1 }); assert.equal(game.tutorial.pending, true);
  game.pause(); const frozen = JSON.stringify(game); run(game, 5, { moveX:1,actions:new Set(['nova']) });
  assert.equal(JSON.stringify(game), frozen);
  game.resume(); run(game, .9); assert.equal(game.tutorial.step, 1);
  game.startTutorial(); assert.equal(game.tutorial.step, 0); assert.equal(game.player.x, 320);
  assert.equal(game.enemies.length, 0); assert.equal(game.projectiles.length, 0);
  game.start(); assert.equal(game.phase, 'waves'); assert.equal(game.tutorial, null);
  assert.equal(game.wave, 1); assert.equal(game.score, 0); assert.equal(game.kills, 0);
});

test('practice targets remain hittable near walls and arena corners', () => {
  for (const point of [{ x:72,y:72 }, { x:1368,y:808 }, { x:720,y:440 }, { x:720,y:614 }, { x:90,y:790 }]) {
    for (let step = 1; step < TUTORIAL_STEPS.length; step++) {
      const game = new Arena(seeded()); game.startTutorial(); Object.assign(game.player, point);
      game.setTutorialStep(step); const dummy = game.enemies[0];
      assert.equal(game.blocked(dummy.x,dummy.y,dummy.r), false);
      assert.equal(game.clearLine(game.player,dummy,14), true);
      run(game, .2); game.aim({ hasAim:true,aimX:dummy.x,aimY:dummy.y });
      game.action(TUTORIAL_STEPS[step].action);
      for (let i = 0; i < 240 && !game.tutorial.pending; i++) game.update(1 / 120);
      assert.equal(game.tutorial.pending, true, `${JSON.stringify(point)} ${step}`);
    }
  }
});

test('line clipping catches edge hits, crossing shots and wall-contained segments', () => {
  const wall = { x: 100, y: 100, w: 80, h: 80 };
  assert.equal(segmentRect(0, 140, 300, 140, wall), true);
  assert.equal(segmentRect(0, 99, 300, 99, wall), false);
  assert.equal(segmentRect(0, 99, 300, 99, wall, 2), true);
  assert.equal(segmentRect(120, 120, 125, 125, wall), true);
  assert.equal(segmentRect(0, 0, 0, 300, wall), false);
});

test('connected melee attacks chain into a stronger third hit, then cycle back to the first', () => {
  const game = arena(); game.player.x = 300; game.player.y = 700; game.player.angle = 0;
  const enemy = game.addEnemy(375, 700); enemy.hp = enemy.maxHp = 1000; enemy.speed = 0; enemy.cooldown = 100;
  const attacks = [], finishers = [];
  game.onEvent = event => { if (event.type === 'attack') attacks.push(event.comboStep); if (event.type === 'finisher') finishers.push(event); };
  for (const [index, damage] of [34,40,58,34].entries()) {
    if (index) run(game,.35);
    enemy.x = 375; enemy.y = 700; enemy.knockX = enemy.knockY = 0;
    const before = enemy.hp;
    assert.equal(game.action('melee'),true);
    assert.equal(before-enemy.hp,damage);
    assert.equal(game.action('ranged'),false,'combo never bypasses basic recovery');
    if(index===2)assert.ok(enemy.knockX>300);
  }
  assert.deepEqual(attacks,[1,2,3,1]); assert.equal(finishers.length,1);
});

test('misses, expiry and switching to ranged reset melee chains; skills can be woven between hits', () => {
  const game = arena(); game.player.x = 300; game.player.y = 700; game.player.angle = 0;
  const enemy = game.addEnemy(375,700); enemy.hp=enemy.maxHp=1000; enemy.speed=0; enemy.cooldown=100;
  game.action('melee'); assert.equal(game.combo.step,1);
  game.action('spin'); assert.equal(game.combo.step,1);
  run(game,.35); enemy.x=375;enemy.knockX=0;
  game.action('melee'); assert.equal(game.combo.step,2);
  run(game,1.2); assert.equal(game.combo.step,0);
  enemy.x=375;enemy.knockX=0;game.action('melee');assert.equal(game.combo.step,1);
  run(game,.35);game.action('ranged');assert.equal(game.combo.step,0);
  run(game,.35);enemy.x=1000;enemy.y=100;game.action('melee');assert.equal(game.combo.step,0);
  game.start();assert.deepEqual(game.combo,{step:0,remaining:0});
});

test('third melee hit extends reach but cover still blocks it', () => {
  const game=arena();game.player.x=300;game.player.y=700;game.player.angle=0;
  const enemy=game.addEnemy(375,700);enemy.hp=enemy.maxHp=1000;enemy.speed=0;enemy.cooldown=100;
  game.action('melee');run(game,.35);enemy.x=375;enemy.knockX=0;
  game.action('melee');run(game,.35);enemy.x=430;enemy.knockX=0;
  const before=enemy.hp;game.action('melee');assert.equal(before-enemy.hp,58);
  // Build another chain, then place the target behind the lower central wall.
  for(let i=0;i<2;i++){run(game,.35);enemy.x=375;enemy.knockX=0;game.action('melee');}
  run(game,.35);game.player.x=720;game.player.y=490;game.player.angle=Math.PI/2;
  enemy.x=720;enemy.y=615;enemy.knockX=enemy.knockY=0;
  const covered=enemy.hp;game.action('melee');assert.equal(enemy.hp,covered);assert.equal(game.combo.step,0);
});

test('ordinary kills restore energy once, cap at 100, and never reward training dummies', () => {
  const game=arena();game.player.energy=20;const enemy=game.addEnemy(300,700);
  game.hitEnemy(enemy,1000);assert.equal(game.player.energy,28);
  game.hitEnemy(enemy,1000);assert.equal(game.player.energy,28);
  game.player.energy=97;game.hitEnemy(game.addEnemy(400,700,'ranged'),1000);assert.equal(game.player.energy,100);
  game.startTutorial();game.setTutorialStep(1);game.player.energy=20;
  game.hitEnemy(game.enemies[0],1000,0,'ranged');assert.equal(game.player.energy,20);
});

test('dashing through hostile fire rewards a perfect dodge only once per dash', () => {
  const game=arena();game.player.x=300;game.player.y=700;game.player.energy=20;
  const rewards=[];game.onEvent=event=>{if(event.type==='perfectDodge')rewards.push(event);};
  const bullet=()=>game.projectiles.push({x:game.player.x+7,y:700,vx:0,vy:0,r:7,life:2,enemy:true,damage:12,hitIds:new Set()});
  game.dash(1,0);bullet();game.update(1/120);
  assert.equal(game.player.hp,100);assert.equal(rewards.length,1);
  assert.ok(game.player.energy>32&&game.player.energy<32.1);assert.ok(game.player.dashCooldown<1.01);
  bullet();game.update(1/120);assert.equal(rewards.length,1);
  run(game,1.1);game.dash(1,0);bullet();game.update(1/120);assert.equal(rewards.length,2);
  game.start();assert.equal(game.dodgeRewarded,false);
});

test('hurt invulnerability, empty dashes and training never grant perfect-dodge rewards', () => {
  const game=arena(),events=[];game.onEvent=e=>events.push(e.type);
  game.hitPlayer(10);game.hitPlayer(10);assert.ok(!events.includes('perfectDodge'));
  run(game,.8);game.dash(1,0);run(game,.3);assert.ok(!events.includes('perfectDodge'));
  game.hitPlayer(10);assert.equal(game.player.hp,80);
  game.startTutorial();game.dash(1,0);game.hitPlayer(10);assert.ok(!events.includes('perfectDodge'));
});

test('ranged windup locks its direction and stops movement, letting sidesteps avoid the shot', () => {
  const game=arena();game.player.x=650;game.player.y=700;
  const enemy=game.addEnemy(410,700,'ranged');enemy.cooldown=0;
  game.update(1/120);assert.ok(enemy.shotCast);assert.equal(game.projectiles.length,0);
  const start={x:enemy.x,y:enemy.y};game.player.y=780;
  run(game,.4);assert.equal(game.projectiles.length,0);assert.equal(enemy.x,start.x);assert.equal(enemy.y,start.y);
  run(game,.12);assert.equal(game.projectiles.length,1);
  assert.ok(Math.abs(game.projectiles[0].vy)<.001,'shot follows the warning rather than tracking the dodge');
  run(game,1);assert.equal(game.player.hp,100);
  enemy.cooldown=0;run(game,.01);assert.ok(enemy.shotCast);
  game.player.x=1300;enemy.x=100;enemy.spawnX=100;game.update(1/120);
  assert.equal(enemy.shotCast,null,'disengaging cancels the windup');
});

test('Boss enters a single half-health rage phase with faster pursuit and denser warned barrages', () => {
  const game=bossArena(),boss=game.boss,events=[];
  boss.x=400;boss.y=700;game.player.x=1100;game.player.y=700;game.onEvent=e=>events.push(e.type);
  game.hitEnemy(boss,BOSS.hp/2-1);assert.equal(boss.enraged,false);
  game.hitEnemy(boss,2);assert.equal(boss.enraged,true);assert.equal(boss.speed,BOSS.speed*BOSS_RAGE.speedMultiplier);
  game.hitEnemy(boss,1);assert.equal(events.filter(type=>type==='bossRage').length,1);
  boss.nextSkill='barrage';boss.skillCooldown=0;game.update(1/120);
  assert.equal(boss.cast.count,20);run(game,.65);assert.equal(game.projectiles.length,0);
  run(game,.17);assert.equal(game.projectiles.length,20);
  assert.ok(game.projectiles.every(shot=>Math.abs(Math.hypot(shot.vx,shot.vy)-BOSS_RAGE.bulletSpeed)<1e-8));
  assert.ok(boss.skillCooldown<=BOSS_SKILLS.barrage.recovery*BOSS_RAGE.recoveryMultiplier);
  game.start();assert.equal(game.boss,null);
});

test('rage does not change an in-flight warning or trigger on a lethal hit', () => {
  const game=bossArena(),boss=game.boss;boss.x=400;boss.y=700;game.player.x=1100;game.player.y=700;
  boss.skillCooldown=0;game.update(1/120);assert.equal(boss.cast.count,12);
  const remaining=boss.cast.remaining;game.hitEnemy(boss,BOSS.hp/2+1);
  assert.equal(boss.cast.remaining,remaining);assert.equal(boss.cast.count,12);
  run(game,.82);assert.equal(game.projectiles.length,12);
  const second=bossArena(),events=[];second.onEvent=e=>events.push(e.type);second.hitEnemy(second.boss,BOSS.hp);
  assert.equal(second.state,'won');assert.ok(!events.includes('bossRage'));
});

test('new combo, dodge and ranged charge state freeze fully while paused', () => {
  const game=arena();game.player.x=300;game.player.y=700;
  const target=game.addEnemy(375,700);target.hp=target.maxHp=1000;target.speed=0;target.cooldown=100;
  game.player.angle=0;game.action('melee');
  const ranged=game.addEnemy(700,700,'ranged');ranged.cooldown=0;game.update(1/120);game.dash(0,1);
  assert.ok(ranged.shotCast);assert.equal(game.combo.step,1);game.pause();
  const before=JSON.stringify({combo:game.combo,player:game.player,cast:ranged.shotCast});
  run(game,10);assert.equal(JSON.stringify({combo:game.combo,player:game.player,cast:ranged.shotCast}),before);
  game.resume();game.update(.1);assert.notEqual(JSON.stringify({combo:game.combo,player:game.player,cast:ranged.shotCast}),before);
});

test('clearing a wave removes lingering hostile bullets and preserves the three-second transition', () => {
  const game=arena();game.spawnQueue=[];
  game.projectiles.push({x:100,y:100,vx:20,vy:0,r:7,life:4,enemy:true,damage:12,hitIds:new Set()});
  game.update(1/120);assert.equal(game.betweenWaves,3);assert.equal(game.projectiles.length,0);
  run(game,2.9);assert.equal(game.wave,1);run(game,.12);assert.equal(game.wave,2);
});

test('later waves scale threat through health, speed, damage, spawn density and fire rate', () => {
  const game=new Arena(seeded());game.start();
  for(let i=0;i<WAVES.length;i++) {
    const wave=WAVES[i];assert.equal(game.wave,i+1);
    assert.equal(game.spawnQueue.length,[6,10,14][i]);
    assert.ok(Math.abs(game.spawnQueue[1].delay-game.spawnQueue[0].delay-wave.spawnInterval)<1e-8);
    for(const type of Object.keys(TYPES)) {
      const enemy=game.addEnemy(200,700,type);
      assert.equal(enemy.maxHp,Math.ceil(TYPES[type].hp*wave.hpMultiplier));
      assert.equal(enemy.speed,TYPES[type].speed*wave.speedMultiplier);
      assert.equal(enemy.damage,Math.ceil(TYPES[type].damage*wave.damageMultiplier));
      assert.equal(enemy.shotCount,i===0?1:3);
      if(i) { assert.ok(wave.speedMultiplier>WAVES[i-1].speedMultiplier);assert.ok(wave.shotCooldown<WAVES[i-1].shotCooldown); }
    }
    game.enemies=[];game.spawnQueue=[];if(i<2)game.startWave();
  }
});

test('later ranged enemies fire three warned directions at the configured speed', () => {
  for(const wave of [1,2,3]) {
    const game=arena();game.wave=wave;game.player.x=650;game.player.y=700;
    const enemy=game.addEnemy(410,700,'ranged');enemy.cooldown=0;
    game.update(1/120);run(game,.4);assert.equal(game.projectiles.length,0);
    run(game,.12);const shots=game.projectiles.filter(shot=>shot.enemy);
    assert.equal(shots.length,wave===1?1:3);
    const angles=shots.map(shot=>Math.atan2(shot.vy,shot.vx));
    if(wave>1) { assert.ok(angles[0]<0&&angles[2]>0);assert.ok(Math.abs(angles[1])<1e-8); }
    assert.ok(shots.every(shot=>Math.abs(Math.hypot(shot.vx,shot.vy)-ENEMY_AI.shotSpeed)<1e-8));
  }
});

test('melee pursuers intercept moving players while leaving a clear escape direction', () => {
  const game=arena();game.player.x=600;game.player.y=650;
  const enemy=game.addEnemy(300,650);enemy.cooldown=100;
  game.update(.1,{moveY:1});
  assert.ok(enemy.y>652,'pursuit leads the moving player rather than only chasing the old position');
  assert.ok(!game.blocked(enemy.x,enemy.y,enemy.r));assert.equal(game.player.hp,100);
});

function chargingArena() {
  const game=bossArena();game.player.x=900;game.player.y=700;
  const boss=game.boss;boss.x=300;boss.y=700;boss.nextSkill='charge';boss.skillCooldown=0;
  game.update(1/120);return game;
}

test('Boss charge has a full warning, closes distance and hits along its swept path', () => {
  const game=chargingArena(),boss=game.boss;
  assert.equal(boss.cast.name,'charge');const x=boss.x;
  run(game,.65);assert.equal(boss.x,x);assert.equal(game.player.hp,100);
  run(game,.12);assert.ok(boss.charge);run(game,.8);
  assert.equal(game.player.hp,76);assert.ok(boss.x>800);
  run(game,.1);assert.equal(boss.charge,null);assert.ok(boss.skillCooldown>0);
});

test('sidestepping the warned charge avoids damage, while cover stops the Boss', () => {
  const dodged=chargingArena();run(dodged,.6,{moveY:1});run(dodged,1.2);
  assert.equal(dodged.player.hp,100);assert.equal(dodged.boss.charge,null);
  const covered=bossArena(),boss=covered.boss;
  covered.player.x=720;covered.player.y=700;boss.x=720;boss.y=180;boss.nextSkill='charge';boss.skillCooldown=0;
  covered.update(1/120);
  for(let i=0;i<250&&(boss.cast||boss.charge);i++)covered.update(1/120);
  assert.equal(covered.player.hp,100);assert.ok(boss.y<256);assert.ok(!covered.blocked(boss.x,boss.y,boss.r));
  assert.equal(boss.charge,null);
});

test('charge prediction locks during warning and distant slams become gap closers', () => {
  const game=bossArena(),boss=game.boss;boss.x=300;boss.y=700;boss.nextSkill='slam';boss.skillCooldown=0;
  game.player.x=800;game.player.y=700;game.update(.1,{moveY:1});
  assert.equal(boss.cast.name,'charge');assert.ok(boss.cast.angle>0);
  const angle=boss.cast.angle;run(game,.2,{moveY:-1});assert.equal(boss.cast.angle,angle);
});

test('charging Boss and its timer freeze on pause and disappear on death or restart', () => {
  const game=chargingArena();run(game,.77);assert.ok(game.boss.charge);
  game.pause();const snapshot=JSON.stringify(game.boss);run(game,10);
  assert.equal(JSON.stringify(game.boss),snapshot);game.resume();run(game,.05);assert.notEqual(JSON.stringify(game.boss),snapshot);
  game.hitEnemy(game.boss,10000);assert.equal(game.state,'won');assert.equal(game.boss.charge,null);
  game.start();assert.equal(game.boss,null);assert.equal(game.wave,1);assert.equal(game.player.vx,0);
});

function frostArena() {
  const game=new Arena(seeded());assert.equal(game.selectHero('frost'),true);game.start();
  game.spawnQueue.forEach(spawn=>{spawn.delay=1e9;});game.player.x=300;game.player.y=700;game.player.angle=0;return game;
}

test('hero selection gives distinct stats, rejects mid-run changes and survives restarts', () => {
  const game=new Arena(seeded());assert.equal(game.heroId,'wanderer');assert.equal(game.selectHero('unknown'),false);
  game.selectHero('frost');assert.equal(game.player.hp,90);assert.equal(game.hero,HEROES.frost);
  game.start();game.player.x=200;game.player.y=700;run(game,.4,{moveX:1});assert.ok(Math.abs(game.player.x-294)<.01);
  assert.equal(game.selectHero('wanderer'),false);game.pause();assert.equal(game.selectHero('wanderer'),false);
  game.start();assert.equal(game.heroId,'frost');assert.equal(game.player.hp,90);assert.equal(game.player.maxHp,90);
  game.reset();assert.equal(game.selectHero('wanderer'),true);assert.equal(game.player.hp,100);assert.equal(game.hero.speed,245);
});

test('frost hammer delays its hit, freezes briefly and keeps the shared basic recovery lock', () => {
  const game=frostArena(),enemy=game.addEnemy(375,700);enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
  assert.equal(game.action('melee'),true);assert.equal(enemy.hp,500);assert.ok(game.meleeCast);
  assert.equal(game.action('ranged'),false);assert.equal(game.action('spin'),false);
  run(game,.2);assert.equal(enemy.hp,500);run(game,.05);
  assert.equal(enemy.hp,448);assert.equal(game.meleeCast,null);assert.ok(enemy.freezeTime>.3);assert.ok(enemy.slowTime>0);
  assert.equal(game.combo.step,0);assert.equal(game.action('ranged'),false);
  run(game,.6);assert.equal(game.action('ranged'),true);assert.equal(game.action('melee'),false);
});

test('crystal impacts slow targets, then normal movement speed returns after expiry', () => {
  const game=frostArena(),enemy=game.addEnemy(420,700);enemy.speed=150;enemy.cooldown=100;
  game.action('ranged');run(game,.25);assert.equal(enemy.hp,38);assert.ok(enemy.slowTime>.4);
  assert.equal(game.movementSpeed(enemy),105);
  run(game,1.5);assert.equal(enemy.slowTime,0);assert.equal(game.movementSpeed(enemy),150);
});

test('frost field pulses build up three hits before freezing instead of dealing an instant burst', () => {
  const game=frostArena(),enemy=game.addEnemy(410,700,'ranged');enemy.hp=enemy.maxHp=200;enemy.speed=0;enemy.cooldown=100;
  assert.equal(game.action('spin'),true);assert.equal(game.player.energy,65);assert.equal(game.cooldowns.spin,6);
  assert.equal(enemy.hp,200);assert.ok(!enemy.freezeTime);assert.ok(game.frostField);
  run(game,.51);assert.equal(enemy.hp,188);assert.ok(!enemy.freezeTime);assert.ok(enemy.slowTime>.7);
  run(game,1);assert.equal(enemy.hp,164);assert.ok(enemy.freezeTime>.5);assert.equal(game.frostField.pulses,3);
  run(game,1.5);assert.equal(enemy.hp,128);assert.ok(enemy.freezeTime>.5);assert.equal(game.frostField,null);
});

test('Boss resists freezing and retains skill execution while its pursuit is mildly slowed', () => {
  const game=frostArena();game.spawnQueue=[];game.wave=3;game.startBoss();const boss=game.boss;
  boss.x=410;boss.y=700;boss.skillCooldown=0;game.update(1/120);assert.ok(boss.cast);
  const remaining=boss.cast.remaining;game.action('spin');assert.ok(!boss.freezeTime);assert.equal(boss.cast.remaining,remaining);
  run(game,.51);assert.equal(game.movementSpeed(boss),BOSS.speed*FROST.bossSpeedMultiplier);
  run(game,.32);assert.equal(boss.cast,null);assert.ok(game.projectiles.some(shot=>shot.enemy));
});

test('ice fan fires five separate non-piercing shards that can concentrate on a nearby target', () => {
  const game=frostArena(),enemy=game.addEnemy(360,700);enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
  game.action('nova');assert.equal(game.projectiles.length,5);assert.equal(game.player.energy,55);assert.equal(game.cooldowns.nova,7);
  assert.equal(new Set(game.projectiles.map(shot=>Math.atan2(shot.vy,shot.vx).toFixed(3))).size,5);
  assert.ok(game.projectiles.every(shot=>shot.frost&&!shot.nova));
  run(game,.15);assert.equal(enemy.hp,340);assert.equal(game.projectiles.length,0);assert.ok(enemy.slowTime>0);
  run(game,.2);assert.equal(enemy.hp,340);
});

test('all frost attacks respect cover and blocked hits never apply slow or freeze', () => {
  for(const action of ['melee','ranged','spin','nova']) {
    const game=frostArena();game.player.x=720;game.player.y=490;game.player.angle=Math.PI/2;
    const enemy=game.addEnemy(720,625);enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
    game.action(action);run(game,.3);
    assert.equal(enemy.hp,500,action);assert.ok(!enemy.slowTime,action);assert.ok(!enemy.freezeTime,action);
  }
});

test('frost status timers freeze with P, reset on restart, and healing respects 90 maximum HP', () => {
  const game=frostArena(),enemy=game.addEnemy(410,700,'ranged');enemy.hp=enemy.maxHp=200;
  game.action('spin');game.action('nova');game.update(1/120);game.pause();
  const before=JSON.stringify({enemy,cooldowns:game.cooldowns,projectiles:game.projectiles});run(game,10);
  assert.equal(JSON.stringify({enemy,cooldowns:game.cooldowns,projectiles:game.projectiles}),before);
  game.start();assert.equal(game.heroId,'frost');assert.equal(game.enemies.length,0);assert.equal(game.projectiles.length,0);
  game.player.hp=85;game.drops.push({x:game.player.x,y:game.player.y,r:12,heal:16,life:18,phase:0});run(game,.01);
  assert.equal(game.player.hp,90);assert.equal(game.drops.length,0);
});

test('frost hero completes all practical tutorial tasks and enters battle with the same hero', () => {
  const game=new Arena(seeded());game.selectHero('frost');game.startTutorial();
  run(game,.75,{moveX:1});assert.ok(game.tutorial.pending);run(game,.9);
  for(let step=1;step<=4;step++) {
    run(game,.2);const target=game.enemies[0];game.aim({hasAim:true,aimX:target.x,aimY:target.y});
    assert.equal(game.action(TUTORIAL_STEPS[step].action),true);
    for(let i=0;i<240&&!game.tutorial.pending;i++)game.update(1/120);
    assert.ok(game.tutorial.pending,`step ${step}`);run(game,.9);
  }
  assert.equal(game.tutorial.done,true);assert.equal(game.score,0);game.start();
  assert.equal(game.heroId,'frost');assert.equal(game.player.hp,90);assert.equal(game.player.energy,100);assert.equal(game.wave,1);
});

test('ice hammer strikes a locked forward circle rather than a melee arc or tracking aim', () => {
  const game=frostArena();
  const targets=[game.addEnemy(380,700),game.addEnemy(400,740),game.addEnemy(225,700),game.addEnemy(380,800)];
  for(const enemy of targets){enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;}
  game.action('melee');const target={x:game.meleeCast.x,y:game.meleeCast.y};
  run(game,.25,{hasAim:true,aimX:100,aimY:700});
  assert.equal(target.x,380);assert.equal(target.y,700);
  assert.deepEqual(targets.map(enemy=>enemy.hp),[448,448,500,500]);assert.equal(game.combo.step,0);
  const missed=frostArena(),enemy=missed.addEnemy(380,700);enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
  missed.action('melee');run(missed,.1);enemy.x=600;run(missed,.2);assert.equal(enemy.hp,500);
});

test('hammer windup slows movement and dash or actual hurt cancels damage without refunding recovery', () => {
  const moving=frostArena();moving.action('melee');run(moving,.1,{moveY:1});
  assert.ok(Math.abs(moving.player.y-(700+235*.65*.1))<.01);
  for(const cancellation of ['dash','hurt']) {
    const game=frostArena(),enemy=game.addEnemy(375,700);enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
    game.action('melee');run(game,.1);
    if(cancellation==='dash')game.dash(0,1);else game.hitPlayer(10);
    assert.equal(game.meleeCast,null);assert.ok(game.cooldowns.melee>.6);assert.equal(game.action('ranged'),false);
    run(game,.3);assert.equal(enemy.hp,500,cancellation);assert.ok(!enemy.freezeTime);
  }
});

test('hammer windup freezes on pause and is cleared by restart, death and tutorial transitions', () => {
  const game=frostArena(),enemy=game.addEnemy(375,700);enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
  game.action('melee');run(game,.1);game.pause();
  const cast=JSON.stringify(game.meleeCast),cooldown=game.cooldowns.melee;run(game,3);
  assert.equal(JSON.stringify(game.meleeCast),cast);assert.equal(game.cooldowns.melee,cooldown);
  game.resume();run(game,.15);assert.equal(enemy.hp,448);
  game.start();game.action('melee');game.hitPlayer(100);assert.equal(game.state,'dead');assert.equal(game.meleeCast,null);
  game.start();assert.equal(game.meleeCast,null);game.action('melee');game.startTutorial();assert.equal(game.meleeCast,null);
  game.setTutorialStep(1);game.update(.2);game.action('melee');assert.ok(game.meleeCast);game.setTutorialStep(2);assert.equal(game.meleeCast,null);
});

test('hammer only slows the Boss and does not shorten a longer domain freeze', () => {
  const game=frostArena();game.spawnQueue=[];game.wave=3;game.startBoss();
  const boss=game.boss;boss.x=375;boss.y=700;boss.speed=0;boss.cooldown=100;boss.skillCooldown=100;
  game.action('melee');run(game,.25);assert.equal(boss.hp,BOSS.hp-52);assert.ok(!boss.freezeTime);assert.ok(boss.slowTime>0);
  const frozen=frostArena(),enemy=frozen.addEnemy(380,700,'ranged');enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
  frozen.action('spin');run(frozen,1.51);assert.ok(enemy.freezeTime>.5);
  frozen.action('melee');run(frozen,.25);
  assert.ok(enemy.freezeTime>.33,'hammer must not shorten the longer domain freeze');
});

test('crystal splits on impact into three non-recursive shards and never re-hits its first target', () => {
  const game=frostArena();
  const first=game.addEnemy(450,700),second=game.addEnemy(580,700);
  for(const enemy of [first,second]){enemy.hp=enemy.maxHp=300;enemy.speed=0;enemy.cooldown=100;}
  const splits=[];game.onEvent=e=>{if(e.type==='crystalSplit')splits.push(e);};
  game.action('ranged');run(game,.32);
  assert.equal(first.hp,280);assert.equal(game.projectiles.length,3);assert.equal(splits.length,1);
  assert.ok(game.projectiles.every(shot=>shot.shard&&!shot.crystal&&shot.hitIds.has(first.id)));
  run(game,.5);assert.equal(first.hp,280);assert.equal(second.hp,294);assert.equal(splits.length,1);
  run(game,1);assert.equal(game.projectiles.length,0);assert.equal(second.hp,294);
});

test('missed crystals split after their travel time, but hitting cover prevents fragmentation', () => {
  const game=frostArena();game.action('ranged');run(game,.58);assert.equal(game.projectiles.length,1);
  assert.ok(game.projectiles[0].crystal);run(game,.04);assert.equal(game.projectiles.length,3);
  assert.equal(new Set(game.projectiles.map(shot=>Math.atan2(shot.vy,shot.vx).toFixed(3))).size,3);
  run(game,.8);assert.equal(game.projectiles.length,0);
  const covered=frostArena(),splits=[];covered.player.x=720;covered.player.y=650;covered.player.angle=-Math.PI/2;
  covered.onEvent=e=>{if(e.type==='crystalSplit')splits.push(e);};covered.action('ranged');run(covered,.8);
  assert.equal(covered.projectiles.length,0);assert.equal(splits.length,0);
});

test('field follows the player, requires repeated in-range hits per enemy and cannot damage through walls', () => {
  const game=frostArena(),near=game.addEnemy(410,700,'ranged');near.hp=near.maxHp=500;near.speed=0;near.cooldown=100;
  game.action('spin');run(game,.51);assert.equal(near.hp,488);assert.equal(game.frostField.hits.get(near.id),1);
  run(game,.51,{moveX:-1});assert.equal(game.frostField.x,game.player.x);assert.equal(near.hp,488);
  assert.ok(!near.freezeTime,'leaving the field prevents the next stack');
  const covered=frostArena();covered.player.x=720;covered.player.y=490;
  const enemy=covered.addEnemy(720,625);enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
  covered.action('spin');run(covered,3.1);assert.equal(enemy.hp,500);assert.ok(!enemy.slowTime);assert.ok(!enemy.freezeTime);
});

test('field and shard state freeze under pause and clear on all session transitions', () => {
  const game=frostArena(),enemy=game.addEnemy(410,700,'ranged');enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
  game.action('spin');game.action('ranged');run(game,.65);
  assert.ok(game.frostField);assert.ok(game.projectiles.some(shot=>shot.shard));
  const snapshot=()=>JSON.stringify({field:game.frostField,hits:[...game.frostField.hits],shots:game.projectiles},
    (_key,value)=>value instanceof Set?[...value]:value);
  game.pause();const before=snapshot();run(game,10);assert.equal(snapshot(),before);
  game.resume();run(game,.1);assert.notEqual(snapshot(),before);
  game.hitPlayer(100);assert.equal(game.frostField,null);assert.equal(game.projectiles.length,0);
  game.start();assert.equal(game.frostField,null);assert.equal(game.projectiles.length,0);
  game.action('spin');game.startTutorial();assert.equal(game.frostField,null);
  game.setTutorialStep(3);game.update(.2);game.action('spin');assert.ok(game.frostField);
  game.setTutorialStep(4);assert.equal(game.frostField,null);
});

test('a field pulse may win the Boss fight without leaving an active field or projectiles', () => {
  const game=frostArena();game.spawnQueue=[];game.wave=3;game.startBoss();
  const boss=game.boss;boss.x=410;boss.y=700;boss.speed=0;boss.skillCooldown=100;boss.cooldown=100;boss.hp=12;
  game.action('spin');run(game,.51);
  assert.equal(game.state,'won');assert.equal(game.frostField,null);assert.equal(game.projectiles.length,0);
});

test('sustained frost ranged fire trades single-target and total damage for spread and control', () => {
  function measure(heroId) {
    const game=new Arena(seeded());game.selectHero(heroId);game.start();game.spawnQueue.forEach(spawn=>{spawn.delay=1e9;});
    game.player.x=300;game.player.y=700;
    const targets=[game.addEnemy(450,700),game.addEnemy(580,700)];
    for(const enemy of targets){enemy.hp=enemy.maxHp=10000;enemy.speed=0;enemy.cooldown=100;}
    run(game,4,{hasAim:true,aimX:800,aimY:700,actions:new Set(['ranged'])});
    return {primary:10000-targets[0].hp,secondary:10000-targets[1].hp,slow:targets[0].slowTime||0};
  }
  const wanderer=measure('wanderer'),frost=measure('frost');
  assert.ok(wanderer.primary>frost.primary*2,'rapid direct fire should have a clear single-target advantage');
  assert.equal(wanderer.secondary,0);assert.ok(frost.secondary>0,'frost keeps its splitting identity');
  assert.ok(frost.primary+frost.secondary<wanderer.primary,'spread must no longer give higher total damage in this sustained-fire scenario');
});

test('ranged slow expires sooner without weakening a longer hammer or field slow', () => {
  const game=frostArena(),enemy=game.addEnemy(410,700);enemy.hp=enemy.maxHp=500;enemy.speed=0;enemy.cooldown=100;
  game.hitEnemy(enemy,20,0,'ranged');assert.ok(enemy.slowTime<game.actions.ranged.cooldown);
  run(game,.61);assert.equal(enemy.slowTime,0);
  game.hitEnemy(enemy,52,0,'melee');run(game,.4);const remaining=enemy.slowTime;
  game.hitEnemy(enemy,6,0,'ranged');assert.equal(enemy.slowTime,remaining,'a weaker refresh must not shorten existing control');
});

function rageBossArena(name) {
  const game=bossArena(),boss=game.boss;
  game.player.x=1100;game.player.y=700;boss.x=400;boss.y=700;
  game.hitEnemy(boss,BOSS.hp/2+1);boss.nextSkill=name;boss.skillCooldown=0;
  return game;
}

test('phase-two barrage adds a delayed half-gap-offset ring from its warned origin', () => {
  const game=rageBossArena('barrage'),boss=game.boss;
  game.update(1/120);const firstAngle=boss.cast.angle;
  game.updateBoss(boss,.8);assert.equal(game.projectiles.length,20);assert.equal(boss.pending.length,1);
  const queued=boss.pending[0];assert.equal(queued.x,400);assert.equal(queued.y,700);
  assert.ok(Math.abs(queued.angle-firstAngle-Math.PI/20)<1e-10);
  game.updateBoss(boss,.64);assert.equal(game.projectiles.length,20);
  assert.ok(boss.x>400,'Boss may pursue, but the second ring stays at its marked origin');
  game.updateBoss(boss,.02);assert.equal(game.projectiles.length,40);assert.equal(boss.pending.length,0);
  assert.ok(game.projectiles.slice(20).every(shot=>shot.x===400&&shot.y===700));
  assert.ok(Math.abs(Math.atan2(game.projectiles[20].vy,game.projectiles[20].vx)-queued.angle)<1e-10);
});

test('phase-two slam expands its warning and locks a delayed explosion at the player position', () => {
  const game=rageBossArena('slam'),boss=game.boss;game.player.x=530;boss.speed=0;boss.cooldown=100;
  game.update(1/120);assert.equal(boss.cast.radius,185);run(game,.92);
  assert.equal(game.player.hp,74);assert.equal(boss.pending.length,1);
  assert.equal(boss.pending[0].name,'echo');assert.equal(boss.pending[0].x,530);
  run(game,.7);assert.equal(game.player.hp,74,'the follow-up never lands before its warning ends');
  run(game,.16);assert.equal(game.player.hp,52);assert.equal(boss.pending.length,0);
});

test('moving away or taking cover avoids the marked phase-two explosion', () => {
  const dodged=rageBossArena('slam');dodged.player.x=530;dodged.boss.speed=0;dodged.boss.cooldown=100;
  dodged.update(1/120);run(dodged,.92);const marker=dodged.boss.pending[0];
  run(dodged,.6,{moveX:1});assert.equal(marker.x,530,'the warning does not chase the player');
  run(dodged,.3);assert.equal(dodged.player.hp,74);
  const covered=rageBossArena('slam');covered.boss.x=720;covered.boss.y=440;covered.boss.speed=0;covered.boss.cooldown=100;
  covered.player.x=720;covered.player.y=612.5;covered.update(1/120);run(covered,.92);
  assert.equal(covered.player.hp,100);assert.equal(covered.boss.pending[0].name,'echo');
  covered.player.y=495.5;assert.ok(distance(covered.player,covered.boss.pending[0])<118);
  run(covered,.9);assert.equal(covered.player.hp,100,'walls block even the overlapping follow-up area');
});

test('phase-two charge re-aims exactly once with a new warning and allows a sidestep', () => {
  const game=rageBossArena('charge'),boss=game.boss,casts=[];
  boss.x=300;game.player.x=900;game.onEvent=e=>{if(e.type==='bossCast')casts.push(e);};
  game.update(1/120);assert.equal(boss.cast.chain,1);run(game,1.62);
  assert.equal(boss.charge,null);assert.equal(boss.cast.chain,2);assert.ok(boss.cast.remaining>.6);
  assert.ok(Math.abs(Math.abs(boss.cast.angle)-Math.PI)<.01,'second dash re-aims toward the player behind the Boss');
  const x=boss.x;game.player.y=790;run(game,.55);assert.equal(boss.x,x,'second dash waits through its warning');
  run(game,.12);assert.equal(boss.charge.chain,2);run(game,.9);
  assert.equal(boss.charge,null);assert.equal(boss.cast,null);assert.equal(casts.length,2);
  assert.equal(game.player.hp,76,'sidestep avoids the second hit');
});

test('phase-two pending barrages, explosions and second-charge warnings freeze and clear on victory', () => {
  for(const name of ['barrage','slam','charge']) {
    const game=rageBossArena(name),boss=game.boss;
    if(name==='slam'){game.player.x=530;boss.speed=0;boss.cooldown=100;}
    if(name==='charge'){boss.x=300;game.player.x=900;}
    game.update(1/120);run(game,name==='charge'?1.62:name==='slam'?.92:.82);
    assert.ok(name==='charge'?boss.cast?.chain===2:boss.pending.length>0,name);
    game.pause();const frozen=JSON.stringify({boss,shots:game.projectiles,player:game.player});run(game,10);
    assert.equal(JSON.stringify({boss,shots:game.projectiles,player:game.player}),frozen,name);
    game.resume();game.hitEnemy(boss,10000);assert.equal(game.state,'won');assert.equal(boss.pending.length,0);
    assert.equal(boss.cast,null);assert.equal(boss.charge,null);assert.equal(game.projectiles.length,0);
    game.start();assert.equal(game.boss,null);
  }
});

test('entering rage mid-cast keeps the original warning and does not retroactively add follow-ups', () => {
  for(const name of ['barrage','slam','charge']) {
    const game=bossArena(),boss=game.boss;boss.x=400;boss.y=700;game.player.x=name==='slam'?530:1100;game.player.y=700;
    boss.nextSkill=name;boss.skillCooldown=0;game.update(1/120);
    const before=JSON.stringify(boss.cast);game.hitEnemy(boss,BOSS.hp/2+1);
    assert.equal(JSON.stringify(boss.cast),before);
    run(game,.95);assert.equal(boss.pending.length,0,name);
    if(name==='charge')assert.equal(boss.charge.followups,0);
  }
});
