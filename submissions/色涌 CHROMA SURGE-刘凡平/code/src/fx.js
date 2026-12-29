import * as THREE from 'three';

const _m = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _s = new THREE.Vector3();
const _p = new THREE.Vector3();
const _up = new THREE.Vector3(0, 1, 0);
const _d = new THREE.Vector3();

// Pooled instanced particles (paint droplets) per team
export class Droplets {
  constructor(scene, colors, max = 1800) {
    this.max = max;
    this.items = [];
    this.meshes = colors.map((c) => {
      const mat = new THREE.MeshStandardMaterial({ color: c, roughness: 0.12, emissive: c, emissiveIntensity: 0.25 });
      const m = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), mat, max);
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      m.count = 0;
      m.frustumCulled = false;
      m.castShadow = false;
      scene.add(m);
      return m;
    });
    this.lists = [[], []];
  }

  setColors(colors) {
    this.meshes.forEach((m, i) => { m.material.color.copy(colors[i]); m.material.emissive.copy(colors[i]); });
  }

  spawn(team, pos, vel, size, life = 0.6) {
    const L = this.lists[team];
    if (L.length >= this.max) L.shift();
    L.push({ p: pos.clone(), v: vel.clone(), s: size, life, t: 0 });
  }

  burst(team, pos, n, speed, size, up = 0.5, dir = null) {
    for (let i = 0; i < n; i++) {
      const v = new THREE.Vector3(Math.random() - 0.5, Math.random() * up + 0.1, Math.random() - 0.5).normalize().multiplyScalar(speed * (0.4 + Math.random() * 0.8));
      if (dir) v.addScaledVector(dir, speed * 0.6);
      this.spawn(team, pos, v, size * (0.5 + Math.random() * 0.8), 0.4 + Math.random() * 0.5);
    }
  }

  update(dt, arena) {
    for (let team = 0; team < 2; team++) {
      const L = this.lists[team];
      const mesh = this.meshes[team];
      let n = 0;
      for (let i = L.length - 1; i >= 0; i--) {
        const d = L[i];
        d.t += dt;
        d.v.y -= 20 * dt;
        d.p.addScaledVector(d.v, dt);
        const g = arena.heightAt(d.p.x, d.p.z);
        if (d.p.y < g) { d.p.y = g + 0.02; d.v.multiplyScalar(0.2); d.v.y = 0; d.flat = true; }
        if (d.t > d.life) { L.splice(i, 1); continue; }
      }
      for (const d of L) {
        const k = 1 - d.t / d.life;
        const sz = d.s * Math.min(1, k * 2.5);
        if (d.flat) _s.set(sz * 1.6, sz * 0.35, sz * 1.6), _q.identity();
        else {
          const sp = d.v.length();
          const st = 1 + Math.min(sp * 0.06, 1.5);
          _d.copy(d.v).normalize();
          _q.setFromUnitVectors(_up, _d);
          _s.set(sz, sz * st, sz);
        }
        _m.compose(d.p, _q, _s);
        mesh.setMatrixAt(n++, _m);
      }
      mesh.count = n;
      mesh.instanceMatrix.needsUpdate = true;
    }
  }
}

// Expanding shockwave rings (special / bombs)
export class Rings {
  constructor(scene) {
    this.scene = scene;
    this.list = [];
    this.geo = new THREE.TorusGeometry(1, 0.08, 8, 64);
    this.geo.rotateX(Math.PI / 2);
  }
  spawn(pos, color, maxR = 6, life = 0.5) {
    const m = new THREE.Mesh(this.geo, new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 1, depthWrite: false }));
    m.position.copy(pos);
    this.scene.add(m);
    this.list.push({ m, t: 0, life, maxR });
  }
  update(dt) {
    for (let i = this.list.length - 1; i >= 0; i--) {
      const r = this.list[i];
      r.t += dt;
      const k = r.t / r.life;
      const s = 0.3 + r.maxR * (1 - Math.pow(1 - k, 3));
      r.m.scale.set(s, 1 + k * 3, s);
      r.m.material.opacity = 1 - k;
      if (k >= 1) { this.scene.remove(r.m); r.m.material.dispose(); this.list.splice(i, 1); }
    }
  }
}

// Paint bullets: instanced glossy blobs, physics + hit detection handled by Game
export class Bullets {
  constructor(scene, colors, max = 600) {
    this.list = [];
    this.meshes = colors.map((c) => {
      const mat = new THREE.MeshStandardMaterial({ color: c, roughness: 0.08, emissive: c, emissiveIntensity: 0.45 });
      const m = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 12, 10), mat, max);
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      m.count = 0;
      m.frustumCulled = false;
      scene.add(m);
      return m;
    });
  }
  setColors(colors) {
    this.meshes.forEach((m, i) => { m.material.color.copy(colors[i]); m.material.emissive.copy(colors[i]); });
  }
  add(b) { this.list.push(b); }
  render() {
    const n = [0, 0];
    for (const b of this.list) {
      const mesh = this.meshes[b.team];
      const sp = b.v.length();
      _d.copy(b.v).divideScalar(sp || 1);
      _q.setFromUnitVectors(_up, _d);
      const sz = b.size;
      _s.set(sz, sz * (1 + Math.min(sp * 0.05, 2.2)), sz);
      _m.compose(b.p, _q, _s);
      mesh.setMatrixAt(n[b.team]++, _m);
    }
    this.meshes.forEach((m, i) => { m.count = n[i]; m.instanceMatrix.needsUpdate = true; });
  }
}
