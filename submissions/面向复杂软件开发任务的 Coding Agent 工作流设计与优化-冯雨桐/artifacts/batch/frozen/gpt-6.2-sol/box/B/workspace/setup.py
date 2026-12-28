"""Setuptools configuration and local verification commands for Box."""

import subprocess
import sys
from pathlib import Path
from runpy import run_path

from setuptools import Command, setup
from setuptools.command.build_py import build_py

ROOT = Path(__file__).resolve().parent
VERSION = run_path(str(ROOT / "box" / "_version.py"))["__version__"]
README = ROOT / "README.rst"


class BuildPy(build_py):
    """Verify that the built package exports a usable core API."""

    def run(self):
        super().run()
        if self.dry_run or getattr(self, "editable_mode", False):
            return
        smoke = """
import sys
sys.path.insert(0, sys.argv[1])
from box import Box, BoxError, BoxKeyError, BoxList, ConfigBox, DDBox, SBox
from box import __version__, box_from_file, box_from_string
from box.converters import BOX_PARAMETERS
assert __version__ == sys.argv[2] and 'box_dots' in BOX_PARAMETERS
value = box_from_string('{"nested": {"port": 80}}')
assert Box.from_json(value.to_json()).nested.port == 80
assert ConfigBox(port='80').int('port') == 80
assert BoxList.from_csv('port\\n80\\n')[0].port == '80'
assert SBox().missing is None and DDBox(port=80)[80] == 'port'
try:
    value.missing
except BoxKeyError as error:
    assert isinstance(error, BoxError)
else:
    raise AssertionError('Expected a BoxKeyError')
"""
        subprocess.run(
            [sys.executable, "-I", "-S", "-c", smoke, str(Path(self.build_lib).resolve()), VERSION],
            cwd=ROOT,
            check=True,
        )


class Test(Command):
    """Run the project's regression suite with the current Python interpreter."""

    description = "run the Box regression suite"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT
        )
        if result.returncode:
            raise SystemExit(result.returncode)


yaml_requirements = ["PyYAML>=6.0"]
toml_requirements = ["tomli-w>=1.0", "tomli>=2.0; python_version < '3.11'"]
msgpack_requirements = ["msgpack>=1.0"]

setup(
    name="python-box",
    version=VERSION,
    description="Recursive dictionaries with attribute access and format conversion",
    long_description=README.read_text(encoding="utf-8") if README.is_file() else "",
    long_description_content_type="text/x-rst",
    python_requires=">=3.9",
    packages=["box"],
    package_data={"box": ["py.typed", "*.pyi"]},
    extras_require={
        "yaml": yaml_requirements,
        "ruamel": ["ruamel.yaml>=0.17"],
        "toml": toml_requirements,
        "msgpack": msgpack_requirements,
        "all": yaml_requirements + toml_requirements + msgpack_requirements,
    },
    license="MIT",
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3 :: Only",
        "Typing :: Typed",
    ],
    cmdclass={"build_py": BuildPy, "test": Test},
)
