// Web Audio 实时合成音效引擎（SFX-01 ~ SFX-06, UI-08）

export class AudioEngine {
  constructor() {
    this.ctx = null;
    this.muted = false;
  }

  initOrResume() {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    if (!this.ctx) {
      try {
        this.ctx = new AudioCtx();
      } catch {
        this.ctx = null;
        return;
      }
    }
    if (this.ctx && this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
  }

  toggleMute() {
    this.muted = !this.muted;
    return this.muted;
  }

  // SFX-04
  tone(type, f0, f1, d, g, delay = 0) {
    if (this.muted || !this.ctx) return;
    const ctx = this.ctx;
    const now = ctx.currentTime + delay;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = type;
    const startFreq = Math.max(20, f0);
    const endFreq = Math.max(20, f1);
    osc.frequency.setValueAtTime(startFreq, now);
    if (startFreq !== endFreq) {
      osc.frequency.exponentialRampToValueAtTime(endFreq, now + d);
    }

    gain.gain.setValueAtTime(0.0001, now);
    const attackEnd = now + Math.min(0.012, d * 0.5);
    gain.gain.linearRampToValueAtTime(g, attackEnd);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + d);

    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + d + 0.02);
  }

  // SFX-05
  noise(d, centerFreq, g) {
    if (this.muted || !this.ctx) return;
    const ctx = this.ctx;
    const now = ctx.currentTime;
    const sampleCount = Math.max(1, Math.floor(ctx.sampleRate * d));
    const buffer = ctx.createBuffer(1, sampleCount, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < sampleCount; i++) {
      data[i] = (Math.random() * 2 - 1) * (1 - i / sampleCount);
    }

    const src = ctx.createBufferSource();
    src.buffer = buffer;

    const filter = ctx.createBiquadFilter();
    filter.type = 'bandpass';
    filter.frequency.setValueAtTime(centerFreq, now);
    filter.Q.setValueAtTime(1.4, now);

    const gain = ctx.createGain();
    gain.gain.setValueAtTime(g, now);

    src.connect(filter);
    filter.connect(gain);
    gain.connect(ctx.destination);
    src.start(now);
  }

  // SFX-06 全部 33 种音效
  play(name, param = 0) {
    if (this.muted || !this.ctx) return;
    switch (name) {
      case 'slash':
        this.noise(0.09, 1900, 0.14);
        this.tone('triangle', 640, 220, 0.085, 0.085);
        break;
      case 'hit':
        this.tone('sawtooth', 210, 78, 0.11, 0.13);
        this.noise(0.06, 950, 0.14);
        break;
      case 'parry':
        this.tone('square', 1320, 1740, 0.14, 0.11);
        this.tone('triangle', 1920, 1080, 0.2, 0.11, 0.02);
        break;
      case 'warn':
        this.tone('sine', 780, 1140, 0.12, 0.06);
        break;
      case 'slam':
        this.tone('sawtooth', 120, 42, 0.28, 0.18);
        this.noise(0.22, 340, 0.16);
        break;
      case 'jump':
        this.tone('sine', 260, 520, 0.11, 0.09);
        break;
      case 'double_jump':
        this.tone('triangle', 390, 780, 0.13, 0.1);
        this.noise(0.07, 2300, 0.07);
        break;
      case 'wall_jump':
        this.tone('triangle', 310, 620, 0.11, 0.1);
        this.noise(0.05, 1150, 0.09);
        break;
      case 'spring':
        this.tone('sine', 290, 880, 0.22, 0.12);
        this.tone('triangle', 440, 1180, 0.2, 0.08, 0.04);
        break;
      case 'break':
        this.tone('triangle', 980, 320, 0.2, 0.14);
        this.noise(0.16, 2600, 0.16);
        break;
      case 'glide':
        this.noise(0.14, 760, 0.06);
        break;
      case 'dash':
        this.noise(0.13, 1500, 0.13);
        this.tone('sine', 450, 160, 0.13, 0.09);
        break;
      case 'hurt':
        this.tone('sawtooth', 165, 58, 0.24, 0.16);
        this.noise(0.14, 420, 0.16);
        break;
      case 'heal_start':
        this.tone('sine', 350, 560, 0.8, 0.08);
        this.tone('triangle', 525, 700, 0.78, 0.05, 0.05);
        break;
      case 'heal_done':
        this.tone('sine', 523, 784, 0.18, 0.12);
        this.tone('sine', 784, 1046, 0.24, 0.11, 0.08);
        this.tone('triangle', 1046, 1318, 0.25, 0.09, 0.15);
        break;
      case 'god_on':
        this.tone('triangle', 587, 880, 0.16, 0.11);
        this.tone('sine', 880, 1175, 0.26, 0.10, 0.08);
        break;
      case 'god_off':
        this.tone('triangle', 660, 392, 0.18, 0.09);
        break;
      case 'god_block':
        this.tone('sine', 1240, 1860, 0.11, 0.08);
        this.tone('triangle', 930, 1390, 0.09, 0.05, 0.02);
        break;
      case 'bench':
        this.tone('sine', 440, 554, 0.22, 0.1);
        this.tone('sine', 554, 659, 0.25, 0.1, 0.1);
        this.tone('sine', 659, 880, 0.35, 0.1, 0.2);
        break;
      case 'arena_clear':
        this.tone('triangle', 523, 659, 0.18, 0.11);
        this.tone('triangle', 659, 784, 0.2, 0.11, 0.12);
        this.tone('triangle', 784, 1046, 0.32, 0.12, 0.24);
        break;
      case 'shoot':
        this.tone('square', 480, 220, 0.12, 0.065);
        break;
      case 'enemy_death':
        this.tone('sawtooth', 270, 70, 0.18, 0.12);
        this.noise(0.12, 650, 0.13);
        break;
      case 'boss_roar':
        this.tone('sawtooth', 190, 440, 0.35, 0.14);
        this.tone('sawtooth', 320, 125, 0.55, 0.14, 0.15);
        this.noise(0.45, 800, 0.13);
        break;
      case 'boss_void':
        this.tone('sine', 170, 72, 0.22, 0.13);
        this.noise(0.14, 560, 0.11);
        break;
      case 'boss_wave':
        this.tone('sawtooth', 100, 185, 0.42, 0.16);
        this.noise(0.4, 420, 0.15);
        break;
      case 'boss_burst': {
        const f = 130 + 240 * param;
        this.tone('sawtooth', f, Math.max(48, 0.42 * f), 0.19, 0.13);
        this.noise(0.14, 420 + 900 * param, 0.14);
        break;
      }
      case 'boss_core_break':
        this.tone('sawtooth', 160, 32, 1.05, 0.22);
        this.tone('triangle', 320, 56, 0.9, 0.16, 0.03);
        this.tone('sine', 880, 220, 0.65, 0.10, 0.06);
        this.noise(0.95, 340, 0.22);
        break;
      case 'victory_fanfare':
        this.tone('triangle', 392, 392, 0.32, 0.11);
        this.tone('triangle', 494, 494, 0.32, 0.11, 0.16);
        this.tone('triangle', 587, 587, 0.36, 0.12, 0.32);
        this.tone('triangle', 784, 784, 0.85, 0.14, 0.5);
        this.tone('sine', 587, 587, 0.85, 0.08, 0.5);
        this.tone('sine', 392, 392, 0.85, 0.08, 0.5);
        break;
      case 'coin':
        this.tone('sine', 988, 1319, 0.08, 0.09);
        this.tone('triangle', 1319, 1760, 0.11, 0.07, 0.045);
        break;
      case 'buy_ok':
        this.tone('triangle', 523, 659, 0.12, 0.11);
        this.tone('triangle', 659, 784, 0.14, 0.11, 0.07);
        this.tone('sine', 784, 1046, 0.2, 0.11, 0.14);
        break;
      case 'buy_fail':
        this.tone('sawtooth', 190, 140, 0.14, 0.09);
        break;
      case 'equip':
        this.tone('triangle', 660, 880, 0.1, 0.1);
        this.noise(0.05, 1400, 0.06);
        break;
      case 'lucky_dice':
        this.tone('sine', 880, 1319, 0.14, 0.12);
        this.tone('sine', 1319, 1760, 0.2, 0.11, 0.06);
        break;
      default:
        break;
    }
  }
}
