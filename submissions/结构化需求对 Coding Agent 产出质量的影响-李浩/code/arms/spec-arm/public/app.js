// 3DGS 编辑站点 · 主逻辑
// 设计见 SPEC.md：自解析 PLY → instanced-quad 高斯光栅化 → mask 语义的删除/撤销。
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// ---------------------------------------------------------------- DOM helpers
const $ = (s) => document.querySelector(s);
const viewerEl = $('#viewer');
const noteEl = $('#note');
const selEl = $('#sel');
const dropEl = $('#drop');
const stCount = $('#st-count');
const stSel = $('#st-sel');
const stScale = $('#st-scale');
const stHist = $('#st-hist');

function toast(msg) {
  const el = document.createElement('div');
  el.textContent = msg;
  $('#toast').appendChild(el);
  setTimeout(() => el.remove(), 5200);
  // 同时留在状态栏，避免"静默失败"
  console.warn('[3dgs-editor]', msg);
}

let lastError = '';
window.addEventListener('error', (e) => {
  const msg = e?.message || '未知脚本错误';
  if (msg === lastError) return;
  lastError = msg;
  toast('脚本错误：' + msg);
});
window.addEventListener('unhandledrejection', (e) => {
  const msg = (e?.reason && (e.reason.message || String(e.reason))) || '未处理的 Promise 拒绝';
  if (msg === lastError) return;
  lastError = msg;
  toast('运行错误：' + msg);
});

// ---------------------------------------------------------------- PLY 解析
const HEADER_SCAN = 1 << 17; // 128KB，头部远小于此
const SIZES = { char: 1, uchar: 1, short: 2, ushort: 2, int: 4, uint: 4, float: 4, double: 8 };
const SH_C0 = 0.28209479177387814;

/**
 * 解析 INRIA 3DGS 标准 .ply（binary_little_endian）。
 * 只保留渲染必需字段，丢弃 45 个 SH 系数 -> 内存约 60B/高斯。
 * 任何结构不符都抛 Error（带人类可读文案），由调用方 toast。
 */
function parsePly(buffer) {
  if (!(buffer instanceof ArrayBuffer)) throw new Error('不是二进制数据');
  const u8 = new Uint8Array(buffer);
  if (u8.length < 64) throw new Error('文件太小，不是 PLY');
  const scanLen = Math.min(u8.length, HEADER_SCAN);
  const text = new TextDecoder('latin1').decode(u8.subarray(0, scanLen));
  const marker = /end_header\r?\n/.exec(text);
  if (!marker) throw new Error('不是合法 PLY：找不到 end_header');
  const headerEnd = marker.index + marker[0].length;
  const header = text.slice(0, marker.index);

  const fmt = /format\s+(\S+)\s+([\d.]+)/.exec(header);
  if (!fmt) throw new Error('PLY 头部缺少 format 行');
  if (fmt[1] !== 'binary_little_endian') {
    throw new Error(`只支持 binary_little_endian，收到 "${fmt[1]}"`);
  }

  let vertexCount = 0;
  let elementIndex = -1;
  let cur = null;
  const props = [];
  for (const raw of header.split(/\r?\n/)) {
    const t = raw.trim();
    if (!t) continue;
    const em = /^element\s+(\S+)\s+(\d+)/.exec(t);
    if (em) {
      elementIndex += 1;
      cur = em[1];
      if (cur === 'vertex') {
        if (elementIndex !== 0) throw new Error('不支持：vertex 不是第一个 element');
        vertexCount = parseInt(em[2], 10);
      }
      continue;
    }
    if (cur !== 'vertex') continue;
    if (/^property\s+list\b/.test(t)) throw new Error('不支持：vertex 元素含 list 属性');
    const pm = /^property\s+(\S+)\s+(\S+)/.exec(t);
    if (pm) {
      if (pm[1] !== 'float') throw new Error(`不支持：vertex 属性的类型 ${pm[1]}（只支持 float）`);
      props.push(pm[2]);
    }
  }
  if (!vertexCount) throw new Error('PLY 里没有 vertex 数据');
  if (!props.length) throw new Error('PLY 头部没有 vertex 属性');

  const idx = Object.create(null);
  for (let i = 0; i < props.length; i++) idx[props[i]] = i;
  const need = ['x', 'y', 'z', 'opacity', 'scale_0', 'scale_1', 'scale_2',
    'rot_0', 'rot_1', 'rot_2', 'rot_3', 'f_dc_0', 'f_dc_1', 'f_dc_2'];
  const missing = need.filter((k) => idx[k] === undefined);
  if (missing.length) throw new Error('缺少高斯属性：' + missing.join(', '));

  const stride = props.length;
  const bytesNeeded = headerEnd + vertexCount * stride * 4;
  if (u8.length < bytesNeeded) {
    throw new Error(`文件被截断：需要 ${bytesNeeded} 字节，实际 ${u8.length}`);
  }
  // 复制到对齐的 Float32Array（数据段起点通常不是 4 字节对齐）
  const src = new Float32Array(buffer.slice(headerEnd, bytesNeeded));

  const n = vertexCount;
  const pos = new Float32Array(n * 3);
  const color = new Float32Array(n * 3);
  const scale = new Float32Array(n * 3);
  const rot = new Float32Array(n * 4);
  const alpha = new Float32Array(n);
  const mask = new Float32Array(n).fill(1);

  const ix = idx.x, iy = idx.y, iz = idx.z;
  const iop = idx.opacity;
  const is0 = idx.scale_0, is1 = idx.scale_1, is2 = idx.scale_2;
  const ir0 = idx.rot_0, ir1 = idx.rot_1, ir2 = idx.rot_2, ir3 = idx.rot_3;
  const ic0 = idx.f_dc_0, ic1 = idx.f_dc_1, ic2 = idx.f_dc_2;

  let minX = Infinity, minY = Infinity, minZ = Infinity;
  let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;

  for (let i = 0; i < n; i++) {
    const o = i * stride;
    const x = src[o + ix], y = src[o + iy], z = src[o + iz];
    pos[i * 3] = x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = z;
    if (x < minX) minX = x; if (x > maxX) maxX = x;
    if (y < minY) minY = y; if (y > maxY) maxY = y;
    if (z < minZ) minZ = z; if (z > maxZ) maxZ = z;

    const r = SH_C0 * src[o + ic0] + 0.5;
    const g = SH_C0 * src[o + ic1] + 0.5;
    const b = SH_C0 * src[o + ic2] + 0.5;
    color[i * 3] = r < 0 ? 0 : r > 1 ? 1 : r;
    color[i * 3 + 1] = g < 0 ? 0 : g > 1 ? 1 : g;
    color[i * 3 + 2] = b < 0 ? 0 : b > 1 ? 1 : b;

    const e0 = Math.exp(Math.min(src[o + is0], 8));
    const e1 = Math.exp(Math.min(src[o + is1], 8));
    const e2 = Math.exp(Math.min(src[o + is2], 8));
    scale[i * 3] = e0; scale[i * 3 + 1] = e1; scale[i * 3 + 2] = e2;

    const qw = src[o + ir0], qx = src[o + ir1], qy = src[o + ir2], qz = src[o + ir3];
    const len = Math.hypot(qx, qy, qz, qw) || 1;
    rot[i * 4] = qx / len; rot[i * 4 + 1] = qy / len;
    rot[i * 4 + 2] = qz / len; rot[i * 4 + 3] = qw / len;

    const a = 1 / (1 + Math.exp(-src[o + iop]));
    alpha[i] = a;
  }

  // 鲁棒包围球：用分位数半径，避免极少数离群高斯把取景拉远到看不见主体
  const center = new THREE.Vector3((minX + maxX) / 2, (minY + maxY) / 2, (minZ + maxZ) / 2);
  const samples = [];
  const step = Math.max(1, Math.floor(n / 40000));
  for (let i = 0; i < n; i += step) {
    const dx = pos[i * 3] - center.x, dy = pos[i * 3 + 1] - center.y, dz = pos[i * 3 + 2] - center.z;
    samples.push(Math.hypot(dx, dy, dz));
  }
  samples.sort((a, b) => a - b);
  const robust = samples.length ? samples[Math.floor(samples.length * 0.98)] : 1;
  const radius = Math.max(1e-3, robust);

  return {
    count: n,
    pos, color, scale, rot, alpha, mask,
    center,
    radius,
  };
}

// ---------------------------------------------------------------- 高斯着色器
const VERT = /* glsl */`
precision highp float;
// 注意：three 会自动注入 position / modelMatrix / viewMatrix / projectionMatrix，
// 这里绝不能再声明一次（否则 'redefinition' 编译失败）。
attribute vec3 aCenter;
attribute vec3 aScale;
attribute vec4 aRot;          // (x,y,z,w)
attribute vec3 aColor;
attribute float aAlpha;
attribute float aMask;
uniform vec2 resolution;
varying vec2 vQuad;
varying vec3 vColor;
varying float vAlpha;

mat3 quatToMat(vec4 q) {
  float x = q.x, y = q.y, z = q.z, w = q.w;
  return mat3(
    1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y + w * z), 2.0 * (x * z - w * y),
    2.0 * (x * y - w * z), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z + w * x),
    2.0 * (x * z + w * y), 2.0 * (y * z - w * x), 1.0 - 2.0 * (x * x + y * y)
  );
}

void main() {
  if (aMask < 0.5) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }

  mat3 R = quatToMat(aRot);
  mat3 M = mat3(R[0] * aScale.x, R[1] * aScale.y, R[2] * aScale.z);
  mat3 cov = M * transpose(M);                       // 世界/模型空间 3D 协方差

  mat4 mv = viewMatrix * modelMatrix;
  mat3 mm = mat3(mv);
  mat3 covV = mm * cov * transpose(mm);              // 相机空间
  vec3 t = (mv * vec4(aCenter, 1.0)).xyz;
  if (t.z > -0.02) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }

  float invz = 1.0 / (-t.z);
  float fx = projectionMatrix[0][0] * 0.5 * resolution.x;
  float fy = projectionMatrix[1][1] * 0.5 * resolution.y;
  vec3 j0 = vec3(fx * invz, 0.0, -fx * t.x * invz * invz);
  vec3 j1 = vec3(0.0, fy * invz, -fy * t.y * invz * invz);

  float a = dot(j0, covV * j0) + 0.3;
  float b = dot(j0, covV * j1);
  float c = dot(j1, covV * j1) + 0.3;

  float mid = 0.5 * (a + c);
  float disc = sqrt(max(mid * mid - (a * c - b * b), 0.09));
  float l1 = mid + disc;
  float l2 = max(mid - disc, 0.09);

  vec2 v1 = (abs(b) < 1e-9)
    ? ((a >= c) ? vec2(1.0, 0.0) : vec2(0.0, 1.0))
    : normalize(vec2(b, l1 - a));
  vec2 v2 = vec2(-v1.y, v1.x);

  vec2 offset = (v1 * sqrt(l1) * position.x + v2 * sqrt(l2) * position.y) * 2.0;
  vec4 clip = projectionMatrix * vec4(t, 1.0);
  clip.xy += (offset / (0.5 * resolution)) * clip.w;
  gl_Position = clip;

  vQuad = position.xy * 2.0;
  vColor = aColor;
  vAlpha = aAlpha;
}
`;

const FRAG = /* glsl */`
precision highp float;
varying vec2 vQuad;
varying vec3 vColor;
varying float vAlpha;
void main() {
  float r2 = dot(vQuad, vQuad);
  if (r2 > 4.0) discard;
  float alpha = exp(-0.5 * r2) * vAlpha;
  if (alpha < 0.004) discard;
  gl_FragColor = vec4(vColor, alpha);
  #include <colorspace_fragment>
}
`;

// ---------------------------------------------------------------- 应用状态
const state = {
  layers: new Map(),      // key -> { key, mesh, data, visible }
  root: new THREE.Group(),
  scale: 1,
  history: [],            // { type:'delete', layer, indices } | { type:'scale', from, to }
  cursor: 0,
  selected: 0,
  tool: 'none',
  dirty: true,
};

const BASE_POS = new THREE.BufferAttribute(
  new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3);
const BASE_INDEX = new THREE.BufferAttribute(new Uint16Array([0, 1, 2, 0, 2, 3]), 1);

// ---------------------------------------------------------------- 渲染器
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setClearColor(0x0b0d12, 1);
viewerEl.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.01, 5000);
camera.up.set(0, 1, 0);
camera.position.set(3, 2, 5);
scene.add(state.root);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.screenSpacePanning = true;
controls.maxDistance = 4000;

const uniforms = { resolution: { value: new THREE.Vector2(1, 1) } };
const material = new THREE.ShaderMaterial({
  vertexShader: VERT,
  fragmentShader: FRAG,
  uniforms,
  transparent: true,
  depthTest: false,
  depthWrite: false,
  blending: THREE.NormalBlending,
});

function syncResolution() {
  const size = new THREE.Vector2();
  renderer.getDrawingBufferSize(size);
  uniforms.resolution.value.copy(size);
}
syncResolution();

window.addEventListener('resize', () => {
  const w = window.innerWidth, h = window.innerHeight;
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
  syncResolution();
  state.dirty = true;
});

// ---------------------------------------------------------------- 图层
function addLayer(key, data, label) {
  const geo = new THREE.InstancedBufferGeometry();
  geo.setAttribute('position', BASE_POS);
  geo.setIndex(BASE_INDEX);
  geo.setAttribute('aCenter', new THREE.InstancedBufferAttribute(data.pos, 3));
  geo.setAttribute('aScale', new THREE.InstancedBufferAttribute(data.scale, 3));
  geo.setAttribute('aRot', new THREE.InstancedBufferAttribute(data.rot, 4));
  geo.setAttribute('aColor', new THREE.InstancedBufferAttribute(data.color, 3));
  geo.setAttribute('aAlpha', new THREE.InstancedBufferAttribute(data.alpha, 1));
  geo.setAttribute('aMask', new THREE.InstancedBufferAttribute(data.mask, 1));
  geo.instanceCount = data.count;
  geo.boundingSphere = new THREE.Sphere(data.center.clone(), data.radius * 1.5);

  const mesh = new THREE.Mesh(geo, material);
  mesh.frustumCulled = false;
  mesh.visible = true;
  state.root.add(mesh);

  const layer = { key, label: label || key, mesh, data, visible: true, alive: data.count, _pending: null };
  state.layers.set(key, layer);
  return layer;
}

async function fetchWithProgress(url, onProgress) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`下载失败 ${url}：HTTP ${res.status}`);
  const total = Number(res.headers.get('content-length') || 0);
  if (!res.body || !total) return res.arrayBuffer();
  const reader = res.body.getReader();
  const chunks = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    got += value.length;
    if (onProgress) onProgress(got / total);
  }
  const out = new Uint8Array(got);
  let off = 0;
  for (const c of chunks) { out.set(c, off); off += c.length; }
  return out.buffer;
}

async function loadScene(key, url, label) {
  const buf = await fetchWithProgress(url, (p) => {
    noteEl.textContent = `下载 ${label} … ${Math.round(p * 100)}%`;
  });
  noteEl.textContent = `解析 ${label}（${(buf.byteLength / 1048576).toFixed(0)}MB）…`;
  // 让"载入中"先刷出来
  await new Promise((r) => requestAnimationFrame(r));
  const data = parsePly(buf);
  const layer = addLayer(key, data, label);
  state.dirty = true;
  return layer;
}

function fitCamera() {
  let center = new THREE.Vector3();
  let radius = 0;
  let n = 0;
  for (const layer of state.layers.values()) {
    center.add(layer.data.center);
    radius = Math.max(radius, layer.data.radius);
    n += 1;
  }
  if (!n) return;
  center.multiplyScalar(1 / n);
  // 球面包住 98% 的点，再按垂直 fov 反算距离（1.1 倍余量）
  const dist = (radius / Math.tan((camera.fov * Math.PI) / 360)) * 1.1;
  controls.target.copy(center);
  camera.position.set(
    center.x + dist * 0.44,
    center.y + dist * 0.34,
    center.z + dist * 0.83
  );
  camera.near = Math.max(radius / 2000, 0.005);
  camera.far = radius * 200;
  camera.updateProjectionMatrix();
  controls.update();
  state.dirty = true;
}

// ---------------------------------------------------------------- 状态栏 / 历史
function visibleCount() {
  let sum = 0;
  for (const layer of state.layers.values()) {
    if (!layer.visible) continue;
    sum += layer.alive;
  }
  return sum;
}

function updateStatus() {
  stCount.textContent = String(visibleCount());
  stSel.textContent = String(state.selected);
  stScale.textContent = state.scale.toFixed(3);
  stHist.textContent = `${state.cursor}/${state.history.length}`;
  for (const [key, layer] of state.layers) {
    const btn = document.querySelector(`[data-layer="${key}"]`);
    if (btn) {
      btn.classList.toggle('off', !layer.visible);
      btn.setAttribute('aria-pressed', String(layer.visible));
    }
  }
}

function pushOp(op) {
  state.history.length = state.cursor; // 新操作丢弃 redo 分支
  state.history.push(op);
  if (state.history.length > 100) state.history.shift();
  state.cursor = state.history.length;
  state.dirty = true;
  updateStatus();
}

function applyMask(layer, indices, value) {
  const mask = layer.data.mask;
  let delta = 0;
  for (let i = 0; i < indices.length; i++) {
    const k = indices[i];
    if ((mask[k] > 0.5) === (value > 0.5)) continue;
    mask[k] = value;
    delta += value > 0.5 ? 1 : -1;
  }
  layer.alive += delta;
  const attr = layer.mesh.geometry.getAttribute('aMask');
  attr.needsUpdate = true;
}

function undo() {
  if (state.cursor === 0) { toast('没有可撤销的操作'); return; }
  const op = state.history[state.cursor - 1];
  state.cursor -= 1;
  if (op.type === 'delete') {
    for (const g of op.groups) {
      applyMask(g.layer, g.indices, 1);
      if (!g.layer.visible) setLayerVisible(g.layer, true);
    }
  } else if (op.type === 'scale') {
    setScale(op.from);
  }
  state.selected = 0;
  clearSelectionBox();
  state.dirty = true;
  updateStatus();
}

function redo() {
  if (state.cursor >= state.history.length) { toast('没有可重做的操作'); return; }
  const op = state.history[state.cursor];
  state.cursor += 1;
  if (op.type === 'delete') {
    for (const g of op.groups) applyMask(g.layer, g.indices, 0);
  } else if (op.type === 'scale') {
    setScale(op.to);
  }
  state.selected = 0;
  clearSelectionBox();
  state.dirty = true;
  updateStatus();
}

function setLayerVisible(layer, v) {
  layer.visible = v;
  layer.mesh.visible = v;
  state.dirty = true;
  updateStatus();
}

function setScale(s) {
  state.scale = s;
  state.root.scale.setScalar(s);
  state.root.updateMatrixWorld(true);
  state.dirty = true;
  updateStatus();
}

// ---------------------------------------------------------------- 框选 / 删除
const vpMatrix = new THREE.Matrix4();
const tmpVec = new THREE.Vector4();

/** 返回每个可见图层的命中索引（NDC 矩形内、且在高斯前方）。 */
function selectInRect(rect) {
  const { x0, y0, x1, y1 } = rect; // NDC, y 向上
  for (const layer of state.layers.values()) layer._pending = null;
  for (const layer of state.layers.values()) {
    if (!layer.visible) continue;
    const data = layer.data;
    vpMatrix
      .copy(camera.projectionMatrix)
      .multiply(camera.matrixWorldInverse)
      .multiply(layer.mesh.matrixWorld);
    const e = vpMatrix.elements;
    const pos = data.pos, mask = data.mask;
    const hit = [];
    for (let i = 0, n = data.count; i < n; i++) {
      if (mask[i] < 0.5) continue;
      const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
      tmpVec.set(
        e[0] * x + e[4] * y + e[8] * z + e[12],
        e[1] * x + e[5] * y + e[9] * z + e[13],
        e[2] * x + e[6] * y + e[10] * z + e[14],
        e[3] * x + e[7] * y + e[11] * z + e[15]
      );
      const w = tmpVec.w;
      if (w <= 1e-6) continue;
      const nx = tmpVec.x / w, ny = tmpVec.y / w;
      if (nx >= x0 && nx <= x1 && ny >= y0 && ny <= y1) hit.push(i);
    }
    layer._pending = hit;
  }
}

function deleteSelection() {
  const targets = [];
  for (const layer of state.layers.values()) {
    const idx = layer._pending;
    if (layer.visible && idx) {
      // 只保留仍然存活的（避免重复删除造成历史不一致）
      const alive = idx.filter((i) => layer.data.mask[i] > 0.5);
      if (alive.length) targets.push({ layer, indices: Uint32Array.from(alive) });
    }
  }
  if (!targets.length) { toast('没有选区可删除：先用「矩形框选」圈一块'); return; }
  for (const t of targets) applyMask(t.layer, t.indices, 0);
  // 一个删除动作可能跨图层，压一条跨图层历史（undo 时逐个还原）
  pushOp({ type: 'delete', groups: targets });
  state.selected = 0;
  for (const layer of state.layers.values()) layer._pending = null;
  clearSelectionBox();
  state.dirty = true;
  updateStatus();
}

// ---------------------------------------------------------------- 交互
let drag = null;

// 同时接受 PointerEvent 与 MouseEvent：自动化工具可能只派发合成 MouseEvent。
function onDragStart(e) {
  if (state.tool !== 'rect' || e.button !== 0) return;
  drag = { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY };
  controls.enabled = false;
  selEl.style.display = 'block';
  selEl.style.left = drag.sx + 'px';
  selEl.style.top = drag.sy + 'px';
  selEl.style.width = '0px';
  selEl.style.height = '0px';
  // 合成 MouseEvent 没有活动 pointer，setPointerCapture 会抛 NotFoundError
  if (e.pointerId !== undefined && e.pointerId !== null) {
    try { renderer.domElement.setPointerCapture(e.pointerId); } catch { /* 忽略 */ }
  }
}

function onDragMove(e) {
  if (!drag) return;
  drag.x = e.clientX; drag.y = e.clientY;
  selEl.style.left = Math.min(drag.sx, drag.x) + 'px';
  selEl.style.top = Math.min(drag.sy, drag.y) + 'px';
  selEl.style.width = Math.abs(drag.x - drag.sx) + 'px';
  selEl.style.height = Math.abs(drag.y - drag.sy) + 'px';
}

function onDragEnd() {
  if (!drag) return;
  const { sx, sy, x, y } = drag;
  drag = null;
  selEl.style.display = 'none';
  controls.enabled = true;

  const w = window.innerWidth, h = window.innerHeight;
  if (Math.abs(x - sx) < 3 || Math.abs(y - sy) < 3) {
    toast('框选面积太小，请拖出一个矩形');
    state.selected = 0;
    updateStatus();
    return;
  }
  const rect = {
    x0: (Math.min(sx, x) / w) * 2 - 1,
    x1: (Math.max(sx, x) / w) * 2 - 1,
    y0: 1 - (Math.max(sy, y) / h) * 2,
    y1: 1 - (Math.min(sy, y) / h) * 2,
  };
  selectInRect(rect);
  let total = 0;
  for (const layer of state.layers.values()) {
    if (layer._pending) total += layer._pending.length;
  }
  state.selected = total;
  updateStatus();
  if (!total) {
    toast('矩形内没有高斯点');
    selEl.style.display = 'none';
    lastRect = null;
  } else {
    // 保留选区框，直到下一次操作（用户能看到"框在哪"）
    lastRect = { left: Math.min(sx, x), top: Math.min(sy, y), w: Math.abs(x - sx), h: Math.abs(y - sy) };
    selEl.style.left = lastRect.left + 'px';
    selEl.style.top = lastRect.top + 'px';
    selEl.style.width = lastRect.w + 'px';
    selEl.style.height = lastRect.h + 'px';
    selEl.style.display = 'block';
  }
}

let lastRect = null;
function clearSelectionBox() {
  lastRect = null;
  selEl.style.display = 'none';
}

renderer.domElement.addEventListener('pointerdown', onDragStart);
renderer.domElement.addEventListener('mousedown', onDragStart);
window.addEventListener('pointermove', onDragMove);
window.addEventListener('mousemove', onDragMove);
window.addEventListener('pointerup', onDragEnd);
window.addEventListener('mouseup', onDragEnd);

// UI 契约按钮
document.querySelectorAll('[data-layer]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const layer = state.layers.get(btn.dataset.layer);
    if (!layer) { toast('图层还没载入完：' + btn.dataset.layer); return; }
    setLayerVisible(layer, !layer.visible);
  });
});

document.querySelectorAll('[data-tool]').forEach((btn) => {
  btn.addEventListener('click', () => {
    state.tool = state.tool === btn.dataset.tool ? 'none' : btn.dataset.tool;
    clearSelectionBox();
    document.querySelectorAll('[data-tool]').forEach((b) => {
      b.classList.toggle('active', b.dataset.tool === state.tool);
    });
  });
});

document.querySelectorAll('[data-action]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const act = btn.dataset.action;
    try {
      if (act === 'delete') deleteSelection();
      else if (act === 'undo') undo();
      else if (act === 'redo') redo();
    } catch (err) {
      toast(`${act} 失败：${err?.message || err}`);
    }
  });
});

document.querySelectorAll('[data-transform]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const from = state.scale;
    const to = btn.dataset.transform === 'reset' ? 1 : from * 0.5;
    if (to === from) return;
    setScale(to);
    pushOp({ type: 'scale', from, to });
  });
});

// 键盘快捷键（额外便利，不影响契约）
window.addEventListener('keydown', (e) => {
  if (e.target instanceof HTMLInputElement) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
    e.preventDefault();
    if (e.shiftKey) redo(); else undo();
  } else if (e.key === 'Delete' || e.key === 'Backspace') {
    deleteSelection();
  } else if (e.key === 'Escape') {
    state.tool = 'none';
    clearSelectionBox();
    document.querySelectorAll('[data-tool]').forEach((b) => b.classList.remove('active'));
  }
});

// ---------------------------------------------------------------- 拖放（R8）
let dragCounter = 0;
window.addEventListener('dragenter', (e) => {
  e.preventDefault();
  dragCounter += 1;
  dropEl.style.display = 'block';
});
window.addEventListener('dragover', (e) => { e.preventDefault(); });
window.addEventListener('dragleave', (e) => {
  e.preventDefault();
  dragCounter = Math.max(0, dragCounter - 1);
  if (!dragCounter) dropEl.style.display = 'none';
});
window.addEventListener('drop', async (e) => {
  e.preventDefault();
  dragCounter = 0;
  dropEl.style.display = 'none';
  const file = e.dataTransfer?.files?.[0];
  if (!file) return;
  try {
    if (!/\.ply$/i.test(file.name)) throw new Error(`只接受 .ply 文件（收到 ${file.name}）`);
    if (file.size > 512 * 1024 * 1024) {
      throw new Error(`文件过大：${(file.size / 1048576).toFixed(0)}MB，上限 512MB`);
    }
    const key = 'drop-' + file.name.replace(/[^\w.-]/g, '_').slice(0, 24);
    const buf = await file.arrayBuffer();
    const data = parsePly(buf);
    const layer = addLayer(key, data, file.name);
    const row = document.querySelector('#ui .row');
    if (row && !document.querySelector(`[data-layer="${key}"]`)) {
      const b = document.createElement('button');
      b.dataset.layer = key;
      b.textContent = file.name.slice(0, 14);
      b.addEventListener('click', () => setLayerVisible(layer, !layer.visible));
      row.appendChild(b);
    }
    state.dirty = true;
    updateStatus();
    toast(`已载入 ${file.name}（${(data.count / 1000).toFixed(0)}k 高斯）`);
  } catch (err) {
    toast('载入失败：' + (err?.message || err));
  }
});

// 切走标签页时暂停渲染，回来再继续（R8）
let running = true;
document.addEventListener('visibilitychange', () => {
  running = !document.hidden;
  if (running) state.dirty = true;
});

// WebGL 上下文丢失（切标签页 / 驱动重置）时给出可见反馈并等待恢复，而不是白屏
renderer.domElement.addEventListener('webglcontextlost', (e) => {
  e.preventDefault();
  toast('渲染上下文丢失，等待浏览器恢复…');
});
renderer.domElement.addEventListener('webglcontextrestored', () => {
  syncResolution();
  state.dirty = true;
  toast('渲染上下文已恢复');
});

// ---------------------------------------------------------------- 主循环
function frame() {
  requestAnimationFrame(frame);
  if (!running) return;
  const damped = controls.update();
  if (state.dirty || damped) {
    renderer.render(scene, camera);
    state.dirty = false;
  }
}

// ---------------------------------------------------------------- 启动
async function boot() {
  updateStatus();
  frame();
  try {
    noteEl.textContent = '载入 gallery.ply（124MB）…';
    await loadScene('gallery', '/scenes/gallery.ply', 'Gallery');
    noteEl.textContent = '载入 rings.ply（124MB）…';
    await loadScene('rings', '/scenes/rings.ply', 'Rings');
    noteEl.textContent = '';
    noteEl.style.display = 'none';
    fitCamera();
    state.dirty = true;
    updateStatus();
    console.log('[3dgs-editor] ready', {
      layers: [...state.layers.keys()],
      splats: [...state.layers.values()].map((l) => l.data.count),
    });
  } catch (err) {
    noteEl.textContent = '载入失败：' + (err?.message || err);
    noteEl.style.display = 'grid';
    toast('场景载入失败：' + (err?.message || err));
  }
}

// 调试入口
function debugSample() {
  renderer.render(scene, camera);
  const gl = renderer.getContext();
  const w = renderer.domElement.width, h = renderer.domElement.height;
  const px = new Uint8Array(w * h * 4);
  gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  let lit = 0, sum = 0;
  for (let i = 0; i < w * h; i++) {
    const l = px[i * 4] + px[i * 4 + 1] + px[i * 4 + 2];
    sum += l;
    if (l > 60) lit++;
  }
  return { w, h, lit, litFrac: +(lit / (w * h)).toFixed(4), avg: +(sum / (w * h) / 3).toFixed(1) };
}

window.__APP__ = {
  state, camera, controls, renderer, scene, loadScene, fitCamera, undo, redo,
  debugSample, selectInRect, deleteSelection,
};

boot();
