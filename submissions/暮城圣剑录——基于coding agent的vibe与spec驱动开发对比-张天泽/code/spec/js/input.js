// 输入管理器（KEY-01 ~ KEY-04, FL-01, 补充 3）
import { GAME_STATES } from './constants.js';

const ALWAYS_PREVENT = new Set([
  'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Space', 'Tab',
]);

const SHOP_PREVENT = new Set([
  'ArrowUp', 'ArrowDown', 'Enter', 'KeyZ', 'Escape',
]);

const BACKPACK_PREVENT = new Set([
  'ArrowUp', 'ArrowDown', 'Enter', 'KeyZ', 'Escape', 'KeyE', 'KeyB', 'KeyI',
]);

const PLAYING_PREVENT = new Set([
  'KeyE', 'KeyB', 'KeyI',
]);

export class InputManager {
  constructor(getGameState, onUiKeyDown) {
    this.getGameState = getGameState;
    this.onUiKeyDown = onUiKeyDown;
    this.held = new Set();
    this.pressed = new Set();
    this.released = new Set();

    this._onKeyDown = this._handleKeyDown.bind(this);
    this._onKeyUp = this._handleKeyUp.bind(this);
    this._onBlur = this._handleBlur.bind(this);

    window.addEventListener('keydown', this._onKeyDown);
    window.addEventListener('keyup', this._onKeyUp);
    window.addEventListener('blur', this._onBlur);
  }

  _shouldPreventDefault(code, state) {
    if (ALWAYS_PREVENT.has(code)) return true;
    if (state === GAME_STATES.SHOP && SHOP_PREVENT.has(code)) return true;
    if (state === GAME_STATES.BACKPACK && BACKPACK_PREVENT.has(code)) return true;
    if (state === GAME_STATES.PLAYING && PLAYING_PREVENT.has(code)) return true;
    return false;
  }

  _handleKeyDown(e) {
    const code = e.code;
    const state = this.getGameState();
    if (this._shouldPreventDefault(code, state)) {
      e.preventDefault();
    }

    if (!this.held.has(code)) {
      this.held.add(code);
      this.pressed.add(code);
    }

    // 补充 3：界面键在 keydown 事件里立即处理，不受顿帧影响，repeat 为 true 忽略
    if (!e.repeat && this.onUiKeyDown) {
      this.onUiKeyDown(code);
    }
  }

  _handleKeyUp(e) {
    const code = e.code;
    if (this.held.has(code)) {
      this.held.delete(code);
      this.released.add(code);
    }
  }

  _handleBlur() {
    this.clearAll();
  }

  isHeld(code) {
    return this.held.has(code);
  }

  isPressed(code) {
    return this.pressed.has(code);
  }

  isReleased(code) {
    return this.released.has(code);
  }

  endFrame() {
    this.pressed.clear();
    this.released.clear();
  }

  clearAll() {
    this.held.clear();
    this.pressed.clear();
    this.released.clear();
  }
}
