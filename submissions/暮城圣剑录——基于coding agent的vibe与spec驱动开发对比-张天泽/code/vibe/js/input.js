(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  const KEYBIND_STORAGE_KEY = 'silkGame_v16_keybinds';

  const ACTION_DEFS = [
    { id: 'moveLeft', label: '向左移动', defaultCode: 'ArrowLeft' },
    { id: 'moveRight', label: '向右移动', defaultCode: 'ArrowRight' },
    { id: 'moveUp', label: '向上 / 圣椅与商人交互', defaultCode: 'ArrowUp' },
    { id: 'moveDown', label: '向下 / 空中下劈', defaultCode: 'ArrowDown' },
    { id: 'jump', label: '跳跃 / 二段跳 / 滑翔', defaultCode: 'KeyZ' },
    { id: 'attack', label: '攻击 (圣剑裂空斩)', defaultCode: 'KeyX' },
    { id: 'dash', label: '冲刺 (幻影瞬步)', defaultCode: 'ShiftLeft' },
    { id: 'heal', label: '回血 (圣印吟唱)', defaultCode: 'KeyC' },
    { id: 'inventory', label: '圣椅开启背包', defaultCode: 'KeyE' },
    { id: 'map', label: '翻看舆图 (地图)', defaultCode: 'Tab' },
    { id: 'godMode', label: '无敌模式开关', defaultCode: 'KeyA' },
    { id: 'cheatClearWave', label: '秒杀本轮试炼怪 (作弊)', defaultCode: 'KeyK' }
  ];

  const SPECIAL_KEY_NAMES = {
    ArrowLeft: '←',
    ArrowRight: '→',
    ArrowUp: '↑',
    ArrowDown: '↓',
    ShiftLeft: '左 Shift',
    ShiftRight: '右 Shift',
    ControlLeft: '左 Ctrl',
    ControlRight: '右 Ctrl',
    AltLeft: '左 Alt',
    AltRight: '右 Alt',
    Space: 'Space',
    Tab: 'Tab',
    Enter: 'Enter',
    Backspace: 'Backspace',
    BracketLeft: '[',
    BracketRight: ']',
    Semicolon: ';',
    Quote: "'",
    Comma: ',',
    Period: '.',
    Slash: '/',
    Backslash: '\\',
    Minus: '-',
    Equal: '=',
    Backquote: '`'
  };

  function formatKeyCode(code) {
    if (!code) return '?';
    if (SPECIAL_KEY_NAMES[code]) return SPECIAL_KEY_NAMES[code];
    if (code.startsWith('Key')) return code.slice(3);
    if (code.startsWith('Digit')) return code.slice(5);
    if (code.startsWith('Numpad')) return 'Num' + code.slice(6);
    return code;
  }

  class Input {
    constructor() {
      this.held = new Set();
      this.justPressed = new Set();
      this.justReleased = new Set();
      this.bindings = {};
      for (const def of ACTION_DEFS) this.bindings[def.id] = def.defaultCode;
      this._loadBindings();
      this._boundKeyDown = this._onKeyDown.bind(this);
      this._boundKeyUp = this._onKeyUp.bind(this);
      this._boundBlur = this._onBlur.bind(this);
    }

    _loadBindings() {
      try {
        if (typeof localStorage !== 'undefined') {
          const raw = localStorage.getItem(KEYBIND_STORAGE_KEY);
          if (raw) {
            const saved = JSON.parse(raw);
            for (const def of ACTION_DEFS) {
              if (typeof saved[def.id] === 'string' && saved[def.id] && saved[def.id] !== 'Escape') {
                this.bindings[def.id] = saved[def.id];
              }
            }
          }
        }
      } catch (e) {}
    }

    _saveBindings() {
      try {
        if (typeof localStorage !== 'undefined') {
          localStorage.setItem(KEYBIND_STORAGE_KEY, JSON.stringify(this.bindings));
        }
      } catch (e) {}
    }

    getKey(action) { return this.bindings[action] || null; }
    getKeyLabel(action) { return formatKeyCode(this.getKey(action)); }

    rebind(action, newCode) {
      if (!Object.prototype.hasOwnProperty.call(this.bindings, action)) return { ok: false, reason: 'invalid_action' };
      if (!newCode || newCode === 'Escape') return { ok: false, reason: 'reserved' };
      const prevCode = this.bindings[action];
      let swappedAction = null;
      if (prevCode !== newCode) {
        for (const def of ACTION_DEFS) {
          if (def.id !== action && this.bindings[def.id] === newCode) {
            this.bindings[def.id] = prevCode;
            swappedAction = def.id;
            break;
          }
        }
        this.bindings[action] = newCode;
        this._saveBindings();
      }
      this.clearAll();
      return { ok: true, action, code: newCode, swappedAction };
    }

    resetBindings() {
      for (const def of ACTION_DEFS) this.bindings[def.id] = def.defaultCode;
      this._saveBindings();
      this.clearAll();
    }

    attach(target = global) {
      target.addEventListener('keydown', this._boundKeyDown);
      target.addEventListener('keyup', this._boundKeyUp);
      target.addEventListener('blur', this._boundBlur);
    }

    detach(target = global) {
      target.removeEventListener('keydown', this._boundKeyDown);
      target.removeEventListener('keyup', this._boundKeyUp);
      target.removeEventListener('blur', this._boundBlur);
    }

    _onKeyDown(e) {
      const code = e.code;
      const activeTag = e && e.target && e.target.tagName ? String(e.target.tagName).toUpperCase() : '';
      const inSlider = activeTag === 'INPUT';
      if (!inSlider && (
        code === 'ArrowLeft' || code === 'ArrowRight' ||
        code === 'ArrowUp' || code === 'ArrowDown' ||
        code === 'Space' || code === 'Tab'
      )) {
        if (e.preventDefault) e.preventDefault();
      }
      if (!this.held.has(code)) this.justPressed.add(code);
      this.held.add(code);
    }

    _onKeyUp(e) {
      const code = e.code;
      if (this.held.has(code)) {
        this.held.delete(code);
        this.justReleased.add(code);
      }
    }

    _onBlur() {
      this.clearAll();
    }

    clearAll() {
      this.held.clear();
      this.justPressed.clear();
      this.justReleased.clear();
    }

    isDown(code) { return this.held.has(code); }
    wasPressed(code) { return this.justPressed.has(code); }
    wasReleased(code) { return this.justReleased.has(code); }

    isActionDown(action) { const c = this.bindings[action]; return !!(c && this.held.has(c)); }
    wasActionPressed(action) { const c = this.bindings[action]; return !!(c && this.justPressed.has(c)); }
    wasActionReleased(action) { const c = this.bindings[action]; return !!(c && this.justReleased.has(c)); }

    press(code) { if (!this.held.has(code)) this.justPressed.add(code); this.held.add(code); }
    release(code) { if (this.held.has(code)) { this.held.delete(code); this.justReleased.add(code); } }
    endFrame() { this.justPressed.clear(); this.justReleased.clear(); }
  }

  SG.ACTION_DEFS = ACTION_DEFS;
  SG.formatKeyCode = formatKeyCode;
  SG.Input = Input;
})(window);
