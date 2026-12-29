"""Real local processes only. Run with bash check.sh -m unittest -v test_capture."""
import tempfile
import unittest
from pathlib import Path

from minisweagent.environments import get_environment
from obsview.environment import ObsViewLocalEnvironment, plan_tail
from obsview.model import ObsViewModel

TEST = '''from pathlib import Path
def test_example():
    with Path("hits").open("a") as f:
        f.write("x")
    print("captured diagnostic " * 700)
    assert 4 == 5
'''


class ExecutionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / 'test repo'
        self.project.mkdir()
        self.test = self.project / 'test_demo.py'
        self.test.write_text(TEST)
        self.env = get_environment(dict(environment_class='obsview.environment.ObsViewLocalEnvironment',
                                        cwd=str(self.root)))
        self.assertIsInstance(self.env, ObsViewLocalEnvironment)
        self.base = 'cd "test repo" && python -m pytest -p no:cacheprovider -q 2>&1'

    def capture(self, cmd):
        action = dict(command=cmd,tool_call_id='test')
        result = self.env.execute(action)
        self.assertEqual(action['command'],cmd)
        self.assertEqual(result['returncode'],0)
        self.assertEqual((self.project/'hits').read_text(),'x')
        self.assertEqual(result['extra']['capture_reason'],'verified')
        return action,result

    def observe(self, action, result, mode='indexed'):
        model = ObsViewModel(root=self.root,model_name='local-test',obs_mode=mode)
        return model.format_observation_messages(dict(extra=dict(actions=[action])),[result])[0]

    def test_end_to_end(self):
        action,r=self.capture(self.base+' | tail -3')
        cap=r['extra']['pytest_capture']
        self.assertEqual(cap['returncode'],1)
        self.assertEqual(r['output'],''.join(cap['output'].splitlines(True)[-3:]))
        self.assertTrue(cap['truncated'])
        self.assertNotIn('captured diagnostic',r['output'])
        m=self.observe(action,r)
        self.assertEqual(m['extra']['raw_output'],r['output'])
        self.assertEqual(m['extra']['returncode'],0)
        self.assertTrue(m['extra']['obs_routing']['compressed'])
        self.assertTrue(m['content'].startswith('[rc=1]'))
        self.assertIn('test_demo.py:6',m['content'])
        self.assertNotIn('captured diagnostic',m['content'])
        self.assertEqual(next((self.root/'.obs').glob('*.log')).read_text(),cap['output'])
        self.assertTrue(m['extra']['obs_routing']['used_full'])

    def test_no_truncation(self):
        a,r=self.capture(self.base+' | tail -n 500')
        self.assertFalse(r['extra']['pytest_capture']['truncated'])
        self.assertEqual(r['extra']['pytest_capture']['output'],r['output'])
        self.assertTrue(self.observe(a,r)['extra']['obs_routing']['used_full'])

    def test_cwd_prefix(self):
        a,r=self.capture(self.base.replace('&&','; pwd;')+' | tail -n3')
        self.assertTrue(r['output'].startswith(str(self.project)+'\n'))
        self.assertTrue(self.observe(a,r)['content'].startswith(str(self.project)+'\n[rc=1]'))

    def test_success_preserves_tail(self):
        self.test.write_text(TEST.replace('4 == 5','5 == 5'))
        a,r=self.capture(self.base+' | tail -1')
        self.assertEqual(r['extra']['pytest_capture']['returncode'],0)
        self.assertIn('1 passed',r['output'])
        self.assertFalse(self.observe(a,r)['extra']['obs_routing']['used_full'])

    def test_size_limit_never_retries(self):
        self.env.max_capture_bytes=20
        r=self.env.execute(dict(command=self.base+' | tail -3'))
        self.assertEqual(r['extra']['capture_reason'],'size_limit')
        self.assertNotIn('pytest_capture',r['extra'])
        self.assertEqual((self.project/'hits').read_text(),'x')
        self.assertIn('1 failed',r['output'])

    def test_unmerged_stderr_falls_back(self):
        self.test.write_text('import sys\n'+TEST.replace('assert 4', 'print("diagnostic",file=sys.stderr)\n    assert 4'))
        r=self.env.execute(dict(command='cd "test repo" && python -m pytest -q -s | tail -2'))
        self.assertEqual(r['extra']['capture_reason'],'tail_mismatch')
        self.assertIn('diagnostic',r['output'])
        self.assertEqual((self.project/'hits').read_text(),'x')

    def test_timeout(self):
        self.test.write_text('import time\ndef test_wait(): time.sleep(15)\n')
        r=self.env.execute(dict(command=self.base+' | tail -3'),timeout=1)
        self.assertTrue(r['exception_info'])
        self.assertNotIn('pytest_capture',r['extra'])

    def test_normal_commands(self):
        for cmd in ('pytest | head -30','pytest | tail -f','pytest | tail -n +4',
                    'pytest && echo ok | tail -2','pytest | grep failed | tail -30',
                    'pytest | tail -1; pwd','echo pytest | tail -1','pytest\nls | tail -3',
                    'pytest # | tail -20', 'pytest > file | tail -5','pytest -q','pytest || tail -1'):
            with self.subTest(cmd=cmd):
                self.assertIsNone(plan_tail(cmd))
        self.assertEqual(self.env.execute(dict(command='printf "abc" | tail -1'))['output'],'abc')

    def test_common_commands(self):
        for cmd in ('pytest | tail -30','python3 -m pytest 2>&1|tail -n 50',
                    'cd /repo 2>/dev/null || cd "$(pwd)"; pwd; python -m pytest tests -q 2>&1 | tail -50'):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(plan_tail(cmd))

    def test_configuration(self):
        import yaml
        from minisweagent.models import get_model
        cfg=yaml.safe_load((Path(__file__).resolve().parents[1]/'obsview.yaml').read_text())
        self.assertIsInstance(get_environment(cfg['environment']),ObsViewLocalEnvironment)
        model=get_model('local-test',cfg['model'])
        self.assertIsInstance(model,ObsViewModel)
        self.assertEqual(model.config.obs_mode,'indexed')

    def test_missing_directory_does_not_invoke_pytest(self):
        result=self.env.execute(dict(command='cd nonexistent && python -m pytest 2>&1 | tail -3'))
        self.assertNotEqual(result['returncode'],0)
        self.assertNotIn('pytest_capture',result.get('extra',{}))
        self.assertFalse((self.project/'hits').exists())

    def test_separate_commands_do_not_share_capture(self):
        self.test.write_text(TEST.replace('assert 4 == 5','assert False'))
        a,r=self.capture(self.base+' | tail -3')
        self.test.write_text(TEST.replace('assert 4 == 5','assert True'))
        result=self.env.execute(a)
        self.assertEqual((self.project/'hits').read_text(),'xx')
        self.assertEqual(r['extra']['pytest_capture']['returncode'],1)
        self.assertEqual(result['extra']['pytest_capture']['returncode'],0)
        self.assertNotIn('1 failed',result['extra']['pytest_capture']['output'])
