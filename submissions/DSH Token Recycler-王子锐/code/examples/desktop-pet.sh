#!/usr/bin/env bash
# Local interactive demo with synthetic receipts. No DSH or model runs.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
case ${1:-show} in
  show|start) ;;
  *) echo 'Usage: bash examples/desktop-pet.sh [show]' >&2; exit 2 ;;
esac
cd "$repo"
exec node --input-type=module <<'JS'
import { createDesktopPet } from './dsh-plugin/pet/desktop.mjs'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const home = mkdtempSync(join(tmpdir(), 'dtr-pet-demo-'))
process.env.DSH_HOME = home
const pending = []
let pet, stopping = false
async function stop(code) {
  if (stopping) return
  stopping = true
  for (const timer of pending) clearTimeout(timer)
  try { await pet?.dispose() }
  finally { rmSync(home, { recursive: true, force: true }); process.exit(code) }
}
process.once('SIGINT', () => void stop(0))
process.once('SIGTERM', () => void stop(0))
const options = process.env.DTR_PET_ELECTRON ? { electronPath: process.env.DTR_PET_ELECTRON } : {}
try {
  pet = createDesktopPet(options, { onError(code) {
    console.error('桌宠演示未能连接本地 Electron：' + code)
    void stop(1)
  } })
} catch (error) {
  console.error(error.message)
  await stop(1)
}
const receipts = [
  { kind: 'reading', status: 'selected', passageCount: 3, inputTokens: 5000, outputTokens: 3200 },
  { kind: 'evidence', status: 'folded', foldedLines: 12 },
  { kind: 'output', status: 'compressed', inputTokens: 1600, outputTokens: 900 },
]
receipts.forEach((receipt, i) => pending.push(setTimeout(() => {
  pet.publish({ sessionId: 'demo', callId: String(i), ...receipt })
}, 2000 + i * 4000)))
console.log('左键点桌宠说一句，右键查看鱼粮账本或调整比例。默认 5% 时，约十秒后可见 125 额度。Ctrl+C 退出。')
// The optional helper does not keep DSH alive. This demo stays open for the menu.
pending.push(setInterval(() => {}, 3600000))
JS
