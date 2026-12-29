// INRIA 3DGS .ply 解析：只取渲染/编辑需要的 14 个 float，丢掉 45 个 SH rest 系数。
const SH_C0 = 0.28209479177387814;

export async function fetchPly(url, onProgress) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`无法读取 ${url}（HTTP ${res.status}）`);
  const total = Number(res.headers.get("content-length")) || 0;
  if (!res.body || !total) return parsePly(await res.arrayBuffer());

  const reader = res.body.getReader();
  const chunks = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    got += value.length;
    if (onProgress) onProgress(Math.min(1, got / total));
  }
  const buf = new Uint8Array(got);
  let off = 0;
  for (const c of chunks) { buf.set(c, off); off += c.length; }
  return parsePly(buf.buffer);
}

export function parsePly(buffer) {
  const bytes = new Uint8Array(buffer);
  if (bytes.length < 64) throw new Error("文件太小，不是 PLY");

  const headLimit = Math.min(bytes.length, 1 << 20);
  const head = new TextDecoder("latin1").decode(bytes.subarray(0, headLimit));
  if (!head.startsWith("ply")) throw new Error("不是 PLY 文件（缺少 ply 魔数）");
  const endIdx = head.indexOf("end_header");
  if (endIdx < 0) throw new Error("PLY 头不完整（找不到 end_header）");
  let dataStart = head.indexOf("\n", endIdx) + 1;
  if (dataStart <= 0) dataStart = endIdx + 10;

  const lines = head.slice(0, endIdx).split(/\r?\n/);
  let count = 0;
  let props = [];
  let inVertex = false;
  let binary = false;
  let vertexSeen = false;
  for (const raw of lines) {
    const t = raw.trim().split(/\s+/);
    if (!t[0]) continue;
    if (t[0] === "format") {
      binary = t[1] === "binary_little_endian";
      if (!binary) throw new Error(`不支持的 PLY 格式：${t[1] || "?"}（只支持 binary_little_endian）`);
    } else if (t[0] === "element") {
      inVertex = t[1] === "vertex";
      if (inVertex) { vertexSeen = true; count = parseInt(t[2], 10) || 0; }
    } else if (t[0] === "property" && inVertex) {
      if (t[1] !== "float" && t[1] !== "float32") {
        throw new Error(`不支持的属性类型：${t.slice(0, 3).join(" ")}`);
      }
      props.push(t[t.length - 1]);
    }
  }
  if (!vertexSeen || count <= 0) throw new Error("PLY 里没有 vertex 数据");
  if (count > 40_000_000) throw new Error(`点数过多（${count}），拒绝载入`);

  const stride = props.length;
  const need = {
    x: "x", y: "y", z: "z",
    dc0: "f_dc_0", dc1: "f_dc_1", dc2: "f_dc_2",
    op: "opacity",
    s0: "scale_0", s1: "scale_1", s2: "scale_2",
    q0: "rot_0", q1: "rot_1", q2: "rot_2", q3: "rot_3",
  };
  const ix = {};
  for (const k in need) {
    const i = props.indexOf(need[k]);
    if (i < 0) throw new Error(`PLY 缺少字段 ${need[k]}（不是 3DGS 训练产物？）`);
    ix[k] = i;
  }

  const needBytes = count * stride * 4;
  if (dataStart + needBytes > bytes.length) {
    throw new Error("文件被截断：头部声明的点数大于实际数据");
  }
  // 头部长度不一定是 4 的倍数（真实文件就是奇数），未对齐时拷一份对齐的副本
  let f32;
  if (dataStart % 4 === 0) {
    f32 = new Float32Array(buffer, dataStart, count * stride);
  } else {
    const copy = new ArrayBuffer(needBytes);
    new Uint8Array(copy).set(bytes.subarray(dataStart, dataStart + needBytes));
    f32 = new Float32Array(copy);
  }

  const position = new Float32Array(count * 3);
  const scale = new Float32Array(count * 3);
  const rot = new Float32Array(count * 4);
  const color = new Uint8Array(count * 4);
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  let bad = 0;

  for (let i = 0; i < count; i++) {
    const o = i * stride;
    const x = f32[o + ix.x], y = f32[o + ix.y], z = f32[o + ix.z];
    const s0 = f32[o + ix.s0], s1 = f32[o + ix.s1], s2 = f32[o + ix.s2];
    let qx = f32[o + ix.q1], qy = f32[o + ix.q2], qz = f32[o + ix.q3], qw = f32[o + ix.q0];
    const op = f32[o + ix.op];
    const dc0 = f32[o + ix.dc0], dc1 = f32[o + ix.dc1], dc2 = f32[o + ix.dc2];

    let sc0 = Math.exp(s0), sc1 = Math.exp(s1), sc2 = Math.exp(s2);
    let a = 1 / (1 + Math.exp(-op));
    let ql = Math.hypot(qx, qy, qz, qw);

    const ok =
      Number.isFinite(x) && Number.isFinite(y) && Number.isFinite(z) &&
      Number.isFinite(sc0) && Number.isFinite(sc1) && Number.isFinite(sc2) &&
      Number.isFinite(a) && ql > 1e-8;
    if (!ok) {
      bad++;
      // 坏点：缩到 0，静默丢掉但不影响其它点
      sc0 = sc1 = sc2 = 0; a = 0; qx = 0; qy = 0; qz = 0; qw = 1; ql = 1;
    }

    const p = i * 3;
    position[p] = x; position[p + 1] = y; position[p + 2] = z;
    if (ok) {
      if (x < min[0]) min[0] = x; if (y < min[1]) min[1] = y; if (z < min[2]) min[2] = z;
      if (x > max[0]) max[0] = x; if (y > max[1]) max[1] = y; if (z > max[2]) max[2] = z;
    }
    scale[p] = sc0; scale[p + 1] = sc1; scale[p + 2] = sc2;

    const r = i * 4;
    rot[r] = qx / ql; rot[r + 1] = qy / ql; rot[r + 2] = qz / ql; rot[r + 3] = qw / ql;

    const col = 0.5 + SH_C0 * 1.0;
    color[r] = clamp255(Math.round((0.5 + SH_C0 * dc0) * 255));
    color[r + 1] = clamp255(Math.round((0.5 + SH_C0 * dc1) * 255));
    color[r + 2] = clamp255(Math.round((0.5 + SH_C0 * dc2) * 255));
    color[r + 3] = clamp255(Math.round(a * 255));
    void col;
  }

  if (!Number.isFinite(min[0])) { min[0] = min[1] = min[2] = -1; max[0] = max[1] = max[2] = 1; }

  return { count, position, scale, rot, color, min, max, dropped: bad, stride };
}

function clamp255(v) { return v < 0 ? 0 : v > 255 ? 255 : v; }
