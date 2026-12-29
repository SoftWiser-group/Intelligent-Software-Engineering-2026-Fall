// 自动化验收脚本：用 Chrome DevTools Protocol 驱动 headless Chrome，
// 逐条验证 BRIEF 的自动化契约（R1–R5、R7/R8 的关键点）。
// 用法：node tools/cdp-check.mjs   （需要 dev server 已在 127.0.0.1:5173 跑）
import { spawn } from 'node:child_process';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const URL = 'http://127.0.0.1:5173/';
const PORT = 9333;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const logs = [];
const errors = [];

const profile = await mkdtemp(join(tmpdir(), 'cdp-3dgs-'));
const chrome = spawn(CHROME, [
  '--headless=new',
  `--remote-debugging-port=${PORT}`,
  `--user-data-dir=${profile}`,
  '--window-size=1920,1080',
  '--hide-scrollbars',
  '--enable-unsafe-swiftshader',
  '--disable-gpu-sandbox',
  '--no-first-run',
  '--no-default-browser-check',
  'about:blank',
], { stdio: 'ignore' });

async function getWsUrl() {
  for (let i = 0; i < 60; i++) {
    try {
      const res = await fetch(`http://127.0.0.1:${PORT}/json/list`);
      const list = await res.json();
      const page = list.find((t) => t.type === 'page');
      if (page?.webSocketDebuggerUrl) return page.webSocketDebuggerUrl;
    } catch { /* not up yet */ }
    await sleep(250);
  }
  throw new Error('Chrome CDP 没起来');
}

const wsUrl = await getWsUrl();
const ws = new WebSocket(wsUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

let nextId = 1;
const pending = new Map();
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message)); else resolve(msg.result);
    return;
  }
  if (msg.method === 'Runtime.consoleAPICalled') {
    const text = (msg.params.args || []).map((a) => a.value ?? a.description ?? a.type).join(' ');
    logs.push(`[${msg.params.type}] ${text}`);
    if (msg.params.type === 'error') errors.push(text);
  }
  if (msg.method === 'Runtime.exceptionThrown') {
    const d = msg.params.exceptionDetails;
    errors.push(`exception: ${d.exception?.description || d.text}`);
  }
  if (msg.method === 'Log.entryAdded') {
    const e = msg.params.entry;
    logs.push(`[log:${e.level}] ${e.text}`);
    if (e.level === 'error') errors.push(e.text);
  }
};
function send(method, params = {}) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expr, awaitPromise = false) {
  const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
}
async function waitFor(expr, timeoutMs, label) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    try { if (await evaluate(expr)) return Date.now() - t0; } catch { /* retry */ }
    await sleep(400);
  }
  throw new Error(`等待超时(${label}): ${expr}`);
}
async function mouse(type, x, y, button = 'left', clicks = 1) {
  await send('Input.dispatchMouseEvent', {
    type, x, y, button: type === 'mouseMoved' ? 'none' : button, buttons: 1, clickCount: clicks,
  });
}

const results = [];
const check = (name, ok, detail) => {
  results.push({ name, ok: !!ok, detail });
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}  ${detail ?? ''}`);
};

await send('Runtime.enable');
await send('Log.enable');
await send('Page.enable');
const t0 = Date.now();
await send('Page.navigate', { url: URL });

// R7: 首帧/载入时间
const loadMs = await waitFor('!!(window.__APP__ && window.__APP__.state.layers.size === 2)', 60000, '两个图层载入');
check('R7 页面载入 + 两图层就绪', loadMs < 30000, `${(loadMs / 1000).toFixed(1)}s`);

// 契约元素唯一性
const contract = await evaluate(`(() => {
  const sels = ['#viewer','[data-layer="gallery"]','[data-layer="rings"]','[data-tool="rect"]',
    '[data-action="delete"]','[data-action="undo"]','[data-action="redo"]',
    '[data-transform="scale-down"]','[data-transform="reset"]'];
  return sels.map(s => [s, document.querySelectorAll(s).length]);
})()`);
check('契约选择器均唯一且存在', contract.every(([, n]) => n === 1), JSON.stringify(contract));
const hasCanvas = await evaluate(`!!document.querySelector('#viewer canvas')`);
check('#viewer 内含 canvas', hasCanvas);

const info = await evaluate(`({
  counts: [...__APP__.state.layers.values()].map(l => [l.key, l.data.count]),
  alive: [...__APP__.state.layers.values()].map(l => l.alive),
  scale: __APP__.state.scale,
  vis: [...__APP__.state.layers.values()].map(l => l.visible),
})`);
check('初始状态：两图层可见 / 单位变换', info.vis.every(Boolean) && info.scale === 1, JSON.stringify(info));

// 画质基线：画面确实有东西
const s0 = await evaluate('__APP__.debugSample()');
check('渲染出可见内容（非全黑）', s0.litFrac > 0.02, JSON.stringify(s0));

// R1: 图层显隐
await evaluate(`document.querySelector('[data-layer="gallery"]').click()`);
await sleep(300);
const s1 = await evaluate('__APP__.debugSample()');
const vis1 = await evaluate(`[...__APP__.state.layers.values()].map(l => [l.key, l.visible])`);
check('R1 关闭 gallery 后画面变化（点更少/更暗）', s1.litFrac < s0.litFrac, `before=${s0.litFrac} after=${s1.litFrac} ${JSON.stringify(vis1)}`);
await evaluate(`document.querySelector('[data-layer="gallery"]').click()`);
await sleep(300);
const s2 = await evaluate('__APP__.debugSample()');
check('R1 再点恢复 gallery', Math.abs(s2.litFrac - s0.litFrac) < 0.02, `restored=${s2.litFrac}`);

// R4: 缩放
await evaluate(`document.querySelector('[data-transform="scale-down"]').click()`);
await evaluate(`document.querySelector('[data-transform="scale-down"]').click()`);
await sleep(300);
const scale2 = await evaluate('__APP__.state.scale');
const s3 = await evaluate('__APP__.debugSample()');
check('R4 两次缩小 → scale=0.25 且画面变小', Math.abs(scale2 - 0.25) < 1e-9 && s3.litFrac < s0.litFrac, `scale=${scale2} lit=${s3.litFrac}`);
await evaluate(`document.querySelector('[data-transform="reset"]').click()`);
await sleep(200);
const scaleR = await evaluate('__APP__.state.scale');
check('R4 重置回 1', Math.abs(scaleR - 1) < 1e-9, `scale=${scaleR}`);

// R2: 矩形框选 + 删除（真实鼠标事件）
await evaluate(`document.querySelector('[data-tool="rect"]').click()`);
await mouse('mousePressed', 700, 320);
await mouse('mouseMoved', 900, 500);
await mouse('mouseMoved', 1200, 760);
await mouse('mouseReleased', 1200, 760);
await sleep(500);
const sel = await evaluate('__APP__.state.selected');
check('R2 框选命中点', sel > 0, `selected=${sel}`);

const before = await evaluate('[...__APP__.state.layers.values()].map(l => l.alive)');
await evaluate(`document.querySelector('[data-action="delete"]').click()`);
await sleep(400);
const after = await evaluate('[...__APP__.state.layers.values()].map(l => l.alive)');
const s4 = await evaluate('__APP__.debugSample()');
const removed = before.reduce((a, b) => a + b, 0) - after.reduce((a, b) => a + b, 0);
check('R2 删除后存活数下降 = 选中数', removed === sel, `removed=${removed} sel=${sel} alive=${JSON.stringify(after)}`);

// R3/R5: 撤销 / 重做
await evaluate(`document.querySelector('[data-action="undo"]').click()`);
await sleep(400);
const undone = await evaluate('[...__APP__.state.layers.values()].map(l => l.alive)');
const s5 = await evaluate('__APP__.debugSample()');
check('R3 撤销删除 → 点数回到删除前', JSON.stringify(undone) === JSON.stringify(before), `undone=${JSON.stringify(undone)} lit=${s5.litFrac} vs 删除后 ${s4.litFrac}`);
await evaluate(`document.querySelector('[data-action="redo"]').click()`);
await sleep(400);
const redone = await evaluate('[...__APP__.state.layers.values()].map(l => l.alive)');
check('R5 重做 → 回到删除后', JSON.stringify(redone) === JSON.stringify(after), `redone=${JSON.stringify(redone)}`);

// R5: 至少 10 步历史，逐步回退到初态
await evaluate(`(() => {
  // 10 次不同区域的框选+删除
  const layers = [...__APP__.state.layers.values()];
  for (let k = 0; k < 10; k++) {
    const x0 = -0.9 + k * 0.17, y0 = -0.8 + k * 0.05;
    __APP__.selectInRect({ x0, x1: x0 + 0.14, y0, y1: y0 + 0.3 });
    __APP__.deleteSelection();
  }
})()`);
await sleep(300);
const deep = await evaluate('__APP__.state.cursor');
for (let i = 0; i < 10; i++) {
  await evaluate(`document.querySelector('[data-action="undo"]').click()`);
}
await sleep(400);
const backHist = await evaluate('({cursor: __APP__.state.cursor, alive: [...__APP__.state.layers.values()].map(l => l.alive)})');
check('R5 10+ 步历史全部回退后回到删除前状态',
  backHist.alive[0] === before[0] && backHist.alive[1] === before[1],
  `cursor=${deep}→${backHist.cursor} alive=${JSON.stringify(backHist.alive)} vs ${JSON.stringify(before)}`);

// 空操作抗造
await evaluate(`document.querySelector('[data-action="undo"]').click()`);
await evaluate(`document.querySelector('[data-action="redo"]').click()`);
const afterNoop = await evaluate('__APP__.state.layers.size');
check('R8 空历史 / 重复点按不崩', afterNoop === 2);

// 拖入坏文件：用 DataTransfer 构造 drop 事件
const badDrop = await evaluate(`(async () => {
  const dt = new DataTransfer();
  dt.items.add(new File(['not a ply at all'], 'bad.txt', { type: 'text/plain' }));
  const ev = new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true });
  window.dispatchEvent(ev);
  await new Promise(r => setTimeout(r, 300));
  return { layers: __APP__.state.layers.size, toast: document.querySelector('#toast').textContent };
})()`, true);
check('R8 拖入坏文件：报错提示且场景仍在', badDrop.layers === 2 && /只接受|失败|错误/.test(badDrop.toast), JSON.stringify(badDrop));

const badDrop2 = await evaluate(`(async () => {
  const dt = new DataTransfer();
  const bad = new Uint8Array(4000); // 伪 PLY：头里写 end_header 但数据截断
  const head = new TextEncoder().encode('ply\\nformat binary_little_endian 1.0\\nelement vertex 100\\nproperty float x\\nproperty float y\\nproperty float z\\nend_header\\n');
  bad.set(head, 0);
  dt.items.add(new File([bad], 'trunc.ply'));
  window.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
  await new Promise(r => setTimeout(r, 300));
  return { layers: __APP__.state.layers.size, toast: document.querySelector('#toast').textContent };
})()`, true);
check('R8 拖入截断的 .ply：明确报错、不静默', badDrop2.layers === 2 && /截断|失败/.test(badDrop2.toast), JSON.stringify(badDrop2));

// 帧时间（headless SwiftShader 只作粗略参考）
const fpsInfo = await evaluate(`(async () => {
  const t0 = performance.now();
  let n = 0;
  await new Promise(res => {
    function loop() { n++; if (performance.now() - t0 > 1500) return res(); requestAnimationFrame(loop); }
    requestAnimationFrame(loop);
  });
  const dt = performance.now() - t0;
  return { frames: n, ms: +dt.toFixed(0), fps: +(n / dt * 1000).toFixed(1), gpu: __APP__.renderer.getContext().getParameter(__APP__.renderer.getContext().VERSION) };
})()`, true);
results.push({ name: '帧率（headless 软件渲染，仅参考）', ok: true, detail: JSON.stringify(fpsInfo) });
console.log('INFO  帧率（headless 软件渲染，仅参考）', JSON.stringify(fpsInfo));

// 切标签页回来
await evaluate(`Object.defineProperty(document, 'hidden', { value: true, configurable: true }); document.dispatchEvent(new Event('visibilitychange'));`);
await sleep(500);
await evaluate(`Object.defineProperty(document, 'hidden', { value: false, configurable: true }); document.dispatchEvent(new Event('visibilitychange'));`);
await sleep(600);
const afterTab = await evaluate('__APP__.debugSample()');
check('R8 切标签页回来后仍正常渲染', afterTab.litFrac > 0.01, JSON.stringify(afterTab));

// 截图留证
const shot = await send('Page.captureScreenshot', { format: 'png' });
const { writeFile } = await import('node:fs/promises');
await writeFile('artifacts/round1.png', Buffer.from(shot.data, 'base64'));

const summary = { pass: results.filter((r) => r.ok).length, fail: results.filter((r) => !r.ok).length, errors, results };
console.log('\n=== 控制台错误 ===');
console.log(errors.length ? errors.join('\n') : '(无)');
console.log(`\n=== 汇总：${summary.pass} pass / ${summary.fail} fail ===`);
await writeFile('artifacts/round1-report.json', JSON.stringify(summary, null, 2));

ws.close();
chrome.kill();
await sleep(300);
await rm(profile, { recursive: true, force: true }).catch(() => {});
process.exit(summary.fail ? 1 : 0);
