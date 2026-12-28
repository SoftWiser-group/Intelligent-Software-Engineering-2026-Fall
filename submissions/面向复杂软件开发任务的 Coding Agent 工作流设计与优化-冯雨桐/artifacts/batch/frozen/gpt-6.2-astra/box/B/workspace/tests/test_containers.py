import unittest

from box import Box, BoxError, BoxKeyError, BoxList, BoxTypeError, BoxValueError, BoxWarning


class ContainerSlice(unittest.TestCase):
    def test_recursive_values_aliases_and_paths(self):
        rows = BoxList(({'user': {'name': name}} for name in ('Ada', 'Lin')),
                       default_box=True, box_dots=True)
        rows.append({'user': {'name': 'Sam'}})
        self.assertEqual([row.user.name for row in rows], ['Ada', 'Lin', 'Sam'])
        self.assertEqual(rows.to_list(), [{'user': {'name': n}} for n in ('Ada', 'Lin', 'Sam')])
        rows.clear()
        rows['[5].name'] = 'Grace'
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[5, 'name'], 'Grace')
        self.assertEqual(rows['[5].name'], 'Grace')
        self.assertIn('[5].name', rows._dotted_helper())
        wrapped = Box({'rows': rows}, box_dots=True)
        wrapped['rows[5].name'] = 'Ana'
        self.assertIn('rows[5].name', wrapped.keys(dotted=True))
        self.assertEqual(wrapped.rows[5].name, 'Ana')
        del wrapped['rows[5].name']
        self.assertNotIn('rows[5].name', wrapped)

        aliases = Box({'class': 1, '123-invalid': 2, 'InnerValue': 3}, camel_killer_box=True)
        self.assertEqual((aliases.xclass, aliases.x123_invalid, aliases.inner_value), (1, 2, 3))
        aliases.userName = 'root'
        self.assertEqual(aliases['user_name'], 'root')
        data = {'a-b': 1, 'a b': 2}
        self.assertEqual(Box(data).a_b, 2)
        with self.assertWarns(BoxWarning):
            Box(data, box_duplicates='warn')
        with self.assertRaises(BoxValueError):
            Box(data, box_duplicates='error')

    def test_defaults_freezing_and_dictionary_operators(self):
        bx = Box({'rows': [{}]}, default_box=True, default_box_create_on_get=False,
                 default_box_attr={'new': True}, box_recast={'port': int})
        row = bx.rows[0]
        self.assertTrue(row.missing.new)
        self.assertNotIn('missing', row)
        row.port = '5432'
        with self.assertRaises(BoxTypeError):
            row.port = 'invalid'
        self.assertEqual(row.port, 5432)
        with self.assertRaises(BoxKeyError):
            Box().missing
        frozen = Box({'rows': [{'value': 1}]}, frozen_box=True)
        with self.assertRaises(BoxError):
            frozen.rows[0].value = 2
        with self.assertRaises(BoxError):
            frozen.rows.append(1)

        left = Box({'a': {'x': 1}, 'keep': True, 'rows': [1, 2]})
        right = {'a': {'y': 2}, 'rows': [2, 3, 3]}
        self.assertEqual((left + right).a, {'x': 1, 'y': 2})
        self.assertEqual((left | right).a, {'y': 2})
        self.assertEqual(left - right, {'keep': True})
        self.assertEqual(left.a, {'x': 1})
        extended = left.copy()
        extended.merge_update(right, box_merge_lists='extend')
        self.assertEqual(extended.rows, [1, 2, 2, 3, 3])
        left.merge_update(right, box_merge_lists='unique')
        self.assertEqual(left.rows, [1, 2, 3])
        previous = left
        left += {'a': {'z': 3}}
        self.assertEqual(left.a, {'x': 1, 'y': 2, 'z': 3})
        left |= {'a': {}}
        self.assertIs(left, previous)
        self.assertEqual(left.a, {})
