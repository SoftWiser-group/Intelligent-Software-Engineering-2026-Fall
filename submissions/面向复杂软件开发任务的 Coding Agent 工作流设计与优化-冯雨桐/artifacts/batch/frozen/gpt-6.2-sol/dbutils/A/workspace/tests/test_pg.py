"""Check the classic PyGreSQL surface and optional DB-API mode offline."""

from types import SimpleNamespace

from dbutils import PersistentPg, PooledPg, SimplePooledPg, SteadyPgConnection
from dbutils import steady_pg


class ClassicConnection:
    def __init__(self, dbname):
        self.db = SimpleNamespace(status=True, valid=True)
        self.dbname = dbname
        self.session = []
        self.num_queries = 0

    def query(self, sql):
        if sql.startswith('set '):
            self.session.append(sql.split()[1])
            return None
        if sql in ('begin', 'commit', 'rollback'):
            self.session.append(sql)
            return None
        self.num_queries += 1
        return sql.partition(' ')[2]

    def get_tables(self):
        return ['public.test']

    def close(self):
        self.db.status = self.db.valid = False


def test_classic_connections_reopen_and_support_transactions(monkeypatch):
    monkeypatch.setattr(steady_pg, 'pg', SimpleNamespace(DB=ClassicConnection))
    con = SteadyPgConnection(maxusage=2, setsession=['set timezone to UTC'], dbname='test')
    assert con.db.status and con.session == ['timezone']
    assert con.query('select first') == 'first'
    con.begin()
    assert con.query('select second') == 'second'
    assert con.query('select third') == 'third'
    con.end()
    assert con.session == ['timezone', 'begin', 'commit']
    assert con.query('select new connection') == 'new connection'
    assert con._usage == con.num_queries == 1
    assert con.get_tables() == ['public.test']
    con.reset()
    assert con._usage == con.num_queries == 0
    con.close()
    assert not con.db.status
    assert con.query('select restored') == 'restored'
    con.close()


def test_classic_pool_and_persistent_managers(monkeypatch):
    monkeypatch.setattr(steady_pg, 'pg', SimpleNamespace(DB=ClassicConnection))
    for manager in (PooledPg(mincached=1, dbname='test'), SimplePooledPg(1, dbname='test')):
        with manager.connection() as con:
            assert con.query('select ready') == 'ready'
        manager.close()
    manager = PersistentPg(dbname='test')
    con = manager.connection()
    assert con is manager.dedicated_connection()
    assert con.query('select ready') == 'ready'
    con.close()
    assert con.db.status
    manager.close()
    assert not con.db.status


def test_pg_wrappers_support_dbapi(driver):
    with PooledPg(creator=driver).connection() as con:
        with con.query('select') as cursor:
            assert cursor.fetchone() == ('select',)
    persist = PersistentPg(creator=driver)
    assert persist.connection().cursor().execute('select').fetchone() == ('select',)
    persist.close()
    with SimplePooledPg(1, creator=driver).connection() as con:
        cursor = con.cursor()
        assert cursor.execute('select').fetchone() == ('select',)
        cursor.close()
