// Bind returned source text to the execution world's version before interpreting the rendered view.
// No filesystem reads or shell commands are issued against paths found in display text.
import { posix, win32 } from 'node:path'

const MAX_TRACKED_FILES = 64
const MAX_DISPLAY_ROWS = 32768
const usable = value => typeof value === 'string' && !/[\n\r\0]/u.test(value)
const usableNumber = value => Number.isSafeInteger(value) && value > 0
const truncated = text => /\.\.\. \(line truncated to \d+ chars\)$| \(line truncated\)$/u.test(text)
const empty = () => []
// Cordis returns a fresh caller-bound proxy on each service lookup. Use its
// exported original symbol solely as an identity, never to perform provider I/O.
const identity = value => value[Symbol.for('cordis.original')] ?? value

function boundedSet(map, key, value) {
  map.delete(key)
  map.set(key, value)
  if (map.size > MAX_TRACKED_FILES) map.delete(map.keys().next().value)
}

/** Read tool envelope. Coordinates refer to rows of the rendered text, including its header. */
export function readFacts(file, version, value, view) {
  if (!usable(file) || !Array.isArray(value?.lines) || value.path !== file) return []
  const rows = view.split('\n')
  if (rows[0] !== '<path>' + file + '</path>' || rows[1] !== '<type>file</type>' ||
      rows[2] !== '<content>' || rows.at(-1) !== '</content>') return []
  const canonical = new Map(value.lines.filter(row => usableNumber(row?.number) && usable(row.text) &&
    !truncated(row.text)).map(row => [row.number, row.text]))
  const facts = []
  let previous = 0
  for (let index = 3; index < rows.length - 1; index++) {
    const m = /^([1-9]\d*): (.*)$/u.exec(rows[index])
    if (!m) continue
    const line = Number(m[1])
    if (line <= previous) return []
    previous = line
    if (canonical.get(line) === m[2]) facts.push({ file, version, line, text: m[2], index })
  }
  return facts
}

/** A compressed grep prints path:number:text, while DSH groups Line N records below the path. */
export function grepFacts(bound, matches, view) {
  const rows = view.split('\n')
  if (!Array.isArray(matches) || rows.length > MAX_DISPLAY_ROWS) return []
  const wanted = new Set(rows)
  const flat = new Map()
  const grouped = new Map()
  for (const m of matches) {
    const source = bound.get(m?.path)
    if (!source || !usableNumber(m.lineNumber) || !usable(m.line) || truncated(m.line) ||
        m.line === '(line is not valid UTF-8)') continue
    const fact = { ...source, line: m.lineNumber, text: m.line }
    const row = m.path + ':' + fact.line + ':' + fact.text
    if (wanted.has(row)) {
      // Colon-separated paths can render ambiguously. Decline ambiguous coordinates.
      const old = flat.get(row)
      flat.set(row, old === undefined || (old && old.file === fact.file && old.line === fact.line) ? fact : null)
    }
    const key = 'Line ' + fact.line + ': ' + fact.text
    if (wanted.has(key)) {
      if (!grouped.has(m.path)) grouped.set(m.path, new Map())
      grouped.get(m.path).set(key, fact)
    }
  }
  const envelope = /^Found \d+(?: of \d+)? match(?:es)?$/u.test(rows[0])
  const facts = []
  let section
  let expectPath = false
  for (const [index, row] of rows.entries()) {
    if (envelope) {
      if (!row) { section = undefined; expectPath = true; continue }
      if (expectPath) { section = grouped.get(row); expectPath = false; continue }
    }
    const fact = envelope ? section?.get(row) : flat.get(row)
    if (fact) facts.push({ ...fact, index })
  }
  return facts
}

/** Verify Python code-point offsets before admitting complete source lines. Handles CRLF/astral text. */
export function passageFacts(file, version, raw, view) {
  let packet
  try { packet = JSON.parse(view) } catch { return [] }
  if (!Array.isArray(packet?.passages) || !usable(file)) return []
  const ranges = []
  let point = 0
  let utf16 = 0
  function advance(to) {
    while (point < to && utf16 < raw.length) {
      utf16 += raw.codePointAt(utf16) > 0xffff ? 2 : 1
      point++
    }
    return point === to
  }
  for (const span of packet.passages) {
    if (!span || !Number.isSafeInteger(span.start) || !Number.isSafeInteger(span.end) ||
        span.start < point || span.end <= span.start || typeof span.text !== 'string' ||
        !advance(span.start)) return []
    const start = utf16
    if (!advance(span.end) || raw.slice(start, utf16) !== span.text) return []
    ranges.push({ start, end: utf16 })
  }
  let pos = 0
  let line = 1
  let rangeIndex = 0
  const facts = []
  while (pos < raw.length && rangeIndex < ranges.length) {
    const range = ranges[rangeIndex]
    if (pos >= range.end) { rangeIndex++; continue }
    const newline = raw.indexOf('\n', pos)
    const end = newline < 0 ? raw.length : newline
    const bodyEnd = end > pos && raw[end - 1] === '\r' ? end - 1 : end
    if (range.start <= pos && range.end >= bodyEnd && bodyEnd > pos) {
      const text = raw.slice(pos, bodyEnd)
      if (usable(text)) facts.push({ file, version, line, text })
    }
    pos = newline < 0 ? raw.length : newline + 1
    line++
  }
  return facts
}

/** "before" metadata is retained only until the provider's dispatch has finished. */
export function createEvidenceSources(ctx, readingDocuments = {}) {
  const pending = new WeakMap()
  const recent = new WeakMap()
  const worlds = new WeakMap()
  let nextWorld = 0

  async function before(exec) {
    if (exec.parent !== undefined || !['read', 'grep', 'compress_reading'].includes(exec.name) ||
        !exec.agent?.session || typeof exec.token !== 'symbol' || Symbol.keyFor(exec.token) !== undefined) return
    const fs = ctx.get ? ctx.get('fs') : ctx.fs
    if (!fs) return
    const provider = identity(fs)
    if (!worlds.has(provider)) worlds.set(provider, ++nextWorld)
    const session = exec.agent.session
    const sessionKey = identity(session)
    if (!recent.has(sessionKey)) recent.set(sessionKey, new Map())
    const known = recent.get(sessionKey)
    const opts = { signal: exec.signal }
    const workingDirectory = ctx.get ? ctx.get('workingDirectory') : ctx.workingDirectory
    if (workingDirectory) opts.cwd = await workingDirectory.ensure(exec.agent, exec.signal)
    else if (session.header?.cwd) opts.cwd = session.header.cwd
    const state = { fs, opts, known, files: new Map(), world: worlds.get(provider), extract: empty }
    const stamp = async target => {
      const info = await fs.stat(target, exec.signal)
      if (info?.type === 'file' && typeof info.version === 'string' && info.version) {
        const file = fs.processPath(target)
        if (usable(file)) state.files.set(target.targetKey, { target, file, stamp: info.version })
      }
      return info
    }
    if (exec.name === 'compress_reading') {
      const host = readingDocuments[exec.arguments?.document_id]
      if (typeof host !== 'string') return
      const path = fs.processPathFromHostPath?.(host)
      if (!path) return
      await stamp(await fs.resolve(path, opts))
    } else if (exec.name === 'read') {
      if (typeof exec.arguments?.file_path !== 'string') return
      await stamp(await fs.resolve(exec.arguments.file_path, opts))
    } else {
      const rootName = exec.arguments?.path || '.'
      const root = await fs.resolve(rootName, opts)
      state.searchRoot = root
      state.rootName = rootName
      if ((await stamp(root))?.type === 'directory') {
        // Search has no per-file version receipt. Bracket known files under its scope.
        const paths = new Set([...known.values()].reverse())
        for (const path of Object.values(readingDocuments)) {
          const mapped = fs.processPathFromHostPath?.(path)
          if (mapped) paths.add(mapped)
        }
        for (const path of [...paths].slice(0, MAX_TRACKED_FILES)) {
          try {
            const target = await fs.resolve(path, opts)
            if (fs.contains(root, target)) await stamp(target)
          } catch { /* Already moved or outside this provider. */ }
        }
      }
    }
    return state
  }

  ctx.on('fs/observed', (target, observation, exec) => {
    const state = exec?.token && pending.get(exec.token)
    if (state && exec.name === 'read' && observation.kind === 'present') {
      state.readObservation = { key: target.targetKey, version: observation.version }
    }
  })

  async function confirm(exec, state, result) {
    if (result.isError || exec.signal.aborted) return
    const current = ctx.get ? ctx.get('fs') : ctx.fs
    if (!current || identity(current) !== identity(state.fs)) return
    async function verified(original) {
      if (!original) return
      const info = await state.fs.stat(original.target, exec.signal)
      if (info?.type !== 'file' || info.version !== original.stamp) return
      boundedSet(state.known, original.file, original.file)
      return { file: original.file, version: state.world + ':' + original.stamp }
    }
    if (exec.name === 'grep') {
      const matches = result.value?.matches
      if (!Array.isArray(matches)) return
      const names = new Set(matches.filter(m => usable(m?.path)).map(m => m.path))
      const bound = new Map()
      // Native rg records use cwd-relative paths inside its workdir. Only compare against
      // the explicit, pre-stamped identities. Never resolve unknown output-controlled paths.
      for (const file of state.files.values()) {
        const labels = [file.file]
        const cwd = state.opts.cwd
        if (cwd) {
          const paths = posix.isAbsolute(cwd) ? posix : win32
          const relative = paths.relative(cwd, file.file)
          if (relative && relative !== '..' && !relative.startsWith('..' + paths.sep) && !paths.isAbsolute(relative)) {
            labels.push(relative, '.' + paths.sep + relative)
          }
        }
        const visible = labels.filter(label => names.has(label))
        if (!visible.length) continue
        const source = await verified(file)
        if (source) for (const label of visible) bound.set(label, source)
      }
      // Learn newly discovered native matches for the NEXT grep, never backdate their
      // post-search version. An alias can corroborate an already pre-stamped target.
      if (state.searchRoot && state.opts.cwd) {
        const fs = state.fs
        const cwd = state.opts.cwd
        const paths = posix.isAbsolute(cwd) ? posix : win32
        const declaredRoot = paths.resolve(cwd, state.rootName)
        let checked = 0
        for (const label of names) {
          if (bound.has(label)) continue
          const relative = paths.relative(declaredRoot, paths.resolve(cwd, label))
          if (relative === '..' || relative.startsWith('..' + paths.sep) || paths.isAbsolute(relative)) continue
          if (++checked > MAX_TRACKED_FILES) break
          try {
            const target = await fs.resolve(label, state.opts)
            if (!fs.contains(state.searchRoot, target) && state.searchRoot.targetKey !== target.targetKey) continue
            const file = fs.processPath(target)
            if (!usable(file)) continue
            boundedSet(state.known, file, file)
            const original = state.files.get(target.targetKey)
            if (original) {
              const source = await verified(original)
              if (source) bound.set(label, source)
            }
          } catch { /* Unknown identity: let the tool return its complete evidence. */ }
        }
      }
      state.extract = view => grepFacts(bound, matches, view)
      return
    }
    const file = state.files.values().next().value
    const source = await verified(file)
    if (!source) return
    if (exec.name === 'read') {
      if (state.readObservation?.key !== file.target.targetKey || state.readObservation.version !== file.stamp) return
      state.extract = view => readFacts(source.file, source.version, result.value, view)
    } else if (state.reading) {
      const { raw, packet } = state.reading
      const facts = passageFacts(source.file, source.version, raw, packet)
      state.extract = view => view === packet ? facts : []
    }
  }

  ctx.on('tools/execute', async (exec, next) => {
    let state
    try { state = await before(exec) } catch { /* Allow the original tool to proceed. */ }
    if (!state) return next()
    pending.set(exec.token, state)
    const result = await next()
    try { await confirm(exec, state, result) } catch { state.extract = empty }
    delete state.reading
    return result
  })

  return {
    recordReading(exec, raw, packet) {
      const state = pending.get(exec.token)
      if (state) state.reading = { raw, packet }
    },
    capture(exec, result, view) {
      const state = pending.get(exec.token)
      pending.delete(exec.token)
      if (!state || result.isError || typeof view !== 'string' || exec.signal.aborted) return []
      return state.extract(view)
    },
  }
}
