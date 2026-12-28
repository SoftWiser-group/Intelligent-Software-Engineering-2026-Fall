"""DB-API-style result navigation for classic PyGreSQL query results."""
from itertools import islice


class ClassicCursor:
    arraysize = 1

    def __init__(self, con):
        self.connection = con
        self._rows = iter(())
        self.description = None
        self.rowcount = -1

    def execute(self, sql, *parameters):
        if self.connection is None:
            raise ValueError('Cursor is closed')
        result = self.connection.query(sql, *parameters)
        self.description = None
        if hasattr(result, 'getresult'):
            rows = result.getresult()
            self._rows = iter(rows)
            self.rowcount = len(rows)
            self.description = tuple((field,) + (None,) * 6 for field in result.listfields())
        else:
            self._rows = iter(())
            self.rowcount = int(result) if str(result).isdigit() else -1

    def executemany(self, sql, parameters):
        count = 0
        for values in parameters:
            self.execute(sql, values)
            count = -1 if min(self.rowcount, count) < 0 else count + self.rowcount
        self.rowcount = count

    def fetchone(self):
        return next(self._rows, None)

    def fetchmany(self, size=None):
        return list(islice(self._rows, self.arraysize if size is None else size))

    def fetchall(self):
        return list(self._rows)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._rows)

    def close(self):
        self.connection = None
        self._rows = iter(())
