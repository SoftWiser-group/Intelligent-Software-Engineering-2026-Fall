import importlib.util
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from box import (Box, BoxError, BoxKeyError, BoxList, BoxTypeError, BoxValueError, ConfigBox,
                 __version__, box_from_file, box_from_string)
from box import converters


class ConverterTests(unittest.TestCase):
    def test_json_options_and_shapes(self):
        self.assertRegex(__version__, r'^\d+\.\d+\.\d+$')
        data = ConfigBox.from_json('{"a": {"b": 2.5}}', box_dots=True, parse_float=Decimal)
        self.assertIsInstance(data.a, ConfigBox)
        self.assertEqual(data['a.b'], Decimal('2.5'))
        self.assertEqual(Box.from_json(Box(a={'b': 2}).to_json()), {'a': {'b': 2}})
        with self.assertRaises(BoxTypeError):
            Box.from_json('[]')
        with self.assertRaises(BoxTypeError):
            BoxList.from_json('{}')
        with self.assertRaises(BoxTypeError):
            box_from_string('42', 'json')
        with self.assertRaises(BoxValueError):
            box_from_string('{}', 'unsupported')

    def test_json_lines_and_csv(self):
        items = BoxList([{'name': 'one\u2028two'}, {'name': 'third'}])
        lines = items.to_json(multiline=True, ensure_ascii=False)
        self.assertEqual(BoxList.from_json('\n' + lines, multiline=True), items)
        self.assertEqual(box_from_string(lines, 'jsonl'), items)
        csv_text = 'name;count\r\n"a;b";5\r\nc;6\r\n'
        rows = BoxList.from_csv(csv_text, delimiter=';', box_recast={'count': int})
        self.assertEqual(rows[0].name, 'a;b')
        self.assertEqual(rows[1].count, 6)
        self.assertEqual(box_from_string(rows.to_csv(delimiter=';'), 'csv', delimiter=';')[0].count,
                         '5')

    def test_file_inference_binary_and_atomic_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'config.JSON'
            original = Box(café='é')
            self.assertIsNone(original.to_json(target, encoding='latin-1', ensure_ascii=False))
            self.assertEqual(box_from_file(target, encoding='latin-1'), original)
            self.assertEqual(box_from_file(target, 'json', encoding='latin-1'), original)
            with patch('box.converters.os.replace', side_effect=OSError('cannot replace')):
                with self.assertRaisesRegex(OSError, 'cannot replace'):
                    Box(new=True).to_json(target)
            self.assertEqual(box_from_file(target, encoding='latin-1'), original)
            self.assertEqual(list(Path(directory).iterdir()), [target])

    def test_yaml_is_safe(self):
        try:
            backend = converters._yaml_backend()
        except BoxError:
            self.skipTest('no YAML backend')
        config = ConfigBox(colors=['blue', 'green'])
        self.assertEqual(ConfigBox.from_yaml(config.to_yaml(default_flow_style=False)), config)
        self.assertIsInstance(box_from_string('- a\n- b\n', 'yml'), BoxList)
        with self.assertRaises(backend.constructor.ConstructorError) as failure:
            Box.from_yaml('key: !!python/name:builtins.print')
        self.assertIn('tag', str(failure.exception).lower())

    @unittest.skipUnless(converters.toml_read_library, 'no TOML reader')
    def test_toml_read_and_missing_array(self):
        self.assertEqual(converters._from_toml('[settings]\nport = 80'), {'settings': {'port': 80}})
        with self.assertRaises(BoxKeyError) as failure:
            BoxList.from_toml('other = []', key_name='items')
        self.assertEqual(failure.exception.key, 'items')

    @unittest.skipUnless(converters.toml_read_library and converters.toml_write_library,
                         'no complete TOML backend')
    def test_toml_round_trips(self):
        config = Box(settings={'port': 80, 'active': True})
        self.assertEqual(Box.from_toml(converters._to_toml(config)), config)
        rows = BoxList([{'id': 1}, {'id': 2}])
        text = rows.to_toml(key_name='rows')
        self.assertEqual(BoxList.from_toml(text, key_name='rows'), rows)
        self.assertEqual(box_from_string(text, 'toml', key_name='rows'), rows)

    @unittest.skipUnless(importlib.util.find_spec('msgpack'), 'no MessagePack backend')
    def test_msgpack_round_trips(self):
        config = Box({1: {'payload': b'value'}})
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / 'config.mpack'
            self.assertIsNone(config.to_msgpack(filename))
            self.assertEqual(box_from_file(filename), config)
        rows = BoxList([config.to_dict()])
        self.assertEqual(BoxList.from_msgpack(rows.to_msgpack()), rows)
        self.assertIsInstance(box_from_string(rows.to_msgpack(), 'msgpack'), BoxList)

    def test_optional_dependency_error(self):
        with patch('box.converters.importlib.import_module', side_effect=ImportError('absent')):
            for method, requirement in [(Box().to_yaml, 'PyYAML'), (Box().to_toml, 'tomli-w'),
                                        (Box().to_msgpack, 'msgpack')]:
                with self.subTest(requirement=requirement), self.assertRaisesRegex(BoxError, requirement):
                    method()
