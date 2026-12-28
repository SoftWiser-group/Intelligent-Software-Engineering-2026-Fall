"""Build the single-module Retrying distribution."""

from pathlib import Path
from runpy import run_path

from setuptools import setup


ROOT = Path(__file__).resolve().parent
setup(
    name='retrying',
    version=run_path(str(ROOT / 'retrying.py'))['__version__'],
    description='Configurable retry policies for synchronous Python functions',
    long_description=(ROOT / 'README.rst').read_text(encoding='utf-8'),
    long_description_content_type='text/x-rst',
    py_modules=['retrying'],
    python_requires='>=3.8',
    install_requires=['six>=1.7.0'],
    test_suite='test_retrying',
)
