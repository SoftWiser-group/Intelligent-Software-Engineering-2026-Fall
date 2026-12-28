"""Priority-aware lease scheduling with FIFO admission for equal priorities."""

from itertools import count

from .pooled_db import InvalidConnectionError, PooledDB, TooManyConnectionsError


class ResourceAllocationPooledDB(PooledDB):
    _ranks = {'high': 0, 'normal': 1, 'medium': 1, 'low': 2}

    def __init__(self, *args, allocation_strategy='fair', **kwargs):
        self._waiters = set()
        self._sequence = count()
        self._priority = 'normal'
        super().__init__(*args, **kwargs)
        self.set_allocation_strategy(allocation_strategy)

    def set_allocation_strategy(self, strategy):
        if strategy not in ('fair', 'efficient', 'dynamic'):
            raise ValueError('Expected fair, efficient or dynamic allocation')
        with self._lock:
            self._allocation_strategy = strategy
            self._fairness_enabled = strategy == 'fair'
            self._efficiency_enabled = strategy == 'efficient'
            self._dynamic_strategy_enabled = strategy == 'dynamic'
            self._idle_index = -1 if self._efficiency_enabled else 0
            self._lock.notify_all()

    def set_priority(self, priority):
        if priority not in self._ranks:
            raise ValueError('Unknown priority: %r' % priority)
        with self._lock:
            self._priority = priority

    def ensure_fairness(self):
        with self._lock:
            self._fairness_enabled = True
            self._lock.notify_all()

    def optimize_efficiency(self):
        with self._lock:
            self._efficiency_enabled = True
            self._idle_index = -1

    def dynamic_adjust_strategy(self):
        with self._lock:
            self._dynamic_strategy_enabled = True
            self._lock.notify_all()

    def connection(self, shareable=True):
        with self._lock:
            ticket = (self._ranks[self._priority], next(self._sequence))
            self._waiters.add(ticket)
            try:
                while not self._closed:
                    fair = self._fairness_enabled or self._dynamic_strategy_enabled
                    if self._dynamic_strategy_enabled:
                        self._idle_index = 0 if len(self._waiters) > 1 else -1
                    # Efficient mode allows equal-priority borrowers to race.
                    first = min(self._waiters)
                    if ticket == first or (not fair and ticket[0] == first[0]):
                        lease = self._try_connection(shareable)
                        if lease is not None:
                            return lease
                    if not self._blocking:
                        raise TooManyConnectionsError('No available connection')
                    self._lock.wait()
                raise InvalidConnectionError('Pool is closed')
            finally:
                self._waiters.remove(ticket)
                if self._waiters:
                    self._lock.notify_all()
