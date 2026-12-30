"""Unified PatchGraph-X Orchestrator for three baselines and four PatchGraph versions."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .ast_index import ASTCodeIndex
from .repair_engine import BaseRepairBackend, PatchCandidate, SymbolicASTBackend
from .sandbox import RepoSandbox, TestRunResult
from .sbfl_cd import compute_sbfl_spectra
from .test_synth import TestSynthAgent
from .test_synth_v4 import SemanticPreservingTestSynth


@dataclass
class LocalizedTarget:
    file_path: str
    qualname: str
    lines: List[int]
    score: float
    bm25_score: float
    sbfl_score: float
    tb_score: float


@dataclass
class RepairOutcome:
    system_name: str
    task_id: str
    dimension: str
    plausible_fix: bool
    true_fix: bool
    overfitted: bool
    top1_localized: bool
    top3_localized: bool
    iterations_used: int
    candidates_tested: int
    checkpoints_committed: int
    overfit_filtered: int
    elapsed_sec: float
    selected_strategy: str = ""
    selected_diff: str = ""
    trace_log: List[Dict[str, Any]] = field(default_factory=list)


def same_suite(before: TestRunResult, after: TestRunResult) -> bool:
    """All originally discovered test IDs must still be accounted for."""
    return bool(after.total_tests) and (
        before.passed_ids | before.failed_ids == after.passed_ids | after.failed_ids
    )


class PatchGraphX:
    """Configurable Multi-Agent Repair System covering baselines and v1–v4."""

    def __init__(
        self,
        system_name: str,
        use_ast: bool = True,
        use_sbfl: bool = True,
        use_call_depth: bool = True,
        use_tb: bool = True,
        max_iters: int = 3,
        top_k_targets: int = 3,
        multi_hunk_carryover: bool = True,
        use_test_synth_cv: bool = True,
        stop_at_first: bool = False,
        w_sbfl: float = 0.60,
        w_bm25: float = 0.25,
        w_tb: float = 0.15,
        backend: Optional[BaseRepairBackend] = None,
        semantic_cv: bool = False,
    ) -> None:
        self.system_name = system_name
        self.use_ast = use_ast
        self.use_sbfl = use_sbfl
        self.use_call_depth = use_call_depth
        self.use_tb = use_tb
        self.max_iters = max_iters
        self.top_k_targets = top_k_targets
        self.multi_hunk_carryover = multi_hunk_carryover
        self.use_test_synth_cv = use_test_synth_cv
        self.stop_at_first = stop_at_first
        self.w_sbfl = w_sbfl
        self.w_bm25 = w_bm25
        self.w_tb = w_tb
        self.backend = backend or SymbolicASTBackend()
        self.test_synth = SemanticPreservingTestSynth() if semantic_cv else TestSynthAgent()

    def _localize(
        self,
        sandbox: RepoSandbox,
        issue_text: str,
        repro: TestRunResult,
        precomputed_sbfl: Optional[Dict[Tuple[str, int], float]] = None,
    ) -> List[LocalizedTarget]:
        index = ASTCodeIndex(sandbox.temp_dir)
        bm25_pairs = index.bm25_rank(issue_text)
        max_bm25 = max((s for _, s in bm25_pairs), default=1.0) or 1.0

        sbfl_map: Dict[Tuple[str, int], float] = {}
        if self.use_sbfl:
            if precomputed_sbfl is not None:
                sbfl_map = precomputed_sbfl
            else:
                sbfl_map = compute_sbfl_spectra(sandbox.temp_dir, use_call_depth=self.use_call_depth)

        tb_counts: Dict[Tuple[str, int], int] = {}
        if self.use_tb:
            for rel, ln, _ in repro.traceback_locs:
                tb_counts[(rel, ln)] = tb_counts.get((rel, ln), 0) + 1

        targets: List[LocalizedTarget] = []
        for sym, raw_bm25 in bm25_pairs:
            norm_bm25 = raw_bm25 / max_bm25 if max_bm25 > 0 else 0.0
            sym_sbfl = [
                (ln, sbfl_map[(sym.file_path, ln)])
                for ln in range(sym.start_line, sym.end_line + 1)
                if (sym.file_path, ln) in sbfl_map and sbfl_map[(sym.file_path, ln)] > 0
            ]
            max_sbfl = max((sc for _, sc in sym_sbfl), default=0.0)
            sym_tb = [
                ln for ln in range(sym.start_line, sym.end_line + 1)
                if (sym.file_path, ln) in tb_counts
            ]
            tb_score = 1.0 if sym_tb else 0.0

            if self.use_sbfl and self.use_ast:
                fused = self.w_bm25 * norm_bm25 + self.w_sbfl * max_sbfl + self.w_tb * tb_score
            elif self.use_ast:
                fused = 0.70 * norm_bm25 + 0.30 * tb_score
            else:
                fused = norm_bm25

            if sym_sbfl:
                sym_sbfl.sort(key=lambda x: x[1], reverse=True)
                cand_lines = [ln for ln, _ in sym_sbfl[:6]]
                for ln in sym_tb:
                    if ln not in cand_lines:
                        cand_lines.insert(0, ln)
            elif sym_tb:
                cand_lines = list(dict.fromkeys(sym_tb + list(range(sym.start_line, min(sym.end_line + 1, sym.start_line + 8)))))
            else:
                cand_lines = list(range(sym.start_line, sym.end_line + 1))

            targets.append(
                LocalizedTarget(
                    file_path=sym.file_path,
                    qualname=sym.qualname,
                    lines=cand_lines,
                    score=round(fused, 4),
                    bm25_score=round(norm_bm25, 4),
                    sbfl_score=round(max_sbfl, 4),
                    tb_score=round(tb_score, 4),
                )
            )
        targets.sort(key=lambda t: t.score, reverse=True)
        return targets[: self.top_k_targets]

    def solve(
        self,
        task: Dict[str, Any],
        precomputed_sbfl: Optional[Dict[Tuple[str, int], float]] = None,
    ) -> RepairOutcome:
        t0 = time.perf_counter()
        trace: List[Dict[str, Any]] = []
        sandbox = RepoSandbox(task["files"])
        try:
            repro = sandbox.run_tests(pattern="test_*.py")
            if not repro.failed_ids:
                raise ValueError(f"{task['task_id']}: no reproducible public failure")
            trace.append({"node": "Reproduce", "failed": sorted(repro.failed_ids),
                          "passed": sorted(repro.passed_ids)})
            issue_text = f"{task['issue_title']}\n{task['issue_body']}"
            targets = self._localize(sandbox, issue_text, repro, precomputed_sbfl=precomputed_sbfl)

            gt_files = task["ground_truth_files"]
            gt_funcs = task["ground_truth_funcs"]
            top1_ok = bool(
                targets and any(
                    targets[0].file_path == f and targets[0].qualname.split(".")[-1] == fn
                    for f, fn in zip(gt_files, gt_funcs)
                )
            )
            top3_ok = any(
                t.file_path == f and t.qualname.split(".")[-1] == fn
                for t in targets[:3]
                for f, fn in zip(gt_files, gt_funcs)
            )
            trace.append({
                "node": "LocalizerAgent",
                "top_targets": [
                    {"file": t.file_path, "symbol": t.qualname, "score": t.score, "sbfl": t.sbfl_score, "bm25": t.bm25_score}
                    for t in targets
                ],
                "top1_hit": top1_ok,
                "top3_hit": top3_ok,
            })

            feedback = f"Initial errors: {', '.join(repro.error_types)}" if repro.error_types else ""
            current_repro = repro
            total_tested = 0
            checkpoints = 0
            overfit_filtered = 0
            selected: Optional[PatchCandidate] = None
            iters_used = 0
            applied_diffs: List[str] = []

            for it in range(self.max_iters):
                iters_used = it + 1
                all_cands: List[Tuple[PatchCandidate, str]] = []
                self.backend.prepare_round(
                    dict(sandbox.current_files), targets, sorted(current_repro.failed_ids), it
                )
                for tgt in targets:
                    src = sandbox.current_files[tgt.file_path]
                    cands = self.backend.generate_candidates(
                        file_path=tgt.file_path,
                        full_source=src,
                        target_lines=tgt.lines,
                        issue_text=issue_text,
                        feedback=feedback,
                        iteration=it,
                    )
                    for c in cands:
                        all_cands.append((c, tgt.qualname))

                passing: List[Tuple[PatchCandidate, str]] = []
                best_partial: Optional[Tuple[PatchCandidate, TestRunResult]] = None
                last_fb = ""

                for cand, qname in all_cands:
                    total_tested += 1
                    sandbox.apply_patch(cand.file_path, cand.new_source)
                    try:
                        res = sandbox.run_tests(pattern="test_*.py")
                    finally:
                        sandbox.restore_file(cand.file_path)

                    # A timeout or import error can look like a reduction in failures.
                    if not same_suite(current_repro, res):
                        trace.append({"node": "InvalidRun", "strategy": cand.strategy,
                                      "errors": res.error_types})
                        continue
                    if res.passed:
                        passing.append((cand, qname))
                        if self.stop_at_first:
                            break
                    else:
                        # Progressive Multi-Hunk State Carryover (v2/v3 innovation):
                        # Strict reduction in failing tests with ZERO regression on passing tests!
                        if (
                            self.multi_hunk_carryover
                            and len(res.failed_ids) < len(current_repro.failed_ids)
                            and current_repro.passed_ids.issubset(res.passed_ids)
                            and "const_" not in cand.strategy
                            and "_to_!=" not in cand.strategy
                        ):
                            if best_partial is None or len(res.failed_ids) < len(best_partial[1].failed_ids):
                                best_partial = (cand, res)
                        if res.error_types:
                            last_fb = f"Observed errors: {', '.join(res.error_types)}"

                if passing:
                    if self.use_test_synth_cv and len(passing) >= 2:
                        # 5th Agent: TestSynthAgent K x M Cross-Validation (v3 innovation)
                        # Compare only candidates for the first passing target.
                        first, target_q = passing[0]
                        cand_only = [c for c, q in passing
                                     if q == target_q and c.file_path == first.file_path]
                        ranked, cv_meta = self.test_synth.cross_validate_rank(sandbox, cand_only, target_q)
                        overfit_filtered += cv_meta.get("overfit_filtered", 0)
                        selected = ranked[0]
                        trace.append({"node": f"TestSynthCV_Iter{iters_used}", **cv_meta, "chosen": selected.strategy})
                    else:
                        selected = passing[0][0]
                    sandbox.commit_checkpoint(selected.file_path, selected.new_source)
                    applied_diffs.append(selected.unified_diff)
                    break

                # If no full pass yet, commit partial multi-hunk checkpoint and re-localize remaining fault!
                if best_partial is not None:
                    p_cand, p_res = best_partial
                    sandbox.commit_checkpoint(p_cand.file_path, p_cand.new_source)
                    applied_diffs.append(p_cand.unified_diff)
                    checkpoints += 1
                    current_repro = p_res
                    trace.append({
                        "node": f"MultiHunkCheckpoint_Iter{iters_used}",
                        "file": p_cand.file_path,
                        "strategy": p_cand.strategy,
                        "remaining_failed": len(p_res.failed_ids),
                        "failed_ids": sorted(p_res.failed_ids),
                    })
                    # Re-localize on updated state for remaining failing test(s)
                    targets = self._localize(sandbox, issue_text, current_repro, precomputed_sbfl=None)
                feedback = last_fb or feedback

            plausible = selected is not None
            true_fix = False
            if plausible:
                sandbox.apply_patch("holdout_eval.py", task["holdout_tests"])
                h_res = sandbox.run_tests(pattern="holdout_eval.py")
                if not h_res.total_tests:
                    raise RuntimeError(f"{task['task_id']}: holdout suite did not complete")
                true_fix = h_res.passed
                trace.append({"node": "Holdout", "failed": sorted(h_res.failed_ids),
                              "passed": sorted(h_res.passed_ids)})

            elapsed = round(time.perf_counter() - t0, 3)
            return RepairOutcome(
                system_name=self.system_name,
                task_id=task["task_id"],
                dimension=task["dimension"],
                plausible_fix=plausible,
                true_fix=true_fix,
                overfitted=plausible and not true_fix,
                top1_localized=top1_ok,
                top3_localized=top3_ok,
                iterations_used=iters_used,
                candidates_tested=total_tested,
                checkpoints_committed=checkpoints,
                overfit_filtered=overfit_filtered,
                elapsed_sec=elapsed,
                selected_strategy=selected.strategy if selected else "",
                selected_diff="\n".join(applied_diffs),
                trace_log=trace,
            )
        finally:
            sandbox.cleanup()


def build_systems() -> List[PatchGraphX]:
    """Three offline baselines and four versions, in reporting order."""
    return [
        # 1. SingleAgent-BM25 (Single-loop lexical retrieval, stop-at-first)
        PatchGraphX(
            system_name="SingleAgent-BM25",
            use_ast=False, use_sbfl=False, use_call_depth=False, use_tb=False,
            max_iters=1, top_k_targets=1, multi_hunk_carryover=False,
            use_test_synth_cv=False, stop_at_first=True,
        ),
        # 2. Agentless-Sim (Fixed 3-stage pipeline: BM25+AST, 1 iter, no SBFL)
        PatchGraphX(
            system_name="Agentless-Sim",
            use_ast=True, use_sbfl=False, use_call_depth=False, use_tb=True,
            max_iters=1, top_k_targets=2, multi_hunk_carryover=False,
            use_test_synth_cv=False, stop_at_first=True,
        ),
        # 3. AutoCodeRover-Sim (AST + Standard Ochiai SBFL, no call-depth, no carryover, no CV)
        PatchGraphX(
            system_name="AutoCodeRover-Sim",
            use_ast=True, use_sbfl=True, use_call_depth=False, use_tb=True,
            max_iters=2, top_k_targets=2, multi_hunk_carryover=False,
            use_test_synth_cv=False, stop_at_first=True,
        ),
        # 4. PatchGraph-v1 (Iter 1: 4-Agent Task Graph, BM25+AST+TB, 3 iters, stop-at-first)
        PatchGraphX(
            system_name="PatchGraph-v1",
            use_ast=True, use_sbfl=False, use_call_depth=False, use_tb=True,
            max_iters=3, top_k_targets=3, multi_hunk_carryover=False,
            use_test_synth_cv=False, stop_at_first=True,
        ),
        # 5. PatchGraph-v2 (Iter 2: + Call-Depth CD-Ochiai + Progressive Multi-Hunk Carryover)
        PatchGraphX(
            system_name="PatchGraph-v2",
            use_ast=True, use_sbfl=True, use_call_depth=True, use_tb=True,
            max_iters=3, top_k_targets=3, multi_hunk_carryover=True,
            use_test_synth_cv=False, stop_at_first=True,
        ),
        # 6. PatchGraph-v3 / PatchGraph-X (Iter 3: + 5th Agent TestSynthAgent KxM Cross-Validation)
        PatchGraphX(
            system_name="PatchGraph-v3 (CV)",
            use_ast=True, use_sbfl=True, use_call_depth=True, use_tb=True,
            max_iters=3, top_k_targets=3, multi_hunk_carryover=True,
            use_test_synth_cv=True, stop_at_first=False,
        ),
        PatchGraphX("PatchGraph-v4 (SP-CV)", max_iters=4, semantic_cv=True),
    ]
