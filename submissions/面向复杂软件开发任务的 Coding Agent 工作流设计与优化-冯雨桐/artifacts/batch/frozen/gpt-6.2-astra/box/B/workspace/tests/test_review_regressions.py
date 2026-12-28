import unittest

from box import Box, BoxError, BoxKeyError, BoxValueError, BoxWarning, DDBox


class ReviewRegressionTests(unittest.TestCase):
    def test_normalized_key_collisions(self):
        data = {'userName': 1, 'user_name': 2}
        for conversion in (False, True):
            opts = dict(camel_killer_box=True, conversion_box=conversion)
            with self.assertRaisesRegex(BoxValueError, 'userName'):
                Box(data, box_duplicates='error', **opts)
            with self.assertWarns(BoxWarning):
                warned = Box(data, box_duplicates='warn', **opts)
            self.assertEqual(warned.user_name, 2)
            self.assertEqual(Box(data, **opts), {'user_name': 2})
            strict = Box({'userName': 1}, box_duplicates='error', **opts)
            strict['userName'] = 3
            with self.assertRaises(BoxValueError):
                strict.update(user_name=4)
            self.assertEqual(strict.user_name, 3)
            del strict.user_name
            strict['user_name'] = 5
            self.assertEqual(strict.userName, 5)

    def test_union_preserves_cast_values(self):
        def prefix(value):
            return f'id:{value}'

        for frozen in (False, True):
            b = Box({'id': 7, 'rows': [{'id': 8}]}, box_recast={'id': prefix}, frozen_box=frozen)
            self.assertEqual((b | {}).id, 'id:7')
            self.assertEqual(({} | b).id, 'id:7')
            merged = b | {'child': {'id': 9}}
            self.assertEqual(merged.rows[0].id, 'id:8')
            self.assertEqual(merged.child.id, 'id:9')
            if frozen:
                with self.assertRaises(BoxError):
                    merged.child.id = 0

    def test_reverse_subscript_for_unhashable_values(self):
        d = DDBox(owner=[1, 2], configuration={'enabled': True})
        self.assertEqual(d[[1, 2]], 'owner')
        self.assertEqual(d[{'enabled': True}], 'configuration')
        with self.assertRaises(BoxKeyError):
            d[[3]]
        d.second = [1, 2]
        with self.assertRaises(BoxValueError):
            d[[1, 2]]
