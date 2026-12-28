"""Packaging and installation metadata for the retrying project."""

import io
import os
import re

from setuptools import Command, setup


HERE = os.path.abspath(os.path.dirname(__file__))


def read(*parts):
    """Read a UTF-8 text file relative to this setup script."""
    with io.open(os.path.join(HERE, *parts), encoding="utf-8") as handle:
        return handle.read()


def find_version():
    """Read the version from retrying.py without importing the module."""
    version_file = read("retrying.py")
    match = re.search(
        r"^__version__\s*=\s*['\"]([^'\"]+)['\"]",
        version_file,
        re.MULTILINE,
    )
    if not match:
        raise RuntimeError("Unable to determine the retrying package version")
    return match.group(1)


class VerifyInstall(Command):
    """Run a small functional smoke test against the public API."""

    description = "verify the retrying public API can be imported and used"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        from retrying import (
            Attempt,
            RetryError,
            Retrying,
            _retry_if_exception_of_type,
            equivalent,
            retry,
        )

        # Defaults and structural configuration comparison.
        defaults = Retrying()
        assert (
            defaults._stop_max_attempt_number,
            defaults._stop_max_delay,
            defaults._wait_fixed,
            defaults._wait_random_min,
            defaults._wait_random_max,
            defaults._wait_incrementing_start,
            defaults._wait_incrementing_increment,
            defaults._wait_exponential_multiplier,
            defaults._wait_jitter_max,
        ) == (5, 100, 1000, 0, 1000, 0, 100, 1, 0)
        assert defaults == Retrying()
        assert Retrying(
            stop_max_attempt_number=3, wait_fixed=1
        ) == Retrying(stop_max_attempt_number=3, wait_fixed=1)
        assert Retrying(
            stop_max_attempt_number=3, wait_fixed=1
        ) != Retrying(stop_max_attempt_number=4, wait_fixed=1)
        assert equivalent(
            Retrying(
                stop="stop_after_attempt",
                stop_max_attempt_number=3,
                wait="fixed_sleep",
                wait_fixed=1,
            ),
            Retrying(stop_max_attempt_number=3, wait_fixed=1),
        )

        # Stop selection and predicates.
        selected = Retrying(
            stop="stop_after_attempt",
            stop_max_attempt_number=2,
            wait="fixed_sleep",
            wait_fixed=3,
        )
        assert selected.stop(2, 0) is True
        assert selected.wait(1, 0) == 3
        assert Retrying(
            stop_func=lambda attempts, delay: attempts >= 2
        ).stop(2, 0) is True
        assert Retrying(stop_max_attempt_number=3).stop_after_attempt(3, 0)
        assert Retrying(stop_max_delay=10).stop_after_delay(1, 10)

        # Wait strategy formulas.
        assert Retrying(wait_fixed=17).fixed_sleep(1, 0) == 17
        assert Retrying(
            wait_random_min=5, wait_random_max=5
        ).random_sleep(1, 0) == 5
        assert Retrying(
            wait_incrementing_start=100,
            wait_incrementing_increment=50,
            wait_incrementing_max=150,
        ).incrementing_sleep(3, 0) == 150
        assert Retrying(
            wait_exponential_multiplier=10,
            wait_exponential_max=25,
        ).exponential_sleep(2, 0) == 25

        # Exception and result policies.
        type_filter = _retry_if_exception_of_type(IOError)
        assert type_filter(IOError("transient"))
        assert not type_filter(ValueError("permanent"))
        type_policy = Retrying(retry_on_exception=(IOError,))
        assert type_policy.should_reject(
            Attempt((IOError, IOError("transient"), None), 1, True)
        )
        assert not type_policy.should_reject(
            Attempt((ValueError, ValueError("permanent"), None), 1, True)
        )
        result_policy = Retrying(
            retry_on_result=lambda value: value is None
        )
        assert result_policy.should_reject(Attempt(None, 1, False))
        assert not result_policy.should_reject(Attempt("ok", 1, False))

        # Attempt access, original exception propagation, and wrapping.
        assert Attempt("ok", 1, False).get() == "ok"
        try:
            Attempt(
                (ValueError, ValueError("bad"), None), 1, True
            ).get()
        except ValueError as error:
            assert str(error) == "bad"
        else:
            raise AssertionError("Attempt.get did not raise the original")
        try:
            Attempt(
                (ValueError, ValueError("bad"), None), 1, True
            ).get(wrap_exception=True)
        except RetryError as error:
            assert isinstance(error.last_attempt.value[1], ValueError)
        else:
            raise AssertionError("Attempt.get did not wrap the exception")

        # Callback lifecycle on success and retry recovery.
        events = []
        callback_policy = Retrying(
            stop_max_attempt_number=2,
            wait_fixed=0,
            before_attempts=lambda number: events.append(("before", number)),
            after_attempts=lambda number: events.append(("after", number)),
        )
        assert callback_policy.call(lambda: "ok") == "ok"
        assert events == [("before", 1), ("after", 1)]

        calls = []

        def flaky():
            calls.append(1)
            if len(calls) == 1:
                raise IOError("transient")
            return "recovered"

        assert Retrying(
            stop_max_attempt_number=2,
            wait_fixed=0,
            retry_on_exception=_retry_if_exception_of_type(IOError),
        ).call(flaky) == "recovered"
        assert len(calls) == 2

        # Exhaustion behavior with and without exception wrapping.
        def fail():
            raise ValueError("last failure")

        try:
            Retrying(
                stop_max_attempt_number=2,
                wait_fixed=0,
                retry_on_exception=(ValueError,),
            ).call(fail)
        except ValueError as error:
            assert str(error) == "last failure"
        else:
            raise AssertionError("Exhaustion did not re-raise the exception")

        try:
            Retrying(
                stop_max_attempt_number=2,
                wait_fixed=0,
                retry_on_exception=(ValueError,),
                wrap_exception=True,
            ).call(fail)
        except RetryError as error:
            assert error.last_attempt.attempt_number == 2
        else:
            raise AssertionError("Exhaustion did not raise RetryError")

        @retry(stop_max_attempt_number=1, wait_fixed=0)
        def decorated():
            return "ok"

        assert decorated() == "ok"
        assert RetryError(
            Attempt("value", 1, False)
        ).last_attempt.value == "value"


setup(
    name="retrying",
    version=find_version(),
    description=(
        "Retrying is a general-purpose retrying library for Python"
    ),
    long_description=read("README.rst"),
    long_description_content_type="text/x-rst",
    author="Ray Holder",
    url="https://github.com/rholder/retrying",
    license="Apache 2.0",
    py_modules=["retrying"],
    install_requires=["six>=1.7.0"],
    python_requires=">=3.6",
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Natural Language :: English",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    keywords="retry retrying decorator backoff",
    cmdclass={"verify": VerifyInstall},
    zip_safe=False,
)
