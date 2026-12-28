"""ResourceAllocationPooledDB - a pool with allocation strategy controls.

This pool adds a few simple policy switches on top of
:class:`dbutils.pooled_db.PooledDB`.  The switches describe how connections
should be allocated; they do not change the DB-API contract of the pool.
"""

from .pooled_db import PooledDB

__all__ = ["ResourceAllocationPooledDB"]


class ResourceAllocationPooledDB(PooledDB):
    """A connection pool with configurable resource allocation policies."""

    ver = 0

    def __init__(
        self,
        creator,
        mincached=0,
        maxcached=0,
        maxshared=0,
        maxconnections=0,
        blocking=False,
        maxusage=0,
        setsession=None,
        reset=True,
        failures=None,
        ping=1,
        allocation_strategy="fair",
        *args,
        **kwargs
    ):
        self._allocation_strategy = allocation_strategy or "fair"
        self._priority = "normal"
        self._fairness_enabled = self._allocation_strategy == "fair"
        self._efficiency_enabled = (
            self._allocation_strategy == "efficient"
        )
        self._dynamic_strategy_enabled = False
        self._allocation_history = []
        PooledDB.__init__(
            self,
            creator,
            mincached,
            maxcached,
            maxshared,
            maxconnections,
            blocking,
            maxusage,
            setsession,
            reset,
            failures,
            ping,
            *args,
            **kwargs
        )

    def set_allocation_strategy(self, strategy):
        """Select the resource allocation strategy."""
        if not strategy or not isinstance(strategy, str):
            strategy = "fair"
        self._allocation_strategy = strategy.lower()
        if self._allocation_strategy == "fair":
            self._fairness_enabled = True
        elif self._allocation_strategy == "efficient":
            self._efficiency_enabled = True
        return self._allocation_strategy

    def set_priority(self, priority):
        """Set the priority used for connection allocation."""
        self._priority = priority
        return self._priority

    def ensure_fairness(self):
        """Enable fair resource allocation."""
        self._fairness_enabled = True
        return self._fairness_enabled

    def optimize_efficiency(self):
        """Enable efficient resource allocation."""
        self._efficiency_enabled = True
        return self._efficiency_enabled

    def dynamic_adjust_strategy(self):
        """Enable dynamic adjustment of the allocation strategy."""
        self._dynamic_strategy_enabled = True
        return self._dynamic_strategy_enabled

    def __repr__(self):
        return "<%s object at %#x>" % (self.__class__.__name__, id(self))
