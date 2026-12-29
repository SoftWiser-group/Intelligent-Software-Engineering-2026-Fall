'use strict'
const { ipcRenderer } = require('electron')

window.addEventListener('DOMContentLoaded', () => {
  const video = document.querySelector('video')
  const bubble = document.querySelector('output')
  const animations = {
    reading: '轻快记录', output: '工作状态-清点归档',
    evidence: '吃Token', fallback: '工作状态-原地踱步张望', banter: '吃Token',
  }
  let timer
  function play(name) {
    const src = '../assets/' + name + '.webm'
    if (video.getAttribute('src') !== src) video.setAttribute('src', src)
    video.play().catch(() => {})
  }
  ipcRenderer.on('compression:notice', (_, notice) => {
    if (!notice || !Object.hasOwn(animations, notice.kind) || typeof notice.text !== 'string') return
    clearTimeout(timer)
    const line = typeof notice.line === 'string' ? notice.line.trim() : ''
    bubble.textContent = [notice.text, line].filter(Boolean).join('\n')
    bubble.hidden = false
    play(animations[notice.kind])
    timer = setTimeout(() => {
      bubble.hidden = true
      play('待机呼吸休闲')
    }, line ? 5500 : 3200)
  })
  let pointer, clickCount = 1
  const send = (stage, event) => ipcRenderer.send('compression:gesture', stage, event.screenX, event.screenY, clickCount)
  function cancel() {
    if (pointer === undefined) return
    const id = pointer
    pointer = undefined
    ipcRenderer.send('compression:gesture', 'cancel')
    if (document.body.hasPointerCapture(id)) document.body.releasePointerCapture(id)
  }
  window.addEventListener('pointerdown', event => {
    if (event.button !== 0 || event.ctrlKey || !event.isPrimary) return cancel()
    pointer = event.pointerId
    clickCount = 1
    document.body.setPointerCapture(event.pointerId)
    send('start', event)
  })
  window.addEventListener('mousedown', event => { clickCount = event.detail })
  window.addEventListener('pointermove', event => {
    if (pointer !== event.pointerId) return
    if (event.ctrlKey || event.buttons !== 1) return cancel()
    send('move', event)
  })
  window.addEventListener('pointerup', event => {
    if (pointer !== event.pointerId) return
    if (event.ctrlKey || event.button !== 0) return cancel()
    pointer = undefined
    send('end', event)
  })
  for (const name of ['pointercancel', 'lostpointercapture', 'contextmenu', 'blur']) window.addEventListener(name, cancel)
})
