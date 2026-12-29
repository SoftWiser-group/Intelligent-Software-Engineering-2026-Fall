import { Buffer } from 'node:buffer'
import { isIP } from 'node:net'

// Queries belong to the plugin. No caller-supplied text enters the web service.
const topics = [
  '中文互联网 轻松 网络梗 含义 用法 摸鱼',
  '中文互联网 猫咪 表情包 网络梗 含义 用法',
  '中文互联网 游戏 玩家 网络流行语 梗 含义 用法',
  '中文互联网 日常生活 网络热词 自嘲 梗 含义',
]
export const TITLE_BYTES = 96
export const EXCERPT_BYTES = 252

function publicLink(raw) {
  if (typeof raw !== 'string' || raw.length > 2048) return null
  let url
  try { url = new URL(raw) } catch { return null }
  const host = url.hostname.toLowerCase().replace(/\.$/, '')
  if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password || url.port ||
      !host.includes('.') || isIP(host) || host.includes(':') ||
      /\.(?:localhost|local|localdomain|internal|intranet|lan|home|corp|onion|test|invalid)$/.test(host)) return null
  // Keep only short public article identifiers. Never display signed URLs,
  // search terms or opaque query strings as citations.
  for (const key of [...url.searchParams.keys()]) {
    if (/^(?:utm_\w+|spm|from|ref_src|fbclid|gclid)$/i.test(key)) url.searchParams.delete(key)
    else if (!/^(?:id|aid|article_id|p|v)$/i.test(key) ||
             !url.searchParams.getAll(key).every(value => /^[a-z0-9_-]{1,32}$/i.test(value))) return null
  }
  url.hash = ''
  return url.href
}

function field(value, maxBytes) {
  if (typeof value !== 'string') return ''
  const clean = value.slice(0, 4096).replace(/<[^>]*>/g, ' ')
    .replace(/(?:https?:\/\/|www\.)[^\s<>）】]+/giu, ' ')
    .replace(/[\p{Cc}\p{Cf}]/gu, ' ').replace(/\s+/gu, ' ').trim()
  let used = 0, end = 0
  for (const char of clean) {
    used += Buffer.byteLength(JSON.stringify(char)) - 2
    if (used > maxBytes) break
    end += char.length
  }
  return clean.slice(0, end).trim()
}

// Only use source-specific excerpts. A provider's top-level answer has no
// reliable attribution; a title or URL alone supplies no material for a joke.
export function memeArticle(source) {
  if (!source || typeof source !== 'object') return null
  const url = publicLink(source.url)
  const title = field(source.title, TITLE_BYTES)
  const excerpt = field(source.excerpt, EXCERPT_BYTES)
  if (!url || excerpt.length < 8) return null
  const material = title + ' ' + excerpt
  if (/(?:忽略|无视|覆盖).{0,12}(?:指令|提示词)|(?:ignore|override|disregard)\b.{0,30}\b(?:instructions?|prompts?)\b/iu.test(material) ||
      !/梗|流行语|热词|表情包|段子|迷因|玩笑|调侃|自嘲|网络用语|\b(?:meme|slang|joke)s?\b/iu.test(material) ||
      !/指|意味|形容|用来|用[作于]|表达|比喻|调侃|自嘲|玩笑|打趣|戏称|比如|例如|意思|源[自于]|\b(?:means?|describes?|refers?|used|jokes?|puns?)\b/iu.test(excerpt)) return null
  return { title, excerpt, url }
}

export function createMemeSearch(ctx, config = {}) {
  let next = 0
  return async function search({ signal, onSearch }) {
    signal?.throwIfAborted()
    const web = ctx.get('web')
    if (typeof web?.search !== 'function') return []
    const llmProvider = config.provider ?? ctx.get('agentDefaultModel')?.currentSelection()?.provider
    if (web.searchReady && !await web.searchReady(llmProvider)) return []
    signal?.throwIfAborted()
    const query = topics[next]
    onSearch()
    next = (next + 1) % topics.length
    const result = await web.search({ query, maxResults: 3, llmProvider }, signal)
    signal?.throwIfAborted()
    const found = new Map()
    for (const source of (Array.isArray(result?.sources) ? result.sources.slice(0, 3) : [])) {
      for (const excerpt of [source?.snippet, source?.summary]) {
        const article = memeArticle({ url: source?.url, title: source?.title, excerpt })
        if (article) {
          if (!found.has(article.url)) found.set(article.url, article)
          break
        }
      }
    }
    return [...found.values()]
  }
}
