"""Token counting with a deterministic fallback.

We count with tiktoken's cl100k_base when available; if the vocabulary cannot be
downloaded (offline run) we fall back to a character heuristic. Both arms of the
experiment (and all budget decisions) use the same counter, so the comparison stays
fair even in fallback mode.
"""

from __future__ import annotations

_ENCODER = None
_FALLBACK = False


def _encoder():
    global _ENCODER, _FALLBACK
    if _ENCODER is not None or _FALLBACK:
        return _ENCODER
    try:
        import tiktoken

        _ENCODER = tiktoken.get_encoding("cl100k_base")
    except Exception:
        _FALLBACK = True
    return _ENCODER


def count(text: str) -> int:
    if not text:
        return 0
    enc = _encoder()
    if enc is None:
        # ~4 chars/token for English, ~2 for CJK/code; 3.2 is a conservative middle.
        return max(1, int(len(text) / 3.2))
    return len(enc.encode(text, disallowed_special=()))


def truncate_to_tokens(text: str, budget: int, *, keep: str = "head") -> tuple[str, int]:
    """Trim text to at most ``budget`` tokens. Returns (text, dropped_tokens)."""
    total = count(text)
    if total <= budget:
        return text, 0
    enc = _encoder()
    if enc is not None:
        ids = enc.encode(text, disallowed_special=())
        if keep == "head":
            kept = enc.decode(ids[:budget])
        elif keep == "tail":
            kept = enc.decode(ids[-budget:])
        else:  # head_tail
            head, tail = int(budget * 0.6), budget - int(budget * 0.6)
            kept = enc.decode(ids[:head]) + "\n...\n" + enc.decode(ids[-tail:])
    else:
        chars = int(budget * 3.2)
        if keep == "head":
            kept = text[:chars]
        elif keep == "tail":
            kept = text[-chars:]
        else:
            h, t = int(chars * 0.6), chars - int(chars * 0.6)
            kept = text[:h] + "\n...\n" + text[-t:]
    return kept, total - count(kept)
