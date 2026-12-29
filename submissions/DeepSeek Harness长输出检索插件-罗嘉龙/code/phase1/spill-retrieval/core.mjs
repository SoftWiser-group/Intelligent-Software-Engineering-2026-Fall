import { createHash, randomBytes } from 'node:crypto'
import { lstat, mkdir, open, readFile, realpath } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { basename, isAbsolute, join, relative, resolve, sep } from 'node:path'

const MAX_SPILL_BYTES = 32 * 1024 * 1024
const MAX_QUERY_CHARS = 256
const REF_RE = /^[a-f0-9]{32}$/
const MARKERS = [
  ['error', /\b(?:error|exception|fatal)\b/gi],
  ['failure', /\b(?:fail(?:ed|ure)?|assert(?:ion)?)\b/gi],
  ['warning', /\bwarn(?:ing)?\b/gi],
  ['todo', /\b(?:todo|fixme)\b/gi],
  ['stage', /"stage"\s*:/gi],
]

function sessionDirName(sessionId) {
  return `session-${createHash('sha256').update(sessionId).digest('hex').slice(0, 16)}`
}

function assertContained(root, target) {
  const rel = relative(root, target)
  if (rel === '' || rel === '..' || rel.startsWith(`..${sep}`) || isAbsolute(rel)) {
    throw new Error('spill path escaped its workspace')
  }
}

async function ensurePrivateDir(path) {
  await mkdir(path, { recursive: true, mode: 0o700 })
  const info = await lstat(path)
  if (!info.isDirectory() || info.isSymbolicLink()) throw new Error('spill directory must be a real directory')
  if (await realpath(path) !== resolve(path)) throw new Error('spill directory resolved outside its expected path')
}

async function getSessionDir(workspace, sessionId, create) {
  if (typeof sessionId !== 'string' || sessionId.length === 0) throw new Error('missing session id')
  const realWorkspace = await realpath(workspace)
  const root = join(realWorkspace, '.dsh-spill')
  const sessionDir = join(root, sessionDirName(sessionId))
  assertContained(realWorkspace, root)
  assertContained(root, sessionDir)
  if (create) {
    await ensurePrivateDir(root)
    await ensurePrivateDir(sessionDir)
  } else {
    const rootInfo = await lstat(root)
    const sessionInfo = await lstat(sessionDir)
    if (!rootInfo.isDirectory() || rootInfo.isSymbolicLink() || !sessionInfo.isDirectory() || sessionInfo.isSymbolicLink()) {
      throw new Error('spill reference is unavailable in this session')
    }
    if (await realpath(root) !== root || await realpath(sessionDir) !== sessionDir) {
      throw new Error('spill path resolved outside its expected directory')
    }
  }
  return sessionDir
}

export function createIndexMap(text) {
  const totalChars = text.length
  const lineCount = text.split(/\r?\n/).length
  const buckets = new Map()
  for (const [label, pattern] of MARKERS) {
    pattern.lastIndex = 0
    let match
    const ranges = new Set()
    let count = 0
    while ((match = pattern.exec(text)) !== null) {
      count += 1
      ranges.add(Math.min(9, Math.floor(match.index / Math.max(1, totalChars) * 10)))
      if (match[0].length === 0) pattern.lastIndex += 1
    }
    if (count > 0) buckets.set(label, `${label} x${count} (~${[...ranges].sort((a, b) => a - b).map((n) => `${n * 10}-${n * 10 + 10}%`).join(', ')})`)
  }
  const layout = lineCount === 1 ? 'single-line output' : `${lineCount} lines`
  const markers = [...buckets.values()].slice(0, 5).join('; ')
  return `${layout}, ${totalChars} characters${markers ? `; marker map: ${markers}` : '; no common log markers indexed'}`
}

export async function saveSpill({ workspace, sessionId, content }) {
  if (typeof content !== 'string') throw new TypeError('spill content must be text')
  const bytes = Buffer.byteLength(content, 'utf8')
  if (bytes > MAX_SPILL_BYTES) throw new Error(`spill exceeds ${MAX_SPILL_BYTES} byte limit`)
  const dir = await getSessionDir(workspace, sessionId, true)
  const reference = randomBytes(16).toString('hex')
  const path = join(dir, `${reference}.txt`)
  assertContained(dir, path)
  const handle = await open(path, 'wx', 0o600)
  try {
    await handle.writeFile(content, 'utf8')
  } finally {
    await handle.close()
  }
  return { reference, bytes, indexMap: createIndexMap(content) }
}

export async function importSubprocessSpill({ workspace, sessionId, sourcePath, tempRoot = tmpdir() }) {
  const temp = await realpath(tempRoot)
  const resolvedSource = resolve(sourcePath)
  assertContained(temp, resolvedSource)
  const relativeSource = relative(temp, resolvedSource).split(sep)
  const filePattern = /^dsh-subprocess-\d+-\d+-[a-f0-9]{12}-(?:stdout|stderr)\.log$/i
  if (relativeSource.length !== 2 || !/^dsh-subprocess-[a-z0-9]{6}$/i.test(relativeSource[0]) || !filePattern.test(basename(resolvedSource))) {
    throw new Error('source is not a recognized DSH subprocess spill file')
  }
  const info = await lstat(resolvedSource)
  if (!info.isFile() || info.isSymbolicLink() || info.size > MAX_SPILL_BYTES) {
    throw new Error('subprocess spill is not a readable regular file within the size limit')
  }
  const actualSource = await realpath(resolvedSource)
  assertContained(temp, actualSource)
  if (actualSource !== resolvedSource) throw new Error('subprocess spill resolved through a redirected path')
  const content = await readFile(actualSource, 'utf8')
  return saveSpill({ workspace, sessionId, content })
}

export async function loadSpill({ workspace, sessionId, reference }) {
  if (typeof reference !== 'string' || !REF_RE.test(reference)) throw new Error('invalid spill reference')
  const dir = await getSessionDir(workspace, sessionId, false)
  const path = join(dir, `${reference}.txt`)
  assertContained(dir, path)
  const info = await lstat(path)
  if (!info.isFile() || info.isSymbolicLink() || info.size > MAX_SPILL_BYTES) throw new Error('spill reference is unavailable in this session')
  const actual = await realpath(path)
  if (actual !== path) throw new Error('spill file resolved outside its session directory')
  return readFile(path, 'utf8')
}

export async function readSpill({ workspace, sessionId, reference, offset = 0, limit = 2000 }) {
  if (!Number.isSafeInteger(offset) || offset < 0) throw new RangeError('offset must be a non-negative integer')
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > 5000) throw new RangeError('limit must be between 1 and 5000 characters')
  const text = await loadSpill({ workspace, sessionId, reference })
  const body = text.slice(offset, offset + limit)
  const nextOffset = offset + body.length
  return `${body}\n[characters ${offset}-${nextOffset} of ${text.length}]`
}

export async function searchSpill({ workspace, sessionId, reference, query, contextChars = 160, maxMatches = 8 }) {
  if (typeof query !== 'string' || query.length === 0 || query.length > MAX_QUERY_CHARS) {
    throw new RangeError(`query must contain 1-${MAX_QUERY_CHARS} characters`)
  }
  if (!Number.isSafeInteger(contextChars) || contextChars < 0 || contextChars > 500) throw new RangeError('contextChars must be between 0 and 500')
  if (!Number.isSafeInteger(maxMatches) || maxMatches < 1 || maxMatches > 12) throw new RangeError('maxMatches must be between 1 and 12')
  const text = await loadSpill({ workspace, sessionId, reference })
  const haystack = text.toLocaleLowerCase()
  const needle = query.toLocaleLowerCase()
  const snippets = []
  let from = 0
  let total = 0
  while (from < haystack.length) {
    const index = haystack.indexOf(needle, from)
    if (index < 0) break
    total += 1
    if (snippets.length < maxMatches) {
      const start = Math.max(0, index - contextChars)
      const end = Math.min(text.length, index + query.length + contextChars)
      snippets.push(`match at character ${index}${start > 0 ? ' [before omitted]' : ''}${end < text.length ? ' [after omitted]' : ''}:\n${text.slice(start, end)}`)
    }
    from = index + Math.max(1, needle.length)
  }
  if (total === 0) return 'No matches.'
  const suffix = total > snippets.length ? `\nShowing ${snippets.length} of ${total} matches; refine the query.` : `\n${total} match${total === 1 ? '' : 'es'}.`
  return `${snippets.join('\n\n')}${suffix}`
}

export function sessionWorkspace(agent) {
  const cwd = agent?.session?.header?.cwd
  if (typeof cwd !== 'string' || cwd.length === 0) throw new Error('tool call has no session workspace')
  return resolve(cwd)
}

export function sessionId(agent) {
  const id = agent?.session?.header?.id
  if (typeof id !== 'string' || id.length === 0) throw new Error('tool call has no session id')
  return id
}
