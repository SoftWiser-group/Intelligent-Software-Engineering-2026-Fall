import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(importlib.util.find_spec('pip') and importlib.util.find_spec('wheel'),
                     'local pip and wheel required for installation checks')
class PackagingTests(unittest.TestCase):
    def test_offline_regular_and_editable_install(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source = base / 'project'
            source.mkdir()
            for name in ('box', 'tests', 'examples'):
                shutil.copytree(ROOT / name, source / name, ignore=shutil.ignore_patterns('__pycache__'))
            for name in ('LICENSE', 'MANIFEST.in', 'README.rst', 'pyproject.toml', 'setup.py'):
                shutil.copy2(ROOT / name, source / name)
            for editable in (False, True):
                with self.subTest(editable=editable):
                    target = base / ('editable' if editable else 'regular')
                    args = [sys.executable, '-m', 'pip', 'install', '--no-build-isolation',
                            '--disable-pip-version-check', '--no-index', '--no-deps',
                            '--no-cache-dir', '--target', str(target)]
                    args += ['--editable', str(source)] if editable else [str(source)]
                    build = subprocess.run(args, cwd=base, capture_output=True, text=True, timeout=60)
                    self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
                    smoke = """
import site
import sys
from importlib.metadata import version
from pathlib import Path
site.addsitedir(sys.argv[1])
import box
assert Path(box.__file__).resolve().parent == Path(sys.argv[2]).resolve() / 'box'
assert Path(box.__file__).with_name('py.typed').is_file()
assert version('python-box') == box.__version__
assert box.box_from_string('{"nested": {"key": 3}}').nested.key == 3
"""
                    result = subprocess.run(
                        [sys.executable, '-I', '-S', '-c', smoke, str(target),
                         str(source if editable else target)], cwd=base, capture_output=True,
                        text=True, timeout=15,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
