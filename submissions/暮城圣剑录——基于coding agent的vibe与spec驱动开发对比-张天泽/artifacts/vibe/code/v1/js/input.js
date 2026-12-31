(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class Input {
    constructor() {
      this.held = new Set();
      this.justPressed = new Set();
      this.justReleased = new Set();
      this._boundKeyDown = this._onKeyDown.bind(this);
      this._boundKeyUp = this._onKeyUp.bind(this);
      this._boundBlur = this._onBlur.bind(this);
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
      if (
        code === 'ArrowLeft' ||
        code === 'ArrowRight' ||
        code === 'ArrowUp' ||
        code === 'ArrowDown' ||
        code === 'Space'
      ) {
        if (e.preventDefault) e.preventDefault();
      }
      if (!this.held.has(code)) {
        this.justPressed.add(code);
      }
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
      this.held.clear();
      this.justPressed.clear();
      this.justReleased.clear();
    }

    isDown(code) {
      return this.held.has(code);
    }

    wasPressed(code) {
      return this.justPressed.has(code);
    }

    wasReleased(code) {
      return this.justReleased.has(code);
    }

    // Programmatic helpers for tests
    press(code) {
      if (!this.held.has(code)) this.justPressed.add(code);
      this.held.add(code);
    }

    release(code) {
      if (this.held.has(code)) {
        this.held.delete(code);
        this.justReleased.add(code);
      }
    }

    endFrame() {
      this.justPressed.clear();
      this.justReleased.clear();
    }
  }

  SG.Input = Input;
})(window);
