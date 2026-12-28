"""Installable package configuration for the Box dictionary toolkit.

``python setup.py test`` installs nothing extra and runs the full functional
verification suite (dictionary enhancement, converters, and error handling).
"""

import sys

from setuptools import find_packages, setup


class _TestCommand:
    """Placeholder replaced after setuptools import so test works on older setuptools."""


try:
    from setuptools.command.test import test as _TestCommand  # type: ignore
except Exception:  # pragma: no cover
    from setuptools import Command as _TestCommand


class PyTest(_TestCommand):
    """Run the Box verification suite via pytest."""

    user_options = getattr(_TestCommand, "user_options", []) + [
        ("pytest-args=", "a", "Arguments to pass to pytest"),
    ]
    description = "run the full Box functional verification suite"

    def initialize_options(self):
        try:
            super().initialize_options()
        except Exception:
            pass
        self.pytest_args = ""

    def finalize_options(self):
        try:
            super().finalize_options()
        except Exception:
            pass
        self.test_args = []
        self.test_suite = True

    def run_tests(self):
        import pytest

        args = ["tests", "-q"]
        if getattr(self, "pytest_args", ""):
            args.extend(self.pytest_args.split())
        errno = pytest.main(args)
        raise SystemExit(errno)

    def run(self):
        # Newer setuptools dropped ``test``; always invoke pytest directly.
        self.run_tests()

if sys.version_info < (3, 9):
    raise RuntimeError("box requires Python 3.9 or newer")

with open("README.rst", "r", encoding="utf-8") as handle:
    long_description = handle.read()

setup(
    cmdclass={"test": PyTest},
    name="python-box",
    version="7.2.0",
    description="Advanced Python dictionaries with dot notation access",
    long_description=long_description,
    long_description_content_type="text/x-rst",
    author="Box Contributors",
    url="https://github.com/cdgriffith/Box",
    license="MIT",
    packages=find_packages(exclude=("tests", "tests.*", "docs")),
    package_data={"box": ["py.typed", "*.pyi"]},
    include_package_data=True,
    python_requires=">=3.9",
    install_requires=[],
    extras_require={
        "yaml": ["ruamel.yaml>=0.17", "PyYAML>=6.0"],
        "toml": ["toml>=0.10", "tomli-w>=1.0"],
        "msgpack": ["msgpack>=1.0"],
        "all": [
            "ruamel.yaml>=0.17",
            "PyYAML>=6.0",
            "toml>=0.10",
            "tomli-w>=1.0",
            "msgpack>=1.0",
        ],
        "dev": [
            "pytest>=7.0.0",
            "coverage[toml]>=6.5",
            "flake8>=6.0.0",
            "wheel>=0.40",
            "build>=1.0.3",
            "mypy>=1.0.0",
        ],
        "docs": ["sphinx>=7.0.0"],
        "cython": ["Cython>=3.0.0"],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development",
        "Topic :: Software Development :: Libraries",
        "Typing :: Typed",
    ],
    keywords="box dict dictionary dot-notation config yaml json toml",
    project_urls={
        "Documentation": "https://github.com/cdgriffith/Box",
        "Source": "https://github.com/cdgriffith/Box",
    },
)
