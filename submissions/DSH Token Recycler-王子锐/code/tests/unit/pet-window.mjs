import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import menu from '../../dsh-plugin/pet/window/menu.cjs'
import gesture from '../../dsh-plugin/pet/window/gesture.cjs'
import preferences from '../../dsh-plugin/pet/window/preferences.cjs'

const { queryMenu, fitPosition } = menu

test('right click before the first event shows an empty history and zero totals', () => {
  const [recent, totals] = queryMenu(null, true)
  assert.equal(recent.submenu[0].label, '尚无压缩记录')
  assert.ok(totals.submenu.some(item => item.label === '阅读用量　暂无记录'))
  assert.ok(totals.submenu.some(item => item.label === '工具正文节省　0 token'))
})

test('queries display the last event and the host counters with explicit units', () => {
  const stats = {
    counts: { reading: 1, output: 2, evidence: 3, fallback: 4 },
    measuredReadings: 1, readingInputTokens: 5000, readingOutputTokens: 3200,
    toolInputTokens: 2190, toolOutputTokens: 1024, foldedLines: 15,
    last: { kind: 'evidence', text: '证据去重：折叠 15 行' },
  }
  const [recent, totals] = queryMenu(stats, true)
  assert.equal(recent.submenu[0].label, stats.last.text)
  const labels = totals.submenu.map(row => row.label).filter(Boolean)
  for (const expected of [
    '阅读压缩　1 次', '工具输出压缩　2 次', '证据去重　3 次', '回传原文　4 次',
    '工具正文　2,190 → 1,024 token', '工具正文节省　1,166 token', '已折叠重复原文　15 行',
  ]) assert.ok(labels.includes(expected), expected)
  assert.ok(labels.some(label => /5,?000\s*→\s*3,?200 token/.test(label)))
  assert.ok(labels.some(label => /节省\s*1,?800 token/.test(label)))
})

test('reading totals distinguish partial and missing counts from an actual zero saving', () => {
  const summarize = (measuredReadings, readingInputTokens, readingOutputTokens) =>
    queryMenu({ counts: { reading: 3 }, measuredReadings, readingInputTokens, readingOutputTokens }, true)[1]
      .submenu.map(row => row.label).filter(label => label && !label.includes('工具')).join('\n')
  const partial = summarize(2, 58, 73)
  assert.match(partial, /增加\s*15 token/)
  assert.match(partial, /阅读用量未知\s*1 次/)
  const missing = summarize(0, 0, 0)
  assert.match(missing, /阅读用量未知\s*3 次/)
  assert.doesNotMatch(missing, /阅读合计|节省\s*0 token|持平/)
  assert.match(summarize(3, 900, 900), /(?:节省\s*0 token|持平)/)
})

test('a hidden pet can be restored from the tray and queries do not change counters', () => {
  let visible = true
  const toggle = () => { visible = !visible }
  const hide = queryMenu(undefined, visible, toggle).at(-1)
  assert.equal(hide.label, '隐藏桌宠')
  hide.click()
  const show = queryMenu(undefined, visible, toggle).at(-1)
  assert.equal(show.label, '显示桌宠')
  show.click()
  assert.ok(visible)
})

test('wallet shows measured savings, reported use, outstanding holds and remaining virtual credit', () => {
  const wallet = { netSaved: 10000, percent: 5, limit: 500, spent: 90,
    reserved: 100, unsettled: 75, available: 235, aiEnabled: false, busy: true }
  const menu = queryMenu({ last: { text: '阅读压缩：节省 100 token' } }, true, undefined, { wallet })
  assert.deepEqual(menu.find(item => item.label === '鱼粮账本').submenu.map(item => item.label).filter(Boolean), [
    '正文净节省（已计量）　10,000 token', '虚拟额度（5%）　500 token', 'AI 实际已用（已报告）　90 token',
    '本次调用预留　100 token', '待核占用（用量未知）　75 token', '可用额度　235 token',
    '联网搜索　0 次', '搜索缓存命中　0 次',
  ])
  assert.equal(menu[0].submenu[0].label, '阅读压缩：节省 100 token')
})

test('native menus separate speaking from mode selection, editing budget and copying sources', () => {
  const actions = []
  const controls = { setMode: mode => actions.push(mode), say: () => actions.push('say'),
    setPercent: percent => actions.push(percent), editPercent: () => actions.push('edit'), copySource: url => actions.push(url) }
  const get = (wallet, label) => queryMenu(null, true, undefined, { wallet, ...controls }).find(item => item.label === label)
  const wallet = { percent: 37, mode: 'web', aiAvailable: true, webAvailable: true, searches: 2, cacheHits: 1,
    lastSource: { title: 'Example', url: 'https://example.org/source' } }
  assert.equal(get(undefined, '让鲸鱼说一句').enabled, false)
  assert.equal(get(null, '让鲸鱼说一句'), undefined)
  assert.equal(get({}, '让鲸鱼说一句').enabled, true)
  assert.equal(get({ busy: true }, '让鲸鱼说一句').enabled, false)
  assert.deepEqual(get({}, '玩梗模式').submenu.map(item => [item.checked, item.enabled]),
    [[true, true], [false, false], [false, false]])
  const modes = get(wallet, '玩梗模式').submenu
  assert.deepEqual(modes.map(item => item.checked), [false, false, true])
  for (const item of modes) item.click()
  const budget = get(wallet, '玩梗额度比例').submenu
  assert.ok(budget.at(-1).checked)
  assert.match(budget.at(-1).label, /37%/)
  for (const item of budget) item.click()
  assert.deepEqual(actions, ['local', 'ai', 'web', 0, 5, 10, 20, 'edit'])
  assert.match(get(wallet, '鱼粮账本').submenu.at(-2).label, /2 次/)
  assert.match(get(wallet, '鱼粮账本').submenu.at(-1).label, /1 次/)
  get(wallet, '最近梗来源').submenu.at(-1).click()
  get(wallet, '让鲸鱼说一句').click()
  assert.deepEqual(actions.slice(-2), ['https://example.org/source', 'say'])
  for (const url of ['', 'javascript:alert(1)', 'file:///tmp/x', 'https://key:secret@example.org/']) {
    assert.equal(get({ lastSource: { title: 'x', url } }, '最近梗来源').enabled, false)
  }
})

test('only a completed short click speaks, a double click speaks once and only a drag saves position', () => {
  const calls = []
  let time = 0
  const step = gesture.createGesture({ getOrigin: () => [100, 80], now: () => time,
    move: pt => calls.push(pt), save: () => calls.push('save'), say: () => calls.push('say') })
  step('start', 20, 10); step('move', 21, 11); step('end', 21, 11)
  time += 120
  step('start', 20, 10); step('end', 20, 10, 2)
  assert.deepEqual(calls, ['say'])
  time += 500
  step('start', 20, 10); step('end', 20, 10)
  step('start', 20, 10); step('cancel'); step('end', 20, 10)
  step('start', 20, 10); time += 700; step('end', 20, 10)
  step('start', 20, 10); step('move', 23, 14); step('end', 40, 25)
  assert.deepEqual(calls, ['say', 'say', { x: 103, y: 84 }, { x: 120, y: 95 }, 'save'])
})

test('only a validated integer preference survives restart, including zero', t => {
  const dir = mkdtempSync(join(tmpdir(), 'pet-preferences-'))
  t.after(() => rmSync(dir, { recursive: true, force: true }))
  const file = join(dir, 'preferences.json')
  assert.equal(preferences.readPercent(file), undefined)
  for (const value of [0, 1, 37, 100]) {
    assert.ok(preferences.writePercent(file, value))
    assert.deepEqual(JSON.parse(readFileSync(file)), { percent: value })
    assert.equal(preferences.readPercent(file), value)
  }
  for (const value of [NaN, -1, 101, 3.5, '5', null]) {
    assert.equal(preferences.writePercent(file, value), false)
    assert.equal(preferences.readPercent(file), 100)
  }
  assert.deepEqual(readdirSync(dir), ['preferences.json'])
  for (const invalid of ['null', 'bad-json', '{"percent":-1}']) {
    writeFileSync(file, invalid)
    assert.equal(preferences.readPercent(file), undefined)
  }
})

test('positions fit after a monitor is removed and support negative monitor coordinates', () => {
  const area = { x: -1600, y: 52, width: 1600, height: 1000 }
  const size = { width: 230, height: 171 }
  assert.deepEqual(fitPosition({ x: -9999, y: -1234 }, size, area), { x: -1600, y: 52 })
  assert.deepEqual(fitPosition({ x: 1234, y: 2345 }, size, area), { x: -230, y: 881 })
  assert.deepEqual(fitPosition({ x: -470, y: 550 }, size, area), { x: -470, y: 550 })
})
