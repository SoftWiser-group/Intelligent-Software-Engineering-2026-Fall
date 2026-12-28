"""Priority-aware allocation with FIFO ordering among peers."""
from itertools import count
from threading import local
from time import monotonic

from .pooled_db import InvalidConnectionError, PooledDB


class ResourceAllocationPooledDB(PooledDB):
    _ranks = {'high': 0, 'normal': 1, 'low': 2}

    def __init__(self, creator, *args, allocation_strategy='fair', **kwargs):
        super().__init__(creator, *args, **kwargs)
        self._sequence = count()
        self._waiters = []
        self._request = local()
        self._priority = 'normal'
        self._dynamic_strategy_enabled = False
        self.set_allocation_strategy(allocation_strategy)

    def set_allocation_strategy(self, strategy):
        if strategy not in ('efficient', 'fair'):
            raise ValueError('allocation strategy must be fair or efficient')
        with self._lock:
            self._allocation_strategy = strategy
            self._efficiency_enabled = self._lifo = strategy == 'efficient'
            self._fairness_enabled = strategy == 'fair'
            self._lock.notify_all()

    def set_priority(self, priority):
        if priority not in self._ranks:
            raise ValueError('unknown priority')
        with self._lock:
            self._request.priority = self._priority = priority

    def ensure_fairness(self):
        self.set_allocation_strategy('fair')

    def optimize_efficiency(self):
        self.set_allocation_strategy('efficient')

    def dynamic_adjust_strategy(self):
        with self._lock:
            self._dynamic_strategy_enabled = True
            self.set_allocation_strategy('fair' if self._waiters else 'efficient')

    def connection(self, shareable=True):
        with self._lock:
            priority = getattr(self._request, 'priority', 'normal')
            ticket = (self._ranks[priority], next(self._sequence))
            self._waiters.append(ticket)
            try:
                while not self._closed:
                    if self._dynamic_strategy_enabled:
                        strategy = 'fair' if len(self._waiters) > 1 else 'efficient'
                        if self._allocation_strategy != strategy:
                            self.set_allocation_strategy(strategy)
                    if not self._fairness_enabled or ticket == min(self._waiters):
                        lease = self._try_acquire(shareable)
                        if lease is not None:
                            return lease
                    self._wait(None)
                raise InvalidConnectionError('Pool has been closed')
            finally:
                self._waiters.remove(ticket)
                self._lock.notify_all()
