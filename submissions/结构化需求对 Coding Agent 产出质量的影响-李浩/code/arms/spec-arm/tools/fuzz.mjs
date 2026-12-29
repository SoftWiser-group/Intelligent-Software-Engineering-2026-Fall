// R8 压力测试：随机狂点契约按钮 + 随机框选拖拽，最后要求页面仍正常、历史可全部回退。
import { spawn } from 'node:child_process';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const PORT = 9335;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const profile = await mkdtemp(join(tmpdir(), 'cdp-fuzz-'));
const chrome = spawn(CHROME, [
  '--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  '--window-size=1920,1080', '--hide-scrollbars', '--enable-unsafe-swiftshader',
  '--no-first-run', '--no-default-browser-check', 'about:blank',
], { stdio: 'ignore' });

async function wsUrl() {
  for (let i = 0; i < 60; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      const p = list.find((t) => t.type === 'page');
      if (p?.webSocketDebuggerUrl) return p.webSocketDebuggerUrl;
    } catch { }
    await sleep(250);
  }
  throw new Error('no cdp');
}
const ws = new WebSocket(await wsUrl());
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let id = 1;
const pending = new Map();
const errors = [];
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) {
    const { resolve, reject } = pending.get(m.id);
    pending.delete(m.id);
    m.error ? reject(new Error(m.error.message)) : resolve(m.result);
    return;
  }
  if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') {
    errors.push((m.params.args || []).map((a) => a.value ?? a.description).join(' '));
  }
  if (m.method === 'Runtime.exceptionThrown') {
    errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
  }
};
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const i = id++;
  pending.set(i, { resolve, reject });
  ws.send(JSON.stringify({ id: i, method, params }));
});
const evaluate = async (expression) => {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
};

await send('Runtime.enable');
await send('Page.enable');
await send('Page.navigate', { url: 'http://127.0.0.1:5173/' });
for (let i = 0; i < 200; i++) {
  if (await evaluate('!!(window.__APP__ && __APP__.state.layers.size === 2)')) break;
  await sleep(250);
}

const BUTTONS = ['[data-tool="rect"]', '[data-action="delete"]', '[data-action="undo"]',
  '[data-action="redo"]', '[data-transform="scale-down"]', '[data-transform="reset"]',
  '[data-layer="gallery"]', '[data-layer="rings"]'];

let seed = 12345;
const rand = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };

const N = 160;
for (let i = 0; i < N; i++) {
  const r = rand();
  if (r < 0.45) {
    // 随机点按钮（含连续重复点同一个）
    const sel = BUTTONS[Math.floor(rand() * BUTTONS.length)];
    await evaluate(`document.querySelector('${sel}').click()`);
  } else if (r < 0.75) {
    // 随机框选拖拽（真实鼠标事件）；先确保在 rect 模式
    await evaluate(`(() => { const b = document.querySelector('[data-tool="rect"]');
      if (!b.classList.contains('active')) b.click(); })()`);
    const x0 = 200 + rand() * 1400, y0 = 150 + rand() * 700;
    const x1 = x0 + (rand() - 0.5) * 900, y1 = y0 + (rand() - 0.5) * 600;
    await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: x0, y: y0, button: 'left', buttons: 1, clickCount: 1 });
    await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: (x0 + x1) / 2, y: (y0 + y1) / 2, button: 'left', buttons: 1 });
    await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: x1, y: y1, button: 'left', buttons: 1, clickCount: 1 });
  } else {
    // 键盘
    const key = ['Delete', 'z', 'Escape', 'y'][Math.floor(rand() * 4)];
    try {
      await send('Input.dispatchKeyEvent', { type: 'keyDown', key });
      await send('Input.dispatchKeyEvent', { type: 'keyUp', key });
    } catch { /* 合成按键可能不被接受，忽略 */ }
  }
}
await sleep(600);

const mid = await evaluate(`({
  layers: __APP__.state.layers.size,
  scale: __APP__.state.scale,
  cursor: __APP__.state.cursor,
  hist: __APP__.state.history.length,
  alive: [...__APP__.state.layers.values()].map(l => l.alive),
})`);
const shot1 = await evaluate('__APP__.debugSample()');

// 全部撤销 → 点数必须回到 1,000,000（初态）
await evaluate(`(() => { for (let i = 0; i < 200; i++) { try { __APP__.undo(); } catch (e) {} } })()`);
await sleep(600);
const end = await evaluate(`({
  cursor: __APP__.state.cursor,
  scale: __APP__.state.scale,
  alive: [...__APP__.state.layers.values()].map(l => l.alive),
  vis: [...__APP__.state.layers.values()].map(l => l.visible),
})`);
const shot2 = await evaluate('__APP__.debugSample()');

const total = end.alive.reduce((a, b) => a + b, 0);
const ok = total === 1000000 && shot2.litFrac > 0.05 && errors.length === 0;
console.log('mid ', JSON.stringify(mid), 'lit=', shot1.litFrac);
console.log('end ', JSON.stringify(end), 'lit=', shot2.litFrac, 'total=', total);
console.log('console errors:', errors.length ? errors.join('\n') : '(无)');
console.log(ok ? 'PASS fuzz：' + N + ' 次随机操作后仍可回退到初态（1,000,000 点）' : 'FAIL fuzz');

const shot = await send('Page.captureScreenshot', { format: 'png' });
await writeFile('artifacts/fuzz-after.png', Buffer.from(shot.data, 'base64'));
await writeFile('artifacts/fuzz-report.json', JSON.stringify({ mid, end, shot1, shot2, errors }, null, 2));

ws.close();
chrome.kill();
await sleep(200);
await rm(profile, { recursive: true, force: true }).catch(() => {});
process.exit(ok ? 0 : 1);
