"""Command line interface for :mod:`markdownify`."""

from __future__ import annotations

import argparse
import os
import sys
from typing import Any, Dict, List, Optional

from . import (
    ATX,
    ATX_CLOSED,
    BACKSLASH,
    LSTRIP,
    RSTRIP,
    SPACES,
    STRIP,
    STRIP_ONE,
    UNDERLINED,
    __version__,
    markdownify,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="markdownify",
        description="Convert HTML to Markdown.",
    )
    parser.add_argument(
        "html_file",
        nargs="?",
        help="HTML file to convert. If omitted, read from standard input.",
    )
    parser.add_argument("--version", action="version", version=__version__)

    tag_group = parser.add_mutually_exclusive_group()
    tag_group.add_argument(
        "-s",
        "--strip",
        nargs="+",
        metavar="TAG",
        help="Tags to exclude from conversion (comma separated values are also accepted).",
    )
    tag_group.add_argument(
        "-c",
        "--convert",
        nargs="+",
        metavar="TAG",
        help="Tags to convert (comma separated values are also accepted).",
    )

    parser.add_argument(
        "-a",
        "--autolinks",
        dest="autolinks",
        action="store_true",
        default=True,
        help="Use automatic links where the link text matches its href (default).",
    )
    parser.add_argument(
        "--no-autolinks",
        dest="autolinks",
        action="store_false",
        help="Disable automatic links.",
    )
    parser.add_argument(
        "--default-title",
        action="store_true",
        help="Use the href as the link title when no title is supplied.",
    )
    parser.add_argument(
        "--heading-style",
        type=str.lower,
        choices=(ATX, ATX_CLOSED, UNDERLINED),
        default=UNDERLINED,
        help="Heading style (default: underlined).",
    )
    parser.add_argument(
        "-b",
        "--bullets",
        default="*+-",
        help="Characters to cycle through for unordered list bullets.",
    )
    parser.add_argument(
        "--strong-em-symbol",
        default="*",
        help="Symbol used for strong/emphasis markup ('*' or '_').",
    )
    parser.add_argument("--sub-symbol", default="", help="Symbol used for subscript text.")
    parser.add_argument("--sup-symbol", default="", help="Symbol used for superscript text.")
    parser.add_argument(
        "--newline-style",
        type=str.lower,
        choices=(SPACES, BACKSLASH),
        default=SPACES,
        help="Style used for hard line breaks.",
    )
    parser.add_argument("--code-language", default="", help="Default fenced-code language.")
    parser.add_argument(
        "--escape-asterisks",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Escape asterisks in text (default: enabled).",
    )
    parser.add_argument(
        "--escape-underscores",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Escape underscores in text (default: enabled).",
    )
    parser.add_argument(
        "--escape-misc",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Escape other Markdown punctuation (default: disabled).",
    )
    parser.add_argument(
        "--keep-inline-images-in",
        nargs="+",
        metavar="TAG",
        default=None,
        help="Parent tags in which inline images may be kept.",
    )
    parser.add_argument(
        "--table-infer-header",
        action="store_true",
        help="Infer a header row when a table does not contain <th> cells.",
    )
    parser.add_argument(
        "-w",
        "--wrap",
        action="store_true",
        help="Wrap paragraph text.",
    )
    parser.add_argument(
        "--wrap-width",
        type=int,
        default=80,
        help="Line width used with --wrap (default: 80).",
    )
    parser.add_argument(
        "--strip-document",
        type=str.lower,
        choices=(LSTRIP, RSTRIP, STRIP, "none"),
        default=STRIP,
        help="How to strip the final document.",
    )
    parser.add_argument(
        "--strip-pre",
        type=str.lower,
        choices=(STRIP, STRIP_ONE, "none"),
        default=STRIP,
        help="How to strip whitespace around fenced code blocks.",
    )
    parser.add_argument(
        "--bs4-options",
        default="html.parser",
        help="BeautifulSoup parser name.",
    )
    return parser


def _option_values(namespace: argparse.Namespace) -> Dict[str, Any]:
    values = vars(namespace).copy()
    values.pop("html_file", None)

    if values.get("strip") is None:
        values.pop("strip", None)
    if values.get("convert") is None:
        values.pop("convert", None)
    if values.get("keep_inline_images_in") is None:
        values.pop("keep_inline_images_in", None)
    if values.get("strip_document") == "none":
        values["strip_document"] = None
    if values.get("strip_pre") == "none":
        values["strip_pre"] = None

    symbol = values.get("strong_em_symbol")
    if isinstance(symbol, str):
        low = symbol.lower()
        if low in ("asterisk", "*"):
            values["strong_em_symbol"] = "*"
        elif low in ("underscore", "_"):
            values["strong_em_symbol"] = "_"

    return values


def _recover_trailing_filename(namespace: argparse.Namespace) -> None:
    """Work around ``nargs='+'`` consuming a positional file name.

    ``--strip a b input.html`` is valid command line usage, but the ``+``
    action cannot distinguish ``input.html`` from another tag.  If the
    positional slot is empty and the final tag value names an existing file,
    treat it as the input file.
    """

    if namespace.html_file is not None:
        return
    for attribute in ("strip", "convert", "keep_inline_images_in"):
        values = getattr(namespace, attribute, None)
        if not values:
            continue
        candidate = values[-1]
        looks_like_file = (
            candidate == "-"
            or os.path.exists(candidate)
            or candidate.lower().endswith((".html", ".htm", ".xhtml"))
            or os.path.sep in candidate
        )
        if looks_like_file:
            namespace.html_file = candidate
            del values[-1]
            if not values:
                setattr(namespace, attribute, None)
            return


def main(argv: Optional[List[str]] = None) -> None:
    """Run the ``markdownify`` command line program."""

    if argv is None:
        argv = sys.argv[1:]

    parser = _build_parser()
    namespace = parser.parse_args(argv)
    _recover_trailing_filename(namespace)

    filename = namespace.html_file
    if filename and filename != "-":
        with open(filename, "r", encoding="utf-8") as handle:
            html = handle.read()
    else:
        html = sys.stdin.read()

    result = markdownify(html, **_option_values(namespace))
    print(result)


if __name__ == "__main__":  # pragma: no cover
    main()
