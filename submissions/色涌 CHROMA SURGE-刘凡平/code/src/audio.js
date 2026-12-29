// Tiny procedural sound + music engine (WebAudio, no assets)
export class Audio {
  constructor() {
    this.ctx = null;
    this.enabled = true;
  }

  init() {
    if (this.ctx) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) { this.enabled = false; return; }
    this.ctx = new AC();
    this.master = this.ctx.createGain();
    this.master.gain.value = 0.55;
    this.comp = this.ctx.createDynamicsCompressor();
    this.master.connect(this.comp).connect(this.ctx.destination);
    this.sfx = this.ctx.createGain(); this.sfx.gain.value = 0.9; this.sfx.connect(this.master);
    this.mus = this.ctx.createGain(); this.mus.gain.value = 0.22; this.mus.connect(this.master);
    const len = this.ctx.sampleRate;
    this.noise = this.ctx.createBuffer(1, len, this.ctx.sampleRate);
    const d = this.noise.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
  }

  resume() { this.ctx?.resume(); }

  _noise(t, dur, freq, q, gain, type = 'bandpass', pan = 0) {
    const c = this.ctx;
    const src = c.createBufferSource(); src.buffer = this.noise;
    src.playbackRate.value = 0.8 + Math.random() * 0.4;
    const f = c.createBiquadFilter(); f.type = type; f.frequency.value = freq; f.Q.value = q;
    const g = c.createGain();
    g.gain.setValueAtTime(gain, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + dur);
    let node = src.connect(f).connect(g);
    if (c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; node = node.connect(p); }
    node.connect(this.sfx);
    src.start(t, Math.random() * 0.5, dur + 0.05);
  }

  _tone(t, dur, f0, f1, gain, type = 'sine', dest = this.sfx) {
    const c = this.ctx;
    const o = c.createOscillator(); o.type = type;
    o.frequency.setValueAtTime(f0, t);
    o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur);
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(gain, t + 0.005);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(dest);
    o.start(t); o.stop(t + dur + 0.05);
  }

  play(name, vol = 1, pan = 0) {
    if (!this.ctx || !this.enabled || vol < 0.02) return;
    const t = this.ctx.currentTime;
    switch (name) {
      case 'shoot':
        this._noise(t, 0.08, 2400, 1.2, 0.25 * vol, 'bandpass', pan);
        this._tone(t, 0.06, 620, 240, 0.07 * vol, 'triangle');
        break;
      case 'splat':
        this._noise(t, 0.12, 700, 0.8, 0.22 * vol, 'lowpass', pan);
        break;
      case 'hit':
        this._tone(t, 0.09, 1400, 900, 0.18 * vol, 'square');
        break;
      case 'hurt':
        this._tone(t, 0.18, 300, 120, 0.25 * vol, 'sawtooth');
        this._noise(t, 0.15, 500, 1, 0.2 * vol, 'lowpass');
        break;
      case 'kill':
        this._tone(t, 0.12, 880, 880, 0.18 * vol, 'square');
        this._tone(t + 0.1, 0.25, 1320, 1320, 0.18 * vol, 'square');
        break;
      case 'splode':
        this._noise(t, 0.6, 400, 0.6, 0.6 * vol, 'lowpass', pan);
        this._tone(t, 0.5, 160, 40, 0.5 * vol, 'sine');
        break;
      case 'dive':
        this._noise(t, 0.2, 900, 2, 0.25 * vol, 'bandpass', pan);
        this._tone(t, 0.15, 500, 180, 0.12 * vol, 'sine');
        break;
      case 'surface':
        this._tone(t, 0.12, 200, 600, 0.1 * vol, 'sine');
        break;
      case 'swim':
        this._noise(t, 0.12, 600 + Math.random() * 300, 3, 0.08 * vol, 'bandpass', pan);
        break;
      case 'jump':
        this._tone(t, 0.14, 300, 700, 0.12 * vol, 'triangle');
        break;
      case 'throw':
        this._tone(t, 0.18, 400, 900, 0.12 * vol, 'triangle');
        this._noise(t, 0.15, 1600, 1.5, 0.12 * vol);
        break;
      case 'beep':
        this._tone(t, 0.15, 880, 880, 0.2 * vol, 'square');
        break;
      case 'go':
        this._tone(t, 0.4, 1320, 1320, 0.22 * vol, 'square');
        this._tone(t, 0.4, 660, 660, 0.15 * vol, 'square');
        break;
      case 'special':
        this._tone(t, 0.8, 200, 1600, 0.25 * vol, 'sawtooth');
        this._noise(t + 0.1, 0.9, 800, 0.5, 0.5 * vol, 'lowpass');
        break;
      case 'ready':
        [660, 880, 1320].forEach((f, i) => this._tone(t + i * 0.07, 0.16, f, f, 0.14 * vol, 'triangle'));
        break;
      case 'whistle':
        this._tone(t, 0.7, 2200, 2000, 0.2 * vol, 'sine');
        break;
      case 'crash':
        this._noise(t, 0.5, 900, 0.5, 0.7 * vol, 'lowpass', pan);
        this._noise(t + 0.03, 0.25, 3000, 1.2, 0.3 * vol, 'bandpass', pan);
        this._tone(t, 0.3, 140, 50, 0.4 * vol, 'triangle');
        for (let i = 0; i < 4; i++) this._noise(t + 0.08 + i * 0.07, 0.08, 1500 + Math.random() * 2000, 4, 0.12 * vol, 'bandpass', pan);
        break;
      case 'crack':
        this._noise(t, 0.12, 2500, 3, 0.35 * vol, 'bandpass', pan);
        this._tone(t, 0.08, 400, 200, 0.12 * vol, 'square');
        break;
      case 'boing':
        this._tone(t, 0.35, 180, 720, 0.3 * vol, 'sine');
        this._tone(t + 0.02, 0.3, 360, 1100, 0.12 * vol, 'triangle');
        break;
      case 'djump':
        this._tone(t, 0.12, 500, 1100, 0.12 * vol, 'triangle');
        this._noise(t, 0.1, 1200, 2, 0.12 * vol, 'bandpass', pan);
        break;
      case 'pickup':
        [784, 988, 1175, 1568].forEach((f, i) => this._tone(t + i * 0.05, 0.14, f, f, 0.14 * vol, 'square'));
        break;
      case 'shieldhit':
        this._tone(t, 0.12, 1800, 1200, 0.12 * vol, 'sine');
        this._tone(t, 0.12, 2400, 1700, 0.06 * vol, 'sine');
        break;
      case 'empty':
        this._tone(t, 0.05, 200, 150, 0.08 * vol, 'square');
        break;
    }
  }

  // simple upbeat loop: kick / hats / bass / arp
  startMusic(bpm = 128) {
    if (!this.ctx || this.musicOn) return;
    this.musicOn = true;
    const c = this.ctx;
    const spb = 60 / bpm / 2; // eighth notes
    let step = 0;
    let next = c.currentTime + 0.1;
    const roots = [45, 41, 43, 40]; // A F G E (midi)
    const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);
    const tick = () => {
      if (!this.musicOn) return;
      while (next < c.currentTime + 0.25) {
        const bar = Math.floor(step / 16) % 4;
        const s = step % 16;
        const root = roots[bar];
        if (s % 4 === 0) this._tone(next, 0.22, 140, 45, 0.6, 'sine', this.mus);
        if (s % 2 === 1) {
          const src = c.createBufferSource(); src.buffer = this.noise;
          const f = c.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 7000;
          const g = c.createGain(); g.gain.setValueAtTime(0.12, next); g.gain.exponentialRampToValueAtTime(0.001, next + 0.05);
          src.connect(f).connect(g).connect(this.mus); src.start(next, 0, 0.06);
        }
        if (s % 8 === 4) {
          const src = c.createBufferSource(); src.buffer = this.noise;
          const f = c.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 1800;
          const g = c.createGain(); g.gain.setValueAtTime(0.35, next); g.gain.exponentialRampToValueAtTime(0.001, next + 0.16);
          src.connect(f).connect(g).connect(this.mus); src.start(next, 0, 0.18);
        }
        if (s % 2 === 0) this._tone(next, spb * 1.6, mtof(root - 12 + (s % 8 === 6 ? 12 : 0)), mtof(root - 12), 0.22, 'sawtooth', this.mus);
        const arp = [0, 7, 12, 16, 12, 7, 3, 7];
        if (s % 2 === 1 || bar % 2 === 1) this._tone(next, spb * 0.9, mtof(root + 24 + arp[s % 8]), mtof(root + 24 + arp[s % 8]), 0.05, 'square', this.mus);
        next += spb;
        step++;
      }
      this.musTimer = setTimeout(tick, 50);
    };
    tick();
  }

  stopMusic() {
    this.musicOn = false;
    clearTimeout(this.musTimer);
  }
}
