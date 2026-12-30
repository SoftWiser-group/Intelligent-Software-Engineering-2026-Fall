"""5th Agent: TestSynthAgent — Adversarial Differential Boundary Testing & K x M Cross-Validation.

Motivation:
  When K >= 2 plausible patches pass sparse public tests, greedy selection often picks an
  overfitted ("伪补丁") candidate (e.g., constant return, overly broad != flip, or
  boundary-crashing edit). TestSynthAgent inspects the patched function's AST signature,
  synthesizes adversarial boundary & differential probe inputs, executes all K candidates
  on M probes to build a K x M cross-execution matrix, and scores each candidate by:
    1. Boundary Safety (zero unexpected crashes on edge probes),
    2. Output Diversity / Non-Degeneracy (penalizes constant-collapsing patches),
    3. Differential Consensus (agreement with peer candidates on non-buggy inputs),
    4. Minimal Semantic Edit Distance (prefers tight operator/guard edits over destructive rewrites).
"""

from __future__ import annotations

import ast
import json
import os
import subprocess

from typing import Any, Dict, List, Tuple

from .worker import run_worker


_PROBE_RUNNER = r"""
import importlib.util, json, os, sys

repo_dir = os.path.abspath(sys.argv[1])
rel_file = sys.argv[2]
func_name = sys.argv[3]
probes = json.loads(sys.argv[4])

sys.path.insert(0, repo_dir)
mod_name = os.path.splitext(rel_file)[0].replace(os.sep, ".")
spec = importlib.util.spec_from_file_location(mod_name, os.path.join(repo_dir, rel_file))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

target = mod
for part in func_name.split("."):
    if isinstance(target, type):
        target = target()
    target = getattr(target, part)

# If bound to a class, instantiate with no-arg constructor
if isinstance(target, type):
    target = target()

outputs = []
for args in probes:
    try:
        val = target(*args)
        outputs.append({"ok": True, "val": repr(val)})
    except Exception as e:
        outputs.append({"ok": False, "err": type(e).__name__})

print(json.dumps(outputs))
"""


class TestSynthAgent:
    """Synthesizes differential boundary probes and ranks K plausible patches via K x M cross-validation."""

    def _synthesize_probes(self, source: str, func_name: str) -> List[List[Any]]:
        """Inspect AST signature & numeric literals of the target function to synthesize M boundary probes."""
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

        # Extract numeric constants from AST for boundary probing
        nums = sorted({
            n.value for n in ast.walk(target_node)
            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)
        })
        boundary_vals = [0, 1, -1, 5, 10] + [int(v) for v in nums[:3]]

        probes: List[List[Any]] = []
        if n_req == 1:
            a0 = args[0].lower()
            if a0 == "s" or any(k in a0 for k in ("str", "text", "line", "tag", "msg", "pwd", "key", "name")):
                probes = [[""], ["a"], ["  Hello  "], ["ERROR_123"], ["abcdefgh"], [None]]
            elif any(k in a0 for k in ("arr", "vals", "values", "items", "scores", "nums", "seq", "list")):
                probes = [[[]], [[0]], [[1, 2, 3]], [[5, 1, 9, 3]], [[-2, 0, 2]]]
            else:
                probes = [[v] for v in boundary_vals[:8]]
        elif n_req == 2:
            a0, a1 = args[0].lower(), args[1].lower()
            if any(k in a0 for k in ("arr", "items", "scores", "seq", "list")):
                probes = [
                    [[1, 3, 5, 7], 1], [[1, 3, 5, 7], 7], [[1, 3, 5, 7], 4],
                    [[10], 10], [[], 1], [[2, 8, 5], 2],
                ]
            elif any(k in a0 for k in ("is_", "has_", "admin", "root", "flag")):
                probes = [[True, True], [True, False], [False, True], [False, False]]
            elif any(k in a0 for k in ("dict", "weights", "hdrs", "map", "cfg")):
                probes = [[{"a": 5}, "a"], [{"a": 5}, "missing"], [{}, "x"], [{"z": 0}, "z"]]
            elif any(k in a0 for k in ("key", "host", "word", "term", "sub", "origin")):
                probes = [
                    ["abc", "xyz abc"], ["ABC", "xyz abc"], ["missing", "xyz"],
                    ["", "abc"], ["Error", "CRITICAL ERROR"],
                ]
            else:
                # General numeric pairs covering <, ==, >, zero, negative
                probes = [
                    [0, 0], [0, 5], [5, 0], [5, 5], [3, 5], [7, 5],
                    [10, 10], [-2, 2], [1, 4], [100, 15],
                ]
        elif n_req == 3:
            probes = [
                [[1, 2, 3, 4, 5], 1, 2],
                [[1, 2, 3, 4, 5], 2, 2],
                [[1, 2, 3, 4, 5], 3, 2],
                [[1, 2], 5, 2],
                [[], 1, 2],
            ]
        return probes

    def cross_validate_rank(
        self,
        sandbox,
        candidates: List[Any],
        target_func: str,
    ) -> Tuple[List[Any], Dict[str, Any]]:
        """Build K x M execution matrix across K plausible candidates and M synthesized probes."""
        if len(candidates) <= 1:
            return candidates, {"k_candidates": len(candidates), "m_probes": 0, "overfit_filtered": 0}

        # Group by file & synthesize probes from the first candidate's file
        file_path = candidates[0].file_path
        base_src = sandbox.current_files[file_path]
        probes = self._synthesize_probes(base_src, target_func)
        if not probes:
            # Fallback to minimal diff + semantic penalty
            ranked = sorted(candidates, key=lambda c: (getattr(c, "is_overfit_risk", False), c.diff_lines))
            return ranked, {"k_candidates": len(candidates), "m_probes": 0, "overfit_filtered": 0}

        # Run the K candidates on the same M probes.
        matrix: List[List[Dict[str, Any]]] = []
        for cand in candidates:
            sandbox.apply_patch(cand.file_path, cand.new_source)
            try:
                proc = run_worker(sandbox.temp_dir, _PROBE_RUNNER, [sandbox.temp_dir, cand.file_path, target_func, json.dumps(probes)], 2)
                row = json.loads(proc.stdout.strip().splitlines()[-1]) if proc.returncode == 0 and proc.stdout.strip() else []
            except (subprocess.TimeoutExpired, json.JSONDecodeError):
                row = []
            finally:
                sandbox.restore_file(cand.file_path)
            matrix.append(row)

        # Compute cross-validation scores for each candidate k
        k_count = len(candidates)
        m_count = len(probes)
        scores: List[Tuple[float, int]] = []
        overfit_filtered = 0

        # Precompute majority output per probe j across K candidates
        majority_vals: List[str] = []
        for j in range(m_count):
            freq: Dict[str, int] = {}
            for k in range(k_count):
                if j < len(matrix[k]) and matrix[k][j].get("ok"):
                    v = matrix[k][j]["val"]
                    freq[v] = freq.get(v, 0) + 1
            maj = max(freq.items(), key=lambda x: x[1])[0] if freq else ""
            majority_vals.append(maj)

        for k, cand in enumerate(candidates):
            row = matrix[k]
            if not row:
                scores.append((-10.0, k))
                continue
            ok_vals = [r["val"] for r in row if r.get("ok")]
            safety_rate = len(ok_vals) / max(m_count, 1)
            unique_vals = len(set(ok_vals))
            # Penalize degenerate/constant-returning overfitted patches (e.g., `return True` or `return 0`)
            is_constant_collapse = (len(ok_vals) >= 3 and unique_vals <= 1)
            if is_constant_collapse:
                overfit_filtered += 1

            # Consensus score across K candidates on M probes
            consensus_hits = sum(
                1 for j in range(min(m_count, len(row)))
                if row[j].get("ok") and row[j]["val"] == majority_vals[j]
            )
            consensus_rate = consensus_hits / max(m_count, 1)

            # Structural cleanliness: prefer minimal edits, penalize hardcoded/constant or != over-flips
            struct_penalty = 0.0
            if "const_" in cand.strategy or "hardcode" in cand.strategy or "special_case" in cand.strategy:
                struct_penalty += 0.65
                if not is_constant_collapse:
                    overfit_filtered += 1
            elif "_to_!=" in cand.strategy or "ret_true" in cand.strategy or "ret_false" in cand.strategy:
                struct_penalty += 0.35
                if not is_constant_collapse:
                    overfit_filtered += 1

            diversity_bonus = min(unique_vals / max(min(m_count, 4), 1), 1.0)
            diff_bonus = 1.0 / (1.0 + 0.15 * cand.diff_lines)

            total_score = (
                0.35 * safety_rate
                + 0.30 * consensus_rate
                + 0.25 * diversity_bonus
                + 0.10 * diff_bonus
                - (0.80 if is_constant_collapse else 0.0)
                - struct_penalty
            )
            scores.append((round(total_score, 4), k))

        scores.sort(key=lambda x: x[0], reverse=True)
        ranked = [candidates[idx] for _, idx in scores]
        meta = {
            "k_candidates": k_count,
            "m_probes": m_count,
            "overfit_filtered": overfit_filtered,
            "top_score": scores[0][0],
        }
        return ranked, meta
