import { SpillStore, SpillLocator } from '@deepseek-ai/dsh-spill'
import { defineTool } from '@deepseek-ai/dsh-tools'
import { importSubprocessSpill, loadSpill, saveSpill, sessionId, sessionWorkspace } from './core.mjs'
import { indexV2, readSpillV2, searchSpillV2 } from './retrieval-v2.mjs'

export default class RetrievalV2 extends SpillStore {
  static inject = ['tools']
  constructor(ctx, config = {}) {
    super(ctx, config)
    this.indexed = config.indexed !== false
    const register = (name, description, parameters, execute) => ctx.tools.register(defineTool({
      name, description, parameters,
      output: { schema: { type: 'string' }, render: (_args, value) => [{ type: 'text', text: value }] },
      execute: (args, exec) => execute({ ...args, workspace: sessionWorkspace(exec.agent), sessionId: sessionId(exec.agent) }),
    }))
    register('spill_search', 'Search the COMPLETE saved output using literal text. Reports total matches and physical line numbers. Once evidence answers the question, stop retrieving and answer. Use order="last" for the latest occurrence.', {
      reference: { type: 'string', required: true, description: 'Saved output reference: either its 32-character ID or the full dsh-spill://<ID> URI. Both identify the same output in this session.' },
      query: { type: 'string', required: true, description: 'Literal case-insensitive text, 1-256 characters' },
      contextChars: { type: 'integer', description: 'Characters around each hit: default 180, maximum 500; larger values capped' },
      maxMatches: { type: 'integer', description: 'Default 8, maximum 12; larger values capped' },
      order: { type: 'string', enum: ['first', 'last'], description: 'Select earliest or latest matching occurrences; default first' },
    }, searchSpillV2)
    register('spill_read', 'Read a bounded character window of saved output; also reports physical line numbers. Use offsets returned by spill_search.', {
      reference: { type: 'string', required: true, description: 'Saved output reference: either its 32-character ID or the full dsh-spill://<ID> URI. Both identify the same output in this session.' },
      offset: { type: 'integer', description: 'Zero-based character offset, default 0' },
      limit: { type: 'integer', description: 'Default 2000, maximum 5000; larger values capped' },
    }, readSpillV2)
    ctx.on('tools/post-execute', async (exec, result, next) => {
      const decision = await next()
      if (decision.kind !== 'accept' || result.isError || exec.name !== 'pwsh' || !exec.agent || result.value?.kind !== 'foreground') return decision
      const streams = ['stdout', 'stderr'].flatMap(name => {
        const stream = result.value[name]
        return stream?.truncated && stream.spillPath ? [{ name, stream }] : []
      })
      if (!streams.length) return decision
      try {
        const content = (decision.content ?? result.content).map(b => ({ ...b }))
        for (const { name, stream } of streams) {
          const owner = { workspace: sessionWorkspace(exec.agent), sessionId: sessionId(exec.agent) }
          const saved = await importSubprocessSpill({ ...owner, sourcePath: stream.spillPath })
          for (const block of content) if (block.type === 'text') block.text = block.text.replaceAll(stream.spillPath, `dsh-spill://${saved.reference}`)
          content.push({ type: 'text', text: await this.hint(owner, saved.reference, name) })
        }
        return { ...decision, content }
      } catch (error) {
        ctx.logger.warn(`retrieval-v2 import failed: ${String(error)}`)
        return decision
      }
    }, { prepend: true })
  }
  async hint(owner, reference, name = 'output') {
    const index = this.indexed ? ` Index: ${indexV2(await loadSpill({ ...owner, reference }))}` : ''
    return `Saved full ${name}: dsh-spill://${reference}.${index} Both tools accept the ID or full URI as reference. Use spill_search(reference="${reference}", query="...") to search the complete output, or spill_read(reference="${reference}", offset=0, limit=600) with the desired character offset. Tools report physical line numbers. Complete search reports all-match counts; if the evidence answers the question, respond without unrelated follow-up searches.`
  }
  async saveText(input) {
    const agent = this.ctx.agents.get(input.owner.sessionId)
    if (!agent) throw new Error('spill owner is not a live session')
    const owner = { workspace: sessionWorkspace(agent), sessionId: sessionId(agent) }
    const saved = await saveSpill({ ...owner, content: input.content })
    return { locator: SpillLocator(`dsh-spill://${saved.reference}`), bytes: saved.bytes, retrievalHint: await this.hint(owner, saved.reference) }
  }
}
