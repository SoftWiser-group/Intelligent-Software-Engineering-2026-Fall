// 精简冒烟：契约选择器走一遍 + 状态断言 + 截图（软件光栅下也能很快跑完）
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import fs from "node:fs";

const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const PORT = 9334;
const URL = process.env.SMOKE_URL || "http://127.0.0.1:5174/";
const OUT = process.env.SMOKE_OUT || "tools/shots";
fs.mkdirSync(OUT, { recursive: true });

const profile = mkdtempSync(join(tmpdir(), "cdp2-"));
const chrome = spawn(CHROME, [
  "--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  "--window-size=900,600", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
  "--no-first-run", "--no-default-browser-check", "about:blank",
], { stdio: "ignore" });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const t0 = Date.now();

class CDP {
  constructor(wsUrl) {
    this.id = 0; this.pending = new Map(); this.events = [];
    this.ws = new WebSocket(wsUrl);
    this.ready = new Promise((res, rej) => {
      this.ws.addEventListener("open", () => res());
      this.ws.addEventListener("error", rej);
    });
    this.ws.addEventListener("message", (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && this.pending.has(m.id)) {
        const { res, rej } = this.pending.get(m.id); this.pending.delete(m.id);
        m.error ? rej(new Error(m.error.message)) : res(m.result);
      } else if (m.method) this.events.push(m);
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
    if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 300));
    return r.result.value;
  }
  async shot(name) {
    for (let i = 0; i < 3; i++) {
      try {
        const r = await this.send("Page.captureScreenshot", { format: "png" });
        fs.writeFileSync(join(OUT, name + ".png"), Buffer.from(r.data, "base64"));
        return true;
      } catch { await sleep(400); }
    }
    console.log("shot-fail", name);
    return false;
  }
  mouse(type, x, y, extra = {}) {
    return this.send("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1, ...extra });
  }
}

const out = {};
try {
  let target;
  for (let i = 0; i < 40; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/new?about:blank`, { method: "PUT" });
      if (r.ok) { target = await r.json(); break; }
    } catch {}
    await sleep(250);
  }
  const cdp = new CDP(target.webSocketDebuggerUrl);
  await cdp.ready;
  await cdp.send("Runtime.enable");
  await cdp.send("Log.enable");
  await cdp.send("Page.enable");
  await cdp.send("Page.navigate", { url: URL });

  let loaded = false;
  for (let i = 0; i < 120; i++) {
    await sleep(400);
    try { loaded = await cdp.eval("!!(window.__editor && window.__editor.LAYERS.size===2 && !window.__editor.loading)"); } catch {}
    if (loaded) break;
  }
  out.loaded = loaded;
  out.loadSeconds = +((Date.now() - t0) / 1000).toFixed(1);
  await sleep(800);
  await cdp.shot("01-initial");

  out.initial = await cdp.eval(`JSON.stringify({
    alive: __editor.alive,
    perLayer: [...__editor.LAYERS].map(([k,l]) => [k, l.aliveCount, l.visible]),
    scale: __editor.root.scale.x,
    canvas: !!document.querySelector('#viewer canvas'),
    fps: document.getElementById('fps').textContent,
    hist: document.querySelector('#status').textContent.length > 0
  })`);

  // 契约：矩形框选（真实指针拖拽）
  out.alive0 = await cdp.eval("__editor.alive");
  await cdp.eval(`document.querySelector('[data-tool="rect"]').click()`);
  await cdp.mouse("mousePressed", 380, 240);
  await cdp.mouse("mouseMoved", 620, 420, { buttons: 1 });
  await sleep(150);
  await cdp.shot("02-dragging");
  await cdp.mouse("mouseReleased", 620, 420);
  await sleep(500);
  out.selAfterDrag = await cdp.eval("(__editor.state.selection||[]).reduce((a,p)=>a+p.indices.length,0)");
  await cdp.shot("03-selected");

  // 契约：删除
  await cdp.eval(`document.querySelector('[data-action="delete"]').click()`);
  await sleep(600);
  out.aliveAfterDelete = await cdp.eval("__editor.alive");
  await cdp.shot("04-deleted");

  // 契约：撤销 / 重做
  await cdp.eval(`document.querySelector('[data-action="undo"]').click()`);
  await sleep(600);
  out.aliveAfterUndo = await cdp.eval("__editor.alive");
  await cdp.shot("05-undone");
  await cdp.eval(`document.querySelector('[data-action="redo"]').click()`);
  await sleep(500);
  out.aliveAfterRedo = await cdp.eval("__editor.alive");

  // 契约：变换
  await cdp.eval(`(()=>{const b=document.querySelector('[data-transform="scale-down"]');b.click();b.click();})()`);
  await sleep(400);
  out.scaleAfter2x = await cdp.eval("__editor.root.scale.x");
  await cdp.shot("06-scaled");
  await cdp.eval(`document.querySelector('[data-transform="reset"]').click()`);
  await sleep(300);
  out.scaleReset = await cdp.eval("__editor.root.scale.x");

  // 契约：图层开关
  await cdp.eval(`document.querySelector('[data-layer="gallery"]').click()`);
  await sleep(500);
  out.visAfterToggle = await cdp.eval("[...__editor.LAYERS].map(([k,l])=>[k,l.visible,l.mesh.visible])");
  await cdp.shot("07-gallery-off");
  await cdp.eval(`document.querySelector('[data-layer="gallery"]').click()`);
  await sleep(300);

  // 10+ 步历史：连续 12 次整屏删除再回退
  out.aliveBefore12 = await cdp.eval("__editor.alive");
  await cdp.eval(`(()=>{ for (let i=0;i<12;i++){ __editor.selectInRect(200+i,150,820,560); __editor.deleteSelection(); } })()`);
  await sleep(500);
  out.aliveAfter12 = await cdp.eval("__editor.alive");
  await cdp.eval(`(()=>{ for (let i=0;i<12;i++) __editor.undo(); })()`);
  await sleep(600);
  out.aliveRestored12 = await cdp.eval("__editor.alive");
  out.histDepth = await cdp.eval("document.querySelector('#status').textContent");
  await cdp.shot("08-restored");

  // 抗造：重复点击 / 无选区删除 / 越界拖拽
  await cdp.eval(`document.querySelector('[data-action="delete"]').click()`);
  await cdp.eval(`document.querySelector('[data-action="undo"]').click();document.querySelector('[data-action="undo"]').click();`);
  out.errToastCount = await cdp.eval("document.querySelectorAll('#toasts .toast').length");
  await cdp.shot("09-after-spam");

  out.fps = await cdp.eval("document.getElementById('fps').textContent");
  const errs = cdp.events.filter((e) =>
    e.method === "Runtime.exceptionThrown" ||
    (e.method === "Runtime.consoleAPICalled" && e.params.type === "error") ||
    (e.method === "Log.entryAdded" && e.params.entry.level === "error"));
  out.errors = errs.map((e) => JSON.stringify(e.params).slice(0, 300));
  console.log(JSON.stringify(out, null, 2));
} catch (err) {
  console.log("SMOKE-FAIL", err.message);
  console.log(JSON.stringify(out, null, 2));
  process.exitCode = 1;
} finally {
  chrome.kill();
}
