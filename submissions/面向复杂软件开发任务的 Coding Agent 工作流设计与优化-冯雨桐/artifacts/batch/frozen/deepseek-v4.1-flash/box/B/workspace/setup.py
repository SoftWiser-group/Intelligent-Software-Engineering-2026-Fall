"""Installable package configuration for Box."""

from __future__ import annotations

from pathlib import Path

from setuptools import Command, find_packages, setup

HERE = Path(__file__).parent
VERSION = "7.0.0"


class TestCommand(Command):
    """Run the project's full pytest regression suite."""

    description = "run the full Box test suite with pytest"
    user_options: list[tuple[str, str, str]] = []

    def initialize_options(self) -> None:
        pass

    def finalize_options(self) -> None:
        pass

    def run(self) -> None:
        try:
            import pytest
        except ImportError as error:  # pragma: no cover - depends on environment
            raise SystemExit(
                "pytest is required for 'setup.py test'; install the 'test' extra"
            ) from error
        result = pytest.main(["-q", str(HERE / "tests")])
        if int(result) != 0:
            raise SystemExit(int(result))


class VerifyCommand(Command):
    """Run a small, dependency-free smoke verification of the package."""

    description = "verify the installed Box package"
    user_options: list[tuple[str, str, str]] = []

    def initialize_options(self) -> None:
        pass

    def finalize_options(self) -> None:
        pass

    def run(self) -> None:
        from box import (
            Box,
            BoxError,
            BoxKeyError,
            BoxList,
            ConfigBox,
            SBox,
            __version__,
            box_from_string,
        )

        box = Box({"user": {"name": "admin"}, "items": [{"id": 1}]})
        assert box.user.name == "admin"
        assert isinstance(box["items"], BoxList)
        assert box.to_dict()["user"]["name"] == "admin"
        assert Box.from_json(box.to_json()).user.name == "admin"
        assert box_from_string(box.to_json()).user.name == "admin"
        assert SBox({"inner": {"value": 1}}).inner.value == 1
        assert SBox().missing is None
        assert ConfigBox({"value": "2"}).int("value") == 2
        assert Box({"a": {"b": 1}}, box_dots=True).get("a.b") == 1
        try:
            Box()["missing"]
        except BoxKeyError:
            pass
        else:  # pragma: no cover
            raise AssertionError("missing keys must raise BoxKeyError")
        assert issubclass(BoxKeyError, BoxError)
        assert (HERE / "box" / "py.typed").is_file()
        assert all((HERE / "box" / stub).is_file() for stub in (
            "box.pyi", "box_list.pyi", "config_box.pyi", "converters.pyi",
            "exceptions.pyi", "from_file.pyi", "shorthand_box.pyi",
        ))
        assert __version__
        print(f"Box {__version__} verification passed")


README = HERE / "README.rst"

setup(
    name="box",
    version=VERSION,
    description="Efficient dictionary operations with dot-style access",
    long_description=README.read_text(encoding="utf-8") if README.is_file() else "",
    long_description_content_type="text/x-rst",
    author="Box contributors",
    license="MIT",
    url="https://github.com/cdgriffith/Box",
    keywords="box dictionary dict dot notation config configuration yaml toml json msgpack",
    python_requires=">=3.9",
    packages=find_packages(exclude=("tests", "tests.*")),
    package_data={"box": ["py.typed", "*.pyi"]},
    include_package_data=True,
    install_requires=[],
    extras_require={
        "yaml": ["PyYAML>=6.0"],
        "ruamel-yaml": ["ruamel.yaml>=0.17"],
        "toml": ["tomli-w>=1.0", "tomli>=2.0; python_version < '3.11'"],
        "msgpack": ["msgpack>=1.0"],
        "test": ["pytest>=7.0.0", "coverage[toml]>=6.5"],
        "dev": ["pytest>=7.0.0", "coverage[toml]>=6.5", "flake8>=6.0.0", "mypy>=1.0.0"],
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
    cmdclass={"test": TestCommand, "verify": VerifyCommand},
    zip_safe=False,
)
