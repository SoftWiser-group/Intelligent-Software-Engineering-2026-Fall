import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { Assets } from './assets.js';
import { Arena } from './arena.js';
import { Paint } from './paint.js';
import { PaintU } from './materials.js';
import { Character, TUNE } from './character.js';
import { Nav, BotBrain } from './ai.js';
import { Droplets, Rings, Bullets } from './fx.js';
import { HUD } from './hud.js';
import { Audio } from './audio.js';
import { Props, ITEMS } from './props.js';
import { Records, score, medals } from './stats.js';

const PALETTES = [
  ['#ff3fa4', '#a6ff2e'],
  ['#ff8a1f', '#3a6cff'],
  ['#9b4dff', '#e8ff3a'],
  ['#18e0c8', '#ff4d6d'],
  ['#ffd21f', '#7a3dff'],
];
const NAMES = [['你', '麻薯', '噗噗', '祖祖'], ['斑斑', '嘶嘶', '芋圆', '糯米']];
const MATCH_DURATIONS = [30, 60, 120, 180, 300];

const _v = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const _v3 = new THREE.Vector3();

class Game {
  constructor() {
    this.state = 'loading';
    this.quality = 'high';
    this.audio = new Audio();
    this.hud = new HUD();
    this.keys = {};
    this.mouse = { left: false, rightEdge: false };
    this.edges = {};
    this.camYaw = 0; this.camPitch = -0.1;
    this.shake = 0;
    this.timers = [];
    this.bombs = [];
    this.clock = 0;
    this.records = new Records();
    this.initRenderer();
    this.initInput();
  }

  // ------------------------------------------------------------------ setup
  initRenderer() {
    const r = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
    r.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    r.setSize(window.innerWidth, window.innerHeight);
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = 0.95;
    r.outputColorSpace = THREE.SRGBColorSpace;
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFShadowMap;
    document.getElementById('app').appendChild(r.domElement);
    this.renderer = r;

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(70, window.innerWidth / window.innerHeight, 0.1, 900);
    this.camera.position.set(0, 20, -70);

    const pm = new THREE.PMREMGenerator(r);
    this.scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.4;

    const horizon = new THREE.Color('#f4c9b0');
    this.scene.fog = new THREE.Fog(horizon, 140, 520);

    // sky dome
    this.sunDir = new THREE.Vector3(0.45, 0.62, -0.64).normalize();
    const skyMat = new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, fog: false,
      uniforms: { uSun: { value: this.sunDir }, uTime: { value: 0 } },
      vertexShader: `varying vec3 vDir; void main(){ vDir = position; vec4 p = projectionMatrix * modelViewMatrix * vec4(position,1.0); gl_Position = p.xyww; }`,
      fragmentShader: /* glsl */`
        varying vec3 vDir; uniform vec3 uSun; uniform float uTime;
        float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
        float n2(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
          return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y); }
        float fbm(vec2 p){ float s=0.0, a=0.5; for(int i=0;i<5;i++){ s+=a*n2(p); p*=2.03; a*=0.5; } return s; }
        void main(){
          vec3 d = normalize(vDir);
          float h = d.y;
          vec3 top = vec3(0.10, 0.30, 0.82);
          vec3 mid = vec3(0.42, 0.62, 0.98);
          vec3 hor = vec3(1.0, 0.72, 0.58);
          vec3 bot = vec3(0.45, 0.42, 0.62);
          vec3 col = h > 0.0 ? mix(mix(hor, mid, smoothstep(0.0, 0.25, h)), top, smoothstep(0.2, 0.9, h)) : mix(hor, bot, smoothstep(0.0, 0.2, -h));
          float sd = max(dot(d, uSun), 0.0);
          col += vec3(1.0, 0.85, 0.6) * (pow(sd, 900.0) * 30.0 + pow(sd, 18.0) * 0.45 + pow(sd, 3.0) * 0.12);
          if (h > 0.0) {
            vec2 uv = d.xz / (h + 0.18) * 1.3 + vec2(uTime * 0.006, uTime * 0.002);
            float n = fbm(uv * 1.4);
            float c = smoothstep(0.52, 0.78, n) * smoothstep(0.02, 0.3, h);
            vec3 cc = mix(vec3(1.0, 0.86, 0.82), vec3(1.0), smoothstep(0.55, 0.9, n));
            col = mix(col, cc * (1.0 + pow(sd, 6.0) * 0.6), c * 0.85);
          }
          gl_FragColor = vec4(col, 1.0);
        }`,
    });
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(800, 48, 24), skyMat);
    this.sky.frustumCulled = false;
    this.scene.add(this.sky);

    // lights
    this.scene.add(new THREE.HemisphereLight('#cfe3ff', '#8f7f9e', 0.6));
    const sun = new THREE.DirectionalLight('#fff0dc', 2.3);
    sun.position.copy(this.sunDir).multiplyScalar(120);
    sun.castShadow = true;
    sun.shadow.mapSize.set(4096, 4096);
    const sc = sun.shadow.camera;
    sc.left = -78; sc.right = 78; sc.top = 78; sc.bottom = -78; sc.near = 10; sc.far = 300;
    sun.shadow.bias = -0.0004;
    sun.shadow.normalBias = 0.04;
    sun.shadow.radius = 3;
    this.scene.add(sun);
    this.scene.add(sun.target);
    this.sun = sun;
    const fill = new THREE.DirectionalLight('#b8c8ff', 0.5);
    fill.position.set(-40, 30, 50);
    this.scene.add(fill);

    // post
    const size = r.getDrawingBufferSize(new THREE.Vector2());
    const rt = new THREE.WebGLRenderTarget(size.x, size.y, { type: THREE.HalfFloatType, samples: 4 });
    this.composer = new EffectComposer(r, rt);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    // scrub NaN/Inf pixels before bloom; a single bad pixel would otherwise smear black across the screen
    this.composer.addPass(new ShaderPass({
      uniforms: { tDiffuse: { value: null } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv;
        void main(){
          vec4 c = texture2D(tDiffuse, vUv);
          if (any(isnan(c)) || any(isinf(c))) c = vec4(0.0, 0.0, 0.0, 1.0);
          gl_FragColor = min(c, vec4(60.0));
        }`,
    }));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(size.x / 2, size.y / 2), 0.45, 0.45, 3.2);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());

    window.addEventListener('resize', () => this.onResize());
  }

  setQuality(q) {
    this.quality = q;
    const r = this.renderer;
    r.setPixelRatio(q === 'low' ? 1 : Math.min(window.devicePixelRatio, 2));
    this.sun.shadow.mapSize.set(q === 'low' ? 2048 : 4096, q === 'low' ? 2048 : 4096);
    this.sun.shadow.map?.dispose(); this.sun.shadow.map = null;
    this.bloom.enabled = true;
    this.onResize();
  }

  onResize() {
    const w = window.innerWidth, h = window.innerHeight;
    this.renderer.setSize(w, h);
    this.composer.setPixelRatio(this.renderer.getPixelRatio());
    this.composer.setSize(w, h);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.layoutMinimap();
  }

  initInput() {
    const el = this.renderer.domElement;
    window.addEventListener('keydown', (e) => {
      if (!this.keys[e.code]) this.edges[e.code] = true;
      this.keys[e.code] = true;
      if (['Space', 'ShiftLeft', 'ShiftRight', 'Tab'].includes(e.code)) e.preventDefault();
    });
    window.addEventListener('keyup', (e) => { this.keys[e.code] = false; });
    window.addEventListener('blur', () => { this.keys = {}; this.mouse.left = false; });
    el.addEventListener('mousedown', (e) => {
      this.audio.resume();
      if (this.state === 'playing' || this.state === 'countdown') {
        if (!document.pointerLockElement) { this.lockPointer(); return; }
      }
      if (e.button === 0) this.mouse.left = true;
      if (e.button === 2) this.mouse.rightEdge = true;
    });
    window.addEventListener('mouseup', (e) => { if (e.button === 0) this.mouse.left = false; });
    el.addEventListener('contextmenu', (e) => e.preventDefault());
    // Chromium on Windows occasionally reports a bogus huge movementX/Y under pointer lock
    // (often in the opposite direction), which makes the view "snap back". Filter those spikes.
    this.mouseHist = [];
    this.skipMoves = 0;
    window.addEventListener('mousemove', (e) => {
      if (document.pointerLockElement !== el) return;
      if (this.skipMoves > 0) { this.skipMoves--; return; }   // first events after locking can carry a jump
      const dx = e.movementX, dy = e.movementY;
      const mag = Math.hypot(dx, dy);
      const H = this.mouseHist;
      if (H.length >= 3 && mag > 60) {
        let avg = 0, ax = 0, ay = 0;
        for (const h of H) { avg += Math.hypot(h[0], h[1]); ax += h[0]; ay += h[1]; }
        avg /= H.length;
        const reversed = ax * dx + ay * dy < 0;
        if (mag > avg * 6 + 40 || (reversed && mag > avg * 3 + 30)) return;   // outlier: drop it
      } else if (mag > 400) return;
      H.push([dx, dy]);
      if (H.length > 5) H.shift();
      const s = 0.0022;
      this.camYaw -= dx * s;
      this.camPitch = THREE.MathUtils.clamp(this.camPitch - dy * s, -0.95, 0.75);
    });
  }

  lockPointer() {
    const el = this.renderer.domElement;
    if (!el.requestPointerLock) return;
    this.mouseHist = [];
    this.skipMoves = 2;
    // raw (unaccelerated) input avoids most of the spike bug; fall back if unsupported
    let p;
    try { p = el.requestPointerLock({ unadjustedMovement: true }); } catch (err) { p = null; }
    if (p && p.catch) p.catch(() => { try { el.requestPointerLock()?.catch?.(() => {}); } catch (err) { /* ignore */ } });
  }

  async load() {
    const fill = document.getElementById('loadfill');
    this.assets = new Assets();
    await this.assets.load((p) => { fill.style.width = `${Math.round(p * 100)}%`; });
    this.arena = new Arena(this.assets.arenaData);
    this.assets.buildArena(this.scene);
    this.paint = new Paint(this.renderer, this.arena);
    this.nav = new Nav(this.arena);
    PaintU.uPaint.value = this.paint.rt.texture;
    PaintU.uDomain.value.copy(this.paint.domain);
    PaintU.uTexel.value.set(1 / this.paint.W, 1 / this.paint.H);
    this.colors = [new THREE.Color(PALETTES[0][0]), new THREE.Color(PALETTES[0][1])];
    this.fx = new Droplets(this.scene, this.colors);
    this.rings = new Rings(this.scene);
    this.bullets = new Bullets(this.scene, this.colors);
    this.initMinimap();
    this.chars = [];

    // spawn pads
    this.pads = [];
    this.assets.setTeamColors(this.colors);
    for (const team of [0, 1]) {
      const s = this.arena.data.spawns[team === 0 ? 'alpha' : 'beta'];
      const pad = this.assets.makeGear('SpawnPad', team);
      pad.position.set(s.x, s.y, s.z);
      pad.traverse((o) => { if (o.isMesh) { o.receiveShadow = true; o.castShadow = false; } });
      this.scene.add(pad);
      this.pads.push(pad);
    }
    this.props = new Props(this);
    this.initMiniProps();
    this.hud.renderRecords(this.records);

    // compile shaders up-front with a warm render
    this.renderer.compile(this.scene, this.camera);
    document.getElementById('loading').classList.add('hidden');
    document.getElementById('menu').classList.remove('hidden');
    this.state = 'menu';
    this.menuT = 0;
  }

  // ------------------------------------------------------------------ minimap
  initMinimap() {
    const A = this.arena;
    this.mini = new THREE.Scene();
    const geo = new THREE.PlaneGeometry(A.sizeX, A.sizeZ).rotateX(-Math.PI / 2);
    const mat = new THREE.ShaderMaterial({
      uniforms: { uPaint: PaintU.uPaint, uHeight: { value: this.paint.heightTex }, uDomain: PaintU.uDomain, uColA: PaintU.uColA, uColB: PaintU.uColB, uTexel: { value: new THREE.Vector2(1 / A.nx, 1 / A.nz) } },
      vertexShader: `varying vec2 vW; void main(){ vec4 w = modelMatrix * vec4(position,1.0); vW = w.xz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */`
        varying vec2 vW; uniform sampler2D uPaint; uniform sampler2D uHeight; uniform vec4 uDomain; uniform vec3 uColA; uniform vec3 uColB; uniform vec2 uTexel;
        void main(){
          vec2 uv = (vW - uDomain.xy) / uDomain.zw;
          float h = texture2D(uHeight, uv).r;
          float hx = abs(texture2D(uHeight, uv + vec2(uTexel.x, 0.)).r - h) + abs(texture2D(uHeight, uv + vec2(0., uTexel.y)).r - h);
          vec3 col = mix(vec3(0.13, 0.14, 0.22), vec3(0.42, 0.44, 0.58), clamp(h / 4.0, 0.0, 1.0));
          if (h > 20.0) col = vec3(0.06, 0.06, 0.1);
          vec4 p = texture2D(uPaint, uv);
          float pv = smoothstep(0.42, 0.55, max(p.r, p.g));
          col = mix(col, (p.r >= p.g ? uColA : uColB) * (0.8 + clamp(h / 4.0, 0.0, 1.0) * 0.3), pv * (h > 20.0 ? 0.0 : 1.0));
          col = mix(col, vec3(1.0), clamp(hx * 2.0, 0.0, 0.7));
          gl_FragColor = vec4(col, 1.0);
          #include <colorspace_fragment>
        }`,
    });
    const plane = new THREE.Mesh(geo, mat);
    plane.position.set(A.minX + A.sizeX / 2, 0, A.minZ + A.sizeZ / 2);
    this.mini.add(plane);
    this.miniCam = new THREE.OrthographicCamera(-A.sizeX / 2, A.sizeX / 2, A.sizeZ / 2, -A.sizeZ / 2, 1, 100);
    this.miniCam.position.set(plane.position.x, 50, plane.position.z);
    this.miniCam.up.set(0, 0, 1);
    this.miniCam.lookAt(plane.position);
    this.miniMarkers = [];
    this.layoutMinimap();
  }

  layoutMinimap() {
    if (!this.arena) return;
    const h = Math.min(300, Math.round(window.innerHeight * 0.36));
    const w = Math.round(h * this.arena.sizeX / this.arena.sizeZ);
    this.miniRect = { w, h, x: window.innerWidth - 22 - w, y: 22 };
    const f = this.hud.el.mini;
    f.style.width = `${w + 8}px`; f.style.height = `${h + 8}px`;
  }

  initMiniProps() {
    const diamond = new THREE.CircleGeometry(1.3, 4).rotateX(-Math.PI / 2);
    for (const p of this.props.pickups) {
      const m = new THREE.Mesh(diamond, new THREE.MeshBasicMaterial({ color: 0xffffff }));
      m.position.set(p.x, 0.5, p.z);
      this.mini.add(m);
      p.miniMarker = m;
    }
    const padGeo = new THREE.RingGeometry(0.7, 1.2, 16).rotateX(-Math.PI / 2);
    for (const p of this.props.pads) {
      const m = new THREE.Mesh(padGeo, new THREE.MeshBasicMaterial({ color: 0xffe14f }));
      m.position.set(p.x, 0.5, p.z);
      this.mini.add(m);
    }
  }

  buildMiniMarkers() {
    for (const m of this.miniMarkers) this.mini.remove(m);
    this.miniMarkers = [];
    for (const c of this.chars) {
      const g = new THREE.Group();
      const ring = new THREE.Mesh(new THREE.CircleGeometry(1.5, 20).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffffff }));
      const dot = new THREE.Mesh(new THREE.CircleGeometry(1.1, 20).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: this.colors[c.team] }));
      dot.position.y = 0.1;
      g.add(ring, dot);
      if (c.isPlayer) {
        const tri = new THREE.Shape(); tri.moveTo(0, 3.2); tri.lineTo(-1.4, 0.6); tri.lineTo(1.4, 0.6);
        const arrow = new THREE.Mesh(new THREE.ShapeGeometry(tri).rotateX(-Math.PI / 2).rotateY(Math.PI), new THREE.MeshBasicMaterial({ color: 0xffd23f }));
        arrow.position.y = 0.2;
        g.add(arrow);
        g.scale.setScalar(1.15);
      }
      g.position.y = 1;
      this.mini.add(g);
      this.miniMarkers.push(g);
      c.miniMarker = g;
    }
  }

  renderMinimap() {
    const r = this.renderer, R = this.miniRect;
    for (const c of this.chars) {
      const m = c.miniMarker;
      m.visible = !c.dead && (c.team === 0 || !c.submerged);
      m.position.x = c.pos.x; m.position.z = c.pos.z;
      m.rotation.y = c.yaw;
    }
    for (const p of this.props.pickups) {
      p.miniMarker.visible = !!p.item;
      if (p.item) p.miniMarker.material.color.set(ITEMS[p.item].color);
      p.miniMarker.scale.setScalar(1 + Math.sin(this.clock * 6) * 0.15);
    }
    r.setScissorTest(true);
    r.setScissor(R.x, R.y, R.w, R.h);
    r.setViewport(R.x, R.y, R.w, R.h);
    const ac = r.autoClear;
    r.autoClear = false;
    r.clearDepth();
    r.render(this.mini, this.miniCam);
    r.autoClear = ac;
    r.setScissorTest(false);
    r.setViewport(0, 0, window.innerWidth, window.innerHeight);
  }

  // ------------------------------------------------------------------ match lifecycle
  startMatch() {
    const pal = PALETTES[Math.floor(Math.random() * PALETTES.length)];
    this.colors[0].set(pal[0]); this.colors[1].set(pal[1]);
    PaintU.uColA.value.copy(this.colors[0]);
    PaintU.uColB.value.copy(this.colors[1]);
    this.hud.setColors(pal[0], pal[1]);
    this.assets.setTeamColors(this.colors);
    this.fx.setColors(this.colors);
    this.bullets.setColors(this.colors);
    this.pads.forEach((p, i) => this.assets.applyTeam(p, i));

    for (const c of this.chars) this.scene.remove(c.root);
    for (const b of this.bombs) this.scene.remove(b.mesh);
    this.bombs = [];
    this.bullets.list = [];
    this.timers = [];
    this.chars = [];
    this.paint.clear();
    this.props.reset();
    this.firstBlood = false;
    this.recordsBefore = this.records.snapshot();

    const skill = parseFloat(document.getElementById('difficulty').value);
    for (const team of [0, 1]) {
      for (let i = 0; i < 4; i++) {
        const c = new Character(this, { team, name: NAMES[team][i], isPlayer: team === 0 && i === 0, index: i });
        if (!c.isPlayer) {
          c.brain = new BotBrain(this, c, team === 0 ? Math.min(1, skill + 0.05) : skill);
          if (team === 0) this.addAllyTag(c);
        }
        this.chars.push(c);
        this.respawn(c, true);
      }
    }
    this.player = this.chars[0];
    this.camYaw = 0; this.camPitch = -0.12;
    this.hud.buildSquads(this.chars, this.player);
    this.buildMiniMarkers();
    const duration = Number(document.getElementById('matchDuration').value);
    this.timeLeft = MATCH_DURATIONS.includes(duration) ? duration : 180;
    this.state = 'countdown';
    this.paused = false;
    this.countdown = 3.2;
    this.lastCount = 4;
    this.minuteWarned = this.timeLeft <= 60;
    this.lastTick = null;
    document.getElementById('menu').classList.add('hidden');
    document.getElementById('results').classList.add('hidden');
    this.hud.show(true);
    this.lockPointer();
    this.audio.init(); this.audio.resume();
    this.audio.startMusic();
  }

  addAllyTag(c) {
    const cv = document.createElement('canvas');
    cv.width = 256; cv.height = 96;
    const g = cv.getContext('2d');
    g.font = 'bold 40px Rubik, sans-serif';
    g.textAlign = 'center';
    g.lineWidth = 8; g.strokeStyle = '#15142a';
    g.strokeText(c.name, 128, 44);
    g.fillStyle = '#fff';
    g.fillText(c.name, 128, 44);
    g.fillStyle = '#' + this.colors[c.team].getHexString(THREE.SRGBColorSpace);
    g.beginPath(); g.moveTo(108, 58); g.lineTo(148, 58); g.lineTo(128, 86); g.closePath();
    g.fill(); g.stroke(); g.fill();
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true }));
    sp.scale.set(1.4, 0.52, 1);
    sp.position.y = 2.0;
    sp.renderOrder = 10;
    c.root.add(sp);
    c.tag = sp;
  }

  respawn(c, initial = false) {
    const s = this.arena.data.spawns[c.team === 0 ? 'alpha' : 'beta'];
    const off = (c.index - 1.5) * 1.5;
    const p = _v.set(s.x + off * (c.team === 0 ? 1 : -1), s.y, s.z);
    c.spawnAt(p, c.team === 0 ? 0 : Math.PI);
    if (initial) c.pos.y += 4;
    c.brain?.reset();
    if (c.isPlayer) { this.camYaw = c.team === 0 ? 0 : Math.PI; this.camPitch = -0.12; }
  }

  endMatch() {
    this.state = 'ended';
    this.paused = false;
    this.audio.play('whistle');
    this.hud.banner('时间到！', '#ffd23f');
    this.mouse.left = false;
    this.after(2.6, () => this.showResults());
  }

  showResults() {
    document.exitPointerLock?.();
    this.audio.stopMusic();
    const [a, b] = this.paint.coverage();
    const A = (a * 100), B = (b * 100);
    const win = A >= B;
    const res = document.getElementById('results');
    res.classList.remove('hidden');
    this.hud.show(false);
    const title = document.getElementById('resTitle');
    title.textContent = win ? '胜利！' : '惜败…';
    title.style.color = win ? 'var(--a)' : 'var(--b)';
    const ra = document.getElementById('resA'), rb = document.getElementById('resB');
    ra.style.width = '0'; rb.style.width = '0';
    ra.querySelector('span').textContent = `${A.toFixed(1)}%`;
    rb.querySelector('span').textContent = `${B.toFixed(1)}%`;
    const tot = Math.max(1e-6, A + B);
    setTimeout(() => { ra.style.width = `${(A / tot) * 100}%`; rb.style.width = `${(B / tot) * 100}%`; }, 300);
    // ranked table with medals
    const M = medals(this.chars);
    const ranked = [...this.chars].sort((x, y) => score(y) - score(x));
    const st = document.getElementById('resStats');
    st.innerHTML = `<div class="rrow head"><span>#</span><span>名字</span><span>得分</span><span>涂地</span><span>击倒</span><span>助攻</span><span>倒下</span><span>拆除</span><span>勋章</span></div>` +
      ranked.map((c, i) => `<div class="rrow ${c.isPlayer ? 'me' : ''}" style="border-left-color:${c.team === 0 ? 'var(--a)' : 'var(--b)'}; animation-delay:${0.4 + i * 0.08}s">
        <span class="rk">${i + 1}</span><b>${c.name}</b><span class="sc">${score(c)}</span><span>${Math.round(c.stats.painted * 0.25)}p</span>
        <span>${c.stats.kills}</span><span>${c.stats.assists}</span><span>${c.stats.deaths}</span><span>${c.stats.breaks}</span>
        <span class="md">${(M.get(c) || []).map((m) => `<i title="${m.name}">${m.icon} ${m.name}</i>`).join('')}</span></div>`).join('');

    // persistent personal records
    const p = this.player;
    const entry = {
      t: Date.now(), win, cov: [A, B], score: score(p), paint: Math.round(p.stats.painted * 0.25),
      kills: p.stats.kills, deaths: p.stats.deaths, assists: p.stats.assists, streak: p.stats.bestStreak, breaks: p.stats.breaks,
      rank: ranked.indexOf(p) + 1,
    };
    const broken = this.records.add(entry);
    document.getElementById('resRecords').innerHTML = broken.length
      ? broken.map((b) => `<span class="nr">🏅 新纪录 · ${b}</span>`).join('')
      : `<span class="muted">本场排名 第 ${entry.rank} / 8 · 得分 ${entry.score}</span>`;
    this.hud.renderRecords(this.records);
    this.state = 'results';
    this.audio.play(win ? 'ready' : 'hurt');
  }

  after(t, fn) { this.timers.push({ t, fn }); }

  // ------------------------------------------------------------------ combat
  sfx(name, pos, vol = 1) {
    if (!this.audio.ctx) return;
    let v = vol, pan = 0;
    if (pos && this.player) {
      const d = pos.distanceTo(this.camera.position);
      v *= Math.max(0, 1 - d / 45) ** 1.5;
      _v3.copy(pos).sub(this.camera.position);
      const right = _v2.set(-Math.cos(this.camYaw), 0, Math.sin(this.camYaw));
      pan = THREE.MathUtils.clamp(_v3.dot(right) / Math.max(1, d), -1, 1) * 0.7;
    }
    this.audio.play(name, v, pan);
  }

  fireBullet(ch, aimPoint) {
    const m = ch.muzzleWorld(new THREE.Vector3());
    const dir = new THREE.Vector3();
    if (aimPoint) dir.copy(aimPoint).sub(m).normalize();
    else dir.set(Math.sin(ch.yaw) * Math.cos(ch.pitch), Math.sin(ch.pitch), Math.cos(ch.yaw) * Math.cos(ch.pitch));
    const spread = ch.onGround ? 0.055 : 0.13;
    dir.x += (Math.random() - 0.5) * spread;
    dir.y += (Math.random() - 0.5) * spread * 0.6;
    dir.z += (Math.random() - 0.5) * spread;
    dir.normalize();
    this.bullets.add({ team: ch.team, owner: ch, p: m, prev: m.clone(), v: dir.multiplyScalar(TUNE.bulletSpeed), life: 0, size: 0.1, dropT: 0.04 });
    this.sfx('shoot', m, ch.isPlayer ? 0.7 : 0.5);
    if (Math.random() < 0.5) this.fx.spawn(ch.team, m, _v.copy(dir).multiplyScalar(0.25).add(_v2.set(0, 1.5, 0)), 0.05, 0.25);
  }

  paintAt(x, z, r, team, owner, h, strength = 1) {
    const gained = this.paint.splat(x, z, r, team, h ?? this.arena.heightAt(x, z), strength);
    if (owner && gained) owner.addSpecial(gained);
    return gained;
  }

  updateBullets(dt) {
    const L = this.bullets.list;
    const A = this.arena;
    for (let i = L.length - 1; i >= 0; i--) {
      const b = L[i];
      b.life += dt;
      if (b.life > 0.14) b.v.y -= 22 * dt;
      const steps = Math.max(1, Math.ceil((b.v.length() * dt) / 0.3));
      let dead = false;
      for (let s = 0; s < steps && !dead; s++) {
        b.prev.copy(b.p);
        b.p.addScaledVector(b.v, dt / steps);
        // characters
        for (const c of this.chars) {
          if (c.dead || c.team === b.team) continue;
          const cc = c.center(_v);
          const rr = c.hitRadius() + 0.12;
          if (cc.distanceToSquared(b.p) < rr * rr) {
            const killed = c.damage(TUNE.damage, b.owner);
            this.fx.burst(b.team, b.p, 7, 4, 0.08, 0.8);
            if (b.owner?.isPlayer) { this.hud.hitmarker(killed); this.sfx('hit', null, 0.8); }
            else this.sfx('hit', b.p, 0.4);
            if (c.isPlayer) this.sfx('hurt', null, 0.6);
            dead = true;
            break;
          }
        }
        if (dead) break;
        const h = A.heightAt(b.p.x, b.p.z);
        if (b.p.y <= h) {
          this.props.hitAt(b.p, TUNE.damage, b.owner);
          if (h - b.prev.y > 0.4) {
            // hit a wall face: paint the floor at its base
            const hp = A.heightAt(b.prev.x, b.prev.z);
            this.paintAt(b.prev.x, b.prev.z, 0.8, b.team, b.owner, hp);
            this.fx.burst(b.team, b.prev, 6, 3, 0.07, 0.6);
          } else {
            this.paintAt(b.p.x, b.p.z, 1.05, b.team, b.owner, h);
            this.fx.burst(b.team, _v.set(b.p.x, h + 0.05, b.p.z), 5, 3.2, 0.07, 1.0);
          }
          if (Math.random() < 0.35) this.sfx('splat', b.p, 0.35);
          dead = true;
        }
      }
      if (!dead) {
        b.dropT -= dt;
        if (b.dropT <= 0 && b.life > 0.05) {
          b.dropT = 0.05;
          const gh = A.heightAt(b.p.x, b.p.z);
          if (b.p.y - gh < 3 && b.p.y > gh) this.paintAt(b.p.x + (Math.random() - 0.5) * 0.3, b.p.z + (Math.random() - 0.5) * 0.3, 0.42, b.team, b.owner, gh, 0.95);
        }
      }
      if (dead || b.life > 1.8) L.splice(i, 1);
    }
  }

  throwBomb(ch, aimPoint) {
    const m = ch.muzzleWorld(new THREE.Vector3());
    const f = new THREE.Vector3(Math.sin(ch.yaw), 0, Math.cos(ch.yaw));
    const v = f.multiplyScalar(12.5 + Math.max(0, ch.pitch) * 4).add(new THREE.Vector3(0, 5.5 + ch.pitch * 7, 0));
    v.add(_v.set(ch.vel.x * 0.4, 0, ch.vel.z * 0.4));
    const mesh = this.assets.makeGear('Bomb', ch.team);
    mesh.traverse((o) => { if (o.isMesh) o.castShadow = true; });
    mesh.position.copy(m);
    this.scene.add(mesh);
    this.bombs.push({ team: ch.team, owner: ch, p: m.clone(), v, mesh, fuse: -1, spin: new THREE.Vector3(Math.random() * 8, Math.random() * 8, 0) });
    this.sfx('throw', m, 0.8);
  }

  updateBombs(dt) {
    const A = this.arena;
    for (let i = this.bombs.length - 1; i >= 0; i--) {
      const b = this.bombs[i];
      b.v.y -= 22 * dt;
      const np = _v.copy(b.p).addScaledVector(b.v, dt);
      const h = A.heightAt(np.x, np.z);
      if (h > b.p.y + 0.15) {
        // wall: reflect horizontally
        const hx = A.heightAt(np.x, b.p.z), hz = A.heightAt(b.p.x, np.z);
        if (hx > b.p.y) b.v.x *= -0.4;
        if (hz > b.p.y) b.v.z *= -0.4;
        np.copy(b.p);
      }
      const g = A.heightAt(np.x, np.z) + 0.17;
      if (np.y < g) {
        np.y = g;
        if (b.v.y < -2) b.v.y *= -0.32; else b.v.y = 0;
        b.v.x *= 0.55; b.v.z *= 0.55;
        if (b.fuse < 0) { b.fuse = 0.85; this.paintAt(np.x, np.z, 0.7, b.team, b.owner, g - 0.17); }
        b.spin.multiplyScalar(0.6);
      }
      b.p.copy(np);
      b.mesh.position.copy(b.p);
      b.mesh.rotation.x += b.spin.x * dt; b.mesh.rotation.y += b.spin.y * dt;
      if (b.fuse >= 0) {
        b.fuse -= dt;
        const pulse = 1 + Math.max(0, Math.sin((0.85 - b.fuse) * 40)) * 0.25 * (1 - b.fuse);
        b.mesh.scale.setScalar(pulse * (1 + (0.85 - b.fuse) * 0.4));
        if (b.fuse <= 0) {
          this.explode(b.p, b.team, b.owner, 3.4, 'bomb');
          this.scene.remove(b.mesh);
          this.bombs.splice(i, 1);
        }
      }
      if (b.p.y < -5) { this.scene.remove(b.mesh); this.bombs.splice(i, 1); }
    }
  }

  explode(p, team, owner, R, kind) {
    const A = this.arena;
    const h = A.heightAt(p.x, p.z);
    this.paintAt(p.x, p.z, R, team, owner, h);
    for (let k = 0; k < 7; k++) {
      const a = Math.random() * Math.PI * 2, d = R * (0.6 + Math.random() * 0.6);
      const x = p.x + Math.cos(a) * d, z = p.z + Math.sin(a) * d;
      this.paintAt(x, z, R * 0.35, team, owner, A.heightAt(x, z));
    }
    this.fx.burst(team, _v.set(p.x, h + 0.3, p.z), 60, 10, 0.13, 1.4);
    this.rings.spawn(_v.set(p.x, h + 0.15, p.z), this.colors[team], R * 1.1, 0.45);
    this.sfx('splode', p, 1);
    this.props.damageRadius(p, R, kind === 'special' ? 420 : 170, owner);
    const dc = p.distanceTo(this.camera.position);
    this.shake = Math.max(this.shake, Math.max(0, 1 - dc / 25) * 0.5);
    for (const c of this.chars) {
      if (c.dead || c.team === team) continue;
      const d = c.center(_v2).distanceTo(p);
      if (d > R + 0.4) continue;
      if (!A.los(_v3.set(p.x, h + 0.5, p.z), c.center(_v2))) continue;
      const dmg = kind === 'special' ? 220 : (d < 1.4 ? 180 : 38);
      const killed = c.damage(dmg, owner, kind);
      if (owner?.isPlayer) this.hud.hitmarker(killed);
    }
  }

  doSpecial(ch) {
    ch.vel.y = 11;
    ch.invuln = 1.0;
    this.sfx('special', ch.pos, 1.2);
    this.rings.spawn(_v.copy(ch.pos).setY(ch.pos.y + 0.2), this.colors[ch.team], 2.5, 0.35);
    if (ch.isPlayer) this.hud.banner('色涌爆发！', '#' + this.colors[ch.team].getHexString(THREE.SRGBColorSpace));
    this.after(0.55, () => {
      if (ch.dead) return;
      ch.vel.y = -24;
      this.after(0.12, () => {
        if (ch.dead) return;
        const p = _v.copy(ch.pos);
        const A = this.arena;
        const h = A.groundUnder(p.x, p.z, 0.4);
        p.y = h;
        this.explode(p, ch.team, ch, 5.2, 'special');
        for (let k = 0; k < 12; k++) {
          const a = (k / 12) * Math.PI * 2, d = 6.5 + Math.random() * 1.5;
          const x = p.x + Math.cos(a) * d, z = p.z + Math.sin(a) * d;
          this.paintAt(x, z, 2.0, ch.team, ch, A.heightAt(x, z));
        }
        this.rings.spawn(_v2.set(p.x, h + 0.2, p.z), this.colors[ch.team], 9, 0.7);
        this.rings.spawn(_v2.set(p.x, h + 0.6, p.z), 0xffffff, 6, 0.5);
        this.fx.burst(ch.team, _v2.set(p.x, h + 0.5, p.z), 120, 14, 0.15, 1.6);
        if (p.distanceTo(this.camera.position) < 30) this.shake = 1.0;
      });
    });
  }

  onKill(victim, killer, kind) {
    const team = killer ? killer.team : 1 - victim.team;
    const C = (c) => `<span style="color:${c.team === 0 ? 'var(--a)' : 'var(--b)'}">${c.name}</span>`;
    if (killer && killer !== victim) {
      killer.stats.kills++;
      killer.streak++;
      killer.stats.bestStreak = Math.max(killer.stats.bestStreak, killer.streak);
      killer.multi = this.clock - killer.multiT < 4.5 ? killer.multi + 1 : 1;
      killer.multiT = this.clock;
      const MULTI = { 2: '双杀！', 3: '三杀！', 4: '团灭！' };
      const STREAK = { 3: '连杀 ×3', 5: '势不可挡！', 7: '色涌之神！' };
      const msg = MULTI[Math.min(4, killer.multi)] || STREAK[killer.streak];
      if (msg) {
        if (killer.isPlayer) { this.hud.banner(msg, '#ffd23f'); this.audio.play('ready'); }
        else this.hud.feed(`${C(killer)} <b>${msg}</b>`);
      }
      if (!this.firstBlood) {
        this.firstBlood = true;
        this.hud.feed(`🩸 ${C(killer)} 拿下 <b>第一滴墨</b>`);
        if (killer.isPlayer) this.hud.toast('🩸 第一滴墨！', '#ffd23f');
      }
      // assists: anyone else on the killer's side who hurt the victim recently
      for (const [c, t] of victim.damagers) {
        if (c === killer || c.team === victim.team || this.clock - t > 5) continue;
        c.stats.assists++;
        c.addSpecial(15);
        if (c.isPlayer) this.hud.toast('🤝 助攻', '#ffffff');
      }
    }
    if (victim.streak >= 3 && killer) this.hud.feed(`${C(killer)} 终结了 ${C(victim)} 的 ${victim.streak} 连杀`);
    victim.streak = 0;
    victim.damagers.clear();
    const p = victim.pos;
    const h = this.arena.groundUnder(p.x, p.z, 0.4);
    this.paintAt(p.x, p.z, 2.3, team, killer, h);
    this.fx.burst(team, _v.set(p.x, p.y + 0.8, p.z), 70, 9, 0.14, 1.6);
    this.fx.burst(victim.team, _v.set(p.x, p.y + 0.8, p.z), 25, 6, 0.1, 1.4);
    this.rings.spawn(_v.set(p.x, h + 0.2, p.z), this.colors[team], 3.2, 0.4);
    this.sfx('splode', p, 0.9);
    const col = (t) => (t === 0 ? 'var(--a)' : 'var(--b)');
    const how = kind === 'bomb' ? '💣' : kind === 'special' ? '✸' : '➤';
    this.hud.feed(`<span style="color:${col(team)}">${killer ? killer.name : '?'}</span> ${how} <span style="color:${col(victim.team)}">${victim.name}</span>`);
    if (killer?.isPlayer) { this.sfx('kill', null, 1); }
    if (victim.isPlayer) { this.deathCam = { pos: p.clone(), killer, t: 0 }; this.mouse.left = false; }
  }

  onPlayerHurt(amount) { this.hud.hurt(amount); this.shake = Math.max(this.shake, 0.15); }

  // ------------------------------------------------------------------ player input + camera
  playerInput() {
    const k = this.keys;
    const I = this.pInput || (this.pInput = { aimPoint: new THREE.Vector3() });
    const locked = this.state === 'playing';
    const fw = (k.KeyW ? 1 : 0) - (k.KeyS ? 1 : 0);
    const st = (k.KeyD ? 1 : 0) - (k.KeyA ? 1 : 0);
    const sy = Math.sin(this.camYaw), cy = Math.cos(this.camYaw);
    let mx = sy * fw - cy * st, mz = cy * fw + sy * st;
    const L = Math.hypot(mx, mz);
    if (L > 1) { mx /= L; mz /= L; }
    I.mx = locked ? mx : 0; I.mz = locked ? mz : 0;
    I.yaw = this.camYaw;
    I.pitch = this.camPitch;
    I.fire = locked && this.mouse.left && !!document.pointerLockElement;
    I.dive = locked && (k.ShiftLeft || k.ShiftRight);
    I.jump = locked && !!this.edges.Space;
    I.bomb = locked && (this.mouse.rightEdge || !!this.edges.KeyE);
    I.special = locked && !!this.edges.KeyQ;
    // aim point from camera ray
    const cam = this.camera;
    const dir = cam.getWorldDirection(_v);
    const o = cam.position;
    const pDist = o.distanceTo(this.player.pos) + 0.5;
    let t = this.arena.raycast(_v2.copy(o).addScaledVector(dir, pDist), dir, 60);
    t = t < 0 ? 60 + pDist : t + pDist;
    this.aimOnEnemy = false;
    for (const c of this.chars) {
      if (c.dead || c.team === this.player.team) continue;
      const cc = c.center(_v3).sub(o);
      const along = cc.dot(dir);
      if (along < pDist || along > t) continue;
      const perp = cc.addScaledVector(dir, -along).length();
      if (perp < c.hitRadius() + 0.15) { t = along; this.aimOnEnemy = true; }
    }
    I.aimPoint.copy(o).addScaledVector(dir, t);
    return I;
  }

  updateCamera(dt) {
    const cam = this.camera, P = this.player, A = this.arena;
    let target, yaw = this.camYaw, pitch = this.camPitch, dist = 4.4;
    if (P.dead && this.deathCam) {
      const dc = this.deathCam;
      dc.t += dt;
      const focus = dc.killer && !dc.killer.dead ? dc.killer.pos : dc.pos;
      target = _v.copy(focus).setY(focus.y + 1.2);
      const dx = focus.x - dc.pos.x, dz = focus.z - dc.pos.z;
      yaw = Math.atan2(dx, dz) + Math.sin(dc.t * 0.4) * 0.3;
      pitch = -0.35;
      dist = 6 + Math.min(4, dc.t);
      const fwd = _v2.set(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
      const want = _v3.copy(target).addScaledVector(fwd, -dist);
      want.y = Math.max(want.y, A.heightAt(want.x, want.z) + 0.6);
      cam.position.lerp(want, 1 - Math.exp(-dt * 4));
      cam.lookAt(target);
      return;
    }
    const sinkH = P.diving ? 0.95 : 1.5;
    this.camH = this.camH === undefined ? sinkH : this.camH + (sinkH - this.camH) * (1 - Math.exp(-dt * 10));
    target = _v.copy(P.pos).setY(P.pos.y + this.camH);
    const fwd = _v2.set(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
    const right = _v3.set(-Math.cos(yaw), 0, Math.sin(yaw));
    const shoulder = 0.7;
    // camera collision with the height field
    let d = dist;
    const tryPos = new THREE.Vector3();
    // march back from the head; stop with clearance (never park the camera on/inside a surface)
    for (let s = 0.35; s <= dist; s += 0.15) {
      tryPos.copy(target).addScaledVector(fwd, -s).addScaledVector(right, shoulder * Math.min(1, s / dist)).y += 0.15;
      if (A.groundUnder(tryPos.x, tryPos.z, 0.3) > tryPos.y - 0.3) { d = Math.max(0.3, s - 0.4); break; }
    }
    this.camDist = this.camDist === undefined ? d : (d < this.camDist ? d : this.camDist + (d - this.camDist) * (1 - Math.exp(-dt * 5)));
    const pos = tryPos.copy(target).addScaledVector(fwd, -this.camDist).addScaledVector(right, shoulder * Math.min(1, this.camDist / dist));
    pos.y += 0.15;
    if (this.shake > 0) {
      pos.x += (Math.random() - 0.5) * this.shake * 0.4;
      pos.y += (Math.random() - 0.5) * this.shake * 0.4;
      pos.z += (Math.random() - 0.5) * this.shake * 0.4;
      this.shake = Math.max(0, this.shake - dt * 2.5);
    }
    cam.position.copy(pos);
    cam.lookAt(_v.copy(pos).add(fwd));
    // hide player if the camera is jammed into it
    P.pivot.visible = P.pivot.visible && this.camDist > 1.1;
  }

  // ------------------------------------------------------------------ loop
  update(dt) {
    this.clock += dt;
    PaintU.uTime.value += dt;
    this.sky.material.uniforms.uTime.value += dt;
    for (let i = this.timers.length - 1; i >= 0; i--) {
      const t = this.timers[i];
      t.t -= dt;
      if (t.t <= 0) { this.timers.splice(i, 1); t.fn(); }
    }

    if (this.state === 'menu' || this.state === 'results') {
      // cinematic orbit
      this.menuT = (this.menuT || 0) + dt;
      const a = this.menuT * 0.06;
      this.camera.position.set(Math.sin(a) * 58, 30, Math.cos(a) * 70);
      this.camera.lookAt(0, 0, 0);
      if (this.state === 'menu' && this.paint && Math.random() < 0.5) {
        // decorative splats in the menu background
        const x = THREE.MathUtils.randFloat(-28, 28), z = THREE.MathUtils.randFloat(-54, 54);
        this.paint.splat(x, z, 1 + Math.random() * 2.5, Math.random() < 0.5 ? 0 : 1, this.arena.heightAt(x, z));
      }
      if (this.state === 'results') for (const c of this.chars) c.animate(dt);
      return;
    }

    if (this.state === 'countdown') {
      this.countdown -= dt;
      const n = Math.ceil(this.countdown - 0.2);
      if (n !== this.lastCount && n >= 1 && n <= 3) { this.lastCount = n; this.hud.banner(String(n)); this.audio.play('beep'); }
      if (this.countdown <= 0.2) { this.state = 'playing'; this.hud.banner('开涂！', '#ffd23f'); this.audio.play('go'); }
    } else if (this.state === 'playing') {
      this.timeLeft -= dt;
      if (this.timeLeft <= 60 && !this.minuteWarned) { this.minuteWarned = true; this.hud.banner('最后 1 分钟！', '#ffd23f'); this.audio.play('ready'); }
      if (this.timeLeft <= 10 && Math.ceil(this.timeLeft) !== this.lastTick) { this.lastTick = Math.ceil(this.timeLeft); this.audio.play('beep', 0.6); }
      if (this.timeLeft <= 0) { this.timeLeft = 0; this.endMatch(); }
    }

    const active = this.state === 'playing';
    const pin = this.playerInput();
    for (const c of this.chars) {
      let input;
      if (c.isPlayer) input = pin;
      else {
        input = c.brain.update(dt);
        if (!active) { input.mx = 0; input.mz = 0; input.fire = false; input.jump = false; input.bomb = false; input.special = false; input.dive = false; }
      }
      c.update(dt, input);
      if (c.dead) continue;
      if (c.tag) c.tag.visible = !c.submerged;
    }
    this.props.update(dt);
    this.updateBullets(dt);
    this.updateBombs(dt);
    this.hud.showScoreboard(!!this.keys.Tab && this.state !== 'results', this);
    this.fx.update(dt, this.arena);
    this.rings.update(dt);
    this.bullets.render();
    this.updateCamera(dt);
    this.hud.update(dt, this);
    this.edges = {};
    this.mouse.rightEdge = false;
  }

  frame(dt) {
    if (this.state === 'loading') return;
    if (this.paused) this.hud.update(0, this);
    else this.update(dt);
    this.paint.flush();
    this.composer.render();
    if (this.state === 'playing' || this.state === 'countdown' || this.state === 'ended') this.renderMinimap();
  }
}

// ------------------------------------------------------------------ boot
const game = new Game();
window.__game = game;
game.load().catch((e) => {
  console.error(e);
  document.getElementById('loadtxt').textContent = '载入失败：' + e.message;
});

document.getElementById('startBtn').addEventListener('click', () => {
  game.audio.init();
  game.setQuality(document.getElementById('quality').value);
  game.startMatch();
});
document.getElementById('againBtn').addEventListener('click', () => game.startMatch());
document.addEventListener('pointerlockchange', () => {
  const locked = !!document.pointerLockElement;
  if (!locked) game.mouse.left = false;
  // releasing the mouse (Esc) during a match pauses it; clicking the canvas resumes
  game.paused = !locked && (game.state === 'playing' || game.state === 'countdown');
  game.hud.el.hint.textContent = game.paused ? '已暂停 · 点击画面继续' : '点击画面锁定鼠标';
});

let last = performance.now();
function loop(now) {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  game.frame(dt);
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
