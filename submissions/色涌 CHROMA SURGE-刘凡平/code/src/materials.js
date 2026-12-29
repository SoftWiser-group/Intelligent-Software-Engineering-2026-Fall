import * as THREE from 'three';

// shared uniforms for every paintable surface
export const PaintU = {
  uPaint: { value: null },
  uDomain: { value: new THREE.Vector4() },
  uTexel: { value: new THREE.Vector2(1 / 1024, 1 / 1024) },
  uColA: { value: new THREE.Color() },
  uColB: { value: new THREE.Color() },
  uTime: { value: 0 },
};

const COMMON_V = /* glsl */`
varying vec3 vWPos;
varying vec3 vWNorm;
`;

const COMMON_F = /* glsl */`
varying vec3 vWPos;
varying vec3 vWNorm;
uniform sampler2D uPaint;
uniform vec4 uDomain;
uniform vec2 uTexel;
uniform vec3 uColA;
uniform vec3 uColB;
uniform float uTime;
float hash21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float pval(vec2 uv){ vec4 p = texture2D(uPaint, uv); return max(p.r, p.g); }
float pthick(vec2 uv){ return smoothstep(0.38, 0.85, pval(uv)); }
`;

function injectVertex(sh) {
  sh.vertexShader = sh.vertexShader
    .replace('#include <common>', '#include <common>\n' + COMMON_V)
    .replace('#include <project_vertex>', `#include <project_vertex>
      vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
      vWNorm = normalize(mat3(modelMatrix) * objectNormal);`);
}

/**
 * Make a standard material display team paint (from the paint render target) on its upward faces.
 * pattern: 'tiles' | 'panels' | 'ramp' | 'none'
 */
export function makePaintable(mat, pattern = 'none') {
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, PaintU);
    injectVertex(sh);
    let patternCode = '';
    if (pattern === 'tiles') patternCode = /* glsl */`
      {
        vec2 tp = vWPos.xz / 2.0; vec2 tf = fract(tp); vec2 ti = floor(tp);
        float edge = min(min(tf.x, 1.0-tf.x), min(tf.y, 1.0-tf.y));
        float grout = 1.0 - smoothstep(0.012, 0.035, edge);
        float v = hash21(ti);
        diffuseColor.rgb *= (0.92 + v*0.1) * (1.0 - grout*0.4);
        // court markings
        float lineW = 0.09;
        float mk = 0.0;
        mk += 1.0 - smoothstep(lineW, lineW+0.02, abs(vWPos.z));
        mk += 1.0 - smoothstep(lineW, lineW+0.02, abs(abs(vWPos.z) - 24.0));
        mk += 1.0 - smoothstep(lineW, lineW+0.02, abs(abs(vWPos.x) - 27.5));
        float rr = length(vWPos.xz);
        mk += 1.0 - smoothstep(lineW, lineW+0.02, abs(rr - 13.0));
        // dashed lane lines
        float dash = step(0.5, fract(vWPos.z / 3.0));
        mk += (1.0 - smoothstep(lineW, lineW+0.02, abs(abs(vWPos.x) - 13.0))) * dash;
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.95, 0.95, 1.0), clamp(mk, 0.0, 1.0) * 0.8);
      }`;
    else if (pattern === 'panels') patternCode = /* glsl */`
      {
        vec2 tp = vWPos.xz / 1.0; vec2 tf = fract(tp);
        float edge = min(min(tf.x, 1.0-tf.x), min(tf.y, 1.0-tf.y));
        float seam = (1.0 - smoothstep(0.01, 0.03, edge)) * step(0.7, vWNorm.y);
        diffuseColor.rgb *= 1.0 - seam*0.25;
        // bolts
        vec2 bp = fract(vWPos.xz / 1.0 + 0.5) - 0.5;
        diffuseColor.rgb *= 1.0 - (1.0 - smoothstep(0.03, 0.045, length(abs(bp) - 0.42))) * 0.3 * step(0.7, vWNorm.y);
      }`;
    else if (pattern === 'ramp') patternCode = /* glsl */`
      {
        float g = fract((vWPos.x + vWPos.z) * 1.6);
        diffuseColor.rgb *= 1.0 - (1.0 - smoothstep(0.0, 0.1, abs(g - 0.5))) * 0.22 * step(0.4, vWNorm.y);
      }`;

    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\n' + COMMON_F)
      .replace('#include <color_fragment>', `#include <color_fragment>
        ${patternCode}
        vec2 puv = (vWPos.xz - uDomain.xy) / uDomain.zw;
        vec4 pc = texture2D(uPaint, puv);
        float pv = max(pc.r, pc.g);
        float upF = smoothstep(0.35, 0.6, vWNorm.y);
        float pm = smoothstep(0.44, 0.52, pv) * upF;
        vec3 pcol = pc.r >= pc.g ? uColA : uColB;
        // subtle darker rim at paint edge for thickness
        float rim = smoothstep(0.44, 0.52, pv) - smoothstep(0.52, 0.66, pv);
        diffuseColor.rgb = mix(diffuseColor.rgb, pcol * (1.0 - rim*0.28), pm);`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = mix(roughnessFactor, 0.2, pm);`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
        metalnessFactor = mix(metalnessFactor, 0.0, pm);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        if (pm > 0.001) {
          vec2 e = uTexel * 1.6;
          float hx = pthick(puv + vec2(e.x, 0.0)) - pthick(puv - vec2(e.x, 0.0));
          float hz = pthick(puv + vec2(0.0, e.y)) - pthick(puv - vec2(0.0, e.y));
          vec3 nW = normalize(vec3(-hx * 1.4, 1.0, -hz * 1.4));
          vec3 nV = normalize((viewMatrix * vec4(nW, 0.0)).xyz);
          normal = normalize(mix(normal, nV, pm));
        }`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        totalEmissiveRadiance += pcol * 0.07 * pm;`);
  };
  mat.customProgramCacheKey = () => 'paint_' + pattern;
  return mat;
}

export function makeHazard(mat) {
  mat.onBeforeCompile = (sh) => {
    injectVertex(sh);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWPos; varying vec3 vWNorm;')
      .replace('#include <color_fragment>', `#include <color_fragment>
        float s = fract((vWPos.x + vWPos.z + vWPos.y) * 1.3);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.04, 0.04, 0.06), smoothstep(0.47, 0.53, s));`);
  };
  mat.customProgramCacheKey = () => 'hazard';
  return mat;
}

// Fresnel rim + hit flash for characters
export function makeCharacterMat(mat, uniforms) {
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFlash; uniform vec3 uRimColor;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        {
          float fr = pow(1.0 - clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0), 2.6);
          totalEmissiveRadiance += uRimColor * fr * 0.55 + vec3(uFlash);
        }`);
  };
  mat.customProgramCacheKey = () => 'charrim';
  return mat;
}
