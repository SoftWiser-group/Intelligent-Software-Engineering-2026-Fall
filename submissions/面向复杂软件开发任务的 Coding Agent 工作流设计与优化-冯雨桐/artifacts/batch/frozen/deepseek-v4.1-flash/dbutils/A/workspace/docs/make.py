#!/usr/bin/env python
"""Regenerate the HTML documentation from the reStructuredText sources."""

import pathlib
import sys

try:
    from docutils.core import publish_file
except ImportError:
    sys.exit("Install docutils to regenerate the HTML documentation")


def main():
    base = pathlib.Path(__file__).resolve().parent
    for rst_name, html_name in (
        ("main.rst", "main.html"),
        ("main.de.rst", "main.de.html"),
        ("changelog.rst", "changelog.html"),
    ):
        source = base / rst_name
        destination = base / html_name
        publish_file(
            source_path=str(source),
            destination_path=str(destination),
            writer_name="html",
            settings_overrides={
                "stylesheet_path": "doc.css",
                "embed_stylesheet": False,
                "report_level": 2,
            },
        )
        print("%s -> %s" % (rst_name, html_name))


if __name__ == "__main__":
    main()
