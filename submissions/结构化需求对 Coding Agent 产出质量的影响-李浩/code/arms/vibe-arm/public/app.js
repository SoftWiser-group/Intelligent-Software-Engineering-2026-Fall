import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { fetchPly } from "./ply.js";
import { SplatLayer } from "./splat.js";

const $ = (s) => document.querySelector(s);
const viewerEl = $("#viewer");
const rectEl = $("#rect");
const toastEl = $("#toasts");
const statusEl = $("#status");
const loadingEl = $("#loading");
const loadListEl = $("#loadlist");

const HISTORY_LIMIT = 64;

const state = {
  tool: "orbit",
  scale: 1,
  selection: null,
  camUserMoved: false,
};

const LAYERS = new Map();

// ---------- renderer / scene ----------
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: false, alpha: false, powerPreference: "high-performance" });
} catch (err) {
  fatal("WebGL 初始化失败：" + err.message);
  throw err;
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setClearColor(0x0b0d12, 1);
viewerEl.appendChild(renderer.domElement);
const canvas = renderer.domElement;

const scene = new THREE.Scene();
const root = new THREE.Group();
root.scale.setScalar(1);
scene.add(root);

const camera = new THREE.PerspectiveCamera(55, window.innerWidth / window.innerHeight, 0.01, 20000);
camera.up.set(0, 1, 0);
camera.position.set(0, 1, 4);

const controls = new OrbitControls(camera, canvas);
controls.enableDamping = false;
controls.screenSpacePanning = true;
controls.listenToKeyEvents(window);
controls.addEventListener("change", () => { dirty = true; state.camUserMoved = true; });

let dirty = true;

// ---------- 工具函数 ----------
function toast(msg, kind = "info") {
  const el = document.createElement("div");
  el.className = "toast " + kind;
  el.textContent = msg;
  toastEl.appendChild(el);
  setTimeout(() => { el.style.opacity = "0"; }, 3400);
  setTimeout(() => { el.remove(); }, 4000);
  while (toastEl.children.length > 5) toastEl.firstChild.remove();
}

function fatal(msg) {
  const el = $("#fatal");
  if (!el) return;
  el.style.display = "grid";
  el.textContent = msg;
  console.warn("[fatal]", msg);
}

// ---------- 图层 ----------
function viewportVec() {
  const v = new THREE.Vector2();
  renderer.getDrawingBufferSize(v);
  return v;
}

function syncProjectionUniforms() {
  const v = viewportVec();
  const p = camera.projectionMatrix.elements;
  for (const l of LAYERS.values()) {
    l.uniforms.uViewport.value.set(v.x, v.y);
    l.uniforms.uFocal.value.set(p[0] * 0.5 * v.x, p[5] * 0.5 * v.y);
  }
}

function addLayer(id, data) {
  const layer = new SplatLayer(id, data, viewportVec());
  layer.setWorldScale(state.scale);
  LAYERS.set(id, layer);
  root.add(layer.mesh);
  syncProjectionUniforms();
  dirty = true;
  return layer;
}

function totalAlive() {
  let n = 0;
  for (const l of LAYERS.values()) n += l.aliveCount;
  return n;
}

function frameCamera(layer) {
  const c = layer.center;
  const r = layer.radius;
  const dist = r * 2.2;
  camera.position.set(c.x + dist * 0.62, c.y + dist * 0.42, c.z + dist * 0.72);
  controls.target.copy(c);
  controls.update();
  camera.updateMatrixWorld();
  dirty = true;
}

// ---------- 历史 ----------
let history = [];
let hpos = 0;

function record(cmd) {
  history.length = hpos;
  history.push(cmd);
  if (history.length > HISTORY_LIMIT) {
    history.shift();
  }
  hpos = history.length;
  refreshHud();
}

function apply(cmd, dir) {
  if (cmd.type === "delete") {
    for (const part of cmd.parts) {
      const layer = LAYERS.get(part.layer);
      if (!layer) continue;
      layer.setAlive(part.indices, dir > 0 ? 0 : 1);
    }
  } else if (cmd.type === "scale") {
    setScale(dir > 0 ? cmd.to : cmd.from);
  }
  dirty = true;
  refreshHud();
}

function undo() {
  if (hpos === 0) { toast("没有可撤销的步骤"); return; }
  hpos--;
  apply(history[hpos], -1);
}

function redo() {
  if (hpos >= history.length) { toast("没有可重做的步骤"); return; }
  apply(history[hpos], 1);
  hpos++;
  refreshHud();
}

// ---------- 变换 ----------
function setScale(v) {
  state.scale = v;
  root.scale.setScalar(v);
  for (const l of LAYERS.values()) l.setWorldScale(v);
  dirty = true;
}

function scaleDown() {
  const to = state.scale * 0.5;
  if (!Number.isFinite(to) || to < 1e-6) { toast("已经缩到极限"); return; }
  const cmd = { type: "scale", from: state.scale, to };
  apply(cmd, 1);
  record(cmd);
}

function resetTransform() {
  if (state.scale === 1) { toast("当前已是初始变换"); return; }
  const cmd = { type: "scale", from: state.scale, to: 1 };
  apply(cmd, 1);
  record(cmd);
}

// ---------- 选区 ----------
function clearSelection() {
  state.selection = null;
  for (const l of LAYERS.values()) l.clearSelection();
  refreshHud();
}

function selectInRect(x0, y0, x1, y1) {
  const minX = Math.min(x0, x1), maxX = Math.max(x0, x1);
  const minY = Math.min(y0, y1), maxY = Math.max(y0, y1);
  const W = canvas.clientWidth, H = canvas.clientHeight;

  camera.updateMatrixWorld();
  camera.matrixWorldInverse.copy(camera.matrixWorld).invert();
  const m = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  const e = m.elements;
  const s = state.scale;

  const parts = [];
  let total = 0;
  for (const layer of LAYERS.values()) {
    if (!layer.visible || !layer.aliveCount) continue;
    const pos = layer.data.position;
    const list = layer.aliveList;
    const n = layer.aliveCount;
    const hit = [];
    for (let i = 0; i < n; i++) {
      const g = list[i];
      const j = g * 3;
      const x = pos[j] * s, y = pos[j + 1] * s, z = pos[j + 2] * s;
      const cw = e[3] * x + e[7] * y + e[11] * z + e[15];
      if (cw <= 1e-6) continue;
      const sx = (e[0] * x + e[4] * y + e[8] * z + e[12]) / cw;
      const sy = (e[1] * x + e[5] * y + e[9] * z + e[13]) / cw;
      const px = (sx * 0.5 + 0.5) * W;
      const py = (1 - (sy * 0.5 + 0.5)) * H;
      if (px >= minX && px <= maxX && py >= minY && py <= maxY) hit.push(g);
    }
    layer.setSelection(hit);
    if (hit.length) { parts.push({ layer: layer.name, indices: hit }); total += hit.length; }
  }
  state.selection = parts.length ? parts : null;
  dirty = true;
  refreshHud();
  if (!total) toast("框选区域里没有点（换个角度或放大再试）");
  return total;
}

function deleteSelection() {
  if (!state.selection || !state.selection.length) { toast("没有选中任何点"); return; }
  const parts = state.selection.map((p) => ({ layer: p.layer, indices: Uint32Array.from(p.indices) }));
  const cmd = { type: "delete", parts };
  apply(cmd, 1);
  record(cmd);
  clearSelection();
}

// ---------- 矩形拖拽 ----------
let drag = null;

function canvasPos(ev) {
  const r = canvas.getBoundingClientRect();
  return { x: ev.clientX - r.left, y: ev.clientY - r.top };
}

function paintRect(a, b) {
  const left = Math.min(a.x, b.x), top = Math.min(a.y, b.y);
  rectEl.style.display = "block";
  rectEl.style.left = left + "px";
  rectEl.style.top = top + "px";
  rectEl.style.width = Math.abs(b.x - a.x) + "px";
  rectEl.style.height = Math.abs(b.y - a.y) + "px";
}

canvas.addEventListener("pointerdown", (ev) => {
  if (state.tool !== "rect" || ev.button !== 0) return;
  ev.preventDefault();
  const p = canvasPos(ev);
  drag = { start: p, last: p, id: ev.pointerId };
  paintRect(p, p);
  try { canvas.setPointerCapture(ev.pointerId); } catch {}
});

canvas.addEventListener("pointermove", (ev) => {
  if (!drag) return;
  const p = canvasPos(ev);
  drag.last = p;
  paintRect(drag.start, p);
});

function endDrag(ev) {
  if (!drag) return;
  const p = ev ? canvasPos(ev) : drag.last;
  const a = drag.start, b = p;
  drag = null;
  rectEl.style.display = "none";
  try { canvas.releasePointerCapture(ev.pointerId); } catch {}
  const w = Math.abs(b.x - a.x), h = Math.abs(b.y - a.y);
  if (w < 4 || h < 4) {
    clearSelection();
    return;
  }
  selectInRect(a.x, a.y, b.x, b.y);
}
canvas.addEventListener("pointerup", (ev) => endDrag(ev));
canvas.addEventListener("pointercancel", (ev) => endDrag(ev));

// ---------- 工具切换 ----------
function setTool(tool) {
  state.tool = tool;
  const rectBtn = document.querySelector('[data-tool="rect"]');
  if (rectBtn) rectBtn.classList.toggle("active", tool === "rect");
  controls.mouseButtons.LEFT = tool === "rect" ? null : THREE.MOUSE.ROTATE;
  canvas.style.cursor = tool === "rect" ? "crosshair" : "grab";
  if (tool !== "rect") { drag = null; rectEl.style.display = "none"; }
}

// ---------- HUD ----------
function refreshHud() {
  const alive = totalAlive();
  const sel = state.selection ? state.selection.reduce((a, p) => a + p.indices.length, 0) : 0;
  statusEl.innerHTML =
    `<span>存活高斯 <b>${fmt(alive)}</b></span>` +
    `<span>选区 <b>${fmt(sel)}</b></span>` +
    `<span>缩放 <b>${state.scale === 1 ? "1×" : state.scale.toFixed(3) + "×"}</b></span>` +
    `<span>历史 <b>${hpos}/${history.length}</b></span>` +
    `<span>FPS <b id="fps">–</b></span>`;
  const u = document.querySelector('[data-action="undo"]');
  const r = document.querySelector('[data-action="redo"]');
  if (u) u.disabled = hpos === 0;
  if (r) r.disabled = hpos >= history.length;
  const d = document.querySelector('[data-action="delete"]');
  if (d) d.disabled = sel === 0;
}

function fmt(n) { return n.toLocaleString("en-US"); }

// ---------- 交互绑定 ----------
function bindUI() {
  for (const btn of document.querySelectorAll("[data-layer]")) {
    btn.addEventListener("click", () => {
      const l = LAYERS.get(btn.dataset.layer);
      if (!l) { toast(`${btn.dataset.layer} 还在载入`); return; }
      l.setVisible(!l.visible);
      btn.classList.toggle("off", !l.visible);
      dirty = true;
      refreshHud();
    });
  }
  document.querySelector('[data-tool="rect"]').addEventListener("click", () => {
    setTool(state.tool === "rect" ? "orbit" : "rect");
  });
  document.querySelector('[data-action="delete"]').addEventListener("click", deleteSelection);
  document.querySelector('[data-action="undo"]').addEventListener("click", undo);
  document.querySelector('[data-action="redo"]').addEventListener("click", redo);
  document.querySelector('[data-transform="scale-down"]').addEventListener("click", scaleDown);
  document.querySelector('[data-transform="reset"]').addEventListener("click", resetTransform);

  window.addEventListener("keydown", (ev) => {
    const k = ev.key.toLowerCase();
    if ((ev.ctrlKey || ev.metaKey) && k === "z") { ev.preventDefault(); ev.shiftKey ? redo() : undo(); }
    else if ((ev.ctrlKey || ev.metaKey) && k === "y") { ev.preventDefault(); redo(); }
    else if (k === "r") setTool(state.tool === "rect" ? "orbit" : "rect");
    else if (k === "delete" || k === "backspace") { ev.preventDefault(); deleteSelection(); }
    else if (k === "escape") { setTool("orbit"); clearSelection(); }
  });
}

// ---------- 载入 ----------
function loadRow(id) {
  const el = document.createElement("div");
  el.className = "loadrow";
  el.innerHTML = `<span>${id}</span><div class="bar"><i></i></div><em>0%</em>`;
  loadListEl.appendChild(el);
  return el;
}

function setProgress(row, text, pct, stateCls) {
  row.querySelector("em").textContent = text;
  row.querySelector(".bar i").style.width = Math.round(pct * 100) + "%";
  if (stateCls) row.className = "loadrow " + stateCls;
}

async function boot() {
  const defs = [
    { id: "gallery", url: "/scenes/gallery.ply" },
    { id: "rings", url: "/scenes/rings.ply" },
  ];
  let first = true;
  const jobs = defs.map(async (d) => {
    const row = loadRow(d.id);
    try {
      const t0 = performance.now();
      const data = await fetchPly(d.url, (p) => setProgress(row, Math.round(p * 100) + "%", p));
      const dt = ((performance.now() - t0) / 1000).toFixed(1);
      const layer = addLayer(d.id, data);
      const note = data.dropped ? `，跳过 ${data.dropped} 个坏点` : "";
      setProgress(row, `${fmt(data.count)} 点 / ${dt}s${note}`, 1, "done");
      if (first) { first = false; frameCamera(layer); }
      else if (!state.camUserMoved) frameCamera(layer);
      refreshHud();
    } catch (err) {
      setProgress(row, "载入失败", 1, "err");
      toast(`${d.id} 载入失败：${err.message}`, "err");
      console.warn("[load]", err);
    }
  });
  await Promise.all(jobs);
  loadingEl.classList.add("hidden");
  $("#app").classList.remove("hidden");
  refreshHud();
}

// ---------- 尺寸 ----------
function resize() {
  const w = window.innerWidth, h = window.innerHeight;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  syncProjectionUniforms();
  dirty = true;
}
window.addEventListener("resize", resize);

document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    resize();
    dirty = true;
  }
});

// 拖文件：不静默失败，也不让页面崩
window.addEventListener("dragover", (ev) => ev.preventDefault());
window.addEventListener("drop", (ev) => {
  ev.preventDefault();
  toast("拖入文件暂不支持，请使用内置场景（gallery / rings）", "warn");
});

window.addEventListener("error", (ev) => {
  toast("页面出错：" + (ev.message || "未知错误"), "err");
});
window.addEventListener("unhandledrejection", (ev) => {
  toast("异步错误：" + ((ev.reason && ev.reason.message) || ev.reason || "未知"), "err");
});

canvas.addEventListener("webglcontextlost", (ev) => {
  ev.preventDefault();
  fatal("WebGL 上下文丢失，正在等待恢复…");
});
canvas.addEventListener("webglcontextrestored", () => {
  $("#fatal").style.display = "none";
  dirty = true;
});

// ---------- 主循环 ----------
let frames = 0;
let fpsT = performance.now();

let lastDraw = 0;
let fpsText = "–";

function tick() {
  requestAnimationFrame(tick);
  controls.update();
  let drew = false;
  if (dirty) {
    dirty = false;
    camera.updateMatrixWorld();
    camera.matrixWorldInverse.copy(camera.matrixWorld).invert();
    for (const l of LAYERS.values()) {
      if (l.visible && l.aliveCount) l.sort(camera);
    }
    renderer.render(scene, camera);
    drew = true;
    lastDraw = performance.now();
  }

  const now = performance.now();
  if (!drew) {
    if (lastDraw && now - lastDraw > 900 && fpsText !== "–") {
      fpsText = "–";
      const el = document.getElementById("fps");
      if (el) el.textContent = fpsText;
    }
    return;
  }
  frames++;
  if (now - fpsT > 400) {
    fpsText = String(Math.round((frames * 1000) / (now - fpsT)));
    const el = document.getElementById("fps");
    if (el) el.textContent = fpsText;
    frames = 0;
    fpsT = now;
  }
}

bindUI();
setTool("orbit");
refreshHud();
resize();

// 调试/自动化用的只读接口（不影响 UI 行为）
window.__editor = {
  state, LAYERS, camera, scene, root,
  undo, redo, deleteSelection, selectInRect, setScale,
  get history() { return { len: history.length, pos: hpos }; },
  get alive() { return totalAlive(); },
  get loading() { return !loadingEl.classList.contains("hidden"); },
};

try {
  boot();
} catch (err) {
  fatal("启动失败：" + err.message);
  console.warn("[boot]", err);
}

tick();
