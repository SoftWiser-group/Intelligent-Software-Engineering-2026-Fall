"""Verify both local pip installation modes outside the source checkout."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class InstallationTests(unittest.TestCase):
    def test_offline_installs(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder)
            source = tmp / 'project'
            shutil.copytree(root / 'box', source / 'box')
            for name in ('setup.py', 'pyproject.toml', 'MANIFEST.in', 'README.rst'):
                shutil.copy2(root / name, source / name)
            for mode, flags in [('regular', []), ('editable', ['--editable'])]:
                with self.subTest(mode=mode):
                    target = tmp / mode
                    subprocess.run([sys.executable, '-m', 'pip', '--disable-pip-version-check',
                                    'install', '--no-index', '--no-cache-dir', '--no-build-isolation',
                                    '--no-deps', '--target', str(target), *flags, str(source)],
                                   cwd=tmp, check=True)
                    program = '''
import site, sys
from pathlib import Path
site.addsitedir(sys.argv[1])
import box
from box import Box, ConfigBox, BoxList, SBox, DDBox, BoxError, BoxKeyError, box_from_file, box_from_string
assert Path(box.__file__).resolve().is_relative_to(Path(sys.argv[2]).resolve())
assert box.__version__
assert Box({'user': {'name': 'admin'}}).user.name == 'admin'
assert box_from_string('[{"a":1}]')[0].a == 1
'''
                    subprocess.run([sys.executable, '-I', '-S', '-c', program, str(target),
                                    str(source if flags else target)], cwd=tmp, check=True)
