(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class SoundFX {
    constructor() {
      this.ctx = null;
      this.muted = false;
    }

    init() {
      if (this.ctx) {
        if (this.ctx.state === 'suspended') {
          this.ctx.resume().catch(() => {});
        }
        return;
      }
      const AudioCtx = global.AudioContext || global.webkitAudioContext;
      if (!AudioCtx) return;
      try {
        this.ctx = new AudioCtx();
      } catch (e) {
        this.ctx = null;
      }
    }

    toggleMute() {
      this.muted = !this.muted;
      return this.muted;
    }

    _tone(type, freqStart, freqEnd, duration, gainVal, delay = 0) {
      if (this.muted || !this.ctx) return;
      try {
        const now = this.ctx.currentTime + delay;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freqStart, now);
        if (freqEnd !== freqStart) {
          osc.frequency.exponentialRampToValueAtTime(Math.max(20, freqEnd), now + duration);
        }
        gain.gain.setValueAtTime(0.0001, now);
        gain.gain.linearRampToValueAtTime(gainVal, now + 0.012);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
        osc.connect(gain);
        gain.connect(this.ctx.destination);
        osc.start(now);
        osc.stop(now + duration + 0.02);
      } catch (e) {
        // Ignore in headless environments
      }
    }

    _noise(duration, filterFreq, gainVal) {
      if (this.muted || !this.ctx) return;
      try {
        const sr = this.ctx.sampleRate;
        const len = Math.max(1, Math.floor(sr * duration));
        const buffer = this.ctx.createBuffer(1, len, sr);
        const data = buffer.getChannelData(0);
        for (let i = 0; i < len; i++) {
          data[i] = (Math.random() * 2 - 1) * (1 - i / len);
        }
        const src = this.ctx.createBufferSource();
        src.buffer = buffer;

        const filter = this.ctx.createBiquadFilter();
        filter.type = 'bandpass';
        filter.frequency.value = filterFreq;
        filter.Q.value = 1.4;

        const gain = this.ctx.createGain();
        gain.gain.value = gainVal;

        src.connect(filter);
        filter.connect(gain);
        gain.connect(this.ctx.destination);
        src.start();
      } catch (e) {
        // Ignore
      }
    }

    slash() {
      this._noise(0.09, 1700, 0.16);
      this._tone('triangle', 580, 220, 0.08, 0.08);
    }

    hit() {
      this._tone('sawtooth', 190, 75, 0.11, 0.14);
      this._noise(0.06, 900, 0.15);
    }

    parry() {
      this._tone('square', 1180, 1520, 0.14, 0.12);
      this._tone('triangle', 1760, 980, 0.18, 0.11, 0.02);
    }

    jump() {
      this._tone('sine', 240, 490, 0.11, 0.09);
    }

    doubleJump() {
      this._tone('triangle', 360, 720, 0.13, 0.1);
      this._noise(0.07, 2200, 0.08);
    }

    wallJump() {
      this._tone('triangle', 290, 590, 0.11, 0.1);
      this._noise(0.05, 1100, 0.1);
    }

    glideStart() {
      this._noise(0.14, 700, 0.06);
    }

    dash() {
      this._noise(0.13, 1400, 0.15);
      this._tone('sine', 420, 140, 0.13, 0.09);
    }

    hurt() {
      this._tone('sawtooth', 160, 55, 0.24, 0.18);
      this._noise(0.14, 420, 0.18);
    }

    healCast() {
      this._tone('sine', 330, 520, 0.8, 0.08);
      this._tone('triangle', 495, 660, 0.78, 0.05, 0.05);
    }

    heal() {
      this._tone('sine', 520, 780, 0.18, 0.12);
      this._tone('sine', 780, 1040, 0.24, 0.11, 0.08);
    }

    enemyShoot() {
      this._tone('square', 460, 210, 0.12, 0.07);
    }

    enemyDie() {
      this._tone('sawtooth', 260, 65, 0.18, 0.12);
      this._noise(0.12, 600, 0.14);
    }

    bossScream() {
      this._tone('sawtooth', 190, 430, 0.35, 0.14);
      this._tone('sawtooth', 310, 120, 0.55, 0.14, 0.15);
      this._noise(0.45, 780, 0.14);
    }

    bossVoid() {
      this._tone('sine', 160, 68, 0.22, 0.13);
      this._noise(0.14, 520, 0.11);
    }

    bossWave() {
      this._tone('sawtooth', 95, 175, 0.42, 0.16);
      this._noise(0.4, 380, 0.16);
    }
  }

  SG.SoundFX = SoundFX;
})(window);
