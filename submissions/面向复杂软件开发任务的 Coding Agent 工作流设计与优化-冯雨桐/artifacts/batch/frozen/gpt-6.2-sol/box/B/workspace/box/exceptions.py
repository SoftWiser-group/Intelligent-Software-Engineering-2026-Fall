"""Exceptions raised by Box containers and converters."""


class BoxError(Exception):
    """Base exception for Box operations."""


class BoxKeyError(BoxError, KeyError, AttributeError):
    """A missing or ambiguous key, catchable as KeyError or AttributeError."""

    def __init__(self, key, message=None):
        self.key = key
        super().__init__(key if message is None else message)


class BoxTypeError(BoxError, TypeError):
    """An unsupported type or a failed value conversion."""


class BoxValueError(BoxError, ValueError):
    """An invalid value or option."""


class BoxWarning(UserWarning):
    """A warning about an ambiguous or otherwise unusual Box operation."""
