import { createHash } from 'node:crypto'
import { createEvidenceCounter } from '../bridge.mjs'
import { publishPetEvent } from '../pet/events.mjs'
import { evidenceConfig } from '../config.mjs'
import { FORCE_SCHEMA, forceTicket, registerForceRead } from './force-read.mjs'
import { projectEvidence } from './project.mjs'
import { registerRequestProjection } from './request.mjs'
import { createEvidenceSources } from './sources.mjs'

const fingerprint = text => createHash('sha256').update(text).digest('hex')
const oneText = m => m.content?.length === 1 && m.content[0].type === 'text' ? m.content[0].text : undefined
const readTools = new Set(['grep', 'compress_reading', 'read'])

function callsOf(message) {
  const calls = new Map()
  if (message?.role !== 'assistant' || typeof message.id !== 'string' || !message.id) return calls
  for (const b of message.content) if (b.type === 'tool-call' && typeof b.id === 'string') {
    calls.set(b.id, calls.has(b.id) ? null : b.name)
  }
  return calls
}

// Provider call IDs need only be unique in one assistant turn. Bind both
// message IDs, the declared tool and its settled text, including after eviction.
export function evidenceLookup(messages, entries) {
  const matches = new WeakMap()
  let assistant, calls
  for (const m of messages) {
    if (m.role !== 'tool') {
      assistant = m
      calls = callsOf(m)
      continue
    }
    const e = entries.get(m.toolCallId)
    if (!e?.messageId || m.id !== e.messageId || assistant?.id !== e.assistantId ||
        calls?.get(m.toolCallId) !== e.tool || m.isError) continue
    const view = oneText(m)
    if (typeof view === 'string' && fingerprint(view) === e.digest) matches.set(m, e)
  }
  return m => matches.get(m)
}

// An entry is only a candidate. Lookup below requires the exact visible call/result pair.
// Old or evicted entries can increase output, never authorize an omission.
export function registerEvidence(ctx, config, documents, python, publish) {
  const { mode, scope } = evidenceConfig(config)
  if (mode === 'off') {
    registerRequestProjection(ctx, (_id, messages) => messages, { enabled: false })
    return {}
  }
  const sources = createEvidenceSources(ctx, documents)
  const count = createEvidenceCounter(python)
  const sessions = new Map()
  function state(id) {
    const old = sessions.get(id)
    const s = old ?? { calls: new Map(), started: new Map(), bytes: 0, attempts: 0, ticket: undefined }
    sessions.delete(id)
    sessions.set(id, s)
    if (sessions.size > 32) sessions.delete(sessions.keys().next().value)
    return s
  }
  const warn = () => ctx.logger.warn('evidence: unverifiable tool output; keeping complete text')

  const isForced = registerForceRead(ctx, sessions)

  ctx.on('tools/result', (exec, result) => {
    if (exec.parent !== undefined || !exec.agent?.session || result.isError || exec.signal.aborted) return
    const view = oneText(result)
    if (typeof view !== 'string') return
    const id = exec.callId
    try {
      if (exec.name === FORCE_SCHEMA.name) {
        const ticket = forceTicket(exec.arguments, id, view)
        if (ticket) state(exec.agent.session.id).ticket = ticket
        return
      }
      if (!readTools.has(exec.name)) return
      const s = sessions.get(exec.agent.session.id)
      const start = s?.started.get(id)
      if (start?.name !== exec.name) return
      s.started.delete(id)
      const assistant = exec.agent.session.deriveMessages().findLast(m => m.role !== 'tool')
      if (callsOf(assistant).get(id) !== exec.name) return
      const force = isForced(exec)
      const rows = sources.capture(exec, result, view)
      // Bound both ledger cardinality and retained text; conservatively skip giant results.
      const bytes = rows.reduce((sum, r) => sum + Buffer.byteLength(r.text) + Buffer.byteLength(r.file) +
        Buffer.byteLength(r.version) + 64, 0)
      const old = s.calls.get(id)
      if (old) {
        s.bytes -= old.bytes
        s.calls.delete(id)
      }
      if (bytes > 2 * 1024 * 1024) return
      s.calls.set(id, { tool: exec.name, assistantId: assistant.id, callSeq: start.seq, rows,
        digest: fingerprint(view), bytes, force, executionToken: exec.token })
      s.bytes += bytes
      while (s.calls.size > 512 || s.bytes > 4 * 1024 * 1024) {
        const oldest = s.calls.keys().next().value
        s.bytes -= s.calls.get(oldest).bytes
        s.calls.delete(oldest)
      }
    } catch { warn() }
  })

  // Batch settlement creates the model message after tools/result; replacements
  // from compaction or our request projection must never establish this identity.
  ctx.on('session/event', (session, event) => {
    if (event.type === 'tool/call' && readTools.has(event.data.name)) {
      const started = state(session.id).started
      started.set(event.data.callId, { name: event.data.name, seq: event.seq })
      if (started.size > 512) started.delete(started.keys().next().value)
      return
    }
    if (event.type !== 'tool/result' || event.surfaceOp !== 'append' || event.sourceEventSeqs?.length !== 1) return
    const m = event.data.message
    if (m?.role !== 'tool' || m.isError || typeof m.id !== 'string' || !m.id) return
    const entry = sessions.get(session.id)?.calls.get(m.toolCallId)
    if (!entry || entry.messageId || event.sourceEventSeqs[0] !== entry.callSeq) return
    const view = oneText(m)
    if (typeof view !== 'string' || fingerprint(view) !== entry.digest) return
    entry.messageId = m.id
  })

  registerRequestProjection(ctx, async (id, messages, { signal, deliveries } = {}) => {
    const s = sessions.get(id)
    if (!s) return messages
    // Validate both the tool name used by the assistant and the exact settled result.
    const attempt = ++s.attempts
    const lookup = evidenceLookup(messages, s.calls)
    const requestCount = text => count(text, signal)
    requestCount.many = texts => count.many(texts, signal)
    const { messages: projected, decisions } = await projectEvidence(messages, lookup, { mode, scope, count: requestCount })
    for (const d of decisions) {
      const row = s.calls.get(d.callId)
      const reason = d.reason === 'no_overlap' && !row?.rows.length ? 'no_verified_rows' : d.reason
      ctx.logger.info('evidence: ' + JSON.stringify({ session: id, attempt, phase: 'planned', mode, scope, ...d, reason }))
      if (deliveries && row && !row.petReported && d.reason === 'projected') {
        const foldedLines = d.ranges.reduce((sum, range) => sum + range.end - range.start + 1, 0)
        const { callId, inputTokens, outputTokens } = d
        deliveries.set(callId, () => {
          // The same tool result can appear in several provider requests or retries.
          if (row.petReported) return
          row.petReported = true
          publishPetEvent(publish, id, callId, () => ({ kind: 'evidence', status: 'folded',
            foldedLines, inputTokens, outputTokens }), row.executionToken)
        })
      }
    }
    return projected
  }, { observe: Boolean(publish) && mode === 'on' })
  return { sources, isForced }
}
