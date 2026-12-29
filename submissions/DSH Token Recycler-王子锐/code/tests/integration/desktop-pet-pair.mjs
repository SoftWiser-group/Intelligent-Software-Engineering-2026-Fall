// DSH scenario loaded by dsh-evidence.mjs --pet. The provider runs one real
// reading, a native read over the same evidence, and one compressible tool.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { setTimeout as wait } from 'node:timers/promises'
import { answer, result, toolCall } from './dsh-evidence.mjs'

export const name = 'dtr-desktop-pet-pair'
export const inject = ['agentLoop', 'llm', 'tools', 'web']

export async function apply(ctx) {
  const requests = []
  const { pet: enabled, interaction } = JSON.parse(process.env.DTR_EVIDENCE_CONFIG)
  const capture = process.env.DTR_PET_CAPTURE
  const aiLine = '鱼粮打包好了。'
  const aux = []
  const searchCalls = []
  const sources = [
    { title: '网络梗：摸鱼', snippet: '网络流行语「摸鱼」指在忙碌中抽空休息，常用于轻松自嘲。', url: 'https://example.org/moyu' },
    { title: '网络梗：搭子', snippet: '网络流行语「搭子」指为了特定兴趣或活动而结伴的人。', url: 'https://example.org/dazi' },
  ]
  const usage = { inputTokens: 50, cacheReadTokens: 17, cacheWriteTokens: 0,
    outputTokens: 12, totalTokens: 79 }
  const privateData = /proof_04|E_INVENTORY|fixture-private-session|fixture_jobs|guide\.txt|fixture-credential-never-send/
  function isReply(event) {
    const notice = event.notice
    if (notice?.kind !== 'banter' || !notice.line?.trim()) return false
    return ['ai', 'web'].includes(interaction) ? notice.line === aiLine : notice.line !== aiLine
  }
  function checkPublic(value) {
    const serialized = JSON.stringify(value)
    assert.doesNotMatch(serialized, privateData)
    assert.ok(!serialized.includes(process.env.DTR_TEST_ROOT), 'temporary project path leaked')
  }
  function checkFunded() {
    const events = JSON.parse(readFileSync(capture, 'utf8'))
    assert.ok(events.some(e => e.type === 'zero-budget-reply'), 'external call before local fallback')
    assert.ok(events.some(e => e.wallet?.percent === 100), 'external call before budget increase')
  }
  ctx.web.registerSearchProvider({
    id: 'dtr-offline-search',
    available: () => true,
    async search(request, signal) {
      checkFunded()
      checkPublic(request)
      assert.deepEqual(Object.keys(request).sort(), ['llmProvider', 'maxResults', 'query'])
      assert.equal(request.llmProvider, 'dtr-offline')
      assert.equal(request.query, '中文互联网 轻松 网络梗 含义 用法 摸鱼')
      assert.equal(request.maxResults, 3)
      assert.ok(signal && !signal.aborted)
      searchCalls.push(request)
      return { content: 'unattributed-provider-draft', sources, truncated: false }
    },
  })

  const { LlmAdapter, createUserMessage } = await import(process.env.DTR_LLM_URL)
  const actions = [
    toolCall('packet', 'compress_reading', { document_id: 'guide', question: 'Where is proof_04?' }),
    toolCall('revisit', 'read', { file_path: process.env.DTR_FILE, offset: 1, limit: 10 }),
    toolCall('inventory', 'fixture_jobs', {}),
    answer('done'),
  ]
  class Provider extends LlmAdapter {
    async resolveModel(provider, model) { return { provider, id: model, name: model, contextWindow: 131072 } }
    async *stream(request) {
      if (request.purpose === 'dsh-token-recycler-pet-banter') {
        if (interaction === 'web') checkFunded()
        aux.push(request)
        // Leave the call in flight while the helper's second click arrives.
        await wait(40)
        const parts = answer(aiLine)
        yield* parts.slice(0, -1)
        yield { type: 'usage', usage }
        yield parts.at(-1)
        return
      }
      assert.ok(actions.length, 'unexpected extra model call')
      requests.push(request)
      // Exercise the menu while the primary conversation is still running.
      // Later primary requests must also be identical after the interaction.
      if (enabled && requests.length === 2) {
        const deadline = Date.now() + 8000
        while (!existsSync(capture) || !JSON.parse(readFileSync(capture, 'utf8')).some(e => e.type === 'interaction-complete')) {
          assert.ok(Date.now() < deadline, 'missing ' + interaction + ' reply at the desktop helper')
          await wait(25)
        }
      }
      yield* actions.shift()
    }
  }
  ctx.llm.registerAdapter(['dtr-offline'], new Provider())
  const jobs = JSON.stringify(Array.from({ length: 160 }, (_, i) => ({
    id: i, status: i === 8 ? 'failed' : 'ok', code: i === 8 ? 'E_INVENTORY' : 'OK',
  })))
  ctx.tools.register({
    name: 'fixture_jobs', description: 'Inventory from the synthetic fixture.',
    parameters: { type: 'object', properties: {} },
    output: { schema: { type: 'string' }, render: (_args, value) => [{ type: 'text', text: value }] },
    execute: async () => jobs,
  })
  void ctx.loader.await().then(async () => {
    const sessionId = 'fixture-private-session'
    const agent = await ctx.agentLoop.create(sessionId, { provider: 'dtr-offline', model: 'offline' },
      { cwd: process.env.DTR_TEST_ROOT })
    agent.followup(createUserMessage({ content: [{ type: 'text', text: 'Find proof_04 and the failed inventory entry.' }], source: { kind: 'user' } }))
    await agent.whenIdle()
    assert.equal(requests.length, 4)
    const last = requests.at(-1)
    const packet = result(last, 'packet')
    assert.match(packet, /proof_04/)
    assert.match(result(last, 'revisit'), /\[DTR seen /)
    assert.match(result(last, 'inventory'), /E_INVENTORY/)
    assert.notEqual(result(last, 'inventory'), jobs)
    let stats = null, wallet = null
    if (enabled) {
      const deadline = Date.now() + 8000
      do {
        if (existsSync(capture)) {
          const events = JSON.parse(readFileSync(capture, 'utf8'))
          assert.equal(events[0].inheritedCredential, false)
          const snapshots = events.filter(event => event.type === 'snapshot')
          for (const event of snapshots) {
            checkPublic(event)
            assert.doesNotMatch(JSON.stringify(event), /toolCallId|document_id|sessionId|callId/)
          }
          stats = snapshots.at(-1)?.stats
          wallet = snapshots.at(-1)?.wallet
          if (stats?.counts.output === 1 && stats.counts.evidence === 1 && stats.counts.reading === 1) break
        }
        await wait(25)
      } while (Date.now() < deadline)
      assert.deepEqual(stats?.counts, { reading: 1, output: 1, evidence: 1, fallback: 0 })
      const source = readFileSync(process.env.DTR_FILE, 'utf8')
      const [before, after] = JSON.parse(execFileSync(process.env.DTR_TEST_PYTHON,
        ['-I', '-B', '-m', 'dsh_token_recycler', 'count-views'],
        { encoding: 'utf8', input: JSON.stringify([source, packet]) }))
      assert.ok(before > after && after > 0 && after <= 4096)
      assert.equal(stats.measuredReadings, 1)
      assert.equal(stats.readingInputTokens, before)
      assert.equal(stats.readingOutputTokens, after)
      const reading = JSON.parse(readFileSync(capture, 'utf8')).find(e => e.notice?.kind === 'reading')
      const bubble = reading.notice.text.replaceAll(',', '')
      assert.match(bubble, new RegExp(JSON.parse(packet).passages.length + '\\s*段'))
      assert.match(bubble, new RegExp('节省\\s*' + (before - after) + '\\s*token'))
      assert.equal(stats.foldedLines, 10)
      assert.ok(stats.toolInputTokens > stats.toolOutputTokens && stats.toolOutputTokens > 0 && stats.toolOutputTokens <= 1024)
      assert.equal(stats.last.kind, 'output')
      assert.ok(stats.last.text.includes(String(stats.toolOutputTokens)))
      const events = JSON.parse(readFileSync(capture, 'utf8'))
      assert.ok(events.filter(e => e.notice && e.notice.kind !== 'banter').every(e => !e.notice.line),
        'regular receipts must not trigger an unsolicited quip')
      assert.ok(events.some(isReply))
      const replying = events.find(isReply)
      assert.equal(replying.stats.last.kind, 'reading', 'banter must not replace the latest real receipt')
      const expectedNet = before - after + stats.toolInputTokens - stats.toolOutputTokens
      assert.equal(wallet.netSaved, expectedNet, 'folded lines cannot mint extra allowance')
      assert.equal(wallet.percent, interaction === 'web' ? 100 : 5)
      assert.equal(wallet.limit, Math.floor(expectedNet * wallet.percent / 100))
      assert.equal(wallet.mode, interaction)
      assert.equal(wallet.busy, false)
      assert.equal(wallet.reserved, 0)
      assert.equal(wallet.unsettled, 0)
      assert.equal(wallet.spent, aux.length * usage.totalTokens, 'charge actual model usage once per completed request')
      assert.equal(wallet.available, wallet.limit - wallet.spent)
      if (aux.length) {
        assert.ok(events.some(event => event.wallet?.busy && event.wallet.reserved > usage.totalTokens))
      }
      assert.equal(wallet.searches, searchCalls.length)
      assert.equal(wallet.cacheHits, interaction === 'web' ? 1 : 0)
      if (interaction === 'web') {
        assert.ok(wallet.webAvailable)
        const fallback = events.find(e => e.type === 'zero-budget-reply')
        assert.match(fallback.notice.text, /本地.*鱼粮不足/)
        const zero = fallback.wallet
        assert.deepEqual([zero.limit, zero.spent, zero.searches, zero.lastSource], [0, 0, 0, null])
        const replies = events.filter(isReply)
        assert.equal(replies.length, sources.length, 'two deliberate clicks each produce one AI reply')
        const cited = replies.map(event => event.wallet.lastSource)
        assert.deepEqual(cited.map(s => s.url).sort(), sources.map(s => s.url).sort(), 'use distinct results from one search')
        for (const [i, citation] of cited.entries()) {
          const { title, snippet } = sources.find(s => s.url === citation.url)
          assert.equal(citation.title, title)
          const material = JSON.parse(aux[i].messages[0].content[0].text)
          assert.deepEqual(material, { title, excerpt: snippet }, 'only the attributed public text may reach the model')
        }
      } else assert.equal(wallet.lastSource, null)
    } else assert.ok(!existsSync(capture), 'disabled pet must never launch a helper')
    assert.equal(searchCalls.length, interaction === 'web' ? 1 : 0)
    assert.equal(aux.length, ({ ai: 1, web: 2 })[interaction] ?? 0)
    for (const request of aux) {
      assert.equal(request.model, 'fixture-banter')
      assert.equal(request.provider, 'dtr-offline')
      assert.equal(request.sessionId, undefined)
      assert.equal(request.tools?.length ?? 0, 0)
      assert.equal(request.toolHistory, undefined)
      assert.equal(request.maxTokens, 64)
      checkPublic([request.system, request.messages])
      assert.equal(request.messages.length, 1)
      const [message] = request.messages
      assert.equal(message.role, 'user')
      assert.equal(message.content.length, 1)
      assert.equal(message.content[0].type, 'text')
      const saved = String(stats.readingInputTokens - stats.readingOutputTokens)
      assert.equal(message.content[0].text.includes(saved), interaction === 'ai',
        'only the receipt mode may send the numeric receipt to the model')
    }
    const requestHashes = requests.map(({ messages, tools, provider, model, purpose, system, maxTokens,
      reasoningEffort, temperature }) => createHash('sha256').update(JSON.stringify({
      messages: messages.map(({ role, content, toolCallId }) => ({ role, content, toolCallId })),
      tools, provider, model, purpose, system, maxTokens, reasoningEffort, temperature,
    })).digest('hex'))
    writeFileSync(process.env.DTR_DONE, JSON.stringify({ stats, wallet, searches: searchCalls.length, auxCalls: aux.length, requestHashes }))
  }).catch(error => { console.error(error); process.exitCode = 1 })
}
