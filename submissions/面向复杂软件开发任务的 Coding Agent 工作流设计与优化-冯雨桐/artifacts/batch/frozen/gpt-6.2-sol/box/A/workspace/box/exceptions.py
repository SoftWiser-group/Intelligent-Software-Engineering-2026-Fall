"""Exceptions raised by Box containers and converters."""


class BoxError(Exception):
    """Base exception for Box operations."""


class BoxKeyError(BoxError, KeyError, AttributeError):
    """A lookup failed through subscription or attribute access."""

    @property
    def key(self):
        return self.args[0] if self.args else None


class BoxTypeError(BoxError, TypeError):
    """A value has an incompatible type or could not be converted."""


class BoxValueError(BoxError, ValueError):
    """A value or option is invalid."""


class BoxWarning(UserWarning):
    """A Box operation encountered an ambiguous configuration."""


def _exception_cause(error):
    return error
