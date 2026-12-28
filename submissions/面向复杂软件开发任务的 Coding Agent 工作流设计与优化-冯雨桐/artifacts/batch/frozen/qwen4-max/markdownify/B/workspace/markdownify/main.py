"""Command-line interface for Python-Markdownify.

Reads HTML from a file (or standard input) and prints Markdown.
"""

import argparse
import os
import sys

from markdownify import (
    markdownify,
    ASTERISK, UNDERSCORE,
)


def main(argv=sys.argv[1:]):
    parser = argparse.ArgumentParser(
        prog='markdownify',
        description='Convert HTML to Markdown.',
    )
    parser.add_argument(
        'html', nargs='?', type=argparse.FileType('r'), default=sys.stdin,
        help='HTML file to convert (defaults to standard input).',
    )

    tag_control = parser.add_mutually_exclusive_group()
    tag_control.add_argument('-s', '--strip', nargs='+', metavar='TAG',
                             help='A list of tags to exclude.')
    tag_control.add_argument('-c', '--convert', nargs='+', metavar='TAG',
                             help='A list of tags to convert.')

    parser.add_argument('-a', '--autolinks', action='store_true', default=True,
                        help='Use automatic link style when text matches href (default).')
    parser.add_argument('--no-autolinks', dest='autolinks', action='store_false',
                        help='Disable automatic link style.')
    parser.add_argument('--default-title', action='store_true',
                        help='Use the href as the link title when none is given.')

    parser.add_argument('--heading-style', choices=['atx', 'atx_closed', 'underlined'],
                        default='underlined', help='Heading conversion style.')
    parser.add_argument('-b', '--bullets', default='*+-',
                        help='List marker characters (cycled by nesting depth).')
    parser.add_argument('--strong-em-symbol', choices=[ASTERISK, UNDERSCORE],
                        default=ASTERISK, help='Emphasis symbol.')
    parser.add_argument('--sub-symbol', default='', help='Subscript symbol.')
    parser.add_argument('--sup-symbol', default='', help='Superscript symbol.')

    parser.add_argument('--newline-style', choices=['spaces', 'backslash'],
                        default='spaces', help='Line break style.')
    parser.add_argument('--code-language', default='',
                        help='Code block language identifier.')

    parser.add_argument('--escape-asterisks', action='store_true', default=True,
                        help='Escape asterisks in text (default).')
    parser.add_argument('--no-escape-asterisks', dest='escape_asterisks',
                        action='store_false', help='Do not escape asterisks.')
    parser.add_argument('--escape-underscores', action='store_true', default=True,
                        help='Escape underscores in text (default).')
    parser.add_argument('--no-escape-underscores', dest='escape_underscores',
                        action='store_false', help='Do not escape underscores.')
    parser.add_argument('--escape-misc', action='store_true',
                        help='Escape other Markdown punctuation.')

    parser.add_argument('--keep-inline-images-in', nargs='+', default=[],
                        metavar='TAG', help='Parent tags that allow inline images.')
    parser.add_argument('--table-infer-header', action='store_true',
                        help='Infer a table header from the first row.')

    parser.add_argument('-w', '--wrap', action='store_true',
                        help='Automatically wrap lines.')
    parser.add_argument('--wrap-width', type=int, default=80,
                        help='Line wrap width (default: 80).')

    parser.add_argument('--strip-document', choices=['lstrip', 'rstrip', 'strip'],
                        default='strip',
                        help='Leading/trailing whitespace policy for the document.')
    parser.add_argument('--strip-pre', choices=['strip', 'strip_one'],
                        default='strip',
                        help='Whitespace policy for code blocks.')
    parser.add_argument('--bs4-options', default='html.parser', metavar='PARSER',
                        help='BeautifulSoup parser options.')

    args = parser.parse_args(argv)

    # With nargs='+' tag lists, a trailing input file may have been consumed
    # by --strip/--convert; recover it when it names an existing file.
    html_file = args.html
    if html_file is sys.stdin:
        for tag_list in (args.strip, args.convert):
            if tag_list and os.path.isfile(tag_list[-1]):
                html_file = open(tag_list[-1], 'r', encoding='utf-8')
                tag_list.pop()
                break

    options = dict(
        autolinks=args.autolinks,
        default_title=args.default_title,
        heading_style=args.heading_style.upper(),
        bullets=args.bullets,
        strong_em_symbol=args.strong_em_symbol,
        sub_symbol=args.sub_symbol,
        sup_symbol=args.sup_symbol,
        newline_style=args.newline_style.upper(),
        code_language=args.code_language,
        escape_asterisks=args.escape_asterisks,
        escape_underscores=args.escape_underscores,
        escape_misc=args.escape_misc,
        keep_inline_images_in=args.keep_inline_images_in,
        table_infer_header=args.table_infer_header,
        wrap=args.wrap,
        wrap_width=args.wrap_width,
        strip_document=args.strip_document.upper() if args.strip_document else None,
        strip_pre=args.strip_pre.upper() if args.strip_pre else None,
        bs4_options=args.bs4_options,
    )
    if args.strip is not None:
        options['strip'] = [tag for group in args.strip for tag in group.split(',') if tag]
    if args.convert is not None:
        options['convert'] = [tag for group in args.convert for tag in group.split(',') if tag]

    html = html_file.read()
    print(markdownify(html, **options))


if __name__ == '__main__':
    main()
