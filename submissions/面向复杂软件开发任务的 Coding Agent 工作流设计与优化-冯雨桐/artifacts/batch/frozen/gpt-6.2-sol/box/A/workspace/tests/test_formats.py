import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from box import Box, BoxError, BoxList, BoxTypeError, BoxValueError, box_from_file, box_from_string
from box.converters import BOX_PARAMETERS, _from_toml, _to_json, _to_msgpack, _to_toml, _to_yaml
from box.converters import msgpack_available, toml_read_library, toml_write_library, yaml_available


class FormatTests(unittest.TestCase):
    def test_json_options_and_file_roundtrip(self):
        box = Box({'CaseName': [{'label': 'café'}]})
        self.assertIn('café', box.to_json(ensure_ascii=False))
        self.assertEqual(json.loads(_to_json(box.to_dict())), box)
        with TemporaryDirectory() as directory:
            file = Path(directory) / 'settings.json'
            self.assertIsNone(box.to_json(file, encoding='utf-16', ensure_ascii=False, indent=2))
            result = box_from_file(file, encoding='utf-16', camel_killer_box=True)
            self.assertEqual(result.case_name[0].label, 'café')
            self.assertEqual(Box.from_json(filename=file, encoding='utf-16'), box)
        self.assertEqual(Box.from_json('{"x": 1}', parse_int=str).x, '1')
        self.assertEqual(box_from_string(io.StringIO('{"x": 1}').getvalue()).x, 1)
        self.assertEqual(box_from_file(io.StringIO('{"x": 1}'), 'json').x, 1)
        with self.assertRaises(BoxTypeError):
            Box.from_json('[]')
        with self.assertRaises(BoxValueError):
            Box.from_json()
        with self.assertRaises(BoxError):
            box_from_file('filename.unknown')
        self.assertIn('box_dots', BOX_PARAMETERS)

    def test_atomic_failure_preserves_destination(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'test.json'
            Box(name='before').to_json(path)
            with patch('box.converters.os.replace', side_effect=OSError('test error')):
                with self.assertRaises(OSError):
                    Box(name='after').to_json(path)
            self.assertEqual(Box.from_json(filename=path).name, 'before')
            self.assertEqual(list(path.parent.iterdir()), [path])
            with self.assertRaises(UnicodeEncodeError):
                Box(name='café').to_json(path, encoding='ascii', ensure_ascii=False)
            self.assertEqual(Box.from_json(filename=path).name, 'before')
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_jsonl_and_csv(self):
        rows = BoxList([{'name': 'a;\nb', 'role': 'admin'}, {'name': 'b', 'role': 'user'}])
        self.assertEqual(BoxList.from_json(rows.to_json(multiline=True), multiline=True), rows)
        self.assertEqual(BoxList.from_csv(rows.to_csv(delimiter=';'), delimiter=';'), rows)
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / 'rows.csv'
            lines_path = Path(directory) / 'rows.jsonl'
            rows.to_csv(csv_path)
            rows.to_json(lines_path, multiline=True)
            for path in (csv_path, lines_path):
                self.assertEqual(box_from_file(path), rows)

    @unittest.skipUnless(yaml_available, 'YAML backend required')
    def test_yaml(self):
        rows = BoxList([{'name': 'admin'}])
        self.assertEqual(BoxList.from_yaml(rows.to_yaml(default_flow_style=False)), rows)
        self.assertEqual(box_from_string(_to_yaml({'name': 'admin'}), 'yaml').name, 'admin')
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'settings.yml'
            Box(user='admin').to_yaml(path)
            self.assertEqual(box_from_file(path).user, 'admin')

    @unittest.skipUnless(toml_read_library and toml_write_library, 'TOML backends required')
    def test_toml_list_with_named_key(self):
        box = Box({'inner': {'count': 4}})
        self.assertEqual(Box.from_toml(_to_toml(box.to_dict())), box)
        self.assertEqual(_from_toml(box.to_toml()), box)
        rows = BoxList([{'name': 'admin'}])
        serialized = rows.to_toml(key_name='rows')
        self.assertEqual(BoxList.from_toml(serialized, key_name='rows'), rows)
        self.assertEqual(box_from_string(serialized, 'toml', key_name='rows'), rows)
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'settings.toml'
            box.to_toml(path)
            self.assertEqual(box_from_file(path), box)

    @unittest.skipUnless(msgpack_available, 'MessagePack backend required')
    def test_msgpack_binary(self):
        box = Box({2: b'test bytes'})
        self.assertEqual(Box.from_msgpack(_to_msgpack(box.to_dict())), box)
        rows = BoxList([{'entry': b'abc'}])
        self.assertEqual(BoxList.from_msgpack(rows.to_msgpack()), rows)
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'rows.mpk'
            rows.to_msgpack(path)
            self.assertEqual(box_from_file(path), rows)
