import display from './token-display.cjs'

const count = value => Number.isSafeInteger(value) && value >= 0

function receipt(event) {
  if (event.kind === 'reading' && event.status === 'selected' && count(event.passageCount)) {
    const change = measuredReading(event) ? display.tokenChange(event.inputTokens, event.outputTokens) : '用量未知'
    return { kind: 'reading', text: '阅读压缩：选取了 ' + event.passageCount + ' 段原文，' + change }
  }
  if (event.kind === 'evidence' && event.status === 'folded' && count(event.foldedLines) && event.foldedLines > 0) {
    return { kind: 'evidence', text: '证据去重：复用了 ' + event.foldedLines + ' 行已读原文' }
  }
  if (event.kind !== 'output') return
  if (event.status === 'fallback') return { kind: 'fallback', text: '工具输出：已回传原文' }
  if (!['compressed', 'reference'].includes(event.status) || !count(event.inputTokens) ||
      !count(event.outputTokens) || event.inputTokens <= event.outputTokens) return
  const label = event.status === 'reference' ? '工具正文（原文引用）：' : '工具正文：'
  return { kind: 'output', text: label + event.inputTokens + ' → ' + event.outputTokens + ' token' }
}

function measuredReading(event) {
  return count(event.inputTokens) && count(event.outputTokens)
}

export function createReceipts() {
  const stats = { counts: { reading: 0, output: 0, evidence: 0, fallback: 0 },
    readingInputTokens: 0, readingOutputTokens: 0, measuredReadings: 0,
    toolInputTokens: 0, toolOutputTokens: 0, foldedLines: 0, last: null }
  // DSH's execution symbol is unique even when the provider reuses a call ID
  // in another turn. Weak keys avoid retaining completed calls. External test
  // publishers without an execution token can still deduplicate by session/call.
  const executions = { reading: new WeakSet(), output: new WeakSet(), evidence: new WeakSet() }
  const seen = new Set()

  function record(event) {
    if (typeof event?.sessionId !== 'string' || !event.sessionId ||
        typeof event.callId !== 'string' || !event.callId) return
    const notice = receipt(event)
    if (!notice) return
    if (typeof event.executionToken === 'symbol' && Symbol.keyFor(event.executionToken) === undefined) {
      const tokens = executions[event.kind]
      if (tokens.has(event.executionToken)) return
      tokens.add(event.executionToken)
    } else {
      const key = JSON.stringify([event.sessionId, event.callId, event.kind])
      if (seen.has(key)) return
      seen.add(key)
      if (seen.size > 4096) seen.delete(seen.values().next().value)
    }
    stats.counts[notice.kind]++
    if (notice.kind === 'reading' && measuredReading(event)) {
      stats.readingInputTokens += event.inputTokens
      stats.readingOutputTokens += event.outputTokens
      stats.measuredReadings++
    }
    if (notice.kind === 'output') {
      stats.toolInputTokens += event.inputTokens
      stats.toolOutputTokens += event.outputTokens
    }
    if (notice.kind === 'evidence') stats.foldedLines += event.foldedLines
    stats.last = notice
    return notice
  }

  return { stats, record }
}
