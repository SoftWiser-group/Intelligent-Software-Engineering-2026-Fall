// Only fixed vocabulary can enter the index. Never copy source snippets, names,
// values, error codes, or physical line numbers into the initial notice.
const VOCABULARY = [
  'AssertionError', 'Traceback', 'FAIL', 'ERROR', 'FATAL', 'exception',
  'FIXME', 'TODO', 'completed', 'finished', 'passed', 'succeeded', 'success', 'ok',
  '=== run ', '"stage":',
]
const MAX_USEFUL_MATCHES = 32
const MAX_ENTRIES = 6
const MAX_INDEX_CHARS = 900

function escapeRegex(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

export function indexV3(text) {
  const entries = []
  for (const query of VOCABULARY) {
    const pattern = /^\w+$/.test(query) ? `\\b${escapeRegex(query)}\\b` : escapeRegex(query)
    const regex = new RegExp(pattern, 'giu')
    let count = 0
    let last = 0
    for (const match of text.matchAll(regex)) {
      count += 1
      last = match.index
      // Once dense, the term is not a navigation aid. Do not allocate all hits.
      if (count > MAX_USEFUL_MATCHES) break
    }
    if (count && count <= MAX_USEFUL_MATCHES) entries.push({ query, matches: count, readOffset: Math.max(0, last - 180) })
  }
  entries.sort((a, b) => a.matches - b.matches || VOCABULARY.indexOf(a.query) - VOCABULARY.indexOf(b.query))
  const chosen = []
  for (const entry of entries.slice(0, MAX_ENTRIES)) {
    const candidate = [...chosen, entry]
    if (JSON.stringify(candidate).length + 390 > MAX_INDEX_CHARS) break
    chosen.push(entry)
  }
  if (!chosen.length) return '' // No useful sparse entries: exact no-index fallback.
  return ` Literal navigation index: ${JSON.stringify(chosen)}. Each query is actual literal text; matches counts the complete output for that literal only. readOffset starts 180 characters before its LAST occurrence; use spill_read(offset=readOffset, limit=600), or spill_search(query=query, order="last") for latest and order="first" for earliest. Other words may exist; entries are navigation, not semantic completeness claims.`
}

export const indexV3Limits = Object.freeze({ maxMatches: MAX_USEFUL_MATCHES, maxEntries: MAX_ENTRIES, maxChars: MAX_INDEX_CHARS })
