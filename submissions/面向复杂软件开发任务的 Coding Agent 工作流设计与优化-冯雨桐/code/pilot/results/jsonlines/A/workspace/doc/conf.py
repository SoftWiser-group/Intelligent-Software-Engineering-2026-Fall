# Configuration file for the Sphinx documentation builder.

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

import jsonlines  # noqa: E402

project = "jsonlines"
author = "jsonlines contributors"
copyright = "jsonlines contributors"
version = jsonlines.__version__
release = jsonlines.__version__

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.intersphinx",
    "sphinx.ext.viewcode",
]

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
}

templates_path = []
exclude_patterns = ["_build"]

html_theme = "alabaster"
html_static_path = []

autodoc_member_order = "bysource"
