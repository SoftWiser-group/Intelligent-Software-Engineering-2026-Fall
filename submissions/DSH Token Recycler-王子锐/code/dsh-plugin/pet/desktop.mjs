import { spawn } from 'node:child_process'
import { homedir } from 'node:os'
import { isAbsolute, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createReceipts } from './receipts.mjs'
import { createBanter } from './banter/controller.mjs'

const entry = fileURLToPath(new URL('./window/main.cjs', import.meta.url))

// The helper needs a graphical login environment, never DSH credentials, source
// text, or an inherited ELECTRON_RUN_AS_NODE / NODE_OPTIONS override.
function desktopEnvironment() {
  const keys = [
    'HOME', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA', 'SystemRoot', 'SYSTEMROOT',
    'WINDIR', 'PATH', 'Path', 'TMPDIR', 'TMP', 'TEMP', 'LANG', 'LC_ALL', 'LC_CTYPE',
    'DISPLAY', 'WAYLAND_DISPLAY', 'XAUTHORITY', 'XDG_RUNTIME_DIR', 'XDG_CONFIG_HOME',
    'XDG_SESSION_TYPE', 'DBUS_SESSION_BUS_ADDRESS', 'DSH_HOME',
  ]
  return Object.fromEntries(keys.filter(key => process.env[key] !== undefined)
    .map(key => [key, process.env[key]]))
}

export function createDesktopPet(options = {}, { spawnImpl = spawn, onError, generate, search } = {}) {
  const executable = options.electronPath ?? (process.platform === 'darwin'
    ? join(homedir(), '.dsh', 'electron', 'Electron.app', 'Contents', 'MacOS', 'Electron') : undefined)
  if (typeof executable !== 'string' || !isAbsolute(executable)) {
    throw new TypeError('pet.electronPath must be an absolute path to an Electron executable')
  }

  const receipts = createReceipts()
  const banter = createBanter(options.banter, { stats: receipts.stats, generate, search, update: queue })
  let queuedNotice = null
  let ready = false
  let disposed = false
  let closing
  let child
  let inFlight = false
  let dirty = false

  function warn(code) {
    try { onError?.(code) } catch { /* A visual observer must not affect DSH. */ }
  }

  function flush() {
    if (!dirty || !ready || !child?.connected || disposed || inFlight) return
    // Keep one write outstanding. Bursts coalesce only the animation; the next
    // snapshot always includes all counts and the most recent accepted receipt.
    dirty = false
    inFlight = true
    const stats = receipts.stats
    const snapshot = { ...stats, counts: { ...stats.counts } }
    const notice = queuedNotice
    queuedNotice = null
    try {
      child.send({ type: 'snapshot', stats: snapshot, notice, wallet: banter?.wallet() ?? null }, error => {
        inFlight = false
        if (error) {
          ready = false
          if (!disposed) warn('ipc-send-failed')
        } else flush()
      })
    } catch {
      ready = false
      inFlight = false
      if (!disposed) warn('ipc-send-failed')
    }
  }

  function queue(notice = null) {
    if (disposed) return
    // Coalesce slow updates, but keep the answer to a user's click ahead of animation chatter.
    if (notice && (queuedNotice?.kind !== 'banter' || notice.kind === 'banter')) queuedNotice = notice
    dirty = true
    flush()
  }

  function publish(event) {
    if (disposed || !child) return
    const notice = receipts.record(event)
    if (notice) queue(banter?.observe(event, notice) ?? notice)
  }

  try {
    const helper = spawnImpl(executable, [entry], { shell: false, windowsHide: true,
      env: desktopEnvironment(), stdio: ['ignore', 'ignore', 'ignore', 'ipc'] })
    child = helper
    let reportedError = false
    helper.on('error', error => {
      if (disposed || reportedError) return
      reportedError = true
      warn(error.code === 'ENOENT' ? 'electron-not-found' : 'electron-start-or-ipc-failed')
    })
    helper.on('message', message => {
      if (disposed || !message) return
      if (!ready && message.type === 'ready') {
        banter?.setPercent(message.percent)
        ready = true
        queue()
      } else if (ready && message.type === 'banter') {
        void banter?.speak().catch(() => warn('banter-unavailable'))
      } else if (ready && message.type === 'set-ai' && typeof message.enabled === 'boolean') {
        banter?.setAI(message.enabled)
      } else if (ready && message.type === 'set-mode') {
        banter?.setMode(message.mode)
      } else if (ready && message.type === 'set-percent') {
        banter?.setPercent(message.percent)
      }
    })
    helper.once('close', () => {
      ready = false
      child = undefined
      banter?.dispose()
      if (!disposed && !reportedError) warn('window-closed')
    })
    // A headless command can finish normally. On parent exit the helper sees
    // the channel disconnect and quits, even if Cordis did not run disposal.
    helper.unref()
    helper.channel?.unref()
  } catch {
    warn('electron-start-failed')
  }

  function dispose() {
    if (disposed) return closing
    disposed = true
    banter?.dispose()
    const helper = child
    if (!helper) return
    // IPC shutdown lets Electron persist its position. A wedged child must
    // not survive a profile reload or keep a CLI process running.
    closing = new Promise(resolve => {
      const stop = signal => {
        try { helper.kill(signal) } catch { warn('window-stop-failed') }
      }
      const deadline = setTimeout(() => { stop('SIGKILL'); resolve() }, 1500)
      helper.once('close', () => { clearTimeout(deadline); resolve() })
      try {
        if (helper.connected) helper.send({ type: 'close' }, error => { if (error) stop() })
        else stop()
      } catch { stop() }
    })
    return closing
  }

  return { publish, dispose }
}
