"""Exceptions raised by Box containers."""


class BoxError(Exception):
    """Base class for Box errors."""


class BoxKeyError(BoxError, KeyError, AttributeError):
    """Missing key, also recognized by getattr and hasattr."""

    def __init__(self, key):
        self.key = key
        super().__init__(key)


class BoxTypeError(BoxError, TypeError):
    """Invalid value type or failed recast."""


class BoxValueError(BoxError, ValueError):
    """Invalid option or conflicting alias."""


class BoxWarning(UserWarning):
    """A nonfatal conversion conflict."""
