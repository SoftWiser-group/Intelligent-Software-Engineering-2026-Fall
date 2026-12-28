import os
import sys

sys.path.insert(0, os.path.abspath('..'))

project = 'More Itertools'
copyright = '2012, Erik Rose'
author = 'Erik Rose'

import more_itertools  # noqa: E402

release = more_itertools.__version__
version = '.'.join(release.split('.')[:2])

extensions = ['sphinx.ext.autodoc', 'sphinx.ext.doctest']
templates_path = []
exclude_patterns = ['_build']
master_doc = 'index'

html_theme = 'furo'
html_static_path = ['_static']
html_css_files = ['theme_overrides.css']
