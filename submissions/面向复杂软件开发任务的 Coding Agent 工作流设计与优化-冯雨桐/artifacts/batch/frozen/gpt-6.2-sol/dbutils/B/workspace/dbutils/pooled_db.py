"""A thread-safe pool of steady DB-API connections."""

from threading import Condition, Lock

from .persistent_db import PersistentDB as PersistentDB
from .persistent_db import local as local
from .steady_db import _threadsafety, connect


class PooledDBError(Exception):
    """Base error for connection pools."""


class NotSupportedError(PooledDBError):
    """The database driver does not support use in a multi-threaded process."""


class InvalidConnectionError(PooledDBError):
    """A connection lease has already been returned to the pool."""


class TooManyConnectionsError(PooledDBError):
    """The pool has no eligible connections and its capacity is exhausted."""


class PooledDB:
    """Manage dedicated and optionally shared steady connections.

    Pool limits count physical connections. Zero means unlimited, except for
    ``maxshared``, which disables sharing at zero. Set ``reset=False`` to roll
    back only transactions marked explicitly with ``begin()``.
    """

    def __init__(self, creator, mincached=0, maxcached=0, maxshared=0,
                 maxconnections=0, blocking=False, maxusage=0, setsession=None,
                 reset=True, failures=None, ping=1, *args, **kwargs):
        safety = _threadsafety(creator)
        if safety == 0:
            raise NotSupportedError('Database module is not thread-safe')

        self._creator = creator
        self._args = args
        self._kwargs = kwargs
        self._maxusage = maxusage
        self._setsession = tuple(setsession or ())
        self._failures = failures
        self._ping = ping
        self._reset = reset
        self._blocking = blocking
        self._maxconnections = max(0, maxconnections or 0)
        self._mincached = max(0, mincached or 0)
        if self._maxconnections:
            self._mincached = min(self._mincached, self._maxconnections)
        self._maxcached = max(maxcached, self._mincached) if maxcached else 0
        self._requested_maxshared = max(0, maxshared or 0)
        self._maxshared = self._requested_maxshared if (safety or 0) > 1 else 0
        self._idle_cache = []
        self._shared_cache = []
        self._connections = 0
        self._generation = 0
        self._lock = Condition()

        try:
            for _ in range(self._mincached):
                self._idle_cache.append(self._open_connection())
        except BaseException:
            self.close()
            raise

    def steady_connection(self):
        """Open an independent steady connection using the pool configuration."""
        return connect(
            self._creator, self._maxusage, self._setsession, self._failures,
            self._ping, True, *self._args, **self._kwargs
        )

    def _has_capacity(self):
        return not self._maxconnections or self._connections < self._maxconnections

    def _open_connection(self):
        con = self.steady_connection()
        safety = con.threadsafety()
        if safety == 0:
            con._close()
            raise NotSupportedError('Database module is not thread-safe')
        if safety is not None and safety > 1:
            self._maxshared = self._requested_maxshared
        return con

    def _take_connection(self):
        if not self._idle_cache:
            return self._open_connection()
        con = self._idle_cache.pop(self._idle_index())
        try:
            con._ping_check(1)
        except BaseException:
            con._close()
            self._lock.notify_all()
            raise
        return con

    def _share_connection(self):
        for shared in sorted(self._shared_cache, key=lambda entry: entry.shared):
            with shared.con._lock:
                if not shared.con._transaction:
                    shared.con._ping_check(1)
                    shared.share()
                    return PooledSharedDBConnection(self, shared)
        return None

    def _idle_index(self):
        return 0

    def _prefer_shared(self):
        return False

    def _try_connection(self, shareable):
        """Attempt a checkout while the pool condition is held."""
        has_capacity = self._has_capacity()
        if shareable and self._maxshared and (
                self._prefer_shared() or not has_capacity
                or len(self._shared_cache) >= self._maxshared):
            lease = self._share_connection()
            if lease is not None:
                return lease

        if not has_capacity:
            return None
        con = self._take_connection()
        self._connections += 1
        if (shareable and len(self._shared_cache) < self._maxshared
                and (con.threadsafety() or 0) > 1):
            shared = SharedDBConnection(con)
            self._shared_cache.append(shared)
            self._lock.notify_all()
            return PooledSharedDBConnection(self, shared)
        return PooledDedicatedDBConnection(self, con)

    def connection(self, shareable=True):
        """Borrow a connection, waiting at capacity if ``blocking`` is enabled."""
        return self._acquire(shareable, self._wait_lock)

    def _acquire(self, shareable, wait):
        with self._lock:
            while True:
                lease = self._try_connection(shareable)
                if lease is not None:
                    return lease
                wait()

    def _wait_lock(self, timeout=None):
        if not self._blocking:
            raise TooManyConnectionsError('Too many connections')
        return self._lock.wait(timeout)

    def dedicated_connection(self):
        """Borrow a connection exclusively."""
        return self.connection(False)

    def cache(self, con, generation=None):
        """Return a dedicated physical connection to the idle cache."""
        with self._lock:
            self._return_connection(con, generation)

    def _can_cache(self, generation):
        return (
            (generation is None or generation == self._generation)
            and (not self._maxcached or len(self._idle_cache) < self._maxcached)
            and (not self._maxconnections
                 or self._connections + len(self._idle_cache) <= self._maxconnections)
        )

    def _reset_returned(self, con):
        con._reset(force=self._reset)

    def _return_connection(self, con, generation):
        try:
            if self._can_cache(generation):
                try:
                    self._reset_returned(con)
                except Exception:
                    con._close()
                    return
                if self._can_cache(generation):
                    self._idle_cache.append(con)
                    return
            con._close()
        finally:
            self._connections -= 1
            self._lock.notify_all()

    def unshare(self, shared, generation=None):
        """Release a share and return the connection when its last lease ends."""
        with self._lock:
            shared.unshare()
            if not shared.shared:
                if shared in self._shared_cache:
                    self._shared_cache.remove(shared)
                self._return_connection(shared.con, generation)
            else:
                self._lock.notify_all()

    def close(self):
        """Drain cached connections and discard current leases on return.

        Existing leases remain usable until released. Subsequent acquisitions
        repopulate the pool.
        """
        with self._lock:
            self._generation += 1
            self._shared_cache.clear()
            idle, self._idle_cache = self._idle_cache, []
            for con in idle:
                con._close()
            self._lock.notify_all()

    def __del__(self):
        if '_lock' in self.__dict__:
            self.close()


class SharedDBConnection:
    """One physical connection and its number of outstanding shared leases."""

    def __init__(self, con):
        self.con = con
        self.shared = 1

    def share(self):
        self.shared += 1

    def unshare(self):
        self.shared -= 1

    def __lt__(self, other):
        return (self.con._transaction, self.shared) < (other.con._transaction, other.shared)


class PooledDedicatedDBConnection:
    """A lease of a dedicated steady connection."""

    def __init__(self, pool, con):
        self._pool = pool
        self._con = con
        self._generation = pool._generation
        self._lease_lock = Lock()

    def _active_connection(self):
        con = self._con
        if con is None:
            raise InvalidConnectionError('Connection has been returned to the pool')
        return con

    def close(self):
        with self._lease_lock:
            con, self._con = self._con, None
        if con is not None:
            self._pool.cache(con, self._generation)

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        return getattr(self._active_connection(), name)

    def __setattr__(self, name, value):
        if name.startswith('_'):
            object.__setattr__(self, name, value)
        else:
            setattr(self._active_connection(), name, value)

    def __enter__(self):
        self._active_connection()
        return self

    def __exit__(self, *exc):
        self.close()

    def __del__(self):
        if '_lease_lock' in self.__dict__:
            self.close()


class PooledSharedDBConnection(PooledDedicatedDBConnection):
    """A lease of a shared steady connection."""

    def __init__(self, pool, shared):
        super().__init__(pool, shared.con)
        self._shared_con = shared

    def commit(self, *args, **kwargs):
        try:
            return self._active_connection().commit(*args, **kwargs)
        finally:
            with self._pool._lock:
                self._pool._lock.notify_all()

    def rollback(self, *args, **kwargs):
        try:
            return self._active_connection().rollback(*args, **kwargs)
        finally:
            with self._pool._lock:
                self._pool._lock.notify_all()

    def close(self):
        with self._lease_lock:
            shared, self._shared_con = self._shared_con, None
            self._con = None
        if shared is not None:
            self._pool.unshare(shared, self._generation)
