/*
 * Dungeon Explorer — small procedural WebAudio soundscape.
 * Everything is synthesized; there are no audio files to load.
 */
(function (root) {
  "use strict";

  const STORAGE_KEY = "dungeon-explorer:muted";

  class DungeonAudio {
    constructor() {
      this.ctx = null;
      this.bus = null;
      this.master = null;
      this.compressor = null;
      this.reverb = null;
      this.noiseBuffer = null;
      this.ambientStarted = false;
      this.ambientGain = null;
      this.lastStepAt = 0;
      this.muted = this._readMuted();
    }

    _readMuted() {
      try {
        return root.localStorage.getItem(STORAGE_KEY) === "1";
      } catch (error) {
        return false;
      }
    }

    _storeMuted(muted) {
      try {
        root.localStorage.setItem(STORAGE_KEY, muted ? "1" : "0");
      } catch (error) {
        /* Storage can be unavailable in private contexts. */
      }
    }

    setMuted(muted) {
      this.muted = Boolean(muted);
      this._storeMuted(this.muted);
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this.master.gain.cancelScheduledValues(now);
      this.master.gain.setTargetAtTime(this.muted ? 0.0001 : 0.7, now, 0.025);
      if (!this.muted) {
        if (this.ctx.state === "suspended") this.ctx.resume();
        this._ensureAmbient();
      }
    }

    unlock() {
      if (!this.ctx) this._build();
      if (!this.ctx) return;
      if (this.ctx.state === "suspended") this.ctx.resume();
      this._ensureAmbient();
    }

    _build() {
      const AudioContext = root.AudioContext || root.webkitAudioContext;
      if (!AudioContext) return;

      try {
        this.ctx = new AudioContext();
      } catch (error) {
        this.ctx = null;
        return;
      }

      const ctx = this.ctx;
      this.compressor = ctx.createDynamicsCompressor();
      this.compressor.threshold.value = -18;
      this.compressor.knee.value = 20;
      this.compressor.ratio.value = 5;
      this.compressor.attack.value = 0.004;
      this.compressor.release.value = 0.25;

      this.master = ctx.createGain();
      this.master.gain.value = this.muted ? 0.0001 : 0.7;
      this.master.connect(this.compressor);
      this.compressor.connect(ctx.destination);

      this.bus = ctx.createGain();
      this.bus.gain.value = 0.62;
      this.bus.connect(this.master);

      // A hand-made impulse gives the stone corridors a little tail.
      this.reverb = ctx.createConvolver();
      this.reverb.buffer = this._createImpulse(2.4, 2.7);
      const reverbGain = ctx.createGain();
      reverbGain.gain.value = 0.19;
      this.bus.connect(this.reverb);
      this.reverb.connect(reverbGain);
      reverbGain.connect(this.master);

      this.noiseBuffer = this._createNoiseBuffer(1.4);
    }

    _createNoiseBuffer(seconds) {
      const ctx = this.ctx;
      const length = Math.max(1, Math.floor(ctx.sampleRate * seconds));
      const buffer = ctx.createBuffer(1, length, ctx.sampleRate);
      const data = buffer.getChannelData(0);
      for (let i = 0; i < length; i += 1) {
        data[i] = Math.random() * 2 - 1;
      }
      return buffer;
    }

    _createImpulse(seconds, decay) {
      const ctx = this.ctx;
      const length = Math.max(1, Math.floor(ctx.sampleRate * seconds));
      const impulse = ctx.createBuffer(2, length, ctx.sampleRate);
      for (let channel = 0; channel < 2; channel += 1) {
        const data = impulse.getChannelData(channel);
        for (let i = 0; i < length; i += 1) {
          const envelope = Math.pow(1 - i / length, decay);
          data[i] = (Math.random() * 2 - 1) * envelope;
        }
      }
      return impulse;
    }

    _ensureAmbient() {
      if (!this.ctx || this.ambientStarted || this.muted) return;
      this.ambientStarted = true;
      const ctx = this.ctx;
      const now = ctx.currentTime;
      const ambient = ctx.createGain();
      ambient.gain.setValueAtTime(0.0001, now);
      ambient.gain.exponentialRampToValueAtTime(0.52, now + 4.5);
      ambient.connect(this.master);
      this.ambientGain = ambient;

      const droneFrequencies = [
        { freq: 43.65, type: "sine", volume: 0.028 },
        { freq: 65.41, type: "sine", volume: 0.013 },
        { freq: 87.31, type: "triangle", volume: 0.0045 }
      ];

      droneFrequencies.forEach(function (spec, i) {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        const filter = ctx.createBiquadFilter();
        osc.type = spec.type;
        osc.frequency.value = spec.freq;
        osc.detune.value = i === 2 ? 4 : 0;
        filter.type = "lowpass";
        filter.frequency.value = 260;
        gain.gain.value = spec.volume;
        osc.connect(filter);
        filter.connect(gain);
        gain.connect(ambient);
        osc.start(now);

        // Very slow drift keeps the pad from sounding like a static test tone.
        const lfo = ctx.createOscillator();
        const lfoGain = ctx.createGain();
        lfo.type = "sine";
        lfo.frequency.value = 0.035 + i * 0.017;
        lfoGain.gain.value = spec.freq * 0.006;
        lfo.connect(lfoGain);
        lfoGain.connect(osc.frequency);
        lfo.start(now);
      });

      // Air moving through empty corridors.
      const wind = ctx.createBufferSource();
      const windFilter = ctx.createBiquadFilter();
      const windGain = ctx.createGain();
      wind.buffer = this.noiseBuffer;
      wind.loop = true;
      windFilter.type = "bandpass";
      windFilter.frequency.value = 320;
      windFilter.Q.value = 0.55;
      windGain.gain.value = 0.0085;
      wind.connect(windFilter);
      windFilter.connect(windGain);
      windGain.connect(ambient);
      wind.start(now);

      const swell = ctx.createOscillator();
      const swellGain = ctx.createGain();
      swell.type = "sine";
      swell.frequency.value = 0.055;
      swellGain.gain.value = 0.0042;
      swell.connect(swellGain);
      swellGain.connect(windGain.gain);
      swell.start(now);
    }

    _tone(frequency, duration, options) {
      if (!this.ctx || this.muted) return;
      const opts = options || {};
      const ctx = this.ctx;
      const now = opts.when !== undefined ? opts.when : ctx.currentTime;
      const attack = opts.attack !== undefined ? opts.attack : 0.008;
      const volume = opts.volume !== undefined ? opts.volume : 0.04;
      const type = opts.type || "sine";

      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      const filter = ctx.createBiquadFilter();
      osc.type = type;
      osc.frequency.setValueAtTime(Math.max(20, frequency), now);
      if (opts.endFrequency) {
        osc.frequency.exponentialRampToValueAtTime(Math.max(20, opts.endFrequency), now + duration);
      }
      filter.type = opts.filter || "lowpass";
      filter.frequency.setValueAtTime(opts.filterFrequency || 4200, now);
      filter.Q.value = 0.4;
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.exponentialRampToValueAtTime(Math.max(0.0002, volume), now + attack);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
      osc.connect(filter);
      filter.connect(gain);
      gain.connect(this.bus);
      osc.start(now);
      osc.stop(now + duration + 0.08);
    }

    _noise(duration, options) {
      if (!this.ctx || this.muted || !this.noiseBuffer) return;
      const opts = options || {};
      const ctx = this.ctx;
      const now = opts.when !== undefined ? opts.when : ctx.currentTime;
      const source = ctx.createBufferSource();
      const filter = ctx.createBiquadFilter();
      const gain = ctx.createGain();
      source.buffer = this.noiseBuffer;
      filter.type = opts.filter || "lowpass";
      filter.frequency.setValueAtTime(opts.frequency || 600, now);
      if (opts.endFrequency) {
        filter.frequency.exponentialRampToValueAtTime(Math.max(40, opts.endFrequency), now + duration);
      }
      filter.Q.value = opts.q || 0.7;
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.exponentialRampToValueAtTime(Math.max(0.0002, opts.volume || 0.025), now + 0.006);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
      source.connect(filter);
      filter.connect(gain);
      gain.connect(this.bus);
      source.start(now);
      source.stop(now + duration + 0.03);
    }

    click() {
      this._tone(420, 0.045, { type: "triangle", volume: 0.025, filterFrequency: 2200 });
    }

    step() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      if (now - this.lastStepAt < 0.09) return;
      this.lastStepAt = now;
      this._noise(0.055, { filter: "lowpass", frequency: 330, volume: 0.022 });
      this._tone(92, 0.055, { type: "sine", volume: 0.018, endFrequency: 70 });
    }

    bump() {
      this._noise(0.09, { filter: "lowpass", frequency: 180, volume: 0.038 });
      this._tone(68, 0.09, { type: "sine", volume: 0.035, endFrequency: 51 });
    }

    gold() {
      const now = this.ctx ? this.ctx.currentTime : 0;
      this._tone(880, 0.08, { type: "triangle", volume: 0.028, when: now });
      this._tone(1174, 0.12, { type: "triangle", volume: 0.025, when: now + 0.045 });
    }

    shard() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      [523.25, 659.25, 783.99, 1046.5].forEach((freq, i) => {
        this._tone(freq, 0.36, {
          type: "triangle",
          volume: 0.036 - i * 0.003,
          when: now + i * 0.055,
          filterFrequency: 5000
        });
      });
      this._noise(0.2, { filter: "highpass", frequency: 2400, volume: 0.012, when: now });
    }

    shardsComplete() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      [392, 523.25, 659.25, 783.99].forEach((freq, i) => {
        this._tone(freq, 1.1, {
          type: "sine",
          volume: 0.038,
          when: now + i * 0.06,
          attack: 0.05
        });
      });
      this._tone(1567.98, 0.65, { type: "triangle", volume: 0.013, when: now + 0.16 });
    }

    potion() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      [440, 554.37, 659.25].forEach((freq, i) => {
        this._tone(freq, 0.3, { type: "sine", volume: 0.028, when: now + i * 0.05 });
      });
    }

    trap() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._noise(0.32, { filter: "lowpass", frequency: 1200, endFrequency: 160, volume: 0.11, when: now });
      this._tone(95, 0.38, { type: "sawtooth", volume: 0.06, endFrequency: 42, filterFrequency: 380, when: now });
      this._tone(190, 0.1, { type: "square", volume: 0.024, endFrequency: 80, when: now });
    }

    blade(weaponId) {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      // Each weapon gets a slightly different swing: quick hiss for daggers,
      // a broad whoosh for the glaive and a heavy thud for the maul.
      const profiles = {
        daggers: { duration: 0.11, frequency: 3400, endFrequency: 1500, volume: 0.02, tone: 980, endTone: 1560 },
        glaive: { duration: 0.24, frequency: 2100, endFrequency: 620, volume: 0.028, tone: 520, endTone: 880 },
        maul: { duration: 0.22, frequency: 900, endFrequency: 240, volume: 0.04, tone: 260, endTone: 110 },
        ember: { duration: 0.16, frequency: 2600, endFrequency: 900, volume: 0.026, tone: 720, endTone: 1240 }
      };
      const profile = profiles[weaponId] || profiles.ember;
      this._noise(profile.duration, {
        filter: "bandpass",
        frequency: profile.frequency,
        endFrequency: profile.endFrequency,
        q: 1.1,
        volume: profile.volume,
        when: now
      });
      this._tone(profile.tone, profile.duration + 0.02, {
        type: "triangle",
        volume: 0.018,
        endFrequency: profile.endTone,
        filterFrequency: 5200,
        when: now
      });
    }

    weaponPickup() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      [392, 587.33, 783.99].forEach((freq, i) => {
        this._tone(freq, 0.32, {
          type: "triangle",
          volume: 0.03 - i * 0.003,
          when: now + i * 0.055,
          filterFrequency: 4800
        });
      });
      this._noise(0.22, { filter: "highpass", frequency: 2800, volume: 0.01, when: now + 0.03 });
    }

    weaponBreak() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._noise(0.28, {
        filter: "bandpass",
        frequency: 2400,
        endFrequency: 380,
        q: 0.9,
        volume: 0.045,
        when: now
      });
      this._tone(330, 0.3, {
        type: "sawtooth",
        volume: 0.028,
        endFrequency: 92,
        filterFrequency: 900,
        when: now
      });
    }

    sentryAlert() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._noise(0.24, { filter: "lowpass", frequency: 420, endFrequency: 180, volume: 0.05, when: now });
      this._tone(116.54, 0.5, {
        type: "sawtooth",
        volume: 0.028,
        endFrequency: 98,
        filterFrequency: 620,
        when: now
      });
      this._tone(61.74, 0.65, { type: "sine", volume: 0.04, endFrequency: 52, when: now + 0.04 });
    }

    sentryCrack() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._noise(0.2, {
        filter: "bandpass",
        frequency: 1700,
        endFrequency: 700,
        q: 1.3,
        volume: 0.05,
        when: now
      });
      this._tone(196, 0.22, { type: "square", volume: 0.018, endFrequency: 146, when: now + 0.01 });
    }

    sentryStrike() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._noise(0.36, { filter: "lowpass", frequency: 900, endFrequency: 120, volume: 0.095, when: now });
      this._tone(98, 0.4, { type: "sawtooth", volume: 0.05, endFrequency: 44, filterFrequency: 320, when: now });
    }

    batAlert() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      [1568, 1975, 1760].forEach((freq, i) => {
        this._tone(freq, 0.09, {
          type: "sawtooth",
          volume: 0.012,
          endFrequency: freq * 1.18,
          filterFrequency: 3600,
          when: now + i * 0.055
        });
      });
    }

    batStrike() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._noise(0.28, {
        filter: "bandpass",
        frequency: 2600,
        endFrequency: 700,
        q: 0.8,
        volume: 0.055,
        when: now
      });
      this._tone(220, 0.24, { type: "triangle", volume: 0.03, endFrequency: 110, when: now });
    }

    wispSlain() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._noise(0.34, {
        filter: "highpass",
        frequency: 1900,
        endFrequency: 5200,
        volume: 0.014,
        when: now
      });
      [329.63, 493.88, 659.25, 987.77].forEach((freq, i) => {
        this._tone(freq, 0.42, {
          type: "sine",
          volume: 0.02 - i * 0.002,
          when: now + i * 0.045,
          attack: 0.012,
          filterFrequency: 3600
        });
      });
    }

    wispWhisper() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._noise(0.42, {
        filter: "bandpass",
        frequency: 1500,
        endFrequency: 720,
        q: 2.4,
        volume: 0.008,
        when: now
      });
      this._tone(392, 0.36, {
        type: "sine",
        volume: 0.007,
        endFrequency: 352,
        filterFrequency: 1200,
        when: now
      });
    }

    wispAlert() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._tone(233.08, 0.5, { type: "triangle", volume: 0.02, endFrequency: 220, filterFrequency: 900, when: now });
      this._tone(311.13, 0.62, { type: "sine", volume: 0.012, endFrequency: 293.66, when: now + 0.07 });
      this._noise(0.5, { filter: "bandpass", frequency: 1800, endFrequency: 900, q: 1.8, volume: 0.011, when: now });
    }

    wispStrike() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._noise(0.4, { filter: "lowpass", frequency: 1100, endFrequency: 140, volume: 0.085, when: now });
      this._tone(138.59, 0.42, { type: "sawtooth", volume: 0.05, endFrequency: 46, filterFrequency: 340, when: now });
      this._tone(207.65, 0.24, { type: "square", volume: 0.016, endFrequency: 98, when: now + 0.015 });
    }

    wispBanish() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      [659.25, 493.88, 329.63].forEach((freq, i) => {
        this._tone(freq, 0.34, {
          type: "sine",
          volume: 0.016 - i * 0.003,
          when: now + i * 0.06,
          endFrequency: freq * 0.72,
          filterFrequency: 2200
        });
      });
      this._noise(0.3, { filter: "highpass", frequency: 2400, volume: 0.007, when: now });
    }

    achievement() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      [659.25, 830.61, 987.77, 1318.51].forEach((freq, i) => {
        this._tone(freq, 1.05, {
          type: "triangle",
          volume: 0.022,
          when: now + i * 0.075,
          attack: 0.02,
          filterFrequency: 5200
        });
      });
      this._noise(0.55, { filter: "highpass", frequency: 2600, volume: 0.008, when: now + 0.1 });
    }

    portal() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      [261.63, 329.63, 392, 523.25].forEach((freq, i) => {
        this._tone(freq, 1.25, {
          type: "sine",
          volume: 0.025,
          when: now + i * 0.04,
          attack: 0.07
        });
      });
      this._noise(0.7, { filter: "bandpass", frequency: 850, volume: 0.012, when: now });
    }

    floorClear() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      [392, 523.25, 659.25, 783.99, 1046.5].forEach((freq, i) => {
        this._tone(freq, 0.8, {
          type: "triangle",
          volume: 0.032,
          when: now + i * 0.085
        });
      });
      this._noise(0.65, { filter: "highpass", frequency: 1700, volume: 0.014, when: now + 0.15 });
    }

    death() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      this._tone(130.81, 1.8, { type: "sawtooth", volume: 0.045, endFrequency: 38, filterFrequency: 240, when: now });
      this._tone(196, 1.4, { type: "sine", volume: 0.034, endFrequency: 55, when: now + 0.1 });
      this._noise(1.2, { filter: "lowpass", frequency: 280, endFrequency: 70, volume: 0.04, when: now });
    }

    victory() {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      const chords = [
        [261.63, 329.63, 392, 523.25],
        [349.23, 440, 523.25, 698.46],
        [392, 493.88, 587.33, 783.99],
        [523.25, 659.25, 783.99, 1046.5]
      ];
      chords.forEach(function (chord, c) {
        chord.forEach(function (freq) {
          this._tone(freq, 1.6, {
            type: "triangle",
            volume: 0.024,
            when: now + c * 0.28,
            attack: 0.06
          });
        }, this);
      }, this);
      this._noise(1.5, { filter: "highpass", frequency: 1800, volume: 0.012, when: now + 0.6 });
    }
  }

  root.DungeonAudio = DungeonAudio;
})(typeof globalThis !== "undefined" ? globalThis : this);
