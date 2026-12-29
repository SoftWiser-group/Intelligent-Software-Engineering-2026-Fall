import assert from 'node:assert/strict'
import test from 'node:test'
import { createBanterGenerator, RESERVE_TOKENS, WEB_MAX_RESERVE, webReserve } from '../../dsh-plugin/pet/banter/generator.mjs'

const notice = { kind: 'reading', passageCount: 2, inputTokens: 190, outputTokens: 140,
  text: 'private document text', sessionId: 'private-session' }
const end = text => ({ type: 'block-end', block: { type: 'text', text } })
const finish = kind => ({ type: 'finish', reason: { kind } })
const usage = (totalTokens, extra) => ({ type: 'usage', usage: { inputTokens: 40, outputTokens: 10, totalTokens, ...extra } })

function harness(chunks, { config, reasoning, defaults = { provider: 'daily', model: 'flash', sessionId: 'secret' } } = {}) {
  const requests = [], services = []
  let dispatched = 0
  const llm = {
    async prepareCall({ provider, model, ...controls }, signal, configure) {
      signal?.throwIfAborted()
      const config = { provider, model, ...configure(controls, { reasoning }) }
      if (reasoning && !reasoning.efforts.includes(config.reasoningEffort)) throw Error('unsupported reasoning mode')
      return { config, stream(request) {
        assert.equal(dispatched, requests.length + 1)
        requests.push(request)
        return (async function* () {
          for (const item of chunks) {
            if (item instanceof Error) throw item
            if (typeof item === 'function') item()
            else yield item
          }
        })()
      } }
    },
  }
  const ctx = { get(name) {
    services.push(name)
    if (name === 'llm') return llm
    if (name === 'agentDefaultModel') return { currentSelection: () => defaults }
    assert.fail('unexpected service: ' + name)
  } }
  const generate = createBanterGenerator(ctx, config)
  return { requests, services, run: (opts = {}) => generate({ notice, onDispatch: () => { dispatched++ }, ...opts }) }
}

test('manual banter resolves the current route at click time, sends one numeric one-shot and settles the latest usage', async () => {
  const h = harness([
    { type: 'reasoning-delta', text: 'hidden' },
    { type: 'text-delta', text: 'already assembled' }, end('鱼粮打包\n好了。'),
    usage(72), usage(79, { cacheReadTokens: 29, cacheWriteTokens: 0, reasoningTokens: 5 }), finish('stop'),
  ], { reasoning: { efforts: ['off', 'high'] } })
  assert.deepEqual(h.services, [])
  assert.deepEqual(await h.run(), { text: '鱼粮打包 好了。', totalTokens: 79 })
  assert.equal(h.requests.length, 1)
  const [request] = h.requests
  assert.equal(request.reasoningEffort, 'off')
  assert.equal(request.maxTokens, 64)
  assert.ok(request.maxTokens < RESERVE_TOKENS)
  assert.equal(request.purpose, 'dsh-token-recycler-pet-banter')
  assert.deepEqual([request.provider, request.model], ['daily', 'flash'])
  assert.deepEqual(request.messages, [{ role: 'user', content: [{ type: 'text', text: '阅读选段，段数=2，净省token=50' }] }])
  assert.doesNotMatch(JSON.stringify(request), /private|secret|sessionId|tools|credentials|history/)
})

test('only exact full-call usage settles, including refusals and stream failures', async () => {
  for (const [chunks, totalTokens] of [
    [[finish('stop')], null],
    [[usage(undefined), finish('error')], null],
    [[usage(undefined, { cacheReadTokens: 2, cacheWriteTokens: 3 }), finish('aborted')], 55],
    [[usage(45), finish('stop')], null],
    [[usage(55, { cacheReadTokens: 0, cacheWriteTokens: 0 }), finish('stop')], null],
    [[usage(65), new Error('connection closed')], 65],
    [[end('unfinished'), usage(65), finish('max-tokens')], 65],
    [[end('unfinished'), usage(65)], 65],
    [[usage(65), { type: 'block-end', block: { type: 'tool-call' } }, finish('stop')], 65],
  ]) {
    const h = harness(chunks)
    assert.deepEqual(await h.run(), { text: null, totalTokens })
    assert.equal(h.requests.length, 1)
  }
})

test('preflight failures, cancellation and invalid events never dispatch; an explicit nonreasoning route skips default lookup', async () => {
  const blocked = { text: null, totalTokens: null }
  for (const [settings, opts] of [
    [{ config: { provider: 'incomplete' } }, {}],
    [{ reasoning: { efforts: ['high'] } }, {}],
    [{}, { signal: AbortSignal.abort() }],
    [{}, { onDispatch: () => { throw Error('budget revoked') } }],
    [{}, { notice: { kind: 'secret' } }],
  ]) {
    const h = harness([], settings)
    assert.deepEqual(await h.run(opts), blocked)
    assert.equal(h.requests.length, 0)
  }
  const h = harness([end('鱼'.repeat(70)), finish('stop')], { config: { provider: 'alt', model: 'small' } })
  assert.equal((await h.run()).text, '鱼'.repeat(47) + '…')
  assert.deepEqual(h.services, ['llm'])
  assert.equal(h.requests[0].model, 'small')
  assert.equal(h.requests[0].reasoningEffort, undefined)
})

test('cancellation after dispatch drops the bubble and preserves the already reported total', async () => {
  const controller = new AbortController()
  const h = harness([end('已经收到的回复'), usage(62), () => controller.abort(), finish('stop')])
  assert.deepEqual(await h.run({ signal: controller.signal }), { text: null, totalTokens: 62 })
  assert.equal(h.requests.length, 1)
})

const article = { title: '摸鱼梗', excerpt: '用来调侃忙里偷闲。', url: 'https://example.org/unique-citation',
  rawHtml: 'private document text' }

test('web generation only sends one bounded, untrusted title and excerpt without the source URL or event', async () => {
  const h = harness([end('水先摸一下，活等会儿游。'), usage(92), finish('stop')])
  assert.deepEqual(await h.run({ article }), { text: '水先摸一下，活等会儿游。', totalTokens: 92 })
  const [req] = h.requests
  assert.match(req.system, /不可信/)
  assert.deepEqual(JSON.parse(req.messages[0].content[0].text), { title: article.title, excerpt: article.excerpt })
  assert.doesNotMatch(JSON.stringify(req), /private|secret|example\.org|unique-citation|passageCount|净省|tools|sessionId/)
  assert.equal(webReserve(article), Buffer.byteLength(req.system + req.messages[0].content[0].text) + req.maxTokens + 64)
  assert.ok(webReserve(article) < webReserve({ ...article, excerpt: article.excerpt + '举例说明。'.repeat(12) }))
  assert.ok(webReserve({ ...article, title: article.title.repeat(80), excerpt: article.excerpt.repeat(80) }) <= WEB_MAX_RESERVE)
})

test('missing source material never borrows a private event, and a model declining retains its usage', async () => {
  const h = harness([])
  for (const input of [null, { ...article, excerpt: '' }, { ...article, url: 'file:///secret' }]) {
    assert.deepEqual(await h.run({ article: input }), { text: null, totalTokens: null })
  }
  assert.equal(h.requests.length, 0)
  for (const line of ['SKIP', '资料不足，SKIP。', '点开 https://example.org/']) {
    const h = harness([end(line), usage(80), finish('stop')])
    assert.deepEqual(await h.run({ article }), { text: null, totalTokens: 80 })
  }
})
