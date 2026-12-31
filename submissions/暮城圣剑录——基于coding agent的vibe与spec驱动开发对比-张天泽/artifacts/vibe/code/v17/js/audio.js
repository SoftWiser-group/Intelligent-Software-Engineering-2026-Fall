(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  const AUDIO_STORAGE_KEY = 'silkGame_v16_audio';
  // D-minor GothicVania dark-fantasy ambient progression (MIDI notes -> Hz)
  const BGM_ARP = [
    50, 57, 62, 65, 64, 62, 57, 53,
    48, 55, 60, 64, 62, 60, 55, 52,
    46, 53, 58, 62, 60, 58, 53, 50,
    45, 52, 57, 61, 64, 61, 57, 52
  ];
  const BGM_BASS = [38, 36, 34, 33];
  const midiToHz = (m) => 440 * Math.pow(2, (m - 69) / 12);

  class SoundFX {
    constructor() {
      this.ctx = null;
      this.masterGain = null;
      this.bgmGain = null;
      this.sfxGain = null;
      this.muted = false;
      this.bgmVolume = 0.55;
      this.sfxVolume = 0.85;
      this.bgmPlaying = false;
      this._bgmTimer = null;
      this._bgmStep = 0;
      this._loadPrefs();
    }

    _loadPrefs() {
      try {
        if (typeof localStorage !== 'undefined') {
          const raw = localStorage.getItem(AUDIO_STORAGE_KEY);
          if (raw) {
            const parsed = JSON.parse(raw);
            if (typeof parsed.bgmVolume === 'number') this.bgmVolume = Math.max(0, Math.min(1, parsed.bgmVolume));
            if (typeof parsed.sfxVolume === 'number') this.sfxVolume = Math.max(0, Math.min(1, parsed.sfxVolume));
            if (typeof parsed.muted === 'boolean') this.muted = parsed.muted;
          }
        }
      } catch (e) {}
    }

    _savePrefs() {
      try {
        if (typeof localStorage !== 'undefined') {
          localStorage.setItem(AUDIO_STORAGE_KEY, JSON.stringify({
            bgmVolume: this.bgmVolume,
            sfxVolume: this.sfxVolume,
            muted: this.muted
          }));
        }
      } catch (e) {}
    }

    _applyVolumes() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime || 0;
      if (this.masterGain) this.masterGain.gain.setValueAtTime(this.muted ? 0 : 1, now);
      if (this.bgmGain) this.bgmGain.gain.setValueAtTime(this.bgmVolume, now);
      if (this.sfxGain) this.sfxGain.gain.setValueAtTime(this.sfxVolume, now);
    }

    init() {
      if (this.ctx) {
        if (this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
        this._applyVolumes();
        return;
      }
      const AudioCtx = global.AudioContext || global.webkitAudioContext;
      if (!AudioCtx) return;
      try {
        this.ctx = new AudioCtx();
        this.masterGain = this.ctx.createGain();
        this.bgmGain = this.ctx.createGain();
        this.sfxGain = this.ctx.createGain();
        this.bgmGain.connect(this.masterGain);
        this.sfxGain.connect(this.masterGain);
        this.masterGain.connect(this.ctx.destination);
        this._applyVolumes();
      } catch (e) {
        this.ctx = null;
      }
    }

    setBgmVolume(v) {
      const clamped = Math.max(0, Math.min(1, Number(v)));
      if (!Number.isNaN(clamped)) this.bgmVolume = clamped;
      this._applyVolumes();
      this._savePrefs();
      return this.bgmVolume;
    }

    setSfxVolume(v) {
      const clamped = Math.max(0, Math.min(1, Number(v)));
      if (!Number.isNaN(clamped)) this.sfxVolume = clamped;
      this._applyVolumes();
      this._savePrefs();
      return this.sfxVolume;
    }

    getBgmVolume() { return this.bgmVolume; }
    getSfxVolume() { return this.sfxVolume; }

    toggleMute() {
      this.muted = !this.muted;
      this._applyVolumes();
      this._savePrefs();
      return this.muted;
    }

    startBgm() {
      this.bgmPlaying = true;
      if (this._bgmTimer) return;
      const stepFn = () => {
        if (!this.bgmPlaying || !this.ctx || !this.bgmGain || this.muted || this.bgmVolume <= 0.005) return;
        if (this.ctx.state === 'suspended') return;
        try {
          const now = this.ctx.currentTime;
          const idx = this._bgmStep % BGM_ARP.length;
          const hz = midiToHz(BGM_ARP[idx]);

          // Soft Gothic harpsichord-bell arpeggio note
          const osc = this.ctx.createOscillator();
          const gain = this.ctx.createGain();
          osc.type = 'triangle';
          osc.frequency.setValueAtTime(hz, now);
          gain.gain.setValueAtTime(0.0001, now);
          gain.gain.linearRampToValueAtTime(0.065, now + 0.018);
          gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.34);
          osc.connect(gain);
          gain.connect(this.bgmGain);
          osc.start(now);
          osc.stop(now + 0.36);

          // Warm cathedral root pad every 8 steps
          if (idx % 8 === 0) {
            const bassHz = midiToHz(BGM_BASS[Math.floor(idx / 8) % BGM_BASS.length]);
            const bOsc = this.ctx.createOscillator();
            const bGain = this.ctx.createGain();
            bOsc.type = 'sine';
            bOsc.frequency.setValueAtTime(bassHz, now);
            bGain.gain.setValueAtTime(0.0001, now);
            bGain.gain.linearRampToValueAtTime(0.09, now + 0.14);
            bGain.gain.exponentialRampToValueAtTime(0.0001, now + 1.95);
            bOsc.connect(bGain);
            bGain.connect(this.bgmGain);
            bOsc.start(now);
            bOsc.stop(now + 2.0);
          }
          this._bgmStep++;
        } catch (e) {}
      };
      this._bgmTimer = global.setInterval ? global.setInterval(stepFn, 260) : null;
    }

    stopBgm() {
      this.bgmPlaying = false;
      if (this._bgmTimer && global.clearInterval) {
        global.clearInterval(this._bgmTimer);
        this._bgmTimer = null;
      }
    }

    _tone(type, freqStart, freqEnd, duration, gainVal, delay = 0) {
      if (this.muted || this.sfxVolume <= 0.001 || !this.ctx) return;
      try {
        const now = this.ctx.currentTime + delay;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freqStart, now);
        if (freqEnd !== freqStart) osc.frequency.exponentialRampToValueAtTime(Math.max(20, freqEnd), now + duration);
        gain.gain.setValueAtTime(0.0001, now);
        gain.gain.linearRampToValueAtTime(gainVal, now + 0.012);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
        osc.connect(gain);
        gain.connect(this.sfxGain || this.ctx.destination);
        osc.start(now);
        osc.stop(now + duration + 0.02);
      } catch (e) {}
    }

    _noise(duration, filterFreq, gainVal) {
      if (this.muted || this.sfxVolume <= 0.001 || !this.ctx) return;
      try {
        const sr = this.ctx.sampleRate;
        const len = Math.max(1, Math.floor(sr * duration));
        const buffer = this.ctx.createBuffer(1, len, sr);
        const data = buffer.getChannelData(0);
        for (let i = 0; i < len; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / len);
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
        gain.connect(this.sfxGain || this.ctx.destination);
        src.start();
      } catch (e) {}
    }

    slash() { this._noise(0.09, 1900, 0.14); this._tone('triangle', 640, 220, 0.085, 0.085); }
    hit() { this._tone('sawtooth', 210, 78, 0.11, 0.13); this._noise(0.06, 950, 0.14); }
    parry() {
      this._tone('square', 1320, 1740, 0.14, 0.11);
      this._tone('triangle', 1920, 1080, 0.2, 0.11, 0.02);
    }
    telegraph() { this._tone('sine', 780, 1140, 0.12, 0.06); }
    heavySlam() { this._tone('sawtooth', 120, 42, 0.28, 0.18); this._noise(0.22, 340, 0.16); }
    jump() { this._tone('sine', 260, 520, 0.11, 0.09); }
    doubleJump() { this._tone('triangle', 390, 780, 0.13, 0.1); this._noise(0.07, 2300, 0.07); }
    wallJump() { this._tone('triangle', 310, 620, 0.11, 0.1); this._noise(0.05, 1150, 0.09); }
    spring() { this._tone('sine', 290, 880, 0.22, 0.12); this._tone('triangle', 440, 1180, 0.2, 0.08, 0.04); }
    shatter() { this._tone('triangle', 980, 320, 0.2, 0.14); this._noise(0.16, 2600, 0.16); }
    glideStart() { this._noise(0.14, 760, 0.06); }
    dash() { this._noise(0.13, 1500, 0.13); this._tone('sine', 450, 160, 0.13, 0.09); }
    hurt() { this._tone('sawtooth', 165, 58, 0.24, 0.16); this._noise(0.14, 420, 0.16); }
    healCast() { this._tone('sine', 350, 560, 0.8, 0.08); this._tone('triangle', 525, 700, 0.78, 0.05, 0.05); }
    heal() {
      this._tone('sine', 523, 784, 0.18, 0.12);
      this._tone('sine', 784, 1046, 0.24, 0.11, 0.08);
      this._tone('triangle', 1046, 1318, 0.25, 0.09, 0.15);
    }
    godToggle(enabled) {
      if (enabled) {
        this._tone('triangle', 587, 880, 0.16, 0.11);
        this._tone('sine', 880, 1175, 0.26, 0.10, 0.08);
      } else {
        this._tone('triangle', 660, 392, 0.18, 0.09);
      }
    }
    godDeflect() {
      this._tone('sine', 1240, 1860, 0.11, 0.08);
      this._tone('triangle', 930, 1390, 0.09, 0.05, 0.02);
    }
    benchRest() {
      this._tone('sine', 440, 554, 0.22, 0.1);
      this._tone('sine', 554, 659, 0.25, 0.1, 0.1);
      this._tone('sine', 659, 880, 0.35, 0.1, 0.2);
    }
    arenaClear() {
      this._tone('triangle', 523, 659, 0.18, 0.11);
      this._tone('triangle', 659, 784, 0.2, 0.11, 0.12);
      this._tone('triangle', 784, 1046, 0.32, 0.12, 0.24);
    }
    enemyShoot() { this._tone('square', 480, 220, 0.12, 0.065); }
    enemyDie() { this._tone('sawtooth', 270, 70, 0.18, 0.12); this._noise(0.12, 650, 0.13); }
    bossScream() {
      this._tone('sawtooth', 190, 440, 0.35, 0.14);
      this._tone('sawtooth', 320, 125, 0.55, 0.14, 0.15);
      this._noise(0.45, 800, 0.13);
    }
    bossVoid() { this._tone('sine', 170, 72, 0.22, 0.13); this._noise(0.14, 560, 0.11); }
    bossWave() { this._tone('sawtooth', 100, 185, 0.42, 0.16); this._noise(0.4, 420, 0.15); }
    bossDeathPulse(progress = 0) {
      const f = 130 + progress * 240;
      this._tone('sawtooth', f, Math.max(48, f * 0.42), 0.19, 0.13);
      this._noise(0.14, 420 + progress * 900, 0.14);
    }
    bossDeathBoom() {
      this._tone('sawtooth', 160, 32, 1.05, 0.22);
      this._tone('triangle', 320, 56, 0.9, 0.16, 0.03);
      this._tone('sine', 880, 220, 0.65, 0.10, 0.06);
      this._noise(0.95, 340, 0.22);
    }
    victoryFanfare() {
      this._tone('triangle', 392, 392, 0.32, 0.11, 0.0);
      this._tone('triangle', 494, 494, 0.32, 0.11, 0.16);
      this._tone('triangle', 587, 587, 0.36, 0.12, 0.32);
      this._tone('triangle', 784, 784, 0.85, 0.14, 0.50);
      this._tone('sine', 587, 587, 0.85, 0.08, 0.50);
      this._tone('sine', 392, 392, 0.85, 0.08, 0.50);
    }
    coinPickup() {
      this._tone('sine', 988, 1319, 0.08, 0.09);
      this._tone('triangle', 1319, 1760, 0.11, 0.07, 0.045);
    }
    coin() { this.coinPickup(); }
    buySuccess() {
      this._tone('triangle', 523, 659, 0.12, 0.11);
      this._tone('triangle', 659, 784, 0.14, 0.11, 0.07);
      this._tone('sine', 784, 1046, 0.2, 0.11, 0.14);
    }
    buy() { this.buySuccess(); }
    buyFail() {
      this._tone('sawtooth', 190, 140, 0.14, 0.09);
    }
    equipToggle() {
      this._tone('triangle', 660, 880, 0.1, 0.1);
      this._noise(0.05, 1400, 0.06);
    }
    equip() { this.equipToggle(); }
    luckyDodge() {
      this._tone('sine', 880, 1319, 0.14, 0.12);
      this._tone('sine', 1319, 1760, 0.2, 0.11, 0.06);
    }
  }

  SG.SoundFX = SoundFX;
})(window);
