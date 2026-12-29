# Invalid First Batch (2026-11-03)

The first Phase 2 execution created 48 run records (24 native and 24 improved). Do not treat its score or aggregate metrics as benchmark findings.

The runner sent a Chinese absolute path to the headless CLI through PowerShell stdin. The CLI event logs show the path arriving with replacement characters, causing the initial generator command to fail. Agents then searched drive roots and project folders to recover the generator path. Those accesses violate the task's evidence boundary and also added uncontrolled tool calls and context tokens.

The first scorer also required an exact `file:line` substring for T02 and an exact output-line number token for T05, although the prompt permits equivalent formatting and asks for an approximate line. Its success counts therefore are not a trustworthy semantic score.

Raw event logs and per-run metadata remain under the ignored `phase2/runs/native/` and `phase2/runs/improved/` directories for audit. They are intentionally excluded from the revised analyzer, which only reads versioned batch directories and stops before emitting performance summaries if it detects invalid access.

The corrected runner uses a per-batch ASCII-named resource directory, passes an ASCII-only relative command over stdin, and tells the agent to stop if that exact command fails. The user subsequently requested that validation be rerun, authorizing a corrected full batch.

## Partial retry failure

A subsequent retry started as batch `20261103-140845` and was stopped after 12 DSH sessions. Passing a multiline prompt as a positional argument through the Windows `.cmd` wrapper truncated the task before the generator command. Those sessions did not execute the task and are also invalid. Their records remain under the versioned batch directory. The runner now uses the previously verified stdin mode again; prompts are restricted to ASCII so the original Chinese-path encoding failure cannot recur.

## Corrected batch audit

Batch `20261103-141121` completed all 48 sessions with exactly one relative generator call per session. Manual review of the 22 runs initially flagged by the analyzer found only reads of native DSH `dsh-spill-...-pwsh.txt` and `dsh-subprocess-...-stdout.log` files in the user's Temp directory, which are the current command's spill artifacts allowed by the task contract. No drive-root, answer, source, or other-workspace probes were found. The analyzer was updated to recognize these DSH spill path forms while rejecting other external paths. A later false positive on two T06 runs came from searching for the substring `phase2` in a temporary workspace name (`dsh-phase2-...`); the audit now checks restricted path components instead. Re-scoring passed: 0/48 invalid-access detections. See [RESULTS-2026-11-03.md](RESULTS-2026-11-03.md) for the validated metrics.
