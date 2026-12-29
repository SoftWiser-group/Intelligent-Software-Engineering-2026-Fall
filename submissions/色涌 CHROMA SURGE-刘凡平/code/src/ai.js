import * as THREE from 'three';
import { TUNE } from './character.js';

// ---------------------------------------------------------------- navigation grid (1m) + A*
export class Nav {
  constructor(arena) {
    this.a = arena;
    const b = arena.b;
    this.cell = 1;
    this.minX = b.minX; this.minZ = b.minZ;
    this.w = Math.round(b.maxX - b.minX);
    this.h = Math.round(b.maxZ - b.minZ);
    const N = this.w * this.h;
    this.H = new Float32Array(N);
    this.ok = new Uint8Array(N);
    this.cost = new Float32Array(N).fill(1);
    this.links = new Map();   // jump pad cell -> landing cell
    this.refresh(this.minX, this.minZ, this.minX + this.w, this.minZ + this.h);
    this.g = new Float32Array(N);
    this.f = new Float32Array(N);
    this.from = new Int32Array(N);
    this.closed = new Uint8Array(N);
    this.stamp = new Uint32Array(N);
    this.cur = 0;
  }

  computeCell(i, j) {
    const x = this.minX + i + 0.5, z = this.minZ + j + 0.5;
    let hmax = 0, hmin = 99;
    for (const [dx, dz] of [[0, 0], [0.45, 0.45], [-0.45, 0.45], [0.45, -0.45], [-0.45, -0.45]]) {
      const hh = this.a.heightExact(x + dx, z + dz);
      hmax = Math.max(hmax, hh); hmin = Math.min(hmin, hh);
    }
    const k = j * this.w + i;
    this.H[k] = hmax;
    this.ok[k] = hmax < 10 && hmax - hmin < 0.6 ? 1 : 0;   // cells straddling edges are avoided
  }

  computeCost(i, j) {
    const k = j * this.w + i;
    if (!this.ok[k]) return;
    let pen = 0;
    for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
      const ii = i + di, jj = j + dj;
      if (ii < 0 || jj < 0 || ii >= this.w || jj >= this.h) { pen++; continue; }
      const kk = jj * this.w + ii;
      if (!this.ok[kk] || this.H[kk] > this.H[k] + 0.6) pen++;
    }
    this.cost[k] = 1 + pen * 0.6;
  }

  // recompute cells overlapping a world rect (terrain changed there)
  refresh(x0, z0, x1, z1) {
    const i0 = Math.max(0, Math.floor(x0 - this.minX) - 1), i1 = Math.min(this.w - 1, Math.ceil(x1 - this.minX) + 1);
    const j0 = Math.max(0, Math.floor(z0 - this.minZ) - 1), j1 = Math.min(this.h - 1, Math.ceil(z1 - this.minZ) + 1);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) this.computeCell(i, j);
    for (let j = Math.max(0, j0 - 1); j <= Math.min(this.h - 1, j1 + 1); j++)
      for (let i = Math.max(0, i0 - 1); i <= Math.min(this.w - 1, i1 + 1); i++) this.computeCost(i, j);
  }

  addLink(x, z, tx, tz) {
    const a = this.nearestOk(this.idx(x, z)), b = this.nearestOk(this.idx(tx, tz));
    if (a >= 0 && b >= 0) this.links.set(a, b);
  }

  idx(x, z) {
    const i = Math.floor(x - this.minX), j = Math.floor(z - this.minZ);
    if (i < 0 || j < 0 || i >= this.w || j >= this.h) return -1;
    return j * this.w + i;
  }

  nearestOk(k) {
    if (k >= 0 && this.ok[k]) return k;
    if (k < 0) return -1;
    const i0 = k % this.w, j0 = (k / this.w) | 0;
    for (let r = 1; r < 6; r++) for (let dj = -r; dj <= r; dj++) for (let di = -r; di <= r; di++) {
      const i = i0 + di, j = j0 + dj;
      if (i < 0 || j < 0 || i >= this.w || j >= this.h) continue;
      const kk = j * this.w + i;
      if (this.ok[kk]) return kk;
    }
    return -1;
  }

  center(k) {
    const i = k % this.w, j = (k / this.w) | 0;
    return { x: this.minX + i + 0.5, z: this.minZ + j + 0.5, h: this.H[k], pad: this.links.has(k) };
  }

  path(sx, sz, tx, tz, maxIter = 6000) {
    let s = this.nearestOk(this.idx(sx, sz));
    let t = this.nearestOk(this.idx(tx, tz));
    if (s < 0 || t < 0) return null;
    this.cur++;
    const W = this.w;
    const ti = t % W, tj = (t / W) | 0;
    const heap = [];
    const push = (k) => {
      heap.push(k);
      let n = heap.length - 1;
      while (n > 0) { const p = (n - 1) >> 1; if (this.f[heap[p]] <= this.f[k]) break; heap[n] = heap[p]; n = p; }
      heap[n] = k;
    };
    const pop = () => {
      const top = heap[0]; const last = heap.pop();
      if (heap.length) {
        let n = 0; const L = heap.length;
        while (true) {
          let l = 2 * n + 1, r = l + 1, m = n;
          if (l < L && this.f[heap[l]] < this.f[last]) m = l;
          if (r < L && this.f[heap[r]] < (m === n ? this.f[last] : this.f[heap[m]])) m = r;
          if (m === n) break;
          heap[n] = heap[m]; n = m;
        }
        heap[n] = last;
      }
      return top;
    };
    const touch = (k) => { if (this.stamp[k] !== this.cur) { this.stamp[k] = this.cur; this.g[k] = 1e9; this.closed[k] = 0; this.from[k] = -1; } };
    const hfn = (k) => { const i = k % W, j = (k / W) | 0; const dx = Math.abs(i - ti), dz = Math.abs(j - tj); return Math.max(dx, dz) + 0.41 * Math.min(dx, dz); };
    touch(s); this.g[s] = 0; this.f[s] = hfn(s); push(s);
    let it = 0;
    while (heap.length && it++ < maxIter) {
      const c = pop();
      if (c === t) break;
      if (this.closed[c]) continue;
      this.closed[c] = 1;
      const ci = c % W, cj = (c / W) | 0;
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
        if (!di && !dj) continue;
        const i = ci + di, j = cj + dj;
        if (i < 0 || j < 0 || i >= W || j >= this.h) continue;
        const n = j * W + i;
        if (!this.ok[n]) continue;
        const dh = this.H[n] - this.H[c];
        if (dh > 2.45) continue;                 // up to 2.4m via double jump
        if (di && dj) {   // no corner cutting
          const a1 = cj * W + i, a2 = j * W + ci;
          if (!this.ok[a1] || !this.ok[a2] || Math.abs(this.H[a1] - this.H[c]) > 0.5 || Math.abs(this.H[a2] - this.H[c]) > 0.5) continue;
        }
        touch(n);
        if (this.closed[n]) continue;
        const step = (di && dj ? 1.414 : 1) * this.cost[n] + (dh > 0.5 ? 3 : 0) + (dh > 1.3 ? 5 : 0) + (dh < -0.6 ? 0.5 : 0);
        const ng = this.g[c] + step;
        if (ng < this.g[n]) { this.g[n] = ng; this.from[n] = c; this.f[n] = ng + hfn(n); push(n); }
      }
      const L = this.links.get(c);
      if (L !== undefined) {
        touch(L);
        const ng = this.g[c] + 4;
        if (!this.closed[L] && ng < this.g[L]) { this.g[L] = ng; this.from[L] = c; this.f[L] = ng + hfn(L); push(L); }
      }
    }
    if (this.stamp[t] !== this.cur || this.from[t] === -1 && t !== s) return null;
    const out = [];
    for (let k = t; k !== -1 && k !== s; k = this.from[k]) out.push(this.center(k));
    out.reverse();
    return out;
  }
}

// ---------------------------------------------------------------- bot brain
const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _c = new THREE.Vector3();

export class BotBrain {
  constructor(game, ch, skill = 0.8) {
    this.game = game;
    this.ch = ch;
    this.skill = skill;
    this.input = { mx: 0, mz: 0, yaw: 0, pitch: 0, fire: false, dive: false, jump: false, bomb: false, special: false, aimPoint: new THREE.Vector3() };
    this.think = Math.random() * 0.2;
    this.path = null; this.pi = 0;
    this.goal = null; this.goalTimer = 0;
    this.target = null;
    this.mode = 'paint';
    this.strafe = Math.random() < 0.5 ? 1 : -1;
    this.strafeT = 0;
    this.stuckT = 0; this.lastPos = new THREE.Vector3();
    this.aimYaw = 0; this.aimPitch = 0;
    this.bombCd = 3 + Math.random() * 4;
    this.reaction = 0;
    this.sweep = Math.random() * 10;
  }

  reset() {
    this.path = null; this.goal = null; this.target = null; this.mode = 'paint';
    this.aimYaw = this.ch.yaw;
  }

  pickGoal() {
    const G = this.game, ch = this.ch, P = G.paint;
    const dirZ = ch.team === 0 ? 1 : -1;
    let best = null, bestScore = -1e9;
    for (let n = 0; n < 26; n++) {
      const x = THREE.MathUtils.randFloat(G.arena.b.minX + 2, G.arena.b.maxX - 2);
      const z = THREE.MathUtils.randFloat(G.arena.b.minZ + 4, G.arena.b.maxZ - 4);
      if (z * dirZ > 43) continue; // avoid enemy spawn deck
      const k = G.nav.idx(x, z);
      if (k < 0 || !G.nav.ok[k]) continue;
      const own = P.ownerAt(x, z);
      const d = Math.hypot(x - ch.pos.x, z - ch.pos.z);
      let score = (own === ch.team ? -6 : own === -1 ? 6 : 9) - Math.abs(d - 16) * 0.25 + z * dirZ * 0.08 + Math.random() * 3;
      // spread out from teammates
      for (const o of G.chars) if (o !== ch && o.team === ch.team && !o.dead && o.brain?.goal) score -= Math.max(0, 8 - Math.hypot(o.brain.goal.x - x, o.brain.goal.z - z)) * 0.6;
      if (score > bestScore) { bestScore = score; best = { x, z }; }
    }
    // power-up pickups are attractive goals
    for (const p of G.props?.pickups || []) {
      if (!p.item) continue;
      const d = Math.hypot(p.x - ch.pos.x, p.z - ch.pos.z);
      if (d > 26) continue;
      let score = 16 - d * 0.35 + Math.random() * 4;
      for (const o of G.chars) if (o !== ch && o.team === ch.team && !o.dead && o.brain?.goal?.pickup === p) score -= 20;
      if (score > bestScore) { bestScore = score; best = { x: p.x, z: p.z, pickup: p }; }
    }
    this.goal = best;
    this.goalTimer = 7 + Math.random() * 5;
    this.path = best ? G.nav.path(ch.pos.x, ch.pos.z, best.x, best.z) : null;
    this.pi = 0;
  }

  findTarget() {
    const G = this.game, ch = this.ch;
    let best = null, bd = 1e9;
    const eye = ch.eye(_a);
    for (const o of G.chars) {
      if (o.team === ch.team || o.dead) continue;
      const d = o.pos.distanceTo(ch.pos);
      if (d > 24) continue;
      // swimming enemies are hard to spot
      if (o.submerged && d > 6 && Math.hypot(o.vel.x, o.vel.z) < 6) continue;
      if (!G.arena.los(eye, o.center(_b))) continue;
      const score = d + (o === this.target ? -4 : 0);
      if (score < bd) { bd = score; best = o; }
    }
    if (best !== this.target) this.reaction = (0.45 - this.skill * 0.25) + Math.random() * 0.2;
    this.target = best;
  }

  update(dt) {
    const G = this.game, ch = this.ch, I = this.input;
    I.jump = false; I.bomb = false; I.special = false;
    if (ch.dead) { this.path = null; return I; }
    this.think -= dt;
    this.goalTimer -= dt;
    this.bombCd -= dt;
    this.reaction -= dt;
    this.sweep += dt;

    if (this.think <= 0) {
      this.think = 0.18 + Math.random() * 0.1;
      this.findTarget();
      if (this.breakTarget && (!this.breakTarget.alive || Math.random() < 0.08)) this.breakTarget = null;
      if (!this.breakTarget && !this.target && Math.random() < 0.05) this.breakTarget = G.props?.nearestBreakable(ch.pos, 8) || null;
      // stuck detection
      const moved = this.lastPos.distanceTo(ch.pos);
      this.lastPos.copy(ch.pos);
      if (this.mode !== 'fight' && moved < 0.25 && !ch.submerged) {
        this.stuckT += 0.2;
        if (this.stuckT > 0.6) { I.jump = true; }
        if (this.stuckT > 1.4) { this.stuckT = 0; this.pickGoal(); }
      } else this.stuckT = 0;

      if (ch.ink < 12 && this.mode !== 'refill') this.mode = 'refill';
      else if (this.mode === 'refill' && ch.ink > 85) this.mode = 'paint';
      if (this.mode !== 'refill' || ch.groundOwner !== ch.team) {
        if (this.target && ch.ink > 4) this.mode = 'fight';
        else if (this.mode === 'fight') this.mode = 'paint';
      }
      if (this.mode === 'refill' && this.target && ch.ink > 30) this.mode = 'fight';
      if (!this.goal || this.goalTimer <= 0 || (this.path && this.pi >= this.path.length)) this.pickGoal();
    }

    let mx = 0, mz = 0;
    let wantYaw = this.aimYaw, wantPitch = -0.2;
    let fire = false, dive = false;

    const followPath = () => {
      if (!this.path || this.pi >= this.path.length) return false;
      if (ch.launched) return true;   // riding a jump pad: let physics carry us
      let wp = this.path[this.pi];
      while (this.pi < this.path.length - 1 && Math.hypot(wp.x - ch.pos.x, wp.z - ch.pos.z) < (wp.pad ? 0.4 : 1.1)) wp = this.path[++this.pi];
      if (wp.pad) {   // walk exactly onto the pad
        const dx = wp.x - ch.pos.x, dz = wp.z - ch.pos.z, L = Math.hypot(dx, dz) || 1;
        mx = dx / L; mz = dz / L;
        return true;
      }
      // look ahead to smooth
      const la = this.path[Math.min(this.path.length - 1, this.pi + 1)];
      const tx = (wp.x * 2 + la.x) / 3, tz = (wp.z * 2 + la.z) / 3;
      const dx = tx - ch.pos.x, dz = tz - ch.pos.z;
      const L = Math.hypot(dx, dz);
      if (L < 0.6 && this.pi >= this.path.length - 1) { this.pi = this.path.length; return false; }
      mx = dx / (L || 1); mz = dz / (L || 1);
      const wd = Math.hypot(wp.x - ch.pos.x, wp.z - ch.pos.z);
      if (wp.h > ch.pos.y + 0.5 && wd < 2.0 && ch.onGround) I.jump = true;
      // second jump near the apex for tall ledges
      if (!ch.onGround && ch.airJumps > 0 && wp.h > ch.pos.y + 0.2 && ch.vel.y < 1.2 && wd < 2.8) I.jump = true;
      return true;
    };

    if (this.mode === 'fight' && this.target && !this.target.dead) {
      const t = this.target;
      const tc = t.center(_b);
      const d = Math.hypot(tc.x - ch.pos.x, tc.z - ch.pos.z);
      // lead
      const tt = d / TUNE.bulletSpeed;
      tc.x += t.vel.x * tt * this.skill; tc.z += t.vel.z * tt * this.skill;
      const m = ch.muzzleWorld(_c);
      const dx = tc.x - m.x, dz = tc.z - m.z, dy = tc.y - m.y;
      wantYaw = Math.atan2(dx, dz);
      const drop = Math.max(0, tt - 0.12);
      wantPitch = Math.atan2(dy + 0.5 * 18 * drop * drop, Math.hypot(dx, dz));
      // movement: keep preferred distance + strafe
      this.strafeT -= dt;
      if (this.strafeT <= 0) { this.strafe *= -1; this.strafeT = 0.6 + Math.random() * 1.2; if (Math.random() < 0.25 && ch.onGround) I.jump = true; }
      if (!ch.onGround && ch.airJumps > 0 && ch.vel.y < 0.5 && Math.random() < 0.03 * this.skill) I.jump = true;   // dodge with a double jump
      const ux = dx / (d || 1), uz = dz / (d || 1);
      const pref = 8.5;
      const radial = THREE.MathUtils.clamp((d - pref) * 0.35, -1, 1);
      mx = ux * radial + -uz * this.strafe * 0.8;
      mz = uz * radial + ux * this.strafe * 0.8;
      const aimErr = Math.abs(angDiff(this.aimYaw, wantYaw)) + Math.abs(this.aimPitch - wantPitch);
      fire = this.reaction <= 0 && d < 17 && aimErr < 0.22 && ch.ink > TUNE.shotCost;
      if (ch.hp < 35 && ch.groundOwner === ch.team && Math.random() < 0.02) { this.mode = 'refill'; }
      if (this.bombCd <= 0 && d > 7 && d < 15 && ch.ink > 75) { I.bomb = true; this.bombCd = 6 + Math.random() * 6; }
      if (ch.special >= TUNE.specialMax && d < 7) I.special = true;
      // don't walk into walls: check ahead
      const ahead = G.arena.groundUnder(ch.pos.x + mx * 0.9, ch.pos.z + mz * 0.9, 0.4);
      if (ahead > ch.pos.y + 0.55) { if (ahead < ch.pos.y + 1.4 && ch.onGround) I.jump = true; else { mx = -uz * this.strafe; mz = ux * this.strafe; } }
      // aim point for firing
      I.aimPoint.set(m.x + Math.sin(this.aimYaw) * Math.cos(this.aimPitch) * 30, m.y + Math.sin(this.aimPitch) * 30, m.z + Math.cos(this.aimYaw) * Math.cos(this.aimPitch) * 30);
    } else if (this.mode === 'refill') {
      if (ch.groundOwner === ch.team) {
        dive = true;
        // wiggle a little while refilling
        mx = Math.sin(this.sweep * 1.3) * 0.15; mz = Math.cos(this.sweep * 1.1) * 0.15;
      } else {
        // move toward the nearest own-paint cell
        if (!this.refillTarget || this.goalTimer <= 0 || G.paint.ownerAt(this.refillTarget.x, this.refillTarget.z) !== ch.team) {
          this.refillTarget = this.findOwnPaint();
          if (this.refillTarget) { this.path = G.nav.path(ch.pos.x, ch.pos.z, this.refillTarget.x, this.refillTarget.z); this.pi = 0; this.goalTimer = 5; }
        }
        if (!followPath()) { this.mode = 'paint'; }
        wantYaw = Math.atan2(mx, mz);
      }
    } else {
      // paint mode: walk the path, sweep fire across the ground
      if (!followPath()) {
        this.retry = (this.retry || 0) - dt;
        if (this.retry <= 0) { this.retry = 0.6; this.pickGoal(); }
        if (this.goal) {
          const dx = this.goal.x - ch.pos.x, dz = this.goal.z - ch.pos.z, L = Math.hypot(dx, dz) || 1;
          mx = dx / L; mz = dz / L;
        }
      }
      const moveYaw = Math.atan2(mx, mz);
      const remain = this.path ? this.path.length - this.pi : 0;
      const canSwim = ch.groundOwner === ch.team && remain > 6 && !this.target;
      const ahead = this.game.paint.ownerAt(ch.pos.x + mx * 3, ch.pos.z + mz * 3);
      if (canSwim && ahead === ch.team) { dive = true; }
      else {
        wantYaw = moveYaw + Math.sin(this.sweep * 2.6) * 0.55;
        wantPitch = -0.18 + Math.sin(this.sweep * 1.7) * 0.08;
        fire = ch.ink > 8 && (this.game.paint.ownerAt(ch.pos.x + Math.sin(wantYaw) * 5, ch.pos.z + Math.cos(wantYaw) * 5) !== ch.team || Math.random() < 0.3);
      }
      if (dive) wantYaw = moveYaw;
      // smash a nearby breakable now and then
      const br = this.breakTarget;
      if (br && br.alive && ch.ink > 10) {
        const m0 = ch.muzzleWorld(_c);
        const dx = br.x - m0.x, dz = br.z - m0.z, dy = br.base + 0.75 - m0.y;
        wantYaw = Math.atan2(dx, dz);
        wantPitch = Math.atan2(dy, Math.hypot(dx, dz));
        dive = false;
        fire = Math.abs(angDiff(this.aimYaw, wantYaw)) < 0.25;
      }
      if (ch.special >= TUNE.specialMax && Math.random() < 0.004) I.special = true;
      const m = ch.muzzleWorld(_c);
      I.aimPoint.set(m.x + Math.sin(this.aimYaw) * Math.cos(this.aimPitch) * 30, m.y + Math.sin(this.aimPitch) * 30, m.z + Math.cos(this.aimYaw) * Math.cos(this.aimPitch) * 30);
    }

    // turn toward desired aim with a skill-limited rate + jitter
    const rate = (4 + this.skill * 7) * dt;
    this.aimYaw += THREE.MathUtils.clamp(angDiff(this.aimYaw, wantYaw), -rate, rate) + (Math.random() - 0.5) * 0.04 * (1.2 - this.skill);
    this.aimPitch += THREE.MathUtils.clamp(wantPitch - this.aimPitch, -rate, rate);
    this.aimPitch = THREE.MathUtils.clamp(this.aimPitch, -0.9, 0.8);

    const L = Math.hypot(mx, mz);
    if (L > 1) { mx /= L; mz /= L; }
    I.mx = mx; I.mz = mz;
    I.yaw = this.aimYaw; I.pitch = this.aimPitch;
    I.fire = fire && !dive;
    I.dive = dive;
    return I;
  }

  findOwnPaint() {
    const G = this.game, ch = this.ch, P = G.paint;
    let best = null, bd = 1e9;
    for (let n = 0; n < 60; n++) {
      const a = Math.random() * Math.PI * 2, r = 2 + Math.random() * 16;
      const x = ch.pos.x + Math.cos(a) * r, z = ch.pos.z + Math.sin(a) * r;
      if (P.ownerAt(x, z) !== ch.team) continue;
      const k = G.nav.idx(x, z);
      if (k < 0 || !G.nav.ok[k]) continue;
      if (r < bd) { bd = r; best = { x, z }; }
    }
    return best;
  }
}

export function angDiff(a, b) {
  let d = b - a;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return d;
}
