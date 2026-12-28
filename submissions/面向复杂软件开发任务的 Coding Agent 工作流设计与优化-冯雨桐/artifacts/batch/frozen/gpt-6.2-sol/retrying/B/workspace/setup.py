"""Build and verify the Retrying distribution."""

import subprocess
import sys
from pathlib import Path
from runpy import run_path

from setuptools import Command, setup


ROOT = Path(__file__).resolve().parent


class Verify(Command):
    description = "run the retry regression suite"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        subprocess.check_call(
            [sys.executable, "-m", "unittest", "-v", "test_retrying"],
            cwd=ROOT,
        )


setup(
    name="retrying",
    version=run_path(str(ROOT / "retrying.py"))["__version__"],
    description="Configurable retries for synchronous Python functions",
    long_description=(ROOT / "README.rst").read_text(encoding="utf-8"),
    long_description_content_type="text/x-rst",
    author="Retrying project contributors",
    license="MIT",
    license_files=["LICENSE", "NOTICE"],
    py_modules=["retrying"],
    python_requires=">=3.10",
    install_requires=["six>=1.7.0"],
    cmdclass={"verify": Verify},
    classifiers=[
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
