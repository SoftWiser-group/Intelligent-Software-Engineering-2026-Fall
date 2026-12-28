"""Bounded pool of dedicated or reference-counted shared connections."""

from threading import Condition
from time import monotonic
from weakref import WeakSet

from .persistent_db import PersistentDB, local
from .steady_db import SteadyDBCursor, _Proxy, _driver, connect


class PooledDBError(Exception):
    """Base error for pooled connections."""


class NotSupportedError(PooledDBError):
    """The driver does not support the requested threading model."""


class InvalidConnectionError(PooledDBError):
    """The lease or pool is closed."""


class TooManyConnectionsError(PooledDBError):
    """All eligible physical connections are busy."""


class SharedDBConnection:
    def __init__(self, con):
        self.con = con
        self.shared = 1

    def share(self):
        self.shared += 1

    def unshare(self):
        self.shared -= 1

    def __lt__(self, other):
        return (self.con._transaction, self.shared) < (other.con._transaction, other.shared)


class PooledDB:
    def __init__(self, creator, mincached=0, maxcached=0, maxshared=0,
                 maxconnections=0, blocking=False, maxusage=0, setsession=None,
                 reset=True, failures=None, ping=1, *args, **kwargs):
        safety = getattr(creator, 'threadsafety', getattr(_driver(creator), 'threadsafety', 1))
        if safety < 1:
            raise NotSupportedError('Database module is not thread-safe')
        self._options = (creator, maxusage, tuple(setsession or ()), failures, True) + args
        self._kwargs = dict(kwargs, ping=ping)
        self._maxconnections = maxconnections or 0
        self._maxcached = maxcached or 0
        self._maxshared = (maxshared or 0) if safety > 1 else 0
        self._mincached = mincached or 0
        if min(self._maxconnections, self._maxcached, self._maxshared, self._mincached) < 0:
            raise ValueError('Pool sizes must be nonnegative')
        if self._maxcached:
            self._maxcached = max(self._mincached, self._maxcached)
        if self._maxconnections:
            self._mincached = min(self._maxconnections, self._mincached)
        self._blocking = blocking
        self._reset = reset
        self._lock = Condition()
        self._idle_cache = []
        self._shared_cache = []
        self._connections = 0
        self._closed = False
        try:
            for _ in range(self._mincached):
                self._idle_cache.append(self.steady_connection())
        except BaseException:
            self.close()
            raise

    _connect = staticmethod(connect)

    def steady_connection(self):
        return self._connect(*self._options, **self._kwargs)

    _idle_index = 0

    def _checkout(self):
        if self._idle_cache:
            con = self._idle_cache.pop(self._idle_index)
            try:
                con._ping_check(1)
            except BaseException:
                con._close()
                raise
        else:
            con = self.steady_connection()
        self._connections += 1
        return con

    def _try_connection(self, shareable):
        """Grant a lease if possible. The caller holds the pool condition."""
        room = not self._maxconnections or self._connections < self._maxconnections
        if shareable and self._maxshared:
            if room and len(self._shared_cache) < self._maxshared:
                shared = SharedDBConnection(self._checkout())
                self._shared_cache.append(shared)
                return PooledSharedDBConnection(self, shared)
            eligible = (s for s in self._shared_cache if not s.con._transaction)
            shared = min(eligible, key=lambda s: s.shared, default=None)
            if shared is not None:
                shared.con._ping_check(1)
                shared.share()
                return PooledSharedDBConnection(self, shared)
        elif room:
            return PooledDedicatedDBConnection(self, self._checkout())
        return None

    def _acquire(self, shareable, deadline=None):
        with self._lock:
            while not self._closed:
                lease = self._try_connection(shareable)
                if lease is not None:
                    return lease
                remaining = None if deadline is None else deadline - monotonic()
                if not self._blocking or (remaining is not None and remaining <= 0):
                    raise TooManyConnectionsError('No available connection')
                self._lock.wait(remaining)
            raise InvalidConnectionError('Pool is closed')

    def connection(self, shareable=True):
        return self._acquire(shareable)

    def dedicated_connection(self):
        return self.connection(False)

    def _return_lease(self, lease):
        with self._lock:
            con, lease._con = lease._con, None
            if con is not None:
                for cursor in list(lease._cursors):
                    cursor.close()
                lease._cursors.clear()
                self._release(con, lease._shared)
                return True
            return False

    def _wake_borrowers(self):
        self._lock.notify_all()

    def _release(self, con, shared):
        with self._lock:
            if shared is not None:
                shared.unshare()
                if shared.shared:
                    return
                self._shared_cache.remove(shared)
            try:
                if self._closed or (self._maxcached and len(self._idle_cache) >= self._maxcached):
                    con._close()
                else:
                    try:
                        con._reset(self._reset)
                    except Exception:
                        con._close()
                    else:
                        self._idle_cache.append(con)
            finally:
                self._connections -= 1
                self._wake_borrowers()

    def close(self):
        with self._lock:
            self._closed = True
            while self._idle_cache:
                self._idle_cache.pop()._close()
            self._lock.notify_all()


class _PooledCursor(SteadyDBCursor):
    """Keep a temporary lease alive and synchronize cursor use with its return."""

    def __init__(self, lease, *args, **kwargs):
        self._lease = lease
        super().__init__(lease._target(), *args, **kwargs)

    def _target(self):
        if self._closed:
            raise InvalidConnectionError('Pooled cursor is closed')
        return self._cursor

    def _execute(self, method, args, kwargs):
        with self._con._lock:
            self._target()
            return super()._execute(method, args, kwargs)

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        with self._con._lock:
            value = getattr(self._target(), name)
            if name == 'connection':
                return self._lease
            if not callable(value):
                return value

        # A saved fetch or driver method must still check the lease at call time.
        def call(*args, **kwargs):
            with self._con._lock:
                cursor = self._target()
                result = getattr(cursor, name)(*args, **kwargs)
                return self if result is cursor else result

        return call

    def __iter__(self):
        with self._con._lock:
            rows = iter(self._target())
        while True:
            with self._con._lock:
                self._target()
                try:
                    row = next(rows)
                except StopIteration:
                    return
            yield row

    def __next__(self):
        with self._con._lock:
            return next(self._target())

    def close(self):
        with self._con._lock:
            super().close()
        self._lease = None


class PooledDedicatedDBConnection(_Proxy):
    def __init__(self, pool, con):
        self._pool = pool
        self._con = con
        self._shared = None
        self._cursors = WeakSet()

    def cursor(self, *args, **kwargs):
        with self._pool._lock:
            cursor = _PooledCursor(self, *args, **kwargs)
            self._cursors.add(cursor)
            return cursor

    def _target(self):
        if self._con is None:
            raise InvalidConnectionError('Connection lease is closed')
        return self._con

    def close(self):
        self._pool._return_lease(self)

    def __enter__(self):
        self._target()
        return self

    def __exit__(self, *exc):
        self.close()

    def __del__(self):
        self.close()


class PooledSharedDBConnection(PooledDedicatedDBConnection):
    def __init__(self, pool, shared):
        super().__init__(pool, shared.con)
        self._shared = shared

    def begin(self, *args, **kwargs):
        with self._pool._lock:
            con = self._target()
            if self._shared.shared > 1:
                raise NotSupportedError('A transaction requires exclusive use of its connection')
            con.begin(*args, **kwargs)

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
