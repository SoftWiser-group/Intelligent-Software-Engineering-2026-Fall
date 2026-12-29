import { TUNE } from './character.js';
import { ITEMS } from './props.js';
import { score } from './stats.js';

const teamCol = (c) => (c.team === 0 ? 'var(--a)' : 'var(--b)');

const $ = (id) => document.getElementById(id);

export class HUD {
  constructor() {
    this.el = {
      hud: $('hud'), timer: $('timer'), squadA: $('squadA'), squadB: $('squadB'),
      tank: $('tank'), tankfill: $('tankfill'), special: $('special'), specialArc: $('specialArc'),
      hpfill: $('hpfill'), lowink: $('lowink'), banner: $('banner'), respawn: $('respawn'), respawnT: $('respawnT'),
      damage: $('damage'), killfeed: $('killfeed'), hit: $('hitmarker'), cross: $('crosshair'),
      turfA: $('turfA'), turfB: $('turfB'), hint: $('hint'), mini: $('minimapFrame'),
    };
    this.dmg = 0;
    this.lowInkT = 0;
  }

  setColors(cssA, cssB) {
    document.documentElement.style.setProperty('--a', cssA);
    document.documentElement.style.setProperty('--b', cssB);
  }

  buildSquads(chars, player) {
    const mk = (team, el) => {
      el.innerHTML = '';
      for (const c of chars.filter((c) => c.team === team)) {
        const d = document.createElement('div');
        d.className = 'ic' + (c === player ? ' me' : '');
        d.style.background = team === 0 ? 'var(--a)' : 'var(--b)';
        d.title = c.name;
        el.appendChild(d);
        c.hudIcon = d;
      }
    };
    mk(0, this.el.squadA);
    mk(1, this.el.squadB);
  }

  show(v) { this.el.hud.classList.toggle('hidden', !v); }

  banner(text, color = '#fff') {
    const b = this.el.banner;
    b.textContent = text;
    b.style.color = color;
    b.classList.remove('show');
    void b.offsetWidth;
    b.classList.add('show');
  }

  feed(html) {
    const d = document.createElement('div');
    d.className = 'k';
    d.innerHTML = html;
    this.el.killfeed.prepend(d);
    setTimeout(() => d.remove(), 4500);
    while (this.el.killfeed.children.length > 5) this.el.killfeed.lastChild.remove();
  }

  hitmarker(kill = false) {
    const h = this.el.hit;
    h.className = '';
    void h.offsetWidth;
    h.className = kill ? 'kill' : 'show';
  }

  toast(text, color = '#fff') {
    const box = document.getElementById('toasts');
    const d = document.createElement('div');
    d.className = 'toast';
    d.style.borderColor = color;
    d.innerHTML = text;
    box.appendChild(d);
    setTimeout(() => d.remove(), 2400);
    while (box.children.length > 3) box.firstChild.remove();
  }

  // live top-5 board (paint leader gets a crown, kill leader a sword)
  renderBoard(game) {
    const cs = [...game.chars];
    const paintLead = cs.reduce((a, b) => (b.stats.painted > a.stats.painted ? b : a));
    const killLead = cs.reduce((a, b) => (b.stats.kills > a.stats.kills ? b : a));
    const rows = cs.sort((a, b) => b.stats.painted - a.stats.painted).slice(0, 5);
    const html = '<div class="bt">涂地榜</div>' + rows.map((c, i) => `<div class="br ${c.isPlayer ? 'me' : ''}">
      <span class="rk">${i + 1}</span><i style="background:${teamCol(c)}"></i><b>${c.name}</b>
      <span class="tag">${c === paintLead && c.stats.painted > 0 ? '👑' : ''}${c === killLead && c.stats.kills > 0 ? '⚔️' : ''}</span>
      <span>${Math.round(c.stats.painted * 0.25)}p</span><span class="k">${c.stats.kills}</span></div>`).join('');
    const pr = [...game.chars].sort((a, b) => b.stats.painted - a.stats.painted).indexOf(game.player);
    document.getElementById('board').innerHTML = html + (pr >= 5 ? `<div class="br me"><span class="rk">${pr + 1}</span><i style="background:var(--a)"></i><b>${game.player.name}</b><span class="tag"></span><span>${Math.round(game.player.stats.painted * 0.25)}p</span><span class="k">${game.player.stats.kills}</span></div>` : '');
  }

  showScoreboard(show, game) {
    const el = document.getElementById('scoreboard');
    el.classList.toggle('hidden', !show);
    if (!show) return;
    this.sbT = (this.sbT || 0) - 1;
    if (this.sbT > 0) return;
    this.sbT = 10;
    const [ca, cb] = game.paint.coverage();
    const team = (t, cov) => {
      const cs = game.chars.filter((c) => c.team === t).sort((a, b) => score(b) - score(a));
      return `<div class="sbteam" style="--tc:${t === 0 ? 'var(--a)' : 'var(--b)'}">
        <div class="sbh"><b>${t === 0 ? '我方' : '敌方'}</b><span>${(cov * 100).toFixed(1)}%</span></div>
        <div class="sbr head"><span>名字</span><span>得分</span><span>涂地</span><span>击倒</span><span>助攻</span><span>倒下</span><span>连杀</span><span>拆除</span></div>
        ${cs.map((c) => `<div class="sbr ${c.isPlayer ? 'me' : ''} ${c.dead ? 'dead' : ''}"><b>${c.name}</b><span>${score(c)}</span><span>${Math.round(c.stats.painted * 0.25)}p</span>
          <span>${c.stats.kills}</span><span>${c.stats.assists}</span><span>${c.stats.deaths}</span><span>${c.streak}<small>/${c.stats.bestStreak}</small></span><span>${c.stats.breaks}</span></div>`).join('')}
      </div>`;
    };
    el.innerHTML = `<div class="sbtitle">排行榜</div>${team(0, ca)}${team(1, cb)}`;
  }

  renderRecords(rec) {
    const d = rec.data;
    const wr = d.played ? Math.round((d.wins / d.played) * 100) : 0;
    const hist = d.history.slice(0, 5).map((e, i) => `<div class="hr"><span class="rk">${i + 1}</span><span class="${e.win ? 'w' : 'l'}">${e.win ? '胜' : '负'}</span>
      <b>${e.score}</b><span>🎨${e.paint}p</span><span>⚔️${e.kills}</span><span class="muted">${new Date(e.t).toLocaleDateString()}</span></div>`).join('');
    document.getElementById('recordsBody').innerHTML = `
      <div class="recgrid">
        <div><small>场次</small><b>${d.played}</b></div><div><small>胜率</small><b>${wr}%</b></div>
        <div><small>最高得分</small><b>${d.best.score}</b></div><div><small>最高涂地</small><b>${d.best.paint}p</b></div>
        <div><small>最多击倒</small><b>${d.best.kills}</b></div><div><small>最长连杀</small><b>${d.best.streak}</b></div>
      </div>
      <div class="histt">最佳战绩 TOP 5</div>${hist || '<div class="muted">还没有战绩，去打一局吧！</div>'}`;
  }

  hurt(amount) { this.dmg = Math.min(1, this.dmg + amount / 60); }
  flashLowInk() { this.lowInkT = 1.6; }

  update(dt, game) {
    const p = game.player;
    const t = Math.max(0, game.timeLeft);
    const m = Math.floor(t / 60), s = Math.floor(t % 60);
    this.el.timer.textContent = `${m}:${String(s).padStart(2, '0')}`;
    this.el.timer.classList.toggle('urgent', t <= 10 && game.state === 'playing');
    this.el.tankfill.style.height = `${p.ink}%`;
    this.el.tank.classList.toggle('low', p.ink < 15);
    const sp = p.special / TUNE.specialMax;
    this.el.specialArc.style.strokeDashoffset = `${264 * (1 - sp)}`;
    this.el.special.classList.toggle('ready', sp >= 1);
    this.el.hpfill.style.width = `${Math.max(0, p.hp)}%`;
    this.dmg = Math.max(0, this.dmg - dt * 1.2);
    const lowHp = p.dead ? 0 : (1 - p.hp / 100) * 0.6;
    this.el.damage.style.opacity = Math.min(1, this.dmg + lowHp);
    this.lowInkT -= dt;
    this.el.lowink.classList.toggle('hidden', !(this.lowInkT > 0 && !p.dead));
    this.el.respawn.classList.toggle('hidden', !p.dead || game.state !== 'playing');
    if (p.dead) this.el.respawnT.textContent = Math.max(0, Math.ceil(p.deadTimer));
    for (const c of game.chars) c.hudIcon?.classList.toggle('dead', c.dead);
    const [a, b] = game.paint.coverage();
    this.el.turfA.style.width = `${a * 100}%`;
    this.el.turfB.style.width = `${b * 100}%`;
    this.el.cross.classList.toggle('on-target', !!game.aimOnEnemy);
    this.boardT = (this.boardT || 0) - dt;
    if (this.boardT <= 0) { this.boardT = 0.4; this.renderBoard(game); }
    // active buffs
    const bf = [];
    for (const [k, t] of Object.entries(p.buffs)) {
      if (t <= 0) continue;
      const it = ITEMS[k];
      const extra = k === 'shield' ? ` ${Math.ceil(p.shieldHP)}` : '';
      bf.push(`<div class="buff" style="--bc:${it.color}"><span>${it.icon}</span><b>${it.name}${extra}</b><em>${t.toFixed(1)}s</em><i style="width:${(t / it.dur) * 100}%"></i></div>`);
    }
    const key = bf.join('');
    if (key !== this.lastBuffs) { this.lastBuffs = key; document.getElementById('buffs').innerHTML = key; }
    this.el.hint.classList.toggle('hidden', !!document.pointerLockElement || game.state !== 'playing');
  }
}
