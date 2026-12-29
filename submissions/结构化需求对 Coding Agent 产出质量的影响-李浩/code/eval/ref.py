# -*- coding: utf-8 -*-
"""ref.py — CPU 参考渲染（3DGS 标准光栅化的近似实现），作为"遮挡正确"的真值。

做法：
  1. 读 INRIA 3DGS .ply（248 B/高斯）
  2. 用 pose0.json 里记录的 view / projection 矩阵投影到同一机位
  3. 深度分桶 → 从远到近做 alpha 合成（这才是 3DGS 的正确顺序）
  4. 与两臂截图比较

注意：本实现每高斯按 1 像素点绘制（不是椭圆足迹），所以边缘比真实实现硬。
它只用来回答"这个像素上谁在前"，不用来评价画质。
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"E:\Repo\agent-exp")
SCENES = ROOT / "runs" / "S1" / "ws" / "public" / "scenes"
POSE = ROOT / "probes" / "pose-spec" / "pose0.json"

SH_C0 = 0.28209479177387814
NBINS = 384


def read_ply(path):
    """返回 pos(N,3), rgb(N,3), alpha(N,)。"""
    with open(path, "rb") as f:
        header, count, props = b"", 0, []
        while True:
            line = f.readline()
            header += line
            s = line.decode("ascii", "ignore").strip()
            if s.startswith("element vertex"):
                count = int(s.split()[-1])
            elif s.startswith("property"):
                props.append(s.split()[-1])
            elif s == "end_header":
                break
        off = f.tell()

    dt = np.dtype([(p, "<f4") for p in props])
    arr = np.memmap(path, dtype=dt, mode="r", offset=off, shape=(count,))

    pos = np.stack([arr["x"], arr["y"], arr["z"]], axis=1).astype(np.float32)
    dc = np.stack([arr["f_dc_0"], arr["f_dc_1"], arr["f_dc_2"]], axis=1).astype(np.float32)
    rgb = np.clip(SH_C0 * dc + 0.5, 0.0, 1.0)
    op = np.asarray(arr["opacity"], dtype=np.float32)
    alpha = 1.0 / (1.0 + np.exp(-op))
    return pos, rgb, alpha


def render(pose, W, H):
    P = np.array(pose["proj"], dtype=np.float64).reshape(4, 4).T
    V = np.array(pose["view"], dtype=np.float64).reshape(4, 4).T
    MVP = P @ V

    allpos, allrgb, allalpha = [], [], []
    for name in ("gallery.ply", "rings.ply"):
        p, c, a = read_ply(SCENES / name)
        allpos.append(p); allrgb.append(c); allalpha.append(a)
        print(f"  读入 {name}: {p.shape[0]:,} 高斯")
    pos = np.concatenate(allpos); rgb = np.concatenate(allrgb); alpha = np.concatenate(allalpha)

    h = np.concatenate([pos, np.ones((pos.shape[0], 1), np.float32)], axis=1).astype(np.float64)
    clip = h @ MVP.T
    w = clip[:, 3]

    front = w > 1e-6
    ndc = clip[front, :3] / w[front, None]
    ok = (np.abs(ndc[:, 0]) <= 1.0) & (np.abs(ndc[:, 1]) <= 1.0)
    ndc = ndc[ok]
    vw = w[front][ok]
    vrgb = rgb[front][ok]
    va = alpha[front][ok]

    px = np.clip(((ndc[:, 0] * 0.5 + 0.5) * W).astype(np.int32), 0, W - 1)
    py = np.clip(((1.0 - (ndc[:, 1] * 0.5 + 0.5)) * H).astype(np.int32), 0, H - 1)
    pix = py * W + px
    d = vw

    print(f"  投影后落在画面内: {pix.size:,} 高斯")

    # --- 深度分桶，从远到近 alpha 合成 ---
    dmin, dmax = d.min(), d.max()
    t = (d - dmin) / max(dmax - dmin, 1e-9)
    b = np.clip((t * (NBINS - 1)).astype(np.int32), 0, NBINS - 1)

    buf = np.zeros((H * W, 3), np.float64)
    for bi in range(NBINS - 1, -1, -1):          # 远 → 近
        m = b == bi
        if not m.any():
            continue
        ii = pix[m]
        aa = va[m][:, None].astype(np.float64)
        cc = vrgb[m].astype(np.float64) * aa
        A = np.zeros(H * W)
        C = np.zeros((H * W, 3))
        np.add.at(A, ii, aa[:, 0])
        for ch in range(3):
            np.add.at(C[:, ch], ii, cc[:, ch])
        A = np.clip(A, 0.0, 1.0)[:, None]
        buf = buf * (1.0 - A) + C

    img = np.clip(buf, 0, 1).reshape(H, W, 3)
    return (img * 255).astype(np.uint8)


def ssim(a, b):
    a = a.astype(np.float64); b = b.astype(np.float64)
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ma, mb = a.mean(), b.mean()
    va, vb = a.var(), b.var()
    cov = ((a - ma) * (b - mb)).mean()
    return ((2 * ma * mb + C1) * (2 * cov + C2)) / ((ma ** 2 + mb ** 2 + C1) * (va + vb + C2))


def main():
    import sys
    a = sys.argv[1:]
    get = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    pose_path = Path(get("--pose", str(POSE)))
    out_path = Path(get("--out", str(ROOT / "probes" / "reference.png")))
    pose = json.loads(pose_path.read_text(encoding="utf-8"))
    W, H = 1582, 904
    print(f"[ref] {pose_path.parent.name}  fov={pose['fov']}  相机={[round(v,2) for v in pose['camPos']]}")

    ref = render(pose, W, H)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(ref).save(out_path)
    print(f"[ref] 写出 {out_path}")


if __name__ == "__main__":
    main()
