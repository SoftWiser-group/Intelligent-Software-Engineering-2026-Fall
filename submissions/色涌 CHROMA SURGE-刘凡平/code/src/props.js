import * as THREE from 'three';
import { makePaintable } from './materials.js';
import { TUNE } from './character.js';

export const ITEMS = {
  speed: { model: 'ItemSpeed', name: '疾行', desc: '移速 +32%', icon: '⚡', color: '#ffd21f', dur: 8, w: 1 },
  shield: { model: 'ItemShield', name: '护盾', desc: '抵挡 100 伤害', icon: '🛡', color: '#3ff0ff', dur: 12, w: 1 },
  rapid: { model: 'ItemRapid', name: '连射', desc: '射速 ×2 · 耗墨减半', icon: '🔥', color: '#ff5a3c', dur: 8, w: 1 },
  infink: { model: 'ItemInk', name: '无限墨', desc: '墨量无限', icon: '💧', color: '#b86bff', dur: 7, w: 1 },
  special: { model: 'ItemSpecial', name: '充能', desc: '大招 +50%', icon: '★', color: '#ffe14f', dur: 0, w: 0.7 },
};
const ITEM_KEYS = Object.keys(ITEMS);
const BREAK_HP = 300;
const BREAK_RESPAWN = 25;

const _v = new THREE.Vector3();
const _v2 = new THREE.Vector3();

function pickItem() {
  const tot = ITEM_KEYS.reduce((s, k) => s + ITEMS[k].w, 0);
  let r = Math.random() * tot;
  for (const k of ITEM_KEYS) { r -= ITEMS[k].w; if (r <= 0) return k; }
  return ITEM_KEYS[0];
}

function beamMaterial(color) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { uColor: { value: new THREE.Color(color) }, uT: { value: 0 }, uA: { value: 1 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: `varying vec2 vUv; uniform vec3 uColor; uniform float uT; uniform float uA;
      void main(){
        float a = pow(1.0 - vUv.y, 1.6) * (0.55 + 0.45 * sin(vUv.y * 20.0 - uT * 6.0) * 0.5 + 0.25);
        gl_FragColor = vec4(uColor * a * uA, a * uA);
      }`,
  });
}

export class Props {
  constructor(game) {
    this.game = game;
    const A = game.assets, ar = game.arena, data = ar.data, scene = game.scene;
    this.debris = [];

    // crate tops take paint like the rest of the arena
    A.gear.traverse((o) => {
      if (!o.isMesh) return;
      const m = o.material;
      if ((m.name === 'M_BreakCore' || m.name === 'M_BreakLid') && !m.userData.paintable) { makePaintable(m, 'none'); m.userData.paintable = true; }
    });
    const shadowy = (g) => g.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });

    // ---------------- breakables
    this.breakables = (data.breakables || []).map((b, i) => {
      const base = ar.staticHeight(b.x, b.z);
      const shape = { type: 'box', x: b.x, z: b.z, w: b.w, d: b.d, h: base + b.h, active: true };
      ar.dyn.push(shape);
      const g = new THREE.Group();
      g.position.set(b.x, base, b.z);
      g.rotation.y = (i % 2) * Math.PI / 2;
      const intact = A.makeGear('Breakable'), cracked = A.makeGear('BreakableCracked');
      cracked.visible = false;
      g.add(intact, cracked);
      shadowy(g);
      scene.add(g);
      const o = { ...b, base, shape, group: g, intact, cracked, hp: BREAK_HP, alive: true, respawn: 0, shake: 0, grow: 1 };
      this.refreshTerrain(o);
      return o;
    });

    // ---------------- jump pads
    this.pads = (data.jumppads || []).map((p) => {
      const base = ar.staticHeight(p.x, p.z), th = ar.staticHeight(p.tx, p.tz);
      const g = new THREE.Group();
      g.position.set(p.x, base, p.z);
      g.rotation.y = Math.atan2(p.tx - p.x, p.tz - p.z) + Math.PI;   // chevrons point toward the landing spot
      const top = A.makeGear('JumpPadTop');
      g.add(A.makeGear('JumpPad'), top);
      g.traverse((o) => { if (o.isMesh) { o.receiveShadow = true; o.castShadow = false; } });
      scene.add(g);
      game.nav.addLink(p.x, p.z, p.tx, p.tz);
      // faint guide arc so players can read where the pad sends them
      const pts = [];
      const T = this.flightTime(base, th);
      for (let i = 0; i <= 24; i++) {
        const t = (i / 24) * T.T;
        const y = base + T.vy * t - 0.5 * TUNE.gravity * t * t;
        pts.push(new THREE.Vector3(p.x + (p.tx - p.x) * (t / T.T), y + 0.3, p.z + (p.tz - p.z) * (t / T.T)));
      }
      const arc = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineDashedMaterial({ color: 0xffe14f, dashSize: 0.35, gapSize: 0.35, transparent: true, opacity: 0.55 }));
      arc.computeLineDistances();
      scene.add(arc);
      return { ...p, base, th, group: g, top, pulse: 0, arc };
    });

    // ---------------- pickups
    this.pickups = (data.pickups || []).map((p) => {
      const base = ar.staticHeight(p.x, p.z);
      const g = new THREE.Group();
      g.position.set(p.x, base, p.z);
      const ped = A.makeGear('Pedestal');
      ped.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
      g.add(ped);
      const holder = new THREE.Group();
      holder.position.y = 1.05;
      g.add(holder);
      holder.add(A.makeGear('ItemOrb'));
      const icons = {};
      for (const [k, v] of Object.entries(ITEMS)) {
        const m = A.makeGear(v.model);
        m.scale.setScalar(1.25);
        m.visible = false;
        holder.add(m);
        icons[k] = m;
      }
      const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.55, 7, 24, 1, true).translate(0, 3.5, 0), beamMaterial('#ffffff'));
      beam.position.y = 0.3;
      g.add(beam);
      scene.add(g);
      return { x: p.x, z: p.z, base, group: g, holder, icons, beam, item: null, timer: 0, spin: Math.random() * 6, pop: 0 };
    });
  }

  flightTime(h0, h1) {
    const g = TUNE.gravity;
    const apex = Math.max(h0, h1) + 2.4;
    const vy = Math.sqrt(2 * g * (apex - h0));
    const T = vy / g + Math.sqrt(2 * (apex - h1) / g);
    return { vy, T };
  }

  refreshTerrain(b) {
    const G = this.game;
    const x0 = b.x - b.w / 2, x1 = b.x + b.w / 2, z0 = b.z - b.d / 2, z1 = b.z + b.d / 2;
    G.arena.refresh(x0 - 0.5, z0 - 0.5, x1 + 0.5, z1 + 0.5);
    G.paint.refreshRegion(x0 - 0.05, z0 - 0.05, x1 + 0.05, z1 + 0.05);
    G.nav.refresh(x0, z0, x1, z1);
  }

  reset() {
    for (const b of this.breakables) {
      const was = b.alive;
      b.alive = true; b.hp = BREAK_HP; b.shake = 0; b.grow = 1; b.respawn = 0;
      b.shape.active = true;
      b.group.visible = true; b.intact.visible = true; b.cracked.visible = false;
      b.group.scale.setScalar(1);
      if (!was) this.refreshTerrain(b);
    }
    for (const d of this.debris) this.game.scene.remove(d.mesh);
    this.debris = [];
    for (const p of this.pickups) this.setItem(p, null, 4 + Math.random() * 5);
  }

  // ------------------------------------------------------------ breakables
  breakableAt(x, z, y, margin = 0.15) {
    for (const b of this.breakables) {
      if (!b.alive) continue;
      if (Math.abs(x - b.x) <= b.w / 2 + margin && Math.abs(z - b.z) <= b.d / 2 + margin && y <= b.shape.h + 0.25) return b;
    }
    return null;
  }

  hitAt(p, dmg, owner) {
    const b = this.breakableAt(p.x, p.z, p.y);
    if (!b) return false;
    this.damage(b, dmg, owner);
    return true;
  }

  damageRadius(p, R, dmg, owner) {
    for (const b of this.breakables) {
      if (!b.alive) continue;
      const d = Math.hypot(p.x - b.x, p.z - b.z);
      if (d < R + 0.9) this.damage(b, dmg * (d < R * 0.5 ? 1 : 0.7), owner);
    }
  }

  nearestBreakable(pos, R) {
    let best = null, bd = R;
    for (const b of this.breakables) {
      if (!b.alive) continue;
      const d = Math.hypot(pos.x - b.x, pos.z - b.z);
      if (d < bd) { bd = d; best = b; }
    }
    return best;
  }

  damage(b, dmg, owner) {
    if (!b.alive) return;
    const G = this.game;
    const before = b.hp;
    b.hp -= dmg;
    b.shake = 1;
    if (before > BREAK_HP / 2 && b.hp <= BREAK_HP / 2 && b.hp > 0) {
      b.intact.visible = false; b.cracked.visible = true;
      G.sfx('crack', _v.set(b.x, b.base + 0.7, b.z), 0.9);
      this.spawnDebris(b, 3, 3);
    }
    if (owner?.isPlayer) G.hud.hitmarker(false);
    if (b.hp <= 0) this.destroy(b, owner);
  }

  destroy(b, owner) {
    const G = this.game;
    b.alive = false;
    b.shape.active = false;
    b.group.visible = false;
    b.respawn = BREAK_RESPAWN;
    this.refreshTerrain(b);
    const c = new THREE.Vector3(b.x, b.base + 0.7, b.z);
    this.spawnDebris(b, 14, 7);
    if (owner) {
      G.paintAt(b.x, b.z, 2.2, owner.team, owner, b.base);
      G.fx.burst(owner.team, c, 40, 8, 0.1, 1.4);
      owner.stats.breaks++;
      owner.addSpecial(30);
    }
    G.rings.spawn(_v2.set(b.x, b.base + 0.15, b.z), 0xffffff, 2.6, 0.35);
    G.sfx('crash', c, 1.1);
    const dc = c.distanceTo(G.camera.position);
    G.shake = Math.max(G.shake, Math.max(0, 1 - dc / 18) * 0.45);
    if (owner?.isPlayer) G.hud.toast('💥 拆除障碍！', '#ffd23f');
  }

  spawnDebris(b, n, speed) {
    const A = this.game.assets;
    const kinds = ['DebrisPlank', 'DebrisPanel', 'DebrisPost'];
    for (let i = 0; i < n; i++) {
      const mesh = A.makeGear(kinds[i % 3]);
      mesh.traverse((o) => { if (o.isMesh) o.castShadow = true; });
      mesh.position.set(b.x + (Math.random() - 0.5) * b.w * 0.8, b.base + 0.3 + Math.random() * 1.1, b.z + (Math.random() - 0.5) * b.d * 0.8);
      mesh.rotation.set(Math.random() * 6, Math.random() * 6, Math.random() * 6);
      this.game.scene.add(mesh);
      const dir = _v.set(mesh.position.x - b.x, 0, mesh.position.z - b.z).normalize();
      this.debris.push({
        mesh, life: 2.6 + Math.random(), t: 0,
        v: new THREE.Vector3(dir.x * speed * (0.4 + Math.random()), speed * (0.5 + Math.random() * 0.7), dir.z * speed * (0.4 + Math.random())),
        w: new THREE.Vector3((Math.random() - 0.5) * 14, (Math.random() - 0.5) * 14, (Math.random() - 0.5) * 14),
      });
    }
  }

  // ------------------------------------------------------------ pickups
  setItem(p, key, timer = 0) {
    p.item = key;
    p.timer = timer;
    for (const k in p.icons) p.icons[k].visible = k === key;
    p.holder.visible = !!key;
    p.beam.visible = !!key;
    if (key) {
      p.beam.material.uniforms.uColor.value.set(ITEMS[key].color);
      p.pop = 1;
    }
  }

  applyItem(ch, key) {
    const G = this.game, it = ITEMS[key];
    if (key === 'speed') ch.buffs.speed = it.dur;
    else if (key === 'rapid') ch.buffs.rapid = it.dur;
    else if (key === 'infink') { ch.buffs.infink = it.dur; ch.ink = 100; }
    else if (key === 'shield') { ch.buffs.shield = it.dur; ch.shieldHP = 100; }
    else if (key === 'special') {
      const before = ch.special;
      ch.special = Math.min(TUNE.specialMax, ch.special + TUNE.specialMax * 0.5);
      if (ch.isPlayer && before < TUNE.specialMax && ch.special >= TUNE.specialMax) G.sfx('ready', null, 1);
    }
    ch.stats.pickups++;
    G.sfx('pickup', ch.pos, 1);
    G.rings.spawn(_v.copy(ch.pos).setY(ch.pos.y + 0.6), it.color, 1.6, 0.4);
    if (ch.isPlayer) G.hud.toast(`${it.icon} ${it.name}！${it.desc}`, it.color);
  }

  // ------------------------------------------------------------ per frame
  update(dt) {
    const G = this.game, t = G.clock;
    const active = G.state === 'playing';

    for (const b of this.breakables) {
      if (b.alive) {
        if (b.shake > 0) {
          b.shake = Math.max(0, b.shake - dt * 6);
          const s = Math.sin(t * 70) * 0.05 * b.shake;
          b.intact.position.x = b.cracked.position.x = s;
          b.intact.rotation.z = b.cracked.rotation.z = s * 0.4;
        }
        if (b.grow < 1) {
          b.grow = Math.min(1, b.grow + dt * 2.2);
          const k = b.grow, e = 1 + Math.sin(k * Math.PI * 2.5) * (1 - k) * 0.35;
          b.group.scale.set(e, k * e, e);
        }
      } else if (active) {
        b.respawn -= dt;
        if (b.respawn <= 0) {
          // don't pop back on top of anyone
          const blocked = G.chars.some((c) => !c.dead && Math.abs(c.pos.x - b.x) < b.w / 2 + 0.6 && Math.abs(c.pos.z - b.z) < b.d / 2 + 0.6);
          if (!blocked) {
            b.alive = true; b.hp = BREAK_HP; b.shape.active = true;
            b.group.visible = true; b.intact.visible = true; b.cracked.visible = false;
            b.grow = 0.01; b.group.scale.set(1, 0.01, 1);
            this.refreshTerrain(b);
            G.sfx('surface', _v.set(b.x, b.base, b.z), 0.8);
          } else b.respawn = 1;
        }
      }
    }

    for (let i = this.debris.length - 1; i >= 0; i--) {
      const d = this.debris[i];
      d.t += dt;
      d.v.y -= 22 * dt;
      d.mesh.position.addScaledVector(d.v, dt);
      d.mesh.rotation.x += d.w.x * dt; d.mesh.rotation.y += d.w.y * dt; d.mesh.rotation.z += d.w.z * dt;
      const g = G.arena.heightAt(d.mesh.position.x, d.mesh.position.z) + 0.05;
      if (d.mesh.position.y < g) {
        d.mesh.position.y = g;
        d.v.y *= -0.3; d.v.x *= 0.6; d.v.z *= 0.6; d.w.multiplyScalar(0.6);
      }
      if (d.t > d.life - 0.5) d.mesh.scale.setScalar(Math.max(0.01, (d.life - d.t) / 0.5));
      // never let a flying chunk fill the screen
      d.mesh.visible = d.mesh.position.distanceToSquared(G.camera.position) > 1.6 * 1.6;
      if (d.t > d.life) { G.scene.remove(d.mesh); this.debris.splice(i, 1); }
    }

    for (const p of this.pads) {
      p.pulse = Math.max(0, p.pulse - dt * 4);
      p.top.position.y = -0.14 * Math.sin(Math.min(1, p.pulse) * Math.PI);
      p.arc.material.opacity = 0.35 + Math.sin(t * 4) * 0.15;
      for (const c of G.chars) {
        if (c.dead || c.launched || !c.onGround || (c.padCd || 0) > t) continue;
        if (Math.hypot(c.pos.x - p.x, c.pos.z - p.z) > 1.0 || Math.abs(c.pos.y - p.base) > 0.4) continue;
        const F = this.flightTime(c.pos.y, p.th);
        c.vel.set((p.tx - c.pos.x) / F.T, F.vy, (p.tz - c.pos.z) / F.T);
        c.launched = true; c.onGround = false; c.padCd = t + 0.6;
        c.anim.squashV += 10;
        p.pulse = 1;
        G.sfx('boing', c.pos, 1);
        G.rings.spawn(_v.set(p.x, p.base + 0.35, p.z), 0xffe14f, 1.8, 0.35);
      }
    }

    for (const p of this.pickups) {
      p.spin += dt;
      p.beam.material.uniforms.uT.value = t;
      if (!p.item) {
        if (active) { p.timer -= dt; if (p.timer <= 0) this.setItem(p, pickItem()); }
        continue;
      }
      p.pop = Math.max(0, p.pop - dt * 2.5);
      const s = 1 + Math.sin(p.pop * Math.PI) * 0.4;
      p.holder.scale.setScalar(s);
      p.holder.position.y = 1.05 + Math.sin(p.spin * 2) * 0.1;
      p.holder.rotation.y = p.spin * 1.6;
      if (!active) continue;
      for (const c of G.chars) {
        if (c.dead) continue;
        if (Math.hypot(c.pos.x - p.x, c.pos.z - p.z) > 1.05 || Math.abs(c.pos.y - p.base) > 1.6) continue;
        this.applyItem(c, p.item);
        this.setItem(p, null, 16 + Math.random() * 6);
        break;
      }
    }
  }
}
