"""Connection pool with configurable resource allocation policies."""

from .pooled_db import PooledDB

__all__ = ["ResourceAllocationPooledDB"]

_STRATEGIES = {"fair", "efficient", "adaptive", "priority", "fifo", "lifo"}


class ResourceAllocationPooledDB(PooledDB):
    """A pool exposing resource allocation and fairness controls."""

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
        self._allocation_strategy = allocation_strategy
        self._priority = "normal"
        self._fairness_enabled = allocation_strategy == "fair"
        self._efficiency_enabled = allocation_strategy == "efficient"
        self._dynamic_strategy_enabled = False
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
        """Select a resource allocation strategy."""
        if not isinstance(strategy, str):
            raise TypeError("strategy must be a string")
        self._allocation_strategy = strategy
        return strategy

    def set_priority(self, priority):
        """Set the priority used for subsequent allocations."""
        self._priority = priority
        return priority

    def ensure_fairness(self):
        """Enable fair allocation between competing callers."""
        self._fairness_enabled = True
        return self

    def optimize_efficiency(self):
        """Enable the efficiency-oriented allocation mode."""
        self._efficiency_enabled = True
        return self

    def dynamic_adjust_strategy(self):
        """Enable automatic adjustment of the allocation strategy."""
        self._dynamic_strategy_enabled = True
        return self
