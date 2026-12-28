#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Setup script for the Box project.

Supports:
    pip install .            regular installation
    pip install -e .         editable installation
    python setup.py test     full-function verification (module checks + pytest)
    python setup.py verify   quick functional verification of every module
"""

import os
import re
import sys

from setuptools import Command, setup

HERE = os.path.abspath(os.path.dirname(__file__))


def read(*parts):
    with open(os.path.join(HERE, *parts), encoding="utf-8") as handle:
        return handle.read()


def find_version():
    match = re.search(r'^__version__ = ["\']([^"\']+)["\']', read("box", "__init__.py"), re.M)
    if not match:
        raise RuntimeError("Unable to find version string in box/__init__.py")
    return match.group(1)


def verify_modules(verbose=True):
    """
    Build-time verification that every functional module works properly:
    dictionary enhancement, dot access, configuration management, format
    conversion, error handling and file loading.
    """
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import tempfile

    failures = []

    def check(name, func):
        try:
            func()
            if verbose:
                print(f"  [OK] {name}")
        except Exception as err:  # noqa: BLE001 - report every failure
            failures.append((name, err))
            if verbose:
                print(f"  [FAIL] {name}: {err}")

    def core_imports():
        from box import (  # noqa: F401
            Box,
            BoxError,
            BoxKeyError,
            BoxList,
            ConfigBox,
            DDBox,
            SBox,
            __version__,
            box_from_file,
            box_from_string,
        )
        from box.box import _camel_killer, _get_dot_paths, _recursive_tuples  # noqa: F401
        from box.converters import BOX_PARAMETERS, _from_toml, _to_json, _to_msgpack, _to_toml, _to_yaml  # noqa: F401
        from box.exceptions import BoxTypeError, BoxValueError  # noqa: F401

    def dict_enhancement():
        from box import Box

        assert Box({"user": {"name": "admin"}}).user.name == "admin"
        movie = Box({"Robin Hood: Men in Tights": {"imdb stars": 6.7}})
        assert movie.Robin_Hood_Men_in_Tights.imdb_stars == 6.7
        assert Box({"a": {"b": 1}}).to_dict() == {"a": {"b": 1}}

    def dot_access():
        from box import Box
        from box.box import _camel_killer

        assert _camel_killer("CamelCase") == "camel_case"
        kill = Box(camel_killer_box=True)
        kill.DeadCamel = 3
        assert kill["dead_camel"] == 3
        dotted = Box({"a": {"b": [{"c": 1}]}}, box_dots=True)
        assert dotted["a.b[0].c"] == 1

    def config_management():
        from box import ConfigBox

        cns = ConfigBox(bb={"b1": "yes", "i0": "34", "f0": "5.5", "l0": "4,5,6"})
        assert cns.bb.bool("b1") is True
        assert cns.bb.int("i0") == 34
        assert cns.bb.float("f0") == 5.5
        assert cns.bb.list("l0") == [4, 5, 6]
        assert cns.bb.getint("missing", 5) == 5

    def format_conversion():
        from box import Box

        data = Box({"movies": {"Spaceballs": {"imdb_stars": 7.1, "length": 96}}})
        assert Box.from_json(data.to_json()) == data
        for to_fmt, from_fmt in (("to_yaml", "from_yaml"), ("to_toml", "from_toml"), ("to_msgpack", "from_msgpack")):
            try:
                payload = getattr(data, to_fmt)()
            except Exception:
                continue  # optional library not installed
            assert getattr(Box, from_fmt)(payload) == data

    def error_handling():
        from box import Box, BoxError, BoxKeyError

        try:
            Box(frozen_box=True).new_key = "value"
            raise AssertionError("frozen box accepted modification")
        except BoxError:
            pass
        try:
            Box().non_existent_key
            raise AssertionError("missing key did not raise")
        except BoxKeyError:
            pass

    def file_loading():
        from box import Box, box_from_file, box_from_string

        data = Box({"a": {"b": 2}})
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "data.json")
            data.to_json(path, indent=2)
            assert box_from_file(path) == data
        assert box_from_string(data.to_json(), "json") == data

    def enhanced_list():
        from box import BoxList

        items = BoxList({"item": x} for x in range(3))
        items.extend([{"item": 22}])
        assert items[-1].item == 22
        assert items.to_list()[0] == {"item": 0}

    def merge_operations():
        from box import Box

        merged = Box(c=1, d={"sub": 1}, e=1) + dict(d={"val": 2}, e=4)
        assert merged == Box(c=1, d={"sub": 1, "val": 2}, e=4)
        assert Box(a=1, b=2) - Box(b=2) == Box(a=1)
        assert (Box(d={"sub": 1}) | {"d": {"val": 2}}) == Box(d={"val": 2})

    def shorthand_boxes():
        from box import DDBox, SBox

        sbox = SBox({"inner": {"CamelCase": "Item"}}, camel_killer_box=True)
        assert isinstance(sbox.inner, SBox) and sbox.inner.camel_case == "Item"
        assert DDBox().anything is None

    print("Verifying Box functional modules...")
    check("core imports / unified API", core_imports)
    check("dictionary enhancement", dict_enhancement)
    check("dot-notation access & conversion", dot_access)
    check("configuration management", config_management)
    check("format conversion", format_conversion)
    check("error handling", error_handling)
    check("file loading", file_loading)
    check("enhanced list", enhanced_list)
    check("merge operations", merge_operations)
    check("shorthand boxes", shorthand_boxes)
    if failures:
        raise SystemExit(f"Verification failed for: {', '.join(name for name, _ in failures)}")
    print("All functional modules verified successfully.")


class VerifyCommand(Command):
    description = "verify that all Box functional modules work properly"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        verify_modules()


class TestCommand(Command):
    description = "trigger full-function verification (module checks + test suite)"
    user_options = [("pytest-args=", "a", "extra arguments passed to pytest")]

    def initialize_options(self):
        self.pytest_args = ""

    def finalize_options(self):
        pass

    def run(self):
        verify_modules()
        try:
            import pytest
        except ImportError:
            print("pytest is not installed; module verification completed, skipping test suite.")
            print('Install it with: pip install "pytest>=7.0.0"')
            return
        import shlex

        args = ["tests", "-q"] + shlex.split(self.pytest_args or "")
        print(f"Running pytest: {' '.join(args)}")
        code = pytest.main(args)
        if code != 0:
            raise SystemExit(int(code))


# Verify modules as part of the build configuration so broken modules never
# produce a distributable package.  (test/verify commands run it themselves.)
if any(cmd in sys.argv for cmd in ("bdist_wheel", "sdist", "build", "install", "develop", "egg_info")):
    verify_modules()

setup(
    name="python-box",
    version=find_version(),
    description="Advanced Python dictionaries with dot notation access and much more",
    long_description=read("README.rst"),
    long_description_content_type="text/x-rst",
    author="Box Project Contributors",
    author_email="box@example.com",
    url="https://example.com/box",
    license="MIT",
    packages=["box"],
    package_data={"box": ["py.typed", "*.pyi"]},
    include_package_data=True,
    python_requires=">=3.9",
    install_requires=[],
    extras_require={
        "yaml": ["ruamel.yaml>=0.17"],
        "pyyaml": ["PyYAML>=6.0"],
        "toml": ["toml>=0.10", "tomli-w>=1.0"],
        "tomli": ["tomli>=2.0; python_version<'3.11'", "tomli-w>=1.0"],
        "msgpack": ["msgpack>=1.0"],
        "all": ["ruamel.yaml>=0.17", "toml>=0.10", "tomli-w>=1.0", "msgpack>=1.0"],
        "dev": [
            "pytest>=7.0.0",
            "coverage[toml]>=6.5",
            "flake8>=6.0.0",
            "wheel>=0.40",
            "build>=1.0.3",
            "mypy>=1.0.0",
        ],
        "docs": ["sphinx>=7.0.0"],
    },
    cmdclass={"test": TestCommand, "verify": VerifyCommand},
    keywords=["box", "dictionary", "dict", "dot notation", "configuration", "json", "yaml", "toml", "msgpack"],
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3 :: Only",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Typing :: Typed",
    ],
    zip_safe=False,
)