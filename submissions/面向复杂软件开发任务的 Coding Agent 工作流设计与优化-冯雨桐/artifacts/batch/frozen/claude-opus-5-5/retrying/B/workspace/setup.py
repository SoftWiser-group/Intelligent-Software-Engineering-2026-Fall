#!/usr/bin/env python
import io
import os
import re

from setuptools import setup

HERE = os.path.abspath(os.path.dirname(__file__))


def read(name):
    path = os.path.join(HERE, name)
    if not os.path.exists(path):
        return ""
    with io.open(path, encoding="utf-8") as f:
        return f.read()


def find_version():
    match = re.search(r'^__version__ = ["\']([^"\']+)["\']', read("retrying.py"), re.M)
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
    "Programming Language :: Python :: 3.6",
    "Programming Language :: Python :: 3.7",
    "Programming Language :: Python :: 3.8",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Topic :: Internet",
    "Topic :: Utilities",
]

setup(
    name="retrying",
    version=find_version(),
    description="Retrying",
    long_description=read("README.rst") + "\n\n" + read("HISTORY.rst"),
    long_description_content_type="text/x-rst",
    classifiers=CLASSIFIERS,
    keywords="decorator decorators retry retrying exception exponential backoff",
    author="Ray Holder",
    license="Apache 2.0",
    url="https://github.com/rholder/retrying",
    py_modules=["retrying"],
    install_requires=["six>=1.7.0"],
    extras_require={"test": ["pytest"]},
)
