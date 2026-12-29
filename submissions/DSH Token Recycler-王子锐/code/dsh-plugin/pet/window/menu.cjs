'use strict'

const { number, tokenChange } = require('../token-display.cjs')

const row = label => ({ label, enabled: false })

function walletMenu(wallet) {
  if (!wallet) return [row('等待桌宠账本')]
  return [
    row('正文净节省（已计量）　' + number(wallet.netSaved) + ' token'),
    row('虚拟额度（' + number(wallet.percent) + '%）　' + number(wallet.limit) + ' token'),
    { type: 'separator' },
    row('AI 实际已用（已报告）　' + number(wallet.spent) + ' token'),
    row('本次调用预留　' + number(wallet.reserved) + ' token'),
    row('待核占用（用量未知）　' + number(wallet.unsettled) + ' token'),
    row('可用额度　' + number(wallet.available) + ' token'),
    row('联网搜索　' + number(wallet.searches ?? 0) + ' 次'),
    row('搜索缓存命中　' + number(wallet.cacheHits ?? 0) + ' 次'),
  ]
}

function sourceMenu(source, copySource) {
  try {
    const url = new URL(source.url)
    if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password) return []
    const title = String(source.title || url.hostname).replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/gu, ' ').trim().slice(0, 100)
    return [row(title), row(url.hostname), { label: '复制来源链接', enabled: Boolean(copySource),
      click: () => copySource?.(url.href) }]
  } catch { return [] }
}

function queryMenu(stats, visible, toggleVisibility, { wallet, say, setMode, setPercent, editPercent, copySource } = {}) {
  const counts = stats?.counts ?? {}
  const before = stats?.toolInputTokens ?? 0
  const after = stats?.toolOutputTokens ?? 0
  const readings = counts.reading ?? 0
  const measured = stats?.measuredReadings ?? 0
  const readingRows = []
  if (measured > 0) {
    const input = stats.readingInputTokens
    const output = stats.readingOutputTokens
    readingRows.push(row('阅读原文 → 证据包　' + number(input) + ' → ' + number(output) + ' token'),
      row('阅读合计　' + tokenChange(input, output)))
  }
  if (readings > measured) readingRows.push(row('阅读用量未知　' + number(readings - measured) + ' 次'))
  if (!readings) readingRows.push(row('阅读用量　暂无记录'))
  const items = [
    { label: '最近一次', submenu: [row(stats?.last?.text ?? '尚无压缩记录')] },
    { label: '本次累计', submenu: [
      row('阅读压缩　' + number(counts.reading ?? 0) + ' 次'),
      row('工具输出压缩　' + number(counts.output ?? 0) + ' 次'),
      row('证据去重　' + number(counts.evidence ?? 0) + ' 次'),
      row('回传原文　' + number(counts.fallback ?? 0) + ' 次'),
      { type: 'separator' },
      ...readingRows,
      row('工具正文　' + number(before) + ' → ' + number(after) + ' token'),
      row('工具正文节省　' + number(before - after) + ' token'),
      row('已折叠重复原文　' + number(stats?.foldedLines ?? 0) + ' 行'),
    ] },
  ]
  if (wallet !== null) {
    const mode = wallet?.mode ?? 'local'
    const modes = [
      ['local', '本地短句', true],
      ['ai', 'AI 即兴（会调用模型）', wallet?.aiAvailable === true],
      ['web', '联网找梗（会搜索并调用模型）', wallet?.webAvailable === true],
    ]
    const presets = [0, 5, 10, 20]
    const sources = sourceMenu(wallet?.lastSource, copySource)
    items.push(
      { label: '鱼粮账本', submenu: walletMenu(wallet) },
      { type: 'separator' },
      { label: '让鲸鱼说一句', enabled: Boolean(wallet && !wallet.busy && say), click: say },
      { label: '玩梗模式', enabled: Boolean(wallet && setMode), submenu: modes.map(([value, label, enabled]) => ({
        label, type: 'radio', enabled, checked: mode === value, click: () => setMode?.(value),
      })) },
      { label: '玩梗额度比例', enabled: Boolean(wallet && setPercent), submenu: [
        ...presets.map(value => ({ label: value + '%', type: 'radio', checked: wallet?.percent === value,
          click: () => setPercent?.(value) })),
        { label: presets.includes(wallet?.percent) || !wallet ? '自定义…' : '自定义（' + wallet.percent + '%）…',
          type: 'radio', checked: Boolean(wallet && !presets.includes(wallet.percent)), enabled: Boolean(editPercent), click: editPercent },
      ] },
      { label: '最近梗来源', enabled: sources.length > 0, submenu: sources.length ? sources : [row('尚无来源')] },
    )
  }
  if (toggleVisibility) items.push(
    { type: 'separator' },
    { label: visible ? '隐藏桌宠' : '显示桌宠', click: toggleVisibility },
  )
  return items
}

// Electron reports global desktop coordinates in device-independent pixels.
function fitPosition(point, size, area) {
  const clamp = (n, start, room) => Math.max(start, Math.min(Math.round(n), start + room))
  return {
    x: clamp(point.x, area.x, Math.max(0, area.width - size.width)),
    y: clamp(point.y, area.y, Math.max(0, area.height - size.height)),
  }
}

module.exports = { queryMenu, fitPosition }
