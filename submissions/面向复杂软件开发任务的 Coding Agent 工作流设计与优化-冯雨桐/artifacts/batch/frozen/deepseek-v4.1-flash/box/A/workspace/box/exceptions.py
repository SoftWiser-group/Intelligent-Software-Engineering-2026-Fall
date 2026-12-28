"""Exceptions used throughout :mod:`box`.

The upstream project exposes a small hierarchy of exceptions.  Keeping the
hierarchy deliberately simple makes it possible for callers to catch either a
specific error or :class:`BoxError` and still get useful ``KeyError`` /
``TypeError`` / ``ValueError`` compatibility.
"""

from __future__ import annotations

from typing import Any, Optional


def _exception_cause(err: BaseException) -> Optional[BaseException]:
    """Return the most useful cause for an exception.

    ``raise ... from _exception_cause(err)`` is used by Box so the original
    exception remains visible without a long chain of box-internal frames.
    """

    return err.__cause__ or err


class BoxError(Exception):
    """Base exception for all Box related errors."""


class BoxKeyError(BoxError, KeyError):
    """Raised when a requested Box key does not exist.

    ``key`` is retained separately because the string representation of
    ``KeyError`` adds quotes, which is inconvenient for callers.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        key = kwargs.pop("key", args[0] if args else None)
        self.key = key
        super().__init__(*args, **kwargs)

    def __str__(self) -> str:
        if self.args:
            return str(self.args[0])
        return "Key not found"


class BoxTypeError(BoxError, TypeError):
    """Raised for invalid types supplied to Box operations."""


class BoxValueError(BoxError, ValueError):
    """Raised for invalid values supplied to Box operations."""


__all__ = [
    "BoxError",
    "BoxKeyError",
    "BoxTypeError",
    "BoxValueError",
    "_exception_cause",
]
