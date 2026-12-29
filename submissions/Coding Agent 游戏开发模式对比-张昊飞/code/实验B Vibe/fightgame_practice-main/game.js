/* Canvas presentation, input and audio. No assets, libraries or network required. */
(function () {
  'use strict';
  const { Arena, WIDTH: W, HEIGHT: H, WAVES, WALLS, HEROES, TYPES, ENEMY_AI, BOSS, BOSS_SKILLS, COMBAT, FROST, TUTORIAL_STEPS, clamp } = window.VoidEngine;
  const $ = id => document.getElementById(id);
  const canvas = $('arena'), ctx = canvas.getContext('2d');
  const game = new Arena();
  const keys = new Set(), held = new Set();
  const mouse = { x: 720, y: 440, active: false };
  const touch = { x: 0, y: 0, id: null };
  const particles = [], effects = [], numbers = [];
  const DAMAGE_FLASH_DURATION = .3;
  let damageFlash = 0;
  let viewTime = 0, shake = 0, accumulator = 0, previous = 0, uiTimer = 0;
  let bannerTimer = 0, toastTimer = 0, best = 0, sound = false, audio = null;
  let helpOpen = false, savedState = 'ready', frameId;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const coarse = window.matchMedia('(pointer: coarse)').matches;
  try { best = Math.max(0, Math.floor(Number(localStorage.getItem('void-arena-best')) || 0)); } catch (_) { /* Storage is optional. */ }
  $('best-score').textContent = formatScore(best);
  $('wave-total').textContent = `/ ${String(WAVES.length).padStart(2, '0')}`;
  $('wave-bars').replaceChildren(...WAVES.map(() => document.createElement('i')));

  function formatScore(n) { return String(n).padStart(4, '0'); }
  function formatTime(n) { return `${String(Math.floor(n / 60)).padStart(2, '0')}:${String(Math.floor(n % 60)).padStart(2, '0')}`; }
  function random(a, b) { return a + Math.random() * (b - a); }
  function polygon(context, points, fill, stroke) {
    context.beginPath(); context.moveTo(...points[0]);
    for (let i = 1; i < points.length; i++) context.lineTo(...points[i]);
    context.closePath();
    if (fill) { context.fillStyle = fill; context.fill(); }
    if (stroke) { context.strokeStyle = stroke; context.stroke(); }
  }
  function circle(context, x, y, r, fill, stroke) {
    context.beginPath(); context.arc(x, y, r, 0, Math.PI * 2);
    if (fill) { context.fillStyle = fill; context.fill(); }
    if (stroke) { context.strokeStyle = stroke; context.stroke(); }
  }
  function line(context, x1, y1, x2, y2, color, width = 1) {
    context.strokeStyle = color; context.lineWidth = width;
    context.beginPath(); context.moveTo(x1, y1); context.lineTo(x2, y2); context.stroke();
  }

  // A deterministic, cached floor: one draw per frame instead of thousands of tile draws.
  const background = document.createElement('canvas'); background.width = W; background.height = H;
  const bg = background.getContext('2d');
  let seed = 7231;
  const rng = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
  function buildMap() {
    bg.fillStyle = '#121a1c'; bg.fillRect(0, 0, W, H);
    for (let y = 0; y < H; y += 44) for (let x = 0; x < W; x += 44) {
      const tint = Math.floor(rng() * 6);
      bg.fillStyle = `rgb(${23 + tint},${31 + tint},${33 + tint})`;
      bg.fillRect(x + 1, y + 1, 42, 42);
      bg.strokeStyle = '#a4c5ba03'; bg.strokeRect(x + 2.5, y + 2.5, 40, 40);
      if (rng() > .78) line(bg, x + 7, y + 25, x + 15, y + 20, '#98b9aa09');
    }
    const light = bg.createRadialGradient(720, 440, 20, 720, 440, 690);
    light.addColorStop(0, '#abc2af09'); light.addColorStop(.5, '#9de7cf02'); light.addColorStop(1, '#05090c99');
    bg.fillStyle = light; bg.fillRect(0, 0, W, H);
    // Worn paving fragments and moss along the perimeter.
    for (let i = 0; i < 250; i++) {
      const x = 65 + rng() * 1310, y = 65 + rng() * 750;
      if (rng() > .48 && x > 190 && x < 1250 && y > 165 && y < 715) continue;
      bg.fillStyle = rng() > .55 ? '#35514a24' : '#71877c0a';
      bg.fillRect(x, y, 2 + rng() * 8, 2 + rng() * 4);
      if (rng() > .6) line(bg, x, y, x + 7, y - 5, '#55796722');
    }
    // A quiet circular sigil in the centre of the four pieces of cover.
    bg.save(); bg.translate(720, 440);
    bg.strokeStyle = '#8ab3a514'; bg.lineWidth = 1;
    for (const r of [74, 83, 112, 194]) circle(bg, 0, 0, r, null, '#8ab3a514');
    for (let i = 0; i < 12; i++) {
      const a = i * Math.PI / 6;
      line(bg, Math.cos(a) * 90, Math.sin(a) * 90, Math.cos(a) * 100, Math.sin(a) * 100, '#8ab3a522');
    }
    polygon(bg, [[0,-37],[37,0],[0,37],[-37,0]], '#89b5a704', '#8ab3a526');
    polygon(bg, [[0,-22],[22,0],[0,22],[-22,0]], null, '#8ab3a51f');
    bg.restore();
    // Border stones leave a clear, continuous walkable floor inside.
    bg.fillStyle = '#0c1215';
    bg.fillRect(0, 0, W, 45); bg.fillRect(0, H - 45, W, 45);
    bg.fillRect(0, 0, 45, H); bg.fillRect(W - 45, 0, 45, H);
    bg.strokeStyle = '#50655c30'; bg.lineWidth = 2; bg.strokeRect(53, 53, W - 106, H - 106);
    bg.strokeStyle = '#6b847819'; bg.lineWidth = 1; bg.strokeRect(63, 63, W - 126, H - 126);
    for (const [x, y, ax, ay] of [[63,63,1,1],[W-63,63,-1,1],[63,H-63,1,-1],[W-63,H-63,-1,-1]]) {
      line(bg, x, y, x + 46 * ax, y, '#a6c5b859', 2);
      line(bg, x, y, x, y + 46 * ay, '#a6c5b859', 2);
      circle(bg, x + 10 * ax, y + 10 * ay, 2, '#77998a');
    }
    for (const wall of WALLS) drawWall(bg, wall);
    // Grain softens the digital grid without external textures.
    for (let i = 0; i < 9000; i++) {
      bg.fillStyle = rng() > .5 ? '#ffffff03' : '#0000000b';
      bg.fillRect(rng() * W, rng() * H, 1, 1);
    }
  }

  function drawWall(c, { x, y, w, h }) {
    c.fillStyle = '#04090c66'; c.fillRect(x - 5, y + 8, w + 10, h + 10);
    c.fillStyle = '#0e1418'; c.fillRect(x - 3, y - 3, w + 6, h + 11);
    const stone = c.createLinearGradient(x, y, x, y + h);
    stone.addColorStop(0, '#3e494a'); stone.addColorStop(1, '#293437');
    c.fillStyle = stone; c.fillRect(x, y, w, h);
    c.strokeStyle = '#6e7d743c'; c.lineWidth = 1; c.strokeRect(x + .5, y + .5, w - 1, h - 1);
    c.fillStyle = '#52605a'; c.fillRect(x + 3, y + 3, w - 6, 3);
    c.fillStyle = '#1f282b'; c.fillRect(x + 3, y + h - 8, w - 6, 8);
    c.fillStyle = '#101a1d'; c.fillRect(x, y + h, w, 5);
    const mid = y + h * .5;
    line(c, x + 4, mid, x + w - 4, mid, '#172327', 2);
    for (let bx = x + 47; bx < x + w - 10; bx += 53) {
      line(c, bx, y + 6, bx, mid, '#1c292d', 2);
      if (bx + 24 < x + w - 4) line(c, bx + 24, mid, bx + 24, y + h - 8, '#172327', 2);
      line(c, bx + 2, y + 7, bx + 19, y + 7, '#7e8e7e22');
    }
    for (let i = 0; i < w / 4; i++) {
      const px = x + rng() * w, py = y + rng() * 12;
      c.fillStyle = rng() > .6 ? '#61795d65' : '#3e594a77'; c.fillRect(px, py, 2 + rng() * 6, 2 + rng() * 4);
    }
    line(c, x + w * .28, y + 12, x + w * .32, mid - 5, '#172327');
    line(c, x + w * .32, mid - 5, x + w * .3, mid + 12, '#172327');
    for (const [px, py] of [[x + 12,y + 13],[x + w - 15,y + h - 17]]) {
      polygon(c, [[px,py-3],[px+3,py],[px,py+3],[px-3,py]], '#82918555');
    }
    // Little vines growing from the fixed ruins.
    for (let i = 0; i < 5; i++) {
      const vx = x + 14 + rng() * (w - 28), vy = y + h - 8;
      line(c, vx, vy, vx - 4, vy + 15, '#45685070');
      polygon(c, [[vx-3,vy+7],[vx-11,vy+4],[vx-7,vy+12]], '#4a6a5266');
    }
  }
  buildMap();

  function burst(x, y, color, count = 10, speed = 110) {
    if (reducedMotion) count = Math.ceil(count / 3);
    for (let i = 0; i < count && particles.length < 420; i++) {
      const a = random(0, Math.PI * 2), s = random(speed * .25, speed);
      particles.push({ x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, life: random(.2, .65),
        max: .65, color, size: random(1.5, 4) });
    }
  }

  function playTone(frequency, duration, type = 'sine', volume = .045, endFrequency) {
    if (!sound || !audio) return;
    const o = audio.createOscillator(), gain = audio.createGain();
    o.type = type; o.frequency.setValueAtTime(frequency, audio.currentTime);
    if (endFrequency) o.frequency.exponentialRampToValueAtTime(endFrequency, audio.currentTime + duration);
    gain.gain.setValueAtTime(volume, audio.currentTime);
    gain.gain.exponentialRampToValueAtTime(.001, audio.currentTime + duration);
    o.connect(gain); gain.connect(audio.destination); o.start(); o.stop(audio.currentTime + duration);
  }

  function notify(text) { $('toast').textContent = text; $('toast').classList.add('show'); toastTimer = 2; }
  function addFloatingNumber(event, value, color, healing = false) {
    numbers.push({ x:clamp(event.x + (healing ? 0 : random(-8,8)),35,W-35),
      y:Math.max(26,event.y-(event.r || 18)-50), value, color,
      vx:healing ? 0 : random(-12,12), speed:reducedMotion ? 18 : healing ? 40 : 55,
      size:healing ? 18 : event.damage >= 60 ? 26 : 22, life:healing ? .9 : .85 });
  }
  function banner(title, subtitle) {
    $('wave-banner').replaceChildren();
    $('wave-banner').append(document.createTextNode(title));
    const small = document.createElement('small'); small.textContent = subtitle; $('wave-banner').append(small);
    $('wave-banner').classList.add('show'); bannerTimer = 2.8;
  }
  game.onEvent = event => {
    switch (event.type) {
      case 'attack':
        if(event.hammer) {playTone(260,.24,'sine',.035,620);break;}
        if(event.frost && event.name==='spin') {playTone(360,.5,'sine',.04,180);break;}
        effects.push({ ...event, type: event.name, life: event.name === 'spin' ? .5 : .23,
          max: event.name === 'spin' ? .5 : .23 });
        if (event.name === 'melee') playTone(380, .12, 'triangle', .04, 100);
        if (event.name === 'ranged') playTone(780, .1, 'sine', .035, 300);
        if (event.name === 'spin') { playTone(190, .4, 'triangle', .08, 540); shake = Math.max(shake, 3); }
        if (event.name === 'nova') { playTone(100, .35, 'sawtooth', .035, 600); shake = Math.max(shake, 4); }
        break;
      case 'frostHammer':
        effects.push({...event,type:'frostHammer',life:.4,max:.4});
        burst(event.x,event.y,'#a4dcff',18,140);shake=Math.max(shake,4);
        playTone(130,.25,'triangle',.06,55);updateUI();break;
      case 'crystalSplit':
        burst(event.x,event.y,'#c7eeff',14,115);
        effects.push({...event,type:'crystalSplit',life:.28,max:.28,color:'#c7eeff'});
        playTone(920,.12,'sine',.025,500);break;
      case 'frostPulse':
        effects.push({...event,type:'frostPulse',life:.35,max:.35});
        playTone(280+event.pulse*35,.12,'sine',.02,520);break;
      case 'hit':
        burst(event.x, event.y, event.color, 7);
        addFloatingNumber(event, event.damage, '#ffe3aa');
        playTone(180, .05, 'triangle', .025, 70); break;
      case 'kill':
        burst(event.x, event.y, event.color, 19, 150);
        if(event.energyRestored>0)addFloatingNumber({...event,r:18,y:event.y+30},`能量 +${Math.ceil(event.energyRestored)}`,'#98c8ee',true);
        break;
      case 'finisher':
        shake=Math.max(shake,4);playTone(260,.18,'triangle',.05,100);break;
      case 'perfectDodge':
        notify(`精准闪避！${event.energyRestored>0?`能量 +${Math.ceil(event.energyRestored)} · `:''}冲刺冷却缩短`);
        addFloatingNumber(event,'精准闪避','#9de7cf',true);
        burst(event.x,event.y,'#9de7cf',18,120);playTone(660,.2,'sine',.04,1040);break;
      case 'spawn': burst(event.x, event.y, event.color, 12, 65); break;
      case 'impact': burst(event.x, event.y, event.color, 5, 80); break;
      case 'hurt':
        shake = 8; burst(event.x, event.y, '#e2a2a8', 12);
        damageFlash = DAMAGE_FLASH_DURATION;
        addFloatingNumber(event, `−${event.damage}`, '#ff9da9');
        playTone(120, .2, 'sawtooth', .04, 45); break;
      case 'heal':
        burst(event.x, event.y, '#9de7cf', 15, 75);
        addFloatingNumber(event, `+${Math.ceil(event.amount)}`, '#9de7cf', true);
        playTone(520, .25, 'sine', .04, 850); break;
      case 'dash': burst(event.x, event.y, game.hero.color, 10, 80); playTone(500, .12, 'triangle', .025, 150); break;
      case 'wave': banner(`第 ${String(event.wave).padStart(2,'0')} 波`, `${event.count} 名来袭者 · 生命 ×${event.hpMultiplier}${event.wave>1?' · 远程三发散射':''}`); break;
      case 'tutorialStep': clearInput();mouse.active=false;updateUI();break;
      case 'tutorialSuccess':
        notify('完成！准备下一项练习…');playTone(580,.2,'sine',.04,880);updateUI();break;
      case 'tutorialComplete': clearInput();showTutorialComplete();updateUI();break;
      case 'waveClear':
        banner('区域已肃清', event.nextBoss ? '生命 +12 · 能量 +25 · Boss 即将降临' : '生命 +12 · 能量 +25 · 下一波即将到来');
        playTone(440, .35, 'sine', .05, 880); break;
      case 'bossSpawn':
        banner('裂界守卫', '最终决战 · 留意技能预警');
        burst(event.x, event.y, BOSS.color, 35, 180); playTone(90, .6, 'sawtooth', .035, 45); break;
      case 'bossCast': notify(`Boss 技能预警：${bossCastLabel(event)}`); break;
      case 'bossFollowup': notify(event.name==='echo'?'裂地追爆：离开脚下预警圈！':'双环弹幕：第二环即将封住第一环间隙！');break;
      case 'bossRage':
        banner('裂界暴走', '二阶段 · 错位双环 / 二连突进 / 裂地追爆');
        burst(event.x,event.y,'#ff967c',30,160);playTone(120,.5,'sawtooth',.04,60);break;
      case 'bossSkill':
        if (event.name === 'slam' || event.name === 'echo') {
          effects.push({ type:'bossSlam', x:event.x, y:event.y, radius:event.radius, life:.45, max:.45 });
          shake = 6; playTone(80, .3, 'triangle', .08, 35);
        } else if (event.name === 'charge') {
          burst(event.x,event.y,BOSS.color,18,160);playTone(320,.25,'triangle',.05,90);
        } else {
          burst(event.x, event.y, BOSS.color, 25, 180); playTone(220, .3, 'triangle', .06, 450);
        }
        break;
      case 'notice': notify(event.text); break;
      case 'end':
        clearInput();
        if (game.score > best) {
          best = game.score; $('best-score').textContent = formatScore(best);
          try { localStorage.setItem('void-arena-best', String(best)); } catch (_) { /* Continue without persistence. */ }
        }
        showEnd(event.won); break;
    }
  };

  function bossCastLabel(cast) {
    if(!cast.enraged)return BOSS_SKILLS[cast.name].label;
    return cast.name==='charge'?`裂界连突 ${cast.chain||1}/2`:cast.name==='barrage'?'错位双环弹幕':'强化震击';
  }

  function drawPlayer(p) {
    if(game.heroId==='frost') { drawFrostHero(p); return; }
    ctx.save(); ctx.translate(p.x, p.y);
    const moving = p.dashTime > 0 || keys.has('KeyW') || keys.has('KeyS') || keys.has('KeyA') || keys.has('KeyD') || touch.x || touch.y;
    const bob = moving ? Math.sin(viewTime * 17) * 1.7 : Math.sin(viewTime * 2.5) * 1;
    const halo = ctx.createRadialGradient(0,0,5,0,0,65);
    halo.addColorStop(0, '#9de7cf18'); halo.addColorStop(1, '#9de7cf00');
    circle(ctx, 0, 0, 65, halo);
    ctx.save(); ctx.scale(1, .45); circle(ctx, 0, 20, 23, '#00000060'); ctx.restore();
    circle(ctx, 0, 1, 27, null, '#9de7cf32');
    if (p.dashCooldown <= 0) {
      ctx.strokeStyle = '#9de7cf66'; ctx.lineWidth = 1.5; ctx.beginPath();
      ctx.arc(0, 1, 30, .3, 1.25); ctx.stroke(); ctx.beginPath(); ctx.arc(0, 1, 30, 3.45, 4.4); ctx.stroke();
    }
    if (p.invulnerable > 0 && Math.floor(viewTime * 24) % 2 === 0) ctx.globalAlpha = .55;
    ctx.translate(0, bob);
    // The cape always stays legible; the weapon and eyes turn toward the aim.
    polygon(ctx, [[-10,-5],[-17,19],[-4,16],[2,22],[17,17],[9,-7]], '#4a8d7e', '#9de7cf66');
    polygon(ctx, [[-3,0],[-7,16],[2,19],[10,15],[5,-2]], '#6cb39d');
    line(ctx,-8,20,-7,25,'#b9d7c9',3); line(ctx,7,19,8,24,'#b9d7c9',3);
    circle(ctx, 0, -9, 13, '#a9e1cc', '#c2f5df');
    polygon(ctx, [[-11,-14],[0,-25],[11,-14],[12,-7],[-12,-7]], '#7aba9f', '#bbe9d080');
    circle(ctx, 0, -8, 8, '#263f3d');
    const eyeX = Math.cos(p.angle) * 2, eyeY = Math.sin(p.angle) * 1.5;
    circle(ctx, -3 + eyeX, -9 + eyeY, 1.5, '#c9ffee'); circle(ctx, 3 + eyeX, -9 + eyeY, 1.5, '#c9ffee');
    ctx.save(); ctx.rotate(p.angle);
    line(ctx, 13, 7, 23, 7, '#d1dfd3', 3);
    polygon(ctx, [[21,7],[34,-2],[39,-14],[30,-9],[19,3]], '#d0fae9', '#9de7cf');
    line(ctx, 18, 1, 25, 8, '#a4bdb1', 3);
    ctx.restore();
    ctx.globalAlpha = 1;
    // Short, quiet aiming guide in world space.
    ctx.rotate(p.angle); ctx.setLineDash([3, 7]);
    line(ctx, 43, 0, 94, 0, '#9de7cf45'); ctx.setLineDash([]);
    polygon(ctx, [[94,0],[87,-3],[87,3]], '#9de7cf70');
    ctx.restore();
    if (game.state === 'ready') {
      ctx.fillStyle = '#aad0bd99'; ctx.font = '10px ui-monospace, monospace'; ctx.textAlign = 'center';
      ctx.fillText('YOU', p.x, p.y + 52);
    }
  }

  function drawFrostHero(p) {
    ctx.save();ctx.translate(p.x,p.y);
    const bob=Math.sin(viewTime*3)*1.5;
    circle(ctx,0,0,34,'#a4dcff0c','#a4dcff55');
    ctx.save();ctx.scale(1,.45);circle(ctx,0,24,24,'#00000060');ctx.restore();
    if(p.invulnerable>0&&Math.floor(viewTime*24)%2===0)ctx.globalAlpha=.55;
    ctx.translate(0,bob);
    polygon(ctx,[[-10,-5],[-19,22],[0,17],[19,22],[10,-5]],'#517795','#a4dcff');
    polygon(ctx,[[-5,0],[-8,18],[0,24],[8,18],[5,0]],'#c0e6f5','#f1faff');
    circle(ctx,0,-10,13,'#bdd7e7','#e0f7ff');
    polygon(ctx,[[-13,-15],[-8,-27],[0,-21],[8,-27],[13,-15],[7,-7],[-7,-7]],'#cceeff','#a4dcff');
    circle(ctx,0,-9,8,'#293c56');
    circle(ctx,-3+Math.cos(p.angle)*2,-10+Math.sin(p.angle),1.6,'#dcf8ff');
    circle(ctx,3+Math.cos(p.angle)*2,-10+Math.sin(p.angle),1.6,'#dcf8ff');
    ctx.save();ctx.rotate(p.angle);
    if(game.meleeCast) {
      const progress=1-game.meleeCast.remaining/FROST.hammerWindup;
      ctx.save();ctx.rotate(-1+progress*.35);
      line(ctx,10,12,38,-6,'#d5f1ff',5);
      polygon(ctx,[[23,-26],[49,-26],[57,-16],[49,1],[23,1],[17,-9]],'#8bc7ec','#ebfaff');
      line(ctx,25,-23,46,-23,'#f5fdff',3);ctx.restore();
    } else {
      line(ctx,15,16,26,-14,'#b3cfe5',3);
      polygon(ctx,[[26,-27],[34,-17],[26,-7],[18,-17]],'#d8f7ff','#a4dcff');
    }
    ctx.globalAlpha=1;ctx.setLineDash([3,7]);line(ctx,43,0,94,0,'#a4dcff66');ctx.setLineDash([]);ctx.restore();
    if(p.dashCooldown<=0)circle(ctx,0,0,31,null,'#b9eaff88');
    ctx.restore();
  }

  function drawControlStatus(enemy) {
    if(!enemy.slowTime&&!enemy.freezeTime)return;
    ctx.save();ctx.translate(enemy.x,enemy.y);ctx.lineWidth=1.5;
    circle(ctx,0,0,enemy.r+8,enemy.freezeTime>0?'#a4dcff33':null,'#a4dcffaa');
    if(enemy.freezeTime>0) {
      for(let i=0;i<3;i++) {
        const a=i*Math.PI/3;line(ctx,Math.cos(a)*-12,Math.sin(a)*-12,Math.cos(a)*12,Math.sin(a)*12,'#e0f8ff',2);
      }
    }
    const stacks=(game.frostField?.hits.get(enemy.id)||0)%FROST.fieldFreezeHits;
    if(stacks && enemy.type!=='boss')for(let i=0;i<FROST.fieldFreezeHits;i++)
      circle(ctx,(i-1)*8,enemy.r+11,2.5,i<stacks?'#d5f4ff':'#52718a');
    ctx.restore();
  }

  function drawFrostField() {
    const field=game.frostField;
    if(!field)return;
    ctx.save();ctx.translate(field.x,field.y);ctx.lineWidth=1.5;
    const radius=FROST.fieldRadius,points=[];
    for(let i=0;i<6;i++){const a=i*Math.PI/3+viewTime*.2;points.push([Math.cos(a)*radius,Math.sin(a)*radius]);}
    polygon(ctx,points,'#7dcfff0b','#bceaff88');circle(ctx,0,0,radius*.72,null,'#a4dcff33');
    for(let i=0;i<12;i++) {
      const a=i*Math.PI/6-viewTime*.35,r=radius*(.42+(i%3)*.18);
      line(ctx,Math.cos(a)*r-3,Math.sin(a)*r,Math.cos(a)*r+3,Math.sin(a)*r,'#caefffaa');
      line(ctx,Math.cos(a)*r,Math.sin(a)*r-3,Math.cos(a)*r,Math.sin(a)*r+3,'#caefffaa');
    }
    ctx.font='11px "PingFang SC", sans-serif';ctx.textAlign='center';ctx.fillStyle='#caefff';
    ctx.fillText(`寒霜领域 · ${field.remaining.toFixed(1)}s`,0,radius+18);ctx.restore();
  }

  function drawFrostHammerWarning() {
    const cast=game.meleeCast;
    if(!cast)return;
    const progress=1-cast.remaining/FROST.hammerWindup;
    ctx.save();ctx.lineWidth=2;
    circle(ctx,cast.x,cast.y,FROST.hammerRadius,'#a4dcff16','#c8efff99');
    circle(ctx,cast.x,cast.y,Math.max(1,FROST.hammerRadius*progress),null,'#effbff');
    ctx.fillStyle='#d3f1ff';ctx.font='12px "PingFang SC", sans-serif';ctx.textAlign='center';
    ctx.fillText('凝冰',game.player.x,game.player.y+game.player.r+35);ctx.restore();
  }

  function drawEnemy(enemy) {
    if (enemy.type === 'dummy') { drawTrainingDummy(enemy); return; }
    if (enemy.type === 'boss') { drawBoss(enemy); return; }
    const { x, y, r, color, type } = enemy;
    ctx.save(); ctx.translate(x, y);
    const bob = Math.sin(viewTime * 4 + enemy.phase) * 2;
    ctx.save(); ctx.scale(1, .45); circle(ctx, 0, r + 7, r + 6, '#00000066'); ctx.restore();
    ctx.translate(0, bob);
    const halo = ctx.createRadialGradient(0,0,2,0,0,r*2.7);
    halo.addColorStop(0, color + '16'); halo.addColorStop(1, color + '00'); circle(ctx,0,0,r*2.7,halo);
    ctx.strokeStyle = color + '77'; ctx.lineWidth = 1.3;
    for (let i = 0; i < 5; i++) {
      const a = i * Math.PI * 2 / 5 + enemy.phase;
      const bend = Math.sin(viewTime * 5 + i) * 4;
      ctx.beginPath(); ctx.moveTo(Math.cos(a)*r*.7,Math.sin(a)*r*.7);
      ctx.quadraticCurveTo(Math.cos(a)*r*1.3+bend,Math.sin(a)*r*1.3,Math.cos(a+.17)*r*1.55,Math.sin(a+.17)*r*1.55); ctx.stroke();
    }
    const points = [], count = type === 'ranged' ? 6 : 8;
    for (let i = 0; i < count; i++) {
      const a = i * Math.PI * 2 / count - Math.PI / 2;
      const scale = i % 2 ? .82 : 1;
      points.push([Math.cos(a)*r*scale,Math.sin(a)*r*scale]);
    }
    polygon(ctx, points, enemy.hit > 0 ? '#ece4f2' : type === 'ranged' ? '#59334f' : '#4c3e69', color + 'aa');
    ctx.rotate(enemy.angle);
    if (type === 'ranged') {
      polygon(ctx, [[0,-7],[9,0],[0,7],[-7,0]], '#e4a5d8', '#facbf0');
      circle(ctx, 2, 0, 2, '#4b2945');
    } else {
      circle(ctx, r*.26, -r*.26, 2.8, '#e7d5ff'); circle(ctx, r*.26, r*.26, 2.8, '#e7d5ff');
    }
    ctx.restore();
  }

  function drawTrainingDummy(dummy) {
    ctx.save();ctx.translate(dummy.x,dummy.y);
    circle(ctx,0,0,35,null,'#e7c48c55');
    line(ctx,-20,31,20,31,'#61796a',4);line(ctx,0,8,0,30,'#a28057',8);
    circle(ctx,0,-2,22,dummy.hit>0?'#fff0ce':'#806044','#e7c48c');
    circle(ctx,0,-2,15,'#c39766','#f7dba2');circle(ctx,0,-2,8,'#835346','#e9ae88');
    circle(ctx,0,-2,3,'#f5d99e');
    ctx.restore();
  }

  function drawEnemyWarnings() {
    for(const enemy of game.enemies) {
      if(enemy.hp<=0 || !enemy.shotCast)continue;
      const cast=enemy.shotCast,progress=1-cast.remaining/COMBAT.rangedWindup;
      ctx.save();ctx.translate(enemy.x,enemy.y);
      ctx.globalAlpha=.35+progress*.55;ctx.setLineDash([10,8]);
      for(let i=0;i<enemy.shotCount;i++) {
        const angle=cast.angle+(i-(enemy.shotCount-1)/2)*ENEMY_AI.shotSpread;
        let reach=ENEMY_AI.shotRange;
        for(let d=12;d<=reach;d+=8)if(game.blocked(enemy.x+Math.cos(angle)*d,enemy.y+Math.sin(angle)*d,7)){reach=d;break;}
        line(ctx,Math.cos(angle)*24,Math.sin(angle)*24,Math.cos(angle)*reach,Math.sin(angle)*reach,'#f2a7cf',1.5+progress*2);
      }
      ctx.setLineDash([]);ctx.rotate(cast.angle);
      circle(ctx,0,0,enemy.r+8,null,'#f2a7cf');
      circle(ctx,enemy.r+7,0,3+progress*5,'#ffe0f1');ctx.restore();
    }
  }

  function drawTrainingObjective() {
    if(game.phase!=='tutorial' || !game.tutorial.goal)return;
    const goal=game.tutorial.goal,pulse=Math.sin(viewTime*3)*3;
    ctx.save();
    circle(ctx,goal.x,goal.y,goal.r+7+pulse,'#9de7cf0b','#9de7cf44');
    circle(ctx,goal.x,goal.y,goal.r,'#9de7cf17','#aef7d9');
    polygon(ctx,[[goal.x,goal.y-10],[goal.x+10,goal.y],[goal.x,goal.y+10],[goal.x-10,goal.y]],'#9de7cf66');
    ctx.font='13px "PingFang SC", sans-serif';ctx.textAlign='center';ctx.fillStyle='#c4f3df';
    ctx.fillText('移动到这里',goal.x,goal.y+goal.r+29);
    ctx.restore();
  }

  function drawBoss(boss) {
    ctx.save(); ctx.translate(boss.x, boss.y);
    if(boss.enraged) {
      ctx.lineWidth=2;circle(ctx,0,0,43+Math.sin(viewTime*5)*3,null,'#ff967c99');
      circle(ctx,0,0,50,'#f17c5520');
    }
    ctx.save(); ctx.scale(1, .45); circle(ctx, 0, 35, 41, '#00000077'); ctx.restore();
    const glow = ctx.createRadialGradient(0,0,15,0,0,95);
    glow.addColorStop(0, '#edab8533'); glow.addColorStop(1, '#edab8500'); circle(ctx,0,0,95,glow);
    circle(ctx,0,0,43,null,'#edab8555');
    for (let i=0;i<8;i++) {
      const a=i*Math.PI/4+viewTime*.15;
      line(ctx,Math.cos(a)*47,Math.sin(a)*47,Math.cos(a)*53,Math.sin(a)*53,'#edab8566',2);
    }
    polygon(ctx,[[-27,-20],[0,-35],[27,-20],[34,13],[20,31],[-20,31],[-34,13]],boss.hit>0?'#ffead8':'#67483f','#edab85');
    polygon(ctx,[[-27,-16],[-37,-42],[-13,-28]],'#ca9273','#f3c69e');
    polygon(ctx,[[27,-16],[37,-42],[13,-28]],'#ca9273','#f3c69e');
    polygon(ctx,[[-20,-11],[0,-21],[20,-11],[17,15],[0,26],[-17,15]],'#302d36','#b47b67');
    ctx.shadowBlur=14;ctx.shadowColor='#ffb984';
    polygon(ctx,[[0,-11],[9,3],[0,17],[-9,3]],'#ffcd98','#fff0cb');
    line(ctx,-17,-14,-5,-12,'#ffdbb5',3);line(ctx,5,-12,17,-14,'#ffdbb5',3);
    ctx.shadowBlur=0;
    ctx.rotate(boss.angle);
    polygon(ctx,[[27,8],[46,5],[55,-9],[42,-5],[27,-1]],'#f0b98b','#ffe0b5');
    ctx.restore();
  }

  function drawBossWarning() {
    const boss=game.boss;
    if(!boss || boss.hp<=0)return;
    for(const attack of boss.pending) {
      const progress=1-attack.remaining/attack.duration;
      ctx.save();ctx.translate(attack.x,attack.y);ctx.lineWidth=2;
      const radius=attack.name==='echo'?attack.radius:65;
      circle(ctx,0,0,radius,'#ff806020','#ffb39b');
      circle(ctx,0,0,Math.max(1,radius*progress),'#ff806018','#ffc8af');
      if(attack.name==='barrage')for(let i=0;i<attack.count;i++) {
        const a=attack.angle+i*Math.PI*2/attack.count;
        line(ctx,Math.cos(a)*40,Math.sin(a)*40,Math.cos(a)*95,Math.sin(a)*95,'#ffb39b99',1.5);
      }
      ctx.fillStyle='#ffd1bd';ctx.textAlign='center';ctx.font='12px "PingFang SC", sans-serif';
      ctx.fillText(`${attack.name==='echo'?'裂地追爆':'第二环弹幕'} · ${attack.remaining.toFixed(1)}s`,0,radius+17);ctx.restore();
    }
    if(!boss.cast)return;
    const cast=boss.cast, progress=1-cast.remaining/cast.duration;
    ctx.save();ctx.translate(cast.x,cast.y);
    if(cast.name==='slam') {
      const radius=cast.radius;
      circle(ctx,0,0,radius,'#ed8b5b18','#f1a878bb');
      circle(ctx,0,0,Math.max(1,radius*progress),'#ed8b5b22','#ffbc8d88');
      ctx.setLineDash([7,6]);circle(ctx,0,0,radius-8,null,'#edab8577');ctx.setLineDash([]);
    } else if(cast.name==='charge') {
      const skill=BOSS_SKILLS.charge,max=skill.speed*skill.duration;
      let reach=max;
      for(let d=6;d<=max;d+=6)if(game.blocked(cast.x+Math.cos(cast.angle)*d,cast.y+Math.sin(cast.angle)*d,boss.r)){reach=Math.max(0,d-6);break;}
      ctx.rotate(cast.angle);
      ctx.fillStyle=`rgba(241,135,97,${.12+progress*.18})`;ctx.fillRect(0,-boss.r-6,reach,boss.r*2+12);
      ctx.setLineDash([10,7]);line(ctx,0,-boss.r-6,reach,-boss.r-6,'#ffb08b',2);line(ctx,0,boss.r+6,reach,boss.r+6,'#ffb08b',2);ctx.setLineDash([]);
      if(reach>40)polygon(ctx,[[reach-24,-16],[reach,0],[reach-24,16]],'#ffd0a9');
    } else {
      const radius=52+progress*27;
      circle(ctx,0,0,radius,'#edab850c','#edab8599');
      for(let i=0;i<cast.count;i++) {
        const a=cast.angle+i*Math.PI*2/cast.count;
        line(ctx,Math.cos(a)*48,Math.sin(a)*48,Math.cos(a)*100,Math.sin(a)*100,'#edab8566',2);
      }
    }
    ctx.restore();
  }

  function drawHealthBar(actor, color, width) {
    const x = actor.x - width / 2, y = actor.y - actor.r - 20;
    ctx.save();
    ctx.fillStyle = '#10161ee6'; ctx.fillRect(x - 2, y - 2, width + 4, 9);
    ctx.fillStyle = '#34333f'; ctx.fillRect(x, y, width, 5);
    ctx.fillStyle = color;
    ctx.fillRect(x, y, width * clamp(actor.hp / actor.maxHp, 0, 1), 5);
    ctx.font = '11px ui-monospace, monospace'; ctx.textAlign = 'center';
    ctx.fillStyle = '#e5ece9'; ctx.shadowColor = '#070b11'; ctx.shadowBlur = 4;
    ctx.fillText(`${Math.ceil(Math.max(0, actor.hp))} / ${Math.ceil(actor.maxHp)}`, actor.x, y - 7);
    if (actor.type) {
      const status = actor.freezeTime>0 ? ' · 冻结' : actor.slowTime>0 ? ' · 减速' : actor.shotCast ? ' · 蓄力中' : actor.state === 'returning' ? ' · 返巢中' : actor.state === 'healing' ? ' · 回血中' : actor.state === 'idle' ? ' · 警戒中' : '';
      ctx.fillStyle = status ? '#9de7cf' : actor.color;
      ctx.font = '10px "PingFang SC", sans-serif';
      const label=actor.type==='boss'?BOSS.label:actor.type==='dummy'?'训练木桩':TYPES[actor.type].label;
      ctx.fillText(`${label}${status}`, actor.x, actor.y + actor.r + 24);
    }
    ctx.restore();
  }

  function drawHealthPack(drop) {
    const bob = Math.sin(viewTime * 3 + drop.phase) * 2;
    ctx.save(); ctx.translate(drop.x, drop.y + bob);
    circle(ctx, 0, 14 - bob, 17, '#9de7cf0b', '#9de7cf33');
    ctx.shadowBlur = 13; ctx.shadowColor = '#9de7cf';
    ctx.fillStyle = '#d7eee3'; ctx.fillRect(-13, -10, 26, 21);
    ctx.shadowBlur = 0;
    ctx.strokeStyle = '#92cbb5'; ctx.lineWidth = 1; ctx.strokeRect(-13, -10, 26, 21);
    ctx.strokeStyle = '#b3d2c3'; ctx.lineWidth = 2; ctx.strokeRect(-5, -14, 10, 4);
    ctx.fillStyle = '#d9727d'; ctx.fillRect(-3, -7, 6, 15); ctx.fillRect(-7, -2, 14, 5);
    ctx.font = '10px "PingFang SC", sans-serif'; ctx.textAlign = 'center';
    ctx.fillStyle = '#b9ddcb'; ctx.fillText('血包', 0, 30);
    ctx.restore();
  }

  function drawProjectile(shot) {
    ctx.save(); ctx.translate(shot.x,shot.y); ctx.rotate(Math.atan2(shot.vy,shot.vx));
    const length = shot.nova ? 62 : shot.enemy ? 22 : 27;
    const trail = ctx.createLinearGradient(-length,0,8,0);
    trail.addColorStop(0,shot.color+'00'); trail.addColorStop(.8,shot.color+'99'); trail.addColorStop(1,shot.color);
    ctx.fillStyle=trail;
    polygon(ctx,[[-length,-1],[-5,-shot.r],[shot.r+3,0],[-5,shot.r],[-length,1]],trail);
    ctx.shadowColor=shot.color; ctx.shadowBlur=shot.nova?20:12;
    if (shot.crystal) {
      ctx.rotate(viewTime*5);
      polygon(ctx,[[-12,0],[-6,-10],[6,-10],[12,0],[6,10],[-6,10]],'#8fcaed','#e2f8ff');
      polygon(ctx,[[-5,0],[0,-7],[5,0],[0,7]],'#f1fbff');
    } else if (shot.nova) {
      polygon(ctx,[[-25,0],[-3,-5],[20,0],[-3,5]],'#fff5d7');
      line(ctx,-35,-14,-9,-11,shot.color+'99'); line(ctx,-35,14,-9,11,shot.color+'99');
    } else if(shot.frost)polygon(ctx,[[-9,0],[0,-5],[11,0],[0,5]],'#def6ff','#a4dcff');
    else circle(ctx,0,0,shot.r*.65,'#f0edff');
    ctx.restore();
  }

  function drawEffects() {
    for (const fx of effects) {
      const t = 1-fx.life/fx.max;
      ctx.save(); ctx.translate(fx.x,fx.y); ctx.rotate(fx.angle||0);
      ctx.globalAlpha = Math.sin((1-t)*Math.PI*.85);
      if (fx.type === 'frostHammer') {
        const radius=fx.radius*(.5+t*.6);
        circle(ctx,0,0,radius,'#a4dcff18','#e2f8ff');
        ctx.lineWidth=3;
        for(let i=0;i<6;i++) {
          const a=i*Math.PI/3;
          line(ctx,Math.cos(a)*8,Math.sin(a)*8,Math.cos(a)*radius,Math.sin(a)*radius,'#bdeaff',2);
          ctx.save();ctx.rotate(a);polygon(ctx,[[radius-12,0],[radius,-6],[radius+8,0],[radius,6]],'#ccefff','#f1fbff');ctx.restore();
        }
      } else if (fx.type === 'melee') {
        if(fx.comboStep===3)ctx.scale(1.18,1.18);
        ctx.rotate(-.9+t*1.7);
        const gradient=ctx.createRadialGradient(0,0,35,0,0,105);
        gradient.addColorStop(0,fx.color+'00'); gradient.addColorStop(.7,fx.color+'15'); gradient.addColorStop(1,fx.color+'aa');
        ctx.beginPath(); ctx.arc(0,0,103,-.95,.75); ctx.arc(0,0,38,.75,-.95,true); ctx.closePath();
        ctx.fillStyle=gradient;ctx.fill();
        ctx.strokeStyle=fx.comboStep===3?'#ffe3aa':'#dbfff0';ctx.lineWidth=fx.comboStep===3?5:2;ctx.beginPath();ctx.arc(0,0,103,-.95,.75);ctx.stroke();
      } else if (fx.type === 'frostPulse') {
        circle(ctx,0,0,Math.max(1,fx.radius*t),null,'#d9f6ff');
        circle(ctx,0,0,Math.max(1,fx.radius*t*.8),null,'#a4dcff55');
      } else if (fx.type === 'crystalSplit') {
        for(let i=0;i<3;i++) {
          const a=(i-1)*FROST.shardSpread;
          line(ctx,0,0,Math.cos(a)*(15+t*38),Math.sin(a)*(15+t*38),'#dcf6ff',2);
        }
      } else if (fx.type === 'spin') {
        const radius = 35+125*Math.min(1,t*1.6);
        ctx.rotate(t*7);
        ctx.shadowColor='#b7a2f3';ctx.shadowBlur=15;
        circle(ctx,0,0,radius,null,'#b7a2f377');
        for(let i=0;i<3;i++) {
          ctx.rotate(Math.PI*2/3);ctx.strokeStyle='#d1c1ff';ctx.lineWidth=4;
          ctx.beginPath();ctx.arc(0,0,radius,-.8,.5);ctx.stroke();
          polygon(ctx,[[radius,0],[radius-12,-8],[radius+7,-10]],'#ded0ff');
        }
        ctx.shadowBlur=0;circle(ctx,0,0,radius-12,null,'#b7a2f333');
      } else if (fx.type === 'bossSlam') {
        circle(ctx,0,0,Math.max(1,fx.radius*t),null,'#ffd5a8');
        ctx.lineWidth=9;circle(ctx,0,0,Math.max(1,fx.radius*t-9),null,'#edab8533');
      } else {
        circle(ctx,22,0,6+t*16,null,fx.color+'99');
      }
      ctx.restore();
    }
    for(const particle of particles) {
      ctx.globalAlpha=Math.max(0,particle.life/particle.max);
      ctx.fillStyle=particle.color;ctx.fillRect(particle.x,particle.y,particle.size,particle.size);
    }
    ctx.globalAlpha=1;
  }

  function drawFloatingNumbers() {
    ctx.save();ctx.textAlign='center';ctx.textBaseline='alphabetic';
    ctx.lineJoin='round';ctx.lineWidth=4;ctx.strokeStyle='#09101a';
    for(const number of numbers) {
      ctx.globalAlpha=Math.min(1,number.life/.25);ctx.fillStyle=number.color;
      ctx.font=`bold ${number.size}px ui-monospace, monospace`;
      ctx.shadowColor='#000';ctx.shadowBlur=5;
      const y=Math.max(18,number.y);
      ctx.strokeText(number.value,number.x,y);ctx.fillText(number.value,number.x,y);
    }
    ctx.restore();
  }

  function drawDamageFlash() {
    if(damageFlash<=0)return;
    const strength=damageFlash/DAMAGE_FLASH_DURATION;
    ctx.save();
    ctx.fillStyle='#d93448';ctx.globalAlpha=strength*(reducedMotion ? .09 : .18);
    ctx.fillRect(0,0,W,H);
    const edge=ctx.createRadialGradient(W/2,H/2,H*.18,W/2,H/2,W*.62);
    edge.addColorStop(0,'#ef354800');edge.addColorStop(1,'#ef3548');
    ctx.fillStyle=edge;ctx.globalAlpha=strength*(reducedMotion ? .25 : .6);
    ctx.fillRect(0,0,W,H);ctx.restore();
  }

  const previewEnemies = [
    { x:340,y:300,type:'melee',phase:1,angle:.6 },
    { x:1100,y:540,type:'melee',phase:3,angle:2.5 },
    { x:1140,y:200,type:'ranged',phase:4,angle:2 },
    { x:260,y:640,type:'ranged',phase:2,angle:.1 }
  ].map(enemy => ({ ...TYPES[enemy.type], ...enemy, maxHp:TYPES[enemy.type].hp, state:'idle' }));
  function render() {
    const dpr = canvas.width/W;
    ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);
    ctx.save();
    if (!reducedMotion && shake>0 && game.state==='running') ctx.translate(random(-shake,shake),random(-shake,shake));
    ctx.drawImage(background,0,0);
    // Ambient drifting spores.
    for(let i=0;i<24;i++) {
      const x=(i*127.7+Math.sin(viewTime*.25+i)*17)%W;
      const y=(i*83.7-viewTime*(2+i%3)+H*100)%H;
      circle(ctx,x,y,1,'#aac8ad'+(i%3===0?'55':'22'));
    }
    for(const spawn of game.spawnQueue) if(spawn.delay<.85) {
      const t=1-spawn.delay/.85;
      ctx.save();ctx.globalAlpha=t*.7;
      circle(ctx,spawn.x,spawn.y,26+(1-t)*22,null,TYPES_COLOR(spawn.type));
      line(ctx,spawn.x-8,spawn.y,spawn.x+8,spawn.y,TYPES_COLOR(spawn.type));
      line(ctx,spawn.x,spawn.y-8,spawn.x,spawn.y+8,TYPES_COLOR(spawn.type));ctx.restore();
    }
    drawBossWarning();drawEnemyWarnings();drawTrainingObjective();drawFrostField();drawFrostHammerWarning();
    for(const drop of game.drops) drawHealthPack(drop);
    const enemies=game.state==='ready'?previewEnemies:game.enemies;
    const actors=[...enemies.map(e=>({y:e.y,draw:()=>drawEnemy(e)})),{y:game.player.y,draw:()=>drawPlayer(game.player)}];
    actors.sort((a,b)=>a.y-b.y);for(const actor of actors) actor.draw();
    for(const enemy of enemies)drawControlStatus(enemy);
    for(const shot of game.projectiles) drawProjectile(shot);
    drawEffects();
    // Draw health last so actors and attack effects cannot cover the indicators.
    for(const enemy of enemies) drawHealthBar(enemy, enemy.color, enemy.type==='boss'?110:64);
    drawHealthBar(game.player, game.hero.color, 72);
    drawFloatingNumbers();
    if(mouse.active && game.state==='running') {
      ctx.strokeStyle='#c7e9db77';ctx.lineWidth=1;
      circle(ctx,mouse.x,mouse.y,8,null,'#c7e9db55');
      line(ctx,mouse.x-13,mouse.y,mouse.x-6,mouse.y,'#c7e9db88');
      line(ctx,mouse.x+6,mouse.y,mouse.x+13,mouse.y,'#c7e9db88');
      line(ctx,mouse.x,mouse.y-13,mouse.x,mouse.y-6,'#c7e9db88');
      line(ctx,mouse.x,mouse.y+6,mouse.x,mouse.y+13,'#c7e9db88');
    }
    if(game.player.hp<30 && game.state==='running') {
      const danger=ctx.createRadialGradient(W/2,H/2,H*.3,W/2,H/2,W*.7);
      danger.addColorStop(0,'#ba596000');danger.addColorStop(1,'#ba596040');ctx.fillStyle=danger;ctx.fillRect(0,0,W,H);
    }
    ctx.restore();
    // Screen-space feedback stays fixed while the world shakes.
    drawDamageFlash();
  }
  function TYPES_COLOR(type){return TYPES[type].color;}

  function updateVisuals(dt) {
    if(game.state==='running' && game.player.dashTime>0 && !reducedMotion)
      burst(game.player.x,game.player.y,game.hero.color,1,20);
    if(game.state==='running' && game.boss?.charge && !reducedMotion)
      burst(game.boss.x,game.boss.y,BOSS.color,2,35);
    for(let i=particles.length-1;i>=0;i--) {
      const p=particles[i];p.life-=dt;p.x+=p.vx*dt;p.y+=p.vy*dt;p.vx*=Math.exp(-3*dt);p.vy*=Math.exp(-3*dt);
      if(p.life<=0)particles.splice(i,1);
    }
    for(let i=effects.length-1;i>=0;i--){effects[i].life-=dt;if(effects[i].life<=0)effects.splice(i,1);}
    for(let i=numbers.length-1;i>=0;i--){
      const number=numbers[i];number.life-=dt;number.y-=dt*number.speed;number.x+=dt*number.vx;
      if(number.life<=0)numbers.splice(i,1);
    }
    shake=Math.max(0,shake-dt*25);
  }

  function updateUI() {
    const p=game.player;
    $('hero-name').textContent=game.hero.label;$('hero-role').textContent=game.hero.role;
    $('hero-avatar').textContent=game.hero.symbol;$('hero-avatar').style.color=game.hero.color;
    $('hp-value').textContent=Math.ceil(p.hp);$('hp-max').textContent=` / ${p.maxHp}`;$('hp-bar').style.width=`${p.hp/p.maxHp*100}%`;
    $('energy-value').textContent=Math.floor(p.energy);$('energy-bar').style.width=`${p.energy}%`;
    $('dash-value').textContent=p.dashCooldown>.05?`${p.dashCooldown.toFixed(1)}s`:'就绪';
    $('dash-value').classList.toggle('ready',p.dashCooldown<=.05);
    const frost=game.heroId==='frost';
    $('melee-mode-label').textContent=frost?'冰锤重击':'近战连击';
    $('combo-value').textContent=frost?game.meleeCast?'凝冰中':game.cooldowns.melee>.05?'恢复中':'就绪':game.combo.remaining>0?`${game.combo.step} / 3${game.combo.step===3?' · 重击！':''}`:'近战命中衔接';
    $('combo-progress').style.width=`${frost?game.meleeCast?(1-game.meleeCast.remaining/FROST.hammerWindup)*100:0:game.combo.remaining/COMBAT.comboWindow*100}%`;
    const guide=frost?'晶核分裂，领域脉冲积寒。<br>贴身保持领域，冰锤抓时机。':'近战连击，第三击强化。<br>躲开粉色瞄准线，冲刺避险。';
    if($('hero-guide').innerHTML!==guide)$('hero-guide').innerHTML=guide;
    $('combat-tip').textContent=game.betweenWaves>0?`${Math.ceil(game.betweenWaves)} 秒后${game.wave===WAVES.length?'迎战 Boss':'进入下一波'}`:'击杀 +8 能量 · 精准闪避 +12';
    const bossPhase=game.phase==='boss';
    const training=game.phase==='tutorial';
    $('wave-banner').style.top=bossPhase?'28%':'';
    $('wave-value').textContent=training?'练习':bossPhase?'BOSS':String(Math.max(1,game.wave)).padStart(2,'0');
    $('wave-value').style.fontSize=bossPhase||training?'25px':'';
    $('wave-total').style.display=bossPhase||training?'none':'';
    $('stage-title').textContent=training?'教程关卡':bossPhase?'最终决战':'当前波次';
    $('enemy-value').textContent=game.state==='ready'?'—':game.enemies.filter(enemy=>enemy.hp>0).length+game.spawnQueue.length;
    $('kills-value').textContent=String(game.kills).padStart(2,'0');
    $('score-value').textContent=formatScore(game.score);$('timer').textContent=formatTime(game.elapsed);
    $('state-label').textContent={ready:'待命中',running:'战斗中',paused:'已暂停',dead:'已倒下',won:'已通关'}[game.state];
    if(bossPhase && game.state==='running')$('state-label').textContent='Boss 战';
    if(training && game.state==='running')$('state-label').textContent='练习中';
    if(training && game.tutorial.done)$('state-label').textContent='教程完成';
    $('state-label').style.color=game.state==='running'?'#9de7cf':'';
    $('pause-btn').textContent=game.state==='paused'?'▷':'Ⅱ';
    $('pause-btn').setAttribute('aria-label',game.state==='paused'?'继续游戏':'暂停游戏');
    [...$('wave-bars').children].forEach((bar,i)=>bar.classList.toggle('active',i<game.wave));
    const boss=game.boss;
    $('training-hud').hidden=!(training && !game.tutorial.done);
    if(training) {
      const tutorial=game.tutorial,step=TUTORIAL_STEPS[tutorial.step];
      $('training-step').textContent=`练习 ${tutorial.step+1} / ${TUTORIAL_STEPS.length}`;
      $('training-title').textContent=step.title;
      const frostHint=step.action?`按 ${ {melee:'J / 鼠标左键',ranged:'K / 鼠标右键',spin:'Q',nova:'E'}[step.action]} 释放「${game.actions[step.action].label}」命中木桩。${step.action==='melee'?'冰锤有短暂前摇，瞄准地面圆圈。':step.action==='spin'?'靠近木桩，等待领域脉冲命中。':step.action==='ranged'?'晶核会分裂，冰片命中也能完成。':''}`:step.hint;
      const hint=tutorial.pending?'✓ 完成！马上进入下一项…':`${game.heroId==='frost'?frostHint:step.hint} 木桩不会攻击。`;
      if($('training-hint').textContent!==hint)$('training-hint').textContent=hint;
    }
    $('boss-hud').hidden=!(boss && boss.hp>0 && bossPhase);
    if(boss) {
      $('boss-hp').textContent=`${Math.ceil(Math.max(0,boss.hp))} / ${boss.maxHp}`;
      $('boss-hp-bar').style.width=`${clamp(boss.hp/boss.maxHp,0,1)*100}%`;
      const followup=boss.pending[0];
      $('boss-skill').textContent=`${boss.enraged?'第二阶段 · ':''}${boss.charge?`突进中${boss.charge.enraged?` ${boss.charge.chain}/2`:''} · 侧移或借墙躲避`:boss.cast?`预警 · ${bossCastLabel(boss.cast)}`:followup?`${followup.name==='echo'?'裂地追爆':'第二环弹幕'} · ${followup.remaining.toFixed(1)}s`:'追击中 · 留意地面与弹幕预警'}`;
      $('boss-hud').classList.toggle('enraged',boss.enraged);
    }
    for(const [name,config] of Object.entries(game.actions)) {
      const button=$(`action-${name}`),cd=game.cooldowns[name];
      $(`skill-name-${name}`).textContent=config.label;$(`skill-desc-${name}`).textContent=config.description;
      if(name==='spin' && game.frostField)$('skill-desc-spin').textContent=`领域 ${game.frostField.remaining.toFixed(1)}s · ${game.frostField.pulses}/6 脉冲`;
      if(config.cost)$(`skill-cost-${name}`).textContent=`${config.cost} 能量`;
      button.querySelector('.cooldown-cover').style.transform=`scaleY(${clamp(cd/config.cooldown,0,1)})`;
      button.querySelector('.cooldown-number').textContent=cd>.1 && config.cooldown>1?cd.toFixed(1):'';
      button.classList.toggle('low-energy',p.energy<config.cost);
      button.setAttribute('aria-label',`${config.label}${cd>.1?`，冷却剩余 ${cd.toFixed(1)} 秒`:p.energy<config.cost?'，能量不足':'，可用'}`);
    }
  }

  function showOverlay(html) {
    $('overlay-content').innerHTML=html;$('overlay-content').scrollTop=0;$('overlay').classList.remove('hidden');
  }
  function showStart() {
    const a=game.actions;
    showOverlay(`<section class="tutorial" aria-labelledby="tutorial-title">
      <div class="overlay-kicker">快速上手 · QUICK START</div>
      <h2 id="tutorial-title">先练一练，再出发。</h2>
      <p class="tutorial-goal">跟随光圈和木桩练习，再挑战 ${WAVES.length} 波小怪与 Boss。</p>
      <div class="hero-picker" role="group" aria-label="选择出战英雄">${Object.entries(HEROES).map(([id,hero])=>`<button class="hero-option${id===game.heroId?' selected':''}" id="hero-${id}" aria-pressed="${id===game.heroId}"><span class="hero-option-symbol">${hero.symbol}</span><strong>${hero.label}</strong><small>${hero.role} · ${hero.hp} 生命</small></button>`).join('')}</div>
      <p class="hero-summary">${game.hero.summary}</p>
      <dl class="tutorial-controls">
        <div class="tutorial-move"><dt>自由移动</dt><dd><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd><span>或方向键 ↑ ↓ ← →</span></dd></div>
        <div><dt>近战普攻 · ${a.melee.label}</dt><dd><kbd>J</kbd><span>/ 鼠标左键</span></dd></div>
        <div><dt>远程普攻 · ${a.ranged.label}</dt><dd><kbd>K</kbd><span>/ 鼠标右键</span></dd></div>
        <div><dt>近战技能 · ${a.spin.label}</dt><dd><kbd>Q</kbd><span>消耗 ${a.spin.cost} 能量</span></dd></div>
        <div><dt>远程技能 · ${a.nova.label}</dt><dd><kbd>E</kbd><span>消耗 ${a.nova.cost} 能量</span></dd></div>
      </dl>
      <p class="tutorial-notes">鼠标指向目标；纯键盘自动瞄准。<br><kbd>SPACE</kbd> 冲刺 <span>·</span> <kbd>P</kbd> 暂停 / 继续 <span>·</span> 触屏使用摇杆和技能按钮</p>
      <button class="primary-button" id="training-btn">开始教程 <span>↗</span></button>
      <button class="secondary-button" id="start-btn">开始战斗（跳过教程）</button>
      <p class="overlay-hint">${game.heroId==='frost'?'冰锤短暂凝冰后砸向前方；冲刺可取消前摇。':'近战连续命中可打出三连击；击杀回能。'}<br>教程共 5 项练习，不会受伤；Enter 直接挑战。</p>
    </section>`);
    $('start-btn').addEventListener('click',startGame);
    $('training-btn').addEventListener('click',startTraining);
    for(const id of Object.keys(HEROES))$(`hero-${id}`).addEventListener('click',()=>{
      if(game.selectHero(id)) {clearInput();mouse.active=false;showStart();updateUI();}
    });
  }
  function resetPresentation() {
    clearInput();particles.length=0;effects.length=0;numbers.length=0;shake=0;damageFlash=0;accumulator=0;
    toastTimer=0;$('toast').textContent='';$('toast').classList.remove('show');
    bannerTimer=0;$('wave-banner').classList.remove('show');
    helpOpen=false;savedState='ready';mouse.active=false;
  }
  function openHeroSelection() {
    resetPresentation();game.reset();showStart();resetFrameClock();updateUI();
  }
  function startSession(training) {
    resetPresentation();
    if(training)game.startTutorial();else game.start();
    $('overlay').classList.add('hidden');
    resetFrameClock();
    canvas.focus({preventScroll:true});updateUI();
    if(audio && sound) audio.resume().catch(()=>{});
  }
  function startGame() { startSession(false); }
  function startTraining() { startSession(true); }
  function showTutorialComplete() {
    showOverlay(`<div class="overlay-emblem">✧</div><div class="overlay-kicker">TRAINING COMPLETE</div><h2>练习完成。</h2><p class="overlay-description">你已掌握移动、近远程普攻和 Q / E 技能。<br>准备迎接 ${WAVES.length} 波来袭者与最终 Boss。</p><button class="primary-button" id="tutorial-finish">进入正式战斗 <span>↗</span></button><button class="secondary-button" id="tutorial-retry">再练一次</button><p class="overlay-hint">按 Enter 进入第 1 波 · 正式战斗恢复满生命和能量</p>`);
    $('tutorial-finish').addEventListener('click',startGame);
    $('tutorial-retry').addEventListener('click',startTraining);
  }
  function showEnd(won) {
    showOverlay(`<div class="overlay-emblem">${won?'✧':'◈'}</div><div class="overlay-kicker">${won?'ALL SECTORS CLEARED':'THE LIGHT WILL RETURN'}</div><h2>${won?'长夜，已破。':'光芒暂歇。'}</h2><p class="overlay-description">${game.hero.label} · ${won?`你击退了全部 ${WAVES.length} 波来袭者，并击败了裂界守卫。`:'调整步伐，借助石墙与冲刺，再试一次。'}</p><div class="overlay-stats"><span>本局得分<strong>${formatScore(game.score)}</strong></span><span>击败数量<strong>${game.kills}</strong></span><span>存活时间<strong>${formatTime(game.elapsed)}</strong></span></div><button class="primary-button" id="restart-btn">重新开始 <span>↗</span></button><button class="secondary-button" id="change-hero">更换英雄</button><p class="overlay-hint">按 Enter 重新开始 · 从第 1 波重新挑战</p>`);
    $('restart-btn').addEventListener('click',startGame);
    $('change-hero').addEventListener('click',openHeroSelection);
    updateUI();
  }
  function pauseGame() {
    if(helpOpen)return;
    if(game.phase==='tutorial' && game.tutorial.done){showTutorialComplete();return;}
    if(game.state==='running') {
      game.pause();clearInput();resetFrameClock();
      showOverlay(`<div class="overlay-emblem">Ⅱ</div><div class="overlay-kicker">TAKE A BREATH</div><h2>时间，静止。</h2><p class="overlay-description">怪物、子弹与技能冷却已冻结。<br>下一次出击，由你决定。</p><button class="primary-button" id="resume-btn">继续战斗 <span>↗</span></button><button class="secondary-button" id="reset-btn">重新开始</button><button class="secondary-button" id="change-hero">更换英雄（结束本局）</button><p class="overlay-hint">按 P / Esc 继续 · 重新开始将返回${game.phase==='tutorial'?'教程第 1 项':'第 1 波'}</p>`);
      $('resume-btn').addEventListener('click',pauseGame);
      $('reset-btn').addEventListener('click',()=>game.phase==='tutorial'?startTraining():startGame());
      $('change-hero').addEventListener('click',openHeroSelection);
    } else if(game.state==='paused') {
      game.resume();clearInput();resetFrameClock();$('overlay').classList.add('hidden');canvas.focus({preventScroll:true});
    }
    updateUI();
  }
  function toggleHelp() {
    if(helpOpen) {
      helpOpen=false;
      if(savedState==='running'){game.resume();clearInput();resetFrameClock();$('overlay').classList.add('hidden');canvas.focus({preventScroll:true});}
      else if(savedState==='ready')showStart();
      else if(savedState==='paused'){
        if(game.phase==='tutorial' && game.tutorial.done)showTutorialComplete();
        else {game.resume();pauseGame();}
      }
      else showEnd(savedState==='won');
      updateUI();return;
    }
    const a=game.actions;
    savedState=game.state;helpOpen=true;
    if(game.state==='running')game.pause();clearInput();resetFrameClock();
    showOverlay(`<div class="overlay-kicker">FIELD MANUAL</div><h2>作战手册</h2><div class="help-list"><span><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> 移动<br><small>方向键 / 触屏摇杆也可用</small></span><span><kbd>SPACE</kbd> 闪避冲刺<br><small>短暂无敌 · 冷却 1.6 秒</small></span><span><kbd>J</kbd> / 鼠标左键 · ${a.melee.label}<br><small>${a.melee.description}</small></span><span><kbd>K</kbd> / 鼠标右键 · ${a.ranged.label}<br><small>${a.ranged.description}</small></span><span><kbd>Q</kbd> ${a.spin.label}<br><small>${a.spin.description} · ${a.spin.cost} 能量</small></span><span><kbd>E</kbd> ${a.nova.label}<br><small>${a.nova.description} · ${a.nova.cost} 能量</small></span></div><p class="overlay-description">鼠标指向目标；纯键盘 / 触屏时自动瞄准可见敌人。<br>点击下方按钮也能攻击。石墙阻挡角色和攻击。<br>${game.heroId==='frost'?`霜语者：攻击使小怪减速 30%。晶核 20 伤害，攻击间隔 0.65 秒，命中或飞行 0.6 秒后分裂为 3 枚冰片（各 6 伤害）；远程减速持续 0.6 秒，冰片不重复命中晶核的首个目标。<br>寒霜领域跟随移动 3 秒，每 0.5 秒脉冲 12 伤害，累计 3 次命中冻结小怪 0.6 秒。Boss 只减速 15%，技能仍正常执行。<br>`:''}${game.heroId==='frost'?'凝霜冰锤：前摇 0.24 秒，前方圆形重击造成 52 伤害，冻结小怪 0.35 秒。前摇减速，冲刺或受击可取消；无三连击。':`近战在 1.1 秒内连续命中：${game.hero.comboDamage.join(" / ")} 伤害，第三击范围与击退增强。`}<br>击杀小怪回复 8 能量；冲刺躲过伤害，回复 12 能量并缩短 0.6 秒冷却。<br>后两波远程怪发射三发散射，避开粉色瞄准线。<br>Boss 橙色路径预警后突进，可侧移或借墙阻挡。<br>半血后二阶段：错位双环、二连突进、震击后的脚下追爆，每段都有预警。<br>小怪有 36% 概率掉落血包，走近自动拾取并恢复 16 生命。<br>满血时保留血包。清空${WAVES.length} 波后迎战 Boss，击败 Boss 才能获胜。</p><button class="primary-button" id="close-help">明白了 <span>↗</span></button>`);
    $('close-help').addEventListener('click',toggleHelp);updateUI();
  }

  function controls() {
    const right=keys.has('KeyD')||keys.has('ArrowRight'),left=keys.has('KeyA')||keys.has('ArrowLeft');
    const down=keys.has('KeyS')||keys.has('ArrowDown'),up=keys.has('KeyW')||keys.has('ArrowUp');
    const actions=new Set(held);
    if(keys.has('KeyJ'))actions.add('melee');if(keys.has('KeyK'))actions.add('ranged');
    return {moveX:Number(right)-Number(left)+touch.x,moveY:Number(down)-Number(up)+touch.y,
      aimX:mouse.x,aimY:mouse.y,hasAim:mouse.active,actions};
  }
  function clearInput() {
    keys.clear();held.clear();touch.x=0;touch.y=0;touch.id=null;
    $('joystick-knob').style.transform='translate(0px,0px)';
  }
  function perform(name) {
    if(game.state==='ready'){notify('先点击「开始教程」或「开始战斗」');return;}
    if(game.state!=='running')return;
    game.aim(controls());game.action(name);updateUI();
  }
  function eventToWorld(event) {
    const rect=canvas.getBoundingClientRect(),scale=Math.min(rect.width/W,rect.height/H);
    const left=rect.left+(rect.width-W*scale)/2,top=rect.top+(rect.height-H*scale)/2;
    return {x:clamp((event.clientX-left)/scale,0,W),y:clamp((event.clientY-top)/scale,0,H)};
  }
  const boundKeys=new Set(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','KeyJ','KeyK','KeyQ','KeyE','Space','KeyP','Escape','Enter','KeyH','KeyM']);
  window.addEventListener('keydown',event=>{
    if(!boundKeys.has(event.code)||event.ctrlKey||event.metaKey||event.altKey)return;
    if(event.target instanceof HTMLButtonElement && ['Enter','Space'].includes(event.code))return;
    event.preventDefault();
    if(event.repeat)return;
    if(event.code==='KeyH'){toggleHelp();return;}
    if(event.code==='KeyM'){toggleSound();return;}
    if(event.code==='Escape'&&helpOpen){toggleHelp();return;}
    if(event.code==='KeyP'||event.code==='Escape'){pauseGame();return;}
    if(event.code==='Enter'&&!helpOpen){
      if(['ready','dead','won'].includes(game.state)||game.phase==='tutorial'&&game.tutorial.done)startGame();
      else if(game.state==='paused')pauseGame();return;
    }
    if(game.state!=='running')return;
    keys.add(event.code);
    if(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(event.code)) {
      // Once the pointer leaves, keyboard players regain automatic targeting.
      if(!canvas.matches(':hover'))mouse.active=false;
    }
    if(event.code==='KeyQ')perform('spin');if(event.code==='KeyE')perform('nova');
    if(event.code==='Space'){const c=controls();game.dash(c.moveX,c.moveY);}
  });
  window.addEventListener('keyup',event=>keys.delete(event.code));
  canvas.addEventListener('contextmenu',event=>event.preventDefault());
  canvas.addEventListener('pointermove',event=>{
    if(event.pointerType==='touch')return;
    Object.assign(mouse,eventToWorld(event),{active:true});
  });
  canvas.addEventListener('pointerleave',()=>{mouse.active=false;});
  canvas.addEventListener('pointerdown',event=>{
    if(game.state!=='running')return;
    event.preventDefault();canvas.focus({preventScroll:true});
    Object.assign(mouse,eventToWorld(event),{active:event.pointerType!=='touch'});
    if(event.pointerType==='touch')return;
    if(event.button===0){held.add('melee');perform('melee');}
    if(event.button===2){held.add('ranged');perform('ranged');}
  });
  window.addEventListener('pointerup',event=>{if(event.button===0)held.delete('melee');if(event.button===2)held.delete('ranged');});
  window.addEventListener('pointercancel',()=>held.clear());
  document.querySelectorAll('[data-action]').forEach(button=>{
    button.addEventListener('click',()=>{if(coarse)mouse.active=false;perform(button.dataset.action);button.blur();});
  });
  const joystick=$('joystick');
  function moveJoystick(event) {
    const rect=joystick.getBoundingClientRect(),dx=event.clientX-rect.left-rect.width/2,dy=event.clientY-rect.top-rect.height/2;
    const length=Math.hypot(dx,dy),max=29,scale=length>max?max/length:1;
    touch.x=dx*scale/max;touch.y=dy*scale/max;
    if(length<5){touch.x=0;touch.y=0;}
    $('joystick-knob').style.transform=`translate(${dx*scale}px,${dy*scale}px)`;
  }
  joystick.addEventListener('pointerdown',event=>{
    if(game.state!=='running'||touch.id!==null)return;
    event.preventDefault();touch.id=event.pointerId;joystick.setPointerCapture(event.pointerId);mouse.active=false;moveJoystick(event);
  });
  joystick.addEventListener('pointermove',event=>{if(touch.id===event.pointerId)moveJoystick(event);});
  function releaseJoystick(event){if(touch.id===event.pointerId){touch.id=null;touch.x=0;touch.y=0;$('joystick-knob').style.transform='translate(0px,0px)';}}
  joystick.addEventListener('pointerup',releaseJoystick);joystick.addEventListener('pointercancel',releaseJoystick);
  joystick.addEventListener('lostpointercapture',releaseJoystick);
  $('pause-btn').addEventListener('click',()=>{pauseGame();$('pause-btn').blur();});
  $('training-skip').addEventListener('click',startGame);
  $('help-btn').addEventListener('click',()=>{toggleHelp();$('help-btn').blur();});
  async function toggleSound() {
    try {
      if(!audio){const AudioContext=window.AudioContext||window.webkitAudioContext;if(!AudioContext)throw new Error('Unsupported');audio=new AudioContext();}
      sound=!sound;if(sound)await audio.resume();
      $('sound-btn').querySelector('.sound-slash').style.display=sound?'none':'';
      $('sound-btn').setAttribute('aria-label',sound?'关闭音效':'开启音效');
      $('sound-btn').setAttribute('aria-pressed',String(sound));
      if(sound)playTone(660,.15);
    } catch(_){sound=false;notify('当前浏览器无法播放音效');}
    $('sound-btn').blur();
  }
  $('sound-btn').addEventListener('click',toggleSound);
  $('fullscreen-btn').addEventListener('click',async()=>{
    try {
      if(document.fullscreenElement)await document.exitFullscreen();
      else if($('canvas-wrap').requestFullscreen)await $('canvas-wrap').requestFullscreen();
      else notify('当前浏览器不支持全屏，请使用横屏游玩');
    } catch(_){notify('暂时无法进入全屏');}
    $('fullscreen-btn').blur();
  });
  function onBlur(){clearInput();mouse.active=false;if(game.state==='running'&&!helpOpen)pauseGame();}
  window.addEventListener('blur',onBlur);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)onBlur();});

  function resize() {
    const rect=canvas.getBoundingClientRect();
    const ratio=Math.min(2,window.devicePixelRatio||1),scale=Math.min(rect.width/W,rect.height/H);
    // Keep the logical world constant, independent of viewport size and pixel density.
    canvas.width=Math.max(1,Math.round(W*scale*ratio));canvas.height=Math.max(1,Math.round(H*scale*ratio));
    render();
  }
  new ResizeObserver(resize).observe($('canvas-wrap'));
  function resetFrameClock() {
    accumulator=0;
    previous=performance.now();
  }
  function frame(timestamp) {
    const dt=Math.min(.06,Math.max(0,(timestamp-previous)/1000));previous=timestamp;
    if(game.state==='running') {
      viewTime+=dt;accumulator+=dt;
      const input=controls();
      while(accumulator>=1/120){game.update(1/120,input);accumulator-=1/120;}
      updateVisuals(dt);
      if(bannerTimer>0){bannerTimer-=dt;if(bannerTimer<=0)$('wave-banner').classList.remove('show');}
    } else {
      accumulator=0;
      if(game.state==='ready')viewTime+=dt;
      if(game.state==='dead'||game.state==='won')updateVisuals(dt);
    }
    if(game.state!=='paused') {
      damageFlash=Math.max(0,damageFlash-dt);
      if(toastTimer>0){toastTimer-=dt;if(toastTimer<=0)$('toast').classList.remove('show');}
    }
    uiTimer+=dt;if(uiTimer>.075){updateUI();uiTimer=0;}
    render();frameId=requestAnimationFrame(frame);
  }
  window.addEventListener('pagehide',()=>{cancelAnimationFrame(frameId);if(audio)audio.suspend().catch(()=>{});});
  window.addEventListener('pageshow',event=>{if(event.persisted){previous=performance.now();frameId=requestAnimationFrame(frame);}});
  showStart();updateUI();resize();frameId=requestAnimationFrame(frame);
})();
