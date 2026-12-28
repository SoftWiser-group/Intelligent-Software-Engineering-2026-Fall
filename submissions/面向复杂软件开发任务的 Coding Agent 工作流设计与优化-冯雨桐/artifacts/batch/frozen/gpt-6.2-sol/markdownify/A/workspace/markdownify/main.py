"""Command-line interface for HTML to Markdown conversion."""

import argparse
from importlib import import_module
import json
from pathlib import Path
import sys

from bs4 import FeatureNotFound

from . import __version__, markdownify


def _parser_options(value):
    if value.startswith('{'):
        try:
            return json.loads(value)
        except ValueError as error:
            raise argparse.ArgumentTypeError(f'invalid parser options: {error}') from error
    return value


def _strip_policy(value):
    return None if value.lower() == 'none' else value.lower().replace('-', '_')


def _language_callback(value):
    module, separator, name = value.partition(':')
    if not separator or not module or not name:
        raise argparse.ArgumentTypeError('expected a callback in MODULE:FUNCTION form')
    try:
        callback = getattr(import_module(module), name)
    except (ImportError, AttributeError) as error:
        raise argparse.ArgumentTypeError(f'could not load {value}: {error}') from error
    if not callable(callback):
        raise argparse.ArgumentTypeError(f'{value} is not callable')
    return callback


def _build_parser():
    parser = argparse.ArgumentParser(
        description='Convert HTML to Markdown.', argument_default=argparse.SUPPRESS,
    )
    parser.add_argument('--version', action='version', version=f'%(prog)s {__version__}')
    parser.add_argument('html_file', nargs='?', default=None,
                        help='UTF-8 HTML file (defaults to stdin)')
    filters = parser.add_mutually_exclusive_group()
    filters.add_argument('-s', '--strip', nargs='+', action='extend', metavar='TAG',
                         help='skip these tag conversions (space or comma separated)')
    filters.add_argument('-c', '--convert', nargs='+', action='extend', metavar='TAG',
                         help='convert only these tags (space or comma separated)')
    boolean = argparse.BooleanOptionalAction
    parser.add_argument('-a', '--autolinks', action=boolean, help='use automatic links')
    parser.add_argument('--default-title', action=boolean, help='use the URL as a missing link title')
    parser.add_argument('--heading-style', type=str.lower,
                        choices=('atx', 'atx_closed', 'underlined', 'setext'), help='heading syntax')
    parser.add_argument('-b', '--bullets', help='list markers cycled at each nesting depth')
    parser.add_argument('--strong-em-symbol', type=str.lower,
                        choices=('*', '_', 'asterisk', 'underscore'), help='emphasis marker')
    parser.add_argument('--sub-symbol', help='markup for subscript')
    parser.add_argument('--sup-symbol', help='markup for superscript')
    parser.add_argument('--newline-style', type=str.lower,
                        choices=('spaces', 'backslash'), help='hard line break syntax')
    parser.add_argument('--code-language', help='default language for fenced code blocks')
    parser.add_argument('--code-language-callback', type=_language_callback, metavar='MODULE:FUNCTION',
                        help='derive the language from each pre tag')
    parser.add_argument('--escape-asterisks', action=boolean, help='escape literal asterisks')
    parser.add_argument('--escape-underscores', action=boolean, help='escape literal underscores')
    parser.add_argument('--escape-misc', action=boolean, help='escape additional Markdown punctuation')
    parser.add_argument('--keep-inline-images-in', nargs='+', action='extend', metavar='TAG',
                        help='retain full image markup in these inline contexts')
    parser.add_argument('--table-infer-header', action=boolean, help='use the first row as a header')
    parser.add_argument('-w', '--wrap', action=boolean, help='wrap paragraphs')
    parser.add_argument('--wrap-width', type=int, help='paragraph width (default: 80)')
    parser.add_argument('--strip-document', type=_strip_policy,
                        choices=('lstrip', 'rstrip', 'strip', None),
                        help='trim document boundary line breaks (use "none" to preserve them)')
    parser.add_argument('--strip-pre', type=_strip_policy, choices=('strip', 'strip_one', None),
                        help='trim code block boundaries (use "none" to preserve them)')
    parser.add_argument('--bs4-options', type=_parser_options, metavar='PARSER_OR_JSON',
                        help='BeautifulSoup parser name or JSON object of parser options')

    return parser


def _normalize_argv(argv):
    """Let a sequence of leading hyphen bullet markers be an option value."""
    normalized = []
    arguments = iter(argv)
    for argument in arguments:
        if argument == '--':
            normalized.extend([argument, *arguments])
            break
        if argument in {'-b', '--bullets'}:
            value = next(arguments, None)
            if value is not None and value.startswith('-') and set(value) <= {'-', '+', '*'}:
                normalized.append(f'--bullets={value}')
                continue
            normalized.append(argument)
            if value is not None:
                normalized.append(value)
        else:
            normalized.append(argument)
    return normalized


def _input_and_options(namespace, argv):
    options = vars(namespace)
    filename = options.pop('html_file')
    tag_options = ('strip', 'convert', 'keep_inline_images_in')
    # A variadic tag option can consume a trailing positional filename.
    # A path or an explicit stdin marker disambiguates that final argument.
    if filename is None and argv:
        last = argv[-1]
        for key in tag_options:
            tags = options.get(key)
            if (tags and len(tags) > 1 and tags[-1] == last
                    and (last == '-' or Path(last).suffix or Path(last).exists() or '/' in last)):
                filename = tags.pop()
                break
    for key in tag_options:
        if key in options:
            options[key] = [tag for value in options[key] for tag in value.split(',') if tag.strip()]
    return filename, options


def main(argv=None):
    """Read HTML, write Markdown to stdout, and return a process exit status."""
    parser = _build_parser()
    argv = _normalize_argv(sys.argv[1:] if argv is None else argv)
    try:
        filename, options = _input_and_options(parser.parse_args(argv), argv)
        if 'wrap_width' in options and options['wrap_width'] <= 0:
            parser.error('--wrap-width must be positive')
        if filename is None or filename == '-':
            html = sys.stdin.read()
        else:
            html = Path(filename).read_text(encoding='utf-8')
        result = markdownify(html, **options)
    except (OSError, ValueError, TypeError, FeatureNotFound) as error:
        parser.error(str(error))
    print(result)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
