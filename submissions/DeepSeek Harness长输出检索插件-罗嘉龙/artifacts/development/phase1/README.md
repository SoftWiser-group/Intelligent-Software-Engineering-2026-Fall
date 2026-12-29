# Phase 1 - Session-Scoped Spill Retrieval

Current development package: **0.1.1**. The v2/v3 tools now accept either a bare spill ID or its full `dsh-spill://<ID>` URI; both tool descriptions and notices explain this. Fifteen tests pass, and replaying the six Phase 5 URI failures returns the same output as the bare IDs. See [fix and validation notes](notes/reference-uri-fix-2026-11-04.md). Historical Phase 3/4/5 measurements use their frozen pre-fix source snapshots; this fix does not revise those numbers.

The original entry remains available as v1. The revised implementation is `v2.mjs` / `retrieval-v2.mjs`; it adds physical line numbers, complete-scan match counts, last-match selection, bounded parameter clamping, Unicode-safe offsets, and success-marker indexing. See `../phase3/README.md` for the current three-arm evaluation and full request auditing.

## Target

DSH already retains oversized tool output and emits a head/tail preview with a locator. This prototype replaces the spill backend in the improved profile and bridges the Windows `pwsh` executor's earlier subprocess spill into that store. It stores the artifact under the owning agent session's workspace at `.dsh-spill/`, returns an opaque session reference plus a deterministic coarse index, and registers `spill_search` and `spill_read` tools. The native headless profile remains unchanged for the control arm.

The index reports output shape and coarse 10% location buckets for common log markers; it never includes matched source text. Search is literal, case-insensitive, and bounded. Read is limited to a character window. Tools accept references rather than paths and resolve only within the calling session's workspace/session directory.

## Local checks

Run the dependency-free core tests:

```powershell
node --test phase1/spill-retrieval/test/*.test.mjs
```

The DSH adapter targets the installed `0.2.1-rc.5` API. `profile/` defines a separate `spill-retrieval-local` profile and `install-profile.ps1` installs dependencies and links the package into the ignored local DSH home; do not add it to `headless`, which is the native control.

## Current limitation

The adapter and post-execute bridge passed a local end-to-end headless smoke test (details in `notes/integration-smoke-2026-11-03.md`). This proves the integration path works for the tested Windows `pwsh` collector spill; it does not establish lower context cost, task-success parity, or generalization across other DSH tools. Phase 2's historical comparison has a preview-visibility validity issue; Phase 3 implements the replacement protocol. Both versions remain limited to the tested DSH/Windows integration.
