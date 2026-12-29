// 无头 Chrome 冒烟测试：走一遍自动化契约，抓控制台报错与截图。
// 用法：node tools/smoke.mjs   （先 npm run dev）
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import fs from "node:fs";

const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const PORT = 9333;
const URL = process.env.SMOKE_URL || "http://127.0.0.1:5174/";
const OUT = process.env.SMOKE_OUT || "tools/shots";
fs.mkdirSync(OUT, { recursive: true });

const profile = mkdtempSync(join(tmpdir(), "cdp-"));
const chrome = spawn(CHROME, [
  "--headless=new",
  `--remote-debugging-port=${PORT}`,
  `--user-data-dir=${profile}`,
  "--window-size=960,600",
  "--use-angle=swiftshader",
  "--enable-unsafe-swiftshader",
  "--no-first-run",
  "--no-default-browser-check",
  "--disable-features=Translate",
  "about:blank",
], { stdio: "ignore" });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function newTarget() {
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/new?about:blank`, { method: "PUT" });
      if (r.ok) return await r.json();
    } catch {}
    await sleep(300);
  }
  throw new Error("chrome 没起来");
}

class CDP {
  constructor(wsUrl) {
    this.id = 0;
    this.pending = new Map();
    this.events = [];
    this.ws = new WebSocket(wsUrl);
    this.ready = new Promise((res, rej) => {
      this.ws.addEventListener("open", () => res());
      this.ws.addEventListener("error", (e) => rej(e));
    });
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { res, rej } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        msg.error ? rej(new Error(msg.error.message)) : res(msg.result);
      } else if (msg.method) {
        this.events.push(msg);
      }
    });
  }
  async send(method, params = {}) {
    await this.ready;
    const id = ++this.id;
    this.ws.send(JSON.stringify({ id, method, params }));
    return new Promise((res, rej) => this.pending.set(id, { res, rej }));
  }
  async eval(expr) {
    const r = await this.send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + " " + (r.exceptionDetails.exception?.description || ""));
    return r.result.value;
  }
  async shot(name) {
    const r = await this.send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(join(OUT, name + ".png"), Buffer.from(r.data, "base64"));
  }
  async mouse(type, x, y, extra = {}) {
    await this.send("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1, ...extra });
  }
}

const problems = [];
const logs = [];

try {
  const target = await newTarget();
  const cdp = new CDP(target.webSocketDebuggerUrl);
  await cdp.ready;
  await cdp.send("Runtime.enable");
  await cdp.send("Log.enable");
  await cdp.send("Page.enable");
  await cdp.send("Page.navigate", { url: URL });

  // 等两个图层都载入
  const t0 = Date.now();
  let loaded = false;
  for (let i = 0; i < 240; i++) {
    await sleep(500);
    try {
      loaded = await cdp.eval(`!!(window.__editor && window.__editor.LAYERS.size === 2 && !window.__editor.loading)`);
    } catch {}
    if (loaded) break;
  }
  const firstFrameS = ((Date.now() - t0) / 1000).toFixed(1);
  await sleep(1200);
  await cdp.shot("01-initial");

  const info = await cdp.eval(`JSON.stringify({
    alive: window.__editor.alive,
    layers: [...window.__editor.LAYERS.keys()],
    scale: window.__editor.state.scale,
    visible: [...window.__editor.LAYERS.values()].map(l => l.visible),
    fps: (document.getElementById('fps')||{}).textContent,
    canvas: !!document.querySelector('#viewer canvas'),
    dpr: devicePixelRatio,
    size: [document.querySelector('#viewer canvas').width, document.querySelector('#viewer canvas').height]
  })`);

  // ---- 契约：矩形框选 → 删除 → 撤销 ----
  const alive0 = await cdp.eval("window.__editor.alive");
  await cdp.eval(`document.querySelector('[data-tool="rect"]').click()`);
  await cdp.mouse("mousePressed", 700, 380);
  await cdp.mouse("mouseMoved", 1000, 700, { buttons: 1 });
  await sleep(120);
  await cdp.shot("02-dragging");
  await cdp.mouse("mouseReleased", 1000, 700);
  await sleep(400);
  const selCount = await cdp.eval("(window.__editor.state.selection||[]).reduce((a,p)=>a+p.indices.length,0)");
  await cdp.shot("03-selected");

  await cdp.eval(`document.querySelector('[data-action="delete"]').click()`);
  await sleep(600);
  const alive1 = await cdp.eval("window.__editor.alive");
  await cdp.shot("04-deleted");

  await cdp.eval(`document.querySelector('[data-action="undo"]').click()`);
  await sleep(600);
  const alive2 = await cdp.eval("window.__editor.alive");
  await cdp.shot("05-undone");

  await cdp.eval(`document.querySelector('[data-action="redo"]').click()`);
  await sleep(400);
  const alive3 = await cdp.eval("window.__editor.alive");

  // ---- 契约：变换 ----
  await cdp.eval(`document.querySelector('[data-transform="scale-down"]').click(); document.querySelector('[data-transform="scale-down"]').click();`);
  await sleep(400);
  const scale2 = await cdp.eval("window.__editor.root.scale.x");
  await cdp.shot("06-scaled");
  await cdp.eval(`document.querySelector('[data-transform="reset"]').click()`);
  await sleep(400);
  const scaleR = await cdp.eval("window.__editor.root.scale.x");

  // ---- 契约：图层开关 ----
  await cdp.eval(`document.querySelector('[data-layer="gallery"]').click()`);
  await sleep(500);
  const vis = await cdp.eval("[...window.__editor.LAYERS.values()].map(l=>l.visible)");
  await cdp.shot("07-gallery-off");
  await cdp.eval(`document.querySelector('[data-layer="gallery"]').click()`);
  await sleep(300);

  // ---- 连续 12 步删除再逐步回退 ----
  const before12 = await cdp.eval("window.__editor.alive");
  await cdp.eval(`(() => {
    const ed = window.__editor;
    for (let i = 0; i < 12; i++) {
      ed.selectInRect(400 + i, 200, 1200, 800);
      ed.deleteSelection();
    }
  })()`);
  await sleep(500);
  const after12 = await cdp.eval("window.__editor.alive");
  await cdp.eval(`(() => { for (let i = 0; i < 12; i++) window.__editor.undo(); })()`);
  await sleep(500);
  const restored = await cdp.eval("window.__editor.alive");
  await cdp.shot("08-after-undo12");

  // ---- 拖拽性能：模拟旋转 30 帧 ----
  await cdp.eval(`document.querySelector('[data-tool="rect"]').click()`);
  await cdp.eval(`(() => { window.__frames = []; let last = performance.now();
    window.__rafCount = 0; const f = () => { window.__rafCount++; requestAnimationFrame(f); }; requestAnimationFrame(f); })()`);
  await cdp.mouse("mousePressed", 800, 450);
  for (let i = 1; i <= 30; i++) {
    await cdp.mouse("mouseMoved", 800 + i * 8, 450 + i * 2, { buttons: 1 });
    await sleep(16);
  }
  await cdp.mouse("mouseReleased", 1040, 510);
  await sleep(600);
  const fps = await cdp.eval("document.getElementById('fps').textContent");

  console.log(JSON.stringify({
    firstFrameS, info: JSON.parse(info), selCount, alive0, alive1, alive2, alive3,
    scale2, scaleR, vis, before12, after12, restored, fps,
  }, null, 2));

  const errs = cdp.events.filter((e) =>
    (e.method === "Runtime.exceptionThrown") ||
    (e.method === "Runtime.consoleAPICalled" && e.params.type === "error") ||
    (e.method === "Log.entryAdded" && e.params.entry.level === "error")
  );
  for (const e of errs) console.log("ERR", JSON.stringify(e.params).slice(0, 400));
  if (!errs.length) console.log("NO-PAGE-ERRORS");
} catch (err) {
  console.log("SMOKE-FAIL", err.message);
  process.exitCode = 1;
} finally {
  chrome.kill();
}
