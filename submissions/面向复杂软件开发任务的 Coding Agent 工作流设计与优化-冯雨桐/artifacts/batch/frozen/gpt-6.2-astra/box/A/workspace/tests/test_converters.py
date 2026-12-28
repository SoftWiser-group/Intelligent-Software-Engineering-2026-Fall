import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from box import Box, BoxError, BoxList, ConfigBox, box_from_file, box_from_string
from box import converters


class ConverterTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.box = Box(user={'name': 'Zoë', 'roles': ['admin']})
        self.rows = BoxList([{'order': 1, 'name': 'Zoë'}, {'order': 2, 'name': 'Bo'}])

    def check_format(self, fmt):
        for value in (self.box, self.rows):
            with self.subTest(fmt=fmt, container=type(value).__name__):
                writer = getattr(value, 'to_' + fmt)
                reader = getattr(type(value), 'from_' + fmt)
                data = writer()
                self.assertEqual(reader(data), value)
                path = self.root / f'data.{fmt}'
                self.assertIsNone(writer(path))
                self.assertEqual(reader(filename=path), value)
                if fmt != 'toml' or isinstance(value, Box):
                    self.assertIsInstance(box_from_string(data, fmt), type(value))
                    self.assertEqual(box_from_file(path), value)

    def test_json(self):
        self.check_format('json')
        path = self.root / 'config.unknown'
        self.box.to_json(path, encoding='utf-16', indent=2, ensure_ascii=False)
        self.assertEqual(box_from_file(path, 'json', encoding='utf-16', box_class=ConfigBox), self.box)
        self.assertIsInstance(ConfigBox.from_json(self.box.to_json()).user, ConfigBox)

    @unittest.skipUnless(converters.yaml_library, 'optional YAML dependency')
    def test_yaml(self):
        self.check_format('yaml')
        self.assertEqual(box_from_string('name: Zoë', 'yml').name, 'Zoë')
        with self.assertRaises(BoxError):
            Box.from_yaml('!!python/object:builtins.object {}')

    @unittest.skipUnless(converters.toml_read_library and converters.toml_write_library, 'optional TOML dependencies')
    def test_toml(self):
        self.check_format('toml')
        serialized = self.rows.to_toml(key_name='records')
        self.assertEqual(BoxList.from_toml(serialized, key_name='records'), self.rows)

    @unittest.skipUnless(converters.msgpack, 'optional MessagePack dependency')
    def test_msgpack(self):
        self.check_format('msgpack')
        value = Box({42: b'\xff'})
        self.assertEqual(Box.from_msgpack(value.to_msgpack()), value)

    def test_json_lines(self):
        path = self.root / 'data.jsonl'
        self.rows.to_json(path, multiline=True)
        self.assertEqual(len(path.read_text().splitlines()), 2)
        self.assertEqual(box_from_file(path), self.rows)
        self.assertEqual(BoxList.from_json(self.rows.to_json(multiline=True), multiline=True), self.rows)

    def test_csv(self):
        path = self.root / 'data.csv'
        self.rows.to_csv(path, delimiter=';')
        parsed = BoxList.from_csv(filename=path, delimiter=';')
        self.assertEqual(parsed[0], {'order': '1', 'name': 'Zoë'})
        self.assertEqual(box_from_file(path, delimiter=';'), parsed)

    def test_atomic_file_failures(self):
        path = self.root / 'config.json'
        self.box.to_json(path)
        original = path.read_bytes()
        with self.assertRaises(TypeError):
            Box(bad=object()).to_json(path)
        with patch('box.converters.os.replace', side_effect=PermissionError('denied')):
            with self.assertRaises(PermissionError):
                Box(changed=True).to_json(path)
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_validation_and_errors(self):
        for source in ('null', '42', 'invalid'):
            with self.assertRaises(BoxError):
                box_from_string(source)
        with self.assertRaises(BoxError):
            Box.from_json('[]')
        with self.assertRaises(BoxError):
            BoxList.from_json('{}')
        with self.assertRaises(BoxError):
            box_from_string('{}', 'unknown')
        with self.assertRaises(FileNotFoundError):
            box_from_file(self.root / 'missing.json')
        with self.assertRaises(BoxError) as err:
            Box.from_json('{bad')
        self.assertIsInstance(err.exception.__cause__, json.JSONDecodeError)
        with patch('box.converters.msgpack', None):
            with self.assertRaisesRegex(BoxError, 'msgpack'):
                self.box.to_msgpack()
