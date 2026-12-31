(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  // Crisp pixel-art friendly GothicVania post-processing:
  // Zero resting chromatic dispersion or grain blur so 16-bit sprites remain razor-sharp.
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

      // Radial arcane shockwave on clash / parry / wall shatter / boss defeat
      if (uShockTime > 0.0 && uShockTime < 0.72) {
        vec2 dir = uv - uShockCenter;
        float dist = length(dir);
        float radius = uShockTime * 1.18;
        float band = 0.082;
        float diff = dist - radius;
        if (abs(diff) < band && dist > 0.001) {
          float wave = (1.0 - abs(diff) / band);
          float falloff = 1.0 - (uShockTime / 0.72);
          uv += normalize(dir) * sin(diff * 54.0) * 0.011 * wave * falloff * uShockStrength;
        }
      }

      vec4 centerSample = texture2D(uSampler, uv);
      vec3 col = centerSample.rgb;

      // Dynamic impact-only chromatic split (0 at rest for pixel crispness)
      if (uChromatic > 0.004) {
        vec2 ca = vec2(uChromatic * 0.0046, 0.0);
        col.r = texture2D(uSampler, uv + ca).r;
        col.b = texture2D(uSampler, uv - ca).b;
      }

      // Subtle warm highlight lift on flames, lightning, and golden slashes
      float luma = dot(col, vec3(0.299, 0.587, 0.114));
      if (luma > 0.74) {
        col += col * vec3(1.06, 0.99, 0.92) * (luma - 0.74) * uBloomBoost;
      }

      // Subtle gothic dusk vignette framing the edges without muddying gameplay center
      vec2 centered = vTextureCoord - vec2(0.5);
      float edgeDist = length(centered);
      float vig = smoothstep(0.96, 0.34, edgeDist);
      col *= mix(vec3(0.76, 0.70, 0.84), vec3(1.02, 1.01, 1.01), vig);

      gl_FragColor = vec4(col, centerSample.a);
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
            uBloomBoost: 0.32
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
      if (this.shockTime < 1.2) {
        this.shockTime += dt;
      }
      if (this.chromatic > 0) {
        this.chromatic = Math.max(0, this.chromatic - dt * 3.6);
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
