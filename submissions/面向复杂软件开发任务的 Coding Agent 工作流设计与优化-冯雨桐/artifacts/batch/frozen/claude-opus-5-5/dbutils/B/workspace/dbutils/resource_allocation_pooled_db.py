"""ResourceAllocationPooledDB - a PooledDB with configurable allocation.

Usage::

    from dbutils.resource_allocation_pooled_db import (
        ResourceAllocationPooledDB)

    pool = ResourceAllocationPooledDB(
        pgdb, mincached=5, maxconnections=50, allocation_strategy='fair')
    db = pool.connection(priority='low')

Allocation strategies decide which idle connection is handed out:

- 'fair': first in, first out, so idle connections are used in turn.
- 'efficient': last in, first out, so the most recently used (warm)
  connection is reused and the others can expire.

ensure_fairness() additionally prefers the idle connection with the
lowest usage count. optimize_efficiency() breaks ties between equally
used connections in favor of the most recent one. With
dynamic_adjust_strategy(), the pool uses 'efficient' while at least half
of maxconnections are in use and 'fair' otherwise.

Priorities reserve capacity: with maxconnections set, 'low' priority
requests cannot take the last 10% of the connections (at least one),
which stay available for 'normal' and 'high' priority requests.
"""

from .pooled_db import PooledDB, TooManyConnectionsError

__all__ = ['ResourceAllocationPooledDB']

STRATEGIES = ('fair', 'efficient')
PRIORITIES = ('low', 'normal', 'high')


class ResourceAllocationPooledDB(PooledDB):
    """Connection pool with allocation strategies and priorities."""

    def __init__(self, creator, mincached=0, maxcached=0, maxshared=0,
                 maxconnections=0, blocking=False, maxusage=None,
                 setsession=None, reset=True, failures=None, ping=1,
                 *args, allocation_strategy='fair', priority='normal',
                 **kwargs):
        """Set up the pool.

        allocation_strategy: 'fair' (default) or 'efficient'
        priority: default priority of connection requests
            ('low', 'normal' or 'high')
        All other parameters are the same as for PooledDB.
        """
        self._allocation_strategy = self._check_strategy(allocation_strategy)
        self._priority = self._check_priority(priority)
        self._fairness_enabled = False
        self._efficiency_enabled = False
        self._dynamic_strategy_enabled = False
        super().__init__(
            creator, mincached, maxcached, maxshared, maxconnections,
            blocking, maxusage, setsession, reset, failures, ping,
            *args, **kwargs)

    @staticmethod
    def _check_strategy(strategy):
        if strategy not in STRATEGIES:
            raise ValueError(
                f"Unknown allocation strategy {strategy!r}"
                f" (use one of {', '.join(STRATEGIES)}).")
        return strategy

    @staticmethod
    def _check_priority(priority):
        if priority not in PRIORITIES:
            raise ValueError(
                f"Unknown priority {priority!r}"
                f" (use one of {', '.join(PRIORITIES)}).")
        return priority

    def set_allocation_strategy(self, strategy):
        """Set the allocation strategy ('fair' or 'efficient')."""
        with self._lock:
            self._allocation_strategy = self._check_strategy(strategy)

    def set_priority(self, priority):
        """Set the default priority ('low', 'normal' or 'high')."""
        with self._lock:
            self._priority = self._check_priority(priority)

    def ensure_fairness(self, enabled=True):
        """Prefer the least used idle connection."""
        with self._lock:
            self._fairness_enabled = bool(enabled)

    def optimize_efficiency(self, enabled=True):
        """Prefer the most recently returned connection among equals."""
        with self._lock:
            self._efficiency_enabled = bool(enabled)

    def dynamic_adjust_strategy(self, enabled=True):
        """Choose the strategy automatically based on the current load."""
        with self._lock:
            self._dynamic_strategy_enabled = bool(enabled)

    def current_strategy(self):
        """Return the strategy that will be used for the next allocation."""
        if self._dynamic_strategy_enabled and self._maxconnections:
            busy = self._connections * 2 >= self._maxconnections
            return 'efficient' if busy else 'fair'
        return self._allocation_strategy

    def _reserved(self):
        """Number of connections reserved for non-low priority requests."""
        if not self._maxconnections:
            return 0
        return max(1, self._maxconnections // 10)

    def connection(self, shareable=True, priority=None):
        """Get a connection from the pool with the given priority."""
        priority = self._check_priority(priority or self._priority)
        with self._lock:  # reentrant, so super() can lock again
            if priority == 'low':
                limit = self._maxconnections - self._reserved()
                while self._connections >= limit:
                    if not self._blocking:
                        raise TooManyConnectionsError
                    self._lock.wait()
            return super().connection(shareable)

    def dedicated_connection(self, priority=None):
        """Get a dedicated connection with the given priority."""
        return self.connection(False, priority)

    def _pop_idle(self):
        """Select an idle connection according to the strategy."""
        idle = self._idle_cache
        if not idle:
            raise IndexError
        n = len(idle)
        lifo = self.current_strategy() == 'efficient'
        order = range(n - 1, -1, -1) if lifo else range(n)
        if self._fairness_enabled:
            if self._efficiency_enabled:  # ties go to the most recent one
                order = range(n - 1, -1, -1)
            index = min(order, key=lambda i: idle[i]._usage)
        else:
            index = order[0]
        return idle.pop(index)
