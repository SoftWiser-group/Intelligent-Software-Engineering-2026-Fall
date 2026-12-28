"""Exception classes for the box package."""


class BoxError(Exception):
    """Non standard dictionary exceptions"""


class BoxKeyError(BoxError, KeyError):
    """Key does not exist"""

    @property
    def key(self):
        return self.args[0] if self.args else None


class BoxTypeError(BoxError, TypeError):
    """Cannot handle that type"""


class BoxValueError(BoxError, ValueError):
    """Issue doing something with that value"""


class BoxWarning(UserWarning):
    """Box warning"""


def _exception_cause(err):
    """Return the best cause for exception chaining."""
    return err.__cause__ if err.__cause__ is not None else err
