"""Exceptions raised by :mod:`box`.

The public exception hierarchy intentionally keeps the familiar builtin
exception types in the MRO.  Existing code which catches ``KeyError``,
``TypeError`` or ``ValueError`` therefore keeps working while new code can
catch the common :class:`BoxError` base class.
"""

from __future__ import annotations


class BoxError(Exception):
    """Base class for all Box related errors."""


class BoxKeyError(BoxError, KeyError):
    """Raised when a Box key or attribute cannot be found."""

    def __init__(self, *args):
        super().__init__(*args)
        self.key = args[0] if args else None


class BoxTypeError(BoxError, TypeError):
    """Raised for invalid Box input types or failed conversions."""


class BoxValueError(BoxError, ValueError):
    """Raised for invalid Box configuration or values."""


class BoxWarning(UserWarning):
    """Warning category used for recoverable Box problems."""


__all__ = [
    "BoxError",
    "BoxKeyError",
    "BoxTypeError",
    "BoxValueError",
    "BoxWarning",
]
