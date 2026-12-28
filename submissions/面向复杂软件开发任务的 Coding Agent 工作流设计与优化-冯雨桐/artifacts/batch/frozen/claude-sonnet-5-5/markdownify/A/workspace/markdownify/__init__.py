"""HTML to Markdown conversion built on BeautifulSoup."""
import re
from textwrap import fill

import six
from bs4 import BeautifulSoup, Comment, Doctype, NavigableString, Tag

__version__ = '1.2.0'

# General-purpose regex patterns
re_line_with_content = re.compile(r'^(.*)', flags=re.MULTILINE)
re_whitespace = re.compile(r'[\t ]+')
re_all_whitespace = re.compile(r'[\t \r\n]+')
re_newline_whitespace = re.compile(r'[\t \r\n]*[\r\n][\t \r\n]*')
re_html_heading = re.compile(r'h(\d+)$')

# Pattern for creating convert_<tag> function names from tag names
re_make_convert_fn_name = re.compile(r'[\[\]:-]')

# Extract (leading_nl, content, trailing_nl) from a string
re_extract_newlines = re.compile(r'^(\n*)((?:.*[^\n])?)(\n*)$', flags=re.DOTALL)

# Escape miscellaneous special Markdown characters
re_escape_misc_chars = re.compile(r'([]\\&<`[>~=+|])')

# Escape a run of '-' surrounded by whitespace or fragment boundaries
re_escape_misc_dash_sequences = re.compile(r'(\s|^)(-+(?:\s|$))')

# Escape up to six '#' surrounded by whitespace or fragment boundaries
re_escape_misc_hashes = re.compile(r'(\s|^)(#{1,6}(?:\s|$))')

# Escape '.' or ')' preceded by up to nine digits at the start of a fragment
re_escape_misc_list_items = re.compile(r'((?:\s|^)[0-9]{1,9})([.)](?:\s|$))')

# Patterns used to trim the content of <pre> blocks
re_pre_lstrip = re.compile(r'^[ \n]*\n')
re_pre_rstrip = re.compile(r'[ \n]*\Z')
re_pre_lstrip1 = re.compile(r'\A *\n')
re_pre_rstrip1 = re.compile(r'\n *\Z')

# Heading styles
ATX = 'atx'
ATX_CLOSED = 'atx_closed'
UNDERLINED = 'underlined'
SETEXT = UNDERLINED

# Newline style
SPACES = 'spaces'
BACKSLASH = 'backslash'

# Strong and emphasis style
ASTERISK = '*'
UNDERSCORE = '_'

# Document and <pre> strip styles
LSTRIP = 'lstrip'
RSTRIP = 'rstrip'
STRIP = 'strip'
STRIP_ONE = 'strip_one'


def _lower(value):
    """Lower-case a string option so that 'ATX' and 'atx' are equivalent."""
    return value.lower() if isinstance(value, six.string_types) else value


def chomp(text):
    """
    If the text in an inline tag like b, a, or em contains a leading or
    trailing space, strip the string and return a space as suffix of prefix,
    if needed. This function is used to prevent conversions like
        <b> foo</b> => ** foo**
    """
    prefix = ' ' if text and text[0] == ' ' else ''
    suffix = ' ' if text and text[-1] == ' ' else ''
    text = text.strip()
    return (prefix, suffix, text)


def abstract_inline_conversion(markup_fn):
    """
    This abstracts all simple inline tags like b, em, del, ...
    Returns a function that wraps the chomped text in markup returned by
    markup_fn(self). If the markup looks like an opening HTML tag, the
    closing tag is generated for the suffix.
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
    return dict((k, getattr(obj, k)) for k in dir(obj) if not k.startswith('_'))


def strip_pre(text):
    """Remove all leading and trailing blank lines from <pre> content."""
    text = re_pre_lstrip.sub('', text)
    text = re_pre_rstrip.sub('', text)
    return text


def strip1_pre(text):
    """Remove one leading and one trailing line break from <pre> content."""
    text = re_pre_lstrip1.sub('', text)
    text = re_pre_rstrip1.sub('', text)
    return text


def should_remove_whitespace_inside(el):
    """Return True if whitespace inside this element's boundaries is ignorable."""
    if not el or not getattr(el, 'name', None):
        return False
    if re_html_heading.match(el.name) is not None:
        return True
    return el.name in ('p', 'blockquote',
                       'article', 'div', 'section',
                       'ol', 'ul', 'li',
                       'dl', 'dt', 'dd',
                       'table', 'thead', 'tbody', 'tfoot',
                       'tr', 'td', 'th')


def should_remove_whitespace_outside(el):
    """Return True if whitespace adjacent to this element is ignorable."""
    return bool(should_remove_whitespace_inside(el)
                or (el and getattr(el, 'name', None) == 'pre'))


def _is_block_content_element(el):
    """
    In a block context, returns:
    - True for content elements (tags and non-whitespace text)
    - False for non-content elements (whitespace text, comments, doctypes)
    """
    if isinstance(el, Tag):
        return True
    elif isinstance(el, (Comment, Doctype)):
        return False  # subclasses of NavigableString, must be tested first
    elif isinstance(el, NavigableString):
        return el.strip() != ''
    else:
        return False


def _prev_block_content_sibling(el):
    """Returns the first previous sibling that is a content element, else None."""
    while el is not None:
        el = el.previous_sibling
        if _is_block_content_element(el):
            return el
    return None


def _next_block_content_sibling(el):
    """Returns the first next sibling that is a content element, else None."""
    while el is not None:
        el = el.next_sibling
        if _is_block_content_element(el):
            return el
    return None


class MarkdownConverter(object):
    class DefaultOptions:
        autolinks = True
        bs4_options = 'html.parser'
        bullets = '*+-'  # An iterable of bullet types.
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

    _NOT_TAG_HANDLERS = frozenset(['convert_soup', 'convert_fn_cache'])

    def __init__(self, **options):
        # Use DefaultOptions as a base so that subclasses only override
        # what they need.
        self.options = _todict(self.DefaultOptions)
        self.options.update(_todict(self.Options))
        self.options.update(options)
        if self.options['strip'] is not None and self.options['convert'] is not None:
            raise ValueError('You may specify either tags to strip or tags to convert, but not both.')

        # A string or list passed as bs4_options is a 'features' specification.
        if not isinstance(self.options['bs4_options'], dict):
            self.options['bs4_options'] = {'features': self.options['bs4_options']}

        # Accept style options case-insensitively ('ATX' and 'atx' are the same).
        for key in ('heading_style', 'newline_style', 'strip_document', 'strip_pre'):
            self.options[key] = _lower(self.options[key])
        symbol = _lower(self.options['strong_em_symbol'])
        self.options['strong_em_symbol'] = {'asterisk': ASTERISK,
                                            'underscore': UNDERSCORE}.get(symbol, self.options['strong_em_symbol'])

        # Cache of tag name -> conversion function.
        self.convert_fn_cache = {}

    def convert(self, html):
        soup = BeautifulSoup(html, **self.options['bs4_options'])
        return self.convert_soup(soup)

    def convert_soup(self, soup):
        return self.process_tag(soup, parent_tags=set())

    def process_element(self, node, parent_tags=None):
        if isinstance(node, NavigableString):
            return self.process_text(node, parent_tags=parent_tags)
        else:
            return self.process_tag(node, parent_tags=parent_tags)

    def process_tag(self, node, parent_tags=None):
        # For the top-level element, initialize the parent context with an empty set.
        if parent_tags is None:
            parent_tags = set()

        # Collect child elements to process, ignoring whitespace-only text
        # adjacent to the inner/outer boundaries of block elements.
        should_remove_inside = should_remove_whitespace_inside(node)

        def _can_ignore(el):
            if isinstance(el, Tag):
                return False
            elif isinstance(el, (Comment, Doctype)):
                return True
            elif isinstance(el, NavigableString):
                if (should_remove_whitespace_outside(el.previous_sibling)
                        or should_remove_whitespace_outside(el.next_sibling)
                        or (should_remove_inside and (not el.previous_sibling or not el.next_sibling))):
                    return el.strip() == ''
                return False
            return True

        children_to_convert = [el for el in node.children if not _can_ignore(el)]

        # Propagate this tag down to the children through a copy of the context.
        parent_tags_for_children = set(parent_tags)
        parent_tags_for_children.add(node.name)

        # Headings and table cells are single-line contexts.
        if re_html_heading.match(node.name) is not None or node.name in ('td', 'th'):
            parent_tags_for_children.add('_inline')

        # Preformatted elements must not be escaped or formatted.
        if node.name in ('pre', 'code', 'kbd', 'samp'):
            parent_tags_for_children.add('_noformat')

        child_strings = [self.process_element(el, parent_tags=parent_tags_for_children)
                         for el in children_to_convert]
        child_strings = [s for s in child_strings if s]

        if node.name == 'pre' or node.find_parent('pre'):
            # Inside <pre> blocks, do not collapse newlines.
            pass
        else:
            # Collapse newlines at child element boundaries (at most two).
            updated_child_strings = ['']  # so the first lookback works
            for child_string in child_strings:
                leading_nl, content, trailing_nl = re_extract_newlines.match(child_string).groups()
                if updated_child_strings[-1] and leading_nl:
                    prev_trailing_nl = updated_child_strings.pop()
                    num_newlines = min(2, max(len(prev_trailing_nl), len(leading_nl)))
                    leading_nl = '\n' * num_newlines
                updated_child_strings.extend([leading_nl, content, trailing_nl])
            child_strings = updated_child_strings

        text = ''.join(child_strings)

        convert_fn = self.get_conv_fn_cached(node.name)
        if convert_fn is not None:
            text = convert_fn(node, text, parent_tags=parent_tags)

        return text

    def convert__document_(self, el, text, parent_tags):
        """Final document-level processing, applying the strip_document policy."""
        strip = self.options['strip_document']
        if strip == LSTRIP:
            text = text.lstrip('\n')
        elif strip == RSTRIP:
            text = text.rstrip('\n')
        elif strip == STRIP:
            text = text.strip('\n')
        return text

    def process_text(self, el, parent_tags=None):
        if parent_tags is None:
            parent_tags = set()

        text = six.text_type(el) or ''

        # Normalize whitespace if we're not inside a preformatted element.
        if 'pre' not in parent_tags:
            if self.options['wrap']:
                text = re_all_whitespace.sub(' ', text)
            else:
                text = re_newline_whitespace.sub('\n', text)
                text = re_whitespace.sub(' ', text)

        # Escape special characters outside preformatted and code elements.
        if '_noformat' not in parent_tags:
            text = self.escape(text, parent_tags)

        # Remove leading whitespace at the start of, or just after, a block
        # element; remove trailing whitespace at the end of, or just before, one.
        if (should_remove_whitespace_outside(el.previous_sibling)
                or (should_remove_whitespace_inside(el.parent) and not el.previous_sibling)):
            text = text.lstrip(' \t\r\n')
        if (should_remove_whitespace_outside(el.next_sibling)
                or (should_remove_whitespace_inside(el.parent) and not el.next_sibling)):
            text = text.rstrip()

        return text

    def get_conv_fn_cached(self, tag_name):
        """Given a tag name, return the conversion function using the cache."""
        if tag_name not in self.convert_fn_cache:
            self.convert_fn_cache[tag_name] = self.get_conv_fn(tag_name)
        return self.convert_fn_cache[tag_name]

    def get_conv_fn(self, tag_name):
        """Given a tag name, find and return the conversion function."""
        tag_name = tag_name.lower()

        if not self.should_convert_tag(tag_name):
            return None

        # Look up an explicit convert_<tag> method first (e.g. convert_h1).
        convert_fn_name = 'convert_%s' % re_make_convert_fn_name.sub('_', tag_name)
        # Internal attributes share the 'convert_' prefix but are not tag handlers.
        if convert_fn_name not in self._NOT_TAG_HANDLERS:
            convert_fn = getattr(self, convert_fn_name, None)
            if callable(convert_fn):
                return convert_fn

        # Fall back to the generic heading handler.
        match = re_html_heading.match(tag_name)
        if match:
            n = int(match.group(1))
            return lambda el, text, parent_tags: self.convert_hN(n, el, text, parent_tags)

        return None

    def should_convert_tag(self, tag):
        """Given a tag name, return whether to convert based on strip/convert options."""
        strip = self.options['strip']
        convert = self.options['convert']
        if strip is not None:
            return tag not in strip
        elif convert is not None:
            return tag in convert
        else:
            return True

    def escape(self, text, parent_tags):
        if not text:
            return ''
        if self.options['escape_misc']:
            text = re_escape_misc_chars.sub(r'\\\1', text)
            text = re_escape_misc_dash_sequences.sub(r'\1\\\2', text)
            text = re_escape_misc_hashes.sub(r'\1\\\2', text)
            text = re_escape_misc_list_items.sub(r'\1\\\2', text)

        if self.options['escape_asterisks']:
            text = text.replace('*', r'\*')
        if self.options['escape_underscores']:
            text = text.replace('_', r'\_')
        return text

    def underline(self, text, pad_char):
        text = (text or '').rstrip()
        return '\n\n%s\n%s\n\n' % (text, pad_char * len(text)) if text else ''

    def convert_a(self, el, text, parent_tags):
        if '_noformat' in parent_tags:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            return ''
        href = el.get('href')
        title = el.get('title')
        # Underscores in text nodes are escaped, so compare the unescaped form.
        if (self.options['autolinks']
                and text.replace(r'\_', '_') == href
                and not title
                and not self.options['default_title']):
            # Shortcut syntax
            return '<%s>' % href
        if self.options['default_title'] and not title:
            title = href
        title_part = ' "%s"' % title.replace('"', r'\"') if title else ''
        return '%s[%s](%s%s)%s' % (prefix, text, href, title_part, suffix) if href else text

    convert_b = abstract_inline_conversion(lambda self: 2 * self.options['strong_em_symbol'])

    def convert_blockquote(self, el, text, parent_tags):
        text = (text or '').strip()
        if '_inline' in parent_tags:
            return ' ' + text + ' '
        if not text:
            return ''
        return '\n' + re.sub(r'^', '> ', text, flags=re.MULTILINE) + '\n\n'

    def convert_br(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return ' '
        if self.options['newline_style'] == BACKSLASH:
            return '\\\n'
        return '  \n'

    def convert_code(self, el, text, parent_tags):
        if 'pre' in parent_tags:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            return ''
        # Delimit with one more backtick than the longest run inside the text.
        max_backticks = max((len(m) for m in re.findall(r'`+', text)), default=0)
        delimiter = '`' * (max_backticks + 1)
        if max_backticks > 0:
            text = ' ' + text + ' '
        return '%s%s%s%s%s' % (prefix, delimiter, text, delimiter, suffix)

    convert_del = abstract_inline_conversion(lambda self: '~~')

    def convert_div(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return ' ' + text.strip() + ' '
        text = text.strip()
        return '\n\n%s\n\n' % text if text else ''

    convert_article = convert_div
    convert_section = convert_div

    convert_em = abstract_inline_conversion(lambda self: self.options['strong_em_symbol'])

    def convert_hN(self, n, el, text, parent_tags):
        if '_inline' in parent_tags:
            return text

        # Clamp to the valid Markdown range (also prevents huge repeats).
        n = max(1, min(6, n))
        style = self.options['heading_style']
        text = text.strip()
        if style == UNDERLINED and n <= 2:
            line = '=' if n == 1 else '-'
            return self.underline(text, line)
        text = re_all_whitespace.sub(' ', text)
        hashes = '#' * n
        if style == ATX_CLOSED:
            return '\n\n%s %s %s\n\n' % (hashes, text, hashes)
        return '\n\n%s %s\n\n' % (hashes, text)

    def convert_hr(self, el, text, parent_tags):
        return '\n\n---\n\n'

    convert_i = convert_em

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
            sources = el.find_all('source', attrs={'src': True})
            if sources:
                src = sources[0].attrs.get('src', None) or ''
        poster = el.attrs.get('poster', None) or ''
        if src and poster:
            return '[![%s](%s)](%s)' % (text, poster, src)
        if src:
            return '[%s](%s)' % (text, src)
        if poster:
            return '![%s](%s)' % (text, poster)
        return text

    def convert_list(self, el, text, parent_tags):
        # Converting a list to inline is undefined; inline parents are ignored.
        before_paragraph = False
        next_sibling = _next_block_content_sibling(el)
        if next_sibling and getattr(next_sibling, 'name', None) not in ('ul', 'ol'):
            before_paragraph = True
        if 'li' in parent_tags:
            # Remove trailing newline if we're in a nested list.
            return '\n' + text.rstrip()
        return '\n\n' + text + ('\n' if before_paragraph else '')

    convert_ul = convert_list
    convert_ol = convert_list

    def convert_li(self, el, text, parent_tags):
        text = (text or '').strip()
        if not text:
            return '\n'

        parent = el.parent
        if parent is not None and parent.name == 'ol':
            start = parent.get('start')
            if start and str(start).isnumeric():
                start = int(start)
            else:
                start = 1
            bullet = '%s.' % (start + len(el.find_previous_siblings('li')))
        else:
            depth = -1
            node = el
            while node:
                if node.name == 'ul':
                    depth += 1
                node = node.parent
            bullets = self.options['bullets']
            bullet = bullets[depth % len(bullets)]
        bullet = bullet + ' '
        bullet_width = len(bullet)
        bullet_indent = ' ' * bullet_width

        # Indent content lines by the bullet width.
        def _indent_for_li(match):
            line_content = match.group(1)
            return bullet_indent + line_content if line_content else ''
        text = re_line_with_content.sub(_indent_for_li, text)
        # Put the bullet into the first line's indent.
        text = bullet + text[bullet_width:]
        return '%s\n' % text

    def convert_dd(self, el, text, parent_tags):
        text = (text or '').strip()
        if '_inline' in parent_tags:
            return ' ' + text + ' '
        if not text:
            return '\n'
        # Indent the definition and put the ':' marker in the first indent.
        text = re_line_with_content.sub(lambda m: '    ' + m.group(1) if m.group(1) else '', text)
        text = ':' + text[1:]
        return '%s\n' % text

    def convert_dt(self, el, text, parent_tags):
        text = (text or '').strip()
        text = re_all_whitespace.sub(' ', text)
        if '_inline' in parent_tags:
            return ' ' + text + ' '
        if not text:
            return '\n\n'
        return '\n\n%s\n' % text

    def convert_p(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return ' ' + text.strip(' \t\r\n') + ' '
        text = text.strip(' \t\r\n')
        if self.options['wrap']:
            # Preserve newlines (and preceding whitespace) resulting from <br>.
            # Newlines in the input have already been replaced by spaces.
            lines = text.split('\n')
            new_lines = []
            for line in lines:
                line = line.lstrip(' \t\r\n')
                line_no_trailing = line.rstrip()
                trailing = line[len(line_no_trailing):]
                line = fill(line,
                            width=self.options['wrap_width'],
                            break_long_words=False,
                            break_on_hyphens=False)
                new_lines.append(line + trailing)
            text = '\n'.join(new_lines)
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

    convert_s = convert_del
    convert_strong = convert_b
    convert_kbd = convert_code
    convert_samp = convert_code

    convert_sub = abstract_inline_conversion(lambda self: self.options['sub_symbol'])
    convert_sup = abstract_inline_conversion(lambda self: self.options['sup_symbol'])

    def convert_table(self, el, text, parent_tags):
        return '\n\n' + text.strip() + '\n\n'

    def convert_caption(self, el, text, parent_tags):
        return text.strip() + '\n\n'

    def convert_figcaption(self, el, text, parent_tags):
        return '\n\n' + text.strip() + '\n\n'

    def convert_td(self, el, text, parent_tags):
        colspan = 1
        if 'colspan' in el.attrs and str(el['colspan']).isdigit():
            colspan = max(1, min(1000, int(el['colspan'])))
        return ' ' + text.strip().replace('\n', ' ') + ' |' * colspan

    def convert_th(self, el, text, parent_tags):
        colspan = 1
        if 'colspan' in el.attrs and str(el['colspan']).isdigit():
            colspan = max(1, min(1000, int(el['colspan'])))
        return ' ' + text.strip().replace('\n', ' ') + ' |' * colspan

    def convert_tr(self, el, text, parent_tags):
        cells = el.find_all(['td', 'th'])
        is_first_row = el.find_previous_sibling() is None
        is_headrow = (
            all([cell.name == 'th' for cell in cells])
            or (el.parent.name == 'thead'
                # avoid multiple tr in thead
                and len(el.parent.find_all('tr')) == 1)
        )
        is_head_row_missing = (
            (is_first_row and not el.parent.name == 'tbody')
            or (is_first_row and el.parent.name == 'tbody'
                and len(el.parent.parent.find_all(['thead'])) < 1)
        )
        overline = ''
        underline = ''
        full_colspan = 0
        for cell in cells:
            if 'colspan' in cell.attrs and str(cell['colspan']).isdigit():
                full_colspan += max(1, min(1000, int(cell['colspan'])))
            else:
                full_colspan += 1
        if ((is_headrow
             or (is_head_row_missing and self.options['table_infer_header']))
                and is_first_row):
            # First row that is a header, or header inference is enabled:
            # print the separator below it.
            underline += '| ' + ' | '.join(['---'] * full_colspan) + ' |' + '\n'
        elif is_head_row_missing and not self.options['table_infer_header']:
            # Header missing and not inferred: print an empty header above.
            overline += '| ' + ' | '.join([''] * full_colspan) + ' |' + '\n'
            overline += '| ' + ' | '.join(['---'] * full_colspan) + ' |' + '\n'
        return overline + '|' + text + '\n' + underline


def markdownify(html, **options):
    return MarkdownConverter(**options).convert(html)
