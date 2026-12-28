#!/usr/bin/env python
"""Setup script for the Retrying package.

Supports standard installation (``pip install .``) and additionally provides
a ``verify`` command (``python setup.py verify``) that smoke-tests every
functional module: decorator, retry control, waiting strategies, exception
handling, result verification and callbacks.
"""

import io
import os
import re
import sys

from setuptools import setup, Command


here = os.path.abspath(os.path.dirname(__file__))


def read(*parts):
    with io.open(os.path.join(here, *parts), encoding="utf-8") as fp:
        return fp.read()


def find_version():
    version_match = re.search(r"^__version__ = ['\"]([^'\"]*)['\"]",
                              read("retrying.py"), re.M)
    if version_match:
        return version_match.group(1)
    raise RuntimeError("Unable to find version string in retrying.py.")


class VerifyCommand(Command):
    """Smoke-test all functional modules of the retrying package."""

    description = "verify that all retrying functional modules work properly"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        sys.path.insert(0, here)
        import retrying
        from retrying import retry, Retrying, RetryError, Attempt

        # 1. decorator system: both syntaxes
        @retry
        def bare():
            return "bare"

        @retry(stop_max_attempt_number=3, wait_fixed=1)
        def configured():
            return "configured"

        assert bare() == "bare"
        assert configured() == "configured"

        # 2. retry control: attempt limiting
        counter = {"n": 0}

        @retry(stop_max_attempt_number=3, wait_fixed=1)
        def flaky():
            counter["n"] += 1
            raise IOError("boom")

        try:
            flaky()
        except IOError:
            pass
        else:
            raise AssertionError("expected IOError after 3 attempts")
        assert counter["n"] == 3

        # 3. waiting strategies
        r = Retrying(wait_fixed=1000)
        assert r.fixed_sleep(1, 0) == 1000
        assert Retrying(wait_exponential_multiplier=1).exponential_sleep(3, 0) == 8
        assert Retrying(wait_incrementing_start=0,
                        wait_incrementing_increment=100).incrementing_sleep(3, 0) == 200
        assert 0 <= Retrying(wait_random_min=0, wait_random_max=10).random_sleep(1, 0) <= 10

        # 4. exception handling: type filter + wrapping
        wrapped = Retrying(stop_max_attempt_number=2, wait_fixed=1,
                           retry_on_exception=(ValueError,),
                           wrap_exception=True)
        try:
            wrapped.call(lambda: (_ for _ in ()).throw(ValueError("bad")))
        except RetryError as err:
            assert isinstance(err.last_attempt.value[1], ValueError)
        else:
            raise AssertionError("expected RetryError")

        # 5. result verification
        results = iter([None, None, "ok"])

        @retry(retry_on_result=lambda res: res is None,
               stop_max_attempt_number=5, wait_fixed=1)
        def eventually():
            return next(results)

        assert eventually() == "ok"

        # 6. callbacks + Attempt access
        seen = []
        r = Retrying(stop_max_attempt_number=2, wait_fixed=1,
                     before_attempts=lambda n: seen.append(("before", n)),
                     after_attempts=lambda n: seen.append(("after", n)))
        try:
            r.call(lambda: 1 / 0)
        except ZeroDivisionError:
            pass
        assert seen == [("before", 1), ("after", 1),
                        ("before", 2), ("after", 2)]

        attempt = Attempt("value", 1, False)
        assert attempt.get() == "value"

        print("retrying {0}: all functional modules verified OK".format(
            retrying.__version__))


setup(
    name="retrying",
    version=find_version(),
    description="Retrying is a general purpose retrying library for Python.",
    long_description=read("README.rst") + "\n\n" + read("HISTORY.rst"),
    long_description_content_type="text/x-rst",
    author="Retrying contributors",
    url="https://example.com/retrying",
    license="Apache 2.0",
    py_modules=["retrying"],
    install_requires=[
        "six>=1.7.0",
    ],
    extras_require={
        "test": ["pytest"],
    },
    python_requires=">=2.7, !=3.0.*, !=3.1.*, !=3.2.*, !=3.3.*",
    zip_safe=False,
    cmdclass={"verify": VerifyCommand},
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
    keywords="retry retrying decorator backoff",
)
