"""Command-line interface for Python-Markdownify.

Usage::

    markdownify input.html > output.md
    cat input.html | markdownify > output.md
    markdownify -h
"""

import argparse
import sys

from markdownify import (
    markdownify,
    ATX, ATX_CLOSED, UNDERLINED,
    SPACES, BACKSLASH,
    ASTERISK, UNDERSCORE,
    LSTRIP, RSTRIP, STRIP, STRIP_ONE,
    __version__,
)


def _split_tags(values):
    """Allow both '--strip a b' and '--strip a,b' spellings."""
    if values is None:
        return None
    tags = []
    for value in values:
        tags.extend(tag for tag in value.split(',') if tag)
    return tags


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    parser = argparse.ArgumentParser(
        prog='markdownify',
        description='Convert HTML to Markdown.',
    )
    parser.add_argument('html', nargs='?', type=argparse.FileType('r'),
                        default=sys.stdin,
                        help='The HTML file to convert (default: stdin).')
    parser.add_argument('-V', '--version', action='version',
                        version='%(prog)s ' + __version__)

    tag_group = parser.add_mutually_exclusive_group()
    tag_group.add_argument('-s', '--strip', nargs='*', metavar='TAG',
                           default=None,
                           help='A list of tags to strip. Incompatible with --convert.')
    tag_group.add_argument('-c', '--convert', nargs='*', metavar='TAG',
                           default=None,
                           help='A list of tags to convert. Incompatible with --strip.')

    parser.add_argument('-a', '--autolinks', action='store_true', default=True,
                        help='Use automatic link style when the link text equals the href.')
    parser.add_argument('--no-autolinks', dest='autolinks', action='store_false',
                        help='Disable automatic links.')
    parser.add_argument('--default-title', action='store_true', default=False,
                        help='Use the href as the link title when no title is given.')
    parser.add_argument('--heading-style', default=UNDERLINED.lower(),
                        choices=(ATX.lower(), ATX_CLOSED.lower(), UNDERLINED.lower()),
                        help='The heading conversion style (default: underlined).')
    parser.add_argument('-b', '--bullets', default='*+-',
                        help='A string of bullet symbols to use for nested lists (default: *+-).')
    parser.add_argument('--strong-em-symbol', default=ASTERISK,
                        choices=(ASTERISK, UNDERSCORE),
                        help='The symbol to use for strong and emphasis (default: *).')
    parser.add_argument('--sub-symbol', default='',
                        help='The symbol to use for subscript text.')
    parser.add_argument('--sup-symbol', default='',
                        help='The symbol to use for superscript text.')
    parser.add_argument('--newline-style', default=SPACES.lower(),
                        choices=(SPACES.lower(), BACKSLASH.lower()),
                        help='The style of line breaks (default: spaces).')
    parser.add_argument('--code-language', default='',
                        help='The language identifier for fenced code blocks.')
    parser.add_argument('--escape-asterisks', action='store_true', default=True,
                        help='Escape asterisks in text (default).')
    parser.add_argument('--no-escape-asterisks', dest='escape_asterisks',
                        action='store_false', help='Do not escape asterisks.')
    parser.add_argument('--escape-underscores', action='store_true', default=True,
                        help='Escape underscores in text (default).')
    parser.add_argument('--no-escape-underscores', dest='escape_underscores',
                        action='store_false', help='Do not escape underscores.')
    parser.add_argument('--escape-misc', action='store_true', default=False,
                        help='Escape miscellaneous Markdown punctuation.')
    parser.add_argument('-i', '--keep-inline-images-in', nargs='*', metavar='TAG',
                        default=[],
                        help='Parent tags in which inline images are kept as images.')
    parser.add_argument('--table-infer-header', action='store_true', default=False,
                        help='Infer a table header from the first row when none is marked up.')
    parser.add_argument('-w', '--wrap', action='store_true', default=False,
                        help='Wrap all text to --wrap-width columns.')
    parser.add_argument('--wrap-width', type=int, default=80,
                        help='The line wrap width (default: 80).')
    parser.add_argument('--strip-document', default=STRIP.lower(),
                        choices=(LSTRIP.lower(), RSTRIP.lower(), STRIP.lower(), 'none'),
                        help='Leading/trailing whitespace policy for the document (default: strip).')
    parser.add_argument('--strip-pre', default=STRIP.lower(),
                        choices=(STRIP.lower(), STRIP_ONE.lower(), 'none'),
                        help='Whitespace policy for code blocks (default: strip).')
    parser.add_argument('--bs4-options', default='html.parser',
                        help='The BeautifulSoup parser to use (default: html.parser).')

    args = parser.parse_args(argv)

    options = {
        'strip': _split_tags(args.strip),
        'convert': _split_tags(args.convert),
        'autolinks': args.autolinks,
        'default_title': args.default_title,
        'heading_style': args.heading_style.upper(),
        'bullets': args.bullets,
        'strong_em_symbol': args.strong_em_symbol,
        'sub_symbol': args.sub_symbol,
        'sup_symbol': args.sup_symbol,
        'newline_style': args.newline_style.upper(),
        'code_language': args.code_language,
        'escape_asterisks': args.escape_asterisks,
        'escape_underscores': args.escape_underscores,
        'escape_misc': args.escape_misc,
        'keep_inline_images_in': args.keep_inline_images_in,
        'table_infer_header': args.table_infer_header,
        'wrap': args.wrap,
        'wrap_width': args.wrap_width,
        'strip_document': None if args.strip_document == 'none' else args.strip_document.upper(),
        'strip_pre': None if args.strip_pre == 'none' else args.strip_pre.upper(),
        'bs4_options': args.bs4_options,
    }

    html = args.html.read()
    print(markdownify(html, **options))


if __name__ == '__main__':
    main()