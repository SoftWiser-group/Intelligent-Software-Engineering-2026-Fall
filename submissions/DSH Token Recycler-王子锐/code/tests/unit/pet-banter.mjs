import assert from 'node:assert/strict'
import test from 'node:test'
import { setImmediate as nextTurn, setTimeout as wait } from 'node:timers/promises'
import { createBanter } from '../../dsh-plugin/pet/banter/controller.mjs'
import { RESERVE_TOKENS, WEB_MAX_RESERVE, webReserve } from '../../dsh-plugin/pet/banter/generator.mjs'
import { createReceipts } from '../../dsh-plugin/pet/receipts.mjs'

function setup(generate, options = {}) {
  const receipts = createReceipts(), notices = []
  const pet = createBanter({}, { stats: receipts.stats, generate, update: notice => notices.push(notice), ...options })
  let id = 0
  function read(inputTokens, outputTokens, errors = {}) {
    const event = { kind: 'reading', status: 'selected', passageCount: 3, sessionId: 'private-session',
      callId: String(++id), inputTokens, outputTokens, ...errors }
    return pet.observe(event, receipts.record(event))
  }
  return { pet, read, notices, receipts }
}

test('automatic receipts show facts; manual local clicks are free and never replace the last receipt', async () => {
  let time = 0, calls = 0
  const { pet, read, notices, receipts } = setup(() => calls++, { now: () => time })
  await pet.speak()
  assert.match(notices.at(-1).line, /鱼|账本/)
  assert.equal(read(7000, 1000).line, undefined)
  assert.equal(read(0, 10).line, undefined)
  time += 30_000
  assert.equal(read(0, 15).line, undefined)
  const last = receipts.stats.last
  await pet.speak()
  assert.match(notices.at(-1).line, /盒子|包装/)
  assert.equal(receipts.stats.last, last)
  assert.match(notices.at(-1).text, /本地/)
  assert.equal(pet.wallet().netSaved, 5975)
  assert.equal(pet.wallet().limit, 298)
  pet.setAI(true)
  assert.equal(calls, 0)
})

test('one reservation debounces clicks, uses the captured event and reports actual spend', async () => {
  let resolve, calls = 0
  const { pet, read, notices } = setup(async ({ notice, onDispatch }) => {
    assert.deepEqual(notice, { kind: 'reading', passageCount: 3, inputTokens: 6746, outputTokens: 1017 })
    onDispatch(); calls++
    return new Promise(r => { resolve = r })
  })
  read(6746, 1017, { text: 'private source', question: 'private question' })
  pet.setAI(true)
  const first = pet.speak()
  await pet.speak()
  assert.equal(pet.wallet().reserved, RESERVE_TOKENS)
  assert.equal(pet.wallet().available, 286 - RESERVE_TOKENS)
  read(0, 2000)
  resolve({ text: '鱼粮到账。', totalTokens: 65 })
  await first
  assert.equal(notices.at(-1).line, '鱼粮到账。')
  assert.equal(pet.wallet().spent, 65)
  assert.equal(pet.wallet().available, 121)
  await pet.speak()
  assert.match(notices.at(-1).text, /鱼粮不足/)
  assert.equal(calls, 1)
})

test('preflight failures release the reserve, ambiguous spend holds it, excess debits are recorded in full', async () => {
  const results = ['preflight', 'unknown', 'over']
  const { pet, read } = setup(async ({ onDispatch }) => {
    const mode = results.shift()
    if (mode === 'preflight') throw new Error('missing route')
    onDispatch()
    if (mode === 'unknown') throw new Error('stream lost')
    return { text: null, totalTokens: 850 }
  })
  read(21000, 1000)
  pet.setAI(true)
  await pet.speak()
  assert.equal(pet.wallet().available, 1000)
  await pet.speak()
  assert.equal(pet.wallet().unsettled, RESERVE_TOKENS)
  assert.equal(pet.wallet().spent, 0)
  await pet.speak()
  assert.equal(pet.wallet().spent, 850)
  assert.equal(pet.wallet().available, 0)
})

test('a short reading can cancel the available reservation before provider dispatch', async () => {
  let sends = 0
  const { pet, read, notices } = setup(async ({ onDispatch }) => { onDispatch(); sends++ })
  read(5200, 0)
  pet.setAI(true)
  const promise = pet.speak()
  read(0, 500)
  await promise
  assert.equal(pet.wallet().unsettled, 0)
  assert.equal(sends, 0)
  assert.match(notices.at(-1).text, /鱼粮不足/)
})

test('timeout releases the UI, reserves unknown spend and reconciles an eventual receipt once', async () => {
  let finish, sends = 0
  const { pet, read, notices } = setup(async ({ onDispatch }) => {
    onDispatch()
    sends++
    return new Promise(resolve => { finish = resolve })
  }, { timeoutMs: 10 })
  read(18100, 100)
  pet.setAI(true)
  const action = pet.speak()
  await wait(25)
  await action
  assert.match(notices.at(-1).text, /超时/)
  assert.equal(pet.wallet().busy, false)
  assert.equal(pet.wallet().unsettled, RESERVE_TOKENS)
  await pet.speak()
  assert.match(notices.at(-1).text, /等待上一笔/)
  assert.equal(sends, 1)
  finish({ text: '已过期的台词', totalTokens: 72 })
  await nextTurn()
  assert.equal(pet.wallet().unsettled, 0)
  assert.equal(pet.wallet().available, 828)
  assert.ok(notices.every(n => n?.line !== '已过期的台词'))
})

test('switching off cancels an in-flight reply and shutting down never produces another bubble', async () => {
  let signal, done
  const { pet, read, notices } = setup(async options => {
    signal = options.signal
    options.onDispatch()
    return new Promise(r => { done = r })
  })
  read(10000, 100)
  pet.setAI(true)
  const first = pet.speak()
  await nextTurn()
  pet.setAI(false)
  await first
  assert.equal(signal.aborted, true)
  assert.equal(pet.wallet().aiEnabled, false)
  pet.dispose()
  const n = notices.length
  done({ text: '太迟了', totalTokens: 75 })
  await nextTurn()
  assert.equal(notices.length, n)
})

const articles = ['摸鱼', '躺平'].map((word, i) => ({
  title: word + '这个梗是什么意思', excerpt: word + '是一种日常生活的自嘲。', url: 'https://example.org/meme/' + i,
}))

test('web clicks share safe unused search results, charge generation once each, and expire sources', async () => {
  let time = 0, calls = 0, searches = 0
  const { pet, read, notices } = setup(async ({ article, notice, onDispatch }) => {
    assert.equal(notice, undefined)
    assert.equal(pet.wallet().reserved, webReserve(article))
    onDispatch(); calls++
    return { text: article.title, totalTokens: 51 }
  }, { now: () => time, search: async ({ onSearch }) => {
    assert.equal(pet.wallet().reserved, WEB_MAX_RESERVE)
    onSearch(); searches++
    return [articles[0], { ...articles[0], url: 'https://example.org/mirror' }, articles[1]]
  } })
  pet.setMode('web')
  await pet.speak()
  assert.equal(searches, 0)
  assert.match(notices.at(-1).text, /鱼粮不足/)
  read(4000, 0)
  pet.setPercent(75)
  await pet.speak()
  assert.deepEqual(pet.wallet().lastSource, { title: articles[0].title, url: articles[0].url })
  await pet.speak()
  assert.equal(pet.wallet().lastSource.url, articles[1].url)
  await pet.speak()
  assert.match(notices.at(-1).text, /暂无新梗/)
  assert.deepEqual([searches, calls, pet.wallet().cacheHits, pet.wallet().spent], [1, 2, 1, 102])
  time += 61_000
  await pet.speak()
  assert.equal(calls, 2, 'retrieving already used results creates no new generation')
  time += 6 * 60 * 60 * 1000
  await pet.speak()
  assert.equal(calls, 3)
})

test('reducing the percentage during a search releases the generation reserve and keeps search accounting', async () => {
  let resume, calls = 0
  const { pet, read, notices } = setup(() => { calls++ }, { search: async ({ onSearch }) => {
    onSearch()
    return new Promise(resolve => { resume = resolve })
  } })
  read(20000, 0)
  pet.setMode('web')
  const first = pet.speak()
  await nextTurn()
  pet.setPercent(0)
  assert.equal(pet.wallet().available, 0)
  resume(articles)
  await first
  assert.match(notices.at(-1).text, /鱼粮不足/)
  assert.deepEqual([calls, pet.wallet().searches, pet.wallet().spent, pet.wallet().unsettled], [0, 1, 0, 0])
  for (const invalid of [101, -1, 0.1, null, '5']) pet.setPercent(invalid)
  assert.equal(pet.wallet().percent, 0)
})

test('lowering the quota while the model is running preserves reserved and actual spend', async () => {
  let finish
  const { pet, read } = setup(async ({ onDispatch }) => {
    onDispatch()
    return new Promise(resolve => { finish = resolve })
  })
  read(20000, 0)
  pet.setMode('ai')
  const action = pet.speak()
  await nextTurn()
  pet.setPercent(0)
  assert.equal(pet.wallet().reserved, RESERVE_TOKENS)
  finish({ text: '鱼', totalTokens: 59 })
  await action
  assert.deepEqual([pet.wallet().available, pet.wallet().spent], [0, 59])
  pet.setPercent(1)
  assert.equal(pet.wallet().available, 141)
})

test('a cancelled search cannot consume a model call or show stale sources', async () => {
  let resume, calls = 0
  const { pet, read } = setup(() => { calls++ }, { search: async ({ onSearch }) => {
    onSearch()
    return new Promise(resolve => { resume = resolve })
  } })
  read(20000, 0)
  pet.setMode('web')
  const action = pet.speak()
  await nextTurn()
  pet.setMode('local')
  await action
  resume(articles)
  await nextTurn()
  assert.deepEqual([calls, pet.wallet().lastSource, pet.wallet().unsettled], [0, null, 0])
})
