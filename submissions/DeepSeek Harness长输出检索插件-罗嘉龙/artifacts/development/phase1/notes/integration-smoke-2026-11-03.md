> 提交整理说明：本记录中的本机用户目录已脱敏。

# DSH Spill Retrieval Integration Smoke

Date: 2026-11-03  
Installed DSH app: 44.7.0  
Bundled API packages: `0.2.1-rc.5`  
Profile: `spill-retrieval-local` (native `headless` profile unchanged)

## Run

- Session: `session-6c6e6274-d29f-4263-855d-e1fc3da8552c`
- Workspace: `C:\Users\REDACTED\.codex\visualizations\2026\11\03\01a19f32-c408-71c3-aaae-c53079f536cd\spill-retrieval-smoke3`
- The agent ran one `pwsh` command producing 30,001 lines (420,030 bytes) with a runtime-random checksum at line 15,001.
- The `pwsh` canonical result reported a truncated stdout stream and its DSH collector `spillPath`. The plugin imported that stream into `.dsh-spill/session-bf7b1dc575db7c33/f2b27fc47eb3609639d13fc17938e810.txt` and exposed the opaque reference `f2b27fc47eb3609639d13fc17938e810`.
- The agent called `spill_search` once with query `CHECKSUM:`. It returned a bounded match window around character 210,000 and the exact hidden checksum; the agent did not call `read` on the full log or use the original Temp path.
- Final answer matched the generated checksum. The event stream is retained under ignored `phase1/runs/spill-retrieval-smoke3/events.ndjson`; usage was input 19,306, cache-read 38,912, output 514 tokens for this one smoke session.

## Interpretation

This confirms the Windows `pwsh` subprocess-spill bridge, workspace storage, opaque reference, and bounded search tool work together in one installed DSH profile. It is a functionality smoke only. It is not a native-versus-improved benchmark, and the token usage from this single run cannot support a context-reduction claim. Phase 2 still needs a frozen task set, repeated native and improved arms, predeclared success checks, and per-task cost/time/retrieval reporting.
