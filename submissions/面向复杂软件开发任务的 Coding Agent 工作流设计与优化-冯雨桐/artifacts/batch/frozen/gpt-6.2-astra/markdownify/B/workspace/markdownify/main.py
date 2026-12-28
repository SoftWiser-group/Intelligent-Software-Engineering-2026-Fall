"""Command-line interface for the HTML-to-Markdown converter."""

import argparse
import json
from pathlib import Path
import sys

from bs4 import FeatureNotFound

from . import __version__, markdownify


def _parser_options(value):
    if value.lstrip().startswith("{"):
        try:
            return json.loads(value)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(str(exc)) from exc
    return value


def _parser():
    parser = argparse.ArgumentParser(prog="markdownify", description="Convert HTML to Markdown.",
                                     argument_default=argparse.SUPPRESS)
    parser.add_argument("html_file", nargs="?", metavar="FILE", help="read HTML from FILE (default: stdin)")
    parser.add_argument("--version", action="version", version=__version__)
    filters = parser.add_mutually_exclusive_group()
    filters.add_argument("-s", "--strip", nargs="+", metavar="TAG", help="skip markup for these tags")
    filters.add_argument("-c", "--convert", nargs="+", metavar="TAG", help="convert only these tags")
    parser.add_argument("--keep-inline-images-in", nargs="+", metavar="TAG", help="keep images in these inline contexts")
    parser.add_argument("-a", "--autolinks", action=argparse.BooleanOptionalAction, help="use angle brackets for matching URLs")
    parser.add_argument("--default-title", action=argparse.BooleanOptionalAction, help="use the link URL as a fallback title")
    parser.add_argument("--heading-style", type=str.lower, choices=("underlined", "setext", "atx", "atx_closed"))
    parser.add_argument("-b", "--bullets", help="marker characters to cycle through at successive nesting depths")
    parser.add_argument("--strong-em-symbol", choices=("*", "_", "asterisk", "underscore"), type=str.lower)
    parser.add_argument("--sub-symbol", help="markup to wrap subscripts")
    parser.add_argument("--sup-symbol", help="markup to wrap superscripts")
    parser.add_argument("--newline-style", type=str.lower, choices=("spaces", "backslash"))
    parser.add_argument("--code-language", help="language label for fenced code blocks")
    for name in ("asterisks", "underscores", "misc"):
        parser.add_argument("--escape-" + name, action=argparse.BooleanOptionalAction,
                            help="escape " + ("other Markdown punctuation" if name == "misc" else name))
    parser.add_argument("--table-infer-header", action=argparse.BooleanOptionalAction, help="use first row as header")
    parser.add_argument("-w", "--wrap", action=argparse.BooleanOptionalAction, help="wrap paragraphs")
    parser.add_argument("--wrap-width", type=int, metavar="WIDTH")
    parser.add_argument("--strip-document", choices=("strip", "lstrip", "rstrip", "none"), type=str.lower)
    parser.add_argument("--strip-pre", choices=("strip", "strip_one", "none"), type=str.lower)
    parser.add_argument("--bs4-options", type=_parser_options, metavar="PARSER", help="parser name or JSON object")
    return parser


def main(argv=None):
    parser = _parser()
    args = list(sys.argv[1:] if argv is None else argv)
    # A bullet sequence such as -+* would otherwise look like another option.
    for index, token in enumerate(args[:-1]):
        value = args[index + 1]
        if token in ("--bullets", "-b") and value and set(value) <= set("*+-"):
            args[index:index + 2] = ["--bullets=" + value]
            break
    opts = vars(parser.parse_args(args))
    filename = opts.pop("html_file", None)
    for key in ("strip", "convert", "keep_inline_images_in"):
        if key not in opts:
            continue
        tags = opts[key]
        # A final FILE may directly follow a variable-length tag list.
        if not filename and len(tags) > 1 and tags[-1] == args[-1]:
            last = tags[-1]
            if last == "-" or Path(last).suffix or Path(last).is_file():
                filename = tags.pop()
        opts[key] = [tag.strip().lower() for group in tags for tag in group.split(",") if tag.strip()]
    for key in ("strip_document", "strip_pre"):
        if opts.get(key) == "none":
            opts[key] = None
    if opts.get("wrap_width", 1) < 1:
        parser.error("--wrap-width must be positive")
    try:
        if filename in (None, "-"):
            html = sys.stdin.read()
        else:
            html = Path(filename).read_text(encoding="utf-8")
        print(markdownify(html, **opts))
    except (OSError, ValueError, TypeError, FeatureNotFound) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
