"""SP-CV ranks public-test survivors by preservation of current behavior.

An original output is a heuristic reference, never a correctness oracle.
The hidden suite is unavailable to this module.
"""

from __future__ import annotations

import ast
import json
import subprocess

from typing import Any, Dict, List, Tuple

from .worker import run_worker

from .test_synth import _PROBE_RUNNER, TestSynthAgent


class SemanticPreservingTestSynth(TestSynthAgent):
    """Enhanced TestSynthAgent (v4) with AST-proximate probing & original-behavior anchoring."""

    def _synthesize_probes(self, source: str, func_name: str) -> List[List[Any]]:
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return []

        short_name = func_name.split(".")[-1]
        target_node = None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == short_name:
                target_node = node
                break
        if target_node is None:
            return []

        args = [a.arg for a in target_node.args.args if a.arg != "self"]
        n_req = len(args) - len(target_node.args.defaults)
        if n_req <= 0 or n_req > 3:
            return []

        # Extract default values & AST numeric constants for tight [v-1, v, v+1] boundary probing
        nums = sorted({
            int(n.value) for n in ast.walk(target_node)
            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)
        })
        tight_vals: List[int] = []
        for v in nums[:3]:
            tight_vals.extend([v - 10, v - 1, v, v + 1, v + 10])
        base_vals = list(dict.fromkeys([0, 1, -1, 5, 10] + tight_vals))

        if n_req == 1:
            a0 = args[0].lower()
            if a0 == "s" or any(k in a0 for k in ("pwd", "pass", "str", "text", "line", "tag", "msg", "key", "name")):
                return [[""], ["ab"], ["abcd"], ["abcd1234"], ["abcdefghij"], ["  Hello  "], [None]]
            elif any(k in a0 for k in ("arr", "vals", "values", "items", "scores", "nums", "seq", "list")):
                return [[[]], [[0]], [[1, 2, 3]], [[5, 1, 9, 3]], [[-2, 0, 2]]]
            else:
                return [[v] for v in base_vals[:10]]
        elif n_req == 2:
            a0 = args[0].lower()
            if any(k in a0 for k in ("arr", "items", "scores", "seq", "list")):
                return [
                    [[1, 3, 5, 7], 1], [[1, 3, 5, 7], 7], [[1, 3, 5, 7], 4],
                    [[10], 10], [[], 1], [[2, 8, 5], 2],
                ]
            elif any(k in a0 for k in ("is_", "has_", "admin", "root", "flag", "owner")):
                return [[True, True], [True, False], [False, True], [False, False]]
            elif any(k in a0 for k in ("dict", "weights", "hdrs", "map", "cfg")):
                return [[{"a": 5}, "a"], [{"a": 5}, "missing"], [{}, "x"], [{"z": 0}, "z"]]
            elif any(k in a0 for k in ("term", "kw", "key", "host", "word", "sub", "origin")):
                return [
                    ["abc", "xyz abc"], ["ABC", "xyz abc"], ["missing", "xyz"],
                    ["warn", "all ok"], ["Error", "CRITICAL ERROR"],
                ]
            else:
                return [
                    [0, 0], [0, 5], [5, 0], [5, 5], [3, 5], [7, 5],
                    [10, 10], [2, 10], [15, 10], [-2, 2],
                ]
        elif n_req == 3:
            return [
                [[1, 2, 3, 4, 5], 1, 2],
                [[1, 2, 3, 4, 5], 2, 2],
                [[1, 2, 3, 4, 5], 3, 2],
                [[1, 2], 5, 2],
                [[], 1, 2],
            ]
        return []

    def _run_probes(self, sandbox, rel_file: str, target_func: str, probes: List[List[Any]]) -> List[Dict[str, Any]]:
        try:
            proc = run_worker(sandbox.temp_dir, _PROBE_RUNNER, [sandbox.temp_dir, rel_file, target_func, json.dumps(probes)], 2)
            if proc.returncode == 0 and proc.stdout.strip():
                return json.loads(proc.stdout.strip().splitlines()[-1])
        except (subprocess.TimeoutExpired, json.JSONDecodeError):
            pass
        return []

    def cross_validate_rank(
        self,
        sandbox,
        candidates: List[Any],
        target_func: str,
    ) -> Tuple[List[Any], Dict[str, Any]]:
        if len(candidates) <= 1:
            return candidates, {"k_candidates": len(candidates), "m_probes": 0, "overfit_filtered": 0}

        file_path = candidates[0].file_path
        base_src = sandbox.current_files[file_path]
        probes = self._synthesize_probes(base_src, target_func)
        if not probes:
            ranked = sorted(candidates, key=lambda c: c.diff_lines)
            return ranked, {"k_candidates": len(candidates), "m_probes": 0, "overfit_filtered": 0}

        # Step 1: Run ORIGINAL buggy function as semantic preservation anchor!
        orig_row = self._run_probes(sandbox, file_path, target_func, probes)

        # Step 2: Run all K plausible candidates on all M probes
        k_count = len(candidates)
        m_count = len(probes)
        scores: List[Tuple[float, int]] = []
        overfit_filtered = 0

        for k, cand in enumerate(candidates):
            sandbox.apply_patch(cand.file_path, cand.new_source)
            try:
                row = self._run_probes(sandbox, cand.file_path, target_func, probes)
            finally:
                sandbox.restore_file(cand.file_path)

            if not row:
                scores.append((-10.0, k))
                continue

            ok_vals = [r["val"] for r in row if r.get("ok")]
            safety_rate = len(ok_vals) / max(m_count, 1)
            unique_vals = len(set(ok_vals))
            is_const = (len(ok_vals) >= 3 and unique_vals <= 1)

            # Semantic Preservation Rate: fraction of probes where candidate preserves original valid output
            preserved = 0
            comparable = 0
            for j in range(min(len(orig_row), len(row))):
                if orig_row[j].get("ok"):
                    comparable += 1
                    if row[j].get("ok") and row[j]["val"] == orig_row[j]["val"]:
                        preserved += 1
            preservation_rate = preserved / max(comparable, 1)

            # Structural & degeneracy penalties
            penalty = 0.0
            if is_const or "const_" in cand.strategy:
                penalty += 1.20
                overfit_filtered += 1
            elif "_to_!=" in cand.strategy:
                penalty += 0.55
                overfit_filtered += 1

            diversity_bonus = min(unique_vals / 2.0, 1.0)
            diff_bonus = 1.0 / (1.0 + 0.15 * cand.diff_lines)

            # Prefer limited changes, subject to safety and structural penalties.
            total = (
                0.45 * preservation_rate
                + 0.25 * safety_rate
                + 0.20 * diversity_bonus
                + 0.10 * diff_bonus
                - penalty
            )
            scores.append((round(total, 4), k))

        scores.sort(key=lambda x: x[0], reverse=True)
        ranked = [candidates[idx] for _, idx in scores]
        return ranked, {
            "k_candidates": k_count,
            "m_probes": m_count,
            "overfit_filtered": overfit_filtered,
            "top_score": scores[0][0],
            "ranking": [{"strategy": candidates[i].strategy, "score": score}
                        for score, i in scores],
        }
