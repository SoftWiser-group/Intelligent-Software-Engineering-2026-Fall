#!/usr/bin/env python
import os
import re

try:
    from setuptools import setup
except ImportError:
    from distutils.core import setup

HERE = os.path.abspath(os.path.dirname(__file__))


def read(name):
    path = os.path.join(HERE, name)
    if not os.path.exists(path):
        return ""
    with open(path) as f:
        return f.read()


def find_version():
    match = re.search(r'^__version__ = ["\']([^"\']+)["\']',
                      read("retrying.py"), re.M)
    if not match:
        raise RuntimeError("Unable to find __version__ in retrying.py")
    return match.group(1)


CLASSIFIERS = [
    "Intended Audience :: Developers",
    "Natural Language :: English",
    "License :: OSI Approved :: Apache Software License",
    "Programming Language :: Python",
    "Programming Language :: Python :: 2",
    "Programming Language :: Python :: 2.7",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.10",
    "Topic :: Internet",
    "Topic :: Utilities",
]

REQUIRES = ["six>=1.7.0"]

settings = dict(
    name="retrying",
    version=find_version(),
    description="Retrying",
    long_description=read("README.rst") + "\n\n" + read("HISTORY.rst"),
    author="Ray Holder",
    license="Apache 2.0",
    url="https://github.com/rholder/retrying",
    classifiers=CLASSIFIERS,
    keywords="decorator decorators retry retrying exception exponential backoff",
    py_modules=["retrying"],
    install_requires=REQUIRES,
    test_suite="test_retrying",
    tests_require=["pytest"],
)

if __name__ == "__main__":
    setup(**settings)
