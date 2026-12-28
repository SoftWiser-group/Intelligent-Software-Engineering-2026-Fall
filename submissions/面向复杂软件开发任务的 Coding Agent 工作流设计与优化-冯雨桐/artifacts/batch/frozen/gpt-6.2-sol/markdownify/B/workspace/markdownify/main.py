"""Command-line interface for converting HTML from a file or standard input."""

import argparse
import json
import re
import sys
from pathlib import Path

from bs4 import FeatureNotFound

from . import __version__, markdownify


def _mode(*choices, allow_none=False):
    def parse(value):
        value = value.lower()
        if allow_none and value == "none":
            return None
        if value not in choices:
            allowed = choices + (("none",) if allow_none else ())
            raise argparse.ArgumentTypeError(f"expected one of {', '.join(allowed)}")
        return value

    return parse


def _positive_int(value):
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a positive integer") from None
    if number <= 0:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def _bs4_options(value):
    if not value.lstrip().startswith("{"):
        return value
    try:
        return json.loads(value)
    except json.JSONDecodeError as error:
        raise argparse.ArgumentTypeError(f"invalid BeautifulSoup options: {error.msg}") from error


def _build_parser():
    parser = argparse.ArgumentParser(
        prog="markdownify",
        description="Convert HTML to Markdown from a file or standard input.",
        argument_default=argparse.SUPPRESS,
    )
    parser.add_argument("html_file", nargs="?", help="UTF-8 HTML file or '-' for standard input")
    filters = parser.add_mutually_exclusive_group()
    filters.add_argument("-s", "--strip", action="extend", nargs="+", metavar="TAG",
                         help="omit formatting for the given tags")
    filters.add_argument("-c", "--convert", action="extend", nargs="+", metavar="TAG",
                         help="convert only the given tags")
    parser.add_argument("-a", "--autolinks", action=argparse.BooleanOptionalAction,
                        help="use angle brackets when a URL matches its link text")
    parser.add_argument("--default-title", action=argparse.BooleanOptionalAction,
                        help="use the URL as a title when a link lacks one")
    parser.add_argument("--heading-style", type=_mode("atx", "atx_closed", "underlined", "setext"),
                        metavar="STYLE", help="choose atx, atx_closed, underlined, or setext")
    parser.add_argument("-b", "--bullets", help="bullet markers to cycle through in nested lists")
    parser.add_argument("--strong-em-symbol", type=_mode("*", "_", "asterisk", "underscore"),
                        metavar="SYMBOL", help="use '*' or '_' for emphasis")
    parser.add_argument("--sub-symbol", help="markup for subscripts")
    parser.add_argument("--sup-symbol", help="markup for superscripts")
    parser.add_argument("--newline-style", type=_mode("spaces", "backslash"),
                        metavar="STYLE", help="use spaces or a backslash for hard line breaks")
    parser.add_argument("--code-language", help="default fenced code language")
    for name, help_text in (
        ("escape-asterisks", "escape literal asterisks"),
        ("escape-underscores", "escape literal underscores"),
        ("escape-misc", "escape other Markdown punctuation"),
        ("table-infer-header", "use the first row as a header when a table has none"),
    ):
        parser.add_argument(f"--{name}", action=argparse.BooleanOptionalAction, help=help_text)
    parser.add_argument("--keep-inline-images-in", action="extend", nargs="+", metavar="TAG",
                        help="keep images in the given inline-only tags")
    parser.add_argument("-w", "--wrap", action=argparse.BooleanOptionalAction,
                        help="wrap paragraph text")
    parser.add_argument("--wrap-width", type=_positive_int, metavar="WIDTH",
                        help="maximum width when wrapping paragraph text")
    parser.add_argument("--strip-document", type=_mode("lstrip", "rstrip", "strip", allow_none=True),
                        metavar="MODE", help="trim document boundaries with lstrip, rstrip, strip, or none")
    parser.add_argument("--strip-pre", type=_mode("strip", "strip_one", allow_none=True),
                        metavar="MODE", help="trim code blocks with strip, strip_one, or none")
    parser.add_argument("--bs4-options", type=_bs4_options, metavar="PARSER",
                        help="BeautifulSoup parser name or JSON keyword options")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


_TAG_LIST_FLAGS = {"--strip", "-s", "--convert", "-c", "--keep-inline-images-in"}


def _prepare_argv(argv):
    # A bullet string beginning with '-' would otherwise look like an option.
    prepared = []
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg == "--":
            prepared.extend(argv[index:])
            return prepared
        if arg in {"--bullets", "-b"} and index + 1 < len(argv):
            value = argv[index + 1]
            if value.startswith("-") and all(marker in "-*+" for marker in value):
                prepared.append(f"{arg}={value}")
                index += 2
                continue
        prepared.append(arg)
        index += 1

    # A final path can follow a variable-length tag list. The '--' separator
    # also supports ambiguous filenames, such as a bare name matching a tag.
    if prepared and (prepared[-1] == "-" or not prepared[-1].startswith("-")):
        path = prepared[-1]
        for flag_index in range(len(prepared) - 2, -1, -1):
            flag = prepared[flag_index]
            if not flag.startswith("-"):
                continue
            option, equals, _ = flag.partition("=")
            if option in _TAG_LIST_FLAGS and (equals or flag_index < len(prepared) - 2):
                if path == "-" or not re.fullmatch(r"[\w:-]+(?:,[\w:-]+)*", path) or Path(path).is_file():
                    prepared.insert(len(prepared) - 1, "--")
            break
    return prepared


def main(argv=None):
    """Read HTML, print Markdown with a terminating newline, and return zero."""
    parser = _build_parser()
    options = vars(parser.parse_args(_prepare_argv(sys.argv[1:] if argv is None else list(argv))))
    filename = options.pop("html_file", "-")
    for option in ("strip", "convert", "keep_inline_images_in"):
        if option in options:
            tags = [tag.strip() for value in options[option] for tag in value.split(",") if tag.strip()]
            if not tags:
                parser.error(f"--{option.replace('_', '-')} requires at least one tag")
            options[option] = tags
    if "bullets" in options and not options["bullets"]:
        parser.error("--bullets requires at least one marker")
    try:
        html = sys.stdin.read() if filename == "-" else Path(filename).read_text(encoding="utf-8-sig")
        result = markdownify(html, **options)
    except (OSError, ValueError, TypeError, FeatureNotFound) as error:
        parser.error(str(error))
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
