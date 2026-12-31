// 后期滤镜、全屏闪光、特效系统与弹体渲染（AS-14, AS-15, FX-00 ~ FX-23, 补充 2）
import { CANVAS_W, CANVAS_H, PROJECTILE_STYLES } from './constants.js';
import { clamp, decay, randRange } from './physics.js';

const POST_FRAG = `
precision highp float;
varying vec2 vTextureCoord;
uniform sampler2D uSampler;
uniform vec4 inputSize;
uniform vec2 uRes;
uniform vec2 uShockCenter;
uniform float uShockTime;
uniform float uShockStrength;
uniform float uChroma;

void main(void) {
  vec2 scaleToUV = inputSize.xy / uRes;
  vec2 scaleToTex = uRes / inputSize.xy;
  vec2 uv = vTextureCoord * scaleToUV;
  vec2 sampleUV = uv;

  if (uShockTime > 0.0 && uShockTime < 0.72) {
    float ringR = 1.18 * uShockTime;
    vec2 dVec = uv - uShockCenter;
    float dist = length(dVec);
    float diff = dist - ringR;
    if (abs(diff) < 0.082) {
      vec2 dir = dist > 0.0001 ? dVec / dist : vec2(0.0);
      float offset = sin(diff * 54.0) * 0.011 * (1.0 - abs(diff) / 0.082) * (1.0 - uShockTime / 0.72) * uShockStrength;
      sampleUV += dir * offset;
    }
  }

  vec4 col;
  if (uChroma > 0.004) {
    float shift = 0.0046 * uChroma;
    vec2 uvR = clamp(sampleUV + vec2(shift, 0.0), 0.0, 1.0) * scaleToTex;
    vec2 uvG = clamp(sampleUV, 0.0, 1.0) * scaleToTex;
    vec2 uvB = clamp(sampleUV - vec2(shift, 0.0), 0.0, 1.0) * scaleToTex;
    float r = texture2D(uSampler, uvR).r;
    vec4 gSample = texture2D(uSampler, uvG);
    float b = texture2D(uSampler, uvB).b;
    col = vec4(r, gSample.g, b, gSample.a);
  } else {
    col = texture2D(uSampler, clamp(sampleUV, 0.0, 1.0) * scaleToTex);
  }

  float luma = dot(col.rgb, vec3(0.299, 0.587, 0.114));
  if (luma > 0.74) {
    col.rgb += col.rgb * vec3(1.06, 0.99, 0.92) * (luma - 0.74) * 0.32;
  }

  float vig = smoothstep(0.96, 0.34, length(uv - vec2(0.5, 0.5)));
  col.rgb *= mix(vec3(0.76, 0.70, 0.84), vec3(1.02, 1.01, 1.01), vig);

  gl_FragColor = col;
}
`;

const FX_ANIM_DEFAULTS = {
  fx_dark_bolt: { scale: 2.3, startFrame: 0, duration: 0.4, add: true, groundAnchor: true },
  fx_lightning: { scale: 2.9, startFrame: 0, duration: 0.52, add: true, groundAnchor: true },
  fx_fire_bomb: { scale: 2.0, startFrame: 8, duration: 0.38, add: true, groundAnchor: false },
  fx_ghost_vanish: { scale: 2.3, startFrame: 0, duration: 0.36, add: false, groundAnchor: false },
  fx_ghost_appear: { scale: 2.2, startFrame: 0, duration: 0.28, add: false, groundAnchor: false },
  fx_enemy_death: { scale: 1.55, startFrame: 0, duration: 0.44, add: false, groundAnchor: false },
  fx_soul_death: { scale: 1.8, startFrame: 0, duration: 0.42, add: false, groundAnchor: false },
};

export class VFXManager {
  constructor(textures, frames, vfxRoot, flashLayer) {
    this.textures = textures;
    this.frames = frames;

    // AS-13 第 5 步：特效（普通混合 -> Graphics -> ADD）
    this.normalLayer = new PIXI.Container();
    this.gfxLayer = new PIXI.Graphics();
    this.addLayer = new PIXI.Container();
    vfxRoot.addChild(this.normalLayer, this.gfxLayer, this.addLayer);

    // 全屏闪光 AS-15
    this.flashGfx = new PIXI.Graphics();
    flashLayer.addChild(this.flashGfx);
    this.flash = null;

    // 后期滤镜 AS-14
    this.postFilter = new PIXI.Filter(undefined, POST_FRAG, {
      uRes: new Float32Array([CANVAS_W, CANVAS_H]),
      uShockCenter: new Float32Array([0.5, 0.5]),
      uShockTime: -1,
      uShockStrength: 0,
      uChroma: 0,
    });
    this.shockTime = -1;
    this.shockStrength = 0;
    this.chroma = 0;

    this.items = [];
    this.slashes = [];
  }

  clear() {
    for (const it of this.items) {
      if (it.display && it.display.parent) it.display.parent.removeChild(it.display);
      if (it.display && it.display.destroy) it.display.destroy({ children: true });
    }
    this.items.length = 0;
    for (const sl of this.slashes) {
      if (sl.outer.parent) sl.outer.parent.removeChild(sl.outer);
      if (sl.inner.parent) sl.inner.parent.removeChild(sl.inner);
      sl.outer.destroy();
      sl.inner.destroy();
    }
    this.slashes.length = 0;
    this.gfxLayer.clear();
    this.flashGfx.clear();
    this.flash = null;
    this.shockTime = -1;
    this.shockStrength = 0;
    this.chroma = 0;
    this._syncFilter();
  }

  // AS-14 / FX-11
  triggerShockwave(uvX, uvY, strength, chroma) {
    this.postFilter.uniforms.uShockCenter[0] = clamp(uvX, 0, 1);
    this.postFilter.uniforms.uShockCenter[1] = clamp(uvY, 0, 1);
    this.shockTime = 0.001;
    this.shockStrength = strength;
    this.chroma = Math.max(this.chroma, chroma);
    this._syncFilter();
  }

  triggerChroma(strength) {
    this.chroma = Math.max(this.chroma, strength);
    this._syncFilter();
  }

  // AS-15
  triggerFlash(color, duration, peak = 0.55) {
    this.flash = { color, duration, remaining: duration, peak };
  }

  _syncFilter() {
    this.postFilter.uniforms.uShockTime = this.shockTime;
    this.postFilter.uniforms.uShockStrength = this.shockStrength;
    this.postFilter.uniforms.uChroma = this.chroma;
  }

  // FX-00 帧动画特效
  playAnim(key, x, y, opts = {}) {
    const def = FX_ANIM_DEFAULTS[key] || { scale: 1.5, startFrame: 0, duration: 0.35, add: false, groundAnchor: false };
    const frameArr = this.frames[key];
    if (!frameArr || frameArr.length === 0) return null;

    const scale = opts.scale !== undefined ? opts.scale : def.scale;
    const startFrame = opts.startFrame !== undefined ? opts.startFrame : def.startFrame;
    const duration = opts.duration !== undefined ? opts.duration : def.duration;
    const isAdd = opts.add !== undefined ? opts.add : def.add;
    const groundAnchor = opts.groundAnchor !== undefined ? opts.groundAnchor : def.groundAnchor;

    const spr = new PIXI.Sprite(frameArr[startFrame] || frameArr[0]);
    spr.anchor.set(0.5, groundAnchor ? 1 : 0.5);
    spr.position.set(x, groundAnchor ? y + 6 : y);
    spr.scale.set(opts.scaleX !== undefined ? opts.scaleX : scale, opts.scaleY !== undefined ? opts.scaleY : scale);
    if (opts.tint !== undefined) spr.tint = opts.tint;
    if (opts.rotation !== undefined) spr.rotation = opts.rotation;
    if (isAdd) spr.blendMode = PIXI.BLEND_MODES.ADD;

    (isAdd ? this.addLayer : this.normalLayer).addChild(spr);

    const item = {
      kind: 'anim',
      display: spr,
      frames: frameArr,
      startFrame,
      age: 0,
      duration,
      baseAlpha: opts.alpha !== undefined ? opts.alpha : 1,
    };
    this.items.push(item);
    return item;
  }

  // FX-00 圆环
  spawnRing(x, y, maxR, color, duration = 0.24) {
    const spr = new PIXI.Sprite(this.textures.vfx_ring);
    spr.anchor.set(0.5);
    spr.position.set(x, y);
    spr.tint = color;
    spr.blendMode = PIXI.BLEND_MODES.ADD;
    spr.width = 19.2;
    spr.height = 19.2;
    this.addLayer.addChild(spr);
    this.items.push({
      kind: 'ring',
      display: spr,
      age: 0,
      duration,
      maxR,
    });
  }

  // FX-00 闪光
  spawnFlash(x, y, color, size) {
    const sparkFrames = this.frames.fx_spark;
    if (sparkFrames && sparkFrames.length > 0) {
      const sp = new PIXI.Sprite(sparkFrames[0]);
      sp.anchor.set(0.5);
      sp.position.set(x, y);
      const sc = Math.max(1.2, size / 34);
      sp.scale.set(sc);
      sp.rotation = Math.random() * Math.PI * 2;
      sp.tint = color;
      sp.blendMode = PIXI.BLEND_MODES.ADD;
      this.addLayer.addChild(sp);
      this.items.push({
        kind: 'anim',
        display: sp,
        frames: sparkFrames,
        startFrame: 0,
        age: 0,
        duration: sparkFrames.length / 28,
        baseAlpha: 1,
      });
    }

    const glow = new PIXI.Sprite(this.textures.vfx_glow);
    glow.anchor.set(0.5);
    glow.position.set(x, y);
    glow.tint = color;
    glow.blendMode = PIXI.BLEND_MODES.ADD;
    glow.width = 0.75 * size;
    glow.height = 0.75 * size;
    glow.alpha = 0.72;
    this.addLayer.addChild(glow);
    this.items.push({
      kind: 'flash_glow',
      display: glow,
      age: 0,
      duration: 0.18,
      size,
    });
  }

  // FX-00 火花
  spawnSparks(x, y, count, color) {
    for (let i = 0; i < count; i++) {
      const ang = Math.random() * Math.PI * 2;
      const spd = randRange(150, 430);
      const life = randRange(0.22, 0.52);
      const spr = new PIXI.Sprite(this.textures.vfx_pixel);
      spr.anchor.set(0.5);
      spr.position.set(x, y);
      const sz = randRange(3.2, 5.5);
      spr.width = sz;
      spr.height = sz;
      spr.tint = color;
      spr.blendMode = PIXI.BLEND_MODES.ADD;
      this.addLayer.addChild(spr);
      this.items.push({
        kind: 'spark',
        display: spr,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd,
        gravity: 760,
        age: 0,
        duration: life,
      });
    }
  }

  // FX-00 粒子
  spawnParticle(x, y, opts = {}) {
    const ang = opts.angle !== undefined ? opts.angle : Math.random() * Math.PI * 2;
    const spd = opts.speed !== undefined ? opts.speed : randRange(opts.minSpeed ?? 40, opts.maxSpeed ?? 210);
    const vx = opts.vx !== undefined ? opts.vx : Math.cos(ang) * spd;
    const vy = opts.vy !== undefined ? opts.vy : Math.sin(ang) * spd;
    const size = opts.size !== undefined ? opts.size : randRange(opts.minSize ?? 3.3, opts.maxSize ?? 7.2);
    const life = opts.life !== undefined ? opts.life : randRange(opts.minLife ?? 0.2, opts.maxLife ?? 0.55);
    const gravity = opts.gravity !== undefined ? opts.gravity : 240;
    const isAdd = opts.add !== undefined ? opts.add : true;

    const spr = new PIXI.Sprite(this.textures.vfx_pixel);
    spr.anchor.set(0.5);
    spr.position.set(x, y);
    spr.width = size;
    spr.height = size;
    spr.tint = opts.color !== undefined ? opts.color : 0xffffff;
    if (isAdd) spr.blendMode = PIXI.BLEND_MODES.ADD;
    spr.alpha = 0.95;
    (isAdd ? this.addLayer : this.normalLayer).addChild(spr);

    this.items.push({
      kind: 'particle',
      display: spr,
      vx,
      vy,
      gravity,
      drag: opts.drag !== undefined ? opts.drag : 0.96,
      startSize: size,
      age: 0,
      duration: life,
    });
  }

  // FX-00 吸入粒子
  spawnInhale(cx, cy, radius, count, color, life = 0.35) {
    for (let i = 0; i < count; i++) {
      const ang = Math.random() * Math.PI * 2;
      const r = randRange(0.7 * radius, 1.1 * radius);
      const sx = cx + Math.cos(ang) * r;
      const sy = cy + Math.sin(ang) * r;
      const spd = r / life;
      const sz = randRange(4, 6.5);
      const spr = new PIXI.Sprite(this.textures.vfx_pixel);
      spr.anchor.set(0.5);
      spr.position.set(sx, sy);
      spr.width = sz;
      spr.height = sz;
      spr.tint = color;
      spr.blendMode = PIXI.BLEND_MODES.ADD;
      spr.alpha = 0;
      this.addLayer.addChild(spr);
      this.items.push({
        kind: 'inhale',
        display: spr,
        vx: -Math.cos(ang) * spd,
        vy: -Math.sin(ang) * spd,
        age: 0,
        duration: life,
      });
    }
  }

  // FX-00 放射光
  spawnRays(x, y, size, color, duration) {
    const spr = new PIXI.Sprite(this.textures.vfx_rays);
    spr.anchor.set(0.5);
    spr.position.set(x, y);
    spr.tint = color;
    spr.blendMode = PIXI.BLEND_MODES.ADD;
    spr.rotation = Math.random() * Math.PI * 2;
    spr.width = size * 0.65;
    spr.height = size * 0.65;
    spr.alpha = 0;
    this.addLayer.addChild(spr);
    this.items.push({
      kind: 'rays',
      display: spr,
      baseSize: size,
      rotSpeed: Math.random() < 0.5 ? 0.7 : -0.7,
      age: 0,
      duration,
    });
  }

  // FX-00 残影
  spawnAfterimage(sourceSprite, worldX, worldY, tint) {
    if (!sourceSprite || !sourceSprite.texture) return;
    const spr = new PIXI.Sprite(sourceSprite.texture);
    spr.anchor.set(sourceSprite.anchor.x, sourceSprite.anchor.y);
    spr.position.set(worldX, worldY);
    spr.scale.set(sourceSprite.scale.x, sourceSprite.scale.y);
    spr.rotation = sourceSprite.rotation;
    spr.tint = tint;
    spr.blendMode = PIXI.BLEND_MODES.ADD;
    spr.alpha = 0.58;
    this.addLayer.addChild(spr);
    this.items.push({
      kind: 'afterimage',
      display: spr,
      age: 0,
      duration: 0.24,
    });
  }

  // FX-07 刀光（跟随出刀者）
  spawnSlash(owner, radius, rotationRad, flipY, offsetX, offsetY, innerColor) {
    const slashFrames = this.frames.fx_slash;
    if (!slashFrames || slashFrames.length === 0) return;

    const baseScale = Math.max(1.55, radius / 26);

    const outer = new PIXI.Sprite(slashFrames[0]);
    outer.anchor.set(0.5);
    outer.blendMode = PIXI.BLEND_MODES.ADD;
    outer.tint = 0x52dcff;
    outer.alpha = 0.82;
    outer.scale.set(baseScale * 1.12, baseScale * 1.18 * (flipY ? -1 : 1));
    outer.rotation = rotationRad;

    const inner = new PIXI.Sprite(slashFrames[1] || slashFrames[0]);
    inner.anchor.set(0.5);
    inner.blendMode = PIXI.BLEND_MODES.ADD;
    inner.tint = innerColor;
    inner.alpha = 1;
    inner.scale.set(baseScale, baseScale * (flipY ? -1 : 1));
    inner.rotation = rotationRad;

    const cx = owner.getCenterX();
    const cy = owner.getCenterY();
    outer.position.set(cx + offsetX, cy + offsetY);
    inner.position.set(cx + offsetX, cy + offsetY);

    this.addLayer.addChild(outer, inner);

    this.slashes.push({
      owner,
      offsetX,
      offsetY,
      outer,
      inner,
      frames: slashFrames,
      age: 0,
      outerDur: 0.27,
      innerDur: 0.25,
    });
  }

  // FX-12 预警闪光
  spawnWarnFlash(x, y, color = 0xff8038) {
    const sparkFrames = this.frames.fx_spark;
    if (sparkFrames && sparkFrames.length > 0) {
      const sp = new PIXI.Sprite(sparkFrames[0]);
      sp.anchor.set(0.5);
      sp.position.set(x, y);
      sp.scale.set(2.1);
      sp.tint = color;
      sp.blendMode = PIXI.BLEND_MODES.ADD;
      this.addLayer.addChild(sp);
      this.items.push({
        kind: 'anim',
        display: sp,
        frames: sparkFrames,
        startFrame: 0,
        age: 0,
        duration: 0.34,
        baseAlpha: 1,
      });
    }

    const rune = new PIXI.Sprite(this.textures.vfx_rune_circle);
    rune.anchor.set(0.5);
    rune.position.set(x, y);
    rune.width = 52;
    rune.height = 52;
    rune.tint = color;
    rune.blendMode = PIXI.BLEND_MODES.ADD;
    this.addLayer.addChild(rune);
    this.items.push({ kind: 'fade', display: rune, age: 0, duration: 0.36, baseAlpha: 0.9, rotSpeed: 4 });

    const dia = new PIXI.Sprite(this.textures.vfx_diamond);
    dia.anchor.set(0.5);
    dia.position.set(x, y);
    dia.width = 28;
    dia.height = 28;
    dia.tint = 0xfff5d0;
    dia.blendMode = PIXI.BLEND_MODES.ADD;
    this.addLayer.addChild(dia);
    this.items.push({ kind: 'fade', display: dia, age: 0, duration: 0.36, baseAlpha: 1, rotSpeed: -2 });
  }

  // FX-09 碎石块
  spawnStoneChunks(x, y, count = 8) {
    for (let i = 0; i < count; i++) {
      const ang = randRange(-Math.PI * 0.95, -Math.PI * 0.05);
      const spd = randRange(140, 320);
      const life = randRange(0.65, 1.25);
      const spr = new PIXI.Sprite(this.textures.vfx_stone_chunk);
      spr.anchor.set(0.5);
      spr.position.set(x, y);
      const sc = randRange(0.6, 1.1);
      spr.scale.set(sc);
      spr.rotation = Math.random() * Math.PI * 2;
      this.normalLayer.addChild(spr);
      this.items.push({
        kind: 'chunk',
        display: spr,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd,
        rotSpeed: randRange(-8, 8),
        gravity: 980,
        age: 0,
        duration: life,
      });
    }
  }

  update(dt) {
    // 后期滤镜推进（顿帧期间照常推进 ENV-06）
    if (this.shockTime > 0) {
      this.shockTime += dt;
      if (this.shockTime >= 0.72) {
        this.shockTime = -1;
        this.shockStrength = 0;
      }
    }
    if (this.chroma > 0) {
      this.chroma = Math.max(0, this.chroma - 3.6 * dt);
      if (this.chroma <= 0.004) this.chroma = 0;
    }
    this._syncFilter();

    // 全屏闪光 AS-15
    this.flashGfx.clear();
    if (this.flash) {
      this.flash.remaining -= dt;
      if (this.flash.remaining <= 0) {
        this.flash = null;
      } else {
        const k = this.flash.remaining / this.flash.duration;
        this.flashGfx.beginFill(this.flash.color, this.flash.peak * k * k);
        this.flashGfx.drawRect(0, 0, CANVAS_W, CANVAS_H);
        this.flashGfx.endFill();
      }
    }

    // 常规特效更新
    for (let i = this.items.length - 1; i >= 0; i--) {
      const it = this.items[i];
      it.age += dt;
      if (it.age >= it.duration) {
        if (it.display && it.display.parent) it.display.parent.removeChild(it.display);
        if (it.display && it.display.destroy) it.display.destroy({ children: true });
        this.items.splice(i, 1);
        continue;
      }
      const k = it.age / it.duration;
      const spr = it.display;

      switch (it.kind) {
        case 'anim': {
          const total = it.frames.length - it.startFrame;
          const idx = it.startFrame + Math.min(total - 1, Math.floor(k * total));
          spr.texture = it.frames[idx];
          spr.alpha = k > 0.75 ? it.baseAlpha * (1 - (k - 0.75) / 0.25) : it.baseAlpha;
          break;
        }
        case 'ring': {
          const r = 8 + (it.maxR - 8) * (1 - Math.pow(1 - k, 3));
          spr.width = 2.4 * r;
          spr.height = 2.4 * r;
          spr.alpha = 0.92 * (1 - k);
          break;
        }
        case 'flash_glow': {
          const sz = it.size * (0.75 + 0.85 * k);
          spr.width = sz;
          spr.height = sz;
          spr.alpha = 0.72 * (1 - k);
          break;
        }
        case 'spark': {
          it.vy += it.gravity * dt;
          spr.x += it.vx * dt;
          spr.y += it.vy * dt;
          spr.alpha = 1 - k;
          break;
        }
        case 'particle': {
          it.vx = decay(it.vx, it.drag, dt);
          it.vy = decay(it.vy, it.drag, dt) + it.gravity * dt;
          spr.x += it.vx * dt;
          spr.y += it.vy * dt;
          const sz = it.startSize * (1 - 0.75 * k);
          spr.width = sz;
          spr.height = sz;
          spr.alpha = 0.95 * (1 - k);
          break;
        }
        case 'inhale': {
          spr.x += it.vx * dt;
          spr.y += it.vy * dt;
          spr.alpha = k < 0.2 ? k / 0.2 : 1 - (k - 0.2) / 0.8;
          break;
        }
        case 'rays': {
          spr.rotation += it.rotSpeed * dt;
          const sz = it.baseSize * (0.65 + 0.55 * Math.sqrt(k));
          spr.width = sz;
          spr.height = sz;
          spr.alpha = 0.85 * Math.sin(Math.PI * Math.min(1, 1.08 * k));
          break;
        }
        case 'afterimage': {
          const rem = it.duration - it.age;
          spr.alpha = 0.56 * (rem / 0.24);
          break;
        }
        case 'fade': {
          spr.rotation += (it.rotSpeed || 0) * dt;
          spr.alpha = it.baseAlpha * (1 - k);
          break;
        }
        case 'chunk': {
          it.vy += it.gravity * dt;
          spr.x += it.vx * dt;
          spr.y += it.vy * dt;
          spr.rotation += it.rotSpeed * dt;
          spr.alpha = k > 0.7 ? 1 - (k - 0.7) / 0.3 : 1;
          break;
        }
        default:
          break;
      }
    }

    // 刀光更新 FX-07
    for (let i = this.slashes.length - 1; i >= 0; i--) {
      const sl = this.slashes[i];
      sl.age += dt;
      if (sl.age >= sl.outerDur) {
        if (sl.outer.parent) sl.outer.parent.removeChild(sl.outer);
        if (sl.inner.parent) sl.inner.parent.removeChild(sl.inner);
        sl.outer.destroy();
        sl.inner.destroy();
        this.slashes.splice(i, 1);
        continue;
      }
      const cx = sl.owner.getCenterX();
      const cy = sl.owner.getCenterY();
      sl.outer.position.set(cx + sl.offsetX, cy + sl.offsetY);
      sl.inner.position.set(cx + sl.offsetX, cy + sl.offsetY);

      const ko = sl.age / sl.outerDur;
      const fo = Math.min(sl.frames.length - 1, Math.floor(ko * sl.frames.length));
      sl.outer.texture = sl.frames[fo];
      sl.outer.alpha = ko > 0.8 ? 0.82 * (1 - (ko - 0.8) / 0.2) : 0.82;

      if (sl.age < sl.innerDur) {
        const ki = sl.age / sl.innerDur;
        const innerCount = sl.frames.length - 1;
        const fi = 1 + Math.min(innerCount - 1, Math.floor(ki * innerCount));
        sl.inner.texture = sl.frames[fi];
        sl.inner.alpha = ki > 0.8 ? 1 - (ki - 0.8) / 0.2 : 1;
      } else {
        sl.inner.visible = false;
      }
    }
  }
}

// 统一弹体管理器（EN-08, M9-3, M9-4, M10-3, M10-4, 补充 2）
export class ProjectileManager {
  constructor(textures, frames, layer, vfx) {
    this.textures = textures;
    this.frames = frames;
    this.layer = layer;
    this.vfx = vfx;
    this.list = [];
  }

  clear() {
    for (const p of this.list) {
      if (p.container.parent) p.container.parent.removeChild(p.container);
      p.container.destroy({ children: true });
    }
    this.list.length = 0;
  }

  spawn(opts) {
    const style = PROJECTILE_STYLES[opts.styleKey];
    const radius = opts.radius !== undefined ? opts.radius : style.radius;
    const container = new PIXI.Container();
    container.position.set(opts.x, opts.y);

    const glow = new PIXI.Sprite(this.textures.vfx_glow);
    glow.anchor.set(0.5);
    glow.blendMode = PIXI.BLEND_MODES.ADD;
    glow.tint = style.glowColor;
    glow.alpha = 0.65;

    const fbFrames = this.frames.fx_fireball;
    const core = new PIXI.Sprite(fbFrames[0]);
    core.anchor.set(0.5);
    const coreScale = Math.max(1.05, (radius * 2.9) / 26);
    core.scale.set(coreScale);
    core.tint = style.coreColor;
    core.rotation = Math.atan2(opts.vy, opts.vx);

    container.addChild(glow, core);
    this.layer.addChild(container);

    const proj = {
      id: Math.random(),
      kind: opts.kind, // 'enemy', 'boss_m9', 'boss_m10'
      styleKey: opts.styleKey,
      trailColor: style.trailColor,
      x: opts.x,
      y: opts.y,
      vx: opts.vx,
      vy: opts.vy,
      radius,
      gravity: opts.gravity || 0,
      damage: opts.damage || 1,
      parryable: opts.parryable !== undefined ? opts.parryable : true,
      maxLife: opts.maxLife || 3.2,
      life: 0,
      animAge: randRange(0, 3),
      container,
      glow,
      core,
      onGround: opts.onGround || null,
      bounceWalls: !!opts.bounceWalls,
      leftWall: opts.leftWall || 0,
      rightWall: opts.rightWall || 99999,
      floorY: opts.floorY || 99999,
      dead: false,
    };
    this.list.push(proj);
    return proj;
  }

  removeByKind(kinds) {
    const set = new Set(kinds);
    for (let i = this.list.length - 1; i >= 0; i--) {
      if (set.has(this.list[i].kind)) {
        this._destroyAt(i);
      }
    }
  }

  _destroyAt(index) {
    const p = this.list[index];
    if (p.container.parent) p.container.parent.removeChild(p.container);
    p.container.destroy({ children: true });
    this.list.splice(index, 1);
  }

  update(dt, solids, player, onPlayerHit) {
    const fbFrames = this.frames.fx_fireball;
    for (let i = this.list.length - 1; i >= 0; i--) {
      const p = this.list[i];
      if (p.dead) {
        this._destroyAt(i);
        continue;
      }

      p.life += dt;
      p.animAge += dt;
      if (p.life >= p.maxLife) {
        this._destroyAt(i);
        continue;
      }

      p.vy += p.gravity * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;

      // 补充 2：外接正方形与渲染同步
      p.container.position.set(p.x, p.y);
      const pulse = 1 + 0.14 * Math.sin(18 * p.animAge);
      const glowSz = p.radius * 6.4 * pulse;
      p.glow.width = glowSz;
      p.glow.height = glowSz;
      p.core.texture = fbFrames[Math.floor(14 * p.animAge) % 3];
      p.core.rotation = Math.atan2(p.vy, p.vx);

      if (Math.random() < 0.2) {
        this.vfx.spawnParticle(p.x, p.y, {
          color: p.trailColor,
          minSize: 6,
          maxSize: 10,
          minSpeed: 0,
          maxSpeed: 35,
        });
      }

      // M10 液滴特殊边界：碰墙反弹 -0.5，触地生成黑滩
      if (p.kind === 'boss_m10') {
        if (p.x - p.radius <= p.leftWall) {
          p.x = p.leftWall + p.radius;
          p.vx = -p.vx * 0.5;
        } else if (p.x + p.radius >= p.rightWall) {
          p.x = p.rightWall - p.radius;
          p.vx = -p.vx * 0.5;
        }
        if (p.y + p.radius >= p.floorY) {
          if (p.onGround) p.onGround(p.x);
          this._destroyAt(i);
          continue;
        }
      } else {
        // 普通弹体 / M9 飞镖：外接正方形与实体重叠即消失
        const box = { x: p.x - p.radius, y: p.y - p.radius, w: p.radius * 2, h: p.radius * 2 };
        let hitSolid = false;
        for (let s = 0; s < solids.length; s++) {
          const r = solids[s];
          if (box.x < r.x + r.w && box.x + box.w > r.x && box.y < r.y + r.h && box.y + box.h > r.y) {
            hitSolid = true;
            break;
          }
        }
        if (hitSolid) {
          if (p.kind === 'boss_m9') {
            this.vfx.spawnFlash(p.x, p.y, 0xffb84a, 44);
          }
          this._destroyAt(i);
          continue;
        }
      }

      // 玩家碰撞检测
      const pBox = { x: p.x - p.radius, y: p.y - p.radius, w: p.radius * 2, h: p.radius * 2 };
      if (
        pBox.x < player.x + player.w &&
        pBox.x + pBox.w > player.x &&
        pBox.y < player.y + player.h &&
        pBox.y + pBox.h > player.y
      ) {
        onPlayerHit(p.damage, p.x, p.y);
        this._destroyAt(i);
      }
    }
  }
}
