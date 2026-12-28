import copy
import multiprocessing
import pickle
import unittest
import warnings

from box import Box, BoxError, BoxKeyError, BoxList, BoxTypeError, BoxValueError, BoxWarning, ConfigBox, DDBox, SBox
from box.box import _camel_killer, _get_dot_paths, _recursive_tuples


def take_box(source, result):
    box = source.get(timeout=10)
    result.put((type(box).__name__, box['nested[0].value']))


class BoxTests(unittest.TestCase):
    def test_constructor_and_dict_methods(self):
        box = Box(zip(['first', 'second'], [1, 2]), third=3)
        box.update([('first', 0), ('fourth', {'hello': 'world'})])
        self.assertEqual(list(box), ['first', 'second', 'third', 'fourth'])
        self.assertEqual(box.first, 0)
        self.assertEqual(box.fourth.hello, 'world')
        self.assertEqual(box.popitem()[0], 'fourth')
        box.setdefault('fifth', [1])
        self.assertIsInstance(box.fifth, BoxList)
        self.assertEqual(box.setdefault('fifth', 4), [1])
        self.assertEqual(box.pop('second'), 2)
        self.assertEqual(box.pop('second', 8), 8)
        del box.third
        self.assertEqual(box.to_dict(), {'first': 0, 'fifth': [1]})
        self.assertIsInstance(box.copy(), Box)
        self.assertEqual(Box.fromkeys('ab', 0), {'a': 0, 'b': 0})
        box.clear()
        self.assertFalse(box)

    def test_safe_names_and_camel_case(self):
        box = Box({'123-cat': 1, 'class': 2, 'Hello world': 3, (2, 'p'): 4, b'test': 5})
        self.assertEqual((box.x123_cat, box.xclass, box.Hello_world, box.x2_p, box.test), (1, 2, 3, 4, 5))
        self.assertIn('x123_cat', dir(box))
        box.Hello_world = 6
        self.assertEqual(box['Hello world'], 6)
        del box.Hello_world
        self.assertNotIn('Hello world', box)
        box['items'] = 10
        self.assertTrue(callable(box.items))
        self.assertEqual(box['items'], 10)
        case = Box({'firstName': {'XMLName': 'value'}}, camel_killer_box=True, conversion_box=False)
        self.assertEqual(case.first_name.xml_name, 'value')
        case.LastName = 'Doe'
        self.assertEqual(case['last_name'], 'Doe')
        self.assertEqual(_camel_killer('getHTTPResponse'), 'get_http_response')

    def test_duplicate_safe_names(self):
        with self.assertRaises(BoxValueError):
            Box({'x-y': 1, 'x y': 2}, box_duplicates='error')
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter('always')
            box = Box({'x-y': 1, 'x y': 2}, box_duplicates='warn')
        self.assertTrue(issubclass(seen[0].category, BoxWarning))
        self.assertEqual(box.x_y, 2)
        del box.x_y
        self.assertEqual(box.x_y, 1)

    def test_default_factory_and_none(self):
        box = Box({'unset': None}, default_box=True)
        self.assertIsNone(box.get('absent'))
        self.assertNotIn('absent', box)
        box.unset.section.name = 'testing'
        self.assertEqual(box['unset']['section']['name'], 'testing')
        separate = Box(default_box=True, default_box_attr={'nested': []})
        separate.first.nested.append(1)
        self.assertEqual(separate.second.nested, [])
        lazy = Box(default_box=True, default_box_attr=list, default_box_create_on_get=False)
        self.assertIsInstance(lazy.example, BoxList)
        self.assertNotIn('example', lazy)
        self.assertIsNone(Box({'k': None}, default_box=True, default_box_none_transform=False).k)
        with self.assertRaises(BoxKeyError) as caught:
            Box().unknown
        self.assertEqual(caught.exception.key, 'unknown')
        self.assertFalse(hasattr(box, '__unknown__'))

    def test_paths(self):
        box = Box({'a': [{'b': [1, 2]}], 'a.label': 3}, box_dots=True)
        self.assertEqual(box['a[-1].b[0]'], 1)
        self.assertEqual(box['a.label'], 3)
        self.assertIn('a[0].b[1]', box)
        box['a[0].b[1]'] = 4
        self.assertEqual(box.a[0].b[1], 4)
        del box['a[0].b[0]']
        self.assertEqual(box['a[0].b'], [4])
        self.assertEqual(list(_get_dot_paths(box)), ['a', 'a[0]', 'a[0].b', 'a[0].b[0]', 'a.label'])
        self.assertEqual(box.keys(dotted=True), list(_get_dot_paths(box)))
        self.assertEqual(dict(box.items(dotted=True))['a.label'], 3)
        self.assertIsNone(box.get('a[1].b'))
        with self.assertRaises(BoxKeyError):
            box['a[0]x']
        generated = Box(box_dots=True, default_box=True)
        generated['a.items[2].setting'] = 'x'
        self.assertEqual(generated['a.items[2].setting'], 'x')

    def test_conversion_and_namespace(self):
        class Custom(Box):
            def total(self):
                return sum(self.values())

        raw_list = [{'x': '1'}]
        box = Box(box_intact_types=(list,), box_recast={'id': int, 'enabled': bool},
                  modify_tuples_box=True, box_class=Custom, box_namespace=('app', 'settings'))
        box.update(id='1', enabled='false', raw=raw_list, nested=({'id': '2'},))
        self.assertIs(box.raw, raw_list)
        self.assertEqual(box.id, 1)
        self.assertIs(box.enabled, False)
        self.assertIsInstance(box.nested[0], Custom)
        self.assertEqual(box.nested[0].total(), 2)
        self.assertEqual(box.nested[0]._box_config['box_namespace'], ('app', 'settings', 'nested', 0))
        self.assertIsInstance(_recursive_tuples(({'key': 1},))[0], Box)
        with self.assertRaises(BoxTypeError) as caught:
            box.id = 'x'
        self.assertIsInstance(caught.exception.__cause__, ValueError)

    def test_merge_modes_and_operators(self):
        left = Box(c=1, d={'sub': 1}, e=1)
        right = {'d': {'val': 2}, 'e': 4}
        self.assertEqual(left + right, {'c': 1, 'd': {'sub': 1, 'val': 2}, 'e': 4})
        self.assertEqual(left.d, {'sub': 1})
        self.assertEqual(left | right, {'c': 1, 'd': {'val': 2}, 'e': 4})
        self.assertEqual(right | left, {'c': 1, 'd': {'sub': 1}, 'e': 1})
        self.assertIsInstance(right | left, Box)
        self.assertEqual(left - ['e', 'd'], {'c': 1})
        left += right
        self.assertEqual(left.d, {'sub': 1, 'val': 2})
        left |= right
        self.assertEqual(left.d, {'val': 2})
        left -= {'e': 0}
        self.assertNotIn('e', left)
        left.entries = [1]
        left.merge_update({'entries': [1, 2]}, box_merge_lists='unique')
        self.assertEqual(left.entries, [1, 2])
        left.merge_update(entries=[1], box_merge_lists='extend')
        self.assertEqual(left.entries, [1, 2, 1])
        left.merge_update(entries=[4])
        self.assertEqual(left.entries, [4])

    def test_frozen_mutators_and_export(self):
        box = Box(x=[{'nested': {'port': 42}}], frozen_box=True)
        for mutation in (
            lambda: box.clear(), lambda: box.pop('x'), lambda: box.popitem(),
            lambda: box.__delitem__('x'), lambda: box.update(y=2), lambda: box.__ior__({'y': 2}),
            lambda: box.setdefault('new', []), lambda: box.x[0].nested.__setitem__('port', 3),
        ):
            with self.subTest(mutation=mutation), self.assertRaises(BoxError):
                mutation()
        self.assertEqual(box.to_dict(), {'x': [{'nested': {'port': 42}}]})
        self.assertEqual(hash(box.copy()), hash(box))
        self.assertEqual((box | {'more': 1}).more, 1)
        self.assertEqual((box - {'x': 0}).to_dict(), {})
        self.assertEqual((box + {'more': 1}).more, 1)

    def test_copy_pickle_and_process(self):
        box = Box({'nested': [{'value': 'yes'}]}, box_dots=True, frozen_box=True)
        for clone in (copy.copy(box), copy.deepcopy(box), pickle.loads(pickle.dumps(box))):
            self.assertEqual(clone['nested[0].value'], 'yes')
            self.assertTrue(clone._box_config['frozen_box'])
        ctx = multiprocessing.get_context('spawn')
        source, result = ctx.Queue(), ctx.Queue()
        process = ctx.Process(target=take_box, args=(source, result))
        process.start()
        try:
            source.put(box)
            self.assertEqual(result.get(timeout=10), ('Box', 'yes'))
            process.join(10)
            self.assertEqual(process.exitcode, 0)
        finally:
            if process.is_alive():
                process.terminate()
                process.join(10)
            source.close()
            result.close()


class BoxListTests(unittest.TestCase):
    def test_paths_and_mutations(self):
        values = BoxList([{'a': [1, 2]}, [3]], default_box=True)
        self.assertEqual(values[0, 'a', -1], 2)
        self.assertEqual(values['[0].a[1]'], 2)
        self.assertEqual(values._dotted_helper(), ['[0]', '[0].a', '[0].a[0]', '[0].a[1]', '[1]', '[1][0]'])
        values['[5].key'] = 'value'
        self.assertEqual(values[5].key, 'value')
        values[0, 'a', 1] = {'z': 4}
        self.assertEqual(values[0].a[1].z, 4)
        del values['[0].a[0]']
        self.assertEqual(values[0].a.to_list(), [{'z': 4}])
        with self.assertRaises(BoxKeyError):
            values['nonsense']
        values.insert(0, {'inserted': True})
        values.append({'appended': True})
        values.extend([{'extended': True}])
        self.assertTrue(values.pop().extended)
        self.assertTrue(values[0].inserted)
        self.assertTrue(values[-1].appended)
        values[0:1] = [{'sliced': True}]
        self.assertTrue(values[:1][0].sliced)
        self.assertEqual((values + [{'x': 1}])[-1].x, 1)
        self.assertEqual((values * 2).to_list(), values.to_list() * 2)

    def test_frozen_list(self):
        values = BoxList([{'a': [1]}], frozen_box=True)
        for mutation in (
            lambda: values.append(1), lambda: values.extend([1]), lambda: values.insert(0, 1),
            lambda: values.__setitem__(0, 1), lambda: values.__delitem__(0), lambda: values.pop(),
            lambda: values.sort(), lambda: values.reverse(), lambda: values.remove(values[0]),
            lambda: values.__imul__(2), lambda: values.clear(),
        ):
            with self.subTest(mutation=mutation), self.assertRaises(BoxError):
                mutation()
        self.assertEqual(values.to_list(), [{'a': [1]}])
        self.assertEqual(pickle.loads(pickle.dumps(values)), values)


class VariantTests(unittest.TestCase):
    def test_config_types_defaults_and_environment(self):
        config = ConfigBox(bb={'enabled': 'yes', 'port': '5432', 'timeout': '2.5', 'hosts': '4,5,6'})
        self.assertTrue(config.bb.bool('enabled'))
        self.assertEqual(config.bb.int('port'), 5432)
        self.assertEqual(config.bb.float('timeout'), 2.5)
        self.assertEqual(config.bb.list('hosts'), [4, 5, 6])
        self.assertEqual(config.bb.getint('missing', 7), 7)
        self.assertEqual(config.bb.getfloat('missing', fallback=9.5), 9.5)
        self.assertIs(config.bb.getboolean('missing', True), True)
        env = {'APP_DB__PORT': '80', 'APP_DB__READY': 'false', 'APP_NAME': 'testing', 'OTHER': 'ignore'}
        loaded = ConfigBox.from_env('APP_', environ=env).with_defaults({'db': {'host': 'localhost'}})
        self.assertEqual(loaded.db.host, 'localhost')
        self.assertIs(loaded.db.ready, False)
        self.assertIs(loaded.validate({'db': {'port': int, 'host': lambda text: bool(text)}}), loaded)
        loaded.update_from_env('APP_', environ={'APP_DB__PORT': '81'})
        self.assertEqual(loaded.db.port, 81)
        self.assertEqual(loaded.name, 'testing')

    def test_sbox_and_ddbox(self):
        safe = SBox({'nested': {'versionID': '1'}}, camel_killer=True)
        self.assertIsInstance(safe.nested, SBox)
        self.assertEqual(safe.nested.version_id, '1')
        self.assertIsNone(safe.missing)
        self.assertNotIn('missing', safe)
        self.assertEqual(SBox.from_json(safe.j()), safe)
        reverse = DDBox(first='x', second='x', third=1)
        self.assertEqual(reverse['first'], 'x')
        self.assertEqual(reverse['x'], 'first')
        self.assertEqual(reverse[1], 'third')
        self.assertEqual(reverse.keys_for('x'), ['first', 'second'])
        reverse['x'] = 'direct'
        self.assertEqual(reverse['x'], 'direct')
        reverse.unknown.deep = 5
        self.assertEqual(reverse.unknown.deep, 5)
