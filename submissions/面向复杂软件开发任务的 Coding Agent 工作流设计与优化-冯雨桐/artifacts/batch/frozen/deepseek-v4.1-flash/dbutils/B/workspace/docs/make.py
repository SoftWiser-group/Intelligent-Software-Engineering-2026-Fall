#!/usr/bin/env python
"""Build the HTML documentation from the reStructuredText sources."""

import pathlib
import sys

try:
    from docutils.core import publish_file
except ImportError:  # documentation generation is optional
    print("docutils is required to build the documentation")
    sys.exit(1)


def main():
    docs = pathlib.Path(__file__).parent
    for source in ("main.rst", "main.de.rst", "changelog.rst"):
        src = docs / source
        dst = src.with_suffix(".html")
        publish_file(
            source_path=str(src),
            destination_path=str(dst),
            writer_name="html",
            settings_overrides={"stylesheet_path": "doc.css,docutils.css"},
        )
        print("wrote", dst)


if __name__ == "__main__":
    main()
