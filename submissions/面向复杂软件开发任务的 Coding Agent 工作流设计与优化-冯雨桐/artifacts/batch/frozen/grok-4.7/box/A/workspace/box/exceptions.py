"""Exception types raised by the Box library."""


class BoxError(Exception):
    """Base exception for all Box errors."""


class BoxKeyError(BoxError, KeyError, AttributeError):
    """Raised when a requested key or attribute does not exist."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args)
        self.key = kwargs.get("key", args[0] if args else None)

    def __str__(self):
        if self.args:
            return str(self.args[0])
        return ""


class BoxTypeError(BoxError, TypeError):
    """Raised when a value cannot be converted to the requested type."""


class BoxValueError(BoxError, ValueError):
    """Raised when a value is invalid for the requested operation."""


class BoxWarning(UserWarning):
    """Warning emitted for recoverable Box issues such as duplicate keys."""
