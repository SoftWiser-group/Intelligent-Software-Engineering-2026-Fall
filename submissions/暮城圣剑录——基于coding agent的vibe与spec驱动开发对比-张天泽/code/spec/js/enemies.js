// 4 类小怪 AI、碰撞、前摇、受击与掉币（EN-01 ~ EN-12, EW, ES, SW, SH, AS-05, AS-08, FX-08, FX-09, FX-12, 补充 4）
import { ENEMY_STATS, GRAVITY, MAX_FALL_SPEED } from './constants.js';
import { clamp, decay, hasLineOfSight, moveEntityWithSolids, randRange, rectOverlap } from './physics.js';

function createEnemyInstance(spawn, isArena, arenaId, frames, layer) {
  const key = spawn.type === 'walker' ? (spawn.variant || 'ghoul') : spawn.type;
  const st = ENEMY_STATS[key];
  const isFlying = st.type === 'swooper' || st.type === 'shooter';

  const root = new PIXI.Container();
  let shadow = null;
  if (st.shadowW > 0) {
    shadow = new PIXI.Graphics();
    shadow.beginFill(0x090512, st.shadowAlpha).drawEllipse(0, 1, st.shadowW * 0.5, st.shadowH * 0.5).endFill();
    root.addChild(shadow);
  }

  const sheetFrames = frames[st.sheet];
  const spr = new PIXI.Sprite(sheetFrames[0]);
  spr.anchor.set(st.anchorX, st.anchorY);
  root.addChild(spr);
  layer.addChild(root);

  const e = {
    id: Math.random(),
    type: st.type,
    variant: st.variant,
    stats: st,
    isFlying,
    isArena,
    arenaId,
    x: spawn.x,
    y: spawn.y,
    w: st.w,
    h: st.h,
    vx: 0,
    vy: 0,
    minX: spawn.minX ?? 0,
    maxX: spawn.maxX ?? 7600,
    anchorX: spawn.x,
    anchorY: spawn.y,
    hp: st.maxHp,
    maxHp: st.maxHp,
    facing: -1,
    patrolDir: -1,
    state: isFlying ? (st.type === 'swooper' ? 'hover' : 'float') : 'patrol',
    subMove: '',
    stateTimer: 0,
    cooldown: st.type === 'spitter' ? 1.0 : (st.type === 'shooter' ? 1.25 : 0.6),
    teleportCooldown: 0,
    hurtTintTimer: 0,
    tau: randRange(0, 6),
    animTime: 0,
    animKey: '',
    aimAngle: 0,
    dead: false,
    root,
    shadow,
    spr,
  };

  syncEnemyVisual(e, 0, frames);
  return e;
}

function getEnemyAnimSpec(e) {
  if (e.type === 'walker') {
    if (e.state === 'windup') {
      return e.subMove === 'slam'
        ? { sheet: e.stats.sheet, frames: [0, 1], fps: 8, loop: true, lean: -0.26, sx: 0.90, sy: 1.14, offsetX: -5 }
        : { sheet: e.stats.sheet, frames: [3, 4], fps: 9, loop: true, lean: -0.30, sx: 1.12, sy: 0.86, offsetX: -6 };
    }
    if (e.state === 'attack') {
      return e.subMove === 'slam'
        ? { sheet: e.stats.sheet, frames: [2, 5, 6], fps: 18, loop: true, lean: 0.28, sx: 1.18, sy: 0.88, offsetX: 8 }
        : { sheet: e.stats.sheet, frames: [0, 4, 5, 6], fps: 20, loop: true, lean: 0.32, sx: 1.22, sy: 0.92, offsetX: 6 };
    }
    if (e.state === 'recover') {
      return { sheet: e.stats.sheet, frames: [6, 7], fps: 5, loop: true };
    }
    return {
      sheet: e.stats.sheet,
      frames: [0, 1, 2, 3, 4, 5, 6, 7],
      fps: e.variant === 'ghoul' ? 11 : 10,
      loop: true,
    };
  }
  if (e.type === 'spitter') {
    if (e.state === 'windup') {
      return e.subMove === 'backstep'
        ? { sheet: 'enemy_wizard', frames: [6, 8, 9, 10], fps: 14, loop: true }
        : { sheet: 'enemy_wizard', frames: [5, 6, 7, 8, 9, 10], fps: 12, loop: true };
    }
    if (e.state === 'recover') {
      return { sheet: 'enemy_wizard', frames: [11, 12, 13, 14], fps: 13, loop: false };
    }
    return { sheet: 'enemy_wizard', frames: [0, 1, 2, 3, 4], fps: 7, loop: true };
  }
  if (e.type === 'swooper') {
    if (e.state === 'windup') return { sheet: 'enemy_skull', frames: [0, 1, 2, 7], fps: 16, loop: true };
    if (e.state === 'dive') return { sheet: 'enemy_skull', frames: [2, 3, 4, 5], fps: 18, loop: true };
    if (e.state === 'return') return { sheet: 'enemy_skull', frames: [0, 1, 2, 3, 4, 5, 6, 7], fps: 9, loop: true };
    if (e.state === 'stun') return { sheet: 'enemy_skull', frames: [4, 6], fps: 14, loop: true };
    return { sheet: 'enemy_skull', frames: [0, 1, 2, 3, 4, 5, 6, 7], fps: 11, loop: true, bobAmp: 4, bobFreq: 5 };
  }
  // shooter
  if (e.state === 'windup') return { sheet: 'enemy_ghost_shriek', frames: [0, 1, 2, 3], fps: 8, loop: true };
  if (e.state === 'recover') return { sheet: 'enemy_ghost_shriek', frames: [3, 2, 1], fps: 10, loop: false };
  return { sheet: 'enemy_ghost_idle', frames: [0, 1, 2, 3, 4, 5, 6], fps: 9, loop: true, bobAmp: 4.5, bobFreq: 4.2 };
}

function syncEnemyVisual(e, dt, frames) {
  const key = `${e.state}_${e.subMove}`;
  if (key !== e.animKey) {
    e.animKey = key;
    e.animTime = 0;
  } else {
    e.animTime += dt;
  }

  const spec = getEnemyAnimSpec(e);
  const sheetArr = frames[spec.sheet];
  const rawIdx = Math.floor(e.animTime * spec.fps);
  const fIdx = spec.loop ? rawIdx % spec.frames.length : Math.min(spec.frames.length - 1, rawIdx);
  e.spr.texture = sheetArr[spec.frames[fIdx]];

  const footOffsetY = e.isFlying ? 0 : e.h * 0.5;
  e.root.position.set(e.x + e.w * 0.5, e.y + e.h * 0.5 + footOffsetY);

  const sx = spec.sx ?? 1;
  const sy = spec.sy ?? 1;
  e.spr.scale.set(e.stats.baseScale * sx * e.facing * e.stats.origFacing, e.stats.baseScale * sy);
  e.spr.rotation = (spec.lean ?? 0) * e.facing;
  const bob = spec.bobAmp ? spec.bobAmp * Math.sin(e.animTime * spec.bobFreq) : 0;
  e.spr.position.set((spec.offsetX ?? 0) * e.facing, bob);

  // 染色优先级：受击 > 前摇闪烁（FX-08, EN-10）
  if (e.hurtTintTimer > 0) {
    e.spr.tint = 0xff9a9a;
  } else if (e.state === 'windup') {
    e.spr.tint = Math.floor(e.animTime * 22) % 2 === 0 ? 0xffe2b8 : 0xffffff;
  } else {
    e.spr.tint = 0xffffff;
  }
}

export class EnemyManager {
  constructor(frames, layer, vfx, audio, projectiles, coins) {
    this.frames = frames;
    this.layer = layer;
    this.vfx = vfx;
    this.audio = audio;
    this.projectiles = projectiles;
    this.coins = coins;
    this.list = [];
  }

  clearAll() {
    for (const e of this.list) {
      if (e.root.parent) e.root.parent.removeChild(e.root);
      e.root.destroy({ children: true });
    }
    this.list.length = 0;
  }

  spawnFieldEnemies(spawns) {
    // 清除旧野外小怪，重新刷出（EN-01, RS-01）
    for (let i = this.list.length - 1; i >= 0; i--) {
      if (!this.list[i].isArena) {
        const e = this.list[i];
        if (e.root.parent) e.root.parent.removeChild(e.root);
        e.root.destroy({ children: true });
        this.list.splice(i, 1);
      }
    }
    for (const sp of spawns) {
      this.list.push(createEnemyInstance(sp, false, null, this.frames, this.layer));
    }
  }

  clearArenaEnemies(arenaId) {
    for (let i = this.list.length - 1; i >= 0; i--) {
      if (this.list[i].isArena && (arenaId === undefined || this.list[i].arenaId === arenaId)) {
        const e = this.list[i];
        if (e.root.parent) e.root.parent.removeChild(e.root);
        e.root.destroy({ children: true });
        this.list.splice(i, 1);
      }
    }
  }

  spawnArenaWave(arenaId, waveSpawns) {
    for (const sp of waveSpawns) {
      this.list.push(createEnemyInstance(sp, true, arenaId, this.frames, this.layer));
    }
  }

  countArenaAlive(arenaId) {
    let n = 0;
    for (const e of this.list) {
      if (e.isArena && e.arenaId === arenaId && !e.dead) n++;
    }
    return n;
  }

  // EN-09 受击处理
  damageEnemy(e, dmg, player, solids) {
    e.hp -= dmg;
    e.hurtTintTimer = 0.14;
    const cx = e.x + e.w * 0.5;
    const cy = e.y + e.h * 0.5;
    const k = cx >= player.getCenterX() ? 1 : -1;
    e.vx += 145 * k;

    this.vfx.spawnFlash(cx, cy, 0xfff0b0, 96);
    this.vfx.spawnSparks(cx, cy, 9, 0xffd27a);

    if (e.hp <= 0) {
      e.dead = true;
      this.audio.play('enemy_death');
      // FX-09
      if (e.variant === 'skeleton' || e.type === 'shooter') {
        this.vfx.playAnim('fx_soul_death', cx, cy - 4, { tint: 0xd8c8ff });
      } else {
        this.vfx.playAnim('fx_enemy_death', cx, cy - 6);
      }
      this.vfx.spawnSparks(cx, cy, 10, 0xffd27a);
      this.vfx.spawnStoneChunks(cx, cy, 8);
      this.coins.spawnCoins(cx, cy, e.stats.coinCount, e.stats.coinValue);
      return true;
    }

    this.audio.play('hit');

    // SH-04 shooter 受击瞬移
    if (e.type === 'shooter' && e.teleportCooldown <= 0) {
      const offsets = [
        [95 * k, -35],
        [60 * k, -60],
        [-80 * k, -40],
        [0, -70],
      ];
      for (const [ox, oy] of offsets) {
        const nx = e.x + ox;
        const ny = e.y + oy;
        const nBox = { x: nx, y: ny, w: e.w, h: e.h };
        let blocked = false;
        for (let s = 0; s < solids.length; s++) {
          if (rectOverlap(nBox, solids[s])) {
            blocked = true;
            break;
          }
        }
        if (!blocked && hasLineOfSight(cx, cy, nx + e.w * 0.5, ny + e.h * 0.5, solids)) {
          this.vfx.playAnim('fx_ghost_vanish', cx, cy);
          e.x = nx;
          e.y = ny;
          this.vfx.playAnim('fx_ghost_appear', nx + e.w * 0.5, ny + e.h * 0.5);
          e.teleportCooldown = 2.4;
          break;
        }
      }
    }
    return false;
  }

  _enterWindup(e, subMove, dur) {
    e.state = 'windup';
    e.subMove = subMove;
    e.stateTimer = dur;
    this.audio.play('warn');
    const cx = e.x + e.w * 0.5;
    const cy = e.y + e.h * 0.5;
    this.vfx.spawnWarnFlash(cx + e.facing * 20, cy - 8, 0xff8038);
    this.vfx.spawnInhale(cx + e.facing * 22, cy - 4, 46, 6, 0xffb15a, 0.4);
  }

  update(dt, player, solids, allowDamagePlayer, onPlayerHit, triggerShake) {
    const pcx = player.getCenterX();
    const pcy = player.getCenterY();

    for (let i = this.list.length - 1; i >= 0; i--) {
      const e = this.list[i];
      if (e.dead) {
        if (e.root.parent) e.root.parent.removeChild(e.root);
        e.root.destroy({ children: true });
        this.list.splice(i, 1);
        continue;
      }

      // EN-02 距离 >= 1150px 不更新，但照常绘制
      if (Math.hypot(e.x - player.x, e.y - player.y) >= 1150) {
        continue;
      }

      e.tau += dt;
      if (e.hurtTintTimer > 0) e.hurtTintTimer = Math.max(0, e.hurtTintTimer - dt);
      if (e.teleportCooldown > 0) e.teleportCooldown = Math.max(0, e.teleportCooldown - dt);

      const cx = e.x + e.w * 0.5;
      const cy = e.y + e.h * 0.5;
      const dx = pcx - cx;
      const dy = pcy - cy;
      const hDist = Math.abs(dx);
      const vDist = Math.abs(dy);
      const dist = Math.hypot(dx, dy);
      const dirToPlayer = pcx >= cx ? 1 : -1;
      const canSee = dist < 560 ? hasLineOfSight(cx, cy, pcx, pcy, solids) : false;

      if (e.type !== 'walker') {
        e.facing = dirToPlayer; // EN-12
      }

      let attackHitbox = null;

      if (e.type === 'walker') {
        this._updateWalker(e, dt, dx, dy, hDist, vDist, dirToPlayer, canSee, triggerShake);
        if (e.state === 'attack') {
          attackHitbox = e.facing > 0
            ? { x: e.x + e.w - 4, y: e.y - 6, w: 52, h: e.h + 10 }
            : { x: e.x - 48, y: e.y - 6, w: 52, h: e.h + 10 };
        }
      } else if (e.type === 'spitter') {
        this._updateSpitter(e, dt, pcx, pcy, dist, canSee);
      } else if (e.type === 'swooper') {
        this._updateSwooper(e, dt, player, pcx, pcy, dist, canSee);
        if (e.state === 'dive') {
          attackHitbox = { x: e.x - 4, y: e.y - 4, w: e.w + 8, h: e.h + 8 };
        }
      } else if (e.type === 'shooter') {
        this._updateShooter(e, dt, pcx, pcy, dist, dirToPlayer, canSee);
      }

      // 物理与碰撞 EN-03, EN-04
      if (!e.isFlying) {
        e.vy = Math.min(MAX_FALL_SPEED, e.vy + GRAVITY * dt);
      }
      const prevVx = e.vx;
      const prevVy = e.vy;
      const hit = moveEntityWithSolids(e, e.vx, e.vy, dt, solids);

      if (e.type === 'swooper' && e.state === 'dive' && (hit.hitLeft || hit.hitRight || hit.hitTop || hit.hitBottom)) {
        // SW-04 撞墙晕眩
        e.state = 'stun';
        e.stateTimer = 0.6;
        e.cooldown = 1.4;
        e.vx = (hit.hitLeft || hit.hitRight) ? prevVx * -0.35 : prevVx * 0.4;
        e.vy = (hit.hitTop || hit.hitBottom) ? prevVy * -0.3 : prevVy * 0.3;
        this.audio.play('hit');
      } else {
        if (hit.hitLeft || hit.hitRight) {
          e.vx = 0;
          if (e.type === 'walker' && e.state === 'attack') {
            e.stateTimer = Math.min(e.stateTimer, 0.04); // EW-05
          } else if (!e.isFlying && e.state === 'patrol') {
            e.patrolDir = -e.patrolDir; // EN-04
          }
        }
        if (hit.hitTop || hit.hitBottom) {
          e.vy = 0;
        }
      }

      // 地面小怪活动范围限制 EN-04
      if (!e.isFlying) {
        if (e.x < e.minX) {
          e.x = e.minX;
          e.patrolDir = 1;
        } else if (e.x + e.w > e.maxX) {
          e.x = e.maxX - e.w;
          e.patrolDir = -1;
        }
      }

      // 结算对玩家伤害 EN-07（同帧攻击判定和身体接触只结算一次）
      if (allowDamagePlayer) {
        let hitPlayer = false;
        if (attackHitbox && rectOverlap(attackHitbox, player)) {
          hitPlayer = true;
        } else if (rectOverlap(e, player)) {
          hitPlayer = true;
        }
        if (hitPlayer) {
          onPlayerHit(1, e.x + e.w * 0.5, e.y + e.h * 0.5);
        }
      }

      syncEnemyVisual(e, dt, this.frames);
    }

    // EN-11 飞行小怪间距推开
    const flyers = this.list.filter((e) => e.isFlying && !e.dead);
    for (let i = 0; i < flyers.length; i++) {
      for (let j = i + 1; j < flyers.length; j++) {
        const a = flyers[i];
        const b = flyers[j];
        const dx = (b.x + b.w * 0.5) - (a.x + a.w * 0.5);
        const dy = (b.y + b.h * 0.5) - (a.y + a.h * 0.5);
        const d = Math.hypot(dx, dy);
        if (d < 40) {
          const nx = d > 1e-4 ? dx / d : 1;
          const ny = d > 1e-4 ? dy / d : 0;
          const push = (40 - d) * 0.5;
          this._tryShift(a, -nx * push, -ny * push, solids);
          this._tryShift(b, nx * push, ny * push, solids);
        }
      }
    }
  }

  _tryShift(e, dx, dy, solids) {
    const test = { x: e.x + dx, y: e.y + dy, w: e.w, h: e.h };
    for (let s = 0; s < solids.length; s++) {
      if (rectOverlap(test, solids[s])) return;
    }
    e.x = test.x;
    e.y = test.y;
  }

  _updateWalker(e, dt, dx, dy, hDist, vDist, dirToPlayer, canSee, triggerShake) {
    if (e.cooldown > 0) e.cooldown = Math.max(0, e.cooldown - dt);

    if (e.state === 'patrol') {
      const seesTarget = hDist < 300 && vDist < 110 && canSee;
      if (seesTarget) {
        e.patrolDir = dirToPlayer;
        e.facing = dirToPlayer;
      } else {
        e.facing = e.patrolDir;
      }
      const targetSpd = seesTarget ? 150 : 88;
      e.vx += (e.patrolDir * targetSpd - e.vx) * Math.min(1, 10 * dt);

      if (seesTarget && hDist < 185 && e.cooldown <= 0) {
        e.facing = dirToPlayer;
        const sub = hDist > 105 ? 'uppercut' : 'slam';
        e.vx = -e.facing * 55;
        this._enterWindup(e, sub, sub === 'slam' ? 0.5 : 0.44);
      }
    } else if (e.state === 'windup') {
      e.vx = decay(e.vx, 0.84, dt);
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        e.state = 'attack';
        e.stateTimer = 0.22;
        if (e.subMove === 'slam') {
          e.vx = e.facing * 350;
          this.audio.play('slam');
          triggerShake(4, 0.12);
        } else {
          e.vx = e.facing * 430;
          this.audio.play('slash');
          if (dy < -40) e.vy = -310;
        }
      }
    } else if (e.state === 'attack') {
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        e.vx = 0;
        e.state = 'recover';
        e.stateTimer = 0.6;
      }
    } else if (e.state === 'recover') {
      e.vx = decay(e.vx, 0.82, dt);
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        e.state = 'patrol';
        e.cooldown = 0.7;
      }
    }
  }

  _updateSpitter(e, dt, pcx, pcy, dist, canSee) {
    if (e.state === 'patrol') {
      if (e.cooldown > 0) e.cooldown = Math.max(0, e.cooldown - dt);
      e.vx += (e.patrolDir * 52 - e.vx) * Math.min(1, 8 * dt);
      if (dist < 480 && canSee && e.cooldown <= 0) {
        const sub = dist < 165 ? 'backstep' : 'volley';
        this._enterWindup(e, sub, sub === 'backstep' ? 0.38 : 0.56);
      }
    } else if (e.state === 'windup') {
      e.vx = decay(e.vx, 0.85, dt);
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        const sx = e.x + e.w * 0.5 + e.facing * 18;
        const sy = e.y + e.h * 0.5 - 16;
        this.audio.play('shoot');
        if (e.subMove === 'backstep') {
          e.vx = -e.facing * 270;
          e.vy = -300;
          const ang = Math.atan2(pcy - sy, pcx - sx);
          this.projectiles.spawn({
            kind: 'enemy',
            styleKey: 'spitter_direct',
            x: sx,
            y: sy,
            vx: Math.cos(ang) * 355,
            vy: Math.sin(ang) * 355,
            radius: 8,
            gravity: 0,
            damage: 1,
            parryable: true,
          });
        } else {
          // ES-05 抛射齐射
          const ddx = pcx - sx;
          const ddy = pcy - sy;
          const T = clamp(Math.abs(ddx) / 230, 0.55, 1.25);
          const vxM = ddx / T;
          const vyM = (ddy - 310 * T * T) / T;
          const mults = [0.78, 1.0, 1.22];
          for (const m of mults) {
            this.projectiles.spawn({
              kind: 'enemy',
              styleKey: 'spitter_lob',
              x: sx,
              y: sy,
              vx: vxM * m,
              vy: Math.min(-180, vyM) * (0.92 + 0.08 * m),
              radius: 8,
              gravity: 620,
              damage: 1,
              parryable: true,
            });
          }
        }
        e.state = 'recover';
        e.stateTimer = 0.45;
        e.cooldown = 1.85;
      }
    } else if (e.state === 'recover') {
      e.vx = decay(e.vx, 0.9, dt);
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        e.state = 'patrol';
      }
    }
  }

  _updateSwooper(e, dt, player, pcx, pcy, dist, canSee) {
    if (e.cooldown > 0 && e.state === 'hover') e.cooldown = Math.max(0, e.cooldown - dt);

    if (e.state === 'hover') {
      const tx = e.anchorX + 75 * Math.sin(1.9 * e.tau);
      const ty = e.anchorY + 22 * Math.cos(2.6 * e.tau);
      e.vx = (tx - e.x) * 3.5;
      e.vy = (ty - e.y) * 3.5;

      if (dist < 360 && e.cooldown <= 0 && canSee) {
        e.vx = -e.facing * 50;
        e.vy = -80;
        this._enterWindup(e, 'dive', 0.5);
      }
    } else if (e.state === 'windup') {
      e.vx = decay(e.vx, 0.9, dt);
      e.vy = decay(e.vy, 0.9, dt);
      const aimX = pcx + player.vx * 0.18;
      const aimY = pcy + Math.min(0, player.vy) * 0.08;
      e.aimAngle = Math.atan2(aimY - (e.y + e.h * 0.5), aimX - (e.x + e.w * 0.5));
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        if (!canSee) {
          // 补充 4：取消俯冲后 0.4s 返回，冷却保持 0
          e.state = 'return';
          e.stateTimer = 0.4;
        } else {
          e.state = 'dive';
          e.stateTimer = 0.62;
          e.vx = Math.cos(e.aimAngle) * 420;
          e.vy = Math.sin(e.aimAngle) * 420;
          this.audio.play('slash');
        }
      }
    } else if (e.state === 'dive') {
      e.vy -= 520 * dt;
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        e.state = 'return';
        e.stateTimer = 0.72;
        e.cooldown = 1.1;
      }
    } else if (e.state === 'stun') {
      e.vx = decay(e.vx, 0.88, dt);
      e.vy = Math.min(260, e.vy + 600 * dt);
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        e.state = 'return';
        e.stateTimer = 0.8;
      }
    } else if (e.state === 'return') {
      e.vx = (e.anchorX - e.x) * 2.5;
      e.vy = (e.anchorY - e.y) * 2.5;
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        e.state = 'hover';
      }
    }
  }

  _updateShooter(e, dt, pcx, pcy, dist, dirToPlayer, canSee) {
    // SH-01 漂浮在所有状态下都进行（锚点始终为出生点）
    let tx = e.anchorX + 42 * Math.sin(1.4 * e.tau);
    const ty = e.anchorY + 20 * Math.cos(2.1 * e.tau);
    if (dist < 185) {
      tx = e.x + e.w * 0.5 - dirToPlayer * 100 - e.w * 0.5;
    }
    const alpha = Math.min(1, 6 * dt);
    e.vx += ((tx - e.x) * 2.5 - e.vx) * alpha;
    e.vy += ((ty - e.y) * 2.5 - e.vy) * alpha;

    if (e.state === 'float') {
      if (e.cooldown > 0) e.cooldown = Math.max(0, e.cooldown - dt);
      if (dist < 490 && e.cooldown <= 0 && canSee) {
        this._enterWindup(e, 'shriek', 0.6);
      }
    } else if (e.state === 'windup') {
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        if (canSee) {
          const sx = e.x + e.w * 0.5;
          const sy = e.y + e.h * 0.5 - 10;
          const baseAng = Math.atan2(pcy - sy, pcx - sx);
          this.audio.play('shoot');
          for (const off of [-0.22, 0, 0.22]) {
            const a = baseAng + off;
            this.projectiles.spawn({
              kind: 'enemy',
              styleKey: 'shooter',
              x: sx,
              y: sy,
              vx: Math.cos(a) * 295,
              vy: Math.sin(a) * 295,
              radius: 7,
              gravity: 0,
              damage: 1,
              parryable: true,
            });
          }
        }
        e.state = 'recover';
        e.stateTimer = 0.55;
        e.cooldown = 2.25;
      }
    } else if (e.state === 'recover') {
      e.stateTimer -= dt;
      if (e.stateTimer <= 0) {
        e.state = 'float';
      }
    }
  }
}
