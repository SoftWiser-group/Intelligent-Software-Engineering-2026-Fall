"""Python-Markdownify: convert HTML to Markdown.

Unified API entry point.  Exposes the :func:`markdownify` convenience
function, the :class:`MarkdownConverter` class, and the style constants
used to configure conversion behaviour.
"""

import re
import textwrap

import six
from bs4 import BeautifulSoup, Comment, Doctype, NavigableString, Tag

__version__ = '1.0.0'

# Heading style constants
ATX = 'ATX'
ATX_CLOSED = 'ATX_CLOSED'
UNDERLINED = 'UNDERLINED'
SETEXT = UNDERLINED  # compatibility alias for earlier APIs

# Newline style constants
SPACES = 'SPACES'
BACKSLASH = 'BACKSLASH'

# Emphasis symbol constants
ASTERISK = '*'
UNDERSCORE = '_'

# Whitespace handling constants
LSTRIP = 'LSTRIP'
RSTRIP = 'RSTRIP'
STRIP = 'STRIP'
STRIP_ONE = 'STRIP_ONE'

__all__ = [
    'markdownify', 'MarkdownConverter',
    'ATX', 'ATX_CLOSED', 'UNDERLINED', 'SETEXT',
    'SPACES', 'BACKSLASH', 'ASTERISK', 'UNDERSCORE',
    'LSTRIP', 'RSTRIP', 'STRIP', 'STRIP_ONE',
    'abstract_inline_conversion', 'chomp', 'strip_pre', 'strip1_pre',
    'should_remove_whitespace_inside', 'should_remove_whitespace_outside',
    '__version__',
]


def strip_pre(text):
    """Remove all leading and trailing blank lines from a <pre> payload."""
    text = re.sub(r'\A(?:[ \t]*\n)+', '', text)
    return text.rstrip()


def strip1_pre(text):
    """Remove a single leading and trailing newline, keeping interior spacing."""
    if text.startswith('\n'):
        text = text[1:]
    if text.endswith('\n'):
        text = text[:-1]
    return text


def chomp(text):
    """Split off surrounding spaces so inline converters keep them intact.

    Returns ``(prefix, suffix, stripped_text)``.
    """
    prefix = ' ' if text and text[0] == ' ' else ''
    suffix = ' ' if text and text[-1] == ' ' else ''
    text = text.strip()
    return (prefix, suffix, text)


def abstract_inline_conversion(markup_fn):
    """Build an inline conversion handler wrapping text in markup.

    ``markup_fn(self)`` returns the markup prefix; the suffix mirrors it
    (a tag-shaped prefix such as ``<strong>`` produces ``</strong>``).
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


def _todict(obj):
    """Shallow dict of every public attribute on ``obj``."""
    return dict((k, getattr(obj, k)) for k in dir(obj) if not k.startswith('_'))


def should_remove_whitespace_inside(el):
    """Whether whitespace-only nodes at the edges of ``el`` should be dropped."""
    if not el or not getattr(el, 'name', None):
        return False
    if re.match(r'h[1-6]$', el.name):
        return True
    return el.name in {
        'p', 'blockquote',
        'article', 'div', 'section',
        'ol', 'ul', 'li',
        'dl', 'dt', 'dd',
        'table', 'thead', 'tbody', 'tfoot', 'tr', 'td', 'th',
        'caption', 'figcaption',
    }


def should_remove_whitespace_outside(el):
    """Whether whitespace neighbouring ``el`` should be dropped."""
    return should_remove_whitespace_inside(el) or bool(el and getattr(el, 'name', None) == 'pre')


def _is_block_content_element(el):
    """True for tags and non-empty, non-comment text nodes."""
    if isinstance(el, Tag):
        return True
    elif isinstance(el, NavigableString):
        return not isinstance(el, (Comment, Doctype)) and el.strip() != ''
    return False


def _prev_block_content_sibling(el):
    while el is not None:
        el = el.previous_sibling
        if _is_block_content_element(el):
            return el
    return None


def _next_block_content_sibling(el):
    while el is not None:
        el = el.next_sibling
        if _is_block_content_element(el):
            return el
    return None


class MarkdownConverter(object):
    """Convert HTML to Markdown, with configurable per-tag handlers."""

    class DefaultOptions:
        autolinks = True
        bullets = '*+-'
        code_language = ''
        code_language_callback = None
        convert = None
        default_title = False
        escape_asterisks = True
        escape_misc = False
        escape_underscores = True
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
        bs4_options = 'html.parser'

    class Options(DefaultOptions):
        pass

    def __init__(self, **options):
        self.options = _todict(self.Options)
        self.options.update(options)
        self.convert_fn_cache = {}

        if self.options['strip'] is not None and self.options['convert'] is not None:
            raise ValueError('You may specify either tags to strip or tags to convert, but not both.')

        # Normalise BeautifulSoup options: a plain string selects the parser.
        bs4_options = self.options['bs4_options']
        if isinstance(bs4_options, str):
            self.options['bs4_options'] = {'features': bs4_options}

        # Accept case-insensitive style names.
        for key in ('heading_style', 'newline_style', 'strip_document', 'strip_pre'):
            value = self.options.get(key)
            if isinstance(value, str):
                self.options[key] = value.upper()

    def convert(self, html):
        """Convert an HTML string to Markdown."""
        soup = BeautifulSoup(html, **self.options['bs4_options'])
        return self.convert_soup(soup)

    def convert_soup(self, soup):
        """Convert a BeautifulSoup object to Markdown."""
        return self.process_tag(soup, parent_tags=set())

    def process_element(self, node, parent_tags=None):
        """Route text nodes to process_text and tags to process_tag."""
        if parent_tags is None:
            parent_tags = set()
        if isinstance(node, NavigableString):
            return self.process_text(node, parent_tags=parent_tags)
        return self.process_tag(node, parent_tags=parent_tags)

    def process_tag(self, node, parent_tags=None):
        """Render a tag by converting its children and applying its handler."""
        if parent_tags is None:
            parent_tags = set()
        parent_tags = set(parent_tags)
        if not parent_tags:
            parent_tags.add('_parent')

        parent_tags_for_children = parent_tags | {node.name}

        # Contexts where text must not be escaped or reformatted.
        if node.name in {'pre', 'code', 'kbd', 'samp'}:
            parent_tags_for_children.add('_noformat')

        # Contexts that cannot contain block-level elements.
        if node.name in {'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p',
                         'td', 'th', 'dt', 'caption', 'figcaption'}:
            parent_tags_for_children.add('_inline')

        if node.name == '[document]':
            convert_fn = self.convert__document_
        else:
            convert_fn = self.get_conv_fn_cached(node.name)

        # Build the child list, skipping comments, doctypes, and ignorable
        # whitespace-only text nodes at block boundaries.
        children_to_convert = []
        for child in node.children:
            if isinstance(child, (Comment, Doctype)):
                continue
            if (isinstance(child, NavigableString)
                    and not child.strip()
                    and (should_remove_whitespace_inside(node)
                         or should_remove_whitespace_outside(child.previous_sibling)
                         or should_remove_whitespace_outside(child.next_sibling))):
                continue
            children_to_convert.append(child)

        text = ''.join(self.process_element(child, parent_tags=parent_tags_for_children)
                       for child in children_to_convert)

        if convert_fn is None:
            return text
        return convert_fn(node, text, parent_tags=parent_tags)

    def convert__document_(self, el, text, parent_tags):
        """Apply wrap and strip_document policies to the root wrapper."""
        # Collapse blank-line runs produced by adjacent block wrappers.
        text = re.sub(r'\n{3,}', '\n\n', text)
        if self.options['wrap']:
            text = self._wrap_text(text)
        strip_document = self.options['strip_document']
        if strip_document == LSTRIP:
            return text.lstrip('\n')
        elif strip_document == RSTRIP:
            return text.rstrip('\n')
        elif strip_document == STRIP:
            return text.strip('\n')
        elif strip_document is None:
            return text
        raise ValueError('Invalid strip_document value: %s' % strip_document)

    def _wrap_text(self, text):
        width = self.options['wrap_width']
        out = []
        in_code = False
        for line in text.split('\n'):
            if line.lstrip().startswith('```'):
                in_code = not in_code
                out.append(line)
                continue
            if in_code or not line.strip():
                out.append(line)
                continue
            match = re.match(r'([ \t]*)((?:[*+-]|\d+\.)[ \t]+)?', line)
            indent = match.group(1) + ' ' * len(match.group(2) or '')
            out.append(textwrap.fill(line, width=width,
                                     subsequent_indent=indent,
                                     break_long_words=False,
                                     break_on_hyphens=False))
        return '\n'.join(out)

    def process_text(self, el, parent_tags=None):
        """Normalise, escape, and boundary-trim a text node."""
        if parent_tags is None:
            parent_tags = set()
        parent_tags = set(parent_tags)
        if not parent_tags:
            parent_tags.add('_parent')

        text = six.text_type(el) or ''

        if '_noformat' not in parent_tags:
            text = self.escape(text, parent_tags)

            # Normalise whitespace.
            text = re.sub(r'[\r\n]+', '\n', text)
            text = re.sub(r'[\t ]+', ' ', text)
            if self.options['wrap']:
                text = text.replace('\n', ' ')
            else:
                text = re.sub(r'[\t ]*\n[\t ]*', '\n', text)

        # Trim whitespace at block boundaries.
        if (should_remove_whitespace_outside(el.previous_sibling)
                or (should_remove_whitespace_inside(el.parent)
                    and el.previous_sibling is None)):
            text = text.lstrip()
        if (should_remove_whitespace_outside(el.next_sibling)
                or (should_remove_whitespace_inside(el.parent)
                    and el.next_sibling is None)):
            text = text.rstrip()

        return text

    def get_conv_fn_cached(self, tag_name):
        """O(1) cached lookup of the conversion handler for a tag."""
        if tag_name not in self.convert_fn_cache:
            self.convert_fn_cache[tag_name] = self.get_conv_fn(tag_name)
        return self.convert_fn_cache[tag_name]

    def get_conv_fn(self, tag_name):
        """Resolve convert_<tag>, honouring strip/convert and hN fallback."""
        if not self.should_convert_tag(tag_name):
            return None

        convert_fn = getattr(self, 'convert_%s' % tag_name.replace('-', '_'), None)
        if convert_fn is not None:
            return convert_fn

        # Generated adapters for heading tags: <hN> -> convert_hN(n, ...)
        match = re.match(r'h(\d+)$', tag_name)
        if match:
            n = int(match.group(1))
            return lambda el, text, parent_tags: self.convert_hN(n, el, text, parent_tags)

        return None

    def should_convert_tag(self, tag):
        """Whether the configured include/exclude lists allow this tag."""
        strip = self.options['strip']
        convert = self.options['convert']
        if strip is not None:
            return tag not in strip
        elif convert is not None:
            return tag in convert
        return True

    def escape(self, text, parent_tags):
        """Escape Markdown-sensitive characters according to option flags."""
        if not text:
            return ''
        if '_noformat' in parent_tags:
            return text
        if self.options['escape_misc']:
            text = re.sub(r'([\\&<`[>~=+|])', r'\\\1', text)
            # A run of '-' surrounded by whitespace may be confused with a
            # SETEXT underline or a list marker.
            text = re.sub(r'(\s|^)(-+)([\s]|$)', r'\1\\\2\3', text)
            # A run of '#' at a word boundary may be confused with an ATX
            # heading.
            text = re.sub(r'(\s|^)(#{1,6})([\s]|$)', r'\1\\\2\3', text)
            # '.' or ')' preceded by digits may be confused with a list item.
            text = re.sub(r'(\s|^)(\d{1,9})([.)])([\s]|$)', r'\1\2\\\3\4', text)
        if self.options['escape_asterisks']:
            text = text.replace('*', r'\*')
        if self.options['escape_underscores']:
            text = text.replace('_', r'\_')
        return text

    def underline(self, text, pad_char):
        """Produce a SETEXT underline for the heading text."""
        text = (text or '').rstrip()
        return '\n\n%s\n%s\n\n' % (text, pad_char * min(len(text), 5)) if text else ''

    def indent(self, text, columns):
        """Indent continuation lines (non-empty lines after the first)."""
        lines = text.split('\n')
        return '\n'.join(
            lines[:1]
            + [(' ' * columns + line) if line.strip() else line for line in lines[1:]]
        )

    def convert_a(self, el, text, parent_tags):
        if '_noformat' in parent_tags:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            return ''
        href = el.get('href')
        title = el.get('title')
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
        text = (text or '').strip(' \n')
        if '_inline' in parent_tags:
            return ' ' + text + ' '
        if not text:
            return '\n'

        def _indent_for_blockquote(match):
            line_content = match.group(1)
            return '> ' + line_content if line_content else '>'

        text = re.sub(r'^([^\n]*)', _indent_for_blockquote, text, flags=re.M)
        return '\n' + text + '\n\n'

    def convert_br(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return ' '
        if self.options['newline_style'] == BACKSLASH:
            return '\\\n'
        return '  \n'

    def convert_code(self, el, text, parent_tags):
        if 'pre' in parent_tags or '_noformat' in parent_tags:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            return ''
        # Choose a backtick fence longer than any backtick run in the payload.
        max_run = max((len(run) for run in re.findall(r'`+', text)), default=0)
        fence = '`' * (max_run + 1)
        pad = ' ' if text.startswith('`') or text.endswith('`') else ''
        return '%s%s%s%s%s%s%s' % (prefix, fence, pad, text, pad, fence, suffix)

    def convert_del(self, el, text, parent_tags):
        return abstract_inline_conversion(lambda self: '~~')(self, el, text, parent_tags)

    def convert_div(self, el, text, parent_tags):
        text = (text or '').strip()
        if '_inline' in parent_tags:
            return ' ' + text + ' '
        return '\n\n%s\n\n' % text if text else ''

    def convert_hN(self, n, el, text, parent_tags):
        # Clamp heading depth to the 1-6 Markdown range.
        n = max(1, min(6, n))
        if '_inline' in parent_tags:
            return text
        if self.options['heading_style'] == UNDERLINED and n <= 2:
            line = '=' if n == 1 else '-'
            return self.underline(text, line)
        text = re.sub(r'\n+', ' ', text).strip()
        hashes = '#' * n
        if self.options['heading_style'] == ATX_CLOSED:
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
                src = source.get('src', '')
        poster = el.attrs.get('poster', None) or ''
        if src and poster:
            return '[![%s](%s)](%s)' % (text, poster, src)
        elif src:
            return '[%s](%s)' % (text, src)
        elif poster:
            return '![%s](%s)' % (text, poster)
        return text

    def convert_list(self, el, text, parent_tags):
        # Ignore inline conversion requests for lists.
        nested = False
        before_paragraph = False
        next_sibling = _next_block_content_sibling(el)
        if next_sibling is not None and next_sibling.name not in ['ul', 'ol']:
            before_paragraph = True
        parent = el.parent
        while parent is not None:
            if parent.name == 'li':
                nested = True
                break
            parent = parent.parent
        if nested:
            # Keep nested lists compact.
            return '\n' + text.rstrip()
        return '\n\n' + text.rstrip('\n') + ('\n\n' if before_paragraph else '\n')

    def convert_li(self, el, text, parent_tags):
        parent = el.parent
        if parent is not None and parent.name == 'ol':
            start_attr = parent.get('start')
            if start_attr is not None and str(start_attr).isnumeric():
                start = int(start_attr)
            else:
                start = 1
            index = len([s for s in el.previous_siblings
                         if isinstance(s, Tag) and s.name == 'li'])
            bullet = '%s.' % (start + index)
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
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = self.indent(text, len(bullet))
        return '%s%s\n' % (bullet, text)

    def convert_dl(self, el, text, parent_tags):
        text = (text or '').strip()
        return '\n\n%s\n\n' % text if text else ''

    def convert_dd(self, el, text, parent_tags):
        text = (text or '').strip()
        if '_inline' in parent_tags:
            return ' ' + text + ' '
        if not text:
            return '\n'

        def _indent_for_dd(match):
            line_content = match.group(1)
            return '    ' + line_content if line_content else ''

        text = re.sub(r'([^\n]*)(?:\n|$)', _indent_for_dd, text)
        # Insert the definition marker into the first-line indent.
        text = ':' + text[1:]
        return '%s\n' % text

    def convert_dt(self, el, text, parent_tags):
        text = (text or '').strip()
        if '_inline' in parent_tags:
            return ' ' + text + ' '
        if not text:
            return '\n'
        text = re.sub(r'\s*\n\s*', ' ', text)
        return '\n%s\n' % text

    def convert_p(self, el, text, parent_tags):
        text = (text or '').strip()
        if '_inline' in parent_tags:
            return ' ' + text + ' '
        return '\n\n%s\n\n' % text if text else ''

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
        return '"' + text + '"'

    def convert_script(self, el, text, parent_tags):
        return ''

    def convert_style(self, el, text, parent_tags):
        return ''

    def convert_sub(self, el, text, parent_tags):
        return abstract_inline_conversion(lambda self: self.options['sub_symbol'])(self, el, text, parent_tags)

    def convert_sup(self, el, text, parent_tags):
        return abstract_inline_conversion(lambda self: self.options['sup_symbol'])(self, el, text, parent_tags)

    def convert_table(self, el, text, parent_tags):
        return '\n\n' + (text or '').strip() + '\n\n'

    def convert_caption(self, el, text, parent_tags):
        return (text or '').strip() + '\n\n'

    def convert_figcaption(self, el, text, parent_tags):
        return '\n\n' + (text or '').strip() + '\n\n'

    def convert_td(self, el, text, parent_tags):
        colspan = 1
        if 'colspan' in el.attrs and str(el['colspan']).isdigit():
            colspan = int(el['colspan'])
        return ' ' + (text or '').strip().replace('\n', ' ') + ' |' * colspan

    def convert_th(self, el, text, parent_tags):
        return self.convert_td(el, text, parent_tags)

    def convert_tr(self, el, text, parent_tags):
        cells = el.find_all(['td', 'th'])
        is_first_row = _prev_block_content_sibling(el) is None
        is_headrow = (
            all(cell.name == 'th' for cell in cells)
            or (el.parent.name == 'thead' and is_first_row)
            or (is_first_row and self.options['table_infer_header'])
        )
        overline = ''
        underline = ''
        full_colspan = 0
        for cell in cells:
            if 'colspan' in cell.attrs and str(cell['colspan']).isdigit():
                full_colspan += int(cell['colspan'])
            else:
                full_colspan += 1
        if is_headrow and is_first_row:
            # First row is a header row: add the separator underline.
            underline += '| ' + ' | '.join(['---'] * full_colspan) + ' |\n'
        elif is_first_row and not el.find_previous_sibling('tr'):
            # First row is not a header row: synthesise an empty header.
            overline += '| ' + ' | '.join([''] * full_colspan) + ' |\n'
            overline += '| ' + ' | '.join(['---'] * full_colspan) + ' |\n'
        return overline + '|' + text + '\n' + underline

    # Inline conversions built from the shared closure.
    convert_b = abstract_inline_conversion(lambda self: 2 * self.options['strong_em_symbol'])
    convert_strong = convert_b
    convert_em = abstract_inline_conversion(lambda self: self.options['strong_em_symbol'])
    convert_i = convert_em
    convert_s = convert_del
    convert_kbd = convert_code
    convert_samp = convert_code

    # Block containers and list aliases.
    convert_article = convert_div
    convert_section = convert_div
    convert_ul = convert_list
    convert_ol = convert_list


def markdownify(html, **options):
    """Convert an HTML string to Markdown.

    See :class:`MarkdownConverter` for the available options.
    """
    return MarkdownConverter(**options).convert(html)
