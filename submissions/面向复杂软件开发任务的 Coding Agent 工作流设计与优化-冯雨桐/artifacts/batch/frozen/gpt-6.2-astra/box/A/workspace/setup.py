"""Setuptools build and local verification commands for Box."""
from pathlib import Path
import subprocess
import sys

from setuptools import Command, setup
from setuptools.command.build_py import build_py


ROOT = Path(__file__).resolve().parent


class VerifiedBuild(build_py):
    """Smoke-test the packaged modules using the build directory."""
    def run(self):
        super().run()
        check = '''
import sys
sys.path.insert(0, sys.argv[1])
from box import Box, BoxList, ConfigBox, SBox, DDBox, BoxKeyError, box_from_string
assert Box.from_json(Box(user={'name': 'admin'}).to_json()).user.name == 'admin'
assert box_from_string('[{"value": 1}]')[0].value == 1
assert ConfigBox(enabled='yes').bool('enabled')
assert isinstance(SBox(rows=[{}]).rows[0], SBox)
assert DDBox({'a': 1})[1] == 'a'
try:
    Box().missing
except BoxKeyError:
    pass
else:
    raise AssertionError('missing key did not raise BoxKeyError')
'''
        source = ROOT if getattr(self, 'editable_mode', False) else Path(self.build_lib).resolve()
        if not (source / 'box' / '__init__.py').is_file():
            raise RuntimeError('Built package is missing its API entry point')
        subprocess.run([sys.executable, '-I', '-B', '-c', check, str(source)], check=True)


class Test(Command):
    description = 'run the full local test suite'
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                       cwd=ROOT, check=True)


setup(
    name='box', version='7.0.0', packages=['box'],
    description='Recursive attribute-access dictionaries and configuration documents',
    long_description=(ROOT / 'README.rst').read_text(encoding='utf-8'),
    long_description_content_type='text/x-rst', python_requires='>=3.9',
    package_data={'box': ['py.typed', '*.pyi']},
    extras_require={'yaml': ['PyYAML>=6.0'], 'toml': ['tomli-w>=1.0', 'tomli; python_version < "3.11"'],
                    'msgpack': ['msgpack>=1.0'], 'test': ['pytest>=7.0']},
    cmdclass={'build_py': VerifiedBuild, 'test': Test},
)
