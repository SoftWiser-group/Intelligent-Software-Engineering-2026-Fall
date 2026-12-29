import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';
import { preview } from 'vite';

const root = fileURLToPath(new URL('../', import.meta.url));
const OUT = path.join(root, 'test-results');
await fs.mkdir(OUT, { recursive: true });
const errors = [];
const report = {
  testedAt: new Date().toISOString(),
  project: 'code/',
  method: 'Headless browser with WebGL and the production build. After menu/start, automatic animation is stopped in browser memory. Mechanics are driven with a fixed 1/120 s dt or current public game methods. These are component and integration checks.',
  checks: {},
};
async function openBrowser() {
  const options = {
    headless: true,
    args: process.platform === 'win32' ? ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] : [],
  };
  if (process.env.BROWSER_PATH) {
    report.browser = 'custom';
    return chromium.launch({ ...options, executablePath: process.env.BROWSER_PATH });
  }
  for (const channel of ['msedge', 'chrome']) {
    try {
      report.browser = channel;
      return await chromium.launch({ ...options, channel });
    } catch {
      console.warn(`Could not launch ${channel}.`);
    }
  }
  throw new Error('Install Edge or Chrome, or set BROWSER_PATH to a Chromium-based browser executable.');
}

let browser, server, page;
const shot = async name => {
  const filename = `${name}.png`;
  await page.screenshot({ path: path.join(OUT, filename) });
  return filename;
};
try {
  await fs.access(path.join(root, 'dist', 'index.html')).catch(() => {
    throw new Error('Build the game with npm run build first.');
  });
  server = await preview({ root, preview: { host: '127.0.0.1', strictPort: false }, logLevel: 'error' });
  report.url = server.resolvedUrls.local[0];
  browser = await openBrowser();
  report.version = browser.version();
  page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  page.on('pageerror', e => errors.push({ type: 'pageerror', message: e.message }));
  page.on('console', m => {
    if (m.type() === 'error') errors.push({ type: 'console', message: m.text(), url: m.location().url });
  });
  await page.goto(report.url, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => window.__game?.state === 'menu', null, { timeout: 90000 });
  report.checks.menu = await page.evaluate(() => ({
    pass: window.__game.state === 'menu' && !document.getElementById('menu').classList.contains('hidden'),
    state: window.__game.state,
    title: document.title,
    canvas: { width: window.__game.renderer.domElement.width, height: window.__game.renderer.domElement.height },
    modelRoots: ['gloop', 'gear', 'arenaScene'].map(k => ({ key: k, children: window.__game.assets[k].children.length })),
  }));
  report.checks.menu.screenshot = await shot('current-menu');
  report.checks.start = await page.evaluate(() => {
    const g = window.__game;
    g.frame = () => {};
    g.startMatch();
    Object.defineProperty(document, 'pointerLockElement', { get: () => g.renderer.domElement, configurable: true });
    const r = { state: g.state, characters: g.chars.length, players: g.chars.filter(c => c.isPlayer).length, bots: g.chars.filter(c => !!c.brain).length, teams: [0, 1].map(t => g.chars.filter(c => c.team === t).length), timeLeft: g.timeLeft };
    r.pass = r.characters === 8 && r.players === 1 && r.bots === 7 && r.teams.every(n => n === 4) && r.timeLeft === 180;
    g.state = 'playing'; g.paused = false;
    const dt = 1 / 120;
    for (let i = 0; i < 360; i++) g.update(dt);
    g.paint.flush(); g.composer.render(); g.renderMinimap();
    return r;
  });
  report.checks.start.screenshot = await shot('current-play');
  report.checks.doubleJump = await page.evaluate(() => {
    const g = window.__game, p = g.player, dt = 1 / 120;
    const I = { mx: 0, mz: 0, yaw: 0, pitch: 0, fire: false, dive: false, jump: false, bomb: false, special: false };
    const run = two => {
      const y0 = g.arena.groundUnder(0, -51, 0.42);
      p.pos.set(0, y0, -51); p.vel.set(0, 0, 0);
      p.dead = false; p.superJump = false; p.launched = false; p.onGround = true; p.airJumps = 1; p.coyote = 0; p.hp = 100;
      let max = 0, second = false, secondAt = null;
      for (let i = 0; i < 240; i++) {
        I.jump = i === 0;
        if (two && !second && i > 5 && !p.onGround && p.vel.y < 0.4) { I.jump = true; second = true; secondAt = i * dt; }
        p.update(dt, I); max = Math.max(max, p.pos.y - y0);
      }
      return { maxHeight: Number(max.toFixed(4)), secondTriggered: second, secondAt, landed: p.onGround, finalY: p.pos.y, baseY: y0 };
    };
    const single = run(false), double = run(true);
    return { pass: single.landed && double.landed && double.secondTriggered && double.maxHeight > single.maxHeight + 0.7, dt, single, double, note: 'Direct Character.update with current input handling and physics; both trials use the same flat spawn platform.' };
  });
  report.checks.breakable = await page.evaluate(() => {
    const g = window.__game, p = g.player, b = g.props.breakables[0];
    const k = g.nav.idx(b.x, b.z);
    const read = () => ({ alive: b.alive, hp: b.hp, terrainHeight: g.arena.heightAt(b.x, b.z), exactHeight: g.arena.heightExact(b.x, b.z), navHeight: g.nav.H[k], navTraversable: g.nav.ok[k], crackedVisible: b.cracked.visible, collisionActive: b.shape.active, playerBreaks: p.stats.breaks });
    p.pos.set(b.x, g.arena.heightAt(b.x, b.z - 5), b.z - 5); p.vel.set(0, 0, 0); p.superJump = false; p.launched = false;
    const before = read();
    const hit = { x: b.x, y: b.base + 0.6, z: b.z };
    const acceptedFirstHit = g.props.hitAt(hit, 150, p);
    const cracked = read();
    const acceptedSecondHit = g.props.hitAt(hit, 150, p);
    const after = read();
    g.camYaw = 0; g.camPitch = -0.12;
    for (let i = 0; i < 15; i++) g.updateCamera(1 / 60);
    p.animate(1 / 60); g.paint.flush(); g.composer.render(); g.renderMinimap();
    return { pass: acceptedFirstHit && acceptedSecondHit && cracked.crackedVisible && !after.alive && !after.collisionActive && after.terrainHeight < before.terrainHeight && after.navHeight < before.navHeight && after.playerBreaks === before.playerBreaks + 1, target: { x: b.x, z: b.z }, before, cracked, after, respawnTimer: b.respawn, note: 'Calls the same Props.hitAt damage entry used by projectile hits with two controlled 150-damage hits; does not validate mouse aiming.' };
  });
  report.checks.breakable.screenshot = await shot('current-crate-broken');
  report.checks.pickup = await page.evaluate(() => {
    const g = window.__game, p = g.player, q = g.props.pickups[0];
    const before = p.stats.pickups;
    const previousItem = q.item;
    g.props.setItem(q, 'shield');
    p.pos.set(q.x, q.base, q.z); p.vel.set(0, 0, 0); p.superJump = false; p.launched = false; p.dead = false;
    g.props.update(1 / 120);
    return { pass: p.shieldHP === 100 && p.buffs.shield === 12 && q.item === null && p.stats.pickups === before + 1, itemBeforeControlledSetup: previousItem, testedItem: 'shield', shieldHP: p.shieldHP, duration: p.buffs.shield, itemAfter: q.item, pickupsBefore: before, pickupsAfter: p.stats.pickups, respawnTimer: q.timer, note: 'Controlled fixture sets the pickup to shield, then exercises normal proximity collection via Props.update.' };
  });
  report.checks.scoreboard = await page.evaluate(() => {
    const g = window.__game;
    g.keys.Tab = true;
    g.update(1 / 120);
    g.paint.flush(); g.composer.render(); g.renderMinimap();
    const el = document.getElementById('scoreboard');
    return { pass: !el.classList.contains('hidden') && el.querySelectorAll('.sbr:not(.head)').length === 8, visible: !el.classList.contains('hidden'), playerRows: el.querySelectorAll('.sbr:not(.head)').length, text: el.innerText };
  });
  report.checks.scoreboard.screenshot = await shot('current-scoreboard');
  report.checks.results = await page.evaluate(() => {
    const g = window.__game;
    g.keys.Tab = false; g.hud.showScoreboard(false, g);
    const beforePlayed = g.records.data.played;
    g.endMatch();
    for (let i = 0; i < 324; i++) g.update(1 / 120);
    g.paint.flush(); g.composer.render();
    const el = document.getElementById('results');
    const saved = JSON.parse(localStorage.getItem('chromaSurge.records.v1'));
    return { pass: !el.classList.contains('hidden') && document.querySelectorAll('#resStats .rrow:not(.head)').length === 8 && g.records.data.played === beforePlayed + 1 && saved.played === g.records.data.played, state: g.state, visible: !el.classList.contains('hidden'), playerRows: document.querySelectorAll('#resStats .rrow:not(.head)').length, beforePlayed, played: g.records.data.played, savedPlayed: saved.played, coverage: g.paint.coverage(), text: el.innerText, note: 'Triggers endMatch and drives its normal delayed results transition; outcome statistics belong to a controlled test, not a full 180-second human match.' };
  });
  await page.locator('#resStats').evaluate(el => Promise.all(el.getAnimations({ subtree: true }).map(a => a.finished)));
  report.checks.results.screenshot = await shot('current-results');
  report.checks.mouseSpike = await page.evaluate(() => {
    const g = window.__game;
    Object.defineProperty(document, 'pointerLockElement', { get: () => g.renderer.domElement, configurable: true });
    g.skipMoves = 0; g.mouseHist = [];
    const mv = x => window.dispatchEvent(new MouseEvent('mousemove', { movementX: x, movementY: 0 }));
    const y0 = g.camYaw;
    for (let i = 0; i < 20; i++) mv(45);
    const yFast = g.camYaw; mv(-900); const ySpike = g.camYaw;
    for (let i = 0; i < 20; i++) mv(80);
    const yFaster = g.camYaw;
    const r = { fastRotationRad: y0 - yFast, spikeRotationRad: yFast - ySpike, fasterRotationRad: ySpike - yFaster };
    r.pass = Math.abs(r.fastRotationRad - 1.98) < 1e-6 && Math.abs(r.spikeRotationRad) < 1e-6 && Math.abs(r.fasterRotationRad - 3.52) < 1e-6;
    r.note = 'Synthetic movement events validate the filter only. Physical mouse/browser Pointer Lock defect reproduction is outside this test.';
    return r;
  });
} catch (e) {
  report.fatal = { message: e.message };
  if (page) await shot('failure-state').catch(() => {});
} finally {
  try {
    await browser?.close();
  } finally {
    await server?.close();
  }
  report.errors = errors;
  report.passCount = Object.values(report.checks).filter(c => c.pass).length;
  report.checkCount = Object.keys(report.checks).length;
  report.allChecksPassed = !report.fatal && report.passCount === 8 && report.checkCount === 8;
  if (!report.allChecksPassed || errors.some(e => e.type === 'pageerror')) process.exitCode = 1;
  await fs.writeFile(path.join(OUT, 'acceptance-results.json'), JSON.stringify(report, null, 2) + '\n', 'utf8');
  console.log(JSON.stringify(report, null, 2));
}
