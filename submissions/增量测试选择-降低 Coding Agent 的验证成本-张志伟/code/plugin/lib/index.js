// dsh-verify-cost: a verification-cost tool for coding agents.
//
// The model asks for verification; the tool decides *which* tests the current
// diff actually needs (selected), whether any verification can pay off at all
// (budget), or runs everything (full). Every run is appended to
// .verify/ledger.jsonl so the cost of verification is auditable afterwards.
//
// Registered as a raw JSON-Schema tool (no dsh package imports), the same
// out-of-tree shape other published plugins use.
import { execFile } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'

const runFile = promisify(execFile)
const SCRIPT = fileURLToPath(new URL('../py/verify_cost.py', import.meta.url))
const PYTHON = process.env.DSH_VERIFY_PYTHON || 'python3'

export const name = 'verify-cost'
export const inject = ['tools']

export function apply(ctx) {
  ctx.tools.register({
    name: 'verify',
    description:
      'Run the project test suite for the current change. Use it after edits instead of calling pytest directly. ' +
      'It picks the tests whose coverage intersects the diff, skips verification when the diff cannot be exercised by tests, ' +
      'and records every run in .verify/ledger.jsonl. Modes: full (whole suite), selected (diff-matched tests only), ' +
      'budget (skip worthless runs, otherwise selected). The mode is fixed by the session configuration.',
    parameters: {
      type: 'object',
      properties: {
        reason: {
          type: 'string',
          description: 'Optional short note: what changed and why this run is needed.',
        },
      },
      required: [],
    },
    output: {
      schema: {
        type: 'object',
        properties: {
          mode: { type: 'string' },
          skipped: { type: 'boolean' },
          reason: { type: 'string' },
          selected: { type: 'array', items: { type: 'string' } },
          totalTests: { type: 'number' },
          changedFiles: { type: 'array', items: { type: 'string' } },
          uncoveredLines: { type: 'number' },
          durationMs: { type: 'number' },
          bytes: { type: 'number' },
          exitCode: { type: 'number' },
          output: { type: 'string' },
          text: { type: 'string' },
        },
        required: ['mode', 'skipped', 'selected', 'durationMs', 'bytes', 'exitCode', 'text'],
      },
      render: (_args, value) => [{ type: 'text', text: value.text }],
    },
    timeoutMs: 300_000,
    isConcurrencySafe: () => false,
    presentCall: (args) => ({
      card: 'generic',
      title: 'verify',
      kind: 'terminal',
      content: args?.reason ? `verification: ${args.reason}` : 'verification run',
    }),
    async execute(args, exec) {
      const cwd = process.cwd()
      const mode = process.env.DSH_VERIFY_MODE || 'budget'
      const { stdout } = await runFile(
        PYTHON,
        [SCRIPT, '--mode', mode, '--cwd', cwd],
        {
          cwd,
          timeout: 290_000,
          maxBuffer: 16 * 1024 * 1024,
          env: process.env,
          signal: exec?.signal,
        },
      )
      const line = stdout.trim().split('\n').filter(Boolean).pop() || '{}'
      const value = JSON.parse(line)
      if (!value || typeof value !== 'object') throw new Error('verify: empty result')
      return value
    },
  })
}
