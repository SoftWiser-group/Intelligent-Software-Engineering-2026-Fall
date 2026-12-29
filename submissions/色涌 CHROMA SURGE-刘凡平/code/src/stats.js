// scoring, end-of-match medals, and persistent personal records (localStorage)

export function score(c) {
  const s = c.stats;
  return Math.round(s.painted * 0.25 + s.kills * 50 + s.assists * 20 + s.breaks * 15);
}

const MEDALS = [
  { id: 'mvp', icon: '🏆', name: 'MVP', value: (c) => score(c), min: 1 },
  { id: 'paint', icon: '🎨', name: '涂地王', value: (c) => c.stats.painted, min: 1 },
  { id: 'kill', icon: '⚔️', name: '击倒王', value: (c) => c.stats.kills, min: 1 },
  { id: 'assist', icon: '🤝', name: '助攻王', value: (c) => c.stats.assists, min: 2 },
  { id: 'break', icon: '💥', name: '拆迁王', value: (c) => c.stats.breaks, min: 2 },
  { id: 'streak', icon: '🔥', name: '连杀王', value: (c) => c.stats.bestStreak, min: 3 },
];

export function medals(chars) {
  const out = new Map();
  for (const m of MEDALS) {
    let best = null, bv = -Infinity;
    for (const c of chars) { const v = m.value(c); if (v > bv) { bv = v; best = c; } }
    if (best && bv >= m.min) { if (!out.has(best)) out.set(best, []); out.get(best).push(m); }
  }
  for (const c of chars) {
    if (c.stats.deaths === 0 && c.stats.kills >= 2) { if (!out.has(c)) out.set(c, []); out.get(c).push({ icon: '🛡️', name: '不倒翁' }); }
  }
  return out;
}

const KEY = 'chromaSurge.records.v1';

export class Records {
  constructor() {
    this.data = { played: 0, wins: 0, best: { score: 0, paint: 0, kills: 0, streak: 0 }, totals: { paint: 0, kills: 0 }, history: [] };
    try {
      const raw = localStorage.getItem(KEY);
      if (raw) Object.assign(this.data, JSON.parse(raw));
    } catch (e) { /* storage unavailable */ }
  }

  snapshot() { return JSON.parse(JSON.stringify(this.data.best)); }

  // returns list of broken record labels
  add(e) {
    const d = this.data;
    d.played++;
    if (e.win) d.wins++;
    d.totals.paint += e.paint;
    d.totals.kills += e.kills;
    const broken = [];
    const chk = (k, label) => { if (e[k] > d.best[k]) { if (d.played > 1 && d.best[k] > 0) broken.push(`${label} ${e[k]}`); d.best[k] = e[k]; } };
    chk('score', '最高得分');
    chk('paint', '最高涂地');
    chk('kills', '最多击倒');
    chk('streak', '最长连杀');
    d.history.push(e);
    d.history.sort((a, b) => b.score - a.score);
    d.history = d.history.slice(0, 10);
    try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (err) { /* ignore */ }
    return broken;
  }
}
