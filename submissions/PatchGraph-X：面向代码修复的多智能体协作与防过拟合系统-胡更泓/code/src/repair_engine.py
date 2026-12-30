"""Pluggable Repair Engine: OpenAI-compatible LLM adapter & AST-guided symbolic synthesizer.

Notably, when public tests are sparse, real LLM and search-based repair engines frequently
emit plausible-but-overfitted patches (e.g., constant return collapse `return True`,
overly broad `!=` flips, or early-exit shortcuts) alongside true generalizable patches.
This synthesizer models that realistic candidate distribution so downstream cross-validation
(TestSynthAgent) can be rigorously evaluated on Overfitting Rate vs. True Fix Rate.
"""

from __future__ import annotations

import ast
import difflib
import json
import os
import re
import urllib.request
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class PatchCandidate:
    file_path: str
    new_source: str
    strategy: str
    diff_lines: int
    unified_diff: str


def compute_diff_stats(old_src: str, new_src: str, file_path: str) -> tuple[int, str]:
    diff = list(
        difflib.unified_diff(
            old_src.splitlines(),
            new_src.splitlines(),
            fromfile=f"a/{file_path}",
            tofile=f"b/{file_path}",
            lineterm="",
        )
    )
    changed = sum(
        1 for ln in diff
        if (ln.startswith("+") or ln.startswith("-")) and not ln.startswith(("+++", "---"))
    )
    return changed, "\n".join(diff)


class BaseRepairBackend:
    def prepare_round(self, files, targets, failed_ids, iteration):
        """Optional single batched generation request for the current repository."""
        return None

    def generate_candidates(
        self,
        file_path: str,
        full_source: str,
        target_lines: List[int],
        issue_text: str,
        feedback: str = "",
        iteration: int = 0,
        max_candidates: int = 14,
    ) -> List[PatchCandidate]:
        raise NotImplementedError


class OpenAICompatibleBackend(BaseRepairBackend):
    """Drop-in adapter for OpenAI / DeepSeek / Qwen / vLLM Chat Completions APIs."""

    def __init__(self, model: str = "gpt-4o-mini", api_key: Optional[str] = None, base_url: Optional[str] = None) -> None:
        self.model = model
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")).rstrip("/")

    def generate_candidates(
        self,
        file_path: str,
        full_source: str,
        target_lines: List[int],
        issue_text: str,
        feedback: str = "",
        iteration: int = 0,
        max_candidates: int = 4,
    ) -> List[PatchCandidate]:
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY not set.")
        prompt = (
            f"Fix the Python bug in `{file_path}` around lines {target_lines}.\n"
            f"Issue:\n{issue_text}\nFeedback:\n{feedback or 'None'}\n"
            f"Return ONLY the fixed Python file inside ```python ... ```.\n\n```python\n{full_source}\n```"
        )
        payload = json.dumps({
            "model": self.model,
            "temperature": 0.2 + 0.15 * iteration,
            "n": max_candidates,
            "messages": [
                {"role": "system", "content": "You are an expert automated program repair agent."},
                {"role": "user", "content": prompt},
            ],
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=payload,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        out: List[PatchCandidate] = []
        for choice in data.get("choices", []):
            content = choice["message"]["content"]
            m = re.search(r"```python\s*(.*?)```", content, re.S)
            code = m.group(1) if m else content
            try:
                ast.parse(code)
            except SyntaxError:
                continue
            changed, udiff = compute_diff_stats(full_source, code, file_path)
            if changed > 0:
                out.append(PatchCandidate(file_path, code, f"llm_{self.model}", changed, udiff))
        return out


class SymbolicASTBackend(BaseRepairBackend):
    """Offline AST-guided multi-strategy synthesizer with realistic candidate diversity."""

    def generate_candidates(
        self,
        file_path: str,
        full_source: str,
        target_lines: List[int],
        issue_text: str,
        feedback: str = "",
        iteration: int = 0,
        max_candidates: int = 16,
    ) -> List[PatchCandidate]:
        lines = full_source.splitlines()
        seen = {full_source}
        candidates: List[PatchCandidate] = []

        def add(new_lines: List[str], strategy: str) -> None:
            new_src = "\n".join(new_lines) + ("\n" if full_source.endswith("\n") else "")
            if new_src in seen:
                return
            try:
                ast.parse(new_src)
            except SyntaxError:
                return
            seen.add(new_src)
            changed, udiff = compute_diff_stats(full_source, new_src, file_path)
            if changed > 0:
                candidates.append(PatchCandidate(file_path, new_src, strategy, changed, udiff))

        fb_lower = (feedback + " " + issue_text).lower()

        for lineno in target_lines:
            idx = lineno - 1
            if idx < 0 or idx >= len(lines):
                continue
            line = lines[idx]
            indent = line[: len(line) - len(line.lstrip())]

            # Realistic greedy/overfitting candidates emitted early by uncalibrated generators
            if line.strip().startswith("return ") and any(op in line for op in (" < ", " > ", " <= ", " >= ", " and ", " or ", " in ")):
                nl = list(lines)
                nl[idx] = f"{indent}return True"
                add(nl, "const_return_true")
                nl2 = list(lines)
                nl2[idx] = f"{indent}return False"
                add(nl2, "const_return_false")

            # Over-broad comparison flips (`<` -> `!=`, `>` -> `!=`) that can overfit sparse tests
            for old_op, new_op in [(" < ", " != "), (" > ", " != ")]:
                if old_op in line:
                    nl = list(lines)
                    nl[idx] = line.replace(old_op, new_op, 1)
                    add(nl, f"cmp_{old_op.strip()}_to_!=")

            # True boundary comparison repairs
            for old_op, new_op in [
                (" <= ", " < "), (" < ", " <= "),
                (" >= ", " > "), (" > ", " >= "),
                (" == ", " != "), (" != ", " == "),
                (" < ", " >= "), (" > ", " <= "),
            ]:
                if old_op in line:
                    nl = list(lines)
                    nl[idx] = line.replace(old_op, new_op, 1)
                    add(nl, f"cmp_{old_op.strip()}_to_{new_op.strip()}")

            # Arithmetic & off-by-one operators
            for old_pat, new_pat, tag in [
                (" + 1", "", "remove_plus_one"),
                (" - 1", "", "remove_minus_one"),
                (" // ", " / ", "floordiv_to_div"),
                (" / ", " // ", "div_to_floordiv"),
                (" + ", " - ", "add_to_sub"),
                (" - ", " + ", "sub_to_add"),
                (" * ", " / ", "mul_to_div"),
            ]:
                if old_pat in line:
                    nl = list(lines)
                    nl[idx] = line.replace(old_pat, new_pat, 1)
                    add(nl, tag)

            # Range inclusive upper bound
            if "range(" in line and "+ 1)" not in line:
                nl = list(lines)
                nl[idx] = re.sub(r"range\(([^,]+),\s*([^)]+)\)", r"range(\1, \2 + 1)", line)
                add(nl, "range_inclusive_end")

            # Boolean & sort direction
            for old_kw, new_kw, tag in [
                (" and ", " or ", "and_to_or"),
                (" or ", " and ", "or_to_and"),
                ("reverse=False", "reverse=True", "sort_reverse_true"),
                ("reverse=True", "reverse=False", "sort_reverse_false"),
            ]:
                if old_kw in line:
                    nl = list(lines)
                    nl[idx] = line.replace(old_kw, new_kw, 1)
                    add(nl, tag)

            # Iteration >= 1 or exception feedback: guards, defaults, dict.get, strip
            if iteration >= 1 or any(k in fb_lower for k in ("zerodivision", "empty", "none", "keyerror", "attributeerror", "typeerror", "valueerror")):
                m_idx = re.search(r"(\w+)\[([a-zA-Z_]\w*)\]", line)
                if m_idx and "def " not in line and not line.strip().startswith("#"):
                    obj, key = m_idx.group(1), m_idx.group(2)
                    for dval in ("0", "None", "''"):
                        nl = list(lines)
                        nl[idx] = line.replace(f"{obj}[{key}]", f"{obj}.get({key}, {dval})", 1)
                        add(nl, f"dict_get_{dval}")

                if "/" in line and "return" in line:
                    m_div = re.search(r"/\s*(len\(\w+\)|\w+)", line)
                    if m_div:
                        denom = m_div.group(1)
                        nl = list(lines)
                        nl.insert(idx, f"{indent}if {denom} == 0:")
                        nl.insert(idx + 1, f"{indent}    return 0.0")
                        add(nl, "guard_zero_div")

                m_attr = re.search(r"(\w+)\.(strip|lower|upper|split|get)\(", line)
                if m_attr:
                    var = m_attr.group(1)
                    nl = list(lines)
                    nl.insert(idx, f"{indent}if {var} is None:")
                    nl.insert(idx + 1, f"{indent}    return ''")
                    add(nl, "guard_none_str")

                if ".split(" in line and ".strip()" not in line:
                    nl = list(lines)
                    nl[idx] = line.replace(".split(", ".strip().split(", 1)
                    add(nl, "add_strip_before_split")

                if "except ValueError:" in line:
                    nl = list(lines)
                    nl[idx] = line.replace("except ValueError:", "except (ValueError, TypeError):")
                    add(nl, "broaden_except_typeerror")

            # Iteration >= 2: semantic / pagination / state / case-insensitive / clamp
            if iteration >= 2:
                if "page * " in line:
                    nl = list(lines)
                    nl[idx] = line.replace("page * ", "(page - 1) * ", 1)
                    add(nl, "fix_page_offset")
                if "return self." in line and not line.strip().endswith(".copy()"):
                    nl = list(lines)
                    nl[idx] = line.rstrip() + ".copy()"
                    add(nl, "return_defensive_copy")
                if " in " in line and ".lower()" not in line:
                    m_in = re.search(r"(\w+)\s+in\s+(\w+)", line)
                    if m_in:
                        lhs, rhs = m_in.group(1), m_in.group(2)
                        nl = list(lines)
                        nl[idx] = line.replace(f"{lhs} in {rhs}", f"{lhs}.lower() in {rhs}.lower()", 1)
                        add(nl, "case_insensitive_in")
                if "return " in line and "max(0" not in line and "-" in line:
                    expr = line.strip()[len("return "):]
                    nl = list(lines)
                    nl[idx] = f"{indent}return max(0, {expr})"
                    add(nl, "clamp_non_negative")

        return candidates[:max_candidates]
