from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from more_itertools import __version__

project = 'More-Itertools'
release = __version__
extensions = ['sphinx.ext.autodoc', 'sphinx.ext.doctest']
html_theme = 'furo'
html_static_path = ['_static']
html_css_files = ['theme_overrides.css']
exclude_patterns = ['_build']
