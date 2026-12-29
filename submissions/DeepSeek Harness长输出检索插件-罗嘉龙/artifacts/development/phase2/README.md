# Phase 2 - Native vs. Retrieval-Aware Spill

> Review update (2026-11-04): the last paragraph's performance headline is historical. At least three paired trials exposed their answer in the initial output; the fixed 200-line preflight did not model the actual DSH truncation. Do not present this batch as a validated hidden-evidence experiment. The replacement protocol is in `../phase3/` and captures full tool content and actual model requests.

The frozen matrix has 24 paired trials: four seeded variants of each of six task families. Each pair uses identical scenario/seed output, with a fresh DSH session and workspace per arm. The runner alternates arm order by trial to reduce order effects. These are synthetic variants from six task families, not 24 independent task types; confidence intervals describe this benchmark matrix and should not be generalized to arbitrary agent tasks.

## Measures

- Primary: exact required-answer token checks, scored per task.
- Context cost: sum of DSH `inputTokens + cacheReadTokens` across every step in that session. Output tokens are retained separately.
- Efficiency: extra tool calls beyond the first generator command, split from repeated generator calls in the raw event log.
- Latency: wall-clock time for the complete DSH CLI process, including tool execution and model requests.
- Validity: inspect each session's tool-call arguments for reads of generator/answer sources or unrelated trial artifacts. The included analyzer detects obvious generator/answer access; manual audit remains required for arbitrary path probes.

`generate_output.py` creates deterministic, varied evidence from the trial seed. The agent is instructed to use only the command output and not inspect the generator. `verify_trials.py` checks uniqueness and preview placement before any API calls.

## Run

1. Install the improved profile once with `phase1/install-profile.ps1`.
2. Preflight locally: `python phase2/verify_trials.py`.
3. Dry-run the batch plan: `./phase2/run.ps1`.
4. After approving the API-call spend, run `./phase2/run.ps1 -Run`. Each run receives a unique batch ID; workspaces and logs are isolated by batch.
5. Score the newest versioned batch: `python phase2/analyze.py`.

The runner places an ASCII-named generator copy in a shared `resources` directory and gives each agent only a relative ASCII command. If that exact command fails, the task instructs the agent to stop instead of searching other paths. The audit allows only the current workspace and recognized DSH `dsh-spill` / `dsh-subprocess` temporary output paths; other absolute paths and source/answer directories invalidate a run. Raw events, stderr, workspaces, and per-run metadata are written under ignored `phase2/runs/`. Do not commit `.env`, keys, or raw run logs.

The end-to-end smoke is not a benchmark. The first 48-call batch and a later 12-session partial retry on 2026-11-03 are invalid. The first batch had a mangled Chinese absolute path and out-of-workspace searches; the retry passed a multiline prompt through the `.cmd` wrapper as an argument, truncating it before the generator command. Both batches' raw logs are retained but must not be reported as benchmark results. See [INVALID-FIRST-BATCH.md](INVALID-FIRST-BATCH.md). The runner now uses stdin with ASCII-only prompts and versioned output folders.

The corrected batch `20261103-141121` completed and passed the revised access audit. Results, PPT-ready summaries, task-family breakdown, and limitations are in [RESULTS-2026-11-03.md](RESULTS-2026-11-03.md). The headline is a 24.4% reduction in mean cumulative context tokens and 36.2% lower mean elapsed time with equal observed success (24/24 per arm), offset by a regression on T05 and a slight increase in mean extra calls.
