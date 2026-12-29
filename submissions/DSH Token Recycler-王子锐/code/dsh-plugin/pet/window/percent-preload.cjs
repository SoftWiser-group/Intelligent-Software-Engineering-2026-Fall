'use strict'
const { ipcRenderer } = require('electron')

window.addEventListener('DOMContentLoaded', () => {
  const input = document.getElementById('percent')
  input.value = new URLSearchParams(location.search).get('percent') || '0'
  input.focus()
  input.select()
  const cancel = () => ipcRenderer.send('compression:edit-percent', null)
  document.getElementById('cancel').addEventListener('click', cancel)
  window.addEventListener('keydown', event => {
    if (event.key === 'Escape') { event.preventDefault(); cancel() }
  })
  document.querySelector('form').addEventListener('submit', event => {
    event.preventDefault()
    const value = input.valueAsNumber
    if (input.validity.valid && Number.isInteger(value) && value >= 0 && value <= 100) {
      ipcRenderer.send('compression:edit-percent', value)
    }
  })
})
