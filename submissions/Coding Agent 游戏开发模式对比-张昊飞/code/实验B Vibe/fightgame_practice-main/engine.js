/* Pure simulation: browser-independent, measured in world pixels and seconds. */
(function (root) {
  'use strict';
  const WIDTH = 1440, HEIGHT = 880, CELL = 20;
  const WAVES = Object.freeze([
    Object.freeze({ count: 6, hpMultiplier: 1, speedMultiplier: 1, damageMultiplier: 1, spawnInterval: .5, shotCooldown: 1.65, shotCount: 1 }),
    Object.freeze({ count: 10, hpMultiplier: 1.5, speedMultiplier: 1.15, damageMultiplier: 1.2, spawnInterval: .4, shotCooldown: 1.45, shotCount: 3 }),
    Object.freeze({ count: 14, hpMultiplier: 2, speedMultiplier: 1.3, damageMultiplier: 1.4, spawnInterval: .3, shotCooldown: 1.25, shotCount: 3 })
  ]);
  const WALLS = Object.freeze([
    { x: 564, y: 286, w: 312, h: 80 },
    { x: 400, y: 390, w: 80, h: 100 },
    { x: 960, y: 390, w: 80, h: 100 },
    { x: 564, y: 514, w: 312, h: 80 }
  ].map(Object.freeze));
  const ACTIONS = Object.freeze({
    melee: Object.freeze({ cooldown: .34, cost: 0, color: '#9de7cf', label:'弧光斩', description:'三段连击 · 无消耗' }),
    ranged: Object.freeze({ cooldown: .32, cost: 0, color: '#98c8ee', label:'星芒弹', description:'定向飞弹 · 无消耗' }),
    spin: Object.freeze({ cooldown: 4, cost: 30, color: '#b7a2f3', label:'回旋刃风', description:'环形范围伤害 · 4s' }),
    nova: Object.freeze({ cooldown: 6, cost: 45, color: '#edc793', label:'湮灭光束', description:'穿透重击 · 6s' })
  });
  const TYPES = Object.freeze({
    melee: Object.freeze({ label: '近战怪', r: 17, hp: 58, speed: 150, damage: 12, score: 100, color: '#b7a2f3' }),
    ranged: Object.freeze({ label: '远程怪', r: 18, hp: 76, speed: 110, damage: 14, score: 160, color: '#cf91bd' })
  });
  const ENEMY_AI = Object.freeze({ sightRange: 900, loseSightRange: 1050, minRange: 190, maxRange: 280,
    shotRange: 600, shotCooldown: 1.65, shotSpeed: 310, shotSpread: .18, healRate: .2, homeRadius: 4 });
  const BOSS = Object.freeze({ label: '裂界守卫', r: 30, hp: 1200, speed: 190,
    damage: 18, score: 1500, color: '#edab85' });
  const BOSS_SKILLS = Object.freeze({
    slam: Object.freeze({ label: '裂地震击', windup: .9, radius: 155, damage: 26, recovery: 4 }),
    barrage: Object.freeze({ label: '星陨弹幕', windup: .8, count: 12, speed: 275, damage: 12, recovery: 3.6 }),
    charge: Object.freeze({ label: '裂界突进', windup: .75, speed: 800, duration: .85, damage: 24, recovery: 2.4 })
  });
  const HEALTH_PACK = Object.freeze({ dropChance: .36, heal: 16, r: 12, life: 18 });
  const COMBAT = Object.freeze({ comboWindow: 1.1, comboDamage: Object.freeze([34, 40, 58]),
    killEnergy: 8, dodgeEnergy: 12, dodgeCooldownRefund: .6, rangedWindup: .5 });
  const BOSS_RAGE = Object.freeze({ threshold: .5, speedMultiplier: 1.3, recoveryMultiplier: .6,
    bulletCount: 20, bulletSpeed: 335, barrageDelay:.65,
    chargeFollowupWindup:.65, slamRadius:185, echoDelay:.85, echoRadius:100, echoDamage:22 });
  const HEROES = Object.freeze({
    wanderer: Object.freeze({ label:'逐光者', role:'均衡剑士', symbol:'✧', color:'#9de7cf', hp:100, speed:245,
      summary:'近战连击、范围斩击与穿透光束，攻守均衡。', comboDamage:COMBAT.comboDamage, actions:ACTIONS }),
    frost: Object.freeze({ label:'霜语者', role:'冰霜术师', symbol:'❄', color:'#a4dcff', hp:90, speed:235,
      summary:'冰锤定点重击、分裂晶核、持续寒霜领域；生命较低。',
      actions:Object.freeze({
        melee:Object.freeze({ cooldown:.8, cost:0, color:'#a4dcff', label:'凝霜冰锤', description:'前摇重击 · 短暂冻结 · 0.8s' }),
        ranged:Object.freeze({ cooldown:.65, cost:0, color:'#a4dcff', label:'碎霜晶核', description:'20 伤害 · 分裂冰片各 6' }),
        spin:Object.freeze({ cooldown:6, cost:35, color:'#a4dcff', label:'寒霜领域', description:'持续 3s · 脉冲积寒冻结 · 6s' }),
        nova:Object.freeze({ cooldown:7, cost:45, color:'#c4baff', label:'冰晶扇', description:'5 发 × 32 伤害 · 7s' })
      }) })
  });
  const FROST = Object.freeze({ slowDuration:1.4, rangedSlowDuration:.6, fieldSlowDuration:.8, speedMultiplier:.7,
    bossSpeedMultiplier:.85, fanCount:5, fanSpread:.16,
    hammerWindup:.24, hammerOffset:80, hammerRadius:54, hammerDamage:52, hammerFreeze:.35, hammerMoveMultiplier:.65,
    crystalSpeed:460, crystalSplitTime:.6, crystalDamage:20, shardCount:3, shardSpread:.45, shardSpeed:580, shardDamage:6,
    fieldDuration:3, fieldRadius:125, fieldInterval:.5, fieldDamage:12, fieldFreeze:.6, fieldFreezeHits:3 });
  const TUTORIAL_STEPS = Object.freeze([
    Object.freeze({ title:'移动练习', hint:'使用 WASD / 方向键或触屏摇杆，移动到绿色光圈。', action:null }),
    Object.freeze({ title:'近战普攻', hint:'靠近训练木桩，按 J 或鼠标左键命中它。', action:'melee' }),
    Object.freeze({ title:'远程普攻', hint:'按 K 或鼠标右键，发射星芒弹命中训练木桩。', action:'ranged' }),
    Object.freeze({ title:'近战技能', hint:'靠近训练木桩，按 Q 释放回旋刃风命中它。', action:'spin' }),
    Object.freeze({ title:'远程技能', hint:'按 E 释放湮灭光束，命中训练木桩。', action:'nova' })
  ]);
  const clamp = (v, min, max) => Math.max(min, Math.min(max, v));
  const distance = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
  const circleRect = (x, y, r, rect) =>
    Math.hypot(x - clamp(x, rect.x, rect.x + rect.w), y - clamp(y, rect.y, rect.y + rect.h)) < r;
  const angleDelta = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b));

  // Liang-Barsky clipping against an expanded rectangle; includes touching an edge.
  function segmentRect(x1, y1, x2, y2, rect, pad = 0) {
    const dx = x2 - x1, dy = y2 - y1;
    let lo = 0, hi = 1;
    const p = [-dx, dx, -dy, dy];
    const q = [x1 - rect.x + pad, rect.x + rect.w + pad - x1,
      y1 - rect.y + pad, rect.y + rect.h + pad - y1];
    for (let i = 0; i < 4; i++) {
      if (p[i] === 0) { if (q[i] < 0) return false; }
      else {
        const t = q[i] / p[i];
        if (p[i] < 0) lo = Math.max(lo, t);
        else hi = Math.min(hi, t);
        if (lo > hi) return false;
      }
    }
    return true;
  }

  class Arena {
    constructor(random = Math.random) {
      this.random = random;
      this.onEvent = () => {};
      this.nextId = 1;
      this.navigation = new Map();
      this.heroId = 'wanderer';
      this.reset();
    }

    get hero() { return HEROES[this.heroId]; }
    get actions() { return this.hero.actions; }
    selectHero(id) {
      if (this.state !== 'ready' || !HEROES[id]) return false;
      this.heroId = id; this.reset(); return true;
    }

    reset() {
      this.state = 'ready';
      this.player = { x: 720, y: 708, r: 18, hp: this.hero.hp, maxHp: this.hero.hp, energy: 100, angle: -Math.PI / 2,
        invulnerable: 0, dashTime: 0, dashCooldown: 0, dashX: 0, dashY: -1, vx: 0, vy: 0 };
      this.enemies = [];
      this.projectiles = [];
      this.drops = [];
      this.spawnQueue = [];
      this.cooldowns = { melee: 0, ranged: 0, spin: 0, nova: 0 };
      this.combo = { step: 0, remaining: 0 };
      this.meleeCast = null;
      this.frostField = null;
      this.dodgeRewarded = false;
      this.wave = 0;
      this.phase = 'waves';
      this.boss = null;
      this.tutorial = null;
      this.score = 0;
      this.kills = 0;
      this.elapsed = 0;
      this.betweenWaves = 0;
      this.nextId = 1;
      this.lastNotice = -10;
    }

    start() { this.reset(); this.state = 'running'; this.startWave(); }
    startTutorial() {
      this.reset(); this.state = 'running'; this.phase = 'tutorial';
      this.player.x = 320; this.player.y = 700; this.player.angle = 0;
      this.tutorial = { step:0, pending:false, done:false, transition:0, inputLock:0, targetId:null, goal:null };
      this.setTutorialStep(0);
    }
    setTutorialStep(index) {
      const tutorial = this.tutorial;
      this.enemies = []; this.projectiles = []; this.drops = [];
      tutorial.pending = false; tutorial.transition = 0; tutorial.inputLock = .15;
      tutorial.goal = null; tutorial.targetId = null;
      this.player.hp = this.player.maxHp; this.player.energy = 100;
      this.player.dashTime = 0; this.player.dashCooldown = 0;
      this.combo = { step: 0, remaining: 0 }; this.dodgeRewarded = false;
      this.meleeCast = null;
      this.frostField = null;
      for (const name of Object.keys(this.cooldowns)) this.cooldowns[name] = 0;
      if (index >= TUTORIAL_STEPS.length) {
        tutorial.done = true; this.pause(); this.emit('tutorialComplete'); return;
      }
      tutorial.step = index;
      if (index === 0) tutorial.goal = { x:520, y:700, r:34 };
      else {
        const ranged = ['ranged','nova'].includes(TUTORIAL_STEPS[index].action);
        let point = null;
        for (const range of ranged ? [330,260,180,120,80] : [90,70,50]) {
          for (const angle of [0,Math.PI,-Math.PI/2,Math.PI/2,Math.PI/4,-Math.PI/4,Math.PI*.75,-Math.PI*.75]) {
            const candidate = { x:this.player.x+Math.cos(angle)*range, y:this.player.y+Math.sin(angle)*range };
            if (!this.blocked(candidate.x,candidate.y,22) && this.clearLine(this.player,candidate,14)) {
              point = candidate; break;
            }
          }
          if (point) break;
        }
        // A fallback remains hittable even if the player stands in a narrow corner.
        point = point || { x:this.player.x,y:this.player.y };
        const dummy = { ...point, type:'dummy', r:22, hp:180, maxHp:180, speed:0, damage:0, score:0,
          color:'#e7c48c', id:this.nextId++, angle:0, phase:0, state:'training', hit:0,
          knockX:0, knockY:0, cooldown:0, pathTimer:0, path:[] };
        this.enemies.push(dummy); tutorial.targetId = dummy.id;
        this.emit('spawn', { ...point,color:dummy.color });
      }
      this.emit('tutorialStep', { index });
    }
    completeTutorialStep() {
      const tutorial = this.tutorial;
      if (!tutorial || tutorial.done || tutorial.pending) return;
      tutorial.pending = true; tutorial.transition = .7;
      this.emit('tutorialSuccess', { index:tutorial.step });
    }
    updateTutorial(dt) {
      const tutorial = this.tutorial;
      tutorial.inputLock = Math.max(0,tutorial.inputLock-dt);
      if (tutorial.pending) {
        tutorial.transition = Math.max(0,tutorial.transition-dt);
        if (tutorial.transition <= 0) this.setTutorialStep(tutorial.step+1);
      } else if (tutorial.goal && distance(this.player,tutorial.goal) < tutorial.goal.r) this.completeTutorialStep();
    }
    pause() {
      if (this.state !== 'running') return false;
      this.state = 'paused';
      return true;
    }
    resume() {
      if (this.state !== 'paused' || this.phase === 'tutorial' && this.tutorial.done) return false;
      this.state = 'running';
      return true;
    }
    emit(type, data = {}) { this.onEvent({ type, ...data }); }
    blocked(x, y, r = 18) {
      return x - r < 54 || x + r > WIDTH - 54 || y - r < 54 || y + r > HEIGHT - 54 ||
        WALLS.some(wall => circleRect(x, y, r + .1, wall));
    }
    clearLine(a, b, radius = 0) {
      return !WALLS.some(w => segmentRect(a.x, a.y, b.x, b.y, w, radius));
    }

    move(body, vx, vy, dt) {
      const dx = vx * dt, dy = vy * dt;
      // Substeps also protect dashes against tunnelling through cover.
      const steps = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 7));
      for (let i = 0; i < steps; i++) {
        if (!this.blocked(body.x + dx / steps, body.y, body.r)) body.x += dx / steps;
        if (!this.blocked(body.x, body.y + dy / steps, body.r)) body.y += dy / steps;
      }
    }

    startWave() {
      if (this.state !== 'running' || this.phase !== 'waves' || this.wave >= WAVES.length ||
        this.spawnQueue.length || this.enemies.some(enemy => enemy.hp > 0)) return false;
      this.wave++;
      this.betweenWaves = 0;
      const { count, hpMultiplier, spawnInterval } = WAVES[this.wave - 1];
      const maxSpawnDistance = ENEMY_AI.sightRange - 60;
      for (let i = 0; i < count; i++) {
        let x, y;
        for (let attempts = 0; attempts < 20; attempts++) {
          const edge = Math.floor(this.random() * 4), offset = this.random();
          x = edge < 2 ? 100 + offset * (WIDTH - 200) : edge === 2 ? 100 : WIDTH - 100;
          y = edge >= 2 ? 100 + offset * (HEIGHT - 200) : edge === 0 ? 100 : HEIGHT - 100;
          const d = distance({ x, y }, this.player);
          if (d > 300 && d <= maxSpawnDistance) break;
        }
        // Spawn safely away, but inside detection range, even near map corners.
        const d = distance({ x, y }, this.player);
        if (d <= 300 || d > maxSpawnDistance) {
          const candidates = [
            { x: 100, y: clamp(this.player.y, 100, HEIGHT - 100) },
            { x: WIDTH - 100, y: clamp(this.player.y, 100, HEIGHT - 100) },
            { x: clamp(this.player.x, 100, WIDTH - 100), y: 100 },
            { x: clamp(this.player.x, 100, WIDTH - 100), y: HEIGHT - 100 }
          ].filter(point => distance(point, this.player) > 300 && distance(point, this.player) <= maxSpawnDistance);
          const fallback = candidates[Math.floor(this.random() * candidates.length)];
          x = fallback.x; y = fallback.y;
        }
        const type = i % 3 === 2 ? 'ranged' : 'melee';
        this.spawnQueue.push({ x, y, type, delay: .9 + i * spawnInterval });
      }
      this.emit('wave', { wave: this.wave, count, hpMultiplier });
      return true;
    }

    startBoss() {
      if (this.state !== 'running' || this.phase !== 'waves' || this.wave !== WAVES.length ||
        this.boss || this.spawnQueue.length || this.enemies.some(enemy => enemy.hp > 0)) return false;
      const positions = [{ x: 720, y: 150 }, { x: 150, y: 150 }, { x: 1290, y: 150 },
        { x: 150, y: 730 }, { x: 1290, y: 730 }];
      positions.sort((a, b) => distance(b, this.player) - distance(a, this.player));
      const { x, y } = positions[0];
      this.boss = { ...BOSS, x, y, type: 'boss', id: this.nextId++, maxHp: BOSS.hp,
        spawnX: x, spawnY: y, state: 'combat', angle: 0, hit: 0, cooldown: 1,
        path: [], pathTimer: 0, knockX: 0, knockY: 0, phase: 0,
        skillCooldown: 1.8, nextSkill: 'barrage', cast: null, charge: null, pending:[], enraged: false };
      this.enemies.push(this.boss);
      this.phase = 'boss'; this.betweenWaves = 0;
      this.emit('bossSpawn', { x, y, label: BOSS.label });
      return true;
    }

    fireBossBarrage(origin) {
      for(let i=0;i<origin.count;i++) {
        const angle=origin.angle+i*Math.PI*2/origin.count;
        this.projectiles.push({x:origin.x,y:origin.y,vx:Math.cos(angle)*origin.speed,vy:Math.sin(angle)*origin.speed,
          r:8,life:4,enemy:true,damage:BOSS_SKILLS.barrage.damage,color:BOSS.color,hitIds:new Set()});
      }
    }

    queueBossAttack(boss, attack) {
      boss.pending.push({...attack,duration:attack.delay,remaining:attack.delay});
      this.emit('bossFollowup',{name:attack.name,x:attack.x,y:attack.y});
    }

    updateBossPending(boss, dt) {
      for(const attack of boss.pending) {
        attack.remaining=Math.max(0,attack.remaining-dt);
        if(attack.remaining>0)continue;
        this.emit('bossSkill',{name:attack.name,x:attack.x,y:attack.y,radius:attack.radius});
        if(attack.name==='barrage')this.fireBossBarrage(attack);
        else if(distance(attack,this.player)<attack.radius+this.player.r && this.clearLine(attack,this.player))this.hitPlayer(attack.damage);
        if(this.state!=='running')return;
      }
      boss.pending=boss.pending.filter(attack=>attack.remaining>0);
    }

    beginBossChargeFollowup(boss) {
      const angle=Math.atan2(this.player.y+this.player.vy*.25-boss.y,this.player.x+this.player.vx*.25-boss.x);
      boss.cast={name:'charge',x:boss.x,y:boss.y,angle,enraged:true,chain:2,followups:0,
        duration:BOSS_RAGE.chargeFollowupWindup,remaining:BOSS_RAGE.chargeFollowupWindup};
      this.emit('bossCast',{name:'charge',enraged:true,chain:2});
    }

    updateBoss(boss, dt) {
      this.updateBossPending(boss,dt);
      if(this.state!=='running')return;
      boss.skillCooldown = Math.max(0, boss.skillCooldown - dt);
      if (boss.charge) {
        const charge = boss.charge, skill = BOSS_SKILLS.charge;
        const travel = skill.speed * Math.min(dt, charge.remaining);
        const steps = Math.max(1, Math.ceil(travel / 6));
        for (let i = 0; i < steps; i++) {
          const x = boss.x + Math.cos(charge.angle) * travel / steps;
          const y = boss.y + Math.sin(charge.angle) * travel / steps;
          if (this.blocked(x,y,boss.r)) { charge.remaining = 0; break; }
          boss.x = x; boss.y = y;
          if (distance(boss,this.player) < boss.r+this.player.r+6 && this.clearLine(boss,this.player)) this.hitPlayer(skill.damage);
          if (this.state !== 'running') return;
        }
        charge.remaining = Math.max(0,charge.remaining-dt);
        if (!charge.remaining) {
          boss.charge = null;
          if(charge.followups>0)this.beginBossChargeFollowup(boss);
          else boss.skillCooldown = skill.recovery * (charge.enraged ? BOSS_RAGE.recoveryMultiplier : 1);
        }
        return;
      }
      if (boss.cast) {
        const cast = boss.cast;
        cast.remaining = Math.max(0, cast.remaining - dt);
        if (cast.remaining <= 0) {
          const skill = BOSS_SKILLS[cast.name];
          boss.cast = null; boss.skillCooldown = skill.recovery * (cast.enraged ? BOSS_RAGE.recoveryMultiplier : 1);
          this.emit('bossSkill', { name: cast.name, x: cast.x, y: cast.y, radius: cast.radius || skill.radius });
          if (cast.name === 'slam') {
            if(cast.enraged)this.queueBossAttack(boss,{name:'echo',x:this.player.x,y:this.player.y,
              radius:BOSS_RAGE.echoRadius,damage:BOSS_RAGE.echoDamage,delay:BOSS_RAGE.echoDelay});
            if (distance(cast, this.player) < cast.radius + this.player.r && this.clearLine(cast, this.player))
              this.hitPlayer(skill.damage);
          } else if (cast.name === 'charge') {
            boss.charge = { angle:cast.angle, remaining:skill.duration, enraged:cast.enraged,followups:cast.followups||0,chain:cast.chain||1 };
            boss.angle = cast.angle;
          } else {
            this.fireBossBarrage(cast);
            if(cast.enraged)this.queueBossAttack(boss,{name:'barrage',x:cast.x,y:cast.y,
              angle:cast.angle+Math.PI/cast.count,count:cast.count,speed:cast.speed,delay:BOSS_RAGE.barrageDelay});
          }
        }
        return;
      }
      boss.angle = Math.atan2(this.player.y - boss.y, this.player.x - boss.x);
      if (boss.skillCooldown <= 0) {
        // Replace an out-of-range slam with a gap closer instead of attacking empty ground.
        const name = boss.nextSkill === 'slam' && distance(boss,this.player)>300 ? 'charge' : boss.nextSkill;
        const skill = BOSS_SKILLS[name];
        const lead = name === 'charge' ? .35 : 0;
        const angle = Math.atan2(this.player.y + this.player.vy*lead - boss.y, this.player.x + this.player.vx*lead - boss.x);
        boss.cast = { name, x: boss.x, y: boss.y, angle,
          duration: skill.windup, remaining: skill.windup, enraged: boss.enraged,
          radius:boss.enraged?BOSS_RAGE.slamRadius:BOSS_SKILLS.slam.radius,
          chain:1,followups:boss.enraged&&name==='charge'?1:0,
          count: boss.enraged ? BOSS_RAGE.bulletCount : BOSS_SKILLS.barrage.count,
          speed: boss.enraged ? BOSS_RAGE.bulletSpeed : BOSS_SKILLS.barrage.speed };
        boss.nextSkill = name === 'barrage' ? 'charge' : name === 'charge' ? 'slam' : 'barrage';
        this.emit('bossCast', { name,enraged:boss.enraged,chain:1 });
        return;
      }
      const d = distance(boss, this.player);
      if (d > boss.r + this.player.r + 3) {
        const velocity = this.enemyVelocity(boss, this.player, dt);
        this.move(boss, velocity.x, velocity.y, dt);
      }
      if (distance(boss, this.player) < boss.r + this.player.r + 7 &&
        this.clearLine(boss, this.player) && boss.cooldown <= 0) {
        this.hitPlayer(boss.damage); boss.cooldown = 1;
      }
    }

    finish(won) {
      if (this.state !== 'running') return false;
      won = Boolean(won && this.player.hp > 0);
      if (won) this.score += Math.ceil(this.player.hp) * 10;
      this.state = won ? 'won' : 'dead';
      this.projectiles = [];
      this.meleeCast = null;
      this.frostField = null;
      if (this.boss) { this.boss.cast = null; this.boss.charge = null; this.boss.pending=[]; }
      this.emit('end', { won });
      return true;
    }

    addEnemy(x, y, type = 'melee') {
      const config = TYPES[type];
      const wave = WAVES[clamp(this.wave - 1, 0, WAVES.length - 1)];
      const { hpMultiplier } = wave;
      const enemy = { ...config, x, y, type, maxHp: config.hp, id: this.nextId++,
        spawnX: x, spawnY: y, state: 'idle', sightRange: ENEMY_AI.sightRange,
        loseSightRange: ENEMY_AI.loseSightRange,
        hp: Math.ceil(config.hp * hpMultiplier), speed:config.speed*wave.speedMultiplier,
        damage:Math.ceil(config.damage*wave.damageMultiplier),
        shotCooldown:wave.shotCooldown, shotCount:wave.shotCount, angle: 0, hit: 0,
        cooldown: .5 + this.random(), path: [], pathTimer: 0, knockX: 0, knockY: 0,
        phase: this.random() * Math.PI * 2, shotCast: null };
      enemy.maxHp = enemy.hp;
      this.enemies.push(enemy);
      this.emit('spawn', { x, y, color: config.color });
      return enemy;
    }

    setEnemyState(enemy, state) {
      if (enemy.state === state) return;
      enemy.state = state;
      enemy.path = [];
      enemy.pathTimer = 0;
      if (state !== 'combat') enemy.shotCast = null;
    }

    // Pursuit and return-to-spawn share the same obstacle-aware navigation.
    enemyVelocity(enemy, destination, dt) {
      let target = destination;
      if (!this.clearLine(enemy, destination, enemy.r + 2)) {
        if (enemy.pathTimer <= 0) {
          enemy.path = this.findPath(enemy, destination);
          enemy.pathTimer = .55 + this.random() * .2;
        }
        while (enemy.path.length > 1 && this.clearLine(enemy, enemy.path[1], enemy.r + 2)) enemy.path.shift();
        while (enemy.path.length && distance(enemy, enemy.path[0]) < 13) enemy.path.shift();
        target = enemy.path[0] || enemy;
      }
      const d = distance(enemy, target);
      if (d < .01) return { x: 0, y: 0 };
      const speed = Math.min(this.movementSpeed(enemy), d / dt);
      return { x: (target.x - enemy.x) / d * speed, y: (target.y - enemy.y) / d * speed };
    }

    retreatVelocity(enemy) {
      const away = enemy.angle + Math.PI;
      // When backed against cover, try a diagonal or a side step.
      for (const offset of [0, Math.PI / 4, -Math.PI / 4, Math.PI / 2, -Math.PI / 2]) {
        const speed = this.movementSpeed(enemy);
        const x = Math.cos(away + offset) * speed, y = Math.sin(away + offset) * speed;
        if (!this.blocked(enemy.x + x * .25, enemy.y + y * .25, enemy.r)) return { x, y };
      }
      return { x: 0, y: 0 };
    }

    movementSpeed(enemy) {
      return enemy.speed * (enemy.slowTime > 0 ? enemy.type === 'boss' ? FROST.bossSpeedMultiplier : FROST.speedMultiplier : 1);
    }

    getGrid(radius) {
      if (this.navigation.has(radius)) return this.navigation.get(radius);
      const cols = WIDTH / CELL, rows = HEIGHT / CELL, grid = [];
      for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
        const px = x * CELL + CELL / 2, py = y * CELL + CELL / 2;
        // Use the same conservative expanded rectangles as path-edge visibility.
        // A rounded-corner cell must not become an isolated, unreachable start node.
        grid[y * cols + x] = !this.blocked(px, py, radius + 2) &&
          !WALLS.some(wall => segmentRect(px, py, px, py, wall, radius + 2));
      }
      this.navigation.set(radius, grid);
      return grid;
    }

    findPath(from, to) {
      const cols = WIDTH / CELL, rows = HEIGHT / CELL, grid = this.getGrid(from.r);
      let sx = Math.floor(from.x / CELL), sy = Math.floor(from.y / CELL);
      let tx = Math.floor(to.x / CELL), ty = Math.floor(to.y / CELL);
      const nearest = (x, y) => {
        if (grid[y * cols + x]) return [x, y];
        for (let ring = 1; ring < 5; ring++) {
          for (let dy = -ring; dy <= ring; dy++) for (let dx = -ring; dx <= ring; dx++) {
            const nx = x + dx, ny = y + dy;
            if (nx >= 0 && ny >= 0 && nx < cols && ny < rows && grid[ny * cols + nx]) return [nx, ny];
          }
        }
        return [x, y];
      };
      [sx, sy] = nearest(sx, sy); [tx, ty] = nearest(tx, ty);
      const start = sy * cols + sx, goal = ty * cols + tx;
      const open = [start], parents = new Map(), g = new Map([[start, 0]]);
      const closed = new Set();
      const heuristic = n => Math.hypot(n % cols - tx, Math.floor(n / cols) - ty);
      while (open.length) {
        let best = 0;
        for (let i = 1; i < open.length; i++)
          if (g.get(open[i]) + heuristic(open[i]) < g.get(open[best]) + heuristic(open[best])) best = i;
        const current = open.splice(best, 1)[0];
        if (current === goal) {
          const path = [];
          let n = current;
          while (n !== start) {
            path.unshift({ x: (n % cols) * CELL + CELL / 2, y: Math.floor(n / cols) * CELL + CELL / 2 });
            n = parents.get(n);
          }
          return path;
        }
        closed.add(current);
        const cx = current % cols, cy = Math.floor(current / cols);
        for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
          if (!dx && !dy) continue;
          const nx = cx + dx, ny = cy + dy, next = ny * cols + nx;
          if (nx < 0 || ny < 0 || nx >= cols || ny >= rows || !grid[next] || closed.has(next)) continue;
          if (dx && dy && (!grid[cy * cols + nx] || !grid[ny * cols + cx])) continue;
          // Every path edge must be traversable by this actual enemy radius.
          if (!this.clearLine({ x: cx * CELL + CELL / 2, y: cy * CELL + CELL / 2 },
            { x: nx * CELL + CELL / 2, y: ny * CELL + CELL / 2 }, from.r + 1)) continue;
          const cost = g.get(current) + (dx && dy ? Math.SQRT2 : 1);
          if (cost >= (g.get(next) ?? Infinity)) continue;
          g.set(next, cost); parents.set(next, current);
          if (!open.includes(next)) open.push(next);
        }
      }
      return [];
    }

    aim(controls) {
      if (this.meleeCast) { this.player.angle=this.meleeCast.angle; return; }
      if (controls.hasAim) {
        this.player.angle = Math.atan2(controls.aimY - this.player.y, controls.aimX - this.player.x);
      } else {
        let target = null, best = Infinity;
        for (const enemy of this.enemies) {
          const d = distance(enemy, this.player);
          if (enemy.hp > 0 && d < best && this.clearLine(this.player, enemy)) { target = enemy; best = d; }
        }
        if (target) this.player.angle = Math.atan2(target.y - this.player.y, target.x - this.player.x);
        else if (controls.moveX || controls.moveY) this.player.angle = Math.atan2(controls.moveY, controls.moveX);
      }
    }

    action(name, notify = true) {
      if (this.state !== 'running' || !this.actions[name] || this.cooldowns[name] > 0 || this.meleeCast) return false;
      if (this.phase === 'tutorial' && (this.tutorial.pending || this.tutorial.done || this.tutorial.inputLock > 0)) return false;
      const p = this.player, config = this.actions[name], frost = this.heroId === 'frost';
      if (p.energy < config.cost) {
        if (notify && this.elapsed - this.lastNotice > 1) {
          this.emit('notice', { text: `能量不足，需要 ${config.cost} 点能量` }); this.lastNotice = this.elapsed;
        }
        return false;
      }
      p.energy -= config.cost;
      this.cooldowns[name] = config.cooldown;
      // Every input source goes through this shared basic-attack recovery window.
      if (name === 'melee' || name === 'ranged') {
        this.cooldowns.melee = config.cooldown;
        this.cooldowns.ranged = config.cooldown;
      }
      const comboStep = name === 'melee' && !frost ? this.combo.step % 3 + 1 : 0;
      if (name === 'ranged') this.combo = { step: 0, remaining: 0 };
      this.emit('attack', { name, x: p.x, y: p.y, angle: p.angle, color: config.color, comboStep, frost, hammer:frost&&name==='melee' });
      if (frost && name === 'melee') {
        const target = { x:p.x, y:p.y };
        // Clip the impact centre against cover; both sight lines also gate damage.
        for (let d=4;d<=FROST.hammerOffset;d+=4) {
          const x=p.x+Math.cos(p.angle)*d,y=p.y+Math.sin(p.angle)*d;
          if (this.blocked(x,y,3)) break;
          target.x=x;target.y=y;
        }
        this.meleeCast = { origin:{x:p.x,y:p.y}, ...target, angle:p.angle, remaining:FROST.hammerWindup };
        this.combo = { step:0, remaining:0 };
        return true;
      }
      if (frost && name === 'spin') {
        this.frostField = { x:p.x, y:p.y, remaining:FROST.fieldDuration, pulseIn:FROST.fieldInterval, pulses:0, hits:new Map() };
        return true;
      }
      if (name === 'melee' || name === 'spin') {
        const finisher = comboStep === 3;
        const radius = name === 'spin' ? 148 : finisher ? 118 : 100;
        let connected = false;
        for (const enemy of this.enemies) {
          const d = distance(p, enemy), delta = angleDelta(Math.atan2(enemy.y - p.y, enemy.x - p.x), p.angle);
          if (enemy.hp > 0 && d < radius + enemy.r && (name === 'spin' || Math.abs(delta) < 1.03) && this.clearLine(p, enemy)) {
            connected = true;
            this.hitEnemy(enemy, name === 'spin' ? 80 : this.hero.comboDamage[comboStep - 1], name === 'spin' || finisher ? 310 : 165, name);
          }
        }
        if (name === 'melee') {
          this.combo = connected ? { step: comboStep, remaining: COMBAT.comboWindow } : { step: 0, remaining: 0 };
          if (connected && finisher) this.emit('finisher', { x:p.x, y:p.y });
        }
      } else {
        const nova = name === 'nova';
        const count = frost && nova ? FROST.fanCount : 1;
        // Spawn at the centre so even a wall immediately in front blocks the shot.
        for (let i=0;i<count;i++) {
          const angle=p.angle+(i-(count-1)/2)*FROST.fanSpread, speed=frost?nova?740:FROST.crystalSpeed:nova?890:680;
          this.projectiles.push({ x: p.x, y: p.y, vx: Math.cos(angle)*speed, vy:Math.sin(angle)*speed,
            r: frost ? nova?7:10 : nova ? 13 : 5, life:frost?1.2:nova?1.45:1.3,
            damage:frost?nova?32:FROST.crystalDamage:nova?110:26, enemy:false, nova:nova&&!frost, frost,
            crystal:frost&&!nova, splitTime:frost&&!nova?FROST.crystalSplitTime:0,
            color:config.color, source:name, hitIds:new Set() });
        }
      }
      return true;
    }

    updateMeleeCast(dt) {
      if (!this.meleeCast) return;
      const cast=this.meleeCast;
      cast.remaining=Math.max(0,cast.remaining-dt);
      if(cast.remaining>0)return;
      this.meleeCast=null;
      this.emit('frostHammer',{x:cast.x,y:cast.y,radius:FROST.hammerRadius,angle:cast.angle});
      for(const enemy of this.enemies) {
        if(enemy.hp>0 && distance(cast,enemy)<FROST.hammerRadius+enemy.r &&
          this.clearLine(cast.origin,enemy) && this.clearLine(cast,enemy))
          this.hitEnemy(enemy,FROST.hammerDamage,0,'melee');
        if(this.state!=='running')return;
      }
    }

    splitCrystal(shot, targetId = null) {
      this.emit('crystalSplit',{x:shot.x,y:shot.y,angle:Math.atan2(shot.vy,shot.vx)});
      const shards=[];
      for(let i=0;i<FROST.shardCount;i++) {
        const angle=Math.atan2(shot.vy,shot.vx)+(i-(FROST.shardCount-1)/2)*FROST.shardSpread;
        shards.push({x:shot.x,y:shot.y,vx:Math.cos(angle)*FROST.shardSpeed,vy:Math.sin(angle)*FROST.shardSpeed,
          r:4,life:.7,damage:FROST.shardDamage,enemy:false,nova:false,frost:true,shard:true,
          color:'#c7eeff',source:'ranged',hitIds:new Set(targetId===null?[]:[targetId])});
      }
      return shards;
    }

    updateFrostField(dt) {
      const field=this.frostField;
      if(!field)return;
      field.x=this.player.x;field.y=this.player.y;
      field.pulseIn-=Math.min(dt,field.remaining);
      field.remaining=Math.max(0,field.remaining-dt);
      while(field.pulseIn<=1e-8 && field.pulses<FROST.fieldDuration/FROST.fieldInterval) {
        field.pulseIn+=FROST.fieldInterval;field.pulses++;
        this.emit('frostPulse',{x:field.x,y:field.y,radius:FROST.fieldRadius,pulse:field.pulses});
        for(const enemy of this.enemies) {
          if(enemy.hp<=0 || distance(field,enemy)>=FROST.fieldRadius+enemy.r || !this.clearLine(field,enemy))continue;
          const count=(field.hits.get(enemy.id)||0)+1;field.hits.set(enemy.id,count);
          this.hitEnemy(enemy,FROST.fieldDamage,0,'spin');
          if(this.state!=='running')return;
          if(enemy.hp>0 && enemy.type!=='boss' && enemy.type!=='dummy' && count%FROST.fieldFreezeHits===0) {
            enemy.freezeTime=Math.max(enemy.freezeTime||0,FROST.fieldFreeze);
            enemy.knockX=0;enemy.knockY=0;
          }
        }
      }
      if(field.remaining<=1e-8)this.frostField=null;
    }

    dash(x, y) {
      const p = this.player;
      if (this.state !== 'running' || p.dashCooldown > 0) return false;
      const length = Math.hypot(x, y);
      this.meleeCast = null;
      p.dashX = length ? x / length : Math.cos(p.angle);
      p.dashY = length ? y / length : Math.sin(p.angle);
      p.dashTime = .17; p.dashCooldown = 1.6; p.invulnerable = .25;
      this.dodgeRewarded = false;
      this.emit('dash', { x: p.x, y: p.y });
      return true;
    }

    hitEnemy(enemy, damage, knock = 0, source = null) {
      if (enemy.hp <= 0 || this.state !== 'running') return;
      enemy.hp = enemy.type === 'dummy' ? Math.max(1,enemy.hp-damage) : enemy.hp-damage;
      enemy.hit = .14;
      const angle = Math.atan2(enemy.y - this.player.y, enemy.x - this.player.x);
      enemy.knockX = Math.cos(angle) * knock; enemy.knockY = Math.sin(angle) * knock;
      this.emit('hit', { x: enemy.x, y: enemy.y, r: enemy.r, damage, color: enemy.color });
      if (enemy.type === 'dummy') {
        if (this.phase === 'tutorial' && enemy.id === this.tutorial.targetId &&
          source === TUTORIAL_STEPS[this.tutorial.step].action) this.completeTutorialStep();
        return;
      }
      if (enemy.hp > 0 && this.heroId === 'frost' && this.actions[source]) {
        const duration=source==='spin'?FROST.fieldSlowDuration:source==='ranged'?FROST.rangedSlowDuration:FROST.slowDuration;
        enemy.slowTime = Math.max(enemy.slowTime || 0,duration);
        if (source === 'melee' && enemy.type !== 'boss') {
          enemy.freezeTime = Math.max(enemy.freezeTime || 0,FROST.hammerFreeze);
          enemy.knockX = 0; enemy.knockY = 0;
        }
      }
      if (enemy.type === 'boss' && enemy.hp > 0 && !enemy.enraged && enemy.hp <= enemy.maxHp * BOSS_RAGE.threshold) {
        enemy.enraged = true; enemy.speed = BOSS.speed * BOSS_RAGE.speedMultiplier;
        if (!enemy.cast) enemy.skillCooldown = Math.min(enemy.skillCooldown, .9);
        this.emit('bossRage', { x:enemy.x, y:enemy.y });
      }
      if (enemy.hp <= 0) {
        this.kills++; this.score += enemy.score;
        const previousEnergy = this.player.energy;
        if (enemy.type !== 'boss') this.player.energy = Math.min(100, this.player.energy + COMBAT.killEnergy);
        this.emit('kill', { x: enemy.x, y: enemy.y, color: enemy.color, energyRestored: this.player.energy - previousEnergy });
        if (enemy.type === 'boss') {
          this.enemies = this.enemies.filter(target => target.hp > 0);
          this.finish(true);
        }
        else if (this.random() < HEALTH_PACK.dropChance)
          this.drops.push({ type: 'health', x: enemy.x, y: enemy.y, r: HEALTH_PACK.r,
            heal: HEALTH_PACK.heal, life: HEALTH_PACK.life, phase: this.random() * 6 });
      }
    }

    hitPlayer(damage) {
      const p = this.player;
      if (this.state !== 'running' || this.phase === 'tutorial') return;
      if (p.invulnerable > 0) {
        if (p.dashTime > 0 && !this.dodgeRewarded) {
          this.dodgeRewarded = true;
          const previousEnergy = p.energy;
          p.energy = Math.min(100, p.energy + COMBAT.dodgeEnergy);
          p.dashCooldown = Math.max(0, p.dashCooldown - COMBAT.dodgeCooldownRefund);
          this.emit('perfectDodge', { x:p.x, y:p.y, r:p.r, energyRestored:p.energy-previousEnergy });
        }
        return;
      }
      p.hp = Math.max(0, p.hp - damage); p.invulnerable = .65;
      this.meleeCast = null;
      this.emit('hurt', { x: p.x, y: p.y, r: p.r, damage });
      if (p.hp <= 0) this.finish(false);
    }

    update(dt, controls = {}) {
      if (this.state !== 'running') return;
      if (this.player.hp <= 0) { this.finish(false); return; }
      const p = this.player;
      this.elapsed += dt;
      this.combo.remaining = Math.max(0, this.combo.remaining - dt);
      if (!this.combo.remaining) this.combo.step = 0;
      p.invulnerable = Math.max(0, p.invulnerable - dt);
      p.dashCooldown = Math.max(0, p.dashCooldown - dt);
      p.energy = Math.min(100, p.energy + dt * 8);
      for (const name of Object.keys(this.cooldowns)) this.cooldowns[name] = Math.max(0, this.cooldowns[name] - dt);
      const mx = controls.moveX || 0, my = controls.moveY || 0, magnitude = Math.hypot(mx, my);
      const previousX = p.x, previousY = p.y;
      this.aim(controls);
      if (controls.dash) this.dash(mx, my);
      if (p.dashTime > 0) {
        this.move(p, p.dashX * 820, p.dashY * 820, Math.min(dt, p.dashTime));
        p.dashTime = Math.max(0, p.dashTime - dt);
      } else {
        const speed=this.hero.speed*(this.meleeCast?FROST.hammerMoveMultiplier:1);
        this.move(p, mx / Math.max(1, magnitude) * speed, my / Math.max(1, magnitude) * speed, dt);
      }
      p.vx = dt > 0 ? (p.x-previousX)/dt : 0; p.vy = dt > 0 ? (p.y-previousY)/dt : 0;
      this.updateMeleeCast(dt);
      if(this.state!=='running')return;
      if (controls.actions) for (const name of controls.actions) this.action(name, false);
      if (this.state !== 'running') return;

      for (const spawn of this.spawnQueue) {
        spawn.delay -= dt;
        if (spawn.delay <= 0) this.addEnemy(spawn.x, spawn.y, spawn.type);
      }
      this.spawnQueue = this.spawnQueue.filter(s => s.delay > 0);

      this.updateFrostField(dt);
      if(this.state!=='running')return;

      for (const enemy of this.enemies) {
        if (enemy.hp <= 0) continue;
        if (enemy.slowTime) enemy.slowTime = Math.max(0,enemy.slowTime-dt);
        if (enemy.freezeTime) enemy.freezeTime = Math.max(0,enemy.freezeTime-dt);
        if (enemy.freezeTime > 0) { enemy.hit = Math.max(0,enemy.hit-dt); continue; }
        enemy.hit = Math.max(0, enemy.hit - dt); enemy.cooldown -= dt;
        enemy.pathTimer -= dt;
        if (enemy.type === 'dummy') continue;
        if (enemy.type === 'boss') {
          this.updateBoss(enemy, dt);
          if (this.state !== 'running') return;
          continue;
        }
        const d = distance(enemy, p);
        const home = { x: enemy.spawnX, y: enemy.spawnY };
        const inSight = d <= (enemy.state === 'combat' ? enemy.loseSightRange : enemy.sightRange);
        if (inSight) {
          this.setEnemyState(enemy, 'combat');
        } else if (distance(enemy, home) <= ENEMY_AI.homeRadius && this.clearLine(enemy, home, enemy.r)) {
          enemy.x = home.x; enemy.y = home.y;
          enemy.knockX = 0; enemy.knockY = 0;
          this.setEnemyState(enemy, enemy.hp < enemy.maxHp ? 'healing' : 'idle');
        } else {
          this.setEnemyState(enemy, 'returning');
        }

        let velocity = { x: 0, y: 0 };
        if (enemy.state === 'returning') {
          velocity = this.enemyVelocity(enemy, home, dt);
          enemy.angle = Math.atan2(home.y - enemy.y, home.x - enemy.x);
        } else if (enemy.state === 'healing') {
          enemy.hp = Math.min(enemy.maxHp, enemy.hp + enemy.maxHp * ENEMY_AI.healRate * dt);
          if (enemy.hp >= enemy.maxHp) this.setEnemyState(enemy, 'idle');
        } else if (enemy.state === 'combat') {
          enemy.angle = Math.atan2(p.y - enemy.y, p.x - enemy.x);
          const line = this.clearLine(enemy, p, enemy.r + 2);
          if (enemy.type === 'melee' || d > ENEMY_AI.maxRange || !line) {
            let destination = p;
            if (enemy.type === 'melee' && d > 100 && d < 450 && line) {
              const intercept = { x:p.x+p.vx*.35, y:p.y+p.vy*.35 };
              if (!this.blocked(intercept.x,intercept.y,enemy.r) && this.clearLine(enemy,intercept,enemy.r+2)) destination=intercept;
            }
            velocity = this.enemyVelocity(enemy, destination, dt);
          } else if (d < ENEMY_AI.minRange) {
            velocity = this.retreatVelocity(enemy);
          }
          for (const other of this.enemies) {
            if (other === enemy || other.hp <= 0) continue;
            const od = distance(enemy, other), min = enemy.r + other.r + 7;
            if (od > 0 && od < min) {
              velocity.x += (enemy.x - other.x) / od * (min - od) * 3.5;
              velocity.y += (enemy.y - other.y) / od * (min - od) * 3.5;
            }
          }
          if (d > 0 && d < enemy.r + p.r + 2) {
            velocity.x -= Math.cos(enemy.angle) * 80;
            velocity.y -= Math.sin(enemy.angle) * 80;
          }
        }
        // Commit to the indicated aim while charging, giving the player time to sidestep.
        if (enemy.shotCast) { velocity = { x:0, y:0 }; enemy.angle = enemy.shotCast.angle; }
        this.move(enemy, velocity.x + enemy.knockX, velocity.y + enemy.knockY, dt);
        enemy.knockX *= Math.exp(-12 * dt); enemy.knockY *= Math.exp(-12 * dt);
        if (enemy.state === 'combat') {
          const attackDistance = distance(enemy, p);
          if (enemy.type === 'melee' && attackDistance < enemy.r + p.r + 7 &&
            this.clearLine(enemy, p) && enemy.cooldown <= 0) {
            this.hitPlayer(enemy.damage); enemy.cooldown = .9;
          } else if (enemy.type === 'ranged') {
            if (enemy.shotCast) {
              enemy.shotCast.remaining = Math.max(0, enemy.shotCast.remaining - dt);
              if (enemy.shotCast.remaining <= 0) {
                for (let i = 0; i < enemy.shotCount; i++) {
                  const angle = enemy.shotCast.angle + (i-(enemy.shotCount-1)/2)*ENEMY_AI.shotSpread;
                  this.projectiles.push({ x: enemy.x, y: enemy.y, vx: Math.cos(angle) * ENEMY_AI.shotSpeed,
                    vy: Math.sin(angle) * ENEMY_AI.shotSpeed, r: 7, life: 3, enemy: true, damage: enemy.damage,
                    color: enemy.color, hitIds: new Set() });
                }
                enemy.shotCast = null;
                enemy.cooldown = enemy.shotCooldown;
                this.emit('enemyShot', { x: enemy.x, y: enemy.y });
              }
            } else if (attackDistance < ENEMY_AI.shotRange && this.clearLine(enemy, p, 7) && enemy.cooldown <= 0) {
              enemy.shotCast = { angle: Math.atan2(p.y - enemy.y, p.x - enemy.x), remaining: COMBAT.rangedWindup };
            }
          }
        }
        if (this.state !== 'running') return;
      }
      this.enemies = this.enemies.filter(e => e.hp > 0);

      const splitShards=[];
      for (const shot of this.projectiles) {
        shot.life -= dt;
        if(shot.crystal)shot.splitTime-=dt;
        const count = Math.max(1, Math.ceil(Math.hypot(shot.vx, shot.vy) * dt / 5));
        for (let i = 0; i < count && shot.life > 0; i++) {
          shot.x += shot.vx * dt / count; shot.y += shot.vy * dt / count;
          if (this.blocked(shot.x, shot.y, shot.r)) {
            shot.life = 0; this.emit('impact', { x: shot.x, y: shot.y, color: shot.color }); break;
          }
          if (shot.enemy) {
            if (distance(shot, p) < shot.r + p.r) { this.hitPlayer(shot.damage); shot.life = 0; }
            if (this.state !== 'running') return;
          } else for (const enemy of this.enemies) {
            if (enemy.hp <= 0 || shot.hitIds.has(enemy.id)) continue;
            if (distance(shot, enemy) < shot.r + enemy.r) {
              this.hitEnemy(enemy, shot.damage, shot.nova ? 240 : 35, shot.source);
              if (this.state !== 'running') return;
              if(shot.crystal)splitShards.push(...this.splitCrystal(shot,enemy.id));
              shot.hitIds.add(enemy.id);
              if (!shot.nova) { shot.life = 0; break; }
            }
          }
        }
        if(shot.life>0 && shot.crystal && shot.splitTime<=0) {
          shot.life=0;splitShards.push(...this.splitCrystal(shot));
        }
      }
      this.projectiles = this.projectiles.filter(s => s.life > 0).concat(splitShards);
      this.enemies = this.enemies.filter(e => e.hp > 0);
      for (const drop of this.drops) {
        drop.life -= dt;
        if (drop.life > 0 && p.hp < p.maxHp && distance(drop, p) < p.r + drop.r && this.clearLine(p, drop)) {
          const amount = Math.min(drop.heal, p.maxHp - p.hp);
          p.hp += amount; drop.life = 0;
          this.emit('heal', { x: p.x, y: p.y, r: p.r, amount });
        }
      }
      this.drops = this.drops.filter(d => d.life > 0);

      if (this.phase === 'tutorial') { this.updateTutorial(dt); return; }

      if (this.state === 'running' && this.phase === 'waves' && !this.enemies.length && !this.spawnQueue.length) {
        if (!this.betweenWaves) {
          this.betweenWaves = 3;
          // A cleared wave is a safe breather, without lingering enemy bullets.
          this.projectiles = this.projectiles.filter(shot => !shot.enemy);
          this.combo = { step: 0, remaining: 0 };
          p.hp = Math.min(p.maxHp, p.hp + 12); p.energy = Math.min(100, p.energy + 25);
          this.emit('waveClear', { wave: this.wave, nextBoss: this.wave === WAVES.length });
        } else {
          this.betweenWaves = Math.max(.0001, this.betweenWaves - dt);
          if (this.betweenWaves <= .0001) {
            if (this.wave === WAVES.length) this.startBoss();
            else this.startWave();
          }
        }
      }
    }
  }
  const api = { Arena, WIDTH, HEIGHT, WAVES, WALLS, ACTIONS, HEROES, FROST, TYPES, ENEMY_AI, BOSS, BOSS_SKILLS, BOSS_RAGE, COMBAT, HEALTH_PACK, TUTORIAL_STEPS, clamp, distance, circleRect, segmentRect };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.VoidEngine = api;
})(typeof window !== 'undefined' ? window : globalThis);
