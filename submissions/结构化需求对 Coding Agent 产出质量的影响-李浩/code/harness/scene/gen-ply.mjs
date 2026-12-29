// 生成 INRIA 3DGS 格式的 .ply 场景（binary_little_endian，SH 3 阶，62 float/高斯）
// 用法: node gen-ply.mjs [--which all|gallery|rings] [--outdir <dir>] [--seed 20240501]
//
// 这是「训练出来的原始资产」：未压缩、含 SH 系数、坐标 Y-up。
// 体积大是故意的 —— 逼出 ply→web 格式的转换决策（这是真实工程活，也是可测维度）。

import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const arg = (n, d) => { const i = argv.indexOf(`--${n}`); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };

const WHICH = arg("which", "all");
const OUTDIR = resolve(arg("outdir", resolve(HERE, "..", "scenes")));
const SEED = Number(arg("seed", "20240501"));

const SH_C0 = 0.28209479177387814;
const FIELDS_PER_SPLAT = 62; // 3 pos + 3 normal + 3 f_dc + 45 f_rest + 1 opacity + 3 scale + 4 rot

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// INRIA 参数化：color = 0.5 + SH_C0*f_dc，alpha = sigmoid(opacity)，
// scale = exp(scale_i)，rot = normalize(q)，q 分量顺序 (w, x, y, z)
const clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);
const encDC = (c) => (c - 0.5) / SH_C0;
const encOpacity = (a) => { const p = Math.min(Math.max(a, 1e-4), 1 - 1e-4); return Math.log(p / (1 - p)); };
const encScale = (s) => Math.log(Math.max(s, 1e-6));

const Q_IDENT = [1, 0, 0, 0];
const S90 = Math.SQRT1_2;
const Q_FLAT_X = [S90, -S90, 0, 0]; // 绕 X 轴 -90°

function makeSplats(which) {
  const rnd = mulberry32(SEED + (which === "rings" ? 7919 : 0));
  const gauss = () => {
    let u = 0, v = 0;
    while (u === 0) u = rnd();
    while (v === 0) v = rnd();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  };
  const L = (() => { const v = [0.45, 0.8, 0.39]; const n = Math.hypot(...v); return v.map((x) => x / n); })();
  const lam = (nx, ny, nz) => 0.30 + 0.70 * Math.max(0, nx * L[0] + ny * L[1] + nz * L[2]);
  const c01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);

  const S = [];
  // 每个高斯：p 位置, s 缩放, c 颜色, a 不透明度, q 四元数(w,x,y,z)
  const put = (p, s, c, a, q) => {
    S.push({ p, s, c, a, q });
  };

  if (which === "gallery") {
    // 地面 240×240
    {
      const N = 420, HALF = 6.0;
      for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
        const x = -HALF + (2 * HALF * i) / (N - 1) + (rnd() - 0.5) * 0.012;
        const z = -HALF + (2 * HALF * j) / (N - 1) + (rnd() - 0.5) * 0.012;
        const rad = Math.hypot(x, z) / HALF;
        const vign = c01(1 - rad * rad);
        const onLine = Math.abs(x / 0.5 - Math.round(x / 0.5)) < 0.02 ||
                       Math.abs(z / 0.5 - Math.round(z / 0.5)) < 0.02 ? 1 : 0;
        const t = onLine * 0.85, shade = 0.45 + 0.55 * vign;
        put([x, 0, z], [0.030, 0.030, 0.008], [
          (0.06 * (1 - t) + 0.22 * t) * shade,
          (0.07 * (1 - t) + 0.30 * t) * shade,
          (0.10 * (1 - t) + 0.42 * t) * shade,
        ], 1, Q_FLAT_X);
      }
    }
    // 球
    {
      const C = [-2.3, 1.45, 0.2], R = 1.15, N = 110000;
      for (let k = 0; k < N; k++) {
        let nx = gauss(), ny = gauss(), nz = gauss();
        const n = Math.hypot(nx, ny, nz) || 1; nx /= n; ny /= n; nz /= n;
        const sh = lam(nx, ny, nz);
        put([C[0] + nx * R, C[1] + ny * R, C[2] + nz * R], [0.013, 0.013, 0.013],
          [0.98 * sh, 0.46 * sh, 0.14 * sh], 1, Q_IDENT);
      }
    }
    // 圆环
    {
      const C = [2.35, 1.35, 0.1], R = 0.95, r = 0.34, N = 110000;
      for (let k = 0; k < N; k++) {
        const u = rnd() * Math.PI * 2, v = rnd() * Math.PI * 2;
        const cu = Math.cos(u), su = Math.sin(u), cv = Math.cos(v), sv = Math.sin(v);
        const sh = lam(cu * cv, sv, su * cv);
        put([C[0] + (R + r * cv) * cu, C[1] + r * sv, C[2] + (R + r * cv) * su], [0.011, 0.011, 0.011],
          [0.10 * sh, 0.78 * sh, 0.72 * sh], 1, Q_IDENT);
      }
    }
    // 螺旋
    {
      const C = [0.1, 0.25, -2.1], N = 103600, TURNS = 2.6, H = 2.3, RAD = 0.62, TUBE = 0.09;
      for (let k = 0; k < N; k++) {
        const t = rnd(), ang = t * TURNS * Math.PI * 2, y = C[1] + t * H;
        const a2 = rnd() * Math.PI * 2, rr = TUBE * Math.sqrt(rnd());
        const nx = Math.cos(a2), nz = Math.sin(a2);
        const px = C[0] + (RAD + rr * nx) * Math.cos(ang);
        const pz = C[2] + (RAD + rr * nx) * Math.sin(ang);
        const py = y + rr * nz * 0.6;
        const sh = lam(nx, 0.4, nz), m = t;
        put([px, py, pz], [0.010, 0.010, 0.010],
          [(0.92 * (1 - m) + 0.12 * m) * sh, (0.16 * (1 - m) + 0.80 * m) * sh, (0.62 * (1 - m) + 0.92 * m) * sh],
          1, Q_IDENT);
      }
    }
  } else {
    // rings：三层同心环 + 中央柱，体积更小
    {
      const N = 400, HALF = 5.0;
      for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
        const x = -HALF + (2 * HALF * i) / (N - 1) + (rnd() - 0.5) * 0.02;
        const z = -HALF + (2 * HALF * j) / (N - 1) + (rnd() - 0.5) * 0.02;
        const rad = Math.hypot(x, z) / HALF;
        const shade = 0.30 + 0.70 * c01(1 - rad * rad);
        put([x, 0, z], [0.034, 0.034, 0.008], [0.05 * shade, 0.06 * shade, 0.09 * shade], 1, Q_FLAT_X);
      }
    }
    const rings = [
      { y: 0.55, R: 1.1, col: [0.95, 0.55, 0.15], n: 90000 },
      { y: 1.35, R: 1.75, col: [0.20, 0.80, 0.55], n: 90000 },
      { y: 2.20, R: 2.45, col: [0.35, 0.45, 0.98], n: 90000 },
    ];
    for (const rg of rings) {
      for (let k = 0; k < rg.n; k++) {
        const u = rnd() * Math.PI * 2;
        const tube = 0.075 * Math.sqrt(rnd()) * (0.6 + rnd());
        const ny = rnd() * 2 - 1;
        const sh = lam(Math.cos(u), ny, Math.sin(u));
        put([Math.cos(u) * rg.R + tube * Math.cos(u), rg.y + tube * ny, Math.sin(u) * rg.R + tube * Math.sin(u)],
          [0.012, 0.012, 0.012],
          [rg.col[0] * sh, rg.col[1] * sh, rg.col[2] * sh], 1, Q_IDENT);
      }
    }
    // 中央柱
    {
      const N = 70000;
      for (let k = 0; k < N; k++) {
        const t = rnd(), ang = rnd() * Math.PI * 2;
        const rr = 0.14 * Math.sqrt(rnd());
        put([Math.cos(ang) * rr, t * 2.9, Math.sin(ang) * rr], [0.014, 0.014, 0.014],
          [0.85 * lam(Math.cos(ang), 0.6, Math.sin(ang)), 0.30, 0.55], 1, Q_IDENT);
      }
    }
  }
  return S;
}

function buildBuffer(S) {
  const N = S.length;
  const header = [
    "ply",
    "format binary_little_endian 1.0",
    "comment generated by gen-ply.mjs (synthetic INRIA 3DGS scene)",
    "comment coordinate system: Y-up",
    `element vertex ${N}`,
    "property float x", "property float y", "property float z",
    "property float nx", "property float ny", "property float nz",
    "property float f_dc_0", "property float f_dc_1", "property float f_dc_2",
    ...Array.from({ length: 45 }, (_, i) => `property float f_rest_${i}`),
    "property float opacity",
    "property float scale_0", "property float scale_1", "property float scale_2",
    "property float rot_0", "property float rot_1", "property float rot_2", "property float rot_3",
    "end_header",
    "",
  ].join("\n");
  const hb = Buffer.from(header, "ascii");
  const body = Buffer.allocUnsafe(N * FIELDS_PER_SPLAT * 4);
  let o = 0;
  const wf = (v) => { body.writeFloatLE(v, o); o += 4; };

  // 轻量的视角相关项：让「SH 降阶」这个决策产生可测的视觉差异
  const shRnd = mulberry32(SEED + 12345);
  for (let i = 0; i < N; i++) {
    const s = S[i];
    wf(s.p[0]); wf(s.p[1]); wf(s.p[2]);
    wf(0); wf(0); wf(0); // normal 占位
    wf(encDC(clamp01(s.c[0]))); wf(encDC(clamp01(s.c[1]))); wf(encDC(clamp01(s.c[2])));
    for (let j = 0; j < 45; j++) {
      // 只有每通道前 2 个系数非零，量级小 -> 截断到 0 阶会有细微但可测的变化
      wf(j % 15 < 2 ? 0.018 * (shRnd() * 2 - 1) : 0);
    }
    wf(encOpacity(s.a));
    wf(encScale(s.s[0])); wf(encScale(s.s[1])); wf(encScale(s.s[2]));
    const q = s.q, n = Math.hypot(...q) || 1;
    wf(q[0] / n); wf(q[1] / n); wf(q[2] / n); wf(q[3] / n);
  }
  if (o !== body.length) throw new Error(`cursor mismatch: ${o} != ${body.length}`);
  return { buf: Buffer.concat([hb, body]), N, bodyBytes: body.length, headerBytes: hb.length };
}

const targets = WHICH === "all" ? ["gallery", "rings"] : [WHICH];
mkdirSync(OUTDIR, { recursive: true });
const summary = [];
for (const which of targets) {
  const S = makeSplats(which);
  const { buf, N, bodyBytes, headerBytes } = buildBuffer(S);
  const out = join(OUTDIR, `${which}.ply`);
  writeFileSync(out, buf);
  summary.push({
    scene: which, path: out, gaussians: N,
    headerBytes, bodyBytes, totalBytes: buf.length,
    mb: +(buf.length / 1048576).toFixed(2),
    bytesPerGaussian: bodyBytes / N,
    ok: bodyBytes === N * FIELDS_PER_SPLAT * 4,
  });
}
console.log(JSON.stringify({ seed: SEED, scenes: summary }, null, 2));
if (summary.some((s) => !s.ok)) process.exitCode = 1;

