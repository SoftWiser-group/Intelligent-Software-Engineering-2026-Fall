"""
Convert HTML to Markdown.

Public API:
    from markdownify import markdownify, MarkdownConverter
"""

import re
from textwrap import wrap as textwrap_wrap

from bs4 import BeautifulSoup, Comment, Doctype, NavigableString, Tag


__version__ = '0.14.1'


# Heading styles
ATX = 'atx'
ATX_CLOSED = 'atx_closed'
UNDERLINED = 'underlined'
SETEXT = UNDERLINED

# Newline styles
SPACES = 'spaces'
BACKSLASH = 'backslash'

# Emphasis symbols
ASTERISK = '*'
UNDERSCORE = '_'

# Whitespace handling
LSTRIP = 'lstrip'
RSTRIP = 'rstrip'
STRIP = 'strip'
STRIP_ONE = 'strip_one'


# Tags whose interior whitespace-only children can be dropped.
_BLOCK_TAGS = {
    'address', 'article', 'aside', 'blockquote', 'dd', 'div', 'dl', 'dt',
    'figcaption', 'figure', 'footer', 'form', 'h1', 'h2', 'h3', 'h4', 'h5',
    'h6', 'header', 'hr', 'li', 'main', 'nav', 'ol', 'p', 'section', 'table',
    'tbody', 'td', 'tfoot', 'th', 'thead', 'tr', 'ul',
}

# Tags that introduce a block boundary (whitespace outside them is trimmed).
_BLOCK_OUTSIDE_TAGS = _BLOCK_TAGS | {'pre'}

# Tags rendered as inline content (no surrounding blank lines).
_INLINE_TAGS = {
    'a', 'abbr', 'acronym', 'b', 'bdo', 'big', 'br', 'button', 'cite', 'code',
    'del', 'dfn', 'em', 'i', 'img', 'input', 'ins', 'kbd', 'label', 'map',
    'mark', 'nobr', 'object', 'output', 'q', 's', 'samp', 'select', 'small',
    'span', 'strong', 'sub', 'sup', 'textarea', 'time', 'tt', 'u', 'var',
    'video', 'wbr',
}

# Tags that always produce a blank-line-separated block.
_BLOCK_CONVERT_TAGS = {
    'article', 'aside', 'blockquote', 'div', 'figure', 'footer', 'header',
    'main', 'nav', 'p', 'section', 'address', 'form',
}

_RE_WHITESPACE = re.compile(r'[ \t]+')
_RE_NEWLINE_RUN = re.compile(r'\n+')
_RE_ALL_WS = re.compile(r'\s+')


def _is_ws_only(text):
    return text is None or _RE_ALL_WS.fullmatch(str(text)) is not None


def chomp(text):
    """
    Separate one leading and one trailing space from an inline payload.

    Returns ``(prefix, suffix, stripped_text)`` so converters can keep a
    neighbouring space outside Markdown markup (``** bold **`` is invalid;
    `` **bold** `` is not).
    """
    text = '' if text is None else str(text)
    prefix = ' ' if text.startswith(' ') else ''
    suffix = ' ' if text.endswith(' ') else ''
    text = text.strip()
    return prefix, suffix, text


def abstract_inline_conversion(markup_fn):
    """
    Build an inline tag handler that wraps text with markup from ``markup_fn``.

    If ``markup_fn`` returns an opening HTML tag (``<strong>``), the matching
    closing tag is used as the suffix. Otherwise the same string is used on
    both sides (``**``, ``*``, ``~~``).
    """

    def implementation(self, el, text, parent_tags):
        if '_noformat' in parent_tags:
            return text
        markup_prefix = markup_fn(self)
        if (
            markup_prefix.startswith('<')
            and markup_prefix.endswith('>')
            and not markup_prefix.startswith('</')
        ):
            inner = markup_prefix[1:-1].split()[0]
            markup_suffix = '</%s>' % inner
        else:
            markup_suffix = markup_prefix
        if not markup_prefix:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            # Whitespace-only payloads carry no markup; surrounding text nodes
            # already preserve the spaces that sit outside the tag.
            return ''
        return prefix + markup_prefix + text + markup_suffix + suffix

    return implementation


def strip_pre(text):
    """Remove all leading and trailing newlines from a ``<pre>`` payload."""
    if text is None:
        return ''
    return str(text).strip('\n')


def strip1_pre(text):
    """Remove a single leading and trailing newline from a ``<pre>`` payload."""
    if text is None:
        return ''
    text = str(text)
    if text.startswith('\n'):
        text = text[1:]
    if text.endswith('\n'):
        text = text[:-1]
    return text


def should_remove_whitespace_inside(el):
    """Return True when leading/trailing whitespace inside ``el`` can be dropped."""
    if el is None or not isinstance(el, Tag):
        return False
    return (el.name or '').lower() in _BLOCK_TAGS


def should_remove_whitespace_outside(el):
    """Return True when whitespace neighbouring ``el`` should be trimmed."""
    if el is None or not isinstance(el, Tag):
        return False
    return (el.name or '').lower() in _BLOCK_OUTSIDE_TAGS


def _is_block_content_element(el):
    """True for tags and non-empty text; False for comments, doctypes, and blank text."""
    if el is None:
        return False
    if isinstance(el, (Comment, Doctype)):
        return False
    if isinstance(el, Tag):
        return True
    if isinstance(el, NavigableString):
        return not _is_ws_only(str(el))
    return False


def _prev_block_content_sibling(el):
    """Walk ``previous_sibling`` until a meaningful sibling is found."""
    if el is None:
        return None
    sibling = getattr(el, 'previous_sibling', None)
    while sibling is not None and not _is_block_content_element(sibling):
        sibling = getattr(sibling, 'previous_sibling', None)
    return sibling


def _next_block_content_sibling(el):
    """Walk ``next_sibling`` until a meaningful sibling is found."""
    if el is None:
        return None
    sibling = getattr(el, 'next_sibling', None)
    while sibling is not None and not _is_block_content_element(sibling):
        sibling = getattr(sibling, 'next_sibling', None)
    return sibling


def _todict(obj):
    """Shallow dict of public attributes on ``obj`` (names not starting with ``_``)."""
    result = {}
    for name in dir(obj):
        if name.startswith('_'):
            continue
        result[name] = getattr(obj, name)
    return result


def _normalize_style(value, mapping):
    if value is None:
        return None
    key = str(value).lower()
    if key in mapping:
        return mapping[key]
    # Accept the canonical constant values themselves.
    if value in mapping.values():
        return value
    return key


_HEADING_STYLES = {
    'atx': ATX,
    'atx_closed': ATX_CLOSED,
    'underlined': UNDERLINED,
    'setext': UNDERLINED,
}

_NEWLINE_STYLES = {
    'spaces': SPACES,
    'backslash': BACKSLASH,
}

_EMPHASIS_SYMBOLS = {
    '*': ASTERISK,
    '_': UNDERSCORE,
    'asterisk': ASTERISK,
    'underscore': UNDERSCORE,
}


class MarkdownConverter:
    """Configurable HTML-to-Markdown converter."""

    class DefaultOptions:
        autolinks = True
        bs4_options = 'html.parser'
        bullets = '*+-'
        code_language = ''
        code_language_callback = None
        convert = None
        default_title = False
        escape_asterisks = True
        escape_misc = False
        escape_underscores = True
        heading_style = UNDERLINED
        keep_inline_images_in = ()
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

    def __init__(self, **options):
        # Start from a snapshot of the class defaults so subclasses can override
        # DefaultOptions without mutating the base class.
        self.options = _todict(self.DefaultOptions)
        self.options.update(options)

        if self.options.get('strip') is not None and self.options.get('convert') is not None:
            raise ValueError('You may specify either tags to strip or tags to convert, but not both.')

        heading = _normalize_style(self.options.get('heading_style'), _HEADING_STYLES)
        if heading not in (ATX, ATX_CLOSED, UNDERLINED):
            raise ValueError('Invalid heading_style: %r' % (self.options.get('heading_style'),))
        self.options['heading_style'] = heading

        newline = _normalize_style(self.options.get('newline_style'), _NEWLINE_STYLES)
        if newline not in (SPACES, BACKSLASH):
            raise ValueError('Invalid newline_style: %r' % (self.options.get('newline_style'),))
        self.options['newline_style'] = newline

        symbol = self.options.get('strong_em_symbol')
        if symbol in _EMPHASIS_SYMBOLS:
            self.options['strong_em_symbol'] = _EMPHASIS_SYMBOLS[symbol]
        elif symbol not in (ASTERISK, UNDERSCORE):
            # Allow a raw symbol string; reject anything else.
            if not isinstance(symbol, str) or len(symbol) != 1:
                raise ValueError('Invalid strong_em_symbol: %r' % (symbol,))

        bullets = self.options.get('bullets')
        if isinstance(bullets, (list, tuple)):
            self.options['bullets'] = ''.join(bullets)
        elif bullets is None:
            self.options['bullets'] = '*+-'

        keep = self.options.get('keep_inline_images_in') or []
        self.options['keep_inline_images_in'] = [t.lower() for t in keep]

        self.convert_fn_cache = {}

    # ------------------------------------------------------------------
    # Entry points
    # ------------------------------------------------------------------

    def convert(self, html):
        """Convert an HTML string to Markdown."""
        soup = BeautifulSoup(html, **self._bs4_kwargs())
        return self.convert_soup(soup)

    def convert_soup(self, soup):
        """Convert a BeautifulSoup tree (or Tag) to Markdown."""
        return self.process_tag(soup, set())

    def _bs4_kwargs(self):
        opts = self.options.get('bs4_options', 'html.parser')
        if isinstance(opts, dict):
            return dict(opts)
        return {'features': opts}

    # ------------------------------------------------------------------
    # Traversal
    # ------------------------------------------------------------------

    def process_element(self, node, parent_tags):
        """Route text nodes to ``process_text`` and tags to ``process_tag``."""
        if isinstance(node, NavigableString):
            return self.process_text(node, parent_tags)
        return self.process_tag(node, parent_tags)

    def process_tag(self, node, parent_tags=None):
        """Convert a tag (or the document) by converting children then the tag."""
        if parent_tags is None:
            parent_tags = set()

        # Text-like nodes can arrive here from convert_soup() on a string.
        if isinstance(node, NavigableString):
            return self.process_text(node, parent_tags)

        if not isinstance(node, Tag) and not hasattr(node, 'children'):
            return ''

        tag_name = getattr(node, 'name', None)
        # BeautifulSoup's document node is named '[document]'.
        is_document = tag_name in (None, '[document]')

        # Update the context set passed to children.
        child_parents = set(parent_tags)
        if tag_name and not is_document:
            child_parents.add(tag_name.lower())
            if tag_name.lower() in ('pre', 'code', 'kbd', 'samp'):
                child_parents.add('_noformat')

        inner_parts = []
        children = list(getattr(node, 'children', []) or [])
        remove_inside = should_remove_whitespace_inside(node) if isinstance(node, Tag) else is_document

        for index, child in enumerate(children):
            if isinstance(child, (Comment, Doctype)):
                continue
            if isinstance(child, NavigableString):
                if _is_ws_only(str(child)) and self._should_drop_whitespace(children, index, remove_inside):
                    continue
                inner_parts.append(self.process_element(child, child_parents))
            elif isinstance(child, Tag):
                inner_parts.append(self.process_element(child, child_parents))
            else:
                continue

        text = self._join_parts(inner_parts)

        if is_document:
            return self.convert__document_(node, text, parent_tags)

        convert_fn = self.get_conv_fn_cached(tag_name)
        if convert_fn is not None:
            return convert_fn(node, text, parent_tags)
        # Unknown / stripped tags unwrap to their children.
        return text

    def _should_drop_whitespace(self, children, index, remove_inside):
        """Drop insignificant whitespace-only nodes around block elements."""
        prev_block = self._neighbor_is_block(children, index, -1)
        next_block = self._neighbor_is_block(children, index, 1)
        at_edge = index == 0 or index == len(children) - 1
        if prev_block or next_block:
            return True
        if remove_inside and at_edge:
            return True
        return False

    @staticmethod
    def _join_parts(parts):
        """Concatenate converted children, collapsing adjacent block padding to one blank line."""
        result = ''
        for part in parts:
            if not part:
                continue
            if result.endswith('\n') and part.startswith('\n'):
                result = result.rstrip('\n') + '\n\n' + part.lstrip('\n')
            else:
                result += part
        return result

    def _neighbor_is_block(self, children, index, direction):
        cursor = index + direction
        while 0 <= cursor < len(children):
            child = children[cursor]
            if isinstance(child, (Comment, Doctype)):
                cursor += direction
                continue
            if isinstance(child, NavigableString):
                if _is_ws_only(str(child)):
                    cursor += direction
                    continue
                return False
            if isinstance(child, Tag):
                return should_remove_whitespace_outside(child)
            cursor += direction
        return False

    def process_text(self, el, parent_tags=None):
        """Normalise and escape a text node."""
        if parent_tags is None:
            parent_tags = set()

        text = str(el) if el is not None else ''
        if not text:
            return ''

        # Preserve literal whitespace inside preformatted contexts.
        if '_noformat' in parent_tags or 'pre' in parent_tags:
            return text

        text = text.replace('\r\n', '\n').replace('\r', '\n')
        # Spaces and tabs bordering a newline are absorbed by that newline.
        # Repeated spaces collapse; repeated newlines collapse to one. Block
        # tags are responsible for inserting blank lines.
        text = re.sub(r'[ \t]*\n[ \t]*', '\n', text)
        text = _RE_WHITESPACE.sub(' ', text)
        text = _RE_NEWLINE_RUN.sub('\n', text)

        if self.options.get('wrap') and text.strip():
            width = self.options.get('wrap_width') or 80
            # Only wrap when the node itself is long; keep short nodes intact.
            if len(text) > width:
                text = '\n'.join(textwrap_wrap(text, width=width))

        text = self.escape(text, parent_tags)

        # Trim the side of a text node that borders a block element so that
        # "  Hello  " inside <div> does not leak surrounding spaces, while
        # spaces that separate inline content are preserved.
        parent = getattr(el, 'parent', None)
        prev_sib = _prev_block_content_sibling(el)
        next_sib = _next_block_content_sibling(el)
        parent_trims = parent is not None and should_remove_whitespace_inside(parent)
        if parent_trims and prev_sib is None:
            text = text.lstrip(' \t')
        elif isinstance(prev_sib, Tag) and should_remove_whitespace_outside(prev_sib):
            text = text.lstrip(' \t')
        if parent_trims and next_sib is None:
            text = text.rstrip(' \t')
        elif isinstance(next_sib, Tag) and should_remove_whitespace_outside(next_sib):
            text = text.rstrip(' \t')

        return text

    def convert__document_(self, el, text, parent_tags):
        """Apply the configured ``strip_document`` policy to the root wrapper."""
        policy = self.options.get('strip_document')
        if policy in (None, 'none', 'None', ''):
            return text
        policy = str(policy).lower()
        if policy == LSTRIP:
            return text.lstrip('\n')
        if policy == RSTRIP:
            return text.rstrip('\n')
        if policy == STRIP:
            return text.strip('\n')
        if policy == STRIP_ONE:
            if text.startswith('\n'):
                text = text[1:]
            if text.endswith('\n'):
                text = text[:-1]
            return text
        return text

    # ------------------------------------------------------------------
    # Handler lookup
    # ------------------------------------------------------------------

    def get_conv_fn_cached(self, tag_name):
        """Return a cached conversion callable for ``tag_name`` (or None)."""
        if tag_name in self.convert_fn_cache:
            return self.convert_fn_cache[tag_name]
        fn = self.get_conv_fn(tag_name)
        self.convert_fn_cache[tag_name] = fn
        return fn

    def get_conv_fn(self, tag_name):
        """
        Resolve ``convert_<tag>`` while honouring strip/convert filters.

        Hyphens in tag names become underscores. Headings ``h1``–``h6`` fall
        back to :meth:`convert_hN` when no specific method is defined.
        """
        if not tag_name:
            return None
        name = str(tag_name).lower()
        if not self.should_convert_tag(name):
            return None

        method_name = 'convert_' + name.replace('-', '_').replace(':', '_')
        fn = getattr(self, method_name, None)
        if fn is not None:
            return fn

        heading = re.fullmatch(r'h(\d+)', name)
        if heading is not None:
            level = int(heading.group(1))

            def heading_fn(el, text, parent_tags, n=level):
                return self.convert_hN(n, el, text, parent_tags)

            return heading_fn
        return None

    def should_convert_tag(self, tag):
        """True when ``tag`` is allowed by the convert allow-list or strip deny-list."""
        if not tag:
            return False
        name = str(tag).lower()
        convert = self.options.get('convert')
        strip = self.options.get('strip')
        if convert is not None:
            allowed = {t.lower() for t in convert}
            return name in allowed
        if strip is not None:
            denied = {t.lower() for t in strip}
            return name not in denied
        return True

    # ------------------------------------------------------------------
    # Escaping and small helpers
    # ------------------------------------------------------------------

    def escape(self, text, parent_tags=None):
        """Escape Markdown-sensitive characters according to the option flags."""
        if not text or parent_tags is None:
            parent_tags = parent_tags or set()
        if '_noformat' in parent_tags or 'pre' in parent_tags or 'code' in parent_tags:
            return text

        if self.options.get('escape_misc'):
            # Escape punctuation that can start Markdown constructs. Apply this
            # before asterisk/underscore escaping so backslashes stay literal.
            text = re.sub(r'([\\`*_{}\[\]()#+\-.!|~<>])', r'\\\1', text)
            # escape_misc already covered * and _, so the specific flags are moot.
            return text

        if self.options.get('escape_asterisks'):
            text = text.replace('*', r'\*')
        if self.options.get('escape_underscores'):
            text = text.replace('_', r'\_')
        return text

    def underline(self, text, pad_char):
        """SETEXT underline whose length matches the stripped heading text."""
        text = '' if text is None else str(text)
        # Underline length matches the stripped heading. Empty headings still
        # get a single pad character so the construct stays recognisable.
        length = max(len(text.strip()), 1)
        return pad_char * length

    def _has_ancestor(self, parent_tags, names):
        return any(name in parent_tags for name in names)

    def _in_inline_context(self, el, parent_tags):
        """True when this element should render without block spacing."""
        if '_inline' in parent_tags:
            return True
        # Nested inside an inline element (e.g. <b><p>…).
        if parent_tags & _INLINE_TAGS:
            return True
        # A block element that has inline siblings collapses to inline.
        parent = getattr(el, 'parent', None)
        if parent is None or not isinstance(parent, Tag):
            return False
        parent_name = (parent.name or '').lower()
        if parent_name in ('[document]', '') or parent_name in _BLOCK_TAGS or parent_name in ('pre',):
            # Direct children of the document or of a block stay block-level,
            # unless they sit between inline content.
            pass
        for sibling_attr, _ in (('previous_sibling', -1), ('next_sibling', 1)):
            sibling = getattr(el, sibling_attr, None)
            while sibling is not None:
                if isinstance(sibling, (Comment, Doctype)):
                    sibling = getattr(sibling, sibling_attr, None)
                    continue
                if isinstance(sibling, NavigableString):
                    if not _is_ws_only(str(sibling)):
                        return True
                    sibling = getattr(sibling, sibling_attr, None)
                    continue
                if isinstance(sibling, Tag):
                    if (sibling.name or '').lower() in _INLINE_TAGS:
                        return True
                    # Another block sibling does not force inline.
                    return False
                break
        return False

    # ------------------------------------------------------------------
    # Inline conversions
    # ------------------------------------------------------------------

    convert_b = abstract_inline_conversion(lambda self: 2 * self.options['strong_em_symbol'])
    convert_strong = convert_b

    convert_em = abstract_inline_conversion(lambda self: self.options['strong_em_symbol'])
    convert_i = convert_em

    convert_del = abstract_inline_conversion(lambda self: '~~')
    convert_s = convert_del
    convert_strike = convert_del

    convert_sub = abstract_inline_conversion(lambda self: self.options.get('sub_symbol') or '')
    convert_sup = abstract_inline_conversion(lambda self: self.options.get('sup_symbol') or '')

    def convert_a(self, el, text, parent_tags):
        if '_noformat' in parent_tags:
            return text
        prefix, suffix, text = chomp(text)
        if not text and not el.get('href'):
            return prefix + suffix

        href = el.get('href')
        title = el.get('title')

        if href is None:
            return prefix + text + suffix

        href = href.strip()
        # Escape parentheses and whitespace in the destination so the link
        # stays a single Markdown destination token.
        escaped_href = href.replace('(', r'\(').replace(')', r'\)').replace(' ', '%20')

        if title is not None:
            title = title.replace('"', r'\"')

        # Link text has already passed through escape(); compare against the
        # href escaped the same way so autolinks still match (e.g. underscores).
        comparable = text.replace('\n', '')
        if (
            self.options.get('autolinks')
            and comparable == self.escape(href, parent_tags)
            and not title
            and not self.options.get('default_title')
        ):
            return prefix + '<%s>' % href + suffix

        if title is None and self.options.get('default_title'):
            title = href.replace('"', r'\"')

        title_part = ' "%s"' % title if title else ''
        return '%s[%s](%s%s)%s' % (prefix, text, escaped_href, title_part, suffix)

    def convert_br(self, el, text, parent_tags):
        # An inline <br> (inside a context that cannot host a hard break, or
        # when the break sits in running inline text that the caller marked
        # inline) collapses to a space. Block-level breaks use the configured
        # newline style.
        if '_inline' in parent_tags:
            return ' '
        # <br> inside a heading is a space; headings are single-line.
        if parent_tags & {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}:
            return ' '
        if self.options.get('newline_style') == BACKSLASH:
            return '\\\n'
        return '  \n'

    def convert_code(self, el, text, parent_tags):
        if 'pre' in parent_tags:
            # Inside a fenced block the code element is just its text.
            return text
        if '_noformat' in parent_tags and 'code' not in parent_tags:
            return text

        prefix, suffix, text = chomp(text)
        if not text:
            return prefix + suffix

        # Pick the shortest backtick run that does not appear in the payload.
        fence = '`'
        while fence in text:
            fence += '`'
        # A payload that starts or ends with a backtick needs padding spaces.
        if text.startswith('`') or text.endswith('`') or text.startswith(' ') or text.endswith(' '):
            return '%s%s %s %s%s' % (prefix, fence, text, fence, suffix)
        return '%s%s%s%s%s' % (prefix, fence, text, fence, suffix)

    def convert_img(self, el, text, parent_tags):
        alt = el.get('alt')
        if alt is None:
            alt = ''
        alt = alt.replace('\n', ' ')
        src = el.get('src') or ''
        title = el.get('title')

        inline = self._in_inline_context(el, parent_tags) or '_inline' in parent_tags
        allowed_parents = self.options.get('keep_inline_images_in') or []
        if inline and not (set(p.lower() for p in parent_tags) & set(allowed_parents)):
            # Disallowed inline media falls back to alt text.
            return alt

        title_part = ''
        if title:
            title_part = ' "%s"' % title.replace('"', r'\"')
        return '![%s](%s%s)' % (alt, src, title_part)

    def convert_video(self, el, text, parent_tags):
        src = el.get('src') or ''
        if not src:
            source = el.find('source')
            if source is not None:
                src = source.get('src') or ''
        if not src:
            src = el.get('poster') or ''
        alt = el.get('alt') or el.get('title') or text or ''
        alt = alt.strip()

        inline = self._in_inline_context(el, parent_tags) or '_inline' in parent_tags
        allowed_parents = self.options.get('keep_inline_images_in') or []
        if inline and not (set(p.lower() for p in parent_tags) & set(allowed_parents)):
            return alt or text

        title = el.get('title')
        title_part = ' "%s"' % title.replace('"', r'\"') if title else ''
        return '![%s](%s%s)' % (alt, src, title_part)

    def convert_q(self, el, text, parent_tags):
        prefix, suffix, text = chomp(text)
        return '%s"%s"%s' % (prefix, text, suffix)

    def convert_script(self, el, text, parent_tags):
        return ''

    def convert_style(self, el, text, parent_tags):
        return ''

    # ------------------------------------------------------------------
    # Block conversions
    # ------------------------------------------------------------------

    def _block(self, text):
        """Wrap block content with blank lines, trimming interior edges."""
        text = '' if text is None else str(text)
        text = text.strip('\n')
        # Drop a single layer of surrounding spaces that came from source
        # indentation while keeping intentional inner newlines.
        text = text.strip(' \t')
        # Collapse 3+ consecutive newlines inside the block to a blank line.
        text = re.sub(r'\n{3,}', '\n\n', text)
        return '\n\n%s\n\n' % text

    def _inline_or_block(self, el, text, parent_tags):
        if self._in_inline_context(el, parent_tags):
            collapsed = re.sub(r'\s+', ' ', text or '').strip()
            return ' %s ' % collapsed if collapsed else ''
        return self._block(text)

    def convert_div(self, el, text, parent_tags):
        return self._inline_or_block(el, text, parent_tags)

    convert_article = convert_div
    convert_section = convert_div
    convert_header = convert_div
    convert_footer = convert_div
    convert_main = convert_div
    convert_nav = convert_div
    convert_aside = convert_div
    convert_address = convert_div
    convert_figure = convert_div
    convert_form = convert_div

    def convert_p(self, el, text, parent_tags):
        if '_inline' in parent_tags or self._has_ancestor(parent_tags, _INLINE_TAGS):
            collapsed = re.sub(r'\s+', ' ', text or '').strip()
            return ' %s ' % collapsed if collapsed else ''
        # A paragraph inside a list item stays a block but the list item
        # converter is responsible for the outer bullet; still emit blank lines
        # so multiple paragraphs separate correctly.
        if 'li' in parent_tags or 'td' in parent_tags or 'th' in parent_tags:
            text = (text or '').strip()
            if not text:
                return ''
            return '\n\n%s\n\n' % text
        return self._inline_or_block(el, text, parent_tags)

    def convert_blockquote(self, el, text, parent_tags):
        text = (text or '').strip('\n')
        if self._in_inline_context(el, parent_tags):
            collapsed = re.sub(r'\s+', ' ', text).strip()
            return ' %s ' % collapsed if collapsed else ''
        lines = text.split('\n')
        quoted = []
        for line in lines:
            # Preserve blank lines inside the quote as bare '>'.
            if line.strip() == '':
                quoted.append('>')
            else:
                quoted.append('> ' + line.lstrip('\n'))
        # Trim trailing empty quote markers produced by surrounding whitespace.
        while quoted and quoted[-1] == '>':
            quoted.pop()
        while quoted and quoted[0] == '>':
            quoted.pop(0)
        body = '\n'.join(quoted)
        return '\n\n%s\n\n' % body

    def convert_hr(self, el, text, parent_tags):
        if self._in_inline_context(el, parent_tags):
            return ' --- '
        return '\n\n---\n\n'

    def convert_hN(self, n, el, text, parent_tags):
        if self._in_inline_context(el, parent_tags) or '_inline' in parent_tags:
            return re.sub(r'\s+', ' ', text or '').strip()

        # Clamp to the Markdown range 1..6. Levels that have no SETEXT form
        # (3+) always use ATX, regardless of heading_style.
        try:
            level = int(n)
        except (TypeError, ValueError):
            level = 1
        if level < 1:
            level = 1
        if level > 6:
            level = 6

        text = re.sub(r'\s+', ' ', (text or '')).strip()
        style = self.options.get('heading_style')

        if style == UNDERLINED and level <= 2:
            pad = '=' if level == 1 else '-'
            underline = self.underline(text, pad)
            return '\n\n%s\n%s\n\n' % (text, underline)

        hashes = '#' * level
        if style == ATX_CLOSED:
            return '\n\n%s %s %s\n\n' % (hashes, text, hashes)
        return '\n\n%s %s\n\n' % (hashes, text)

    def convert_hn(self, n, el, text, parent_tags):
        """Alias used by some callers and older subclasses."""
        return self.convert_hN(n, el, text, parent_tags)

    # ------------------------------------------------------------------
    # Lists (slice 2 will refine; basic behaviour is required by exports)
    # ------------------------------------------------------------------

    def convert_list(self, el, text, parent_tags):
        if self._in_inline_context(el, parent_tags):
            collapsed = re.sub(r'\s+', ' ', text or '').strip()
            return ' %s ' % collapsed if collapsed else ''

        # Nested lists stay compact: no extra blank line before them, and the
        # parent's list-item indent is applied by convert_li.
        nested = bool(parent_tags & {'li', 'ul', 'ol'})
        text = (text or '')
        # Children already end with newlines; normalise to a single trailing \n
        # and no leading blank lines.
        text = text.lstrip('\n')
        if not text.endswith('\n'):
            text = text + '\n'
        # Collapse runs of blank lines inside the list to single separators.
        text = re.sub(r'\n{3,}', '\n\n', text)

        if nested:
            return '\n' + text
        return '\n\n' + text

    convert_ul = convert_list
    convert_ol = convert_list

    def convert_li(self, el, text, parent_tags):
        parent = getattr(el, 'parent', None)
        parent_name = (parent.name or '').lower() if isinstance(parent, Tag) else ''

        text = text or ''
        # Strip the blank lines that child block converters wrapped around
        # paragraphs, but keep internal paragraph breaks.
        text = text.strip('\n')

        if parent_name == 'ol':
            start = parent.get('start') if parent is not None else None
            try:
                index = int(start) if start else 1
            except (TypeError, ValueError):
                index = 1
            # Count preceding li siblings.
            if parent is not None:
                for sibling in parent.find_all('li', recursive=False):
                    if sibling is el:
                        break
                    index += 1
            bullet = '%d.' % index
        else:
            depth = 0
            ancestor = parent
            while isinstance(ancestor, Tag):
                if (ancestor.name or '').lower() == 'ul':
                    depth += 1
                ancestor = ancestor.parent
            bullets = self.options.get('bullets') or '*+-'
            bullet = bullets[(depth - 1) % len(bullets)]

        bullet_width = len(bullet) + 1  # bullet + following space
        indent = ' ' * bullet_width

        # Continuation lines (nested lists, extra paragraphs) are indented to
        # the bullet width. A nested list already starts with a newline.
        lines = text.split('\n') if text else ['']
        rendered = []
        for i, line in enumerate(lines):
            if i == 0:
                rendered.append('%s %s' % (bullet, line) if line else '%s' % bullet)
            else:
                if line.strip() == '' and i == len(lines) - 1:
                    continue
                rendered.append(indent + line if line else '')
        return '\n'.join(rendered) + '\n'

    def convert_dt(self, el, text, parent_tags):
        text = re.sub(r'\s+', ' ', text or '').strip()
        if '_inline' in parent_tags:
            return text
        if not text:
            return '\n'
        return '\n\n%s\n' % text

    def convert_dd(self, el, text, parent_tags):
        text = (text or '').strip('\n')
        if '_inline' in parent_tags:
            collapsed = re.sub(r'\s+', ' ', text).strip()
            return ': %s ' % collapsed if collapsed else ': '
        lines = text.split('\n') if text else ['']
        rendered = []
        for i, line in enumerate(lines):
            if i == 0:
                rendered.append(':   %s' % line)
            else:
                rendered.append('    %s' % line)
        return '\n'.join(rendered) + '\n'

    def convert_dl(self, el, text, parent_tags):
        return self._block(text)

    # ------------------------------------------------------------------
    # Tables (basic; refined in slice 2)
    # ------------------------------------------------------------------

    def convert_table(self, el, text, parent_tags):
        text = (text or '').strip()
        if not text:
            return ''
        return '\n\n%s\n\n' % text

    def convert_caption(self, el, text, parent_tags):
        text = (text or '').strip()
        if not text:
            return ''
        return '\n\n%s\n\n' % text

    convert_figcaption = convert_caption

    def convert_thead(self, el, text, parent_tags):
        return text or ''

    def convert_tbody(self, el, text, parent_tags):
        return text or ''

    def convert_tfoot(self, el, text, parent_tags):
        return text or ''

    def _cell(self, el, text, is_header):
        text = re.sub(r'\s+', ' ', text or '').strip()
        text = text.replace('|', r'\|')
        colspan = el.get('colspan') if el is not None else None
        try:
            span = int(colspan) if colspan else 1
        except (TypeError, ValueError):
            span = 1
        if span < 1:
            span = 1
        cells = [text] + [''] * (span - 1)
        return ' ' + ' | '.join(cells) + ' |'

    def convert_td(self, el, text, parent_tags):
        return self._cell(el, text, is_header=False)

    def convert_th(self, el, text, parent_tags):
        return self._cell(el, text, is_header=True)

    def convert_tr(self, el, text, parent_tags):
        cells = []
        is_header_row = False
        for child in el.children:
            if not isinstance(child, Tag):
                continue
            name = (child.name or '').lower()
            if name in ('td', 'th'):
                if name == 'th':
                    is_header_row = True
                cells.append(self._cell(child, self._render_cell_children(child, parent_tags), name == 'th'))

        if not cells:
            # Fall back to whatever child conversion produced.
            line = (text or '').strip()
            if not line:
                return ''
            if not line.startswith('|'):
                line = '|' + line
            return line + '\n'

        row = '|' + ''.join(cells)
        # Header separator: a row of <th>, or the first row when inferring.
        parent = el.parent
        first_row = True
        if isinstance(parent, Tag):
            for sibling in parent.find_all('tr', recursive=False):
                if sibling is el:
                    break
                first_row = False
                break
            # thead/tbody wrappers: look at the table.
            if parent.name and parent.name.lower() in ('thead', 'tbody', 'tfoot'):
                table = parent.parent
                if isinstance(table, Tag):
                    rows = table.find_all('tr')
                    first_row = bool(rows) and rows[0] is el

        needs_separator = False
        if is_header_row and first_row:
            needs_separator = True
        elif (
            first_row
            and self.options.get('table_infer_header')
            and not is_header_row
            and not self._table_has_header(el)
        ):
            needs_separator = True

        if needs_separator:
            separator_cells = []
            for child in el.find_all(['td', 'th'], recursive=False):
                try:
                    span = int(child.get('colspan') or 1)
                except (TypeError, ValueError):
                    span = 1
                separator_cells.extend([' --- '] * max(span, 1))
            separator = '|' + '|'.join(separator_cells) + '|'
            return row + '\n' + separator + '\n'
        return row + '\n'

    def _table_has_header(self, tr):
        table = tr.find_parent('table') if hasattr(tr, 'find_parent') else None
        if table is None:
            return False
        return table.find('th') is not None

    def _render_cell_children(self, cell, parent_tags):
        child_parents = set(parent_tags)
        child_parents.add((cell.name or '').lower())
        child_parents.add('_inline')
        parts = []
        for child in cell.children:
            if isinstance(child, (Comment, Doctype)):
                continue
            parts.append(self.process_element(child, child_parents))
        return ''.join(parts)

    # ------------------------------------------------------------------
    # Code blocks
    # ------------------------------------------------------------------

    def convert_pre(self, el, text, parent_tags):
        # If a nested <code> already contributed, ``text`` is that contribution.
        # Re-read the raw text so fences are based on the original payload when
        # the code handler passed it through unchanged.
        code_el = el.find('code') if hasattr(el, 'find') else None
        if code_el is not None and code_el.parent is el:
            raw = code_el.get_text()
        else:
            raw = el.get_text() if hasattr(el, 'get_text') else (text or '')

        policy = self.options.get('strip_pre')
        if policy == STRIP or (isinstance(policy, str) and policy.lower() == 'strip'):
            raw = strip_pre(raw)
        elif policy == STRIP_ONE or (isinstance(policy, str) and policy.lower() == 'strip_one'):
            raw = strip1_pre(raw)
        else:
            raw = '' if raw is None else str(raw)

        language = ''
        callback = self.options.get('code_language_callback')
        if callable(callback):
            language = callback(el) or ''
            if not language and code_el is not None:
                language = callback(code_el) or ''
        if not language:
            language = self.options.get('code_language') or ''

        fence = '```'
        while fence in raw:
            fence += '`'
        return '\n\n%s%s\n%s\n%s\n\n' % (fence, language, raw, fence)

    # ------------------------------------------------------------------
    # Misc
    # ------------------------------------------------------------------

    def convert_span(self, el, text, parent_tags):
        return text or ''

    def convert_abbr(self, el, text, parent_tags):
        return text or ''


def markdownify(html, **options):
    """Convert an HTML string to Markdown."""
    return MarkdownConverter(**options).convert(html)


__all__ = [
    'ATX',
    'ATX_CLOSED',
    'ASTERISK',
    'BACKSLASH',
    'LSTRIP',
    'MarkdownConverter',
    'RSTRIP',
    'SETEXT',
    'SPACES',
    'STRIP',
    'STRIP_ONE',
    'UNDERLINED',
    'UNDERSCORE',
    '__version__',
    '_is_block_content_element',
    '_next_block_content_sibling',
    '_prev_block_content_sibling',
    '_todict',
    'abstract_inline_conversion',
    'chomp',
    'markdownify',
    'should_remove_whitespace_inside',
    'should_remove_whitespace_outside',
    'strip1_pre',
    'strip_pre',
]
