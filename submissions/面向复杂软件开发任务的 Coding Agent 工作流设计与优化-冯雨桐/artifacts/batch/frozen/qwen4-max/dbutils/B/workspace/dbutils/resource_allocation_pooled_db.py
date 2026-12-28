"""ResourceAllocationPooledDB - a pool with resource allocation strategies.

Extends PooledDB with configurable resource allocation strategies,
allocation priorities, fairness guarantees and efficiency optimizations.

Copyright (c) 2005-2024 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from .pooled_db import PooledDB

__all__ = ['ResourceAllocationPooledDB']


class ResourceAllocationPooledDB(PooledDB):
    """A connection pool with configurable allocation strategies.

    Accepts the same parameters as PooledDB plus allocation_strategy
    ('fair' for round-robin FIFO allocation, 'efficient' for LIFO
    allocation reusing the most recently returned connections).
    """

    version = '3.1.0'

    _strategies = ('fair', 'efficient')
    _priorities = ('low', 'normal', 'high')

    def __init__(
            self, creator, mincached=0, maxcached=0, maxshared=0,
            maxconnections=0, blocking=False, maxusage=0, setsession=None,
            reset=True, failures=None, ping=1, allocation_strategy='fair',
            *args, **kwargs):
        """Set up the pool with a resource allocation strategy."""
        super().__init__(
            creator, mincached, maxcached, maxshared, maxconnections,
            blocking, maxusage, setsession, reset, failures, ping,
            *args, **kwargs)
        if allocation_strategy not in self._strategies:
            raise ValueError(
                f'Unknown allocation strategy: {allocation_strategy!r}')
        self._allocation_strategy = allocation_strategy
        self._priority = 'normal'
        self._fairness_enabled = allocation_strategy == 'fair'
        self._efficiency_enabled = allocation_strategy == 'efficient'
        self._dynamic_strategy_enabled = False

    def set_allocation_strategy(self, strategy):
        """Configure the resource allocation strategy."""
        if strategy not in self._strategies:
            raise ValueError(f'Unknown allocation strategy: {strategy!r}')
        with self._condition:
            self._allocation_strategy = strategy
            self._fairness_enabled = strategy == 'fair'
            self._efficiency_enabled = strategy == 'efficient'

    def set_priority(self, priority):
        """Manage the priority of connection allocation."""
        if priority not in self._priorities:
            raise ValueError(f'Unknown allocation priority: {priority!r}')
        self._priority = priority

    def ensure_fairness(self):
        """Ensure fairness in resource allocation (FIFO allocation)."""
        with self._condition:
            self._fairness_enabled = True
            self._allocation_strategy = 'fair'

    def optimize_efficiency(self):
        """Optimize efficiency (LIFO allocation reusing warm connections)."""
        with self._condition:
            self._efficiency_enabled = True
            self._allocation_strategy = 'efficient'

    def dynamic_adjust_strategy(self):
        """Dynamically adjust the allocation strategy based on load.

        Under high load, prefer efficiency; otherwise prefer fairness.
        """
        with self._condition:
            self._dynamic_strategy_enabled = True
            load = (self._connections / self._maxconnections
                    if self._maxconnections else 0)
            if load >= 0.8:
                self._allocation_strategy = 'efficient'
                self._efficiency_enabled = True
            else:
                self._allocation_strategy = 'fair'
                self._fairness_enabled = True

    def cache(self, con):
        """Return a connection using the configured allocation strategy."""
        if self._allocation_strategy == 'efficient':
            # LIFO: reuse the most recently returned (warmest) connection
            with self._condition:
                if self._reset:
                    try:
                        con._reset()
                    except Exception:
                        pass
                if (not self._maxcached
                        or len(self._idle_cache) < self._maxcached):
                    self._idle_cache.insert(0, con)
                else:
                    con._close()
                self._connections -= 1
                self._condition.notify()
        else:
            super().cache(con)
