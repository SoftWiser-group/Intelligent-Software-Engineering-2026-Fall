"""Thread-safe pooling for hardened DB-API 2 connections."""

from threading import Condition
from time import monotonic

from ._common import ConnectionProxy, driver_threadsafety
from .persistent_db import PersistentDB, local
from .steady_db import SteadyDBConnection

__all__ = ['InvalidConnectionError', 'NotSupportedError', 'PersistentDB',
           'PooledDB', 'PooledDBError', 'PooledDedicatedDBConnection',
           'PooledSharedDBConnection', 'SharedDBConnection',
           'TooManyConnectionsError', 'local']


class PooledDBError(Exception):
    """Base exception for connection pool errors."""


class NotSupportedError(PooledDBError):
    """The driver cannot be used in a multithreaded application."""


class InvalidConnectionError(PooledDBError):
    """The connection has already been returned to the pool."""


class TooManyConnectionsError(PooledDBError):
    """The connection limit has been reached or pool waiting timed out."""


class SharedDBConnection:
    """Track the number of leases on one shareable connection."""

    def __init__(self, con):
        self.con = con
        self.shared = 1

    def share(self):
        self.shared += 1

    def unshare(self):
        self.shared -= 1

    def __lt__(self, other):
        return (self.con._in_transaction(), self.shared) < (
            other.con._in_transaction(), other.shared)


class PooledDB:
    """Cache DB-API connections and lend them out as context-managed leases."""

    def __init__(self, creator, mincached=0, maxcached=0, maxshared=0,
                 maxconnections=0, blocking=False, maxusage=0, setsession=None,
                 reset=True, failures=None, ping=1, *args, **kwargs):
        self._creator = creator
        self._args, self._kwargs = args, kwargs
        self._maxusage = maxusage
        self._setsession = tuple(setsession or ())
        self._failures, self._ping = failures, ping
        self._reset = reset
        self._blocking = blocking
        self._lock = Condition()
        self._idle_cache = []
        self._shared_cache = []
        self._connections = 0
        self._generation = 0
        self._mincached = max(0, mincached or 0)
        self._maxcached = max(0, maxcached or 0)
        self._maxconnections = max(0, maxconnections or 0)
        if self._maxconnections:
            self._mincached = min(self._mincached, self._maxconnections)
        if self._maxcached:
            self._maxcached = max(self._maxcached, self._mincached)
        self._maxshared = max(0, maxshared or 0)
        if self._maxconnections:
            self._maxshared = min(self._maxshared, self._maxconnections)
        safety = self._driver_threadsafety()
        if safety == 0:
            raise NotSupportedError('Database module is not thread-safe')
        try:
            if safety is None:
                probe = self.steady_connection()
                safety = probe.threadsafety()
                if self._mincached:
                    self._idle_cache.append(probe)
                else:
                    probe._close()
            if not safety or safety < 2:
                self._maxshared = 0
            self._warm_cache()
        except BaseException:
            self.close()
            raise

    def _driver_threadsafety(self):
        return driver_threadsafety(self._creator)

    def steady_connection(self):
        """Create a steady connection outside the pool."""
        con = SteadyDBConnection(self._creator, self._maxusage, self._setsession,
                                 self._failures, self._ping, False,
                                 *self._args, **self._kwargs)
        if driver_threadsafety(self._creator, con._con) == 0:
            con._close()
            raise NotSupportedError('Database module is not thread-safe')
        return con

    def _warm_cache(self):
        while len(self._idle_cache) < self._mincached and self._slot_available():
            if self._maxconnections and self._connections + len(self._idle_cache) >= self._maxconnections:
                break
            self._idle_cache.append(self.steady_connection())

    def _slot_available(self):
        return not self._maxconnections or self._connections < self._maxconnections

    def _wait(self, deadline):
        if not self._blocking:
            raise TooManyConnectionsError('Too many database connections')
        remaining = None if deadline is None else deadline - monotonic()
        if remaining is not None and remaining <= 0:
            raise TooManyConnectionsError('Timed out waiting for a database connection')
        self._lock.wait(remaining)

    def _pop_idle(self):
        return self._idle_cache.pop(0)

    def _prepare_connection(self, con, shared):
        if con is None:
            return self.steady_connection()
        con._ping_check()
        return con

    def _make_lease(self, shared):
        con = self._pop_idle() if self._idle_cache else None
        generation = self._generation
        self._connections += 1
        try:
            con = self._prepare_connection(con, shared)
        except BaseException:
            self._connections -= 1
            if con is not None:
                con._close()
            self._lock.notify_all()
            raise
        if shared:
            record = SharedDBConnection(con)
            self._shared_cache.append(record)
            return PooledSharedDBConnection(self, record, generation)
        return PooledDedicatedDBConnection(self, con, generation)

    def _get_available(self, shareable):
        if shareable and self._maxshared:
            if len(self._shared_cache) < self._maxshared and self._slot_available():
                return self._make_lease(True)
            eligible = [record for record in self._shared_cache
                        if not record.con._in_transaction()]
            if eligible:
                record = min(eligible)
                record.con._ping_check()
                record.share()
                return PooledSharedDBConnection(self, record, self._generation)
        if self._slot_available():
            return self._make_lease(False)
        return None

    def connection(self, shareable=True, *, timeout=None):
        """Borrow a connection. A timeout limits waiting in a blocking pool."""
        deadline = None if timeout is None else monotonic() + max(0, timeout)
        with self._lock:
            while True:
                result = self._get_available(shareable)
                if result is not None:
                    return result
                self._wait(deadline)

    def dedicated_connection(self, *, timeout=None):
        """Borrow a connection exclusively."""
        return self.connection(False, timeout=timeout)

    def _reset_connection(self, con):
        con._reset(force=self._reset)
        return not con._closed

    def cache(self, con, generation=None):
        """Return a dedicated connection to the cache and wake waiting clients."""
        with self._lock:
            try:
                current = generation is None or generation == self._generation
                room = not self._maxcached or len(self._idle_cache) < self._maxcached
                if current and room and self._reset_connection(con):
                    # Reset may release the lock in a specialized pool.
                    current = generation is None or generation == self._generation
                    room = not self._maxcached or len(self._idle_cache) < self._maxcached
                    if current and room:
                        self._idle_cache.append(con)
                        return
                con._close()
            except Exception:
                con._close()
            finally:
                self._connections -= 1
                self._lock.notify_all()

    def unshare(self, record, generation=None):
        """Release one shared lease, caching the connection after its last lease."""
        with self._lock:
            record.unshare()
            last = not record.shared
            if last and record in self._shared_cache:
                self._shared_cache.remove(record)
            self._lock.notify_all()
        if last:
            self.cache(record.con, generation)

    def close(self):
        """Drain idle connections and retire active leases when they are returned."""
        with self._lock:
            self._generation += 1
            idle, self._idle_cache = self._idle_cache, []
            self._shared_cache.clear()
            self._lock.notify_all()
        for con in idle:
            con._close()

    def __del__(self):
        if hasattr(self, '_lock'):
            self.close()


class PooledDedicatedDBConnection(ConnectionProxy):
    """A lease on a single, dedicated steady connection."""

    def __init__(self, pool, con, generation=None):
        self._pool = pool
        self._con = con
        self._generation = generation

    def _connection(self):
        if self._con is None:
            raise InvalidConnectionError('Connection has been returned to the pool')
        return self._con

    def close(self):
        if getattr(self, '_con', None) is not None:
            con, self._con = self._con, None
            self._pool.cache(con, self._generation)

    def __enter__(self):
        self._connection()
        return self

    def __exit__(self, *exc):
        self.close()

    def __del__(self):
        self.close()


class PooledSharedDBConnection(PooledDedicatedDBConnection):
    """A reference-counted lease on a shareable steady connection."""

    def __init__(self, pool, shared_con, generation=None):
        super().__init__(pool, shared_con.con, generation)
        self._shared_con = shared_con

    def begin(self, *args, **kwargs):
        with self._pool._lock:
            con = self._connection()
            if self._shared_con.shared != 1:
                raise InvalidConnectionError('Use a dedicated connection for this transaction')
            return con.begin(*args, **kwargs)

    def _finish(self, method):
        with self._pool._lock:
            try:
                return getattr(self._connection(), method)()
            finally:
                self._pool._lock.notify_all()

    def commit(self):
        return self._finish('commit')

    def rollback(self):
        return self._finish('rollback')

    end = commit
    abort = rollback

    def close(self):
        if getattr(self, '_con', None) is not None:
            self._con = None
            self._pool.unshare(self._shared_con, self._generation)
