"""Sphinx configuration for More-Itertools."""
import os
import sys

sys.path.insert(0, os.path.abspath('..'))

project = 'More-Itertools'
copyright = 'More-Itertools contributors'
author = 'More-Itertools contributors'
release = '10.8.0'

extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.viewcode',
    'sphinx.ext.napoleon',
]
templates_path = ['_templates']
exclude_patterns = ['_build']
html_theme = 'furo'
html_static_path = ['_static']
