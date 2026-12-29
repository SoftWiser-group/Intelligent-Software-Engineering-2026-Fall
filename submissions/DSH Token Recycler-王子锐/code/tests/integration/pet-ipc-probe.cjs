// Installed into the disposable bundle in place of the Electron entry point.
// An atomic snapshot lets the runner observe the pipe without leaking test
// environment variables or giving the real desktop helper a logging endpoint.
const { readFileSync, renameSync, writeFileSync } = require('node:fs')
const { join } = require('node:path')
const capture = join(__dirname, 'captured.json')
const mode = readFileSync(join(__dirname, 'interaction.txt'), 'utf8')
const events = []
let phase = 'start'
function record(message) {
  events.push(message)
  writeFileSync(capture + '.tmp', JSON.stringify(events))
  renameSync(capture + '.tmp', capture)
}
process.on('message', message => {
  record(message)
  if (message.type === 'close') process.disconnect()
  if (message.type !== 'snapshot' || !message.stats.counts.reading || phase === 'done') return
  const { wallet, notice } = message
  if (phase === 'start') {
    if (mode === 'web') {
      phase = 'await-zero'
      process.send({ type: 'set-percent', percent: 0 })
      process.send({ type: 'set-mode', mode: 'web' })
    } else if (mode === 'ai') {
      phase = 'await-ai'
      process.send({ type: 'set-ai', enabled: true }) // Legacy menu protocol.
    } else {
      phase = 'await-final'
      process.send({ type: 'banter' })
    }
    return
  }
  if (phase === 'await-zero' && wallet.mode === 'web' && wallet.percent === 0) {
    phase = 'await-fallback'
    process.send({ type: 'banter' })
  } else if (phase === 'await-fallback' && notice?.kind === 'banter') {
    record({ type: 'zero-budget-reply', notice, wallet })
    phase = 'await-funds'
    process.send({ type: 'set-percent', percent: 100 })
  } else if ((phase === 'await-funds' && wallet.percent === 100) ||
             (phase === 'await-ai' && wallet.aiEnabled)) {
    phase = mode === 'web' ? 'await-first-source' : 'await-final'
    doubleClick()
  } else if (phase === 'await-first-source' && notice?.kind === 'banter' && !wallet.busy) {
    phase = 'await-final'
    doubleClick()
  } else if (phase === 'await-final' && notice?.kind === 'banter' && !wallet.busy) {
    phase = 'done'
    record({ type: 'interaction-complete' })
  }
})
function doubleClick() {
  process.send({ type: 'banter' })
  process.send({ type: 'banter' })
}
process.on('disconnect', () => record({ type: 'disconnected' }))
record({ type: 'started', inheritedCredential: Boolean(process.env.DEEPSEEK_API_KEY) })
process.send({ type: 'ready' })
