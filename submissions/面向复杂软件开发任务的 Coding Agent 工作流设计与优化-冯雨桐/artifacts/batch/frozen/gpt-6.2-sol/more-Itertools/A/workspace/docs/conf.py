"""Sphinx configuration for the iterator reference."""

from more_itertools import __version__

project = 'More-Itertools'
release = __version__
extensions = ['sphinx.ext.autodoc', 'sphinx.ext.doctest']
html_theme = 'furo'
html_static_path = ['_static']
html_css_files = ['theme_overrides.css']
exclude_patterns = ['_build']
