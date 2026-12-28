#!/usr/bin/env python
"""Setup script for the Retrying library.

Installable via ``pip install .``. Also provides a ``verify`` command
(``python setup.py verify``) that smoke-checks that all functional
modules (decorator, retry control, waiting strategies, exception
handling, result verification) work properly.
"""

import os
import re

from setuptools import setup, Command

HERE = os.path.abspath(os.path.dirname(__file__))


def read(*parts):
    with open(os.path.join(HERE, *parts), encoding="utf-8") as fp:
        return fp.read()


def find_version():
    match = re.search(r"^__version__ = ['\"]([^'\"]*)['\"]",
                      read("retrying.py"), re.M)
    if not match:
        raise RuntimeError("Unable to find version string in retrying.py.")
    return match.group(1)


class VerifyCommand(Command):
    """Smoke-check that all functional modules work properly."""

    description = "verify that all retrying functional modules work"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        import retrying
        from retrying import retry, Retrying, RetryError, Attempt

        # decorator system
        @retry(stop_max_attempt_number=3, wait_fixed=0)
        def add(a, b=0):
            return a + b

        assert add(1, b=2) == 3

        # retry control + exception handling
        calls = []

        def flaky():
            calls.append(1)
            raise IOError("boom")

        try:
            Retrying(stop_max_attempt_number=3, wait_fixed=0).call(flaky)
        except IOError:
            pass
        assert len(calls) == 3

        # waiting strategies
        r = Retrying(wait_exponential_multiplier=1, wait_exponential_max=10000)
        assert r.exponential_sleep(3, 0) == 8

        # result verification + error wrapping
        try:
            Retrying(stop_max_attempt_number=2,
                     retry_on_result=lambda v: v is None).call(lambda: None)
        except RetryError as e:
            assert isinstance(e.last_attempt, Attempt)
        else:
            raise AssertionError("expected RetryError")

        # configuration equivalence
        assert retrying.retry_configs_equivalent(
            Retrying(stop_max_attempt_number=3),
            Retrying(stop_max_attempt_number=3))

        print("retrying {0}: all functional modules verified OK".format(
            retrying.__version__))


setup(
    name="retrying",
    version=find_version(),
    description="Retrying",
    long_description=read("README.rst") + "\n\n" + read("HISTORY.rst"),
    long_description_content_type="text/x-rst",
    author="Retrying contributors",
    author_email="retrying@example.com",
    url="https://github.com/local/retrying",
    license="Apache 2.0",
    py_modules=["retrying"],
    install_requires=[
        "six>=1.7.0",
    ],
    extras_require={
        "test": ["pytest"],
    },
    python_requires=">=3.6",
    zip_safe=False,
    cmdclass={"verify": VerifyCommand},
    keywords="retry retrying decorator backoff",
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Natural Language :: English",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
