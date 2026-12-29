"""Budgeted observation rendering for ObsView."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from obsview import tokens as tok
from obsview.extract import extract


@dataclass
class RenderConfig:
    mode: str = "indexed"
    budget: int = 1200
    dedup: bool = True
    spill: bool = True
    spill_dir: str = ".obs"
    max_sections: int = 4


@dataclass
class ObsState:
    step: int = 0
    adaptive_seen: dict[tuple, int] = field(default_factory=dict)
    previous: tuple | None = None
    stats: list[dict] = field(default_factory=list)


def _h(text: str) -> str:
    return hashlib.md5(text.encode("utf-8", "replace")).hexdigest()[:16]


class Renderer:
    def __init__(self, config: RenderConfig | None = None, root: str | Path = "."):
        self.config = config or RenderConfig()
        self.root = Path(root)

    # ------------------------------------------------------------------ #
    def render(self, command: str, output: dict, state: ObsState) -> str:
        from obsview.adaptive import render_adaptive

        if self.config.mode != "indexed":
            raise ValueError("Use mode='indexed' for the ObsView renderer")
        return render_adaptive(self, command, output, state)

    def generic(self, command: str, output: dict, state: ObsState) -> tuple[str, str]:
        """Handle output without a recognized diagnostic, including normal file reads."""
        raw = output.get("output") or ""
        rc = output.get("returncode", 0)
        exc = output.get("exception_info") or ""
        if not raw.strip():
            text = f"[rc={rc} | exception] {exc}" if exc else f"[rc={rc} | no output]"
            return text, "empty"
        extraction = extract(command, raw)
        text = self._sections(extraction, rc, raw, state)
        path = self._spill(raw, state, generic=True) if self.config.spill else None
        if path and self._was_truncated(text, raw):
            text += f"\n[full log: {path} ({len(raw)}B, {tok.count(raw)} tok)]"
        return text, extraction.kind

    def _sections(self, extraction, rc: int, raw: str, state: ObsState) -> str:
        head = f"[rc={rc} | {extraction.kind} | {extraction.summary}]" if extraction.summary else f"[rc={rc} | {extraction.kind}]"
        cleaned = extraction.cleaned or raw
        if tok.count(cleaned) <= self.config.budget:
            # an observation that already fits the budget is passed through verbatim (only
            # runs of near-identical lines were collapsed): the agent usually asked for
            # exactly this slice (`sed -n`, `head`, a small `pytest`), so compressing it
            # further would only cost it another round trip.
            return head + "\n" + cleaned
        remaining = self.config.budget - tok.count(head)
        chunks: list[str] = []
        used, shown = 0, 0
        for section in sorted(extraction.sections, key=lambda s: s.priority)[: self.config.max_sections]:
            if remaining <= 20:
                break
            body = section.text
            cost = tok.count(body) + tok.count(section.title) + 4
            if cost > remaining:
                body, _ = tok.truncate_to_tokens(body, max(20, remaining - 6), keep="head")
                cost = tok.count(body) + tok.count(section.title) + 4
            if not body.strip():
                continue
            chunks.append(f"-- {section.title} --\n{body}")
            remaining -= cost
            used += cost
            shown += 1
        omitted = max(0, len(extraction.sections) - shown)
        if sum(len(c) for c in chunks) < 300 and len(cleaned) > 3000:
            # the extractor found little usable text (e.g. a compound command whose output
            # does not match the classified kind): append a head/tail slice of the cleaned
            # output so the observation never carries less information than a truncation
            body, _ = tok.truncate_to_tokens(cleaned, max(50, remaining - 10), keep="head_tail")
            chunks.append(f"-- raw head/tail --\n{body}")
        text = head + "\n" + "\n".join(chunks)
        if omitted:
            text += f"\n[+{omitted} section(s) elided]"
        return text

    def _spill(self, raw: str, state: ObsState, *, generic: bool = False) -> str | None:
        try:
            d = self.root / self.config.spill_dir
            d.mkdir(parents=True, exist_ok=True)
            path = d / f"step_{state.step:04d}.log"
            if not generic:
                path = d / f"step_{state.step:04d}_{_h(raw)[:10]}.log"
            path.write_text(raw, encoding="utf-8", errors="replace")
            return str(path.relative_to(self.root))
        except Exception:
            return None

    @staticmethod
    def _was_truncated(text: str, raw: str) -> bool:
        return len(text) + 200 < len(raw)
