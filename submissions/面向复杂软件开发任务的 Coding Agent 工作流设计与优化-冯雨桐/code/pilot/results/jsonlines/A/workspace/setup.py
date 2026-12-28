#!/usr/bin/env python
"""
Setup script for the jsonlines package.

In addition to configuring the project as an installable package
(pip install .), this script can verify the normal operation of all
functional modules::

    python setup.py verify
"""

import io
import os
import sys

from setuptools import Command, setup

HERE = os.path.abspath(os.path.dirname(__file__))


def read_long_description():
    path = os.path.join(HERE, "README.rst")
    if os.path.exists(path):
        with io.open(path, encoding="utf-8") as fp:
            return fp.read()
    return "Library with helpers for the jsonlines file format"


def get_version():
    path = os.path.join(HERE, "jsonlines", "__init__.py")
    with io.open(path, encoding="utf-8") as fp:
        for line in fp:
            if line.startswith("__version__"):
                return line.split("=")[1].strip().strip("\"'")
    raise RuntimeError("unable to find version string")


def verify_functional_modules():
    """
    Smoke-test all functional modules of the package: exceptions,
    Reader, Writer, open(), typed reads, error handling, encodings,
    iteration and context manager support. Returns True on success.
    """
    sys.path.insert(0, HERE)
    try:
        import jsonlines
        from jsonlines import Error, InvalidLineError, Reader, Writer
    except ImportError as exc:
        print(f"Skipping verification, dependencies not available yet: {exc}")
        return False

    # Writer + Reader roundtrip on a text stream.
    fp = io.StringIO()
    with Writer(fp) as writer:
        assert writer.write({"a": 1}) > 0
        writer.write_all([1, 2.5, True, None, "text", [1, 2], {"k": "v"}])
    fp.seek(0)
    with Reader(fp) as reader:
        values = list(reader.iter(allow_none=True))
    assert values[0] == {"a": 1}
    assert values[1:] == [1, 2.5, True, None, "text", [1, 2], {"k": "v"}]

    # Binary stream roundtrip.
    fp = io.BytesIO()
    with Writer(fp) as writer:
        writer.write_all([{"a": 1}, {"b": 2}])
    fp.seek(0)
    with Reader(fp) as reader:
        assert list(reader) == [{"a": 1}, {"b": 2}]

    # Typed reads and error handling.
    with Reader(io.StringIO('12\n"foo"\n')) as reader:
        assert reader.read(type=int) == 12
        try:
            reader.read(type=int)
        except InvalidLineError as exc:
            assert isinstance(exc, Error)
            assert exc.lineno == 2
        else:
            raise AssertionError("expected InvalidLineError")

    # open() convenience function, including UTF-8 handling.
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "verify.jsonl")
        with jsonlines.open(path, mode="w") as writer:
            writer.write({"unicode": "\u20ac \U0001f600"})
        with jsonlines.open(path) as reader:
            assert list(reader) == [{"unicode": "\u20ac \U0001f600"}]

    print("jsonlines: all functional modules verified successfully.")
    return True


class VerifyCommand(Command):
    """Verify the normal operation of all functional modules."""

    description = "run functional smoke tests of all jsonlines modules"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        if not verify_functional_modules():
            raise SystemExit("verification failed: could not import jsonlines")


setup(
    name="jsonlines",
    version=get_version(),
    description="Library with helpers for the jsonlines file format",
    long_description=read_long_description(),
    long_description_content_type="text/x-rst",
    author="jsonlines contributors",
    license="BSD-3-Clause",
    packages=["jsonlines"],
    package_data={"jsonlines": ["py.typed"]},
    include_package_data=True,
    python_requires=">=3.8",
    install_requires=[
        "attrs>=19.2.0",
    ],
    extras_require={
        # Fast JSON libraries; the stdlib json module is the fallback.
        "speed": [
            "orjson>=3.6.0",
            "ujson>=5.0.0",
        ],
        # Testing.
        "tests": [
            "pytest>=7.0",
            "pytest-cov>=3.0",
            "coverage>=6.0",
        ],
        # Static type checking.
        "typing": [
            "mypy>=1.0",
            "types-ujson>=5.0",
            "typing_extensions>=4.0",
        ],
        # Documentation.
        "docs": [
            "Sphinx>=5.0",
        ],
        # Development: everything above plus formatting/linting tools.
        "dev": [
            "orjson>=3.6.0",
            "ujson>=5.0.0",
            "pytest>=7.0",
            "pytest-cov>=3.0",
            "coverage>=6.0",
            "mypy>=1.0",
            "types-ujson>=5.0",
            "typing_extensions>=4.0",
            "Sphinx>=5.0",
            "black",
            "flake8",
            "tox",
        ],
    },
    cmdclass={"verify": VerifyCommand},
    zip_safe=False,
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: BSD License",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Internet :: WWW/HTTP :: Dynamic Content",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Typing :: Typed",
    ],
    keywords="jsonlines jsonl ndjson json lines streaming",
)
