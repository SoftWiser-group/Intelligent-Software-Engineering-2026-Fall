import { loadSpill } from './core.mjs'

function referenceArgs(args) {
  const prefix = 'dsh-spill://'
  const reference = typeof args.reference === 'string' && args.reference.startsWith(prefix)
    ? args.reference.slice(prefix.length)
    : args.reference
  if (typeof reference !== 'string' || !/^[a-f0-9]{32}$/.test(reference)) {
    throw new Error('invalid spill reference: use the saved 32-character ID or dsh-spill://<ID> without a path, query, or fragment')
  }
  // Only normalize spelling. loadSpill still resolves in the caller's own
  // workspace/session and enforces all file and path checks.
  return { ...args, reference }
}

// Preserve offsets in the original string, including non-ASCII case mappings.
export function literalHits(text, query) {
  if (typeof query !== 'string' || !query.length || query.length > 256) throw new RangeError('query must contain 1-256 characters')
  const pattern = new RegExp(query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'giu')
  return [...text.matchAll(pattern)].map(m => ({ offset: m.index, length: m[0].length }))
}

export function lineNumber(text, offset) {
  return 1 + (text.slice(0, offset).match(/\n/g) ?? []).length
}

function bounded(value, fallback, low, high, name) {
  if (value === undefined) return { value: fallback, note: '' }
  if (!Number.isSafeInteger(value) || value < low) throw new RangeError(`${name} must be an integer >= ${low}`)
  return { value: Math.min(value, high), note: value > high ? `${name} capped at ${high}. ` : '' }
}

export function searchText(text, { query, contextChars, maxMatches, order = 'first' }) {
  const context = bounded(contextChars, 180, 0, 500, 'contextChars')
  const maximum = bounded(maxMatches, 8, 1, 12, 'maxMatches')
  if (!['first', 'last'].includes(order)) throw new RangeError('order must be first or last')
  const hits = literalHits(text, query)
  const selected = order === 'last' ? hits.slice(-maximum.value) : hits.slice(0, maximum.value)
  const snippets = selected.map(hit => {
    const start = Math.max(0, hit.offset - context.value)
    const end = Math.min(text.length, hit.offset + hit.length + context.value)
    return `match at line ${lineNumber(text, hit.offset)}, character ${hit.offset}; window ${start}-${end}:\n${text.slice(start, end)}`
  })
  return `${context.note}${maximum.note}Scanned the complete output (${text.length} characters, ${lineNumber(text, text.length)} lines). Literal query ${JSON.stringify(query)}: ${hits.length} total matches; showing ${selected.length} (${order}).\n${snippets.join('\n\n') || 'No matches.'}\n${hits.length > selected.length ? 'More matches exist; refine the query or use order="last".' : 'All matching occurrences are included. If these establish the requested answer, answer now; unrelated synonym searches add no evidence.'}`
}

export async function searchSpillV2(args) {
  return searchText(await loadSpill(referenceArgs(args)), args)
}

export async function readSpillV2(args) {
  const { offset = 0 } = args
  if (!Number.isSafeInteger(offset) || offset < 0) throw new RangeError('offset must be a non-negative integer')
  const limit = bounded(args.limit, 2000, 1, 5000, 'limit')
  const text = await loadSpill(referenceArgs(args))
  if (offset > text.length) throw new RangeError(`offset exceeds output length ${text.length}`)
  const end = Math.min(text.length, offset + limit.value)
  return `${limit.note}Characters ${offset}-${end} of ${text.length}; physical lines ${lineNumber(text, offset)}-${lineNumber(text, end)} (1-based).\n${text.slice(offset, end)}`
}

export function indexV2(text) {
  const groups = [
    ['error', /\b(?:error|exception|fatal)\b/gi],
    ['failure', /\b(?:fail(?:ed|ure)?|assert(?:ion)?)\b/gi],
    ['success', /\b(?:ok|success(?:ful|fully)?|passed|completed|finished)\b/gi],
    ['warning', /\bwarn(?:ing)?\b/gi],
    ['todo', /\b(?:todo|fixme)\b/gi],
    ['stage', /"stage"\s*:/gi],
  ]
  const summaries = groups.flatMap(([name, re]) => {
    const hits = [...text.matchAll(re)]
    if (!hits.length) return []
    const buckets = [...new Set(hits.map(m => Math.min(9, Math.floor(m.index / Math.max(1, text.length) * 10))))]
    return [`${name}: ${hits.length} occurrences near ${buckets.map(b => `${b * 10}-${b * 10 + 10}%`).join(', ')}`]
  })
  return `${lineNumber(text, text.length)} lines, ${text.length} characters. ${summaries.join('; ') || 'No common markers.'}`
}
