import multiprocessing
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from box import (Box, BoxError, BoxList, BoxTypeError, ConfigBox, DDBox, SBox,
                 box_from_file, box_from_string)


def echo_config(incoming, outgoing):
    outgoing.put(incoming.get(timeout=10))


class ConfigurationTests(unittest.TestCase):
    def test_environment_overlay_and_getters(self):
        settings = ConfigBox(box_namespace=('app',), default_box=True)
        settings.app.database.host = 'localhost'
        env = {'APP_DATABASE__ENABLED': 'no', 'APP_DATABASE__RETRIES': '4,5,6', 'OTHER': 'x'}
        settings.update_from_env(prefix='APP_', environ=env)
        database = settings.app.database
        self.assertIsInstance(database, ConfigBox)
        self.assertFalse(database.bool('enabled'))
        self.assertEqual(database.list('retries'), [4, 5, 6])
        self.assertEqual(database.getint('port', 5432), 5432)
        self.assertNotIn('port', database)
        self.assertEqual(database.host, 'localhost')
        self.assertNotIn('other', settings.app)
        self.assertEqual(ConfigBox.from_env('APP_', environ=env).database.enabled, 'no')

    def test_shorthand_and_reverse_lookup(self):
        short = SBox({'inner': {'CamelCase': 'item'}}, camel_killer_box=True)
        self.assertIsInstance(short.inner, SBox)
        self.assertEqual(short.inner.camel_case, 'item')
        self.assertEqual(Box.from_json(short.json), short)
        indexed = DDBox({'port': 5432})
        self.assertEqual(indexed[5432], 'port')
        indexed.database.host = 'localhost'
        self.assertEqual(indexed['database.host'], 'localhost')

    def test_process_queue_preserves_nested_configuration(self):
        ctx = multiprocessing.get_context('spawn')
        incoming, outgoing = ctx.Queue(), ctx.Queue()
        proc = ctx.Process(target=echo_config, args=(incoming, outgoing))
        proc.start()
        try:
            original = ConfigBox({'Rows': [{'Port': '3'}]}, frozen_box=True,
                                 camel_killer_box=True, box_recast={'port': int})
            incoming.put(original)
            restored = outgoing.get(timeout=15)
            self.assertEqual(restored, original)
            self.assertIsInstance(restored.rows[0], ConfigBox)
            self.assertEqual(restored.rows[0].port, 3)
            self.assertEqual(restored._box_config, original._box_config)
            with self.assertRaises(BoxError):
                restored.rows.append({})
        finally:
            proc.join(timeout=5)
            if proc.is_alive():
                proc.terminate()
                proc.join()
            incoming.close()
            outgoing.close()
        self.assertEqual(proc.exitcode, 0)


class PersistenceTests(unittest.TestCase):
    def round_trip(self, fmt):
        data = ConfigBox({'users': [{'name': 'Zoë'}]})
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'users.' + fmt)
            dump = getattr(data, 'to_' + fmt)
            try:
                encoded = dump()
            except BoxError as exc:
                if str(exc).startswith('Install box['):
                    self.skipTest(str(exc))
                raise
            self.assertEqual(box_from_string(encoded, fmt), data)
            self.assertIsNone(dump(filename=path))
            self.assertEqual(box_from_file(path).users[0].name, 'Zoë')
            read = getattr(ConfigBox, 'from_' + fmt)
            self.assertIsInstance(read(filename=path).users[0], ConfigBox)

    def test_json(self):
        self.round_trip('json')
        with self.assertRaises(BoxTypeError):
            Box.from_json('[]')
        self.assertIsInstance(box_from_string('[]', 'json'), BoxList)

    def test_yaml(self):
        self.round_trip('yaml')

    def test_msgpack(self):
        self.round_trip('msgpack')

    def test_toml(self):
        self.round_trip('toml')
        rows = BoxList([{'user': 'Alice'}])
        text = rows.to_toml(key_name='users')
        self.assertEqual(BoxList.from_toml(text, key_name='users'), rows)
        self.assertEqual(Box.from_toml(text).users, rows)

    def test_atomic_replacement_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'config.json')
            Box(port=123).to_json(path)
            with patch('box.converters.os.replace', side_effect=OSError('replace failed')):
                with self.assertRaises(OSError):
                    Box(port=456).to_json(path)
            self.assertEqual(Box.from_json(filename=path).port, 123)
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_csv_and_multiline_json(self):
        rows = BoxList([{'name': 'a,b'}, {'name': 'on\ntwo lines'}])
        self.assertEqual(BoxList.from_csv(rows.to_csv()), rows)
        encoded = rows.to_json(multiline=True)
        self.assertEqual(len(encoded.splitlines()), 2)
        self.assertEqual(BoxList.from_json(encoded, multiline=True), rows)
