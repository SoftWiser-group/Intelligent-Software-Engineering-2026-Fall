"""Build and verify the Retrying distribution."""

import ast
import subprocess
import sys
from pathlib import Path

from setuptools import Command, setup

ROOT = Path(__file__).resolve().parent


def project_version():
    """Read the API version without importing runtime dependencies."""
    module = ast.parse((ROOT / "retrying.py").read_text(encoding="utf-8"))
    for statement in module.body:
        if isinstance(statement, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "__version__"
            for target in statement.targets
        ):
            return ast.literal_eval(statement.value)
    raise RuntimeError("retrying.py is missing __version__")


class TestCommand(Command):
    description = "run the retrying unit tests"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=ROOT,
            check=True,
        )


setup(
    name="retrying",
    version=project_version(),
    description="Configurable retries for Python function calls",
    long_description=(ROOT / "README.rst").read_text(encoding="utf-8"),
    long_description_content_type="text/x-rst",
    license="MIT",
    license_files=["LICENSE", "NOTICE"],
    py_modules=["retrying"],
    python_requires=">=3.10",
    install_requires=["six>=1.7.0"],
    cmdclass={"test": TestCommand},
    classifiers=[
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
    ],
)
