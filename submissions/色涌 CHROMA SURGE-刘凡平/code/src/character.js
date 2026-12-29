import * as THREE from 'three';

export const TUNE = {
  radius: 0.42,
  gravity: 24,
  step: 0.55,
  walk: 6.2,
  walkFiring: 4.4,
  swim: 10.8,
  blobDry: 2.8,
  enemyInk: 2.4,
  jump: 8.4,
  swimJump: 9.8,
  doubleJump: 8.0,
  coyote: 0.12,
  fireInterval: 0.1,
  shotCost: 0.95,
  bombCost: 60,
  bulletSpeed: 34,
  damage: 34,
  maxHP: 100,
  specialMax: 420,
};

const _v = new THREE.Vector3();
const _v2 = new THREE.Vector3();

export class Character {
  constructor(game, { team, name, isPlayer = false, index = 0 }) {
    this.game = game;
    this.team = team;
    this.name = name;
    this.isPlayer = isPlayer;
    this.index = index;
    this.pos = new THREE.Vector3();
    this.vel = new THREE.Vector3();
    this.yaw = 0; this.pitch = 0;
    this.hp = TUNE.maxHP; this.ink = 100; this.special = 0;
    this.dead = false; this.deadTimer = 0;
    this.onGround = false; this.diving = false; this.submerged = false;
    this.fireCd = 0; this.sinceFire = 9; this.sinceDamage = 9; this.invuln = 0;
    this.groundOwner = -1;
    this.airJumps = 1; this.coyote = 0; this.launched = false;
    this.buffs = { speed: 0, rapid: 0, infink: 0, shield: 0 };
    this.shieldHP = 0;
    this.damagers = new Map();
    this.streak = 0; this.multi = 0; this.multiT = 0;
    this.stats = { kills: 0, deaths: 0, painted: 0, assists: 0, breaks: 0, pickups: 0, bestStreak: 0 };
    this.anim = { phase: 0, squash: 0, squashV: 0, blink: 2 + Math.random() * 3, form: 0, t: Math.random() * 10, recoil: 0, flip: 0, trail: 0 };
    this.swimSfx = 0;

    const A = game.assets;
    this.root = new THREE.Group();
    this.pivot = new THREE.Group();
    this.root.add(this.pivot);
    this.flipper = new THREE.Group();   // rotates around the body center for double-jump flips
    this.flipper.position.y = 0.72;
    this.pivot.add(this.flipper);
    const g = A.makeGloop(team);
    this.model = g.group;
    this.model.position.y = -0.72;
    this.parts = g.parts;
    this.uniforms = g.uniforms;
    this.flipper.add(this.model);

    // shield bubble (power-up)
    this.bubble = new THREE.Mesh(new THREE.IcosahedronGeometry(0.95, 3), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uColor: { value: new THREE.Color('#5ff6ff') }, uT: { value: 0 }, uHit: { value: 0 } },
      vertexShader: `varying vec3 vN; varying vec3 vV; varying vec3 vP;
        void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); vN = normalize(normalMatrix*normal); vV = normalize(-mv.xyz); vP = position; gl_Position = projectionMatrix*mv; }`,
      fragmentShader: `varying vec3 vN; varying vec3 vV; varying vec3 vP; uniform vec3 uColor; uniform float uT; uniform float uHit;
        void main(){
          float fr = pow(1.0 - abs(dot(vN, vV)), 2.2);
          float hex = smoothstep(0.86, 1.0, abs(sin(vP.x*14.0 + uT*2.0) * sin(vP.y*14.0) * sin(vP.z*14.0 - uT)));
          float a = fr * 0.85 + hex * 0.25 + 0.04 + uHit * 0.6;
          gl_FragColor = vec4(uColor * a, a);
        }`,
    }));
    this.bubble.position.y = 0.72;
    this.bubble.visible = false;
    this.root.add(this.bubble);

    this.aim = new THREE.Group();
    this.aim.position.set(0.34, 0.58, 0.16);
    this.model.add(this.aim);
    this.blaster = A.makeGear('Blaster', team);
    this.blaster.position.set(0, 0, 0.14);
    this.aim.add(this.blaster);
    const hr = this.parts.HandR, hl = this.parts.HandL;
    if (hr) { this.aim.add(hr); hr.position.set(0, -0.13, -0.02); hr.rotation.set(0, 0, 0); }
    if (hl) { this.aim.add(hl); hl.position.set(-0.16, -0.06, 0.34); hl.rotation.set(0, 0, 0); }
    this.muzzle = new THREE.Object3D();
    this.muzzle.position.set(0, 0.0, 0.52);
    this.blaster.add(this.muzzle);

    this.blob = A.makeGear('Blob', team);
    this.blob.scale.setScalar(0.001);
    this.root.add(this.blob);

    // ground shadow-ish ripple ring when swimming
    const ringMat = new THREE.MeshBasicMaterial({ color: game.colors[team], transparent: true, opacity: 0, depthWrite: false });
    this.ripple = new THREE.Mesh(new THREE.RingGeometry(0.35, 0.5, 32).rotateX(-Math.PI / 2), ringMat);
    this.ripple.position.y = 0.04;
    this.root.add(this.ripple);

    this.root.traverse((o) => { if (o.isMesh) { o.castShadow = true; } });
    this.ripple.castShadow = false;
    game.scene.add(this.root);
  }

  get alive() { return !this.dead; }

  center(out = new THREE.Vector3()) {
    return out.set(this.pos.x, this.pos.y + (this.diving ? 0.2 : 0.72), this.pos.z);
  }
  eye(out = new THREE.Vector3()) {
    return out.set(this.pos.x, this.pos.y + 1.1, this.pos.z);
  }
  muzzleWorld(out = new THREE.Vector3()) {
    this.root.updateMatrixWorld(true);
    return this.muzzle.getWorldPosition(out);
  }
  hitRadius() { return this.diving ? 0.5 : 0.62; }

  spawnAt(p, yaw) {
    this.pos.copy(p);
    this.pos.y += 12 + this.index * 0.6;
    this.vel.set(0, -6, 0);
    this.yaw = yaw; this.pitch = 0;
    this.hp = TUNE.maxHP; this.ink = 100;
    this.dead = false; this.invuln = 2.2;
    this.diving = false;
    this.root.visible = true;
    this.anim.form = 0;
    this.superJump = true;
    this.launched = false;
    this.buffs.speed = this.buffs.rapid = this.buffs.infink = this.buffs.shield = 0;
    this.shieldHP = 0;
    this.damagers.clear();
    this.streak = 0;
  }

  damage(amount, attacker, kind = 'shot') {
    if (this.dead || this.invuln > 0) return false;
    if (attacker && attacker !== this) this.damagers.set(attacker, this.game.clock);
    if (this.shieldHP > 0) {
      const absorbed = Math.min(this.shieldHP, amount);
      this.shieldHP -= absorbed;
      amount -= absorbed;
      this.bubble.material.uniforms.uHit.value = 1;
      this.game.sfx('shieldhit', this.pos, 0.7);
      if (this.shieldHP <= 0) { this.buffs.shield = 0; this.game.sfx('crack', this.pos, 0.8); this.game.fx.burst(this.team, this.center(_v), 20, 6, 0.06, 1); }
      if (amount <= 0) return false;
    }
    this.hp -= amount;
    this.sinceDamage = 0;
    this.uniforms.uFlash.value = 0.9;
    this.lastAttacker = attacker;
    if (this.isPlayer) this.game.onPlayerHurt(amount);
    if (this.hp <= 0) { this.die(attacker, kind); return true; }
    return false;
  }

  die(killer, kind) {
    this.dead = true;
    this.hp = 0;
    this.deadTimer = 5;
    this.stats.deaths++;
    this.root.visible = false;
    this.game.onKill(this, killer, kind);
  }

  // input: {mx, mz (world move dir), yaw, pitch, fire, dive, jump, bomb, special, aimPoint}
  update(dt, input) {
    const G = this.game;
    if (this.dead) {
      this.deadTimer -= dt;
      if (this.deadTimer <= 0 && G.state === 'playing') G.respawn(this);
      return;
    }
    this.invuln = Math.max(0, this.invuln - dt);
    this.sinceDamage += dt;
    this.sinceFire += dt;
    this.fireCd -= dt;
    this.yaw = input.yaw; this.pitch = input.pitch;

    const A = G.arena;
    const groundH = A.groundUnder(this.pos.x, this.pos.z, TUNE.radius);
    this.onGround = this.pos.y <= groundH + 0.02 && this.vel.y <= 0.01;
    this.groundOwner = this.onGround ? G.paint.ownerAt(this.pos.x, this.pos.z) : -1;
    const inOwn = this.groundOwner === this.team;
    const inEnemy = this.groundOwner === 1 - this.team;

    // form change
    const wasDiving = this.diving;
    this.diving = !!input.dive && !this.superJump;
    if (this.diving !== wasDiving) {
      if (this.diving) G.sfx('dive', this.pos); else G.sfx('surface', this.pos);
      if (this.diving && this.onGround && inOwn) G.fx.burst(this.team, _v.copy(this.pos).setY(this.pos.y + 0.2), 8, 4, 0.08, 1.2);
    }
    this.submerged = this.diving && this.onGround && inOwn;

    // speed
    let speed;
    if (this.diving) speed = this.submerged ? TUNE.swim : (inEnemy ? 1.4 : TUNE.blobDry);
    else speed = inEnemy ? TUNE.enemyInk : (this.sinceFire < 0.2 ? TUNE.walkFiring : TUNE.walk);
    if (!this.onGround && this.diving) speed = Math.max(speed, TUNE.walk);   // keep momentum in air
    if (this.buffs.speed > 0) speed *= 1.32;

    const tx = input.mx * speed, tz = input.mz * speed;
    const accel = this.launched ? 0 : (this.onGround ? (this.submerged ? 38 : 30) : 9);
    const k = 1 - Math.exp(-accel * dt);
    this.vel.x += (tx - this.vel.x) * k;
    this.vel.z += (tz - this.vel.z) * k;

    // buffs tick down
    for (const b in this.buffs) if (this.buffs[b] > 0) this.buffs[b] = Math.max(0, this.buffs[b] - dt);
    if (this.buffs.shield <= 0) this.shieldHP = 0;

    // jump (+ coyote time) and double jump
    if (this.onGround) { this.coyote = TUNE.coyote; this.airJumps = 1; } else this.coyote -= dt;
    if (input.jump && !this.superJump && !this.launched) {
      if (this.onGround || this.coyote > 0) {
        this.vel.y = this.submerged ? TUNE.swimJump : TUNE.jump;
        this.onGround = false;
        this.coyote = 0;
        G.sfx('jump', this.pos, 0.6);
        if (this.submerged) G.fx.burst(this.team, _v.copy(this.pos).setY(this.pos.y + 0.1), 10, 5, 0.09, 1.5);
        this.anim.squashV += 6;
      } else if (this.airJumps > 0) {
        this.airJumps--;
        this.vel.y = TUNE.doubleJump;
        // little horizontal redirect toward the stick for air control
        if (input.mx || input.mz) { this.vel.x = input.mx * Math.max(speed, TUNE.walk); this.vel.z = input.mz * Math.max(speed, TUNE.walk); }
        this.anim.flip = 1;
        G.sfx('djump', this.pos, 0.7);
        G.fx.burst(this.team, _v.copy(this.pos).setY(this.pos.y + 0.05), 14, 4, 0.07, -0.2);
        G.rings.spawn(_v.copy(this.pos), G.colors[this.team], 1.1, 0.3);
      }
    }

    // gravity
    if (!this.onGround) this.vel.y -= TUNE.gravity * dt;
    else if (this.vel.y < 0) this.vel.y = 0;

    // horizontal move with axis-separated collision against the height field
    const r = TUNE.radius;
    const nx = this.pos.x + this.vel.x * dt;
    if (A.groundUnder(nx, this.pos.z, r) <= this.pos.y + TUNE.step) this.pos.x = nx; else this.vel.x = 0;
    const nz = this.pos.z + this.vel.z * dt;
    if (A.groundUnder(this.pos.x, nz, r) <= this.pos.y + TUNE.step) this.pos.z = nz; else this.vel.z = 0;

    // vertical
    const prevY = this.pos.y;
    this.pos.y += this.vel.y * dt;
    const gh = A.groundUnder(this.pos.x, this.pos.z, r);
    const wasGround = this.onGround;
    if (this.pos.y <= gh) {
      if (this.vel.y < -9) {
        this.anim.squashV -= Math.min(10, -this.vel.y * 0.5);
        if (this.superJump) {
          G.paint.splat(this.pos.x, this.pos.z, 2.6, this.team, gh);
          G.fx.burst(this.team, _v.copy(this.pos).setY(gh + 0.2), 26, 7, 0.12, 1.2);
          G.sfx('splat', this.pos, 1);
        }
      }
      this.superJump = false;
      if (this.launched) { this.launched = false; this.anim.squashV -= 6; }
      this.pos.y = gh;
      this.vel.y = 0;
      this.onGround = true;
    } else if (wasGround && this.vel.y <= 0 && prevY - gh < 0.45) {
      // stick to ramps / small drops
      this.pos.y = gh;
      this.onGround = true;
    }

    // enemy ink damage
    if (inEnemy && this.onGround && this.hp > 40) {
      this.hp = Math.max(40, this.hp - 14 * dt);
      this.sinceDamage = 0;
    }
    // regen
    if (this.sinceDamage > 1.6 && this.hp < TUNE.maxHP) this.hp = Math.min(TUNE.maxHP, this.hp + (this.submerged ? 70 : 22) * dt);
    if (this.submerged) this.ink = Math.min(100, this.ink + 36 * dt);
    else if (!this.diving && this.sinceFire > 0.6) this.ink = Math.min(100, this.ink + 8 * dt);
    if (this.buffs.infink > 0) this.ink = 100;

    // firing
    if (input.fire && !this.diving && !this.superJump && this.fireCd <= 0) {
      const rapid = this.buffs.rapid > 0;
      const cost = rapid ? TUNE.shotCost * 0.5 : TUNE.shotCost;
      if (this.ink >= cost) {
        this.fireCd = rapid ? TUNE.fireInterval * 0.5 : TUNE.fireInterval;
        this.sinceFire = 0;
        this.ink -= cost;
        G.fireBullet(this, input.aimPoint);
        this.anim.recoil = 1;
      } else if (this.isPlayer && this.fireCd < -0.2) {
        this.fireCd = 0.25; G.sfx('empty', this.pos); G.hud.flashLowInk();
      }
    }
    if (input.bomb && !this.superJump) {
      if (this.ink >= TUNE.bombCost) {
        this.ink -= TUNE.bombCost;
        this.sinceFire = 0;
        G.throwBomb(this, input.aimPoint);
      } else if (this.isPlayer) { G.sfx('empty', this.pos); G.hud.flashLowInk(); }
    }
    if (input.special && this.special >= TUNE.specialMax && !this.superJump) {
      this.special = 0;
      G.doSpecial(this);
    }

    // swim fx
    if (this.submerged) {
      const sp = Math.hypot(this.vel.x, this.vel.z);
      this.swimSfx -= dt * sp;
      if (this.swimSfx <= 0 && sp > 2) {
        this.swimSfx = 1.6;
        G.fx.burst(this.team, _v.copy(this.pos).setY(this.pos.y + 0.08), 3, 2.5, 0.06, 1.0, _v2.set(-this.vel.x, 0, -this.vel.z).normalize());
        if (this.isPlayer || Math.random() < 0.3) G.sfx('swim', this.pos, 0.5);
      }
    }

    this.animate(dt);
  }

  addSpecial(n) {
    if (this.dead) return;
    const before = this.special;
    this.special = Math.min(TUNE.specialMax, this.special + n);
    this.stats.painted += n;
    if (before < TUNE.specialMax && this.special >= TUNE.specialMax && this.isPlayer) this.game.sfx('ready', null, 1);
  }

  animate(dt) {
    const a = this.anim, P = this.parts;
    a.t += dt;
    this.root.position.copy(this.pos);
    this.root.rotation.y = this.yaw;

    // form blend
    const target = this.diving ? 1 : 0;
    a.form += (target - a.form) * (1 - Math.exp(-dt * 18));
    const human = 1 - a.form;
    this.pivot.visible = human > 0.02;
    this.pivot.scale.set(human * (1 + a.form * 0.5), human, human * (1 + a.form * 0.5));
    const bs = Math.max(0.001, a.form);
    const sp = Math.hypot(this.vel.x, this.vel.z);
    if (this.submerged) {
      this.blob.scale.set(bs * 1.05, bs * (0.35 + Math.min(sp, 10) * 0.025), bs * (1.0 + sp * 0.03));
      this.blob.position.y = -0.03;
      this.ripple.material.opacity = 0.5 + Math.sin(a.t * 8) * 0.2;
      const rs = 1 + (a.t * 2 % 1) * 0.8;
      this.ripple.scale.set(rs, 1, rs);
    } else {
      this.blob.scale.set(bs, bs * (1 + Math.sin(a.t * 10) * 0.08), bs);
      this.blob.position.y = 0;
      this.ripple.material.opacity *= 0.8;
    }
    // blob faces move dir
    if (sp > 0.5) this.blob.rotation.y = Math.atan2(this.vel.x, this.vel.z) - this.yaw;

    // squash spring
    a.squashV += (-a.squash * 120 - a.squashV * 12) * dt;
    a.squash += a.squashV * dt;
    const sq = THREE.MathUtils.clamp(a.squash * 0.06, -0.25, 0.25);
    this.model.scale.set(1 - sq * 0.6, 1 + sq, 1 - sq * 0.6);

    // locomotion
    const amp = Math.min(1, sp / TUNE.walk) * (this.onGround ? 1 : 0.2);
    a.phase += dt * (4 + sp * 1.6) * (amp > 0.05 ? 1 : 0);
    const s = Math.sin(a.phase), c = Math.cos(a.phase);
    const fl = P.FootL, fr = P.FootR;
    // local velocity
    const cy = Math.cos(this.yaw), sy = Math.sin(this.yaw);
    const fwd = this.vel.x * sy + this.vel.z * cy;
    const side = this.vel.x * cy - this.vel.z * sy;
    const dirF = sp > 0.1 ? fwd / sp : 0, dirS = sp > 0.1 ? side / sp : 0;
    if (fl) {
      fl.position.set(fl.userData.rest.x - dirS * s * 0.12 * amp, fl.userData.rest.y + Math.max(0, s) * 0.12 * amp, fl.userData.rest.z + dirF * s * 0.16 * amp);
      fl.rotation.x = dirF * s * 0.4 * amp;
    }
    if (fr) {
      fr.position.set(fr.userData.rest.x + dirS * s * 0.12 * amp, fr.userData.rest.y + Math.max(0, -s) * 0.12 * amp, fr.userData.rest.z - dirF * s * 0.16 * amp);
      fr.rotation.x = -dirF * s * 0.4 * amp;
    }
    if (!this.onGround) {
      if (fl) fl.position.y = fl.userData.rest.y - 0.05;
      if (fr) fr.position.y = fr.userData.rest.y + 0.04;
    }
    const bob = Math.abs(c) * 0.05 * amp + Math.sin(a.t * 2.2) * 0.012;
    if (P.Body) P.Body.position.y = P.Body.userData.rest.y + bob;
    if (P.Eyes) {
      P.Eyes.position.y = P.Eyes.userData.rest.y + bob;
      a.blink -= dt;
      let ey = 1;
      if (a.blink < 0.12) ey = Math.abs(a.blink - 0.06) / 0.06;
      if (a.blink < 0) a.blink = 2 + Math.random() * 4;
      P.Eyes.scale.y = Math.max(0.1, ey);
    }
    if (P.Tank) P.Tank.position.y = P.Tank.userData.rest.y + bob;
    if (P.TankInk) {
      P.TankInk.position.y = P.TankInk.userData.rest.y + bob;
      P.TankInk.scale.y = Math.max(0.02, this.ink / 100);
    }
    for (const [ear, sgn] of [[P.EarL, -1], [P.EarR, 1]]) {
      if (!ear) continue;
      ear.position.y = ear.userData.rest.y + bob;
      ear.rotation.x = Math.sin(a.t * 3 + sgn) * 0.08 + dirF * amp * 0.35 + THREE.MathUtils.clamp(this.vel.y * 0.04, -0.4, 0.4);
      ear.rotation.z = sgn * (Math.sin(a.t * 2.4 + sgn) * 0.08 - sq * 1.5) - dirS * amp * 0.25;
    }
    // lean
    this.pivot.rotation.x = dirF * amp * 0.12;
    this.pivot.rotation.z = -dirS * amp * 0.1;

    // aim
    a.recoil *= Math.exp(-dt * 18);
    this.aim.rotation.x = -this.pitch * 0.85;
    this.blaster.position.z = 0.14 - a.recoil * 0.06;

    // double-jump front flip around the body center
    if (a.flip > 0) {
      a.flip = Math.max(0, a.flip - dt / 0.42);
      const t = 1 - a.flip;
      this.flipper.rotation.x = t * t * (3 - 2 * t) * Math.PI * 2;
    } else this.flipper.rotation.x = 0;

    // power-up visuals
    const B = this.bubble;
    B.visible = this.shieldHP > 0 && !this.dead;
    if (B.visible) {
      const u = B.material.uniforms;
      u.uT.value += dt;
      u.uHit.value *= Math.exp(-dt * 8);
      const s = (this.diving ? 0.55 : 1) * (1 + Math.sin(a.t * 5) * 0.025 + u.uHit.value * 0.12);
      B.scale.setScalar(s);
      B.position.y = this.diving ? 0.25 : 0.72;
    }
    if (this.buffs.speed > 0 && sp > 2) {
      a.trail -= dt;
      if (a.trail <= 0) {
        a.trail = 0.035;
        this.game.fx.spawn(this.team, _v.set(this.pos.x + (Math.random() - 0.5) * 0.4, this.pos.y + 0.1 + Math.random() * 0.4, this.pos.z + (Math.random() - 0.5) * 0.4),
          _v2.set(-this.vel.x * 0.15, 0.6, -this.vel.z * 0.15), 0.07, 0.35);
      }
    }

    // hit flash
    this.uniforms.uFlash.value *= Math.exp(-dt * 14);
    if (this.buffs.rapid > 0) this.uniforms.uFlash.value = Math.max(this.uniforms.uFlash.value, 0.06 + Math.max(0, Math.sin(a.t * 12)) * 0.08);
    // invulnerable blink
    if (this.invuln > 0 && !this.superJump) this.pivot.visible = this.pivot.visible && (Math.floor(a.t * 14) % 2 === 0);
  }

  setVisible(v) { this.root.visible = v; }
}
