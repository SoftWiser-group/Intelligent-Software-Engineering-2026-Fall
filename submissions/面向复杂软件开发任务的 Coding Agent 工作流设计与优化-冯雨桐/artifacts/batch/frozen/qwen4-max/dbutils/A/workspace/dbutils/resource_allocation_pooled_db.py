"""ResourceAllocationPooledDB - a pool with resource allocation strategies.

Extends PooledDB with configurable resource allocation strategies
(fair FIFO allocation or efficient LIFO allocation), allocation
priorities and dynamic strategy adjustment.

Usage::

    from dbutils.resource_allocation_pooled_db import (
        ResourceAllocationPooledDB)
    pool = ResourceAllocationPooledDB(pgdb, mincached=5, maxcached=20,
                                      allocation_strategy='fair')
    pool.set_allocation_strategy('efficient')
    pool.set_priority('high')

Copyright (c) 2005-2026 by the DBUtils contributors.
Licensed under the MIT license (see LICENSE).
"""

from __future__ import annotations

import time

from .pooled_db import PooledDB

__all__ = ['ResourceAllocationPooledDB']

STRATEGIES = ('fair', 'efficient')
PRIORITIES = ('low', 'normal', 'high')


class ResourceAllocationPooledDB(PooledDB):
    """A DB-API 2 connection pool with resource allocation strategies.

    All parameters of PooledDB are supported, plus:

    allocation_strategy: 'fair' (FIFO, connections are used evenly)
        or 'efficient' (LIFO, the warmest connections are reused first)
    """

    version = 'DBUtils 3.1.0'

    def __init__(self, *args, allocation_strategy='fair', **kwargs):
        """Set up the resource allocation connection pool."""
        super().__init__(*args, **kwargs)
        if allocation_strategy not in STRATEGIES:
            raise ValueError(
                f'Unknown allocation strategy: {allocation_strategy!r}')
        self._allocation_strategy = allocation_strategy
        self._priority = 'normal'
        self._fairness_enabled = allocation_strategy == 'fair'
        self._efficiency_enabled = allocation_strategy == 'efficient'
        self._dynamic_strategy_enabled = False
        self._allocation_counts = {}
        self._last_allocation = None

    def set_allocation_strategy(self, strategy):
        """Configure the resource allocation strategy."""
        if strategy not in STRATEGIES:
            raise ValueError(f'Unknown allocation strategy: {strategy!r}')
        with self._lock:
            self._allocation_strategy = strategy
            self._fairness_enabled = strategy == 'fair'
            self._efficiency_enabled = strategy == 'efficient'

    def set_priority(self, priority):
        """Manage the priority of connection allocation."""
        if priority not in PRIORITIES:
            raise ValueError(f'Unknown allocation priority: {priority!r}')
        with self._lock:
            self._priority = priority

    def ensure_fairness(self):
        """Ensure fairness in resource allocation (FIFO strategy)."""
        self.set_allocation_strategy('fair')
        return self._fairness_enabled

    def optimize_efficiency(self):
        """Optimize the efficiency of resource allocation (LIFO)."""
        self.set_allocation_strategy('efficient')
        return self._efficiency_enabled

    def dynamic_adjust_strategy(self):
        """Dynamically adjust the resource allocation strategy.

        Enables dynamic adjustment: the pool will switch between the
        fair and the efficient strategy depending on the current load.
        """
        with self._lock:
            self._dynamic_strategy_enabled = True
        return self._dynamic_strategy_enabled

    def _pop_idle(self):
        """Pop an idle connection according to the allocation strategy."""
        if self._dynamic_strategy_enabled:
            # under high load use the efficient strategy, otherwise fair
            load = self._connections
            strategy = 'efficient' if load > len(self._idle_cache) else 'fair'
        else:
            strategy = self._allocation_strategy
        if strategy == 'efficient':
            con = self._idle_cache.pop()  # LIFO: reuse warm connections
        else:
            con = self._idle_cache.pop(0)  # FIFO: use connections evenly
        key = id(con)
        self._allocation_counts[key] = self._allocation_counts.get(key, 0) + 1
        self._last_allocation = time.monotonic()
        return con
