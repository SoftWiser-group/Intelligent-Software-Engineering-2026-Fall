"""A steady pool with configurable ordering and reuse of connections."""

from .pooled_db import PooledDB


class ResourceAllocationPooledDB(PooledDB):
    """Queue competing requests by priority and arrival order in fair mode."""

    _strategies = ('fair', 'efficient', 'priority', 'dynamic')
    _priorities = {'high': 0, 'normal': 1, 'low': 2}

    def __init__(self, *args, allocation_strategy='fair', priority='normal', **kwargs):
        self._validate_priority(priority)
        self._priority = priority
        self._waiters = []
        self._configure_strategy(allocation_strategy)
        super().__init__(*args, **kwargs)

    def _configure_strategy(self, strategy):
        if strategy not in self._strategies:
            raise ValueError('Unknown allocation strategy: ' + str(strategy))
        self._allocation_strategy = strategy
        self._fairness_enabled = strategy in ('fair', 'priority')
        self._efficiency_enabled = strategy == 'efficient'
        self._dynamic_strategy_enabled = strategy == 'dynamic'

    def set_allocation_strategy(self, allocation_strategy):
        """Switch to a named strategy for future allocation decisions."""
        with self._lock:
            self._configure_strategy(allocation_strategy)
            self._lock.notify_all()

    @classmethod
    def _validate_priority(cls, priority):
        if priority not in cls._priorities:
            raise ValueError('priority must be high, normal, or low')

    def set_priority(self, priority):
        """Set the default priority for new requests."""
        self._validate_priority(priority)
        with self._lock:
            self._priority = priority

    def ensure_fairness(self):
        """Enable wait ordering while retaining the other options."""
        with self._lock:
            self._fairness_enabled = True
            self._lock.notify_all()

    def optimize_efficiency(self):
        """Favor recently used idle connections and eligible existing shares."""
        with self._lock:
            self._efficiency_enabled = True
            self._lock.notify_all()

    def dynamic_adjust_strategy(self):
        """Enable ordered allocation and efficient reuse under contention."""
        with self._lock:
            self._dynamic_strategy_enabled = True
            self._lock.notify_all()

    def _efficient(self):
        return self._efficiency_enabled or (self._dynamic_strategy_enabled and len(self._waiters) > 1)

    def _idle_index(self):
        return -1 if self._efficient() else super()._idle_index()

    def _prefer_shared(self):
        return self._efficient()

    def connection(self, shareable=True, *, priority=None):
        """Borrow a connection with an optional priority for this request."""
        with self._lock:
            priority = self._priority if priority is None else priority
            self._validate_priority(priority)
            ticket = (self._priorities[priority], object())
            self._waiters.append(ticket)
            try:
                while True:
                    ordered = self._fairness_enabled or self._dynamic_strategy_enabled
                    if not ordered or ticket is min(self._waiters, key=lambda waiter: waiter[0]):
                        lease = self._try_connection(shareable)
                        if lease is not None:
                            return lease
                    self._wait_lock()
            finally:
                self._waiters.remove(ticket)
                if self._waiters:
                    self._lock.notify_all()
