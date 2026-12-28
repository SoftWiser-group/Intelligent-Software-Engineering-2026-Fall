"""Command-line interface for markdownify."""

import argparse
import sys

from markdownify import markdownify as _markdownify


def _build_parser():
    parser = argparse.ArgumentParser(
        prog='markdownify',
        description='Convert HTML to Markdown.',
    )
    parser.add_argument('html_file', nargs='?', help='HTML file to convert (defaults to stdin).')
    parser.add_argument('-s', '--strip', nargs='+', metavar='TAG', help='Tags to exclude.')
    parser.add_argument('-c', '--convert', nargs='+', metavar='TAG', help='Tags to convert.')
    parser.add_argument('-a', '--autolinks', dest='autolinks', action='store_true', default=None,
                        help='Enable automatic links.')
    parser.add_argument('--no-autolinks', dest='autolinks', action='store_false',
                        help='Disable automatic links.')
    parser.add_argument('--default-title', dest='default_title', action='store_true', default=None,
                        help='Use the href as the link title when none is set.')
    parser.add_argument('--heading-style', dest='heading_style',
                        choices=['atx', 'atx_closed', 'underlined'],
                        help='Heading style.')
    parser.add_argument('-b', '--bullets', dest='bullets', help='List marker characters.')
    parser.add_argument('--strong-em-symbol', dest='strong_em_symbol', choices=['*', '_'],
                        help='Emphasis symbol.')
    parser.add_argument('--sub-symbol', dest='sub_symbol', help='Subscript symbol.')
    parser.add_argument('--sup-symbol', dest='sup_symbol', help='Superscript symbol.')
    parser.add_argument('--newline-style', dest='newline_style', choices=['spaces', 'backslash'],
                        help='Newline style.')
    parser.add_argument('--code-language', dest='code_language', help='Code block language identifier.')
    parser.add_argument('--escape-asterisks', dest='escape_asterisks', action='store_true', default=None,
                        help='Escape asterisks.')
    parser.add_argument('--no-escape-asterisks', dest='escape_asterisks', action='store_false',
                        help='Do not escape asterisks.')
    parser.add_argument('--escape-underscores', dest='escape_underscores', action='store_true', default=None,
                        help='Escape underscores.')
    parser.add_argument('--no-escape-underscores', dest='escape_underscores', action='store_false',
                        help='Do not escape underscores.')
    parser.add_argument('--escape-misc', dest='escape_misc', action='store_true', default=None,
                        help='Escape miscellaneous Markdown punctuation.')
    parser.add_argument('--no-escape-misc', dest='escape_misc', action='store_false',
                        help='Do not escape miscellaneous punctuation.')
    parser.add_argument('--table-infer-header', dest='table_infer_header', action='store_true', default=None,
                        help='Infer a header row when the table has none.')
    parser.add_argument('--keep-inline-images-in', dest='keep_inline_images_in', nargs='+', metavar='TAG',
                        help='Parent tags that allow inline images.')
    parser.add_argument('-w', '--wrap', dest='wrap', action='store_true', default=None,
                        help='Enable automatic line wrapping.')
    parser.add_argument('--wrap-width', dest='wrap_width', type=int, help='Line wrap width.')
    parser.add_argument('--strip-document', dest='strip_document',
                        choices=['lstrip', 'rstrip', 'strip', 'strip_one', 'none'],
                        help='Document whitespace policy.')
    parser.add_argument('--strip-pre', dest='strip_pre',
                        choices=['strip', 'strip_one', 'none'],
                        help='Code block whitespace policy.')
    parser.add_argument('--bs4-options', dest='bs4_options', help='BeautifulSoup parser name.')
    return parser


def _options_from_args(args):
    mapping = {
        'strip': args.strip,
        'convert': args.convert,
        'autolinks': args.autolinks,
        'default_title': args.default_title,
        'heading_style': args.heading_style,
        'bullets': args.bullets,
        'strong_em_symbol': args.strong_em_symbol,
        'sub_symbol': args.sub_symbol,
        'sup_symbol': args.sup_symbol,
        'newline_style': args.newline_style,
        'code_language': args.code_language,
        'escape_asterisks': args.escape_asterisks,
        'escape_underscores': args.escape_underscores,
        'escape_misc': args.escape_misc,
        'table_infer_header': args.table_infer_header,
        'keep_inline_images_in': args.keep_inline_images_in,
        'wrap': args.wrap,
        'wrap_width': args.wrap_width,
        'strip_document': None if args.strip_document == 'none' else args.strip_document,
        'strip_pre': None if args.strip_pre == 'none' else args.strip_pre,
        'bs4_options': args.bs4_options,
    }
    return {key: value for key, value in mapping.items() if value is not None}


def main(argv=None):
    """Run the markdownify CLI. Returns a process exit code."""
    if argv is None:
        argv = sys.argv[1:]
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.strip and args.convert:
        parser.error('specify either --strip or --convert, not both')

    if args.html_file:
        with open(args.html_file, 'r', encoding='utf-8') as handle:
            html = handle.read()
    else:
        html = sys.stdin.read()

    result = _markdownify(html, **_options_from_args(args))
    sys.stdout.write(result)
    if result and not result.endswith('\n'):
        sys.stdout.write('\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
