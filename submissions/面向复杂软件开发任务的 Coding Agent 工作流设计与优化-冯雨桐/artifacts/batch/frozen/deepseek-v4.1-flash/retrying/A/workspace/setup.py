#!/usr/bin/env python
"""Packaging and verification entry point for the Retrying project."""

from pathlib import Path

from setuptools import Command, setup


HERE = Path(__file__).resolve().parent
VERSION = "1.3.4"


class VerifyCommand(Command):
    """Run a small end-to-end smoke test of the installed module."""

    description = "verify that the retrying modules and core APIs work"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        import retrying

        assert retrying.__version__ == VERSION
        assert retrying.MAX_WAIT == 1073741823

        calls = []

        def flaky():
            calls.append(1)
            if len(calls) < 3:
                raise IOError("temporary failure")
            return "ok"

        result = retrying.Retrying(
            stop_max_attempt_number=3,
            wait_fixed=0,
            retry_on_exception=retrying._retry_if_exception_of_type(IOError),
        ).call(flaky)
        assert result == "ok"
        assert len(calls) == 3

        @retrying.retry(stop_max_attempt_number=2, wait_fixed=0)
        def always_fails():
            raise ValueError("still failing")

        try:
            always_fails()
        except retrying.RetryError as exc:
            assert exc.last_attempt.attempt_number == 2
        else:  # pragma: no cover - defensive verification
            raise AssertionError("RetryError was not raised")

        attempt = retrying.Attempt("value", 1, False)
        assert attempt.get() == "value"

        print("retrying {0} verified successfully".format(retrying.__version__))


setup(
    name="retrying",
    version=VERSION,
    description="Retrying library for Python",
    long_description=(HERE / "README.rst").read_text(encoding="utf-8"),
    long_description_content_type="text/x-rst",
    author="Retrying contributors",
    author_email="",
    url="https://github.com/rholder/retrying",
    license="Apache 2.0",
    py_modules=["retrying"],
    install_requires=["six>=1.7.0"],
    python_requires=">=3.6",
    cmdclass={"verify": VerifyCommand},
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.6",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    zip_safe=False,
)
