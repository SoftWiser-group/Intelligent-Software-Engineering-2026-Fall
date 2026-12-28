import copy
import multiprocessing
import pickle
import threading
import unittest

from box import Box, BoxError, BoxKeyError, BoxList, BoxTypeError, ConfigBox, DDBox, SBox
from box.box import _camel_killer, _get_dot_paths, _recursive_tuples


def worker(value, queue):
    queue.put((value.service.port, value._box_config['frozen_box']))


class ContainerTests(unittest.TestCase):
    def test_mapping_inputs_and_methods(self):
        box = Box(zip(['a', 'b'], [1, 2]), c=3)
        self.assertEqual(box, Box(a=1, b=2, c=3))
        box.update(d={'v': 5})
        self.assertEqual(box.setdefault('d', 'unused').v, 5)
        self.assertEqual(box.popitem(), ('d', {'v': 5}))
        self.assertEqual(box.pop('unknown', 9), 9)
        box.clear()
        self.assertFalse(box)
        with self.assertRaises(BoxKeyError) as err:
            box['absent']
        self.assertEqual(err.exception.key, 'absent')
        self.assertFalse(hasattr(box, 'absent'))

    def test_key_aliases(self):
        box = Box({'Robin Hood: Men in Tights': {'imdb stars': 6.7},
                   'class': 1, 345: 2, ('hello', 3): 4, b'foo bar': 5})
        self.assertEqual(box.Robin_Hood_Men_in_Tights.imdb_stars, 6.7)
        self.assertEqual((box.xclass, box.x345, box.hello_3, box.foo_bar), (1, 2, 4, 5))
        self.assertEqual(box._safe_attr('123-invalid'), 'x123_invalid')
        box.xclass = 99
        self.assertEqual(box['class'], 99)
        del box.foo_bar
        self.assertNotIn(b'foo bar', box)
        box['items'] = 'reserved'
        self.assertTrue(callable(box.items))

    def test_alias_collisions(self):
        keys = {'a+b': 1, 'a-b': 2}
        with self.assertRaises(BoxError):
            Box(keys, box_duplicates='error')
        with self.assertWarns(UserWarning):
            box = Box(keys, box_duplicates='warn')
        self.assertEqual(box.a_b, 2)
        del box.a_b
        self.assertEqual(box.a_b, 1)

    def test_camel_case_and_conversion_opt_out(self):
        box = Box(camel_killer_box=True, conversion_box=False)
        box.DeadCamel = 3
        self.assertEqual(box['dead_camel'], box.DeadCamel)
        box['bad-key'] = 0
        self.assertFalse(hasattr(box, 'bad_key'))
        self.assertEqual(_camel_killer('HTTPServerID'), 'http_server_id')

    def test_paths_namespace_and_cache(self):
        data = Box({'rows': [{'k': 'first'}]}, box_dots=True, box_namespace=('app',), maxsize=3)
        self.assertEqual(list(_get_dot_paths(data)), ['rows', 'rows[0]', 'rows[0].k'])
        self.assertEqual(data.rows[0]._box_config['box_namespace'], ('app', 'rows', 0))
        data['rows[-1].k'] = 42
        self.assertIn('rows[0].k', data)
        del data['rows[0].k']
        self.assertNotIn('rows[0].k', data)
        self.assertEqual(data._box_config['_path_parser'].cache_info().maxsize, 3)

    def test_defaults(self):
        box = Box({'one': None}, default_box=True, default_box_attr={'hi': 'there'})
        self.assertEqual(box.one.hi, 'there')
        box.second.hi = 9
        self.assertEqual(box.other.hi, 'there')
        box = Box(default_box=True, default_box_create_on_get=False)
        branch = box.deep.config
        self.assertFalse(box)
        branch.enabled = True
        self.assertEqual(box, {'deep': {'config': {'enabled': True}}})
        self.assertFalse(hasattr(box, '__nonexistent__'))
        self.assertIsNone(Box({'one': None}, default_box=True, default_box_none_transform=False).one)

    def test_recast_intact_and_tuples(self):
        raw = []
        box = Box({'x': raw, 'port': '443'}, box_intact_types=(list,), box_recast={'port': int})
        self.assertIs(box.x, raw)
        self.assertEqual(box.port, 443)
        with self.assertRaises(BoxTypeError):
            box.port = 'invalid'
        self.assertEqual(box.port, 443)
        self.assertEqual(Box(t=({'x': 1},), modify_tuples_box=True).t[0].x, 1)
        self.assertIsInstance(_recursive_tuples(({'x': 1},), ConfigBox)[0], ConfigBox)

    def test_deep_merge_and_operators(self):
        a = Box(c=1, d={'sub': 1}, e=1)
        b = {'d': {'val': 2}, 'e': 4}
        self.assertEqual((a + b).d, {'sub': 1, 'val': 2})
        self.assertEqual((a | b).d, {'val': 2})
        self.assertEqual(a - b, {'c': 1})
        self.assertEqual(a.d, {'sub': 1})
        a += b
        a |= {'d': {}}
        self.assertEqual(a.d, {})
        a.arr = [1]
        a.merge_update(arr=[1, 2, 2], box_merge_lists='unique')
        a.merge_update(arr=[2, 4], box_merge_lists='extend')
        self.assertEqual(a.arr, [1, 2, 2, 4])

    def test_frozen(self):
        box = Box(a=[{'sub': 2}], frozen_box=True)
        self.assertIsInstance(box.a, tuple)
        with self.assertRaises(BoxError):
            box.new = 2
        with self.assertRaises(BoxError):
            box.a[0].clear()
        self.assertEqual(hash(box), hash(box.copy()))
        for change in (lambda x: x.append(0), lambda x: x.sort(), lambda x: x.__delitem__(0)):
            with self.assertRaises(BoxError):
                change(BoxList([3, 2], frozen_box=True))

    def test_list_mutation(self):
        box = BoxList({'v': i} for i in range(3))
        box.extend([{'v': 4}])
        box[1:2] = [{'v': 5}]
        box.insert(0, {'v': 10})
        self.assertEqual([v.v for v in box], [10, 0, 5, 2, 4])
        self.assertEqual(box['[0].v'], box[0, 'v'])
        box['[1].v'] = 15
        del box['[2].v']
        self.assertEqual(box.to_list()[1:3], [{'v': 15}, {}])
        self.assertIn('[1].v', box._dotted_helper())
        box = BoxList(default_box=True)
        box['[5].k'] = 'v'
        self.assertEqual((len(box), box[5].k), (6, 'v'))

    def test_variants(self):
        box = SBox({'inner': {'CamelCase': 2}}, camel_killer_box=True)
        self.assertIsInstance(box.inner, SBox)
        self.assertEqual(box.inner.camel_case, 2)
        self.assertEqual(Box.from_json(box.json), box.dict)
        self.assertEqual(box.absent, {})
        box = DDBox(code=42)
        self.assertEqual(box[42], 'code')
        box['rows[1].field'] = 5
        self.assertEqual(box.rows[1].field, 5)

    def test_typed_config_and_environment(self):
        config = ConfigBox(bb={'a': 'yes', 'b': 'false', 'p': '34', 'f': '5.5', 'l': '4,5,6,7,8'})
        self.assertTrue(config.bb.bool('a'))
        self.assertFalse(config.bb.bool('b'))
        self.assertEqual(config.bb.int('p'), 34)
        self.assertEqual(config.bb.float('f'), 5.5)
        self.assertEqual(config.bb.list('l'), [4, 5, 6, 7, 8])
        self.assertEqual(config.bb.getboolean('missing', True), True)
        config.update_from_env('APP_', environ={'APP_DB__PORT': '5543', 'IGNORE': 'x'})
        self.assertEqual(config.db.getint('port'), 5543)
        self.assertNotIn('ignore', config)

    def test_graph_copy_pickle(self):
        value = {'arr': []}
        value['arr'].append(value)
        box = Box(value)
        self.assertIs(box, box.arr[0])
        result = box.to_dict()
        self.assertIs(result, result['arr'][0])
        for cloned in (copy.deepcopy(box), pickle.loads(pickle.dumps(box))):
            self.assertIs(cloned, cloned.arr[0])
            self.assertIsNot(cloned, box)

    def test_process_transfer(self):
        context = multiprocessing.get_context('spawn')
        queue = context.Queue()
        child = context.Process(target=worker, args=(ConfigBox(service={'port': 8000}, frozen_box=True), queue))
        child.start()
        try:
            self.assertEqual(queue.get(timeout=15), (8000, True))
        finally:
            child.join(timeout=10)
            if child.is_alive():
                child.terminate()
                child.join()
            queue.close()
        self.assertEqual(child.exitcode, 0)

    def test_threaded_assignment(self):
        box = Box()
        threads = [threading.Thread(target=box.__setitem__, args=(f't_{i}', i)) for i in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(set(box.values()), set(range(8)))
