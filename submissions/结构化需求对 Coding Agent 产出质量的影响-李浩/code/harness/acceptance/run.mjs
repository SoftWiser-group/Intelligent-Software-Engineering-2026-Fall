// 隐藏验收脚本 v2（编辑器级）—— 两组产物用同一份，agent 不可见。
// 零依赖：Node >= 22（全局 WebSocket / fetch）。
//
// 覆盖 R1..R7：多图层、框选删除、撤销、变换、10 步历史、拖拽性能、无报错。
//
// 实现要点（都是踩过的坑）：
//   1. headless 下 Page.captureScreenshot 拿不到 WebGL 内容 -> 一律用 gl.readPixels
//   2. preserveDrawingBuffer 默认 false，呈现后缓冲被清空 -> 页面创建上下文前强制开启
//   3. readPixels 是左下原点 -> 采样时翻成自上而下，才能和 CSS 坐标对齐
//   4. 像素数据不跨进程传输，全部在页面内算完只回统计量

import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve, extname, dirname } from "node:path";

const argv = process.argv.slice(2);
const arg = (n, d) => { const i = argv.indexOf(`--${n}`); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };

const SERVE_DIR = arg("serve", null);
const URL_ARG = arg("url", null);
const OUT = arg("out", null);
const READY_TIMEOUT = Number(arg("ready-timeout", "120")) * 1000;
const PORT = Number(arg("port", "0"));
const PAGE_PATH = arg("path", "");
const DIAG_EXPR = arg("diag-expr", null);
const PERF_BUDGET = Number(arg("perf-budget", "33"));

const CHROME_CANDIDATES = [
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
];

const MIME = {
  ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8", ".wasm": "application/wasm",
  ".splat": "application/octet-stream", ".ksplat": "application/octet-stream",
  ".ply": "application/octet-stream", ".bin": "application/octet-stream",
  ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml",
  ".ico": "image/x-icon", ".map": "application/json",
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function startServer(root) {
  const abs = resolve(root);
  const srv = createServer(async (req, res) => {
    try {
      let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
      if (p.endsWith("/")) p += "index.html";
      const file = resolve(join(abs, p));
      if (!file.startsWith(abs)) { res.writeHead(403).end("forbidden"); return; }
      const body = await readFile(file);
      res.writeHead(200, {
        "content-type": MIME[extname(file).toLowerCase()] || "application/octet-stream",
        "cross-origin-opener-policy": "same-origin",
        "cross-origin-embedder-policy": "require-corp",
        "cache-control": "no-store",
      });
      res.end(body);
    } catch { res.writeHead(404, { "content-type": "text/plain" }).end("not found"); }
  });
  await new Promise((r) => srv.listen(PORT, "127.0.0.1", r));
  return { srv, port: srv.address().port };
}

class CDP {
  constructor(ws) {
    this.ws = ws; this.id = 0; this.pending = new Map(); this.handlers = new Map();
    ws.addEventListener("message", (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && this.pending.has(m.id)) {
        const { res, rej } = this.pending.get(m.id); this.pending.delete(m.id);
        m.error ? rej(new Error(`${m.error.message} (${m.error.code})`)) : res(m.result);
      } else if (m.method) { for (const h of this.handlers.get(m.method) || []) h(m.params, m.sessionId); }
    });
  }
  send(method, params = {}, sessionId) {
    const id = ++this.id;
    return new Promise((res, rej) => {
      this.pending.set(id, { res, rej });
      this.ws.send(JSON.stringify(sessionId ? { id, method, params, sessionId } : { id, method, params }));
    });
  }
  on(m, h) { if (!this.handlers.has(m)) this.handlers.set(m, []); this.handlers.get(m).push(h); }
}

async function waitJson(port, ms = 25000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    try { const r = await fetch(`http://127.0.0.1:${port}/json/version`); if (r.ok) return r.json(); } catch { /* not up */ }
    await sleep(200);
  }
  throw new Error(`DevTools on :${port} never came up`);
}

const SW = 320, SH = 200, GW = 16, GH = 12;

const PAGE_HELPERS = `
window.__ACC = {
  host() { return document.getElementById('viewer'); },
  canvas() {
    const h = this.host(); if (!h) return null;
    return h.tagName === 'CANVAS' ? h : h.querySelector('canvas');
  },
  canvasRect() {
    const c = this.canvas(); if (!c) return null;
    const r = c.getBoundingClientRect();
    return { x: r.x, y: r.y, w: r.width, h: r.height };
  },
  has(sel) { return !!document.querySelector(sel); },
  click(sel) { const e = document.querySelector(sel); if (!e) return false; e.click(); return true; },
  glLost() {
    const c = this.canvas(); if (!c) return true;
    const gl = c.getContext('webgl2') || c.getContext('webgl');
    return gl ? gl.isContextLost() : true;
  },

  _gl() {
    const c = this.canvas(); if (!c) return null;
    return c.getContext('webgl2') || c.getContext('webgl');
  },

  // 采样当前帧：自上而下的 small 图 + 网格占用密度
  // 背景感知：取全帧众数色作为背景，偏离超过阈值才算"有内容"。
  // 否则深色背景下 (11,13,18) 之和 = 42 > 0，会把整屏判成非空，删除/缩放就测不出来。
  snap() {
    return new Promise((resolve) => {
      requestAnimationFrame(() => {
        try {
          const c = this.canvas(); const gl = this._gl();
          if (!c || !gl) return resolve({ ok: false, err: 'no-canvas-or-gl' });
          if (gl.isContextLost()) return resolve({ ok: false, err: 'context-lost' });
          const W = c.width, H = c.height;
          if (W < 8 || H < 8) return resolve({ ok: false, err: 'too-small' });
          const prevFb = gl.getParameter(gl.FRAMEBUFFER_BINDING);
          gl.bindFramebuffer(gl.FRAMEBUFFER, null);
          const full = new Uint8Array(W * H * 4);
          gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, full);
          gl.bindFramebuffer(gl.FRAMEBUFFER, prevFb);

          const GW = ${GW}, GH = ${GH}, SW = ${SW}, SH = ${SH};
          const small = new Uint8Array(SW * SH * 4);
          for (let sy = 0; sy < SH; sy++) {
            const py = H - 1 - Math.floor((sy + 0.5) / SH * H);
            for (let sx = 0; sx < SW; sx++) {
              const px = Math.floor((sx + 0.5) / SW * W);
              const si = (py * W + px) * 4, di = (sy * SW + sx) * 4;
              small[di] = full[si]; small[di+1] = full[si+1]; small[di+2] = full[si+2]; small[di+3] = 255;
            }
          }
          const hist = new Uint32Array(192);
          for (let i = 0; i < small.length; i += 4) hist[(small[i] + small[i+1] + small[i+2]) >> 2]++;
          let bg = 0, best = -1;
          for (let b = 0; b < 192; b++) if (hist[b] > best) { best = hist[b]; bg = (b << 2) + 1; }

          const grid = new Float32Array(GW * GH);
          const cellPx = (SW / GW) * (SH / GH);
          let nz = 0, sum = 0;
          for (let sy = 0; sy < SH; sy++) {
            for (let sx = 0; sx < SW; sx++) {
              const i = (sy * SW + sx) * 4;
              const v = small[i] + small[i+1] + small[i+2];
              sum += v;
              if (Math.abs(v - bg) > 24) {
                nz++;
                const gx = Math.min(GW - 1, Math.floor(sx / SW * GW));
                const gy = Math.min(GH - 1, Math.floor(sy / SH * GH));
                grid[gy * GW + gx]++;
              }
            }
          }
          for (let i = 0; i < grid.length; i++) grid[i] /= cellPx;

          this._snaps = this._snaps || {};
          const name = this._pendingName || ('s' + Object.keys(this._snaps).length);
          this._snaps[name] = { small, grid, bg, nz: nz / (SW * SH), meanLuma: sum / (SW * SH * 3) };
          resolve({ ok: true, name, nz: +(nz / (SW*SH)).toFixed(4), meanLuma: +(sum/(SW*SH*3)).toFixed(2) });
        } catch (e) { resolve({ ok: false, err: String(e) }); }
      });
    });
  },
  setName(n) { this._pendingName = n; },

  // 最密集网格单元 -> CSS 矩形（用于框选拖拽）
  densestCell() {
    const g = Object.values(this._snaps || {}).pop();
    const r = this.canvasRect();
    if (!g || !r) return null;
    const GW = ${GW}, GH = ${GH};
    let best = 0, bi = 0;
    for (let i = 0; i < g.grid.length; i++) if (g.grid[i] > best) { best = g.grid[i]; bi = i; }
    const gx = bi % GW, gy = Math.floor(bi / GW);
    const cw = r.w / GW, ch = r.h / GH;
    return { x: r.x + gx * cw, y: r.y + gy * ch, w: cw, h: ch, density: +best.toFixed(3) };
  },

  // 两张快照的差异统计（内容判定同样与背景比较）
  // rect.ex/ey 把"框内"测量区四边内缩若干采样像素：CSS 拖拽矩形到采样坐标有舍入误差，
  // 边缘一圈会同时含删除前后，不内缩会把真实删除率稀释掉。
  // "框外"仍按原始矩形判定，避免把边缘误算成误删。
  compare(a, b, rect) {
    const A = (this._snaps || {})[a], B = (this._snaps || {})[b];
    if (!A || !B) return { err: 'missing snapshot ' + a + ' / ' + b };
    const SW = ${SW}, SH = ${SH};
    const isC = (s, i) => Math.abs((s.small[i] + s.small[i+1] + s.small[i+2]) - s.bg) > 24;
    const ex = (rect && rect.ex) || 0, ey = (rect && rect.ey) || 0;
    const ix0 = rect ? rect.x0 + ex : 0, ix1 = rect ? rect.x1 - ex : -1;
    const iy0 = rect ? rect.y0 + ey : 0, iy1 = rect ? rect.y1 - ey : -1;
    let agree = 0, total = 0, nzInA = 0, nzInB = 0, outDiff = 0, outTotal = 0;
    let minX = SW, minY = SH, maxX = -1, maxY = -1;
    for (let y = 0; y < SH; y++) {
      for (let x = 0; x < SW; x++) {
        const i = (y*SW+x)*4;
        const d = Math.max(Math.abs(A.small[i]-B.small[i]), Math.abs(A.small[i+1]-B.small[i+1]), Math.abs(A.small[i+2]-B.small[i+2]));
        total++; if (d <= 6) agree++;
        if (isC(B, i)) { if (x<minX) minX=x; if (x>maxX) maxX=x; if (y<minY) minY=y; if (y>maxY) maxY=y; }
        if (rect) {
          if (x >= ix0 && x <= ix1 && y >= iy0 && y <= iy1) {
            if (isC(A,i)) nzInA++; if (isC(B,i)) nzInB++;
          } else if (!(x >= rect.x0 && x <= rect.x1 && y >= rect.y0 && y <= rect.y1)) {
            outTotal++; if (d > 6) outDiff++;
          }
        }
      }
    }
    return {
      agree: +(agree/total).toFixed(4),
      nzA: A.nz, nzB: B.nz,
      bboxB: maxX < 0 ? null : { w: maxX-minX+1, h: maxY-minY+1 },
      inA: nzInA, inB: nzInB,
      outDiffFrac: outTotal ? +(outDiff/outTotal).toFixed(4) : null,
      bgA: A.bg, bgB: B.bg,
    };
  },

  // 帧间隔记录（拖拽性能）
  startFrames() {
    this._frames = []; const self = this; let last = 0;
    this._frameStop = false;
    const tick = (t) => { if (self._frameStop) return; if (last) self._frames.push(t - last); last = t; requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  },
  stopFrames() {
    this._frameStop = true;
    const s = (this._frames || []).slice(5).sort((a, b) => a - b);
    if (!s.length) return null;
    const q = (p) => s[Math.min(s.length-1, Math.floor(p*(s.length-1)))];
    return { n: s.length, p50: +q(0.5).toFixed(2), p95: +q(0.95).toFixed(2) };
  }
};
true;
`;

async function main() {
  const results = [];
  const add = (name, pass, detail) => results.push({ check: name, pass: !!pass, detail });

  let url = URL_ARG, server = null;
  if (!url) {
    if (!SERVE_DIR) { console.error("need --url or --serve <dir>"); process.exit(2); }
    server = await startServer(SERVE_DIR);
    url = `http://127.0.0.1:${server.port}/${PAGE_PATH}`;
    console.log(`[serve] ${resolve(SERVE_DIR)} -> ${url}`);
  }

  const chrome = CHROME_CANDIDATES.find((p) => existsSync(p));
  if (!chrome) { console.error("no chrome found"); process.exit(2); }
  const profile = mkdtempSync(join(tmpdir(), "acc-"));
  const proc = spawn(chrome, [
    "--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`,
    "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync",
    "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
    "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu-rasterization",
    "--window-size=1280,800", "--hide-scrollbars", "--mute-audio", "about:blank",
  ], { stdio: ["ignore", "ignore", "pipe"], windowsHide: true });

  let cdp = null;
  try {
    const devPort = await new Promise((res, rej) => {
      const t0 = Date.now(); let buf = "";
      proc.stderr.on("data", (b) => { buf += b.toString(); const m = buf.match(/DevTools listening on ws:\/\/[^:]+:(\d+)\//); if (m) res(Number(m[1])); });
      const iv = setInterval(() => { if (Date.now() - t0 > 25000) { clearInterval(iv); rej(new Error("devtools never announced")); } }, 200);
    });
    const ver = await waitJson(devPort);
    cdp = new CDP(new WebSocket(ver.webSocketDebuggerUrl));
    await new Promise((res, rej) => { cdp.ws.addEventListener("open", res, { once: true }); cdp.ws.addEventListener("error", rej, { once: true }); });

    const { targetId } = await cdp.send("Target.createTarget", { url: "about:blank" });
    const { sessionId: S } = await cdp.send("Target.attachToTarget", { targetId, flatten: true });
    await cdp.send("Page.enable", {}, S);
    await cdp.send("Runtime.enable", {}, S);
    await cdp.send("Log.enable", {}, S);

    // 让 WebGL 绘图缓冲可读
    await cdp.send("Page.addScriptToEvaluateOnNewDocument", {
      source: `(() => { const o = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function (t, a) {
          if (t === 'webgl2' || t === 'webgl' || t === 'experimental-webgl') a = Object.assign({}, a || {}, { preserveDrawingBuffer: true });
          return o.call(this, t, a); }; })();`,
    }, S);

    const errors = [];
    const ignore = (t) => /favicon\.ico/i.test(String(t));
    cdp.on("Runtime.exceptionThrown", (p) => { const t = p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || "?"; if (!ignore(t)) errors.push("exception: " + t); });
    cdp.on("Runtime.consoleAPICalled", (p) => { if (p.type !== "error") return; const t = (p.args || []).map((a) => a.value ?? a.description ?? a.type).join(" "); if (!ignore(t)) errors.push("console.error: " + t); });
    cdp.on("Log.entryAdded", (p) => { if (p.entry?.level !== "error") return; if (ignore(p.entry.text) || ignore(p.entry.url)) return; errors.push("log: " + p.entry.text); });

    const evalIn = async (expr, awaitPromise = true) => {
      const r = await cdp.send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise, userGesture: true }, S);
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + " " + (r.exceptionDetails.exception?.description || ""));
      return r.result?.value;
    };
    const ensureHelpers = async () => {
      try { if (await evalIn("typeof window.__ACC !== 'undefined'", false)) return; } catch { /* navigating */ }
      await evalIn(PAGE_HELPERS, false);
    };
    const waitLoaded = async (ms = 40000) => {
      const t0 = Date.now();
      while (Date.now() - t0 < ms) {
        try { if (await evalIn("document.readyState === 'complete'", false)) return true; } catch { /* navigating */ }
        await sleep(200);
      }
      return false;
    };
    const snap = async (name) => { await ensureHelpers(); await evalIn(`window.__ACC.setName(${JSON.stringify(name)})`); return evalIn("window.__ACC.snap()"); };

    const tNav = Date.now();
    await cdp.send("Page.navigate", { url }, S);
    await waitLoaded();
    await ensureHelpers();

    // ---- 首帧 ----
    let ready = false, first = null, firstMs = null, lastSnap = null;
    while (Date.now() - tNav < READY_TIMEOUT) {
      await sleep(800);
      try {
        const st = await evalIn("window.__ACC.snap()");
        lastSnap = st;
        if (st && st.ok && st.nz > 0.02 && st.meanLuma > 3) { ready = true; first = st; firstMs = Date.now() - tNav; break; }
      } catch { /* keep waiting */ }
    }

    add("渲染容器存在", await evalIn("!!window.__ACC.host()"), "#viewer");
    const cv = await evalIn("(()=>{const c=window.__ACC.canvas();return c?{w:c.width,h:c.height}:null})()");
    add("画布已创建", !!cv, cv ? `${cv.w}x${cv.h}` : "无 canvas");
    add("首帧渲染成功", ready, first ? `nz=${first.nz} luma=${first.meanLuma}` : "超时无有效帧");
    add("首帧耗时 ≤ 30s", firstMs !== null && firstMs <= 30000, firstMs !== null ? `${firstMs} ms` : "未完成");
    add("WebGL 未丢失", !(await evalIn("window.__ACC.glLost()")), "");

    if (ready) {
      await snap("init");

      // ---------- R1 多图层 ----------
      const hasGallery = await evalIn(`window.__ACC.has('[data-layer="gallery"]')`);
      const hasRings = await evalIn(`window.__ACC.has('[data-layer="rings"]')`);
      add("R1 两个图层入口存在", hasGallery && hasRings, `gallery=${hasGallery} rings=${hasRings}`);
      if (hasRings) {
        await evalIn(`window.__ACC.click('[data-layer="rings"]')`);
        await sleep(1200);
        await snap("rings_off");
        const c1 = await evalIn(`window.__ACC.compare('init','rings_off')`);
        add("R1 隐藏图层改变画面", c1 && c1.agree < 0.995, c1 ? `一致率 ${c1.agree}` : "比较失败");
        await evalIn(`window.__ACC.click('[data-layer="rings"]')`);
        await sleep(1200);
      }

      // ---------- R2 框选 + 删除 ----------
      await snap("pre_del");
      const cell = await evalIn("window.__ACC.densestCell()");
      const hasRect = await evalIn(`window.__ACC.has('[data-tool="rect"]')`);
      const hasDel = await evalIn(`window.__ACC.has('[data-action="delete"]')`);
      add("R2 框选/删除入口存在", hasRect && hasDel, `rect=${hasRect} delete=${hasDel}`);
      let rectSample = null;
      if (hasRect && hasDel && cell) {
        await evalIn(`window.__ACC.click('[data-tool="rect"]')`);
        await sleep(300);
        const r = await evalIn("window.__ACC.canvasRect()");
        const x0 = Math.round(cell.x + cell.w * 0.25), y0 = Math.round(cell.y + cell.h * 0.25);
        const x1 = Math.round(cell.x + cell.w * 0.75), y1 = Math.round(cell.y + cell.h * 0.75);
        await cdp.send("Input.dispatchMouseEvent", { type: "mousePressed", x: x0, y: y0, button: "left", clickCount: 1, buttons: 1 }, S);
        for (let i = 1; i <= 10; i++) {
          await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: Math.round(x0 + (x1 - x0) * i / 10), y: Math.round(y0 + (y1 - y0) * i / 10), button: "left", buttons: 1 }, S);
          await sleep(25);
        }
        await cdp.send("Input.dispatchMouseEvent", { type: "mouseReleased", x: x1, y: y1, button: "left", buttons: 0 }, S);
        await sleep(500);
        await evalIn(`window.__ACC.click('[data-action="delete"]')`);
        await sleep(1500);
        await snap("post_del");
        // 选区换算到采样坐标（采样覆盖整个画布，自上而下）；框内测量区四边内缩 20%
        const sx0 = Math.floor((x0 - r.x) / r.w * SW), sx1 = Math.ceil((x1 - r.x) / r.w * SW);
        const sy0 = Math.floor((y0 - r.y) / r.h * SH), sy1 = Math.ceil((y1 - r.y) / r.h * SH);
        rectSample = {
          x0: sx0, x1: sx1, y0: sy0, y1: sy1,
          ex: Math.max(1, Math.round((sx1 - sx0) * 0.2)),
          ey: Math.max(1, Math.round((sy1 - sy0) * 0.2)),
        };
        const c2 = await evalIn(`window.__ACC.compare('pre_del','post_del',${JSON.stringify(rectSample)})`);
        const inDrop = c2 && c2.inA > 0 ? (c2.inA - c2.inB) / c2.inA : 0;
        add("R2 框内半导体被删除", inDrop >= 0.5, c2 ? `框内非空 ${c2.inA}→${c2.inB}（降 ${(inDrop*100).toFixed(0)}%）` : "比较失败");
        add("R2 框外像素未被误删", c2 && c2.outDiffFrac !== null && c2.outDiffFrac < 0.01, c2 ? `框外差异 ${(c2.outDiffFrac*100).toFixed(2)}%` : "比较失败");

        // ---------- R3 撤销恢复 ----------
        const hasUndo = await evalIn(`window.__ACC.has('[data-action="undo"]')`);
        add("R3 撤销入口存在", hasUndo, String(hasUndo));
        if (hasUndo) {
          await evalIn(`window.__ACC.click('[data-action="undo"]')`);
          await sleep(1500);
          await snap("after_undo");
          const c3 = await evalIn(`window.__ACC.compare('pre_del','after_undo')`);
          add("R3 撤销恢复删除前画面", c3 && c3.agree >= 0.98, c3 ? `一致率 ${c3.agree}` : "比较失败");
        }
      }

      // ---------- R4 变换 ----------
      const hasScale = await evalIn(`window.__ACC.has('[data-transform="scale-down"]')`);
      add("R4 变换入口存在", hasScale, String(hasScale));
      if (hasScale) {
        await snap("pre_scale");
        await evalIn(`window.__ACC.click('[data-transform="scale-down"]')`);
        await sleep(400);
        await evalIn(`window.__ACC.click('[data-transform="scale-down"]')`);
        await sleep(1200);
        await snap("post_scale");
        const c4 = await evalIn(`window.__ACC.compare('pre_scale','post_scale')`);
        const b0 = (await evalIn(`window.__ACC.compare('pre_scale','pre_scale')`))?.bboxB;
        const shrink = c4?.bboxB && b0 ? Math.max((b0.w - c4.bboxB.w) / b0.w, (b0.h - c4.bboxB.h) / b0.h) : -1;
        add("R4 缩小使包围盒变小", shrink >= 0.10, c4?.bboxB ? `包围盒 ${b0?.w}x${b0?.h} → ${c4.bboxB.w}x${c4.bboxB.h}（缩小 ${(shrink*100).toFixed(0)}%）` : "无有效包围盒");
      }

      // ---------- R5 10 步历史 ----------
      const hasReset = await evalIn(`window.__ACC.has('[data-transform="reset"]')`);
      if (hasScale && hasReset) {
        await evalIn(`window.__ACC.click('[data-transform="reset"]')`);
        await sleep(1000);
        await snap("r5_base");
        for (let i = 0; i < 10; i++) { await evalIn(`window.__ACC.click('[data-transform="scale-down"]')`); await sleep(120); }
        await sleep(800);
        for (let i = 0; i < 10; i++) { await evalIn(`window.__ACC.click('[data-action="undo"]')`); await sleep(120); }
        await sleep(1200);
        await snap("r5_end");
        const c5 = await evalIn(`window.__ACC.compare('r5_base','r5_end')`);
        add("R5 10 步撤销回到初态", c5 && c5.agree >= 0.98, c5 ? `一致率 ${c5.agree}` : "比较失败");
      } else {
        add("R5 10 步撤销回到初态", false, "缺少 scale-down 或 reset 入口");
      }

      // ---------- R6 拖拽性能 ----------
      const r = await evalIn("window.__ACC.canvasRect()");
      const cx = Math.round(r.x + r.w / 2), cy = Math.round(r.y + r.h / 2);
      await evalIn("window.__ACC.startFrames()");
      await cdp.send("Input.dispatchMouseEvent", { type: "mousePressed", x: cx, y: cy, button: "left", clickCount: 1, buttons: 1 }, S);
      for (let i = 0; i < 80; i++) {
        await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: cx + Math.round(Math.sin(i / 6) * 90), y: cy + Math.round(Math.cos(i / 6) * 50), button: "left", buttons: 1 }, S);
        await sleep(16);
      }
      await cdp.send("Input.dispatchMouseEvent", { type: "mouseReleased", x: cx, y: cy, button: "left", buttons: 0 }, S);
      const fr = await evalIn("window.__ACC.stopFrames()");
      add("R6 拖拽帧间隔 p95 达标", fr && fr.p95 <= PERF_BUDGET, fr ? `p50=${fr.p50} p95=${fr.p95}（预算 ${PERF_BUDGET}）` : "测量失败");
    }

    add("R7 无 console error", errors.length === 0, errors.slice(0, 4).join(" | ") || "0 条");

    // 固定检查项：任何一跑的总项数必须相同，否则 通过数/总数 不可比。
    // 因前置条件未满足而没执行的，一律记为失败。
    const ALL_CHECKS = [
      "渲染容器存在", "画布已创建", "首帧渲染成功", "首帧耗时 ≤ 30s", "WebGL 未丢失",
      "R1 两个图层入口存在", "R1 隐藏图层改变画面",
      "R2 框选/删除入口存在", "R2 框内半导体被删除", "R2 框外像素未被误删",
      "R3 撤销入口存在", "R3 撤销恢复删除前画面",
      "R4 变换入口存在", "R4 缩小使包围盒变小",
      "R5 10 步撤销回到初态",
      "R6 拖拽帧间隔 p95 达标",
      "R7 无 console error",
    ];
    for (const n of ALL_CHECKS) if (!results.some((r) => r.check === n)) add(n, false, "未执行（前置条件未满足）");
    results.sort((a, b) => ALL_CHECKS.indexOf(a.check) - ALL_CHECKS.indexOf(b.check));

    const diag = DIAG_EXPR ? await evalIn(DIAG_EXPR).catch((e) => ({ error: String(e) })) : null;
    const passed = results.filter((x) => x.pass).length;
    const report = {
      url, time: new Date().toISOString(), chrome: ver.Browser,
      firstFrameMs: firstMs, lastSnap, diag,
      summary: { passed, total: results.length, allPass: passed === results.length },
      checks: results, consoleErrors: errors,
    };

    console.log("");
    for (const x of results) console.log(`${x.pass ? "PASS" : "FAIL"}  ${x.check}${x.detail ? "  — " + x.detail : ""}`);
    console.log(`\n${passed}/${results.length} 通过`);

    if (OUT) {
      await mkdir(dirname(resolve(OUT)), { recursive: true });
      await writeFile(resolve(OUT), JSON.stringify(report, null, 2), "utf8");
      console.log(`[out] ${resolve(OUT)}`);
    }
    return report;
  } finally {
    try { cdp?.ws?.close(); } catch { /* ignore */ }
    try { proc.kill(); } catch { /* ignore */ }
    try { server?.srv?.close(); } catch { /* ignore */ }
    await sleep(500);
    try { rmSync(profile, { recursive: true, force: true }); } catch { /* ignore */ }
  }
}

main().then((r) => { process.exitCode = r.summary.allPass ? 0 : 1; })
  .catch((e) => { console.error("ACCEPTANCE ERROR:", e.message); process.exitCode = 2; });
