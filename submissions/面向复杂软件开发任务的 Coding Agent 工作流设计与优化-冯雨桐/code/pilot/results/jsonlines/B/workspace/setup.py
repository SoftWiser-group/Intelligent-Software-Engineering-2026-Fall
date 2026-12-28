"""
Setup script for the jsonlines package.

Configures jsonlines as an installable package (``pip install .``) and
declares its dependencies. A quick functional sanity check of all core
modules can be run with ``python setup.py verify``.
"""

import os
import re
import sys

from setuptools import setup

HERE = os.path.abspath(os.path.dirname(__file__))


def read(*parts: str) -> str:
    with open(os.path.join(HERE, *parts), encoding="utf-8") as fp:
        return fp.read()


def find_version() -> str:
    match = re.search(
        r"^__version__ = ['\"]([^'\"]+)['\"]",
        read("jsonlines", "__init__.py"),
        re.M,
    )
    if not match:
        raise RuntimeError("unable to find version string")
    return match.group(1)


def verify() -> None:
    """
    Verify the normal operation of all functional modules.
    """
    import io

    sys.path.insert(0, HERE)
    import jsonlines
    from jsonlines import Error, InvalidLineError, Reader, Writer, open

    fp = io.StringIO()
    with Writer(fp) as writer:
        writer.write_all([{"a": 1}, {"b": 2}])
    fp.seek(0)
    with Reader(fp) as reader:
        assert list(reader) == [{"a": 1}, {"b": 2}]
    assert issubclass(InvalidLineError, Error)
    assert callable(open)
    print(f"jsonlines {jsonlines.__version__}: all functional modules OK")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "verify":
    sys.argv.pop(1)
    verify()
    sys.exit(0)


setup(
    name="jsonlines",
    version=find_version(),
    description="Library with helpers for the jsonlines file format",
    long_description=read("README.rst"),
    long_description_content_type="text/x-rst",
    author="Wouter Bolsterlee",
    author_email="wouter@bolsterl.ee",
    url="https://github.com/wbolster/jsonlines",
    license="BSD",
    packages=["jsonlines"],
    package_data={"jsonlines": ["py.typed"]},
    include_package_data=True,
    zip_safe=False,
    python_requires=">=3.8",
    install_requires=[
        "attrs>=19.2.0",
    ],
    extras_require={
        "tests": [
            "pytest",
            "pytest-cov",
            "coverage",
            "mypy",
            "types-ujson",
            "orjson",
            "ujson",
        ],
        "dev": [
            "pytest",
            "pytest-cov",
            "coverage",
            "mypy",
            "types-ujson",
            "orjson",
            "ujson",
            "black",
            "flake8",
            "sphinx",
            "tox",
        ],
    },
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
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Typing :: Typed",
    ],
    keywords=["json", "jsonlines", "ndjson", "streaming"],
)
