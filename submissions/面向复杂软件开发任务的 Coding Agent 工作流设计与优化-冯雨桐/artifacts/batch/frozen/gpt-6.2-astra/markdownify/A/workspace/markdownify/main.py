"""Command-line entry point for HTML-to-Markdown conversion."""

import argparse
import json
from pathlib import Path
import sys

from bs4 import FeatureNotFound

from . import __version__, markdownify


def _parser_options(value):
    if not value.lstrip().startswith('{'):
        return value
    try:
        return json.loads(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def _arguments():
    parser = argparse.ArgumentParser(prog='markdownify', description=__doc__,
                                     argument_default=argparse.SUPPRESS)
    parser.add_argument('--version', action='version', version=__version__)
    parser.add_argument('html_file', nargs='?', default=None, help='HTML input file (default: stdin)')
    filters = parser.add_mutually_exclusive_group()
    filters.add_argument('-s', '--strip', nargs='+', metavar='TAG', help='omit markup for these tags')
    filters.add_argument('-c', '--convert', nargs='+', metavar='TAG', help='convert only these tags')
    parser.add_argument('-a', '--autolinks', action=argparse.BooleanOptionalAction,
                        help='use angle brackets for links whose text matches the URL')
    parser.add_argument('--default-title', action='store_true', help='use the URL as a missing link title')
    parser.add_argument('--heading-style', type=str.lower, choices=['atx', 'atx_closed', 'underlined', 'setext'],
                        help='Markdown heading style')
    parser.add_argument('-b', '--bullets', help='bullet markers to cycle through at successive levels')
    parser.add_argument('--strong-em-symbol', choices=['*', '_', 'asterisk', 'underscore'], type=str.lower,
                        help='strong and emphasis delimiter')
    parser.add_argument('--sub-symbol', help='subscript delimiter')
    parser.add_argument('--sup-symbol', help='superscript delimiter')
    parser.add_argument('--newline-style', type=str.lower, choices=['spaces', 'backslash'], help='hard break style')
    parser.add_argument('--code-language', help='language label for fenced code blocks')
    for flag, help_text in [('asterisks', 'asterisks'), ('underscores', 'underscores'), ('misc', 'other markup')]:
        parser.add_argument('--escape-' + flag, action=argparse.BooleanOptionalAction, help='escape ' + help_text)
    parser.add_argument('--keep-inline-images-in', nargs='+', metavar='TAG', help='retain images inside these tags')
    parser.add_argument('--table-infer-header', action='store_true', help='use first table row as header')
    parser.add_argument('-w', '--wrap', action='store_true', help='wrap paragraph lines')
    parser.add_argument('--wrap-width', type=int, help='paragraph wrap width in characters')
    parser.add_argument('--strip-document', type=str.lower, choices=['none', 'strip', 'lstrip', 'rstrip'],
                        help='strip document boundary newlines')
    parser.add_argument('--strip-pre', type=str.lower, choices=['none', 'strip', 'strip_one'],
                        help='strip blank lines from preformatted text')
    parser.add_argument('--bs4-options', type=_parser_options, help='parser name or JSON object for BeautifulSoup')
    return parser


def main(argv=None):
    parser = _arguments()
    args = list(sys.argv[1:] if argv is None else argv)
    # List markers can begin with a dash, which argparse would treat as an option.
    for index, arg in enumerate(args[:-1]):
        if arg in ('-b', '--bullets') and all(c in '-+*' for c in args[index + 1]):
            args[index:index + 2] = ['--bullets=' + args[index + 1]]
            break
    options = vars(parser.parse_args(args))
    path = options.pop('html_file')
    for key in ('strip', 'convert', 'keep_inline_images_in'):
        if key in options:
            tags = options[key]
            # A trailing input path may have been collected by nargs='+'.
            if (not path and len(tags) > 1 and tags[-1] == args[-1]
                    and (Path(tags[-1]).is_file() or '/' in tags[-1] or '.' in tags[-1] or tags[-1] == '-')):
                path = tags.pop()
            options[key] = [tag for word in tags for tag in word.split(',') if tag]
    for key in ('strip_document', 'strip_pre'):
        if options.get(key) == 'none':
            options[key] = None
    try:
        html = Path(path).read_bytes() if path and path != '-' else sys.stdin.read()
        print(markdownify(html, **options))
    except (OSError, ValueError, FeatureNotFound, TypeError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
