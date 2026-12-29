'use strict'

// Chromium screen coordinates and Electron window positions both use logical pixels.
function createGesture({ getOrigin, move, save, say, now = Date.now }) {
  let press, lastClick
  return (stage, x, y, clickCount = 1) => {
    if (stage === 'cancel') {
      if (press?.moved) save()
      press = lastClick = undefined
      return
    }
    if (!Number.isFinite(x) || !Number.isFinite(y)) return
    if (stage === 'start') {
      const [left, top] = getOrigin()
      press = { x, y, left, top, time: now(), moved: false }
      return
    }
    if (!press || (stage !== 'move' && stage !== 'end')) return
    const dx = x - press.x, dy = y - press.y
    if (press.moved || Math.hypot(dx, dy) >= 5) {
      press.moved = true
      move({ x: press.left + dx, y: press.top + dy })
    }
    if (stage !== 'end') return
    if (press.moved) {
      lastClick = undefined
      save()
    } else if (now() - press.time < 650) {
      const time = now()
      const repeated = clickCount > 1 || (lastClick && time - lastClick.time < 450 &&
        Math.hypot(x - lastClick.x, y - lastClick.y) < 5)
      if (!repeated) say()
      lastClick = { x, y, time }
    } else {
      lastClick = undefined
    }
    press = undefined
  }
}

module.exports = { createGesture }
