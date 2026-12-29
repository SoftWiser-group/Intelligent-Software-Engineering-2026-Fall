// The loop's llm/stream request is frozen. Use the public, replayable tool/result
// surface replacement API before assembly; never mutate or recursively resend a request.
const RACE = 'DTR_EVIDENCE_SURFACE_CHANGED'
// Both marker formats can occur in saved DSH sessions. New projections emit DTR.
const hasMarker = m => m?.role === 'tool' && m.content?.length === 1 &&
  m.content[0].type === 'text' && m.content[0].text.startsWith('<path>') &&
  /\n\[(?:DTR|RCC) seen /.test(m.content[0].text)
const sameView = (a, b) => a === b || (a?.id === b?.id && a?.role === b?.role &&
  a?.toolCallId === b?.toolCallId && a?.isError === b?.isError && JSON.stringify(a.content) === JSON.stringify(b.content))

// An ordinary read that literally contains the marker is never treated as our
// replacement. Reversible views cite the original read and the assistant call
// that produced it. DSH validates content-only replacements on append/replay.
function priorRead(session, event) {
  const op = event.surfaceOp
  if (op?.op !== 'replace' || op.startSeq !== op.endSeq || !hasMarker(event.data.message)) return
  const sources = event.sourceEventSeqs
  if (sources?.length !== 2 || sources[0] !== op.startSeq) return
  const parent = session.eventAt(op.startSeq)
  const call = session.eventAt(sources[1])?.data?.message
  const msg = event.data.message
  if (parent?.type === 'tool/result' && parent.data.message.id === msg.id &&
      call?.role === 'assistant' && call.content.some(b =>
        b.type === 'tool-call' && b.id === msg.toolCallId && b.name === 'read')) return parent
}

function snapshot(session) {
  const rows = []
  const calls = new Map()
  for (const seq of session.surface.nodes) {
    const e = session.eventAt(seq)
    const msg = session.deriveEventMessage(e)
    if (!msg) continue
    if (msg.role === 'assistant') {
      for (const b of msg.content) if (b.type === 'tool-call') calls.set(b.id, { seq, name: b.name })
    }
    const prior = e.type === 'tool/result' && sameView(msg, e.data.message) ? priorRead(session, e) : null
    rows.push({ e, msg, base: prior?.data?.message ?? msg, call: calls.get(msg.toolCallId) })
  }
  return rows
}

function replace(session, changes) {
  if (!changes.length) return
  return session.append(changes.map(({ row, content, fold }) => {
    const seq = row.e.seq
    return ['tool/result', { ...row.e.data, message: { ...row.msg, content } }, {
      surfaceOp: { op: 'replace', startSeq: seq, endSeq: seq },
      sourceEventSeqs: fold ? [seq, row.call.seq] : [seq],
    }]
  }))
}

function restore(session) {
  const changes = []
  for (const row of snapshot(session)) {
    if (row.msg !== row.base) changes.push({ row, content: row.base.content })
  }
  replace(session, changes)
}

function persistedView(session, message) {
  if (!supported(session)) return false
  for (let i = session.seq - 1; i >= 0; i--) {
    const e = session.eventAt(i)
    if (e?.type === 'tool/result' && e.data.message.id === message.id &&
        sameView(message, e.data.message) && priorRead(session, e)) return true
  }
  return false
}

const supported = s => Array.isArray(s?.surface?.nodes) && Number.isSafeInteger(s.surface.contentGeneration) &&
  typeof s.eventAt === 'function' && typeof s.deriveEventMessage === 'function' && typeof s.append === 'function'

export function registerRequestProjection(ctx, project, { enabled = true, observe = false } = {}) {
  const active = new Map()
  const previous = new WeakMap()
  const issued = new WeakMap()
  const bootstrapped = new WeakSet()
  const retry = new WeakSet()
  const unshortened = new WeakSet()

  function clean(session, force = false) {
    if (!supported(session)) return
    const current = active.get(session.id)
    if (force || current?.session === session || !bootstrapped.has(session)) restore(session)
    if (current?.session === session) {
      current.deliveries?.clear()
      active.delete(session.id)
    }
    bootstrapped.add(session)
  }

  ctx.on('agent/pre-step', ({ agent }, next) => {
    // Includes fork/resume after a process exit in the middle of a stream. In
    // off mode ongoing sessions only incur a membership check after first use.
    if (!bootstrapped.has(agent.session) || active.has(agent.session.id)) clean(agent.session)
    return next()
  }, { prepend: true })

  if (enabled) ctx.on('agent/request', async ({ agent, signal }, next) => {
    const config = await next()
    const session = agent.session
    if (!supported(session) || ctx.get?.('sessions')?.get(session.id) !== session) return config
    clean(session)
    if (unshortened.delete(session)) return config
    const generation = session.surface.contentGeneration
    const rows = snapshot(session)
    const original = rows.map(r => r.base)
    const deliveries = observe ? new Map() : undefined
    let proposed
    try { proposed = await project(session.id, original, { session, agent, signal, deliveries }) }
    catch (error) {
      if (signal.aborted) throw error
      ctx.logger?.warn('evidence: projection unavailable; keeping complete tool results')
      return config
    }
    if (signal.aborted || generation !== session.surface.contentGeneration ||
        !Array.isArray(proposed) || proposed.length !== rows.length) return config
    const changes = []
    for (const [i, row] of rows.entries()) {
      const m = proposed[i]
      if (sameView(m, row.msg)) continue
      if (row.e.type !== 'tool/result' || row.call?.name !== 'read' || row.msg.id !== m?.id ||
          !hasMarker(m) || row.msg.isError || !sameView(row.msg, row.e.data.message)) return config
      changes.push({ row, content: m.content, fold: true })
    }
    if (changes.length) {
      // Session.append validates the complete transaction atomically.
      let events
      try { events = replace(session, changes) } catch {
        ctx.logger?.warn('evidence: surface changed; keeping complete tool results')
        return config
      }
      const proof = proposed.filter(m => m.role === 'tool')
      const run = { session, proof, hidden: new Map(), deliveries }
      for (const e of events) {
        const msg = session.deriveEventMessage(e)
        run.hidden.set(msg.id, msg)
        issued.set(msg, new WeakRef(run))
      }
      active.set(session.id, run)
      previous.set(session, run)
    }
    return config
  }, { prepend: true })

  ctx.on('llm/stream', (options, next) => {
    const run = active.get(options.sessionId)
    if (!run && !options.messages?.some(hasMarker)) return next()
    const session = run?.session ?? ctx.get?.('sessions')?.get(options.sessionId)
    const recent = session && previous.get(session)
    const tools = options.messages.filter(m => m.role === 'tool')
    const validPrefix = new Map()
    const observed = !options.purpose && run?.deliveries?.size ? [] : undefined
    let stale = false
    for (const [index, m] of tools.entries()) {
      if (!hasMarker(m)) continue
      const issuedProof = issued.get(m)
      const owner = [run, recent].find(r => r?.hidden.has(m.id) && sameView(m, r.hidden.get(m.id))) ?? issuedProof?.deref()
      if (owner) {
        // Check each ordered prefix once, even when many reads have been folded.
        if (!validPrefix.has(owner)) {
          let length = 0
          while (length < tools.length && owner.proof[length] && sameView(tools[length], owner.proof[length])) length++
          validPrefix.set(owner, length)
        }
        stale = index >= validPrefix.get(owner)
        if (!stale && owner === run) {
          const notify = observed && owner.deliveries.get(m.toolCallId)
          if (notify) observed.push(notify)
        }
      } else {
        // An issued view whose proof was collected or lost on restart must be
        // resent in full. Unrelated tools can freely return lookalike strings.
        stale = Boolean(issuedProof) || persistedView(session, m)
      }
      if (stale) break
    }
    return (async function* () {
      if (stale) {
        // No adapter, model call or provider usage for a stale primary snapshot.
        // agent/request-error retries it once with the full canonical tool views.
        if (session) {
          clean(session, true)
          if (!options.purpose) retry.add(session)
        }
        yield { type: 'finish', reason: { kind: 'error', failure: {
          code: RACE, message: 'The evidence source left this request before dispatch.',
        } } }
        return
      }
      try {
        if (!observed?.length) {
          yield* next()
        } else {
          // A projection is only a proposal until the validated primary request
          // reaches its adapter. Startup failures and aborted streams do not count.
          for await (const chunk of next()) {
            if (observed.length && (chunk.type !== 'finish' || !['error', 'aborted'].includes(chunk.reason.kind))) {
              for (const notify of observed) notify()
              observed.length = 0
            }
            yield chunk
          }
        }
      } finally {
        if (run && !options.purpose && active.get(options.sessionId) === run) clean(run.session)
      }
    })()
  }, { prepend: true })

  ctx.on('agent/request-error', ({ agent, failure, signal }, next) => {
    if (failure.code !== RACE || signal.aborted || !retry.delete(agent.session)) return next()
    unshortened.add(agent.session)
    return { kind: 'retry' }
  }, { prepend: true })
}
