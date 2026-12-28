"""Sphinx configuration for the More Itertools documentation."""
import os
import sys

sys.path.insert(0, os.path.abspath('..'))

project = 'More Itertools'
author = 'More Itertools contributors'
release = '10.8.0'
extensions = ['sphinx.ext.autodoc', 'sphinx.ext.doctest', 'sphinx.ext.viewcode']
templates_path = ['_templates']
exclude_patterns = ['_build']
html_theme = 'furo'
html_static_path = ['_static']
master_doc = 'index'
