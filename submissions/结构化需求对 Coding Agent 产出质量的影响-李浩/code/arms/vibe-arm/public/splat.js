import * as THREE from "three";

// 一个高斯 = 4 张纹理里的一格：位置 / 尺度 / 旋转四元数 / 颜色+alpha(8bit)
const TEX_W = 2048;

const VERT = /* glsl */ `
precision highp float;

uniform sampler2D uPos;
uniform sampler2D uScale;
uniform sampler2D uRot;
uniform sampler2D uColor;
uniform sampler2D uSel;
uniform vec2  uTexSize;
uniform vec2  uViewport;
uniform vec2  uFocal;
uniform vec3  uTint;
uniform float uTintMix;

attribute float aIndex;
attribute vec2  aCorner;

varying vec2 vQuad;
varying vec4 vColor;

vec4 fetch4(sampler2D tex, float i) {
  float y = floor(i / uTexSize.x);
  float x = i - y * uTexSize.x;
  return texture2D(tex, (vec2(x, y) + 0.5) / uTexSize);
}

void main() {
  vec4 P = fetch4(uPos, aIndex);
  vec4 S = fetch4(uScale, aIndex);
  vec4 Q = fetch4(uRot, aIndex);
  vec4 C = fetch4(uColor, aIndex);

  vec4 viewPos = viewMatrix * modelMatrix * vec4(P.xyz, 1.0);
  vec4 clip = projectionMatrix * viewPos;
  if (clip.w <= 0.0001) {
    gl_Position = vec4(0.0, 0.0, 2.0, 1.0);
    vQuad = vec2(0.0);
    vColor = vec4(0.0);
    return;
  }

  // 旋转矩阵（列 = 旋转后的基向量）
  mat3 R = mat3(
    vec3(1.0 - 2.0*(Q.y*Q.y + Q.z*Q.z), 2.0*(Q.x*Q.y + Q.w*Q.z), 2.0*(Q.x*Q.z - Q.w*Q.y)),
    vec3(2.0*(Q.x*Q.y - Q.w*Q.z), 1.0 - 2.0*(Q.x*Q.x + Q.z*Q.z), 2.0*(Q.y*Q.z + Q.w*Q.x)),
    vec3(2.0*(Q.x*Q.z + Q.w*Q.y), 2.0*(Q.y*Q.z - Q.w*Q.x), 1.0 - 2.0*(Q.x*Q.x + Q.y*Q.y))
  );

  mat3 M = mat3(modelViewMatrix);
  vec3 v0 = M * (R[0] * S.x);
  vec3 v1 = M * (R[1] * S.y);
  vec3 v2 = M * (R[2] * S.z);
  mat3 T = mat3(v0 * v0.x, v0 * v0.y, v0 * v0.z)
         + mat3(v1 * v1.x, v1 * v1.y, v1 * v1.z)
         + mat3(v2 * v2.x, v2 * v2.y, v2 * v2.z);

  float iz = 1.0 / viewPos.z;
  vec3 r0 = vec3(uFocal.x * iz, 0.0, -uFocal.x * viewPos.x * iz * iz);
  vec3 r1 = vec3(0.0, uFocal.y * iz, -uFocal.y * viewPos.y * iz * iz);

  float c00 = dot(r0, T * r0) + 0.3;
  float c01 = dot(r0, T * r1);
  float c11 = dot(r1, T * r1) + 0.3;

  float mid = 0.5 * (c00 + c11);
  float rad = sqrt(max(0.0, 0.25 * (c00 - c11) * (c00 - c11) + c01 * c01));
  float l1 = mid + rad;
  float l2 = max(mid - rad, 0.0);

  vec2 e1 = abs(c01) > 1e-7 ? normalize(vec2(c01, l1 - c00)) : vec2(1.0, 0.0);
  vec2 e2 = vec2(-e1.y, e1.x);

  // 半边长 = 3 sigma = 3*sqrt(lambda)；片元里 exp(-4.5 * t*t)
  vec2 ax1 = e1 * (3.0 * sqrt(l1));
  vec2 ax2 = e2 * (3.0 * sqrt(l2));
  vec2 off = aCorner.x * ax1 + aCorner.y * ax2;

  float maxAxis = max(length(ax1), length(ax2));
  if (maxAxis > 4096.0) off *= 4096.0 / maxAxis;

  gl_Position = clip;
  gl_Position.xy += off * (2.0 / uViewport) * clip.w;

  vQuad = aCorner;
  float sel = fetch4(uSel, aIndex).r;
  vColor = vec4(mix(C.rgb, uTint, sel * uTintMix), C.a);
}
`;

const FRAG = /* glsl */ `
precision highp float;
varying vec2 vQuad;
varying vec4 vColor;

void main() {
  float a = exp(-4.5 * dot(vQuad, vQuad)) * vColor.a;
  if (a < 0.004) discard;
  gl_FragColor = vec4(vColor.rgb * a, a);
}
`;

// 所有图层共用的四边形顶点
const CORNERS = new THREE.BufferAttribute(new Float32Array([-1, -1, 1, -1, 1, 1, -1, 1]), 2);
const QUAD_INDEX = new THREE.BufferAttribute(new Uint16Array([0, 1, 2, 0, 2, 3]), 1);

function makeTex(dataArr, n, Type) {
  const h = Math.max(1, Math.ceil(n / TEX_W));
  const total = TEX_W * h * 4;
  let arr = dataArr;
  if (dataArr.length !== total) {
    arr = new Type(total);
    arr.set(dataArr);
  }
  const t = new THREE.DataTexture(arr, TEX_W, h, THREE.RGBAFormat, Type === Uint8Array ? THREE.UnsignedByteType : THREE.FloatType);
  t.minFilter = THREE.NearestFilter;
  t.magFilter = THREE.NearestFilter;
  t.generateMipmaps = false;
  t.unpackAlignment = 1;
  t.needsUpdate = true;
  return t;
}

export class SplatLayer {
  constructor(name, data, viewport) {
    this.name = name;
    this.data = data;
    this.n = data.count;
    this.visible = true;
    this.worldScale = 1;

    this.aliveMask = new Uint8Array(this.n).fill(1);
    this.aliveList = new Uint32Array(this.n);
    for (let i = 0; i < this.n; i++) this.aliveList[i] = i;
    this.aliveCount = this.n;

    const pos = new Float32Array(this.n * 4);
    const scl = new Float32Array(this.n * 4);
    const rot = new Float32Array(this.n * 4);
    for (let i = 0; i < this.n; i++) {
      pos[i * 4] = data.position[i * 3];
      pos[i * 4 + 1] = data.position[i * 3 + 1];
      pos[i * 4 + 2] = data.position[i * 3 + 2];
      scl[i * 4] = data.scale[i * 3];
      scl[i * 4 + 1] = data.scale[i * 3 + 1];
      scl[i * 4 + 2] = data.scale[i * 3 + 2];
      rot[i * 4] = data.rot[i * 4];
      rot[i * 4 + 1] = data.rot[i * 4 + 1];
      rot[i * 4 + 2] = data.rot[i * 4 + 2];
      rot[i * 4 + 3] = data.rot[i * 4 + 3];
    }

    this.texPos = makeTex(pos, this.n, Float32Array);
    this.texScale = makeTex(scl, this.n, Float32Array);
    this.texRot = makeTex(rot, this.n, Float32Array);
    this.texColor = makeTex(data.color, this.n, Uint8Array);

    const selRows = Math.max(1, Math.ceil(this.n / TEX_W));
    this.selFlags = new Uint8Array(TEX_W * selRows * 4); // 纹理要整行对齐，尾部补零
    const selTex = new THREE.DataTexture(this.selFlags, TEX_W, selRows, THREE.RGBAFormat, THREE.UnsignedByteType);
    selTex.minFilter = THREE.NearestFilter;
    selTex.magFilter = THREE.NearestFilter;
    selTex.generateMipmaps = false;
    selTex.unpackAlignment = 1;
    selTex.needsUpdate = true;
    this.texSel = selTex;

    this.indexFloat = new Float32Array(this.n);
    this.indexU32 = new Uint32Array(this.indexFloat.buffer);
    this.selCount = 0;

    this.depth = new Float32Array(this.n);
    this.keys = new Uint16Array(this.n);
    this.counts = new Uint32Array(65536);
    this.sorted = new Uint32Array(this.n);

    const uniforms = {
      uPos: { value: this.texPos },
      uScale: { value: this.texScale },
      uRot: { value: this.texRot },
      uColor: { value: this.texColor },
      uSel: { value: this.texSel },
      uTexSize: { value: new THREE.Vector2(TEX_W, Math.max(1, Math.ceil(this.n / TEX_W))) },
      uViewport: { value: viewport.clone() },
      uFocal: { value: new THREE.Vector2(1, 1) },
      uTint: { value: new THREE.Color(1.0, 0.82, 0.25) },
      uTintMix: { value: 0.85 },
    };
    this.uniforms = uniforms;

    const base = {
      transparent: true,
      depthTest: false,
      depthWrite: false,
      blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneMinusSrcAlphaFactor,
      blendEquation: THREE.AddEquation,
    };
    this.material = new THREE.ShaderMaterial({ ...base, uniforms, vertexShader: VERT, fragmentShader: FRAG });

    this.idxAttr = new THREE.InstancedBufferAttribute(this.indexFloat, 1);
    this.idxAttr.setUsage(THREE.DynamicDrawUsage);

    this.geometry = new THREE.InstancedBufferGeometry();
    this.geometry.setAttribute("aCorner", CORNERS);
    this.geometry.setIndex(QUAD_INDEX);
    this.geometry.setAttribute("aIndex", this.idxAttr);
    this.geometry.instanceCount = this.aliveCount;

    this.mesh = new THREE.Mesh(this.geometry, this.material);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 0;

    this.updateIndexAll();
  }

  get center() {
    const d = this.data;
    return new THREE.Vector3((d.min[0] + d.max[0]) / 2, (d.min[1] + d.max[1]) / 2, (d.min[2] + d.max[2]) / 2);
  }

  get radius() {
    const d = this.data;
    return 0.5 * Math.hypot(d.max[0] - d.min[0], d.max[1] - d.min[1], d.max[2] - d.min[2]) || 1;
  }

  setVisible(v) {
    this.visible = v;
    this.mesh.visible = v;
  }

  setWorldScale(s) { this.worldScale = s; }

  setAlive(indices, value) {
    const m = this.aliveMask;
    for (let i = 0; i < indices.length; i++) m[indices[i]] = value;
    this.rebuildAlive();
  }

  rebuildAlive() {
    const m = this.aliveMask, l = this.aliveList;
    let c = 0;
    for (let i = 0; i < this.n; i++) if (m[i]) l[c++] = i;
    this.aliveCount = c;
    this.geometry.instanceCount = c;
  }

  updateIndexAll() {
    for (let i = 0; i < this.n; i++) this.indexFloat[i] = i;
    this.upload(0, this.aliveCount);
  }

  upload(start, count) {
    const a = this.idxAttr;
    if (a.addUpdateRange) { a.clearUpdateRanges(); a.addUpdateRange(start, count); }
    a.needsUpdate = true;
  }

  clearSelection() {
    this.selCount = 0;
    this.selFlags.fill(0);
    this.texSel.needsUpdate = true;
  }

  setSelection(indices) {
    this.selCount = indices.length;
    this.selFlags.fill(0);
    for (let i = 0; i < indices.length; i++) this.selFlags[indices[i] * 4] = 255;
    this.texSel.needsUpdate = true;
  }

  // 按相机深度排序 aliveList → indexFloat（远 → 近），实例顺序即混合顺序
  sort(camera) {
    const n = this.aliveCount;
    if (!n) return;
    const e = camera.matrixWorldInverse.elements;
    const pos = this.data.position;
    const list = this.aliveList;
    const depth = this.depth;
    const s = this.worldScale;

    let dmin = Infinity, dmax = -Infinity;
    for (let i = 0; i < n; i++) {
      const j = list[i] * 3;
      const x = pos[j] * s, y = pos[j + 1] * s, z = pos[j + 2] * s;
      const d = -(e[2] * x + e[6] * y + e[10] * z + e[14]);
      depth[i] = d;
      if (d < dmin) dmin = d;
      if (d > dmax) dmax = d;
    }
    const range = dmax - dmin || 1;
    const scale = 65535 / range;
    const keys = this.keys;
    const counts = this.counts;
    counts.fill(0);
    for (let i = 0; i < n; i++) {
      const k = 65535 - (((depth[i] - dmin) * scale) | 0);
      keys[i] = k;
      counts[k]++;
    }
    let sum = 0;
    for (let k = 0; k < 65536; k++) { const c = counts[k]; counts[k] = sum; sum += c; }
    const out = this.sorted;
    for (let i = 0; i < n; i++) out[counts[keys[i]]++] = list[i];
    const f = this.indexFloat;
    for (let i = 0; i < n; i++) f[i] = out[i];
    this.upload(0, n);
  }

  dispose() {
    this.texPos.dispose(); this.texScale.dispose(); this.texRot.dispose(); this.texColor.dispose();
    this.geometry.dispose();
    this.material.dispose();
    this.texSel.dispose();
  }
}
