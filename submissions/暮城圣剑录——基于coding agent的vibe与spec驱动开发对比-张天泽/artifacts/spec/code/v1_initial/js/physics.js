// 物理、碰撞、几何与数学辅助工具（G-03, G-05, G-06, EN-05, PL-13, EN-03）

export function clamp(v, min, max) {
  return v < min ? min : (v > max ? max : v);
}

export function smoothstep(k) {
  const t = clamp(k, 0, 1);
  return 3 * t * t - 2 * t * t * t;
}

export function decay(v, k, dt) {
  return v * Math.pow(k, 60 * dt);
}

export function randRange(a, b) {
  return a + Math.random() * (b - a);
}

export function rectOverlap(a, b) {
  return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
}

export function pointInRect(px, py, r) {
  return px >= r.x && px <= r.x + r.w && py >= r.y && py <= r.y + r.h;
}

export function circleRectOverlap(cx, cy, radius, r) {
  const nx = clamp(cx, r.x, r.x + r.w);
  const ny = clamp(cy, r.y, r.y + r.h);
  const dx = cx - nx;
  const dy = cy - ny;
  return dx * dx + dy * dy <= radius * radius;
}

export function sectorRectOverlap(cx, cy, radius, dirAngle, halfSpreadRad, rect) {
  if (!circleRectOverlap(cx, cy, radius, rect)) return false;
  // 采样矩形 9 个点 + 矩形中心 + 扇形中心线与矩形的近似点
  const xs = [rect.x, rect.x + rect.w * 0.5, rect.x + rect.w];
  const ys = [rect.y, rect.y + rect.h * 0.5, rect.y + rect.h];
  for (let i = 0; i < 3; i++) {
    for (let j = 0; j < 3; j++) {
      const dx = xs[i] - cx;
      const dy = ys[j] - cy;
      const d2 = dx * dx + dy * dy;
      if (d2 <= radius * radius) {
        if (d2 < 1e-4) return true;
        const ang = Math.atan2(dy, dx);
        let diff = ang - dirAngle;
        while (diff > Math.PI) diff -= Math.PI * 2;
        while (diff < -Math.PI) diff += Math.PI * 2;
        if (Math.abs(diff) <= halfSpreadRad) return true;
      }
    }
  }
  // 射线检查扇形中心线及边界是否穿过矩形
  const testAngles = [dirAngle, dirAngle - halfSpreadRad, dirAngle + halfSpreadRad];
  for (const ang of testAngles) {
    const cos = Math.cos(ang);
    const sin = Math.sin(ang);
    for (let dist = 16; dist <= radius; dist += 16) {
      const px = cx + cos * dist;
      const py = cy + sin * dist;
      if (px >= rect.x && px <= rect.x + rect.w && py >= rect.y && py <= rect.y + rect.h) {
        return true;
      }
    }
  }
  return false;
}

export function distBetween(x1, y1, x2, y2) {
  return Math.hypot(x2 - x1, y2 - y1);
}

// EN-05：每段不超过 18px 均匀取点（至少 4 段，不含两端），任一点在实体内部即看不见
export function hasLineOfSight(x1, y1, x2, y2, solids) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const dist = Math.hypot(dx, dy);
  const steps = Math.max(4, Math.ceil(dist / 18));
  for (let i = 1; i < steps; i++) {
    const f = i / steps;
    const px = x1 + dx * f;
    const py = y1 + dy * f;
    for (let s = 0; s < solids.length; s++) {
      const r = solids[s];
      if (px > r.x && px < r.x + r.w && py > r.y && py < r.y + r.h) {
        return false;
      }
    }
  }
  return true;
}

// 通用实体水平+竖直移动碰撞（小怪用 EN-03）
export function moveEntityWithSolids(entity, vx, vy, dt, solids) {
  let hitLeft = false;
  let hitRight = false;
  let hitTop = false;
  let hitBottom = false;

  entity.x += vx * dt;
  for (let i = 0; i < solids.length; i++) {
    const s = solids[i];
    if (rectOverlap(entity, s)) {
      if (vx > 0) {
        entity.x = s.x - entity.w;
        hitRight = true;
      } else if (vx < 0) {
        entity.x = s.x + s.w;
        hitLeft = true;
      }
    }
  }

  entity.y += vy * dt;
  for (let i = 0; i < solids.length; i++) {
    const s = solids[i];
    if (rectOverlap(entity, s)) {
      if (vy > 0) {
        entity.y = s.y - entity.h;
        hitBottom = true;
      } else if (vy < 0) {
        entity.y = s.y + s.h;
        hitTop = true;
      }
    }
  }

  return { hitLeft, hitRight, hitTop, hitBottom };
}
