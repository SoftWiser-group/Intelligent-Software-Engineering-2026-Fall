// Keep output policy on the rendered result. DSH tools and PTC retain their canonical values.
import { publishPetEvent } from '../pet/events.mjs'

const QUERY_LIMIT = 2048

function questionFor(exec) {
  const messages = exec.agent?.session?.deriveMessages?.()
  const latest = messages?.findLast(message => message.role === 'user' && message.source?.kind === 'user')
  const parts = latest?.content ?? []
  let text = ''
  for (const part of parts) {
    if (part.type === 'text') {
      text += (text ? '\n' : '') + part.text.slice(0, QUERY_LIMIT - text.length)
      if (text.length >= QUERY_LIMIT) break
    }
  }
  if (!text.trim()) {
    const args = exec.arguments ?? {}
    text = [args.question, args.query, args.pattern, args.description]
      .find(value => typeof value === 'string' && value.trim()) ?? ''
  }
  // Keep argv bounded, including for long pasted prompts or a split UTF-16 surrogate.
  return text.slice(0, QUERY_LIMIT).replace(/[\u0000\uD800-\uDBFF]$/u, '').replaceAll('\u0000', ' ')
}

export function registerOutput(ctx, config, compress, isForced, publish) {
  const names = new Set(config.tools)
  names.delete('compress_reading')
  if (!names.size || config.enabled === false) return

  ctx.on('tools/post-execute', async (exec, result, next) => {
    const decision = await next()
    if (decision.kind !== 'accept' || Object.hasOwn(decision, 'value') || Object.hasOwn(decision, 'content')
        || result.isError || exec.parent !== undefined || exec.signal.aborted || !names.has(exec.name)) {
      return decision
    }
    if (isForced?.(exec)) return decision
    const [block] = result.content
    if (result.content.length !== 1 || block.type !== 'text' || !block.text) return decision

    const report = (status, receipt) => publishPetEvent(publish, exec.agent?.session?.id, exec.callId, () => ({
      kind: 'output', status, inputTokens: receipt?.input_tokens ?? null, outputTokens: receipt?.output_tokens ?? null,
    }), exec.token)

    try {
      const args = ['tool', '--request', '--budget', String(config.budget), '--overflow', config.overflow]
      const params = exec.arguments ?? {}
      const field = (value, limit) => typeof value === 'string' ? value.slice(0, limit) : ''
      const request = {
        text: block.text, tool: exec.name, command: field(params.command, 4096),
        pattern: field(params.pattern, 2048), path: field(params.path, 2048), question: questionFor(exec),
      }
      const { text, receipt } = await compress(args, request, exec.signal)
      if (exec.signal.aborted) return decision
      if (!receipt.changed) {
        if (receipt.over_budget) ctx.logger.info(`dsh-token-recycler: ${exec.name} ${receipt.category ?? 'unknown'} ${receipt.reason} ${receipt.output_tokens} tokens; source_id=${receipt.source_id}`)
        report(receipt.over_budget ? 'fallback' : 'unchanged', receipt)
        return decision
      }
      if (typeof text !== 'string' || !Number.isInteger(receipt.output_tokens)
          || receipt.output_tokens < 0 || receipt.output_tokens > config.budget
          || !Number.isInteger(receipt.input_tokens) || receipt.input_tokens <= receipt.output_tokens
          || typeof receipt.source_id !== 'string' || !/^[a-f0-9]{64}$/.test(receipt.source_id)) {
        throw new Error('Invalid compression receipt')
      }
      ctx.logger.info(`dsh-token-recycler: ${exec.name} ${receipt.category ?? 'unknown'} ${receipt.reason} ${receipt.input_tokens} -> ${receipt.output_tokens} tokens; source_id=${receipt.source_id}`)
      report(typeof receipt.reason === 'string' && receipt.reason.startsWith('reference_') ? 'reference' : 'compressed', receipt)
      return { ...decision, content: [{ ...block, text }] }
    } catch {
      if (!exec.signal.aborted) {
        ctx.logger.warn(`dsh-token-recycler: could not compress ${exec.name}; keeping its original output`)
        report('fallback')
      }
      return decision
    }
  }, { prepend: true })
}
