"""Python-Markdownify: convert HTML to Markdown.

The main entry points are the :func:`markdownify` function and the
:class:`MarkdownConverter` class::

    from markdownify import markdownify, MarkdownConverter

    markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>')
    # '**Hello** [GitHub](http://github.com)'
"""

import re
from typing import Any, Callable, Dict, Optional, Set, Tuple

import six
import textwrap
from bs4 import BeautifulSoup, Comment, Doctype, NavigableString, Tag

__version__ = '1.0.0'

# Heading styles
ATX = 'ATX'
ATX_CLOSED = 'ATX_CLOSED'
SETEXT = 'SETEXT'          # compatibility alias for UNDERLINED
UNDERLINED = 'UNDERLINED'

# Newline styles
SPACES = 'SPACES'
BACKSLASH = 'BACKSLASH'

# Strong and emphasis symbols
ASTERISK = '*'
UNDERSCORE = '_'

# Document / pre whitespace stripping styles
LSTRIP = 'LSTRIP'
RSTRIP = 'RSTRIP'
STRIP = 'STRIP'
STRIP_ONE = 'STRIP_ONE'


line_beginning_re = re.compile(r'^', re.MULTILINE)
whitespace_re = re.compile(r'[\t ]+')
all_whitespace_re = re.compile(r'[\t \r\n]+')
newline_whitespace_re = re.compile(r'[\t \r\n]*[\r\n][\t \r\n]*')
html_heading_re = re.compile(r'h([1-9][0-9]*)$')
multiple_newlines_re = re.compile(r'\n{3,}')


__all__ = [
    'markdownify', 'MarkdownConverter',
    'ATX', 'ATX_CLOSED', 'SETEXT', 'UNDERLINED',
    'SPACES', 'BACKSLASH', 'ASTERISK', 'UNDERSCORE',
    'LSTRIP', 'RSTRIP', 'STRIP', 'STRIP_ONE',
    'abstract_inline_conversion', 'chomp', 'strip_pre', 'strip1_pre',
    'should_remove_whitespace_inside', 'should_remove_whitespace_outside',
    '__version__',
]


def strip1_pre(text):
    """Remove a single leading and a single trailing newline from *text*."""
    if text.startswith('\n'):
        text = text[1:]
    if text.endswith('\n'):
        text = text[:-1]
    return text


def strip_pre(text):
    """Remove all leading and trailing newlines from *text*."""
    return text.strip('\n')


def _todict(obj):
    """Return a shallow dict of every public attribute of *obj*."""
    return dict((k, getattr(obj, k)) for k in dir(obj) if not k.startswith('_'))


def should_remove_whitespace_inside(el):
    """Return True to remove whitespace immediately inside a block-level element."""
    if not el or not el.name:
        return False
    if re.match(r'h[1-9]$', el.name):
        return True
    return el.name in {'p', 'blockquote',
                       'article', 'div', 'section',
                       'dl', 'dt', 'dd',
                       'ol', 'ul', 'li',
                       'table', 'thead', 'tbody', 'tfoot', 'tr', 'td', 'th',
                       'caption', 'figcaption'}


def should_remove_whitespace_outside(el):
    """Return True to remove whitespace immediately outside a block-level element."""
    return should_remove_whitespace_inside(el) or (el is not None and getattr(el, 'name', None) == 'pre')


def _is_block_content_element(el):
    """
    In a block context, returns:

    - True for tags
    - True for non-empty text
    - False for whitespace-only text, comments and doctypes
    """
    if isinstance(el, Tag):
        return True
    elif isinstance(el, NavigableString):
        if isinstance(el, (Comment, Doctype)):
            return False
        return bool(el.strip())
    return False


def _prev_block_content_sibling(el):
    """Return the nearest previous sibling that is block content, or None."""
    if el is None:
        return None
    sibling = el.previous_sibling
    while sibling is not None and not _is_block_content_element(sibling):
        sibling = sibling.previous_sibling
    return sibling


def _next_block_content_sibling(el):
    """Return the nearest next sibling that is block content, or None."""
    if el is None:
        return None
    sibling = el.next_sibling
    while sibling is not None and not _is_block_content_element(sibling):
        sibling = sibling.next_sibling
    return sibling


def chomp(text):
    """
    If the text in an inline tag like b, a, or em contains a leading or
    trailing space, strip the string and return a space as suffix or prefix,
    if needed. This function is used to preserve spaces before and after
    stripped inline tags.
    """
    prefix = ' ' if text and text[0] == ' ' else ''
    suffix = ' ' if text and text[-1] == ' ' else ''
    text = text.strip()
    return prefix, suffix, text


def abstract_inline_conversion(markup_fn):
    """
    This abstracts all simple inline tags like b, em, del, ...

    Returns a function that wraps the chomped text in a pair of the string
    that is returned by markup_fn, with '/' inserted in the string used after
    the text if it looks like an HTML tag. markup_fn is necessary to allow for
    references to self.strong_em_symbol etc.
    """
    def implementation(self, el, text, parent_tags):
        markup_prefix = markup_fn(self)
        if markup_prefix.startswith('<') and markup_prefix.endswith('>'):
            markup_suffix = '</' + markup_prefix[1:]
        else:
            markup_suffix = markup_prefix
        if '_noformat' in parent_tags:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            return ''
        return '%s%s%s%s%s' % (prefix, markup_prefix, text, markup_suffix, suffix)
    return implementation


# Tags whose children are always rendered in an inline context.
_INLINE_CONTAINER_TAGS = {
    'a', 'abbr', 'b', 'bdi', 'bdo', 'button', 'cite', 'code', 'data', 'del',
    'dfn', 'em', 'font', 'i', 'ins', 'kbd', 'label', 'mark', 'q', 's', 'samp',
    'small', 'span', 'strike', 'strong', 'sub', 'sup', 'time', 'u', 'var',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'td', 'th',
}

# Tags whose textual content must not be escaped or whitespace-normalised.
_NOFORMAT_TAGS = {'pre', 'code', 'kbd', 'samp', 'script', 'style'}


class MarkdownConverter(object):
    """Convert HTML to Markdown.

    Options may be passed as keyword arguments; see ``DefaultOptions`` for
    the full list.  Subclasses may override ``convert_<tag>`` methods to
    customise the conversion of individual tags.
    """

    class DefaultOptions:
        autolinks = True
        bs4_options = 'html.parser'
        bullets = '*+-'
        code_language = ''
        code_language_callback = None
        convert = None
        default_title = False
        escape_asterisks = True
        escape_underscores = True
        escape_misc = False
        heading_style = UNDERLINED
        keep_inline_images_in = []
        newline_style = SPACES
        strip = None
        strip_document = STRIP
        strip_pre = STRIP
        strong_em_symbol = ASTERISK
        sub_symbol = ''
        sup_symbol = ''
        table_infer_header = False
        wrap = False
        wrap_width = 80

    class Options(DefaultOptions):
        pass

    def __init__(self, **options):
        # Create an options dictionary using the defaults as base.
        self.options = _todict(self.Options)
        self.options.update(options)

        # Normalise BeautifulSoup options: a plain string selects the parser.
        if isinstance(self.options['bs4_options'], str):
            self.options['bs4_options'] = {'features': self.options['bs4_options']}

        # Cache for conversion-function lookups (see get_conv_fn_cached).
        self.convert_fn_cache = {}

        if self.options['strip'] is not None and self.options['convert'] is not None:
            raise ValueError('You may specify either tags to strip or tags to'
                             ' convert, but not both.')

        # Normalise style options so that both 'ATX' and 'atx' work.
        heading_style = six.text_type(self.options['heading_style']).upper()
        if heading_style == SETEXT:
            heading_style = UNDERLINED
        if heading_style not in (ATX, ATX_CLOSED, UNDERLINED):
            raise ValueError('Invalid heading_style: %s' % self.options['heading_style'])
        self.options['heading_style'] = heading_style

        newline_style = six.text_type(self.options['newline_style']).upper()
        if newline_style not in (SPACES, BACKSLASH):
            raise ValueError('Invalid newline_style: %s' % self.options['newline_style'])
        self.options['newline_style'] = newline_style

        strong_em_symbol = self.options['strong_em_symbol']
        if strong_em_symbol == 'ASTERISK':
            strong_em_symbol = ASTERISK
        elif strong_em_symbol == 'UNDERSCORE':
            strong_em_symbol = UNDERSCORE
        if strong_em_symbol not in (ASTERISK, UNDERSCORE):
            raise ValueError('Invalid strong_em_symbol: %s' % self.options['strong_em_symbol'])
        self.options['strong_em_symbol'] = strong_em_symbol

        if self.options['strip_document'] not in (None, LSTRIP, RSTRIP, STRIP):
            raise ValueError('Invalid strip_document: %s' % self.options['strip_document'])
        if self.options['strip_pre'] not in (None, STRIP, STRIP_ONE):
            raise ValueError('Invalid strip_pre: %s' % self.options['strip_pre'])

    def convert(self, html):
        """Convert an HTML string to Markdown."""
        soup = BeautifulSoup(html, **self.options['bs4_options'])
        return self.convert_soup(soup)

    def convert_soup(self, soup):
        """Convert a BeautifulSoup object to Markdown."""
        return self.process_tag(soup, parent_tags=set())

    def process_element(self, node, parent_tags):
        """Route a node to process_text (strings) or process_tag (tags)."""
        if isinstance(node, NavigableString):
            return self.process_text(node, parent_tags=parent_tags)
        else:
            return self.process_tag(node, parent_tags=parent_tags)

    def process_tag(self, node, parent_tags):
        """Convert an HTML tag (and its children) to Markdown."""
        parent_tags = set(parent_tags)
        parent_tags.add(node.name)

        # Build the context inherited by the children of this tag.
        child_tags = set(parent_tags)
        if node.name in _INLINE_CONTAINER_TAGS:
            child_tags.add('_inline')
        if node.name in _NOFORMAT_TAGS:
            child_tags.add('_noformat')

        # Convert children first (depth-first), skipping comments, doctypes
        # and other non-content nodes.
        text = ''
        for child in list(node.children):
            if isinstance(child, (Comment, Doctype)):
                continue
            text += self.process_element(child, parent_tags=child_tags)

        # Collapse runs of three or more newlines outside preformatted text,
        # protecting fenced code blocks (which may contain blank lines).
        if 'pre' not in parent_tags:
            parts = re.split(r'(```.*?```)', text, flags=re.DOTALL)
            for i in range(0, len(parts), 2):
                parts[i] = multiple_newlines_re.sub('\n\n', parts[i])
            text = ''.join(parts)

        # Apply this tag's conversion function, if any.
        convert_fn = self.get_conv_fn_cached(node.name)
        if convert_fn is not None:
            text = convert_fn(node, text, parent_tags)

        return text

    def process_text(self, el, parent_tags):
        """Convert a text node to Markdown, normalising whitespace/escapes."""
        text = six.text_type(el) or ''

        # Normalise whitespace unless inside a preformatted element.
        if 'pre' not in parent_tags:
            if self.options['wrap']:
                text = all_whitespace_re.sub(' ', text)
                text = textwrap.fill(text,
                                     width=self.options['wrap_width'],
                                     break_long_words=False,
                                     break_on_hyphens=False)
            else:
                text = newline_whitespace_re.sub('\n', text)
                text = whitespace_re.sub(' ', text)

        # Escape special characters unless formatting is disabled.
        if '_noformat' not in parent_tags:
            text = self.escape(text, parent_tags)

        # Remove leading whitespace at the start or just after a block-level
        # element; remove trailing whitespace at the end or just before one.
        if (should_remove_whitespace_outside(el.previous_sibling)
                or (should_remove_whitespace_inside(el.parent)
                    and _prev_block_content_sibling(el) is None)):
            text = text.lstrip()
        if (should_remove_whitespace_outside(el.next_sibling)
                or (should_remove_whitespace_inside(el.parent)
                    and _next_block_content_sibling(el) is None)):
            text = text.rstrip()

        return text

    def get_conv_fn_cached(self, tag_name):
        """Cache lookup wrapper around get_conv_fn (O(1) for repeated tags)."""
        if tag_name not in self.convert_fn_cache:
            self.convert_fn_cache[tag_name] = self.get_conv_fn(tag_name)
        return self.convert_fn_cache[tag_name]

    def get_conv_fn(self, tag_name):
        """Resolve the convert_* handler for a tag, honouring strip/convert."""
        if tag_name == '[document]':
            return self.convert__document_

        if not self.should_convert_tag(tag_name):
            return None

        normalized = tag_name.replace('-', '_')
        convert_fn = getattr(self, 'convert_%s' % normalized, None)
        if convert_fn is not None:
            return convert_fn

        # Headings: fall back to a generated adapter around convert_hN.
        match = html_heading_re.match(tag_name)
        if match is not None:
            n = int(match.group(1))
            return lambda el, text, parent_tags: self.convert_hN(n, el, text, parent_tags)

        return None

    def should_convert_tag(self, tag):
        """Decide whether a tag should be converted per strip/convert options."""
        strip = self.options['strip']
        convert = self.options['convert']
        if strip is not None:
            return tag not in strip
        elif convert is not None:
            return tag in convert
        else:
            return True

    def escape(self, text, parent_tags=None):
        """Escape Markdown-sensitive characters according to the options."""
        if not text:
            return ''
        if parent_tags and '_noformat' in parent_tags:
            return text
        if self.options['escape_misc']:
            text = re.sub(r'([\\&<`[>~=+|])', r'\\\1', text)
            # A sequence of one or more consecutive '-', preceded and
            # followed by whitespace or start/end of fragment, might be
            # confused with an underline of a header, or with a list marker.
            text = re.sub(r'(\s|^)(-+)(\s|$)', r'\1\\\2\3', text)
            # A sequence of up to six consecutive '#', preceded and followed
            # by whitespace or start/end of fragment, might be confused with
            # an ATX heading.
            text = re.sub(r'(\s|^)(#{1,6})(\s|$)', r'\1\\\2\3', text)
            # '.' or ')' preceded by up to nine digits might be confused with
            # a list item.
            text = re.sub(r'(\s|^)(\d{1,9})([.)])(\s|$)', r'\1\2\\\3\4', text)
        if self.options['escape_asterisks']:
            text = text.replace('*', r'\*')
        if self.options['escape_underscores']:
            text = text.replace('_', r'\_')
        return text

    def indent(self, text, columns):
        """Indent every non-empty line of *text* by *columns* spaces."""
        return re.sub(r'(?m)^(?=[^\n])', ' ' * columns, text)

    def underline(self, text, pad_char):
        """Produce a SETEXT-style underline matching the heading text length."""
        text = (text or '').rstrip()
        return '\n\n%s\n%s\n\n' % (text, pad_char * len(text)) if text else ''

    def convert__document_(self, el, text, parent_tags):
        """Apply the strip_document policy to the root document wrapper."""
        if self.options['strip_document'] == LSTRIP:
            return text.lstrip('\n')
        elif self.options['strip_document'] == RSTRIP:
            return text.rstrip('\n')
        elif self.options['strip_document'] == STRIP:
            return text.strip('\n')
        elif self.options['strip_document'] is None:
            return text
        else:
            raise ValueError('Invalid strip_document: %s' % self.options['strip_document'])

    def convert_a(self, el, text, parent_tags):
        if '_noformat' in parent_tags:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            return ''
        href = el.get('href')
        title = el.get('title')
        # If the link text equals the href, use the autolink shortcut.
        if (self.options['autolinks']
                and text.replace(r'\_', '_') == href
                and not title
                and not self.options['default_title']):
            return '<%s>' % href
        if self.options['default_title'] and not title:
            title = href
        title_part = ' "%s"' % title.replace('"', r'\"') if title else ''
        return '%s[%s](%s%s)%s' % (prefix, text, href, title_part, suffix) if href else text

    def convert_blockquote(self, el, text, parent_tags):
        text = (text or '').strip(' \t\r\n')
        if '_inline' in parent_tags:
            return ' ' + text + ' '
        if not text:
            return '\n'
        return '\n' + line_beginning_re.sub('> ', text) + '\n\n'

    def convert_br(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return ' '
        if self.options['newline_style'] == BACKSLASH:
            return '\\\n'
        else:
            return '  \n'

    def convert_code(self, el, text, parent_tags):
        if 'pre' in parent_tags or '_noformat' in parent_tags:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            return ''
        # Choose the shortest backtick fence that does not clash with the
        # backtick runs contained in the code span.
        runs = set(len(m) for m in re.findall(r'`+', text))
        n = 1
        while n in runs:
            n += 1
        fence = '`' * n
        pad = ' ' if text.startswith('`') or text.endswith('`') else ''
        return '%s%s%s%s%s%s%s' % (prefix, fence, pad, text, pad, fence, suffix)

    def convert_div(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return ' ' + text.strip() + ' ' if text.strip() else ''
        text = text.strip()
        return '\n\n%s\n\n' % text if text else ''

    convert_article = convert_div
    convert_section = convert_div

    def convert_p(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return ' ' + text.strip() + ' ' if text.strip() else ''
        text = text.strip()
        return '\n\n%s\n\n' % text if text else ''

    def convert_hN(self, n, el, text, parent_tags):
        if '_inline' in parent_tags:
            return text
        # Clamp the heading level to the 1-6 range supported by Markdown.
        n = max(1, min(6, int(n)))
        style = self.options['heading_style']
        text = text.strip()
        if style == UNDERLINED and n <= 2:
            line = '=' if n == 1 else '-'
            return self.underline(text, line)
        text = all_whitespace_re.sub(' ', text)
        hashes = '#' * n
        if style == ATX_CLOSED:
            return '\n\n%s %s %s\n\n' % (hashes, text, hashes)
        return '\n\n%s %s\n\n' % (hashes, text)

    def convert_hr(self, el, text, parent_tags):
        return '\n\n---\n\n'

    def convert_img(self, el, text, parent_tags):
        alt = el.attrs.get('alt', None) or ''
        src = el.attrs.get('src', None) or ''
        title = el.attrs.get('title', None) or ''
        title_part = ' "%s"' % title.replace('"', r'\"') if title else ''
        if ('_inline' in parent_tags
                and el.parent.name not in self.options['keep_inline_images_in']):
            return alt
        return '![%s](%s%s)' % (alt, src, title_part)

    def convert_video(self, el, text, parent_tags):
        if ('_inline' in parent_tags
                and el.parent.name not in self.options['keep_inline_images_in']):
            return text
        src = el.attrs.get('src', None) or ''
        if not src:
            source = el.find('source', src=True)
            if source is not None:
                src = source.get('src') or ''
        poster = el.attrs.get('poster', None) or ''
        if src and poster:
            return '[![%s](%s)](%s)' % (text, poster, src)
        elif src:
            return '[%s](%s)' % (text, src)
        elif poster:
            return '![%s](%s)' % (text, poster)
        else:
            return text

    def convert_list(self, el, text, parent_tags):
        # Converting a list to inline is undefined; ignore inline contexts.
        if 'li' in parent_tags:
            # Nested list: remove the trailing newline and keep it compact.
            return '\n' + text.rstrip()
        before_paragraph = False
        next_sibling = _next_block_content_sibling(el)
        if next_sibling is not None and getattr(next_sibling, 'name', None) not in {'ul', 'ol'}:
            before_paragraph = True
        return '\n\n' + text + ('\n' if before_paragraph else '')

    convert_ul = convert_list
    convert_ol = convert_list

    def convert_li(self, el, text, parent_tags):
        parent = el.parent
        if parent is not None and parent.name == 'ol':
            if parent.get('start') and str(parent.get('start')).isnumeric():
                start = int(parent.get('start'))
            else:
                start = 1
            items = [child for child in parent.children
                     if isinstance(child, Tag) and child.name == 'li']
            bullet = '%s.' % (start + items.index(el))
        else:
            depth = -1
            node = el
            while node is not None:
                if node.name == 'ul':
                    depth += 1
                node = node.parent
            bullets = self.options['bullets']
            bullet = bullets[depth % len(bullets)]
        bullet = bullet + ' '
        text = (text or '').strip()
        text = self.indent(text, len(bullet))
        if text:
            text = bullet + text[len(bullet):]
        return '%s\n' % text

    def convert_dt(self, el, text, parent_tags):
        # Remove newlines and normalise whitespace inside the term.
        text = (text or '').strip()
        text = all_whitespace_re.sub(' ', text)
        if '_inline' in parent_tags:
            return ' ' + text + ' ' if text else ''
        if not text:
            return '\n'
        return '\n\n%s\n' % text

    def convert_dd(self, el, text, parent_tags):
        text = (text or '').strip()
        if '_inline' in parent_tags:
            return ' ' + text + ' ' if text else ''
        if not text:
            return '\n'
        text = self.indent(text, 4)
        return ':   %s\n' % text[4:]

    def convert_pre(self, el, text, parent_tags):
        if not text:
            return ''
        code_language = self.options['code_language']
        if self.options['code_language_callback']:
            code_language = self.options['code_language_callback'](el) or code_language
        if self.options['strip_pre'] == STRIP:
            text = strip_pre(text)
        elif self.options['strip_pre'] == STRIP_ONE:
            text = strip1_pre(text)
        return '\n\n```%s\n%s\n```\n\n' % (code_language, text)

    def convert_q(self, el, text, parent_tags):
        return '"%s"' % text

    def convert_script(self, el, text, parent_tags):
        return ''

    def convert_style(self, el, text, parent_tags):
        return ''

    def convert_caption(self, el, text, parent_tags):
        return text.strip() + '\n\n'

    def convert_figcaption(self, el, text, parent_tags):
        return '\n\n' + text.strip() + '\n\n'

    def convert_table(self, el, text, parent_tags):
        return '\n\n' + text.strip() + '\n\n'

    def convert_td(self, el, text, parent_tags):
        colspan = 1
        if 'colspan' in el.attrs and str(el['colspan']).isdigit():
            colspan = int(el['colspan'])
        return ' ' + text.strip().replace('\n', ' ') + ' |' * colspan

    def convert_th(self, el, text, parent_tags):
        colspan = 1
        if 'colspan' in el.attrs and str(el['colspan']).isdigit():
            colspan = int(el['colspan'])
        return ' ' + text.strip().replace('\n', ' ') + ' |' * colspan

    def convert_tr(self, el, text, parent_tags):
        cells = el.find_all(['td', 'th'])
        is_first_row = el.find_previous_sibling('tr') is None
        if is_first_row and el.parent is not None and el.parent.name in ('tbody', 'tfoot'):
            is_first_row = el.parent.find_previous_sibling(['thead', 'tbody']) is None
        is_headrow = (
            (bool(cells) and all(cell.name == 'th' for cell in cells))
            or (el.parent is not None and el.parent.name == 'thead')
            or (is_first_row and self.options['table_infer_header'])
        )
        overline = ''
        underline = ''
        if is_first_row:
            if is_headrow:
                # First row and is a header row: add the separator underline.
                full_colspan = 0
                for cell in cells:
                    if 'colspan' in cell.attrs and str(cell['colspan']).isdigit():
                        full_colspan += int(cell['colspan'])
                    else:
                        full_colspan += 1
                underline += '| ' + ' | '.join(['---'] * full_colspan) + ' |\n'
            else:
                # First row but not a header row: add an empty header.
                overline += '| ' + ' | '.join([''] * len(cells)) + ' |\n'
                overline += '| ' + ' | '.join(['---'] * len(cells)) + ' |\n'
        return overline + '|' + text + '\n' + underline

    convert_b = abstract_inline_conversion(lambda self: 2 * self.options['strong_em_symbol'])
    convert_strong = convert_b
    convert_em = abstract_inline_conversion(lambda self: self.options['strong_em_symbol'])
    convert_i = convert_em
    convert_del = abstract_inline_conversion(lambda self: '~~')
    convert_s = convert_del
    convert_sub = abstract_inline_conversion(lambda self: self.options['sub_symbol'])
    convert_sup = abstract_inline_conversion(lambda self: self.options['sup_symbol'])
    convert_kbd = convert_code
    convert_samp = convert_code


def markdownify(html, **options):
    """Convert an HTML string to Markdown.

    See :class:`MarkdownConverter` for the available options.
    """
    return MarkdownConverter(**options).convert(html)