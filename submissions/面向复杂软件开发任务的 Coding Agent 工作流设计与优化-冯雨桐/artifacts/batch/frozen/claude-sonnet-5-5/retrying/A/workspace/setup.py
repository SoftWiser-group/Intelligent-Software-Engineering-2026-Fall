#!/usr/bin/env python
import os
import re
import sys

from setuptools import setup

here = os.path.abspath(os.path.dirname(__file__))


def read(name):
    with open(os.path.join(here, name)) as f:
        return f.read()


def get_version():
    match = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']',
                      read("retrying.py"), re.M)
    return match.group(1)


def get_long_description():
    try:
        return read("README.rst") + "\n\n" + read("HISTORY.rst")
    except IOError:
        return ""


setup(
    name="retrying",
    version=get_version(),
    description="Retrying library for Python",
    long_description=get_long_description(),
    long_description_content_type="text/x-rst",
    license="Apache 2.0",
    url="https://github.com/rholder/retrying",
    py_modules=["retrying"],
    install_requires=["six>=1.7.0"],
    tests_require=["pytest"],
    classifiers=[
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Natural Language :: English",
        "Operating System :: OS Independent",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Topic :: Internet",
        "Topic :: Utilities",
    ],
)
