"""Exceptions raised by the Box containers and codecs."""


class BoxError(Exception):
    """Base class for a Box operation error."""


class BoxKeyError(BoxError, KeyError, AttributeError):
    """A missing item, also recognized by getattr and hasattr."""

    def __init__(self, key):
        self.key = key
        super().__init__(key)


class BoxTypeError(BoxError, TypeError):
    """An incompatible value or container type."""


class BoxValueError(BoxError, ValueError):
    """Invalid configuration or data."""


class BoxWarning(UserWarning):
    """Two keys have the same attribute spelling."""
