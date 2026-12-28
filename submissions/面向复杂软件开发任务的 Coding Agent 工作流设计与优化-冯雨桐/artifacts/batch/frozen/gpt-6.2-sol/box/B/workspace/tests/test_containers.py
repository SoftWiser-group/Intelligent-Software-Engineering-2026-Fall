import multiprocessing
import pickle
import unittest
import warnings
from unittest.mock import patch

from box import Box, BoxError, BoxKeyError, BoxList, BoxTypeError, BoxValueError, ConfigBox, DDBox, SBox
from box.box import _get_dot_paths


class ChildBox(Box):
    pass


def transfer_box(queue, result):
    box = queue.get(timeout=5)
    result.put((type(box).__name__, box['rows[0].value'], box._box_config['frozen_box']))


class ContainerTests(unittest.TestCase):
    def test_recursive_options_and_aliases(self):
        original = ['raw']
        box = Box({'needs space': {'class': 2}, 23: 'number', 'raw': original,
                   'entries': ({'b': 1},), 'items': 'key'}, box_class=ChildBox,
                  box_intact_types=(list,), modify_tuples_box=True)
        self.assertIs(box.raw, original)
        self.assertIsInstance(box.needs_space, ChildBox)
        self.assertIsInstance(box.entries[0], ChildBox)
        self.assertEqual((box.needs_space.xclass, box.x23, box['items']), (2, 'number', 'key'))
        self.assertTrue(callable(box.items))
        with warnings.catch_warnings(record=True) as recorded:
            warnings.simplefilter('always')
            duplicate = Box({'a name': 1, 'a-name': 2}, box_duplicates='warn')
        self.assertEqual(len(recorded), 1)
        self.assertEqual(duplicate.a_name, 1)
        with self.assertRaises(BoxValueError):
            Box({'a name': 1, 'a-name': 2}, box_duplicates='error')
        box = Box(camel_killer_box=True, box_recast={'user_id': int})
        box.userId = '7'
        self.assertEqual(box.user_id, 7)
        with self.assertRaises(BoxTypeError) as failure:
            box.userId = 'bad'
        self.assertIsInstance(failure.exception.__cause__, ValueError)

    def test_defaults_variants_and_paths(self):
        box = Box({'job.name': 'literal', 'job': {'name': 'nested'}, 'default': None},
                  box_dots=True, default_box=True, default_box_create_on_get=False)
        self.assertEqual(box['job.name'], 'literal')
        del box['job.name']
        self.assertEqual(box['job.name'], 'nested')
        self.assertIsInstance(box.default, Box)
        self.assertEqual(box.missing, {})
        self.assertNotIn('missing', box)
        box['rows[2].value'] = 8
        self.assertEqual(box.rows[-1, 'value'], 8)
        self.assertIn('rows[2].value', list(_get_dot_paths(box)))
        self.assertIsNone(SBox().absent)
        self.assertEqual(DDBox(a=1)[1], 'a')
        self.assertEqual(DDBox({'a': 1, 1: 'direct'})[1], 'direct')
        with self.assertRaises(BoxKeyError) as failure:
            DDBox(a=1, b=1)[1]
        self.assertEqual(failure.exception.key, 1)

    def test_merges_and_config_validation(self):
        top = Box(settings={'port': 80, 'tags': ['dev']}, obsolete=True)
        update = {'settings': {'enabled': 'off', 'tags': ['dev', 'test']}}
        self.assertEqual((top + update).settings.port, 80)
        self.assertNotIn('port', (top | update).settings)
        self.assertNotIn('obsolete', top - {'obsolete': True})
        top.merge_update(update, box_merge_lists='unique')
        self.assertEqual(top.settings.tags, ['dev', 'test'])
        config = ConfigBox(top, box_namespace=('box_test',))
        with patch.dict('os.environ', {'BOX_TEST_SETTINGS_PORT': '8080'}):
            self.assertEqual(config.settings.int('port'), 8080)
        self.assertFalse(config.settings.bool('enabled'))
        self.assertEqual(config.settings.getint('absent', fallback=99), 99)
        config.settings.items_csv = '4,5,6'
        self.assertEqual(config.settings.list('items_csv'), [4, 5, 6])
        with self.assertRaises(BoxValueError):
            config.update_validated({'settings': {'port': 'bad'}}, {'settings': {'port': int}})
        self.assertEqual(config.settings.port, 80)

    def test_frozen_pickle_and_process_transfer(self):
        box = ConfigBox(rows=[{'value': 42}], frozen_box=True, box_dots=True)
        restored = pickle.loads(pickle.dumps(box))
        self.assertEqual(restored, box)
        self.assertIsInstance(restored.rows, BoxList)
        with self.assertRaises(BoxError):
            restored.rows[:] = []
        with self.assertRaises(BoxError):
            restored.rows[0].value = 5
        ctx = multiprocessing.get_context('spawn')
        queue, result = ctx.Queue(), ctx.Queue()
        process = ctx.Process(target=transfer_box, args=(queue, result))
        process.start()
        try:
            queue.put(box)
            self.assertEqual(result.get(timeout=10), ('ConfigBox', 42, True))
            process.join(5)
            self.assertEqual(process.exitcode, 0)
        finally:
            if process.is_alive():
                process.terminate()
                process.join()
            for channel in (queue, result):
                channel.close()
                channel.join_thread()
