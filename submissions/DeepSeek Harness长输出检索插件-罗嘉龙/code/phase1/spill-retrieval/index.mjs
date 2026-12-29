import { SpillLocator, SpillStore } from '@deepseek-ai/dsh-spill'
import { defineTool } from '@deepseek-ai/dsh-tools'
import { importSubprocessSpill, readSpill, saveSpill, searchSpill, sessionId, sessionWorkspace } from './core.mjs'

function textTool(name, description, parameters, execute) {
  return defineTool({
    name,
    description,
    parameters,
    output: {
      schema: { type: 'string' },
      render: (_args, value) => [{ type: 'text', text: value }],
    },
    execute,
  })
}

export default class WorkspaceSpillStore extends SpillStore {
  static inject = ['tools']

  constructor(ctx) {
    super(ctx)
    ctx.tools.register(textTool(
      'spill_search',
      'Search a long tool result saved by this session. Use the reference from its spill notice; arbitrary paths are not accepted.',
      {
        reference: { type: 'string', required: true, description: 'Opaque reference from the spill notice' },
        query: { type: 'string', required: true, description: 'Literal case-insensitive text to find' },
        contextChars: { type: 'integer', description: 'Characters around each hit, 0-500; default 160' },
        maxMatches: { type: 'integer', description: 'Maximum hits to return, 1-12; default 8' },
      },
      (args, exec) => searchSpill({
        workspace: sessionWorkspace(exec.agent),
        sessionId: sessionId(exec.agent),
        ...args,
      }),
    ))
    ctx.tools.register(textTool(
      'spill_read',
      'Read a bounded character window from a long tool result saved by this session. Use the opaque reference from its spill notice; arbitrary paths are not accepted.',
      {
        reference: { type: 'string', required: true, description: 'Opaque reference from the spill notice' },
        offset: { type: 'integer', description: 'Zero-based character offset; default 0' },
        limit: { type: 'integer', description: 'Number of characters, 1-5000; default 2000' },
      },
      (args, exec) => readSpill({
        workspace: sessionWorkspace(exec.agent),
        sessionId: sessionId(exec.agent),
        ...args,
      }),
    ))
    ctx.on('tools/post-execute', async (exec, result, next) => {
      const decision = await next()
      const value = result.value
      if (decision.kind !== 'accept' || result.isError || exec.name !== 'pwsh' || !exec.agent || value?.kind !== 'foreground') return decision
      const spilledStreams = [
        ['stdout', value.stdout],
        ['stderr', value.stderr],
      ].filter(([, stream]) => stream?.truncated && stream.spillPath)
      if (spilledStreams.length === 0) return decision

      try {
        const content = (decision.content ?? result.content ?? []).map((block) => block.type === 'text'
          ? { ...block }
          : block)
        for (const [streamName, stream] of spilledStreams) {
          const saved = await importSubprocessSpill({
            workspace: sessionWorkspace(exec.agent),
            sessionId: sessionId(exec.agent),
            sourcePath: stream.spillPath,
          })
          const locator = `dsh-spill://${saved.reference}`
          const retrieval = `Output index (${streamName}): ${saved.indexMap}. Search with spill_search(reference="${saved.reference}", query="...") or read with spill_read(reference="${saved.reference}", offset=N, limit=N).`
          for (const block of content) {
            if (block.type === 'text') block.text = block.text.replaceAll(stream.spillPath, locator)
          }
          content.push({ type: 'text', text: `\n\n${retrieval}` })
        }
        return { ...decision, content }
      } catch (error) {
        ctx.logger.warn(`spill-retrieval: could not import subprocess spill: ${String(error)}`)
        return decision
      }
    }, { prepend: true })
  }

  async saveText(input) {
    const agent = this.ctx.agents.get(input.owner.sessionId)
    if (!agent || agent.session.header.id !== input.owner.sessionId) {
      throw new Error('spill owner is not a live session in this DSH context')
    }
    const saved = await saveSpill({
      workspace: sessionWorkspace(agent),
      sessionId: input.owner.sessionId,
      content: input.content,
    })
    const locator = `dsh-spill://${saved.reference}`
    return {
      locator: SpillLocator(locator),
      bytes: saved.bytes,
      retrievalHint: `Output index: ${saved.indexMap}. Search with spill_search(reference="${saved.reference}", query="...") or read a character window with spill_read(reference="${saved.reference}", offset=N, limit=N). Results are limited to this session's workspace.`,
    }
  }
}
