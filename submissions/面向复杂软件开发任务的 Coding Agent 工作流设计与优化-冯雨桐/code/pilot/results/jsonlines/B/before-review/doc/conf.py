"""
Sphinx documentation configuration for jsonlines.
"""

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

from jsonlines import __version__  # noqa: E402

project = "jsonlines"
copyright = "2016-2025, Wouter Bolsterlee and contributors"
author = "Wouter Bolsterlee"
release = __version__
version = ".".join(release.split(".")[:2])

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.intersphinx",
    "sphinx.ext.viewcode",
]

intersphinx_mapping = {"python": ("https://docs.python.org/3", None)}

templates_path = []
exclude_patterns = ["_build"]

html_theme = "alabaster"
html_static_path = []

autodoc_member_order = "bysource"
