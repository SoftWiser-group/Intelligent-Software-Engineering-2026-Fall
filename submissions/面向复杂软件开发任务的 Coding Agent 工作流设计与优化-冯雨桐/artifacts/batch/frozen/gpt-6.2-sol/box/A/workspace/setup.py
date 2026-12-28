"""Build and verify the pure Python Box distribution."""

import runpy
import subprocess
import sys
from pathlib import Path

from setuptools import Command, setup
from setuptools.command.build_py import build_py


ROOT = Path(__file__).resolve().parent


class VerifyBuild(build_py):
    """Verify the connected core modules before packaging."""

    def run(self):
        super().run()
        import_root = ROOT if getattr(self, 'editable_mode', False) else Path(self.build_lib).resolve()
        subprocess.run(
            [sys.executable, '-m', 'unittest', 'discover', '-s', str(ROOT / 'tests'), '-p', 'test_smoke.py'],
            cwd=import_root,
            check=True,
        )


class TestCommand(Command):
    description = 'run the Box test suite'
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=ROOT, check=True)


setup(
    name='python-box',
    version=runpy.run_path(str(ROOT / 'box' / '_version.py'))['__version__'],
    description='Dictionaries and lists with attribute access and format conversion',
    long_description=(ROOT / 'README.rst').read_text(encoding='utf-8'),
    long_description_content_type='text/x-rst',
    license='MIT',
    packages=['box'],
    package_data={'box': ['*.pyi', 'py.typed']},
    python_requires='>=3.9',
    extras_require={
        'yaml': ['PyYAML>=6.0'],
        'ruamel': ['ruamel.yaml>=0.17'],
        'toml': ['tomli>=1.0; python_version<"3.11"', 'tomli-w>=1.0'],
        'msgpack': ['msgpack>=1.0'],
        'all': ['PyYAML>=6.0', 'tomli>=1.0; python_version<"3.11"', 'tomli-w>=1.0', 'msgpack>=1.0'],
        'test': ['pytest>=7.0'],
    },
    cmdclass={'build_py': VerifyBuild, 'test': TestCommand},
    classifiers=[
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3 :: Only',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'License :: OSI Approved :: MIT License',
    ],
)
