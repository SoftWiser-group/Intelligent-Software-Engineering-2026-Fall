/* Bootstrap only. Modules are loaded in explicit order by index.html. */
(() => {
  'use strict';
  const M = window.NeonRelicModules;
  const canvas = document.getElementById('game');
  const settings=M.Settings.create(M.storageOverride);
  const runtime = {
    W: 1120, H: 700, TAU: Math.PI * 2,
    COLORS: { mint: '#70f2ce', purple: '#bc9bff', red: '#ff6b8f', gold: '#ffcd80' },
    canvas, ctx: canvas.getContext('2d'), $: id => document.getElementById(id),
    input: { x: 0, y: 0, keys: new Set(), left: false, right: false, manual: false },
    ui: { tutorialOpen: false, confirmNew: false, settingsOpen: false, ...settings.getValues(), message: '' },
    settings,
    initialSeed: 1234567, rng: 1234567, nextId: 1, lastFrame: 0, lastMode: '',
    progression: M.Progression.create(M.storageOverride), obstacles: [], spawns: []
  };
  runtime.setSeed = seed => { runtime.rng = (Number(seed) >>> 0) || 1234567; return runtime.rng; };
  runtime.random = () => {
    runtime.rng ^= runtime.rng << 13;
    runtime.rng ^= runtime.rng >>> 17;
    runtime.rng ^= runtime.rng << 5;
    return (runtime.rng >>> 0) / 4294967296;
  };
  M.installGeometry(runtime);
  M.installCombat(runtime);
  M.installEngine(runtime);
  M.installRender(runtime);
  M.installUI(runtime);
  const R = runtime;
  const api = {
    version: '1.3.0',
    get state() { return R.state; },
    getState: () => JSON.parse(JSON.stringify(R.state)),
    getUI: () => ({ ...R.ui }),
    progression: R.progression, levels: M.Levels, settings: R.settings,
    start: R.start, restart: R.restart, startLevel: R.startLevel,
    newGame: R.newGame, cancelNewGame: R.cancelNewGame,
    continueGame: R.continueGame, openLevelSelect: R.openLevelSelect, nextLevel: R.nextLevel,
    togglePause: R.togglePause, openTutorial: R.openTutorial, closeTutorial: R.closeTutorial,
    step: R.step, render: R.render, computeLayout: R.computeLayout, fitLayout: R.fitLayout,
    getFeedback: R.getFeedback, setShakeEnabled: R.setShakeEnabled,
    openSettings:R.openSettings,closeSettings:R.closeSettings,updateSettings:R.updateSettings,
    getSettings:()=>R.settings.getValues(),getAbilityMeta:R.getAbilityMeta,
    actions: {
      move(x, y) { R.input.manual = true; const length = Math.max(1, Math.hypot(x, y)); R.input.x = x / length; R.input.y = y / length; },
      aim: R.aim, melee: R.melee, ranged: R.ranged, whirlwind: R.whirlwind, pierce: R.pierce, dash: R.dash
    },
    debug: {
      spawnEnemy: R.spawnEnemy,
      setPlayer(props) { Object.assign(R.state.player, props); R.state.lowHealth = R.state.player.hp / R.state.player.maxHp <= .25; return R.state.player; },
      damagePlayer: R.damagePlayer,
      damageEnemy(id, amount) { return R.damageEnemy(R.state.enemies.find(enemy => enemy.id === id), amount); },
      setSeed: R.setSeed, circleRect: R.circleRect, lineClear: R.lineClear,
      moveEntity: R.moveEntity, spawnWave: R.spawnWave
    },
    constants: {
      WIDTH: R.W, HEIGHT: R.H,
      get OBSTACLES() { return R.obstacles; }, get SPAWNS() { return R.spawns; }
    }
  };
  window.NeonRelic = api;
  R.bindEvents();
  R.fitLayout();
  R.reset('menu');
  function frame(now) {
    const dt = R.lastFrame ? Math.min((now - R.lastFrame) / 1000, .05) : 0;
    R.lastFrame = now;
    R.step(dt);
    R.render();
    window.requestAnimationFrame(frame);
  }
  if (typeof window.requestAnimationFrame === 'function') window.requestAnimationFrame(frame);
})();
