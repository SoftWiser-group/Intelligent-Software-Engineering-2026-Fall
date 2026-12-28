"""Small helpers shared by the connection managers."""
import sys
from contextlib import suppress


def driver_info(creator):
    factory = getattr(creator, 'connect', creator)
    if not callable(factory):
        raise TypeError('creator must provide connect() or be callable')
    module = sys.modules.get(getattr(factory, '__module__', ''))
    driver = getattr(creator, 'dbapi', None)
    if driver is None:
        driver = creator if hasattr(creator, 'connect') else module
    level = getattr(creator, 'threadsafety', getattr(driver, 'threadsafety', 1))
    return factory, driver, level


def failure_types(driver, failures):
    if failures is None:
        names = ('OperationalError', 'InterfaceError', 'InternalError')
        failures = tuple(getattr(driver, n) for n in names if hasattr(driver, n))
    elif isinstance(failures, type):
        failures = (failures,)
    else:
        failures = tuple(failures)
    if any(not isinstance(f, type) or not issubclass(f, Exception) for f in failures):
        raise TypeError('failures must contain exception classes')
    return failures


def limit(value, name):
    if value is None:
        return 0
    if not isinstance(value, int) or value < 0:
        raise ValueError(f'{name} must be a non-negative integer')
    return value


def discard(resource):
    if resource is not None:
        with suppress(Exception):
            resource.close()


class ForwardAttributes:
    """Forward driver attributes while keeping wrapper bookkeeping private."""

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        return getattr(self._target(), name)

    def __setattr__(self, name, value):
        if name.startswith('_'):
            object.__setattr__(self, name, value)
        else:
            setattr(self._target(), name, value)
