'use strict'

const { app, BrowserWindow, clipboard, dialog, ipcMain, Menu, nativeImage, screen, Tray } = require('electron')
const fs = require('node:fs')
const path = require('node:path')
const { queryMenu, fitPosition } = require('./menu.cjs')
const { validPercent, readPercent, writePercent } = require('./preferences.cjs')
const { createGesture } = require('./gesture.cjs')

const size = { width: 230, height: 171 }
const dataDir = app.commandLine.getSwitchValue('user-data-dir') || (process.env.DSH_HOME
  ? path.join(path.resolve(process.env.DSH_HOME), 'dsh-token-recycler-pet')
  : path.join(app.getPath('appData'), 'dsh-token-recycler-pet'))
fs.mkdirSync(dataDir, { recursive: true, mode: 0o700 })
app.setPath('userData', dataDir)
const petTitle = 'DSH Token Recycler 桌宠'
app.setName(petTitle)
const positionFile = path.join(dataDir, 'position.json')
const preferenceFile = path.join(dataDir, 'preferences.json')
let win, editor, tray, gesture, stats, wallet
let closing = false

function positionAt(point) {
  const center = { x: Math.round(point.x + size.width / 2), y: Math.round(point.y + size.height / 2) }
  const area = screen.getDisplayNearestPoint(center).workArea
  const { x, y } = fitPosition(point, size, area)
  win.setPosition(x, y)
}

function initialPosition() {
  try {
    const point = JSON.parse(fs.readFileSync(positionFile, 'utf8'))
    if (Number.isSafeInteger(point.x) && Number.isSafeInteger(point.y)) return point
  } catch { /* First use, or a previous position is unavailable. */ }
  const area = screen.getPrimaryDisplay().workArea
  return { x: area.x + area.width - size.width - 20, y: area.y + area.height - size.height - 16 }
}

function savePosition() {
  const [x, y] = win.getPosition()
  const temporary = positionFile + '.' + process.pid
  try {
    fs.writeFileSync(temporary, JSON.stringify({ x, y }), { mode: 0o600 })
    fs.renameSync(temporary, positionFile)
  } catch { /* The pet also works without a writable position file. */ }
}

function trayIcon() {
  // Two inward arrows identify the compressor at menu-bar sizes.
  const pixels = Buffer.alloc(16 * 16 * 4)
  function pixel(x, y) { pixels[(y * 16 + x) * 4 + 3] = 255 }
  for (let i = 0; i < 5; i++) {
    for (let thickness = 0; thickness < 2; thickness++) {
      pixel(1 + i + thickness, 3 + i)
      pixel(1 + i + thickness, 11 - i)
      pixel(14 - i - thickness, 3 + i)
      pixel(14 - i - thickness, 11 - i)
    }
  }
  const image = nativeImage.createFromBitmap(pixels, { width: 16, height: 16 })
  if (process.platform === 'darwin') image.setTemplateImage(true)
  return image
}

function send(message) {
  if (!closing && process.connected) process.send(message, () => {})
}

function say() {
  if (!wallet || wallet.busy) return
  if (!win.isVisible()) win.showInactive()
  send({ type: 'banter' })
}

function setPercent(percent) {
  if (!validPercent(percent)) return
  send({ type: 'set-percent', percent })
  if (!writePercent(preferenceFile, percent)) {
    void dialog.showMessageBox({ type: 'warning', message: '比例已应用到本次会话，但未能保存到本机。' })
  }
}

function restrictNavigation(surface) {
  surface.setWindowOpenHandler(() => ({ action: 'deny' }))
  surface.on('will-navigate', event => event.preventDefault())
}

function editPercent() {
  if (editor) { editor.show(); editor.focus(); return }
  const initial = validPercent(wallet?.percent) ? wallet.percent : 0
  const view = new BrowserWindow({
    width: 330, height: 190, useContentSize: true, title: '玩梗额度比例', show: false,
    resizable: false, minimizable: false, maximizable: false, fullscreenable: false, alwaysOnTop: true,
    webPreferences: { preload: path.join(__dirname, 'percent-preload.cjs'), sandbox: true,
      contextIsolation: true, nodeIntegration: false, devTools: false, partition: 'dsh-token-recycler-pet' },
  })
  editor = view
  restrictNavigation(view.webContents)
  view.on('closed', () => { editor = undefined })
  view.loadFile(path.join(__dirname, 'percent.html'), { query: { percent: String(initial) } })
    .then(() => { if (!view.isDestroyed() && !closing) { view.show(); view.focus() } })
    .catch(() => { if (!view.isDestroyed()) view.close() })
}

function currentMenu() {
  const toggle = tray && (() => {
    if (!win.isVisible()) return win.showInactive()
    editor?.close()
    gesture('cancel')
    win.hide()
  })
  return Menu.buildFromTemplate(queryMenu(stats, win.isVisible(), toggle, {
    wallet, say, setPercent, editPercent, setMode: mode => send({ type: 'set-mode', mode }),
    copySource: url => clipboard.writeText(url),
  }))
}

function shutdown() {
  if (closing) return
  closing = true
  tray?.destroy()
  app.quit()
}

process.on('disconnect', shutdown)
process.on('message', msg => {
  if (msg?.type === 'close') return shutdown()
  if (msg?.type !== 'snapshot' || !msg.stats) return
  stats = msg.stats
  wallet = msg.wallet
  if (msg.notice && win?.isVisible() && !win.webContents.isLoadingMainFrame()) {
    win.webContents.send('compression:notice', msg.notice)
  }
})

async function start() {
  if (!process.connected || closing) return shutdown()
  Menu.setApplicationMenu(null)
  if (process.platform === 'darwin') app.setActivationPolicy('accessory')
  win = new BrowserWindow({
    ...size, title: petTitle, show: false, frame: false, transparent: true,
    backgroundColor: '#00000000', hasShadow: false, skipTaskbar: true,
    alwaysOnTop: true, resizable: false, fullscreenable: false, focusable: false,
    acceptFirstMouse: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'), contextIsolation: true,
      sandbox: true, nodeIntegration: false, devTools: false, partition: 'dsh-token-recycler-pet',
    },
  })
  if (process.platform === 'darwin') {
    win.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true, skipTransformProcessType: true })
  }
  positionAt(initialPosition())
  const reposition = () => { if (win && !win.isDestroyed()) positionAt(win.getBounds()) }
  screen.on('display-removed', reposition)
  screen.on('display-metrics-changed', reposition)
  const surface = win.webContents
  restrictNavigation(surface)
  gesture = createGesture({ getOrigin: () => win.getPosition(), move: positionAt, save: savePosition, say })
  surface.on('context-menu', event => {
    event.preventDefault()
    gesture('cancel')
    currentMenu().popup({ window: win })
  })
  ipcMain.on('compression:gesture', (event, ...args) => {
    if (event.sender === surface && event.senderFrame === surface.mainFrame && win.isVisible()) gesture(...args)
  })
  ipcMain.on('compression:edit-percent', (event, percent) => {
    if (!editor || event.sender !== editor.webContents || event.senderFrame !== editor.webContents.mainFrame) return
    if (percent !== null && !validPercent(percent)) return
    if (percent !== null) setPercent(percent)
    editor.close()
  })
  win.on('hide', () => {
    gesture('cancel')
    editor?.close()
  })
  tray = new Tray(trayIcon())
  tray.setToolTip(petTitle + ' · 查询与显示')
  const trayMenu = () => tray.popUpContextMenu(currentMenu())
  tray.on('click', trayMenu)
  tray.on('right-click', trayMenu)
  win.on('closed', shutdown)
  await win.loadFile(path.join(__dirname, 'index.html'))
  if (closing) return
  win.showInactive()
  const percent = readPercent(preferenceFile)
  send(percent === undefined ? { type: 'ready' } : { type: 'ready', percent })
}

app.whenReady().then(start).catch(() => {
  process.stderr.write('compression desktop pet could not start\n')
  app.exit(1)
})
