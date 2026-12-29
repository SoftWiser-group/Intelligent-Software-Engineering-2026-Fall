export const FORCE_SCHEMA = {
  name: 'force_evidence_read',
  description: 'To see an exact range verbatim, arm it here, then call read with the returned arguments.',
  parameters: {
    type: 'object', additionalProperties: false, required: ['file_path', 'start', 'end'],
    properties: { file_path: { type: 'string' }, start: { type: 'integer', minimum: 1 },
      end: { type: 'integer', minimum: 1 } },
  },
}

export function formatForceReceipt({ file_path, start, end }) {
  if (typeof file_path !== 'string' || !file_path.trim() || !Number.isSafeInteger(start) ||
      !Number.isSafeInteger(end) || start < 1 || end < start || !Number.isSafeInteger(end - start + 1)) {
    throw new Error('Supply a file path and a one-based inclusive interval.')
  }
  return JSON.stringify({ tool: 'read', arguments: { file_path, offset: start, limit: end - start + 1 }, force: 'once' })
}

export function forceTicket(args, id, view) {
  if (view !== formatForceReceipt(args)) return
  return { id, path: args.file_path, start: args.start, end: args.end, receipt: view }
}

export function registerForceRead(ctx, sessions) {
  const claims = new WeakSet()
  // Arming confers no file access. Only a successful native read can supply the text.
  ctx.tools.register({ ...FORCE_SCHEMA, output: {
    schema: { type: 'string' }, render: (_args, value) => [{ type: 'text', text: value }],
  }, async execute(args, exec) {
    if (!exec.agent?.session || exec.parent !== undefined) throw new Error('Use as a top-level session tool.')
    return formatForceReceipt(args)
  } })
  function isForced(exec) {
    if (exec.name !== 'read' || !exec.agent?.session || exec.parent !== undefined) return false
    if (claims.has(exec.token)) return true
    const session = exec.agent.session
    const s = sessions.get(session.id)
    const t = s?.ticket
    if (!t || exec.arguments?.file_path !== t.path || (exec.arguments.offset ?? 1) !== t.start ||
        exec.arguments.limit !== t.end - t.start + 1) return false
    const visible = session.deriveMessages().some(m => m.role === 'tool' && !m.isError &&
      m.toolCallId === t.id && m.content?.length === 1 &&
      m.content[0].type === 'text' && m.content[0].text === t.receipt)
    if (!visible) return false
    claims.add(exec.token)
    s.ticket = undefined
    return true
  }
  return isForced
}
