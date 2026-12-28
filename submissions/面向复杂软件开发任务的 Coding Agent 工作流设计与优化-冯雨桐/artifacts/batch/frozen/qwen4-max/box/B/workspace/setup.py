#!/usr/bin/env python3
"""Setup for the box project (python-box distribution).

Supports:
    pip install .
    pip install -e .
    python setup.py test        # full-function verification via pytest
"""

import os
import re
import shlex
import sys

from setuptools import Command, find_packages, setup

HERE = os.path.abspath(os.path.dirname(__file__))


def read(*parts):
    with open(os.path.join(HERE, *parts), encoding="utf-8") as handle:
        return handle.read()


def find_version():
    match = re.search(r"^__version__ = ['\"]([^'\"]*)['\"]", read("box", "__init__.py"), re.M)
    if not match:
        raise RuntimeError("Unable to find version string in box/__init__.py")
    return match.group(1)


class TestCommand(Command):
    """Trigger full-function verification: `python setup.py test`."""

    description = "run the full box test suite (dictionary enhancement, converters, error handling, ...)"
    user_options = [("pytest-args=", "a", "extra arguments passed to pytest")]

    def initialize_options(self):
        self.pytest_args = ""

    def finalize_options(self):
        pass

    def run(self):
        # Build configuration sanity check: every functional module must import.
        import importlib

        for module in (
            "box",
            "box.box",
            "box.box_list",
            "box.config_box",
            "box.shorthand_box",
            "box.converters",
            "box.exceptions",
            "box.from_file",
        ):
            importlib.import_module(module)
        import pytest

        errno = pytest.main(shlex.split(self.pytest_args) + ["tests"])
        sys.exit(errno)


setup(
    name="python-box",
    version=find_version(),
    description="Advanced Python dictionaries with dot notation access",
    long_description=read("README.rst"),
    long_description_content_type="text/x-rst",
    author="Box project contributors",
    license="MIT",
    url="https://example.invalid/box",
    packages=find_packages(exclude=("tests", "tests.*", "examples", "docs")),
    package_data={"box": ["py.typed", "*.pyi"]},
    include_package_data=True,
    python_requires=">=3.9",
    install_requires=[],
    extras_require={
        "yaml": ["ruamel.yaml>=0.17"],
        "pyyaml": ["PyYAML>=6.0"],
        "toml": ["tomli>=1.1.0; python_version < '3.11'", "tomli-w>=1.0"],
        "msgpack": ["msgpack>=1.0"],
        "all": ["ruamel.yaml>=0.17", "PyYAML>=6.0", "tomli>=1.1.0; python_version < '3.11'", "tomli-w>=1.0", "msgpack>=1.0"],
        "dev": ["pytest>=7.0.0", "coverage[toml]>=6.5", "flake8>=6.0.0", "wheel>=0.40", "build>=1.0.3"],
    },
    tests_require=["pytest>=7.0.0"],
    cmdclass={"test": TestCommand},
    zip_safe=False,
    keywords=["box", "dict", "dictionary", "dot notation", "config", "json", "yaml", "toml", "msgpack"],
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
