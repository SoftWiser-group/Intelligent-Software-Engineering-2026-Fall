"""Connection hardening for the classic PyGreSQL interface."""

from .steady_db import SteadyDBConnection


def _classic(*args, **kwargs):
    import pg
    return pg.DB(*args, **kwargs)


class SteadyPgConnection(SteadyDBConnection):
    def __init__(self, maxusage=None, setsession=None, closeable=True,
                 *args, failures=None, ping=7, **kwargs):
        import pg
        if failures is None:
            failures = tuple(getattr(pg, name) for name in
                             ('OperationalError', 'InterfaceError', 'InternalError')
                             if hasattr(pg, name))
        super().__init__(_classic, maxusage, setsession, failures, closeable,
                         *args, ping=ping, **kwargs)

    def _prepare(self, con):
        for sql in self._setsession_sql:
            con.query(sql)

    def _probe(self):
        handle = getattr(self._con, 'db', None)
        return handle is not None and getattr(handle, 'status', True) and getattr(handle, 'valid', True)

    def _ready(self, ping):
        # Classic DB clears its native handle on close, even without a ping.
        if getattr(self._con, 'db', None) is None:
            self._closed = True
        super()._ready(ping)

    def _call(self, method, *args, **kwargs):
        return self._run(4, lambda: getattr(self._con, method)(*args, **kwargs), count=True)

    def query(self, *args, **kwargs):
        return self._call('query', *args, **kwargs)

    def get_tables(self, *args, **kwargs):
        return self._call('get_tables', *args, **kwargs)

    def reopen(self):
        with self._lock:
            self._replace()
            self._transaction = False

    def reset(self):
        with self._lock:
            reset = getattr(self._con, 'reset', None)
            if self._closed or reset is None:
                self.reopen()
                return
            try:
                reset()
                self._prepare(self._con)
            except self._failures:
                self.reopen()
            self._usage = 0
            self._transaction = False

    def _command(self, name):
        command = getattr(self._con, name, None)
        if command is None:
            return self._con.query(name)
        return command()

    def begin(self):
        with self._lock:
            self._ready(4)
            self._command('begin')
            self._transaction = True

    def end(self):
        return self._finish('end')


def _pg_connect(creator, maxusage, setsession, failures, closeable,
                *args, ping, **kwargs):
    return SteadyPgConnection(maxusage, setsession, closeable, *args,
                              failures=failures, ping=ping, **kwargs)


SteadyPg = SteadyPgConnection
connect = SteadyPgConnection
