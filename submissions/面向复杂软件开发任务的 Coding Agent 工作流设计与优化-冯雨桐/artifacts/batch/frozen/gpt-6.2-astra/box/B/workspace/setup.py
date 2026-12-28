import subprocess
import sys
from pathlib import Path

from setuptools import Command, setup


class Test(Command):
    description = 'Run container, configuration, format and installation tests'
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        subprocess.check_call([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                              cwd=Path(__file__).resolve().parent)


formats = {
    'yaml': ['PyYAML>=6'],
    'toml': ['tomli-w>=1', 'tomli>=1; python_version < "3.11"'],
    'msgpack': ['msgpack>=1'],
}
formats['all'] = [requirement for group in formats.values() for requirement in group]

setup(
    name="box",
    version="7.0.0",
    description="Recursive Python dictionaries and lists with attribute and path access",
    packages=["box"],
    extras_require=formats,
    cmdclass={'test': Test},
    python_requires=">=3.9",
)
