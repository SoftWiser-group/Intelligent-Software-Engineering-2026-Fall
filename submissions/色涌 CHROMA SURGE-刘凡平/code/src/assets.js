import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { makePaintable, makeHazard, makeCharacterMat } from './materials.js';

const TEAM_MAT_NAMES = ['M_Team', 'M_TeamInk', 'M_TeamAccent', 'M_PadGlow'];

export class Assets {
  async load(onProgress) {
    const manager = new THREE.LoadingManager();
    manager.onProgress = (url, loaded, total) => onProgress?.(loaded / total);
    const loader = new GLTFLoader(manager);
    const base = import.meta.env.BASE_URL;
    const [gloop, gear, arena, data] = await Promise.all([
      loader.loadAsync(base + 'models/gloop.glb'),
      loader.loadAsync(base + 'models/gear.glb'),
      loader.loadAsync(base + 'models/arena.glb'),
      fetch(base + 'data/arena.json').then((r) => r.json()),
    ]);
    this.gloop = gloop.scene;
    this.gear = gear.scene;
    this.arenaScene = arena.scene;
    this.arenaData = data;
    this.fixMaterials(this.gloop);
    this.fixMaterials(this.gear);
  }

  fixMaterials(root) {
    root.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true;
      o.receiveShadow = true;
      const m = o.material;
      if (m.name.includes('Glass')) {
        m.transparent = true;
        m.opacity = 0.32;
        m.depthWrite = false;
        m.roughness = 0.05;
        m.metalness = 0;
        o.castShadow = false;
      }
      if (m.name === 'M_Shine') m.emissiveIntensity = 2;
    });
  }

  setTeamColors(colors) {
    // colors: [THREE.Color, THREE.Color]
    this.teamColors = colors;
    this.teamMats = colors.map((col) => {
      const map = {};
      const seen = {};
      const collect = (root) => root.traverse((o) => { if (o.isMesh && TEAM_MAT_NAMES.includes(o.material.name)) seen[o.material.name] = o.material; });
      collect(this.gloop); collect(this.gear);
      for (const [name, src] of Object.entries(seen)) {
        const m = src.clone();
        m.color.copy(col);
        if (name === 'M_TeamInk') { m.emissive.copy(col); m.emissiveIntensity = 0.5; m.roughness = 0.08; m.transparent = false; }
        if (name === 'M_PadGlow') { m.emissive.copy(col); m.emissiveIntensity = 1.8; }
        if (name === 'M_Team') { m.roughness = 0.22; if ('clearcoat' in m) { m.clearcoat = 1; m.clearcoatRoughness = 0.08; } }
        map[name] = m;
      }
      return map;
    });
  }

  applyTeam(root, team, bodyOverride) {
    const map = this.teamMats[team];
    root.traverse((o) => {
      if (!o.isMesh) return;
      const n = o.material.name;
      if (n === 'M_Team' && bodyOverride) o.material = bodyOverride;
      else if (map[n]) o.material = map[n];
    });
  }

  makeGloop(team) {
    const g = this.gloop.clone(true);
    const bodyMat = this.teamMats[team]['M_Team'].clone();
    const uniforms = { uFlash: { value: 0 }, uRimColor: { value: this.teamColors[team].clone().lerp(new THREE.Color(1, 1, 1), 0.35) } };
    makeCharacterMat(bodyMat, uniforms);
    this.applyTeam(g, team, bodyMat);
    const parts = {};
    for (const n of ['Body', 'Eyes', 'EarL', 'EarR', 'HandL', 'HandR', 'FootL', 'FootR', 'Tank', 'TankInk']) {
      parts[n] = g.getObjectByName(n);
      if (parts[n]) parts[n].userData.rest = parts[n].position.clone();
    }
    return { group: g, parts, uniforms };
  }

  makeGear(name, team) {
    const src = this.gear.getObjectByName(name);
    const g = src.clone(true);
    g.position.set(0, 0, 0);
    if (team !== undefined) this.applyTeam(g, team);
    return g;
  }

  // Build the static arena: merge by material, upgrade materials with paint / pattern shaders
  buildArena(scene) {
    const groups = new Map();
    this.arenaScene.updateMatrixWorld(true);
    this.arenaScene.traverse((o) => {
      if (!o.isMesh) return;
      const m = o.material;
      const g = o.geometry.clone();
      g.applyMatrix4(o.matrixWorld);
      for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k);
      if (!g.index) {
        const idx = []; for (let i = 0; i < g.attributes.position.count; i++) idx.push(i);
        g.setIndex(idx);
      }
      if (!groups.has(m.name)) groups.set(m.name, { mat: m, geos: [] });
      groups.get(m.name).geos.push(g);
    });
    const out = new THREE.Group();
    const farNames = ['M_Building', 'M_Building2', 'M_Window', 'M_Water', 'M_Plaza'];
    for (const [name, { mat, geos }] of groups) {
      const geo = mergeGeometries(geos, false);
      let m = mat;
      if (name === 'M_Ground') makePaintable(m, 'tiles');
      else if (name === 'M_Platform' || name === 'M_Block' || name === 'M_Pillar') makePaintable(m, 'panels');
      else if (name === 'M_Ramp') makePaintable(m, 'ramp');
      else if (name.startsWith('M_Crate')) makePaintable(m, 'none');
      else if (name === 'M_Hazard') makeHazard(m);
      if (name.includes('Glass')) { m.transparent = true; m.opacity = 0.22; m.depthWrite = false; m.roughness = 0.02; m.metalness = 0.1; }
      if (name === 'M_Window') m.emissiveIntensity = 3.6;
      if (name.startsWith('M_Neon')) m.emissiveIntensity = 7;
      if (name === 'M_SignText') m.emissiveIntensity = 2.6;
      if (name === 'M_Water') { m.roughness = 0.12; m.metalness = 0.3; m.color.set('#2a8fc4'); }
      const mesh = new THREE.Mesh(geo, m);
      const far = farNames.includes(name);
      mesh.castShadow = !far && !name.includes('Glass') && name !== 'M_Ground';
      mesh.receiveShadow = name !== 'M_Water';
      mesh.name = name;
      out.add(mesh);
    }
    scene.add(out);
    return out;
  }
}
