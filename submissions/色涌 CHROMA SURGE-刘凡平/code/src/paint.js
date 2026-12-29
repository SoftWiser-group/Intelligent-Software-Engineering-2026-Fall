import * as THREE from 'three';

const MAX_SPLATS = 4096;
const VARIANTS = 4;

function makeSplatAtlas() {
  const S = 256;
  const c = document.createElement('canvas');
  c.width = S * VARIANTS; c.height = S;
  const g = c.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height);
  let seed = 1337;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let v = 0; v < VARIANTS; v++) {
    const tmp = document.createElement('canvas');
    tmp.width = S; tmp.height = S;
    const t = tmp.getContext('2d');
    t.fillStyle = '#fff';
    const cx = S / 2, cy = S / 2;
    const blob = (x, y, r) => { t.beginPath(); t.arc(x, y, r, 0, Math.PI * 2); t.fill(); };
    blob(cx, cy, 52 + rnd() * 6);
    const lobes = 7 + Math.floor(rnd() * 5);
    for (let i = 0; i < lobes; i++) {
      const a = (i / lobes) * Math.PI * 2 + rnd() * 0.5;
      const d = 34 + rnd() * 22;
      blob(cx + Math.cos(a) * d, cy + Math.sin(a) * d, 18 + rnd() * 16);
    }
    // radial streaks + droplets
    const drops = 6 + Math.floor(rnd() * 6);
    for (let i = 0; i < drops; i++) {
      const a = rnd() * Math.PI * 2;
      const d0 = 50 + rnd() * 10, d1 = 74 + rnd() * 34;
      t.lineCap = 'round';
      t.strokeStyle = '#fff';
      t.lineWidth = 6 + rnd() * 8;
      t.beginPath();
      t.moveTo(cx + Math.cos(a) * d0, cy + Math.sin(a) * d0);
      t.lineTo(cx + Math.cos(a) * d1, cy + Math.sin(a) * d1);
      t.stroke();
      blob(cx + Math.cos(a) * d1, cy + Math.sin(a) * d1, 6 + rnd() * 6);
      if (rnd() < 0.6) blob(cx + Math.cos(a + 0.1) * (d1 + 14), cy + Math.sin(a + 0.1) * (d1 + 14), 3 + rnd() * 4);
    }
    g.save();
    g.filter = 'blur(5px)';
    g.drawImage(tmp, v * S, 0);
    g.restore();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.NoColorSpace;
  tex.minFilter = THREE.LinearFilter;
  tex.generateMipmaps = false;
  return tex;
}

export class Paint {
  constructor(renderer, arena) {
    this.renderer = renderer;
    this.arena = arena;
    const ppm = 16;
    this.W = Math.round(arena.sizeX * ppm);
    this.H = Math.round(arena.sizeZ * ppm);
    this.rt = new THREE.WebGLRenderTarget(this.W, this.H, {
      depthBuffer: false, stencilBuffer: false, generateMipmaps: true,
      minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter,
    });
    this.rt.texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    this.domain = new THREE.Vector4(arena.minX, arena.minZ, arena.sizeX, arena.sizeZ);

    // height texture
    const hm = new THREE.DataTexture(arena.grid, arena.nx, arena.nz, THREE.RedFormat, THREE.FloatType);
    hm.minFilter = hm.magFilter = THREE.NearestFilter;
    hm.needsUpdate = true;
    this.heightTex = hm;

    // instanced splat quads
    const plane = new THREE.PlaneGeometry(2, 2);
    const geo = new THREE.InstancedBufferGeometry();
    geo.index = plane.index;
    geo.setAttribute('position', plane.getAttribute('position'));
    geo.setAttribute('uv', plane.getAttribute('uv'));
    this.aSplat = new THREE.InstancedBufferAttribute(new Float32Array(MAX_SPLATS * 4), 4);
    this.aInfo = new THREE.InstancedBufferAttribute(new Float32Array(MAX_SPLATS * 4), 4);
    this.aSplat.setUsage(THREE.DynamicDrawUsage);
    this.aInfo.setUsage(THREE.DynamicDrawUsage);
    geo.setAttribute('aSplat', this.aSplat);
    geo.setAttribute('aInfo', this.aInfo);
    geo.instanceCount = 0;
    this.geo = geo;

    const mat = new THREE.ShaderMaterial({
      uniforms: { uMask: { value: makeSplatAtlas() }, uHeight: { value: hm }, uDomain: { value: this.domain } },
      vertexShader: /* glsl */`
        attribute vec4 aSplat; attribute vec4 aInfo;
        varying vec2 vUv; varying vec2 vWorld; varying vec4 vInfo;
        void main(){
          float c = cos(aSplat.w), s = sin(aSplat.w);
          vec2 p = position.xy;
          vec2 w = aSplat.xy + vec2(c*p.x - s*p.y, s*p.x + c*p.y) * aSplat.z;
          vWorld = w; vUv = uv; vInfo = aInfo;
          gl_Position = projectionMatrix * viewMatrix * vec4(w, 0.0, 1.0);
        }`,
      fragmentShader: /* glsl */`
        uniform sampler2D uMask; uniform sampler2D uHeight; uniform vec4 uDomain;
        varying vec2 vUv; varying vec2 vWorld; varying vec4 vInfo;
        void main(){
          float a = texture2D(uMask, vec2((vUv.x + vInfo.z) / ${VARIANTS.toFixed(1)}, vUv.y)).r * vInfo.w;
          float h = texture2D(uHeight, (vWorld - uDomain.xy) / uDomain.zw).r;
          if (abs(h - vInfo.y) > 0.9 || a < 0.003) discard;
          gl_FragColor = vec4(vInfo.x < 0.5 ? 1.0 : 0.0, vInfo.x < 0.5 ? 0.0 : 1.0, 0.0, a);
        }`,
      transparent: true, depthTest: false, depthWrite: false,
      blending: THREE.CustomBlending,
      blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
    });
    this.mesh = new THREE.Mesh(geo, mat);
    this.mesh.frustumCulled = false;
    this.scene = new THREE.Scene();
    this.scene.add(this.mesh);
    this.cam = new THREE.OrthographicCamera(arena.minX, arena.maxX, arena.maxZ, arena.minZ, -10, 10);
    this.cam.position.set(0, 0, 5);
    this.cam.lookAt(0, 0, 0);
    // ortho camera looking down -Z with screen-x = world x, screen-y = world z
    this.cam.position.set(0, 0, 1);
    this.cam.rotation.set(0, 0, 0);
    this.cam.updateMatrixWorld();
    this.pending = 0;

    // CPU ownership grid (0.5m)
    this.cell = 0.5;
    this.gw = Math.round(arena.sizeX / this.cell);
    this.gh = Math.round(arena.sizeZ / this.cell);
    this.owner = new Int8Array(this.gw * this.gh).fill(-1);
    this.cellH = new Float32Array(this.gw * this.gh);
    this.valid = new Uint8Array(this.gw * this.gh);
    this.total = 0;
    for (let j = 0; j < this.gh; j++) for (let i = 0; i < this.gw; i++) {
      const x = arena.minX + (i + 0.5) * this.cell, z = arena.minZ + (j + 0.5) * this.cell;
      const h = arena.heightExact(x, z);
      const k = j * this.gw + i;
      this.cellH[k] = h;
      if (h < 20) { this.valid[k] = 1; this.total++; }
    }
    this.counts = [0, 0];

    // eraser quad (for terrain that changes height, e.g. breakables)
    this.eraseMesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({
      color: 0x000000, blending: THREE.NoBlending, depthTest: false, depthWrite: false, transparent: false,
    }));
    this.eraseMesh.frustumCulled = false;
    this.eraseScene = new THREE.Scene();
    this.eraseScene.add(this.eraseMesh);
    this.clear();
  }

  // terrain inside the rect changed height: wipe paint there and refresh the ownership grid
  refreshRegion(x0, z0, x1, z1) {
    this.flush();
    const m = this.eraseMesh;
    m.position.set((x0 + x1) / 2, (z0 + z1) / 2, 0);
    m.scale.set(x1 - x0, z1 - z0, 1);
    const r = this.renderer, prev = r.getRenderTarget(), ac = r.autoClear;
    r.autoClear = false;
    r.setRenderTarget(this.rt);
    r.render(this.eraseScene, this.cam);
    r.setRenderTarget(prev);
    r.autoClear = ac;
    const a = this.arena, c = this.cell;
    const i0 = Math.max(0, Math.floor((x0 - a.minX) / c)), i1 = Math.min(this.gw - 1, Math.floor((x1 - a.minX) / c));
    const j0 = Math.max(0, Math.floor((z0 - a.minZ) / c)), j1 = Math.min(this.gh - 1, Math.floor((z1 - a.minZ) / c));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const k = j * this.gw + i;
      const o = this.owner[k];
      if (o >= 0) { this.counts[o]--; this.owner[k] = -1; }
      this.cellH[k] = a.heightExact(a.minX + (i + 0.5) * c, a.minZ + (j + 0.5) * c);
    }
    this.heightTex.needsUpdate = true;
  }

  clear() {
    const r = this.renderer;
    const prev = r.getRenderTarget();
    const cc = new THREE.Color(); r.getClearColor(cc); const ca = r.getClearAlpha();
    r.setRenderTarget(this.rt);
    r.setClearColor(0x000000, 0);
    r.clear(true, false, false);
    r.setRenderTarget(prev);
    r.setClearColor(cc, ca);
    this.owner.fill(-1);
    this.counts = [0, 0];
    this.pending = 0;
  }

  // r = visual/gameplay radius in meters. returns number of cells newly claimed
  splat(x, z, r, team, height, strength = 1) {
    if (this.pending < MAX_SPLATS) {
      const i = this.pending++;
      const s = this.aSplat.array, f = this.aInfo.array;
      s[i * 4] = x; s[i * 4 + 1] = z; s[i * 4 + 2] = r * 2.05; s[i * 4 + 3] = Math.random() * Math.PI * 2;
      f[i * 4] = team; f[i * 4 + 1] = height; f[i * 4 + 2] = Math.floor(Math.random() * VARIANTS); f[i * 4 + 3] = strength;
    }
    // CPU grid
    const c = this.cell, a = this.arena;
    const rr = r * 0.95;
    const i0 = Math.max(0, Math.floor((x - rr - a.minX) / c)), i1 = Math.min(this.gw - 1, Math.floor((x + rr - a.minX) / c));
    const j0 = Math.max(0, Math.floor((z - rr - a.minZ) / c)), j1 = Math.min(this.gh - 1, Math.floor((z + rr - a.minZ) / c));
    let gained = 0;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const k = j * this.gw + i;
      if (!this.valid[k]) continue;
      const cx = a.minX + (i + 0.5) * c - x, cz = a.minZ + (j + 0.5) * c - z;
      if (cx * cx + cz * cz > rr * rr) continue;
      if (Math.abs(this.cellH[k] - height) > 0.9) continue;
      const o = this.owner[k];
      if (o === team) continue;
      if (o >= 0) this.counts[o]--;
      this.owner[k] = team;
      this.counts[team]++;
      gained++;
    }
    return gained;
  }

  ownerAt(x, z) {
    const i = Math.floor((x - this.arena.minX) / this.cell), j = Math.floor((z - this.arena.minZ) / this.cell);
    if (i < 0 || j < 0 || i >= this.gw || j >= this.gh) return -1;
    return this.owner[j * this.gw + i];
  }

  coverage() {
    return [this.counts[0] / this.total, this.counts[1] / this.total];
  }

  flush() {
    if (!this.pending) return;
    this.geo.instanceCount = this.pending;
    this.aSplat.needsUpdate = true;
    this.aInfo.needsUpdate = true;
    this.aSplat.clearUpdateRanges?.();
    this.aInfo.clearUpdateRanges?.();
    this.aSplat.addUpdateRange?.(0, this.pending * 4);
    this.aInfo.addUpdateRange?.(0, this.pending * 4);
    const r = this.renderer;
    const prev = r.getRenderTarget();
    const ac = r.autoClear;
    r.autoClear = false;
    r.setRenderTarget(this.rt);
    r.render(this.scene, this.cam);
    r.setRenderTarget(prev);
    r.autoClear = ac;
    this.pending = 0;
  }
}
