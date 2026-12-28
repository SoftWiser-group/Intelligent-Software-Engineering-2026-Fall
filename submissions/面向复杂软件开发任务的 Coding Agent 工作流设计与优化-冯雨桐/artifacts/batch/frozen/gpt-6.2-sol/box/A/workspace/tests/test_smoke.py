import unittest

from box import Box, BoxError, BoxKeyError, BoxList, ConfigBox, DDBox, SBox, box_from_string
from box.converters import msgpack_available, toml_read_library, toml_write_library, yaml_available


class BuildSmokeTests(unittest.TestCase):
    def test_public_api(self):
        box = Box({'user': {'name': 'admin'}, 'rows': [{'port': 80}]}, box_dots=True)
        self.assertEqual(box.user.name, 'admin')
        self.assertIsInstance(box.rows, BoxList)
        self.assertEqual(box['rows[0].port'], 80)
        self.assertEqual(box_from_string(box.to_json()), box)
        self.assertEqual(ConfigBox(port='80').int('port'), 80)
        self.assertIsNone(SBox().missing)
        self.assertEqual(DDBox(web=80)[80], 'web')
        with self.assertRaises(BoxKeyError):
            box.missing
        with self.assertRaises(BoxError):
            Box(frozen_box=True).name = 'admin'

    def test_available_formats(self):
        box = Box(project={'name': 'test'})
        for fmt, available in (
            ('yaml', yaml_available), ('toml', toml_read_library and toml_write_library),
            ('msgpack', msgpack_available),
        ):
            if available:
                with self.subTest(fmt=fmt):
                    self.assertEqual(box_from_string(getattr(box, f'to_{fmt}')(), fmt), box)
        rows = BoxList([{'name': 'test'}])
        self.assertEqual(BoxList.from_csv(rows.to_csv()), rows)
