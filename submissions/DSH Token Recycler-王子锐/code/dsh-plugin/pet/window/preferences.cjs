'use strict'
const fs = require('node:fs')

function validPercent(value) {
  return Number.isInteger(value) && value >= 0 && value <= 100
}

function readPercent(file) {
  try {
    const { percent } = JSON.parse(fs.readFileSync(file, 'utf8'))
    if (validPercent(percent)) return percent
  } catch { /* Missing or invalid preferences use the host configuration. */ }
}

function writePercent(file, percent) {
  if (!validPercent(percent)) return false
  const temporary = file + '.' + process.pid + '.tmp'
  try {
    fs.writeFileSync(temporary, JSON.stringify({ percent }), { mode: 0o600 })
    fs.renameSync(temporary, file)
    return true
  } catch {
    try { fs.unlinkSync(temporary) } catch { /* The temporary file may not exist. */ }
    return false
  }
}

module.exports = { validPercent, readPercent, writePercent }
