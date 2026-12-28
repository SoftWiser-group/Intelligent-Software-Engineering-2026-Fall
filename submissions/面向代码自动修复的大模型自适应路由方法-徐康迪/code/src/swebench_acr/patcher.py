"""Multi-file SEARCH/REPLACE & Unified-Diff parser, fuzzy applier, and syntax verifier."""

from __future__ import annotations

import ast
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class SearchReplaceBlock:
    file_path: str
    search_text: str
    replace_text: str


@dataclass
class PatchApplyResult:
    applied_ok: bool
    syntax_ok: bool
    patch_apply_failed: int
    syntax_error: int
    modified_files: list[str] = field(default_factory=list)
    hunks_count: int = 0
    added_lines: int = 0
    deleted_lines: int = 0
    git_diff: str = ""
    error_message: str = ""

    def to_meta_dict(self) -> dict[str, Any]:
        return {
            "applied_ok": self.applied_ok,
            "syntax_ok": self.syntax_ok,
            "patch_apply_failed": self.patch_apply_failed,
            "syntax_error": self.syntax_error,
            "modified_files": list(self.modified_files),
            "files_touched_count": len(self.modified_files),
            "hunks_count": self.hunks_count,
            "added_lines": self.added_lines,
            "deleted_lines": self.deleted_lines,
            "diff_lines_total": self.added_lines + self.deleted_lines,
            "patch_error_message": self.error_message,
        }


# Supports:
#   ### FILE: path/to/file.py
#   <<<<<<< SEARCH
#   ...
#   =======
#   ...
#   >>>>>>> REPLACE
# Also tolerates optional markdown fences around or inside headers.
_FILE_HEADER_RE = re.compile(
    r"^(?:#{1,4}\s*FILE\s*:\s*|FILE\s*:\s*|\*\*FILE\*\*\s*:\s*)(`?)([^\s`]+)\1\s*$",
    re.IGNORECASE,
)
_FENCE_PATH_RE = re.compile(r"^```(?:python|py)?\s+([A-Za-z0-9_./\\-]+\.py)\s*$")
_STANDALONE_PATH_RE = re.compile(r"^`?([A-Za-z0-9_]+(?:/[A-Za-z0-9_.-]+)+\.py)`?\s*:?\s*$")


def _normalize_rel_path(raw_path: str) -> str:
    p = raw_path.strip().strip("`").strip("\"'").replace("\\", "/")
    if p.startswith("a/") or p.startswith("b/"):
        p = p[2:]
    while p.startswith("./"):
        p = p[2:]
    return p


def parse_search_replace_blocks(raw_response: str) -> list[SearchReplaceBlock]:
    """Parse all multi-file `<<<<<<< SEARCH ... ======= ... >>>>>>> REPLACE` blocks."""
    if not raw_response:
        return []

    text = raw_response.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")

    blocks: list[SearchReplaceBlock] = []
    current_file: str | None = None
    idx = 0
    n = len(lines)

    while idx < n:
        line = lines[idx]
        stripped = line.strip()

        m_hdr = _FILE_HEADER_RE.match(stripped)
        if m_hdr:
            current_file = _normalize_rel_path(m_hdr.group(2))
            idx += 1
            continue

        m_fence = _FENCE_PATH_RE.match(stripped)
        if m_fence:
            current_file = _normalize_rel_path(m_fence.group(1))
            idx += 1
            continue

        m_path = _STANDALONE_PATH_RE.match(stripped)
        if m_path:
            current_file = _normalize_rel_path(m_path.group(1))
            idx += 1
            continue

        if stripped.startswith("<<<<<<< SEARCH"):
            # Look back 1-3 lines if current_file wasn't set yet
            if not current_file:
                for back in range(1, min(4, idx + 1)):
                    cand = lines[idx - back].strip()
                    for rx in (_FILE_HEADER_RE, _FENCE_PATH_RE, _STANDALONE_PATH_RE):
                        m = rx.match(cand)
                        if m:
                            current_file = _normalize_rel_path(m.group(m.lastindex or 1))
                            break
                    if current_file:
                        break

            idx += 1
            search_lines: list[str] = []
            while idx < n and not lines[idx].strip().startswith("======="):
                search_lines.append(lines[idx])
                idx += 1
            if idx >= n:
                break  # Unclosed SEARCH block

            idx += 1  # skip =======
            replace_lines: list[str] = []
            while idx < n and not lines[idx].strip().startswith(">>>>>>>"):
                replace_lines.append(lines[idx])
                idx += 1
            if idx < n:
                idx += 1  # skip >>>>>>> REPLACE

            if current_file:
                blocks.append(
                    SearchReplaceBlock(
                        file_path=current_file,
                        search_text="\n".join(search_lines),
                        replace_text="\n".join(replace_lines),
                    )
                )
            continue

        idx += 1

    return blocks


def _extract_unified_diff_fallback(raw_response: str) -> str:
    """Fallback extractor if an LLM emitted a unified diff instead of SEARCH/REPLACE."""
    if not raw_response:
        return ""
    text = raw_response.replace("\r\n", "\n").replace("\r", "\n")
    diff_fence = re.findall(r"```(?:diff|patch)\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if diff_fence:
        cand = "\n".join(d.strip("\n") for d in diff_fence if "--- " in d and "+++ " in d)
        if cand:
            return cand + "\n"
    if "diff --git " in text or ("--- a/" in text and "+++ b/" in text):
        m = re.search(r"(^(?:diff --git |--- a/).*)", text, flags=re.MULTILINE | re.DOTALL)
        if m:
            raw_diff = m.group(1).split("```")[0].rstrip() + "\n"
            return raw_diff
    return ""


def _apply_single_block(content: str, search_text: str, replace_text: str) -> tuple[str | None, str]:
    """Apply one SEARCH/REPLACE block with exact match -> rstrip-line match -> trimmed-indent match."""
    if not search_text.strip():
        return None, "Empty SEARCH block is not allowed; include surrounding context lines."
    if search_text.strip() == replace_text.strip():
        return None, "NoOpBlockError: SEARCH and REPLACE blocks are identical; modify the target lines."

    # 1. Exact substring match
    count = content.count(search_text)
    if count == 1:
        return content.replace(search_text, replace_text, 1), ""
    if count > 1:
        # Still deterministic if we replace first or ask for disambiguation; replace first occurrence
        # only when exact, though warn if truly ambiguous tiny snippet (<2 non-empty lines).
        non_empty = [ln for ln in search_text.splitlines() if ln.strip()]
        if len(non_empty) >= 2:
            return content.replace(search_text, replace_text, 1), ""
        return None, f"Ambiguous 1-line SEARCH block matched {count} times; add 2-3 context lines."

    # 2. Line-by-line match ignoring trailing spaces on each line
    content_lines = content.split("\n")
    search_lines = search_text.split("\n")
    # Strip leading/trailing completely blank lines in search_lines if LLM padded block
    while search_lines and not search_lines[0].strip():
        search_lines.pop(0)
    while search_lines and not search_lines[-1].strip():
        search_lines.pop()
    if not search_lines:
        return None, "Empty SEARCH block after stripping blank lines."

    norm_content = [ln.rstrip() for ln in content_lines]
    norm_search = [ln.rstrip() for ln in search_lines]
    m_len = len(norm_search)

    matches: list[int] = []
    for i in range(len(norm_content) - m_len + 1):
        if norm_content[i : i + m_len] == norm_search:
            matches.append(i)

    if len(matches) == 1:
        i = matches[0]
        rep_lines = replace_text.split("\n")
        new_lines = content_lines[:i] + rep_lines + content_lines[i + m_len :]
        return "\n".join(new_lines), ""
    if len(matches) > 1 and len([ln for ln in norm_search if ln.strip()]) >= 2:
        i = matches[0]
        rep_lines = replace_text.split("\n")
        new_lines = content_lines[:i] + rep_lines + content_lines[i + m_len :]
        return "\n".join(new_lines), ""

    # 3. Whitespace-normalized match preserving relative indentation shift
    strip_content = [ln.strip() for ln in content_lines]
    strip_search = [ln.strip() for ln in search_lines]
    strip_matches: list[int] = []
    for i in range(len(strip_content) - m_len + 1):
        if strip_content[i : i + m_len] == strip_search:
            strip_matches.append(i)

    if len(strip_matches) == 1:
        i = strip_matches[0]
        # Compute indentation delta on first non-empty line
        orig_first = next((content_lines[i + k] for k in range(m_len) if content_lines[i + k].strip()), "")
        srch_first = next((search_lines[k] for k in range(m_len) if search_lines[k].strip()), "")
        orig_indent = len(orig_first) - len(orig_first.lstrip(" "))
        srch_indent = len(srch_first) - len(srch_first.lstrip(" "))
        delta = orig_indent - srch_indent

        rep_lines_raw = replace_text.split("\n")
        adjusted_rep: list[str] = []
        for rl in rep_lines_raw:
            if not rl.strip():
                adjusted_rep.append("")
            elif delta > 0:
                adjusted_rep.append((" " * delta) + rl)
            elif delta < 0:
                rem = min(-delta, len(rl) - len(rl.lstrip(" ")))
                adjusted_rep.append(rl[rem:])
            else:
                adjusted_rep.append(rl)
        new_lines = content_lines[:i] + adjusted_rep + content_lines[i + m_len :]
        return "\n".join(new_lines), ""

    # Build a helpful diagnostic snippet around the closest anchor line
    anchor = next((ln.strip() for ln in search_lines if len(ln.strip()) >= 8), search_lines[0].strip())
    near_hint = ""
    if anchor:
        for idx_c, cl in enumerate(content_lines):
            if anchor[:24] in cl:
                lo = max(0, idx_c - 3)
                hi = min(len(content_lines), idx_c + 6)
                snippet = "\n".join(f"{ln_no + 1}: {content_lines[ln_no]}" for ln_no in range(lo, hi))
                near_hint = f"\nNearest lines in file around line {idx_c + 1}:\n{snippet}"
                break
    return None, f"SEARCH block did not match target file content.{near_hint}"


def compute_git_diff_stats(worktree_dir: Path) -> tuple[str, list[str], int, int, int]:
    """Return `(git_diff, modified_files, hunks_count, added_lines, deleted_lines)`."""
    proc = subprocess.run(
        ["git", "diff", "--no-color"],
        cwd=str(worktree_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )
    diff_text = proc.stdout or ""
    if not diff_text.strip():
        return "", [], 0, 0, 0

    mod_files: list[str] = []
    hunks = 0
    added = 0
    deleted = 0
    for ln in diff_text.splitlines():
        if ln.startswith("diff --git "):
            m = re.search(r" b/(\S+)$", ln)
            if m:
                fp = m.group(1)
                if fp not in mod_files:
                    mod_files.append(fp)
        elif ln.startswith("@@ "):
            hunks += 1
        elif ln.startswith("+") and not ln.startswith("+++"):
            added += 1
        elif ln.startswith("-") and not ln.startswith("---"):
            deleted += 1
    return diff_text, mod_files, hunks, added, deleted


def apply_llm_patch_to_worktree(raw_response: str, worktree_dir: Path) -> PatchApplyResult:
    """Parse LLM response (SEARCH/REPLACE or fallback unified diff), apply to `worktree_dir`, and AST-check."""
    blocks = parse_search_replace_blocks(raw_response)

    if blocks:
        errors: list[str] = []
        applied_any = False
        file_buffers: dict[str, str] = {}
        file_newlines: dict[str, str] = {}

        for blk_idx, blk in enumerate(blocks, start=1):
            rel_path = _normalize_rel_path(blk.file_path)
            abs_path = (worktree_dir / rel_path).resolve()
            try:
                abs_path.relative_to(worktree_dir.resolve())
            except ValueError:
                errors.append(f"Block #{blk_idx}: Illegal path traversal '{rel_path}'.")
                continue

            if not abs_path.exists() or not abs_path.is_file():
                errors.append(f"Block #{blk_idx}: Target file '{rel_path}' does not exist in repository.")
                continue

            if rel_path not in file_buffers:
                raw_bytes = abs_path.read_bytes()
                file_newlines[rel_path] = "\r\n" if b"\r\n" in raw_bytes else "\n"
                file_buffers[rel_path] = raw_bytes.decode("utf-8", errors="replace").replace("\r\n", "\n")

            updated, err = _apply_single_block(file_buffers[rel_path], blk.search_text, blk.replace_text)
            if updated is None:
                errors.append(f"Block #{blk_idx} in '{rel_path}': {err}")
            else:
                file_buffers[rel_path] = updated
                applied_any = True

        if errors:
            # Do not commit partial broken edits when a block failed cleanly; report exact mismatch
            return PatchApplyResult(
                applied_ok=False,
                syntax_ok=False,
                patch_apply_failed=1,
                syntax_error=0,
                error_message="PatchApplyError:\n" + "\n".join(errors)[:1400],
            )

        if not applied_any:
            return PatchApplyResult(
                applied_ok=False,
                syntax_ok=False,
                patch_apply_failed=1,
                syntax_error=0,
                error_message="PatchApplyError: No valid edits were applied.",
            )

        # Write updated buffers back preserving original newline convention
        for rel_path, buf in file_buffers.items():
            nl = file_newlines.get(rel_path, "\n")
            out_bytes = (buf.replace("\n", nl) if nl == "\r\n" else buf).encode("utf-8")
            (worktree_dir / rel_path).write_bytes(out_bytes)

    else:
        # Fallback: try unified diff via `git apply`
        udiff = _extract_unified_diff_fallback(raw_response)
        if not udiff:
            return PatchApplyResult(
                applied_ok=False,
                syntax_ok=False,
                patch_apply_failed=1,
                syntax_error=0,
                error_message=(
                    "PatchFormatError: No `### FILE: <path>` + `<<<<<<< SEARCH ... ======= ... >>>>>>> REPLACE` "
                    "blocks found in model response."
                ),
            )
        patch_tmp = worktree_dir / "_acr_tmp_candidate.patch"
        try:
            patch_tmp.write_bytes(udiff.encode("utf-8"))
            proc = subprocess.run(
                ["git", "apply", "--whitespace=nowarn", str(patch_tmp)],
                cwd=str(worktree_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=20,
                check=False,
            )
            if proc.returncode != 0:
                return PatchApplyResult(
                    applied_ok=False,
                    syntax_ok=False,
                    patch_apply_failed=1,
                    syntax_error=0,
                    error_message=f"GitApplyError: {(proc.stderr or proc.stdout).strip()[:1200]}",
                )
        finally:
            patch_tmp.unlink(missing_ok=True)

    diff_text, mod_files, hunks, added, deleted = compute_git_diff_stats(worktree_dir)
    if not diff_text.strip():
        return PatchApplyResult(
            applied_ok=False,
            syntax_ok=True,
            patch_apply_failed=1,
            syntax_error=0,
            error_message="NoOpPatchError: SEARCH and REPLACE blocks were identical; 0 lines changed in git diff.",
        )

    # Syntax check all modified Python files
    syntax_errs: list[str] = []
    for rel_path in mod_files:
        if rel_path.endswith(".py"):
            fpath = worktree_dir / rel_path
            if fpath.exists():
                src = fpath.read_text(encoding="utf-8", errors="replace")
                try:
                    ast.parse(src, filename=rel_path)
                except SyntaxError as exc:
                    syntax_errs.append(f"SyntaxError in {rel_path} line {exc.lineno}: {exc.msg}\n{exc.text or ''}")

    if syntax_errs:
        return PatchApplyResult(
            applied_ok=True,
            syntax_ok=False,
            patch_apply_failed=0,
            syntax_error=1,
            modified_files=mod_files,
            hunks_count=hunks,
            added_lines=added,
            deleted_lines=deleted,
            git_diff=diff_text,
            error_message="\n".join(syntax_errs)[:1400],
        )

    return PatchApplyResult(
        applied_ok=True,
        syntax_ok=True,
        patch_apply_failed=0,
        syntax_error=0,
        modified_files=mod_files,
        hunks_count=hunks,
        added_lines=added,
        deleted_lines=deleted,
        git_diff=diff_text,
        error_message="",
    )
