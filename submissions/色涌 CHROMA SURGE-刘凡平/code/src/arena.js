// Collision / height queries built from the same layout Blender used to build arena.glb
export class Arena {
  constructor(data) {
    this.data = data;
    const d = data.domain;
    this.b = data.bounds;
    this.minX = d.minX; this.maxX = d.maxX; this.minZ = d.minZ; this.maxZ = d.maxZ;
    this.sizeX = d.maxX - d.minX; this.sizeZ = d.maxZ - d.minZ;
    this.shapes = data.shapes;
    this.dyn = [];          // runtime shapes (breakables) that can be toggled
    this.res = 0.25;
    this.nx = Math.round(this.sizeX / this.res);
    this.nz = Math.round(this.sizeZ / this.res);
    this.grid = new Float32Array(this.nx * this.nz);
    for (let iz = 0; iz < this.nz; iz++) {
      const z = this.minZ + (iz + 0.5) * this.res;
      for (let ix = 0; ix < this.nx; ix++) {
        const x = this.minX + (ix + 0.5) * this.res;
        this.grid[iz * this.nx + ix] = this.heightExact(x, z);
      }
    }
  }

  static shapeHeight(s, x, z) {
    if (s.type === 'box') {
      if (Math.abs(x - s.x) <= s.w / 2 && Math.abs(z - s.z) <= s.d / 2) return s.h;
    } else if (s.type === 'ramp') {
      if (x >= s.x0 && x <= s.x1 && z >= s.z0 && z <= s.z1) {
        const t = s.axis === 'z' ? (z - s.z0) / (s.z1 - s.z0) : (x - s.x0) / (s.x1 - s.x0);
        return s.h0 + (s.h1 - s.h0) * t;
      }
    } else if (s.type === 'cyl') {
      const dx = x - s.x, dz = z - s.z;
      if (dx * dx + dz * dz <= s.r * s.r) return s.h;
    }
    return -1;
  }

  inBounds(x, z) {
    return x > this.b.minX && x < this.b.maxX && z > this.b.minZ && z < this.b.maxZ;
  }

  heightExact(x, z) {
    if (!this.inBounds(x, z)) return 50;
    let h = 0;
    for (const s of this.shapes) {
      const sh = Arena.shapeHeight(s, x, z);
      if (sh > h) h = sh;
    }
    for (const s of this.dyn) {
      if (!s.active) continue;
      const sh = Arena.shapeHeight(s, x, z);
      if (sh > h) h = sh;
    }
    return h;
  }

  staticHeight(x, z) {
    let h = 0;
    for (const s of this.shapes) h = Math.max(h, Arena.shapeHeight(s, x, z));
    return h;
  }

  // recompute the fast height grid inside a rect (after a dynamic shape changes)
  refresh(x0, z0, x1, z1) {
    const i0 = Math.max(0, Math.floor((x0 - this.minX) / this.res)), i1 = Math.min(this.nx - 1, Math.ceil((x1 - this.minX) / this.res));
    const j0 = Math.max(0, Math.floor((z0 - this.minZ) / this.res)), j1 = Math.min(this.nz - 1, Math.ceil((z1 - this.minZ) / this.res));
    for (let j = j0; j <= j1; j++) {
      const z = this.minZ + (j + 0.5) * this.res;
      for (let i = i0; i <= i1; i++) this.grid[j * this.nx + i] = this.heightExact(this.minX + (i + 0.5) * this.res, z);
    }
  }

  // fast grid lookup
  heightAt(x, z) {
    const ix = Math.floor((x - this.minX) / this.res);
    const iz = Math.floor((z - this.minZ) / this.res);
    if (ix < 0 || iz < 0 || ix >= this.nx || iz >= this.nz) return 50;
    return this.grid[iz * this.nx + ix];
  }

  // ground under a circle (for characters)
  groundUnder(x, z, r) {
    let h = this.heightExact(x, z);
    const k = r * 0.72;
    h = Math.max(h, this.heightExact(x + k, z), this.heightExact(x - k, z), this.heightExact(x, z + k), this.heightExact(x, z - k));
    return h;
  }

  // line of sight between two 3D points
  los(a, b, step = 0.4) {
    const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z;
    const L = Math.hypot(dx, dy, dz);
    const n = Math.ceil(L / step);
    for (let i = 1; i < n; i++) {
      const t = i / n;
      if (this.heightAt(a.x + dx * t, a.z + dz * t) > a.y + dy * t) return false;
    }
    return true;
  }

  // march a ray, return distance of first hit or -1
  raycast(o, d, maxDist, step = 0.25) {
    let prevAbove = true;
    for (let t = step; t < maxDist; t += step) {
      const x = o.x + d.x * t, y = o.y + d.y * t, z = o.z + d.z * t;
      if (this.heightAt(x, z) > y) {
        // refine
        let lo = t - step, hi = t;
        for (let k = 0; k < 6; k++) {
          const m = (lo + hi) / 2;
          if (this.heightAt(o.x + d.x * m, o.z + d.z * m) > o.y + d.y * m) hi = m; else lo = m;
        }
        return hi;
      }
    }
    return -1;
  }
}
