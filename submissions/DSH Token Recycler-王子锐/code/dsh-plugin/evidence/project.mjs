// Build from the current request in chronological order. Markers never become anchors.
const sources = new Set(['grep', 'read', 'compress_reading'])

function rowKey(row) {
  return JSON.stringify([row.file, row.version, row.line])
}

function marker(group) {
  const file = group.file.split(/[\\/]/u).at(-1)
  return '[DTR seen ' + JSON.stringify(file) + ' L' + group.start + '-' + group.end +
    ' @' + JSON.stringify(group.source) + ']'
}

function render(lines, groups) {
  const out = []
  let from = 0
  for (const group of groups) {
    for (; from < group.first; from++) out.push(lines[from])
    out.push(group.marker)
    from = group.last + 1
  }
  for (; from < lines.length; from++) out.push(lines[from])
  return out.join('\n')
}

async function measure(count, strings) {
  const sizes = count.many ? await count.many(strings) : await Promise.all(strings.map(s => count(s)))
  if (sizes.length !== strings.length || sizes.some(s => !Number.isSafeInteger(s) || s < 0)) {
    throw new Error('Invalid token counts')
  }
  return sizes
}

async function planRead(message, rows, shown, count, forced, mode) {
  const text = message.content[0].text
  const lines = text.split('\n')
  const ranges = []
  for (const row of rows) {
    if (forced) break
    const existing = shown.get(rowKey(row))
    if (!existing || existing.text !== row.text || lines[row.index] !== row.line + ': ' + row.text) continue
    const previous = ranges.at(-1)
    if (previous?.last === row.index - 1 && previous.end === row.line - 1 &&
        previous.source === existing.callId && previous.file === row.file && previous.version === row.version) {
      previous.last = row.index
      previous.end = row.line
    } else {
      ranges.push({ first: row.index, last: row.index, start: row.line, end: row.line,
        file: row.file, version: row.version, source: existing.callId })
    }
  }

  const receipt = { callId: message.toolCallId, tool: 'read', reason: forced ? 'forced' : 'no_overlap',
    ranges: [], inputTokens: null, outputTokens: null, netSaved: 0, markerTokens: 0 }
  const omitted = new Set()
  if (!ranges.length) {
    const [originalSize] = await measure(count, [text])
    receipt.inputTokens = originalSize
    receipt.outputTokens = receipt.inputTokens
    return { text, receipt, omitted }
  }
  for (const group of ranges) group.marker = marker(group)
  const sizes = await measure(count, [text, ...ranges.flatMap(g => [lines.slice(g.first, g.last + 1).join('\n'), g.marker])])
  receipt.inputTokens = receipt.outputTokens = sizes[0]
  receipt.reason = 'no_net_saving'
  const useful = ranges.filter((g, i) => {
    g.tokens = sizes[2 * i + 2]
    return sizes[2 * i + 1] > g.tokens
  })
  if (useful.length) {
    const candidate = render(lines, useful)
    const [actual] = await measure(count, [candidate])
    if (actual < receipt.inputTokens) {
      receipt.reason = mode === 'shadow' ? 'shadow' : 'projected'
      receipt.outputTokens = actual
      receipt.netSaved = receipt.inputTokens - actual
      for (const g of useful) {
        receipt.ranges.push({ file: g.file, version: g.version, start: g.start, end: g.end, source: g.source })
        receipt.markerTokens += g.tokens
        for (let i = g.first; i <= g.last; i++) omitted.add(i)
      }
      return { text: candidate, receipt, omitted }
    }
  }
  return { text, receipt, omitted }
}

export async function projectEvidence(messages, lookup, { mode, scope = 'cross', count }) {
  if (mode === 'off') return { messages, decisions: [] }
  if (!['on', 'shadow'].includes(mode) || !['read', 'cross'].includes(scope)) throw new Error('Invalid evidence mode')
  const seen = new Map()
  let pending = []
  const decisions = []
  let output = messages
  const ids = new Set()
  const ambiguous = new Set()
  for (const m of messages) {
    if (m.role !== 'tool') continue
    if (ids.has(m.toolCallId)) ambiguous.add(m.toolCallId)
    ids.add(m.toolCallId)
  }
  for (let i = 0; i < messages.length; i++) {
    const m = messages[i]
    if (m.role === 'assistant') {
      for (const { row, callId } of pending) {
        const key = rowKey(row)
        if (!seen.has(key)) seen.set(key, { text: row.text, callId })
      }
      pending = []
      continue
    }
    if (m.role !== 'tool' || m.isError || typeof m.toolCallId !== 'string' || ambiguous.has(m.toolCallId) ||
        m.content?.length !== 1 || m.content[0].type !== 'text') continue
    const meta = lookup(m, i, messages)
    if (!meta || !sources.has(meta.tool) || (scope === 'read' && meta.tool !== 'read')) continue
    let omitted
    if (meta.tool === 'read') {
      const plan = await planRead(m, meta.rows, seen, count, meta.force, mode)
      decisions.push(plan.receipt)
      omitted = plan.omitted
      if (mode === 'on' && plan.text !== m.content[0].text) {
        if (output === messages) output = messages.slice()
        output[i] = { ...m, content: [{ ...m.content[0], text: plan.text }] }
      }
    }
    for (const row of meta.rows) {
      if (!omitted?.has(row.index)) pending.push({ row, callId: m.toolCallId })
    }
  }
  return { messages: output, decisions }
}
