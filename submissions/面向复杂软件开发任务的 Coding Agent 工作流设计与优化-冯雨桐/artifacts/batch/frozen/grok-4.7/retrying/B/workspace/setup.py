#!/usr/bin/env python
# -*- coding: utf-8 -*-
import os

from setuptools import setup

here = os.path.abspath(os.path.dirname(__file__))

about = {}
with open(os.path.join(here, "retrying.py"), "r") as f:
    for line in f:
        if line.startswith("__version__"):
            exec(line, about)
            break

setup(
    name="retrying",
    version=about.get("__version__", "1.3.3"),
    description="General-purpose retrying library",
    long_description=(
        "Retrying is a general-purpose Python retry library. "
        "Decorate any callable with @retry or drive retries explicitly "
        "through the Retrying class."
    ),
    author="Retrying contributors",
    url="https://github.com/rholder/retrying",
    py_modules=["retrying"],
    install_requires=["six>=1.7.0"],
    python_requires=">=2.7, !=3.0.*, !=3.1.*, !=3.2.*, !=3.3.*",
    license="Apache 2.0",
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python",
        "Programming Language :: Python :: 2",
        "Programming Language :: Python :: 2.7",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
