(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  const FRAG_SHADER = `
    precision mediump float;
    varying vec2 vTextureCoord;
    uniform sampler2D uSampler;
    uniform vec2 uShockCenter;
    uniform float uShockTime;
    uniform float uShockStrength;
    uniform float uChromatic;
    uniform float uBloomBoost;

    void main(void) {
      vec2 uv = vTextureCoord;

      // Radial spell shockwave on clash / parry / monolith shatter
      if (uShockTime > 0.0 && uShockTime < 0.65) {
        vec2 dir = uv - uShockCenter;
        float dist = length(dir);
        float radius = uShockTime * 1.15;
        float band = 0.085;
        float diff = dist - radius;
        if (abs(diff) < band && dist > 0.001) {
          float wave = (1.0 - abs(diff) / band);
          float falloff = 1.0 - (uShockTime / 0.65);
          uv += normalize(dir) * sin(diff * 55.0) * 0.012 * wave * falloff * uShockStrength;
        }
      }

      // Small Magic style subtle outer lens dispersion + dynamic impact chromatic aberration
      vec2 centered = vTextureCoord - vec2(0.5);
      float edgeDist = length(centered);
      vec2 radialDir = edgeDist > 0.001 ? normalize(centered) : vec2(1.0, 0.0);
      vec2 caOffset = radialDir * (edgeDist * 0.0012) + vec2(uChromatic * 0.0042, 0.0);

      float r = texture2D(uSampler, uv + caOffset).r;
      float g = texture2D(uSampler, uv).g;
      float b = texture2D(uSampler, uv - caOffset).b;
      float a = texture2D(uSampler, uv).a;
      vec3 col = vec3(r, g, b);

      // Warm golden-hour sunlit highlight bloom lift
      float luma = dot(col, vec3(0.299, 0.587, 0.114));
      if (luma > 0.68) {
        col += col * vec3(1.06, 1.01, 0.90) * (luma - 0.68) * uBloomBoost;
      }

      // Subtle painted canvas / watercolor paper micro-grain
      float grain = fract(sin(dot(vTextureCoord, vec2(12.9898, 78.233))) * 43758.5453);
      col += (grain - 0.5) * 0.014;

      // Gentle periwinkle-tinted storybook vignette (never darkens the sunlit meadow)
      float vig = smoothstep(0.98, 0.30, edgeDist);
      col *= mix(vec3(0.86, 0.88, 0.95), vec3(1.02, 1.015, 1.0), vig);

      gl_FragColor = vec4(col, a);
    }
  `;

  class PostFXController {
    constructor() {
      this.filter = null;
      this.shockTime = 99;
      this.shockStrength = 0;
      this.chromatic = 0;
      this.shockCenter = [0.5, 0.5];

      if (typeof PIXI !== 'undefined' && PIXI.Filter) {
        try {
          this.filter = new PIXI.Filter(null, FRAG_SHADER, {
            uShockCenter: new Float32Array([0.5, 0.5]),
            uShockTime: 99.0,
            uShockStrength: 0.0,
            uChromatic: 0.0,
            uBloomBoost: 0.45
          });
        } catch (e) {
          this.filter = null;
        }
      }
    }

    triggerShockwave(screenNormX, screenNormY, strength = 1.0, chromatic = 1.0) {
      this.shockCenter = [SG.clamp(screenNormX, 0.05, 0.95), SG.clamp(screenNormY, 0.05, 0.95)];
      this.shockTime = 0.01;
      this.shockStrength = strength;
      this.chromatic = Math.max(this.chromatic, chromatic);
    }

    triggerChromatic(amount = 0.8) {
      this.chromatic = Math.max(this.chromatic, amount);
    }

    update(dt) {
      if (this.shockTime < 1.0) {
        this.shockTime += dt;
      }
      if (this.chromatic > 0) {
        this.chromatic = Math.max(0, this.chromatic - dt * 3.8);
      }
      if (this.filter && this.filter.uniforms) {
        this.filter.uniforms.uShockCenter[0] = this.shockCenter[0];
        this.filter.uniforms.uShockCenter[1] = this.shockCenter[1];
        this.filter.uniforms.uShockTime = this.shockTime;
        this.filter.uniforms.uShockStrength = this.shockStrength;
        this.filter.uniforms.uChromatic = this.chromatic;
      }
    }
  }

  SG.PostFXController = PostFXController;
})(window);
