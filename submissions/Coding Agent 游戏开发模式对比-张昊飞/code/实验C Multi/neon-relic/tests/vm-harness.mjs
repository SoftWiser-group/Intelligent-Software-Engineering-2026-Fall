import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export function createStorage(initial = {}) {
  const data = new Map(Object.entries(initial).map(([k,v]) => [String(k),String(v)]));
  const calls = [];
  const faults = { get: new Set(), set: new Set(), remove: new Set() };
  const check = (op,key) => { calls.push({op,key}); if (faults[op]?.has('*') || faults[op]?.has(key)) throw new Error(`Storage ${op} denied: ${key}`); };
  return {
    calls, faults, data,
    get length() { return data.size; },
    key(i) { return [...data.keys()][i] ?? null; },
    getItem(key) { key=String(key);check('get',key);return data.get(key) ?? null; },
    setItem(key,value) { key=String(key);check('set',key);data.set(key,String(value)); },
    removeItem(key) { key=String(key);check('remove',key);data.delete(key); },
    clear() { check('remove','*');data.clear(); },
    snapshot() { return Object.fromEntries(data); },
  };
}

export function loadGame(options = {}) {
  const listeners = new Map(), elements = new Map();
  const storage = options.storage || createStorage();
  const events = (target, name, event = {}) => {
    for (const f of listeners.get(`${target}:${name}`) || []) f({ preventDefault() {}, target: elements.get(target), ...event });
  };
  const gradient = { addColorStop() {} };
  const ctx = new Proxy({ measureText: text => ({ width: String(text).length * 8 }), createLinearGradient: () => gradient, createRadialGradient: () => gradient }, { get: (obj, key) => key in obj ? obj[key] : () => {}, set: (obj, key, value) => (obj[key] = value, true) });
  function el(id) {
    if (elements.has(id)) return elements.get(id);
    const classes = new Set();
    const element = {
      id, textContent: '', innerHTML: '', hidden: false, disabled: false, checked: false, value: '', dataset: {}, children: [], style: { setProperty(name, value) { this[name] = value; } }, width: 1120, height: 700,
      classList: { add: (...v) => v.forEach(x => classes.add(x)), remove: (...v) => v.forEach(x => classes.delete(x)), toggle: (x, force) => { if (force === undefined ? !classes.has(x) : force) { classes.add(x); return true; } classes.delete(x); return false; }, contains: x => classes.has(x) },
      setAttribute(name, value) { this[name] = value; }, getAttribute(name) { return this[name]; },
      getBoundingClientRect() { return this.rect || { left: 0, top: 0, width: 1120, height: 700 }; },
      getContext() { return ctx; }, focus() {},
      appendChild(child) { this.children.push(child); return child; },
      replaceChildren(...children) { this.children = children; },
      addEventListener(name, fn) { const key = `${id}:${name}`; if (!listeners.has(key)) listeners.set(key, []); listeners.get(key).push(fn); },
      querySelector(selector) { return el(id + selector); },
    };
    let htmlValue='',textValue='';
    Object.defineProperties(element,{
      innerHTML:{get(){return htmlValue},set(value){htmlValue=String(value??'');textValue=htmlValue.replace(/<[^>]*>/g,'').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&')},configurable:true},
      textContent:{get(){return textValue},set(value){textValue=String(value??'');htmlValue=textValue.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')},configurable:true}
    });
    elements.set(id, element); return element;
  }
  const document = {
    hidden: false, visibilityState: 'visible', activeElement: null, documentElement: el('html'), body: el('body'),
    getElementById: el,
    createElement: tag => el(`${tag}-${elements.size}`),
    querySelector(selector) { return selector.startsWith('#') ? el(selector.slice(1)) : el(selector); },
    querySelectorAll(selector) {
      if (selector.includes('ability')) return ['melee', 'ranged', 'whirlwind', 'pierce', 'dash'].map(n => { const e = el('ability-' + n); e.dataset.ability = n; return e; });
      if (selector.includes('stage')) return [1, 2, 3, 4].map(n => { const e = el('stage-' + n); e.dataset.stage = String(n); return e; });
      return [];
    },
    addEventListener(name, fn) { const key = `document:${name}`; if (!listeners.has(key)) listeners.set(key, []); listeners.get(key).push(fn); },
  };
  let frame;
  const sandbox = {
    document, localStorage: storage, confirm: options.confirm || (() => true), console, Math, Date, JSON, Map, Set, Array, Object, Number, String, Boolean,
    performance: { now: () => 0 }, innerWidth: options.width || 1440, innerHeight: options.height || 1000, devicePixelRatio: 1,
    requestAnimationFrame: f => { frame = f; return 1; }, cancelAnimationFrame() {},
    setTimeout, clearTimeout,
    addEventListener(name, fn) { const key = `window:${name}`; if (!listeners.has(key)) listeners.set(key, []); listeners.get(key).push(fn); },
  };
  sandbox.window = sandbox;
  const context = vm.createContext(sandbox);
  const dist = fileURLToPath(new URL('../dist/', import.meta.url));
  const html = readFileSync(resolve(dist,'index.html'),'utf8');
  const scripts = [...html.matchAll(/<script\b[^>]*\bsrc=["']([^"']+)["'][^>]*>/gi)].map(m => m[1]);
  if (!scripts.length) throw new Error('No classic scripts in index.html');
  for (const script of scripts) {
    const path = resolve(dist, script.split(/[?#]/)[0]);
    vm.runInContext(readFileSync(path, 'utf8'), context, { filename: path });
  }
  return { api: sandbox.NeonRelic, document, elements, events, ctx, sandbox, storage, scripts, frame: time => frame(time) };
}

