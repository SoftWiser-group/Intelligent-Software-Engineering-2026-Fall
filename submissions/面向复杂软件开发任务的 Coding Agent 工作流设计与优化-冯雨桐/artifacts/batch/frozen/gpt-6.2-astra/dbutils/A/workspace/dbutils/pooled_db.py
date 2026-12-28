"""Condition-protected pool of stable DB-API connections."""
from threading import Condition
from time import monotonic
from weakref import WeakSet

from ._common import ForwardAttributes, driver_info, limit
from .persistent_db import PersistentDB, local  # re-exported for convenience
from .steady_db import connect


class PooledDBError(Exception):
    """Base pool exception."""


class NotSupportedError(PooledDBError):
    """The driver does not support the requested access pattern."""


class InvalidConnectionError(PooledDBError):
    """A pool or a connection lease has been closed."""


class TooManyConnectionsError(PooledDBError):
    """All available connections are in use."""


class SharedDBConnection:
    """A physical connection and its active lease count."""

    def __init__(self, con):
        self.con = con
        self.shared = 1

    def share(self):
        self.shared += 1

    def unshare(self):
        self.shared -= 1

    def __lt__(self, other):
        return (self.con._transaction, self.shared) < (other.con._transaction, other.shared)


class PooledDedicatedDBConnection(ForwardAttributes):
    def __init__(self, pool, con):
        self._pool = pool
        self._con = con
        self._record = None
        self._cursors = WeakSet()

    def _target(self):
        if self._con is None:
            raise InvalidConnectionError('Connection has been returned to the pool')
        return self._con

    def cursor(self, *args, **kwargs):
        with self._pool._lock:
            cursor = self._target().cursor(*args, **kwargs)
            cursor._lease = self
            self._cursors.add(cursor)
            return cursor

    def begin(self, *args, **kwargs):
        with self._pool._lock:
            if self._record and self._record.shared > 1:
                raise NotSupportedError('A transaction requires exclusive use of a connection')
            return self._target().begin(*args, **kwargs)

    def _finish(self, method):
        with self._pool._lock:
            try:
                return getattr(self._target(), method)()
            finally:
                self._pool._lock.notify_all()

    def commit(self):
        return self._finish('commit')

    def rollback(self):
        return self._finish('rollback')

    def end(self):
        return self._finish('end')

    def close(self):
        with self._pool._lock:
            if self._con is None:
                return
            for cursor in list(self._cursors):
                cursor.close()
            con, self._con = self._con, None
            if self._record is None:
                self._pool.cache(con)
            else:
                self._pool.unshare(self._record)
                self._record = None

    def __enter__(self):
        self._target()
        return self

    def __exit__(self, *exc_info):
        self.close()

    def __del__(self):
        if getattr(self, '_con', None) is not None:
            self.close()


class PooledSharedDBConnection(PooledDedicatedDBConnection):
    def __init__(self, pool, record):
        super().__init__(pool, record.con)
        self._record = self._shared_con = record


class PooledDB:
    def __init__(self, creator, mincached=0, maxcached=0, maxshared=0,
                 maxconnections=0, blocking=False, maxusage=0, setsession=None,
                 reset=True, failures=None, ping=1, *args, **kwargs):
        self._creator = creator
        level = driver_info(creator)[2]
        if not level:
            raise NotSupportedError('Database module is not thread-safe')
        self._mincached = limit(mincached, 'mincached')
        self._maxcached = limit(maxcached, 'maxcached')
        if self._maxcached:
            self._maxcached = max(self._mincached, self._maxcached)
        self._maxshared = limit(maxshared, 'maxshared') if level > 1 else 0
        self._maxconnections = limit(maxconnections, 'maxconnections')
        if self._maxconnections:
            if self._mincached > self._maxconnections:
                raise ValueError('mincached exceeds maxconnections')
            self._maxshared = min(self._maxshared, self._maxconnections)
            self._maxcached = min(self._maxcached, self._maxconnections)
        self._blocking = blocking
        self._reset = reset
        self._options = (maxusage, tuple(setsession or ()), failures, ping, True)
        self._args, self._kwargs = args, kwargs
        self._idle_cache = []
        self._shared_cache = []
        self._connections = 0  # checked-out physical connections
        self._closed = False
        self._lock = Condition()
        self._lifo = False
        self._acquisition_timeout = None
        try:
            for _ in range(self._mincached):
                self._idle_cache.append(self.steady_connection())
        except BaseException:
            self.close()
            raise

    def steady_connection(self):
        usage, sql, failures, ping, closeable = self._options
        return connect(self._creator, usage, sql, failures, closeable,
                       *self._args, ping=ping, **self._kwargs)

    def _free_slot(self):
        return not self._maxconnections or self._connections < self._maxconnections

    def _try_acquire(self, shareable):
        share = shareable and self._maxshared
        if share and (len(self._shared_cache) >= self._maxshared or not self._free_slot()):
            record = min(self._shared_cache, default=None)
            if record is not None and not record.con._transaction:
                record.con._ping_check(1)
                record.share()
                return PooledSharedDBConnection(self, record)
            return None
        if not self._free_slot():
            return None
        if self._idle_cache:
            con = self._idle_cache.pop(-1 if self._lifo else 0)
            try:
                con._ping_check(1)
            except BaseException:
                con.close()
                raise
        else:
            con = self.steady_connection()
        self._connections += 1
        if share:
            record = SharedDBConnection(con)
            self._shared_cache.append(record)
            return PooledSharedDBConnection(self, record)
        return PooledDedicatedDBConnection(self, con)

    def _wait(self, deadline):
        if not self._blocking:
            raise TooManyConnectionsError('Connection limit reached')
        remaining = None if deadline is None else deadline - monotonic()
        if remaining is not None and remaining <= 0:
            raise TooManyConnectionsError('Connection acquisition timed out')
        self._lock.wait(remaining)

    def connection(self, shareable=True):
        deadline = self._acquisition_timeout
        if deadline is not None:
            deadline += monotonic()
        with self._lock:
            while not self._closed:
                lease = self._try_acquire(shareable)
                if lease is not None:
                    return lease
                self._wait(deadline)
            raise InvalidConnectionError('Pool has been closed')

    def dedicated_connection(self):
        return self.connection(False)

    def cache(self, con):
        with self._lock:
            try:
                if self._closed or (self._maxcached and len(self._idle_cache) >= self._maxcached):
                    con.close()
                else:
                    try:
                        con._reset(self._reset)
                    except Exception:
                        con.close()
                    else:
                        self._idle_cache.append(con)
            finally:
                self._connections -= 1
                self._notify_return()

    def _notify_return(self):
        self._lock.notify_all()

    def unshare(self, record):
        with self._lock:
            record.unshare()
            if not record.shared:
                self._shared_cache.remove(record)
                self.cache(record.con)
            self._lock.notify_all()

    def close(self):
        """Close idle handles immediately and checked-out handles on return."""
        with self._lock:
            self._closed = True
            while self._idle_cache:
                self._idle_cache.pop().close()
            self._lock.notify_all()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()
