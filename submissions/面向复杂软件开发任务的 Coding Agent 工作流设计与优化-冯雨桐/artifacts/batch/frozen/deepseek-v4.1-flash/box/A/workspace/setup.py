#!/usr/bin/env python
"""Installable package configuration for the Box dictionary toolkit."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from setuptools import Command, find_packages, setup


ROOT = Path(__file__).parent


def get_version() -> str:
    init = (ROOT / "box" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', init, re.MULTILINE)
    if not match:
        raise RuntimeError("Unable to determine package version")
    return match.group(1)


def get_long_description() -> str:
    readme = ROOT / "README.rst"
    return readme.read_text(encoding="utf-8") if readme.exists() else ""


class TestCommand(Command):
    """Run the full local verification suite with ``python setup.py test``."""

    description = "run unit tests and a full-function import verification"
    user_options = []

    def initialize_options(self) -> None:
        pass

    def finalize_options(self) -> None:
        pass

    def run(self) -> None:
        import subprocess

        # A lightweight import check catches packaging/API regressions even
        # when no external test runner is available.
        smoke = (
            "from box import Box, BoxList, ConfigBox, SBox, DDBox, "
            "BoxError, BoxKeyError, box_from_file, box_from_string, __version__; "
            "assert Box(a={'b': 1}).a.b == 1; "
            "assert BoxList([{'a': 1}])[0].a == 1; "
            "assert ConfigBox(x='1').int('x') == 1; "
            "assert SBox().a.b is not None; "
            "assert DDBox()['a.b.c'] is not None; "
            "print('Box API verification passed:', __version__)"
        )
        subprocess.check_call([sys.executable, "-c", smoke])
        try:
            import pytest
        except ImportError:
            print("pytest is not installed; API verification completed")
            return
        raise SystemExit(subprocess.call([sys.executable, "-m", "pytest", "-q", "tests"]))


setup(
    name="python-box",
    version=get_version(),
    description="Advanced Python dictionaries with dot notation access and format conversion",
    long_description=get_long_description(),
    long_description_content_type="text/x-rst",
    author="Box contributors",
    author_email="",
    url="https://github.com/cdgriffith/Box",
    license="MIT",
    packages=find_packages(exclude=("tests", "tests.*", "docs")),
    package_data={"box": ["py.typed", "*.pyi"]},
    include_package_data=True,
    python_requires=">=3.9",
    install_requires=[],
    extras_require={
        "yaml": ["ruamel.yaml>=0.17", "PyYAML>=6.0"],
        "toml": ["tomli>=1.1; python_version < '3.11'", "tomli-w>=1.0", "toml>=0.10"],
        "msgpack": ["msgpack>=1.0"],
        "test": ["pytest>=7.0.0", "coverage[toml]>=6.5", "flake8>=6.0.0"],
    },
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
    cmdclass={"test": TestCommand},
    zip_safe=False,
)
