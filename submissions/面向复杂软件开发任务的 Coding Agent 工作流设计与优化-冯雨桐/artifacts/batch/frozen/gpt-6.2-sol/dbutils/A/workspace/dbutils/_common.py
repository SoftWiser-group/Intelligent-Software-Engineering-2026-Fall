"""Driver discovery and connection proxy utilities."""

import sys
from functools import partial


def driver_candidates(creator=None, connection=None):
    """Yield explicit driver declarations before inferring a driver module."""
    while isinstance(creator, partial):
        yield creator
        creator = creator.func
    if creator is not None:
        yield creator
        dbapi = getattr(creator, 'dbapi', None)
        if dbapi is not None:
            if callable(dbapi) and not hasattr(dbapi, 'connect'):
                dbapi = dbapi()
            if dbapi is not None:
                yield dbapi
        owner = getattr(creator, '__self__', None)
        if owner is not None:
            yield owner
    for obj in (connection, creator):
        name = getattr(obj, '__module__', None) or type(obj).__module__
        while name:
            module = sys.modules.get(name)
            if module is not None:
                yield module
            name = name.rpartition('.')[0]


def driver_threadsafety(creator, connection=None):
    for driver in driver_candidates(creator, connection):
        value = getattr(driver, 'threadsafety', None)
        if isinstance(value, int):
            return value
    return None


def close_quietly(resource):
    try:
        resource.close()
    except Exception:
        pass


class ConnectionProxy:
    """Forward public driver attributes, including writable DB-API extensions."""

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        return getattr(self._connection(), name)

    def __setattr__(self, name, value):
        if name.startswith('_') or hasattr(type(self), name):
            object.__setattr__(self, name, value)
        else:
            setattr(self._connection(), name, value)
