"""Command-line interface for markdownify."""
import argparse
import json
import os
import sys

from markdownify import (
    ATX, ATX_CLOSED, UNDERLINED, SPACES, BACKSLASH, ASTERISK, UNDERSCORE,
    LSTRIP, RSTRIP, STRIP, STRIP_ONE, markdownify,
)


def _tag_list(values):
    """Flatten ['a,b', 'c'] into ['a', 'b', 'c']."""
    tags = []
    for value in values:
        tags.extend(t.strip() for t in value.split(',') if t.strip())
    return tags


def _add_toggle(parser, name, dest, help_text, short=None):
    """Add --name / --no-name flags. Unset flags leave the library default."""
    names = ['--' + name]
    if short:
        names.insert(0, short)
    parser.add_argument(*names, dest=dest, action='store_true', default=None,
                        help=help_text)
    parser.add_argument('--no-' + name, dest=dest, action='store_false',
                        default=None, help='Disable: ' + help_text.lower())


def build_parser():
    parser = argparse.ArgumentParser(
        prog='markdownify',
        description='Convert HTML to Markdown.',
    )
    parser.add_argument('html_file', nargs='?',
                        help='HTML file to convert (default: read standard input).')

    group = parser.add_mutually_exclusive_group()
    group.add_argument('-s', '--strip', nargs='+', metavar='TAG',
                       help='Tags to exclude (space or comma separated).')
    group.add_argument('-c', '--convert', nargs='+', metavar='TAG',
                       help='Tags to convert (space or comma separated).')

    _add_toggle(parser, 'autolinks', 'autolinks',
                'Use <url> syntax when link text equals its href.', short='-a')
    _add_toggle(parser, 'default-title', 'default_title',
                'Use the href as the default link title.')
    parser.add_argument('--heading-style', type=str.lower,
                        choices=[ATX, ATX_CLOSED, UNDERLINED, 'setext'],
                        help='Heading style (default: underlined).')
    parser.add_argument('-b', '--bullets', metavar='BULLETS',
                        help='Characters used for nested list bullets (default: "*+-").')
    parser.add_argument('--strong-em-symbol', choices=[ASTERISK, UNDERSCORE],
                        help='Symbol for strong and emphasis (default: "*").')
    parser.add_argument('--sub-symbol', help='Markup surrounding <sub> text.')
    parser.add_argument('--sup-symbol', help='Markup surrounding <sup> text.')
    parser.add_argument('--newline-style', type=str.lower,
                        choices=[SPACES, BACKSLASH],
                        help='Line break style for <br> (default: spaces).')
    parser.add_argument('--code-language', metavar='LANGUAGE',
                        help='Language tag for fenced code blocks.')
    _add_toggle(parser, 'escape-asterisks', 'escape_asterisks',
                'Escape * characters.')
    _add_toggle(parser, 'escape-underscores', 'escape_underscores',
                'Escape _ characters.')
    _add_toggle(parser, 'escape-misc', 'escape_misc',
                'Escape other Markdown-significant characters.')
    parser.add_argument('--keep-inline-images-in', nargs='+', metavar='TAG',
                        help='Parent tags in which inline images are kept.')
    _add_toggle(parser, 'table-infer-header', 'table_infer_header',
                'Treat the first table row as the header when none is given.')
    _add_toggle(parser, 'wrap', 'wrap', 'Wrap paragraphs.', short='-w')
    parser.add_argument('--wrap-width', type=int, metavar='WIDTH',
                        help='Wrap width (default: 80).')
    parser.add_argument('--strip-document', type=str.lower,
                        choices=[LSTRIP, RSTRIP, STRIP, 'none'],
                        help='Strip newlines around the document (default: strip).')
    parser.add_argument('--strip-pre', type=str.lower,
                        choices=[STRIP, STRIP_ONE, 'none'],
                        help='Strip newlines inside <pre> blocks (default: strip).')
    parser.add_argument('--bs4-options', metavar='PARSER',
                        help='BeautifulSoup parser name, or a JSON object of '
                             'BeautifulSoup keyword arguments.')
    return parser


def _parse_bs4_options(value):
    if value.lstrip().startswith('{'):
        options = json.loads(value)
        if not isinstance(options, dict):
            raise ValueError('--bs4-options JSON must be an object')
        return options
    return value


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    parser = build_parser()
    args = parser.parse_args(argv)

    # 'nargs=+' options greedily consume a trailing file name
    # (``--strip a input.html``). If no file was given and the last value is
    # an existing file, treat it as the input file instead of a tag.
    if args.html_file is None:
        for key in ('strip', 'convert', 'keep_inline_images_in'):
            values = getattr(args, key)
            if values and len(values) > 1 and os.path.isfile(values[-1]):
                args.html_file = values[-1]
                setattr(args, key, values[:-1])
                break

    options = {}
    for key, value in vars(args).items():
        if key == 'html_file' or value is None:
            continue
        options[key] = value

    for key in ('strip', 'convert', 'keep_inline_images_in'):
        if key in options:
            options[key] = _tag_list(options[key])
    if options.get('heading_style') == 'setext':
        options['heading_style'] = UNDERLINED
    for key in ('strip_document', 'strip_pre'):
        if options.get(key) == 'none':
            options[key] = None
    if 'bs4_options' in options:
        try:
            options['bs4_options'] = _parse_bs4_options(options['bs4_options'])
        except ValueError as exc:
            parser.error('invalid --bs4-options: %s' % exc)

    if args.html_file and args.html_file != '-':
        try:
            with open(args.html_file, encoding='utf-8') as f:
                html = f.read()
        except OSError as exc:
            parser.error('cannot read %s: %s' % (args.html_file, exc.strerror or exc))
    else:
        html = sys.stdin.read()

    try:
        result = markdownify(html, **options)
    except ValueError as exc:
        parser.error(str(exc))
    sys.stdout.write(result)
    if result and not result.endswith('\n'):
        sys.stdout.write('\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
