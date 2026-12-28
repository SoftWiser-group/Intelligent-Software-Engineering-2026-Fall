import os
import re
import sys

from setuptools import setup

try:
    from setuptools.command.test import test as TestCommand
except ImportError:  # removed in newer setuptools; use `pytest` directly
    TestCommand = None

here = os.path.abspath(os.path.dirname(__file__))


def read(name):
    with open(os.path.join(here, name)) as f:
        return f.read()


def read_version():
    match = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', read("retrying.py"), re.M)
    if not match:
        raise RuntimeError("Cannot find __version__ in retrying.py")
    return match.group(1)


cmdclass = {}
if TestCommand is not None:
    class PyTest(TestCommand):
        """`python setup.py test` runs the pytest suite to verify all modules."""

        def finalize_options(self):
            TestCommand.finalize_options(self)
            self.test_args = ["test_retrying.py"]
            self.test_suite = True

        def run_tests(self):
            import pytest
            sys.exit(pytest.main(self.test_args))

    cmdclass["test"] = PyTest


setup(
    name="retrying",
    version=read_version(),
    description="Retrying library for Python: general-purpose retry decorator and class",
    long_description=read("README.rst") + "\n\n" + read("HISTORY.rst"),
    long_description_content_type="text/x-rst",
    license="Apache 2.0",
    author="Retrying contributors",
    py_modules=["retrying"],
    include_package_data=True,
    install_requires=["six>=1.7.0"],
    tests_require=["pytest"],
    cmdclass=cmdclass,
    python_requires=">=2.7, !=3.0.*, !=3.1.*, !=3.2.*, !=3.3.*",
    keywords="retry retrying decorator backoff",
    classifiers=[
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 2",
        "Programming Language :: Python :: 3",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
