"""Build the standalone retrying module or run its local verification suite."""

from pathlib import Path
import runpy
import unittest

from setuptools import Command, setup


ROOT = Path(__file__).resolve().parent


class Verify(Command):
    description = "run the retry behavior tests"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        suite = unittest.defaultTestLoader.discover(str(ROOT), pattern="test_retrying.py")
        if not suite.countTestCases() or not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
            raise SystemExit(1)


setup(
    name="Retrying",
    version=runpy.run_path(str(ROOT / "retrying.py"))["__version__"],
    description="Configurable retry strategies for synchronous Python functions",
    long_description=(ROOT / "README.rst").read_text(encoding="utf-8"),
    long_description_content_type="text/x-rst",
    author="Retrying project contributors",
    license="MIT",
    python_requires=">=3.10",
    py_modules=["retrying"],
    install_requires=["six>=1.7.0"],
    cmdclass={"verify": Verify},
)
