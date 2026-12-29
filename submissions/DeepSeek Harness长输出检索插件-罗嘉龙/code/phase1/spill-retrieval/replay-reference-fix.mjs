// Replay recorded argument failures against retained session artifacts. No model
// requests, experiment-log writes, or answer/cost substitutions are performed.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { readSpillV2, searchSpillV2 } from './retrieval-v2.mjs'

const batch = process.argv[2]
if (!batch) throw new Error('Usage: node replay-reference-fix.mjs <original-private-batch>')
const root = resolve(batch)
const manifest = JSON.parse(await readFile(join(root, 'manifest.json'), 'utf8'))
const original = await import(pathToFileURL(join(root, 'sources/phase1/spill-retrieval/retrieval-v2.mjs')).href)
const current = { spill_read: readSpillV2, spill_search: searchSpillV2 }
const before = { spill_read: original.readSpillV2, spill_search: original.searchSpillV2 }
const cases = []
for (const trial of manifest.trials) {
  for (const arm of manifest.arms) {
    const directory = join(root, arm, trial.trial_id)
    const metadata = JSON.parse(await readFile(join(directory, 'run.json'), 'utf8'))
    const audit = (await readFile(join(directory, 'audit.ndjson'), 'utf8')).split(/\r?\n/).filter(Boolean).map(JSON.parse)
    for (const event of audit) {
      if (event.type !== 'tool_result' || !event.isError || !current[event.tool] ||
          !event.input?.reference?.startsWith('dsh-spill://')) continue
      const args = { ...event.input, workspace: metadata.workspace, sessionId: event.sessionId }
      await assert.rejects(before[event.tool](args), /invalid spill reference/)
      const result = await current[event.tool](args)
      const bare = await current[event.tool]({ ...args, reference: args.reference.slice('dsh-spill://'.length) })
      assert.equal(result, bare)
      cases.push({ trial: trial.trial_id, arm, tool: event.tool,
        before: 'invalid spill reference', after: 'same result as bare ID',
        result_sha256: createHash('sha256').update(result).digest('hex') })
    }
  }
}
assert(cases.length > 0, 'No recorded full-URI argument failures found')
console.log(JSON.stringify({ model_calls: 0, replayed: cases.length, cases }, null, 2))
