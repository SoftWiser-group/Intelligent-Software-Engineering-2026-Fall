import { appendFileSync } from 'node:fs'
import { createHash } from 'node:crypto'

// Passive observer shared by every arm. Never rewrites a request or tool result.
export default function audit(ctx) {
  const target = process.env.COURSE_AUDIT_FILE
  if (!target) throw new Error('COURSE_AUDIT_FILE is required by the experiment audit plugin')
  const write = row => appendFileSync(target, `${JSON.stringify({ ...row, time: Date.now() })}\n`, 'utf8')
  const hash = value => createHash('sha256').update(JSON.stringify(value)).digest('hex')
  const seen = new Set()
  ctx.on('tools/result', (exec, result) => {
    const streams = ['stdout', 'stderr'].flatMap(name => {
      const stream = result.value?.[name]
      return stream?.spillPath ? [stream.spillPath] : []
    })
    write({ type: 'tool_result', sessionId: exec.agent?.session?.header?.id,
      callId: exec.callId, tool: exec.name, input: exec.arguments,
      isError: result.isError, content: result.content, sourcePaths: streams })
  })
  ctx.on('llm/stream', async function* (options, next) {
    const config = Object.fromEntries(['provider', 'model', 'reasoningEffort', 'temperature', 'maxTokens', 'stop'].map(k => [k, options[k] ?? null]))
    const messages = options.messages.map(message => {
      const digest = hash(message)
      if (seen.has(digest)) return { sha256: digest }
      seen.add(digest)
      return { sha256: digest, message }
    })
    write({ type: 'model_request', sessionId: options.sessionId, purpose: options.purpose ?? null, config,
      toolsHash: hash(options.tools ?? []), tools: options.tools, messages })
    yield* next()
  })
}
