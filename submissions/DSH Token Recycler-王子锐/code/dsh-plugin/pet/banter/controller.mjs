import { RESERVE_TOKENS, WEB_MAX_RESERVE, webReserve } from './generator.mjs'
import { createLocalLines } from './lines.mjs'
import { createMemeCache } from './meme-cache.mjs'

const validCount = value => Number.isSafeInteger(value) && value >= 0
const validPercent = value => Number.isInteger(value) && value >= 0 && value <= 100

function factOf(event, kind) {
  const fact = { kind }
  for (const key of ['passageCount', 'inputTokens', 'outputTokens', 'foldedLines']) {
    if (validCount(event[key])) fact[key] = event[key]
  }
  return fact
}

export function createBanter(config = {}, { stats, generate, search, update, now = Date.now, timeoutMs = 15000 }) {
  if (!config || typeof config !== 'object' || Array.isArray(config)) throw new TypeError('pet.banter must be an object')
  if (config.enabled !== undefined && typeof config.enabled !== 'boolean') throw new TypeError('pet.banter.enabled must be a boolean')
  if (config.enabled === false) return
  let percent = config.percent ?? 5
  if (!validPercent(percent)) throw new TypeError('pet.banter.percent must be an integer between 0 and 100')
  const localLine = createLocalLines()
  const cache = createMemeCache(now)
  const aiAvailable = typeof generate === 'function'
  const webAvailable = aiAvailable && typeof search === 'function'
  let fact, active, draining, disposed = false, mode = 'local'
  let spent = 0, unsettled = 0, searches = 0, cacheHits = 0, lastSource = null

  function wallet() {
    const netSaved = stats.readingInputTokens - stats.readingOutputTokens + stats.toolInputTokens - stats.toolOutputTokens
    const limit = Math.floor(Math.max(0, netSaved) * percent / 100)
    const reserved = active?.reserve ?? 0
    return { netSaved, percent, limit, spent, reserved, unsettled,
      available: Math.max(0, limit - spent - reserved - unsettled),
      busy: Boolean(active), mode, aiEnabled: mode !== 'local', aiAvailable, webAvailable, searches, cacheHits, lastSource }
  }

  function setMode(value) {
    if (disposed || mode === value || !(value === 'local' || (value === 'ai' && aiAvailable) || (value === 'web' && webAvailable))) return
    mode = value
    if (active) { active.cancelled = true; active.controller.abort() }
    update()
  }

  function setPercent(value) {
    if (disposed || value === percent || !validPercent(value)) return
    percent = value
    update()
  }

  async function speak() {
    if (disposed || active) return
    const current = fact
    const web = mode === 'web'
    const local = reason => update({ kind: 'banter', text: '鲸鱼说 · 本地' + reason,
      line: localLine(web ? { kind: 'meme' } : current) })
    if (mode === 'local') return local('')
    if (draining) return local('（等待上一笔结束）')
    let article = web ? cache.peek() : null
    const fromCache = Boolean(article)
    const reserve = web ? (article ? webReserve(article) : WEB_MAX_RESERVE) : RESERVE_TOKENS
    if (wallet().available < reserve) return local('（鱼粮不足）')
    if (!web && !current) return local('（尚无压缩回执）')
    if (web && !article && !cache.maySearch()) return local('（暂无新梗）')

    const controller = new AbortController()
    const { signal } = controller
    const tx = { controller, reserve, dispatched: false, searched: false, cancelled: false }
    active = tx
    update()
    function authorize() {
      signal.throwIfAborted()
      if (wallet().limit - spent - unsettled < tx.reserve) throw new Error('reservation no longer funded')
    }
    const timer = setTimeout(() => controller.abort(), timeoutMs)
    timer.unref?.()
    const aborted = new Promise(resolve => signal.addEventListener('abort', () => resolve(null), { once: true }))
    const call = Promise.resolve().then(async () => {
      authorize()
      if (web && !article) {
        const articles = await search({ signal, onSearch() {
          authorize()
          if (tx.searched || !cache.maySearch()) throw new Error('search already attempted')
          tx.searched = true
          searches++
          cache.searched()
        } })
        signal.throwIfAborted()
        if (!tx.searched) return null
        cache.add(articles)
        article = cache.peek()
        if (!article) return null
        tx.reserve = webReserve(article)
      }
      authorize()
      return generate({ ...(web ? { article } : { notice: current }), signal, onDispatch() {
        authorize()
        if (tx.dispatched) throw new Error('reservation already used')
        tx.dispatched = true
        if (web) {
          cache.use(article)
          if (fromCache) cacheHits++
        }
      } })
    }).catch(() => null)
    const result = await Promise.race([aborted, call])
    clearTimeout(timer)
    active = undefined
    if (tx.dispatched) {
      if (validCount(result?.totalTokens)) spent += result.totalTokens
      else unsettled += tx.reserve
    }
    // A timed-out search or model stream can still be finishing at the provider.
    if (signal.aborted) {
      draining = call
      void call.then(late => {
        draining = undefined
        if (disposed) return
        if (tx.dispatched && !validCount(result?.totalTokens) && validCount(late?.totalTokens)) {
          unsettled -= tx.reserve
          spent += late.totalTokens
        }
        update()
      })
    }
    if (disposed) return
    if (tx.cancelled) return update()
    if (tx.dispatched && result?.text && !signal.aborted) {
      if (web) lastSource = { title: article.title, url: article.url }
      update({ kind: 'banter', text: web ? '鲸鱼说 · 联网' : '鲸鱼说 · AI', line: result.text })
    } else if (!tx.dispatched && wallet().available < tx.reserve) local('（鱼粮不足）')
    else if (signal.aborted) local('（请求超时）')
    else local(web && !tx.dispatched ? '（暂无可用梗源）' : '（AI 未完成）')
  }

  return {
    observe(event, receipt) { fact = factOf(event, receipt.kind); return receipt },
    wallet, setMode, setPercent, setAI(enabled) { setMode(enabled ? 'ai' : 'local') }, speak,
    dispose() { disposed = true; active?.controller.abort() },
  }
}
