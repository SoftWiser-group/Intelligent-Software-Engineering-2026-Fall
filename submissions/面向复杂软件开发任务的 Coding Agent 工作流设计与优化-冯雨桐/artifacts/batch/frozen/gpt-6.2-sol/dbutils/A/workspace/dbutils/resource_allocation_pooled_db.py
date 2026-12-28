"""Connection allocation policies for contended DB-API pools."""

from time import monotonic

from .pooled_db import PooledDB


class ResourceAllocationPooledDB(PooledDB):
    """Apply priority and FIFO admission, or favor the most recent idle entry."""

    _priorities = {'high': 0, 'normal': 1, 'low': 2}

    def __init__(self, *args, allocation_strategy='fair', **kwargs):
        self._priority = 'normal'
        self._waiters = []
        self._next_ticket = 0
        self._dynamic_strategy_enabled = False
        super().__init__(*args, **kwargs)
        self.set_allocation_strategy(allocation_strategy)

    def set_allocation_strategy(self, strategy):
        if strategy not in ('fair', 'efficient'):
            raise ValueError("allocation_strategy must be 'fair' or 'efficient'")
        with self._lock:
            self._allocation_strategy = strategy
            self._fairness_enabled = strategy == 'fair'
            self._efficiency_enabled = strategy == 'efficient'
            self._lock.notify_all()

    def set_priority(self, priority):
        """Set the default checkout priority for subsequent requests."""
        if priority not in self._priorities:
            raise ValueError("priority must be 'high', 'normal' or 'low'")
        with self._lock:
            self._priority = priority

    def ensure_fairness(self):
        """Enable FIFO ordering within each priority level."""
        with self._lock:
            self._fairness_enabled = True
            self._lock.notify_all()

    def optimize_efficiency(self):
        """Favor recently returned idle connections to improve cache locality."""
        with self._lock:
            self._efficiency_enabled = True

    def dynamic_adjust_strategy(self):
        """Use efficient idle reuse and ordered admission when demand queues."""
        with self._lock:
            self._dynamic_strategy_enabled = True
            self._lock.notify_all()

    def _pop_idle(self):
        if self._efficiency_enabled or self._dynamic_strategy_enabled:
            return self._idle_cache.pop()
        return super()._pop_idle()

    def connection(self, shareable=True, *, timeout=None, priority=None):
        deadline = None if timeout is None else monotonic() + max(0, timeout)
        with self._lock:
            if priority is None:
                priority = self._priority
            if priority not in self._priorities:
                raise ValueError("priority must be 'high', 'normal' or 'low'")
            self._next_ticket += 1
            ticket = (self._priorities[priority], self._next_ticket)
            self._waiters.append(ticket)
            try:
                while True:
                    ordered = self._fairness_enabled or self._dynamic_strategy_enabled
                    if not ordered or ticket == min(self._waiters):
                        lease = self._get_available(shareable)
                        if lease is not None:
                            return lease
                    self._wait(deadline)
            finally:
                self._waiters.remove(ticket)
                self._lock.notify_all()

    def dedicated_connection(self, *, timeout=None, priority=None):
        return self.connection(False, timeout=timeout, priority=priority)
