"""A mock classic PyGreSQL (pg) module mirroring the spec's Node 5 behavior."""


class Error(Exception):
    """Base pg error."""


class DatabaseError(Error):
    """Database error."""


class InternalError(DatabaseError):
    """Internal error (connection loss etc.)."""


class ProgrammingError(DatabaseError):
    """Programming error."""


class OperationalError(DatabaseError):
    """Operational error."""


class DB:
    """Mock classic pg.DB connection."""

    def __init__(self, *args, **kwargs):
        self.__dict__.update(kwargs)
        self.status = True
        self.valid = True
        self.num_queries = 0
        self.session = []

    def _check(self):
        if not self.status:
            raise InternalError('connection is closed')

    def query(self, sql):
        self._check()
        words = sql.strip().lower().split()
        if not words:
            return None
        command = words[0]
        if command == 'set' and len(words) > 1:
            self.session.append(words[1])
            return None
        if command in ('begin', 'commit', 'rollback', 'end', 'reset'):
            self.session.append(command)
            return None
        self.num_queries += 1
        if command == 'select':
            # single row, single column results are returned as scalars
            return sql.strip().split()[-1]
        return None

    def close(self):
        self.status = False
        self.valid = False

    def reopen(self):
        self.status = True
        self.valid = True

    def reset(self):
        if self.status:
            self.session.append('reset')

    def begin(self):
        self.query('begin')

    def commit(self):
        self.query('commit')

    def rollback(self):
        self.query('rollback')

    def end(self):
        self.query('end')

    def get_tables(self):
        self._check()
        return ['users', 'orders']
