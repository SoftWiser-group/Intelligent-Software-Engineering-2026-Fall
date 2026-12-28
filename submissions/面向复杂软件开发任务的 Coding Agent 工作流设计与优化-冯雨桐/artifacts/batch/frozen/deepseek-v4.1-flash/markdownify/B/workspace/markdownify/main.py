"""Command line interface for :mod:`markdownify`."""

from __future__ import annotations

import argparse
import sys

from . import (
    ATX,
    ATX_CLOSED,
    UNDERLINED,
    markdownify,
)


def _split_tags(values):
    """Flatten repeated/comma-separated tag arguments."""

    result = []
    for value in values or []:
        result.extend(part.strip() for part in value.split(",") if part.strip())
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="markdownify",
        description="Convert HTML to Markdown.",
    )
    parser.add_argument(
        "html_file",
        nargs="?",
        help="HTML file to convert (reads standard input when omitted).",
    )

    tags = parser.add_mutually_exclusive_group()
    tags.add_argument(
        "-s",
        "--strip",
        action="append",
        metavar="TAG",
        help="Tags to exclude (repeatable; comma-separated values accepted).",
    )
    tags.add_argument(
        "-c",
        "--convert",
        action="append",
        metavar="TAG",
        help="Tags to convert (repeatable; comma-separated values accepted).",
    )

    autolinks = parser.add_mutually_exclusive_group()
    autolinks.add_argument(
        "-a", "--autolinks", dest="autolinks", action="store_true", help="Enable automatic links."
    )
    autolinks.add_argument(
        "--no-autolinks",
        dest="autolinks",
        action="store_false",
        help="Disable automatic links.",
    )
    parser.set_defaults(autolinks=True)

    parser.add_argument(
        "--default-title",
        action="store_true",
        help="Use the href as a default link title.",
    )
    parser.add_argument(
        "--heading-style",
        choices=[ATX, ATX_CLOSED, UNDERLINED],
        default=UNDERLINED,
        help="Heading style (default: underlined).",
    )
    parser.add_argument("-b", "--bullets", default="*+-", help="List marker characters.")
    parser.add_argument(
        "--strong-em-symbol",
        choices=["*", "_"],
        default="*",
        help="Symbol used for strong/emphasis markup.",
    )
    parser.add_argument(
        "--newline-style",
        choices=["spaces", "backslash"],
        default="spaces",
        help="Style used for hard line breaks.",
    )
    parser.add_argument("--code-language", default="", help="Code block language.")
    parser.add_argument(
        "-w", "--wrap", action="store_true", help="Wrap generated text."
    )
    parser.add_argument("--wrap-width", type=int, default=80, help="Wrap width.")
    parser.add_argument(
        "--bs4-options",
        default="html.parser",
        help="BeautifulSoup parser/options.",
    )
    parser.add_argument(
        "--escape-asterisks",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Escape asterisks in text.",
    )
    parser.add_argument(
        "--escape-underscores",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Escape underscores in text.",
    )
    parser.add_argument(
        "--escape-misc",
        action="store_true",
        help="Escape additional Markdown punctuation.",
    )
    parser.add_argument(
        "--keep-inline-images-in",
        action="append",
        default=[],
        metavar="TAG",
        help="Parent tags in which inline images are kept.",
    )
    parser.add_argument(
        "--table-infer-header",
        action="store_true",
        help="Infer a table header from the first row.",
    )
    parser.add_argument(
        "--strip-document",
        choices=["lstrip", "rstrip", "strip", "none"],
        default="strip",
        help="Document whitespace policy.",
    )
    parser.add_argument(
        "--strip-pre",
        choices=["strip", "strip_one", "none"],
        default="strip",
        help="Preformatted block whitespace policy.",
    )
    parser.add_argument("--sub-symbol", default="", help="Subscript marker.")
    parser.add_argument("--sup-symbol", default="", help="Superscript marker.")
    return parser


def _normalise_argv(argv):
    """Allow option values which themselves start with a dash."""

    result = []
    index = 0
    while index < len(argv):
        argument = argv[index]
        if (
            argument in ("-b", "--bullets")
            and index + 1 < len(argv)
            and argv[index + 1].startswith("-")
        ):
            result.append("%s=%s" % (argument, argv[index + 1]))
            index += 2
            continue
        result.append(argument)
        index += 1
    return result


def main(argv=None) -> int:
    parser = build_parser()
    if argv is None:
        argv = sys.argv[1:]
    args = parser.parse_args(_normalise_argv(list(argv)))

    if args.html_file:
        with open(args.html_file, encoding="utf-8") as html_file:
            html = html_file.read()
    else:
        html = sys.stdin.read()

    options = {
        "autolinks": args.autolinks,
        "bullets": args.bullets,
        "bs4_options": args.bs4_options,
        "code_language": args.code_language,
        "default_title": args.default_title,
        "escape_asterisks": args.escape_asterisks,
        "escape_misc": args.escape_misc,
        "escape_underscores": args.escape_underscores,
        "heading_style": args.heading_style,
        "keep_inline_images_in": _split_tags(args.keep_inline_images_in),
        "newline_style": args.newline_style,
        "strip": _split_tags(args.strip) if args.strip is not None else None,
        "convert": _split_tags(args.convert) if args.convert is not None else None,
        "strip_document": None if args.strip_document == "none" else args.strip_document,
        "strip_pre": None if args.strip_pre == "none" else args.strip_pre,
        "strong_em_symbol": args.strong_em_symbol,
        "sub_symbol": args.sub_symbol,
        "sup_symbol": args.sup_symbol,
        "table_infer_header": args.table_infer_header,
        "wrap": args.wrap,
        "wrap_width": args.wrap_width,
    }
    print(markdownify(html, **options))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
