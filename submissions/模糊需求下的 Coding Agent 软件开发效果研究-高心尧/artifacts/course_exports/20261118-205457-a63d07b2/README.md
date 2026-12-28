# Course batch export

This folder contains one project and one eight-group experiment batch. `batch_id`
in the CSV files identifies `summary.json`, which holds the run settings, model
configuration, input fingerprints, all group metrics, and retry history.

- `runs.csv`: one row per group. `overall_pass_rate` follows the framework's
  Native+Enhanced definition: passed cases divided by total cases across hidden
  and enhanced tiers. Public cases are reported separately and excluded from
  Overall. A missing evaluation is blank. A completed generation without a
  test runner scores zero.
  A/D have zero clarification cost. `actual_questions` counts self-answered
  questions for A′ and Oracle requests for B/C; only B/C represent external
  interactions. `constraint_coverage_pct` and `fallback_rate_pct` apply to B/C
  and use the Oracle Stats values. Every successful Oracle reply, including a
  Fallback, is forwarded to coding. Raw Oracle logs are retained to check counts.
- `pairs.csv`: selected within-batch comparisons. Every `delta_*` is right group
  minus left group. Blank values mean the metric does not apply or is unavailable.
  Compare only rows with `study_ready=True` for formal analysis.
- `diagnostics.json`: missing or inconsistent source data and other reasons a
  group may not be study ready. Do not replace missing values with zero.
- `manifest.json`: archived source paths, relative paths, byte sizes, SHA256
  digests, and expected files that could not be copied.
- `groups/`: original settings, Codex JSONL trajectories, requirements output,
  Oracle logs where applicable, coding `start.md`, objective score, and evaluation
  build logs. Attempts have separate subdirectories. If a B/C requirements
  summary is invalid, `summary.json` records `requirements_summary_error` and
  the parsed `requirements_output.json` is absent; the trajectory remains.

`total_codex_tokens` is clarification plus coding tokens, including cached input
tokens already counted by Codex. Oracle model tokens are excluded. `total_time_s`
is clarification plus coding time, including normal Oracle waits but excluding
container preparation, final evaluation, and infrastructure retry time.

Model details appear once in `summary.json`; join on `batch_id` when combining
batches. This export supports metric and log analysis. It does not include
generated code, benchmark test definitions, or per-case `outcap_*` files.
Oracle logs can contain hidden requirement details; handle this folder accordingly.
