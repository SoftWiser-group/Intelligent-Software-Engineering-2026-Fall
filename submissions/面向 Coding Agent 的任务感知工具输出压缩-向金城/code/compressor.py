"""Extract complete assertion records from pytest -q --tb=short output."""

from dataclasses import dataclass
from functools import cache
import re

METHODS = ("raw", "clean", "fixed", "task", "task_or_fixed")
DEFAULT_CAP = 80
FRAME = re.compile(r"^.+?\.py:\d+: in (?P<name>test_\w+)$")
SUMMARY = re.compile(r"^(\d+) failed\b")
ASSERTION = re.compile(r"^E\s+assert\b")


@cache
def _encoding():
    # Loading a vocabulary may need the network. Do not load it for --help or parsing.
    import tiktoken

    return tiktoken.get_encoding("o200k_base")


def tokens(text: str) -> int:
    return len(_encoding().encode_ordinary(text))


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower())) - {"test"}


@dataclass
class Decision:
    """Diagnostics belong to the caller. Only message goes to the agent."""

    message: str
    selected: list[int]
    reason: str
    next_size: int | None = None


@dataclass
class FailureLog:
    raw: str
    blocks: list[str]
    names: list[str]
    rc: int = 1

    @classmethod
    def parse(cls, raw: str, rc: int):
        """Conservatively reject incomplete, ambiguous or unsupported tracebacks."""
        text = raw.replace("\r\n", "\n").rstrip()
        fallback = cls(text, [], [], rc)
        lines = text.split("\n")
        summary = SUMMARY.match(lines[-1])
        if rc != 1 or not summary or re.search(r"\b[1-9]\d* errors?\b", lines[-1]):
            return fallback
        if re.search(r"^-+ Captured |^=+ (?:ERRORS|warnings summary) ", text, re.M):
            return fallback
        names, blocks = [], []
        for i, line in enumerate(lines):
            frame = FRAME.fullmatch(line)
            if not frame:
                continue
            end = i + 1
            while end < len(lines) and lines[end].startswith((" ", "E ")):
                end += 1
            body = lines[i + 1 : end]
            # Do not silently turn a multi-frame error into a short assertion.
            if not body or not body[0].strip().startswith("assert "):
                return fallback
            if not any(ASSERTION.match(s) for s in body):
                return fallback
            if end < len(lines) - 1 and not lines[end].startswith(("___", "===", "FAILED ")):
                return fallback
            names.append(frame["name"])
            blocks.append("\n".join(lines[i:end]).rstrip())
        if not blocks or len(blocks) != int(summary[1]) or len(set(names)) != len(names):
            return fallback
        # A truncated or reordered summary makes cached IDs ambiguous.
        failed = [s for s in lines if s.startswith("FAILED ")]
        if failed and (
            len(failed) != len(names)
            or any(
                not re.search(r"::" + re.escape(name) + r"(?:\s|$)", row)
                for row, name in zip(failed, names)
            )
        ):
            return fallback
        return cls(text, blocks, names, rc)

    def full(self) -> str:
        return f"exit={self.rc}\n" + self.raw

    def read(self, number: int) -> str:
        """One-based index, scoped to this pytest run."""
        if not 1 <= number <= len(self.blocks):
            raise ValueError(f"Unknown record {number}. Available records: {len(self.blocks)}.")
        return f"[{number}] " + self.blocks[number - 1]

    def show(self, selected: list[int]) -> str:
        if not self.blocks:
            return self.full()
        chosen = set(selected)
        if len(chosen) != len(selected):
            raise ValueError("Duplicate record ID.")
        hidden = [f"[{i}] {name}" for i, name in enumerate(self.names, 1) if i not in chosen]
        msg = f"exit={self.rc}   {len(self.blocks)} failed\n"
        msg += "\n\n".join(self.read(i) for i in selected)
        if hidden:
            msg += "\n\nread: " + " ".join(hidden)
        return msg

    def scores(self, task: str) -> dict[int, int]:
        query = words(task)
        return {i: len(query & words(name)) for i, name in enumerate(self.names, 1)}

    def decide(self, task: str, cap: int = DEFAULT_CAP, method: str = "task") -> Decision:
        """Greedy prefix of a stable ranking, measuring each fully rendered candidate."""
        if method not in METHODS:
            raise ValueError(f"Unknown method: {method}")
        if cap < 0:
            raise ValueError("Budget cannot be negative.")
        ids = list(range(1, len(self.blocks) + 1))
        if method == "raw":
            return Decision(self.full(), ids, "raw")
        if not ids:
            return Decision(self.full(), [], "unsupported_log")
        if method == "clean":
            return Decision(self.show(ids), ids, "clean")
        message = self.show([])
        if tokens(message) > cap:
            return Decision(self.full(), ids, "directory_too_large")

        reason = "fixed"
        if method in ("task", "task_or_fixed"):
            scores = self.scores(task)
            ranked = sorted((i for i in ids if scores[i]), key=lambda i: -scores[i])
            if ranked:
                ids, reason = ranked, "matched"
            elif method == "task":
                return Decision(message, [], "no_match")
            else:
                reason = "no_match_use_order"

        selected = []
        for i in ids:
            candidate = self.show(selected + [i])
            size = tokens(candidate)
            if size > cap:
                return Decision(message, selected, reason, next_size=size)
            message = candidate
            selected.append(i)
        return Decision(message, selected, reason)

    def select(
        self, task: str, cap: int = DEFAULT_CAP, method: str = "task"
    ) -> tuple[str, list[int]]:
        """Original agent-facing API retained for the recorded experiments."""
        result = self.decide(task, cap, method)
        return result.message, result.selected
