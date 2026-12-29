// 干净的截图工具：载入页面 → 隐藏 UI/toast → 截图（用于人工/模型评估画质）
// 用法：node tools/shot.mjs [输出文件名] [缩放次数]
import { spawn } from 'node:child_process';
import { mkdtemp, rm, mkdir, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const out = process.argv[2] || 'artifacts/clean.png';
const scaleClicks = Number(process.argv[3] || 0);
// 可选：第 4 个参数 "x0,y0,x1,y1"（NDC）→ 先框选并删除，再截图
const selRect = process.argv[4] ? process.argv[4].split(',').map(Number) : null;
const PORT = 9334;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const profile = await mkdtemp(join(tmpdir(), 'cdp-shot-'));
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
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) {
    const { resolve, reject } = pending.get(m.id);
    pending.delete(m.id);
    m.error ? reject(new Error(m.error.message)) : resolve(m.result);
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
const t0 = Date.now();
while (Date.now() - t0 < 60000) {
  if (await evaluate('!!(window.__APP__ && __APP__.state.layers.size === 2)')) break;
  await sleep(300);
}
for (let i = 0; i < scaleClicks; i++) {
  await evaluate(`document.querySelector('[data-transform="scale-down"]').click()`);
}
if (selRect) {
  const info = await evaluate(`(() => {
    __APP__.selectInRect({ x0: ${selRect[0]}, y0: ${selRect[1]}, x1: ${selRect[2]}, y1: ${selRect[3]} });
    const n = [...__APP__.state.layers.values()].reduce((a, l) => a + (l._pending?.length || 0), 0);
    __APP__.deleteSelection();
    return { selected: n, alive: [...__APP__.state.layers.values()].map(l => l.alive) };
  })()`);
  console.log('deleted', JSON.stringify(info));
}
await evaluate(`document.querySelector('#ui').style.display='none';
  document.querySelector('#toast').style.display='none';
  document.querySelector('#status').style.display='none';
  document.querySelectorAll('#toast div').forEach(d=>d.remove());`);
await sleep(700);
// 触发一次渲染并读回像素统计
const stats = await evaluate('__APP__.debugSample()');
const shot = await send('Page.captureScreenshot', { format: 'png' });
await mkdir('artifacts', { recursive: true });
await writeFile(out, Buffer.from(shot.data, 'base64'));
console.log(out, JSON.stringify(stats));
ws.close();
chrome.kill();
await sleep(200);
await rm(profile, { recursive: true, force: true }).catch(() => {});
