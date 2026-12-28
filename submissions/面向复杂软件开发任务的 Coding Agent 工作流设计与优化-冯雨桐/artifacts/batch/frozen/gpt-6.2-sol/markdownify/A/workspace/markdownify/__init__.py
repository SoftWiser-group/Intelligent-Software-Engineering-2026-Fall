"""Convert HTML and BeautifulSoup trees to Markdown."""

from functools import partial
import re
import textwrap

from bs4 import BeautifulSoup, Comment, Declaration, Doctype, NavigableString, Tag
from bs4 import ProcessingInstruction

__version__ = '1.0.0'

ATX = 'atx'
ATX_CLOSED = 'atx_closed'
UNDERLINED = 'underlined'
SETEXT = UNDERLINED
SPACES = 'spaces'
BACKSLASH = 'backslash'
ASTERISK = '*'
UNDERSCORE = '_'
LSTRIP = 'lstrip'
RSTRIP = 'rstrip'
STRIP = 'strip'
STRIP_ONE = 'strip_one'

__all__ = [
    'markdownify', 'MarkdownConverter', '__version__', 'ATX', 'ATX_CLOSED',
    'UNDERLINED', 'SETEXT', 'SPACES', 'BACKSLASH', 'ASTERISK', 'UNDERSCORE',
    'LSTRIP', 'RSTRIP', 'STRIP', 'STRIP_ONE', 'abstract_inline_conversion',
    'chomp', 'strip_pre', 'strip1_pre', 'should_remove_whitespace_inside',
    'should_remove_whitespace_outside',
]

_HTML_SPACE = ' \t\r\n\f'
_HORIZONTAL_SPACE = re.compile(r'[ \t\f]+')
_HTML_WHITESPACE = re.compile(r'[ \t\r\n\f]+')
_NEWLINE_SPACE = re.compile(r'[ \t\f]*[\r\n][ \t\r\n\f]*')
_HEADING = re.compile(r'h([0-9]+)\Z')
_BACKTICKS = re.compile(r'`+')
_IGNORABLE_NODES = (Comment, Declaration, Doctype, ProcessingInstruction)
_BLOCK_TAGS = frozenset({
    'address', 'article', 'aside', 'blockquote', 'caption', 'dd', 'details',
    'div', 'dl', 'dt', 'fieldset', 'figcaption', 'figure', 'footer', 'header',
    'li', 'main', 'nav', 'ol', 'p', 'section', 'summary', 'table', 'tbody',
    'td', 'tfoot', 'th', 'thead', 'tr', 'ul',
})
_INLINE_CONTENT_TAGS = frozenset({'td', 'th'})
_LITERAL_TAGS = frozenset({'code', 'kbd', 'pre', 'samp'})


def _todict(obj):
    return {name: getattr(obj, name) for name in dir(obj) if not name.startswith('_')}


def chomp(text):
    """Return the leading space, trailing space, and trimmed inline text."""
    prefix = ' ' if text.startswith(' ') else ''
    suffix = ' ' if text.endswith(' ') else ''
    return prefix, suffix, text.strip(_HTML_SPACE)


def strip_pre(text):
    """Trim blank boundary lines while preserving the first line's indentation."""
    text = re.sub(r'^(?:[ \t]*(?:\r\n|\r|\n))+', '', text)
    return text.rstrip(_HTML_SPACE)


def strip1_pre(text):
    """Remove at most one line ending from each end of a code block."""
    text = re.sub(r'^(?:\r\n|\r|\n)', '', text)
    return re.sub(r'(?:\r\n|\r|\n)\Z', '', text)


def abstract_inline_conversion(markup_fn):
    """Build a tag converter that wraps its text with the chosen markup."""
    def implementation(self, el, text, parent_tags):
        if '_noformat' in parent_tags:
            return text
        markup = markup_fn(self)
        if not markup:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            return ''
        html_tag = re.fullmatch(r'<([\w:-]+)(?:\s[^<>]*)?>', markup)
        closing = f'</{html_tag[1]}>' if html_tag else markup
        return prefix + markup + text + closing + suffix

    return implementation


def should_remove_whitespace_inside(el):
    """Return whether the element has insignificant inner boundary whitespace."""
    return isinstance(el, Tag) and (el.name in _BLOCK_TAGS or bool(_HEADING.fullmatch(el.name)))


def should_remove_whitespace_outside(el):
    """Return whether whitespace touching the element can be ignored."""
    return isinstance(el, Tag) and (
        el.name in {'pre', 'hr'} or should_remove_whitespace_inside(el)
    )


def _is_block_content_element(el):
    if isinstance(el, Tag):
        return True
    return isinstance(el, NavigableString) and not isinstance(el, _IGNORABLE_NODES) and bool(
        el.strip(_HTML_SPACE)
    )


def _prev_block_content_sibling(el):
    if el is not None:
        return next((node for node in el.previous_siblings if _is_block_content_element(node)), None)
    return None


def _next_block_content_sibling(el):
    if el is not None:
        return next((node for node in el.next_siblings if _is_block_content_element(node)), None)
    return None


def _join_fragments(fragments):
    """Coalesce blank lines inserted by separate block converters."""
    parts = []
    for fragment in fragments:
        if not fragment:
            continue
        if parts and parts[-1].endswith('\n') and fragment.startswith('\n'):
            previous = parts[-1]
            left = len(previous) - len(previous.rstrip('\n'))
            right = len(fragment) - len(fragment.lstrip('\n'))
            count = max(left, right, 2)
            parts[-1] = previous.rstrip('\n') + '\n' * count
            fragment = fragment[right:]
        if fragment:
            parts.append(fragment)
    return ''.join(parts)


def _as_tag_set(tags):
    if tags is None:
        return None
    if isinstance(tags, str):
        tags = tags.split(',')
    return {tag.strip().lower() for tag in tags}


def _markdown_destination(url):
    if any(character.isspace() for character in url) or '<' in url or '>' in url:
        return '<' + re.sub(r'([\\<>])', r'\\\1', url).replace('\n', '%0A').replace('\r', '%0D') + '>'
    return re.sub(r'([\\()])', r'\\\1', url)


def _markdown_title(title):
    return ' "' + re.sub(r'([\\"])', r'\\\1', title) + '"' if title else ''


def _link_label(text):
    return re.sub(r'(?<!\\)([\[\]])', r'\\\1', text)


def _colspan(cell):
    try:
        return max(1, min(1000, int(cell.get('colspan', 1))))
    except (TypeError, ValueError):
        return 1


def _cell_separator(cell):
    alignment = cell.get('align', '').lower().strip()
    for declaration in cell.get('style', '').split(';'):
        name, _, value = declaration.partition(':')
        if name.strip().lower() == 'text-align':
            alignment = value.strip().lower()
    return {'left': ':---', 'center': ':---:', 'right': '---:'}.get(alignment, '---')


class MarkdownConverter:
    """Render HTML with configurable rules and overridable tag handlers."""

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

    class Options(DefaultOptions):
        """Override option defaults here when deriving a converter."""

    def __init__(self, **options):
        self.options = _todict(self.DefaultOptions)
        self.options.update(_todict(self.Options))
        self.options.update(options)
        if self.options['strip'] is not None and self.options['convert'] is not None:
            raise ValueError('The strip and convert options are mutually exclusive.')
        for name in ('strip', 'convert', 'keep_inline_images_in'):
            self.options[name] = _as_tag_set(self.options[name])
        parser_options = self.options['bs4_options']
        if isinstance(parser_options, dict):
            parser_options = parser_options.copy()
            if 'builder' not in parser_options:
                parser_options.setdefault('features', 'html.parser')
        else:
            parser_options = {'features': parser_options}
        self.options['bs4_options'] = parser_options
        if self.options['wrap'] and self.options['wrap_width'] <= 0:
            raise ValueError('The wrap width must be positive.')
        self.convert_fn_cache = {}

    def convert(self, html):
        """Parse an HTML string and convert the resulting BeautifulSoup tree."""
        return self.convert_soup(BeautifulSoup(html, **self.options['bs4_options']))

    def convert_soup(self, soup):
        """Convert a BeautifulSoup document or a tag without modifying the tree."""
        text = self.process_element(soup, set())
        if soup.name == '[document]':
            return text
        return self.convert__document_(soup, text, set())

    def process_element(self, node, parent_tags):
        if isinstance(node, NavigableString):
            return self.process_text(node, parent_tags)
        return self.process_tag(node, parent_tags)

    def process_tag(self, node, parent_tags):
        child_tags = parent_tags | {node.name}
        if node.name in _INLINE_CONTENT_TAGS or _HEADING.fullmatch(node.name):
            child_tags.add('_inline')
        if node.name in _LITERAL_TAGS:
            child_tags.add('_noformat')

        handler = self.get_conv_fn_cached(node.name)
        children = (child for child in node.children if not isinstance(child, _IGNORABLE_NODES))
        fragments = (self.process_element(child, child_tags) for child in children)
        if '_noformat' in child_tags:
            text = ''.join(fragments)
        else:
            text = _join_fragments(fragments)
        if '_noformat' in parent_tags and node.name not in {'br', 'img', 'script', 'style'}:
            return text
        return handler(node, text, parent_tags) if handler else text

    def process_text(self, el, parent_tags):
        if isinstance(el, _IGNORABLE_NODES):
            return ''
        text = str(el)
        if 'pre' in parent_tags:
            return text
        if self.options['wrap'] or '_inline' in parent_tags:
            text = _HTML_WHITESPACE.sub(' ', text)
        else:
            text = _HORIZONTAL_SPACE.sub(' ', _NEWLINE_SPACE.sub('\n', text))
        previous = _prev_block_content_sibling(el)
        following = _next_block_content_sibling(el)
        inside_block = should_remove_whitespace_inside(el.parent)
        if should_remove_whitespace_outside(previous) or (previous is None and inside_block):
            text = text.lstrip(_HTML_SPACE)
        if should_remove_whitespace_outside(following) or (following is None and inside_block):
            text = text.rstrip(_HTML_SPACE)
        if isinstance(previous, Tag) and previous.name == 'br':
            text = text.lstrip(_HTML_SPACE)
        if isinstance(following, Tag) and following.name == 'br':
            text = text.rstrip(_HTML_SPACE)
        if '_noformat' not in parent_tags:
            text = self.escape(text, parent_tags)
        return text

    def get_conv_fn_cached(self, tag_name):
        """Return the conversion method, caching missing methods as well."""
        if tag_name not in self.convert_fn_cache:
            self.convert_fn_cache[tag_name] = self.get_conv_fn(tag_name)
        return self.convert_fn_cache[tag_name]

    def get_conv_fn(self, tag_name):
        """Resolve a handler by tag name, with a generic fallback for headings."""
        tag_name = tag_name.lower()
        if tag_name == '[document]':
            return self.convert__document_
        if not self.should_convert_tag(tag_name):
            return None
        method = getattr(self, 'convert_' + re.sub(r'[^\w]', '_', tag_name), None)
        if callable(method):
            return method
        heading = _HEADING.fullmatch(tag_name)
        if heading:
            try:
                level = int(heading[1])
            except ValueError:
                level = 6
            return partial(self.convert_hN, level)
        return None

    def should_convert_tag(self, tag):
        tag = tag.lower()
        if self.options['strip'] is not None:
            return tag not in self.options['strip']
        if self.options['convert'] is not None:
            return tag in self.options['convert']
        return True

    def escape(self, text, parent_tags):
        if '_noformat' in parent_tags:
            return text
        if self.options['escape_misc']:
            text = re.sub(r'([\\&<>`\[\]~#=+|{}!-])', r'\\\1', text)
            text = re.sub(r'(?<!\S)([0-9]+)([.)])(?=\s|$)', r'\1\\\2', text)
        if self.options['escape_asterisks']:
            text = text.replace('*', r'\*')
        if self.options['escape_underscores']:
            text = text.replace('_', r'\_')
        return text

    def underline(self, text, pad_char):
        text = text.strip(_HTML_SPACE)
        return f'{text}\n{pad_char * len(text)}' if text else ''

    def convert__document_(self, el, text, parent_tags):
        policy = str(self.options['strip_document']).lower()
        if policy == LSTRIP:
            return text.lstrip('\n')
        if policy == RSTRIP:
            return text.rstrip('\n')
        if policy == STRIP:
            return text.strip('\n')
        return text

    def _emphasis_symbol(self):
        symbol = self.options['strong_em_symbol']
        return {'asterisk': ASTERISK, 'underscore': UNDERSCORE}.get(symbol.lower(), symbol)

    convert_b = abstract_inline_conversion(lambda self: self._emphasis_symbol() * 2)
    convert_strong = convert_b
    convert_em = abstract_inline_conversion(lambda self: self._emphasis_symbol())
    convert_i = convert_em
    convert_del = abstract_inline_conversion(lambda self: '~~')
    convert_s = convert_del
    convert_strike = convert_del
    convert_sub = abstract_inline_conversion(lambda self: self.options['sub_symbol'])
    convert_sup = abstract_inline_conversion(lambda self: self.options['sup_symbol'])

    def convert_a(self, el, text, parent_tags):
        prefix, suffix, label = chomp(text)
        if not label:
            return ''
        href = el.get('href')
        if not href:
            return text
        title = el.get('title')
        if (self.options['autolinks'] and not title and not self.options['default_title']
                and label == self.escape(href, parent_tags)
                and not re.search(r'[\s<>]', href)):
            return f'{prefix}<{href}>{suffix}'
        if self.options['default_title'] and not title:
            title = href
        if '[' in label and not el.find('img'):
            label = _link_label(label)
        return f'{prefix}[{label}]({_markdown_destination(href)}{_markdown_title(title)}){suffix}'

    def convert_blockquote(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return self.convert_div(el, text, parent_tags)
        text = text.strip(_HTML_SPACE)
        if not text:
            return ''
        body = '\n'.join('> ' + line for line in text.split('\n'))
        return f'\n\n{body}\n\n'

    def convert_br(self, el, text, parent_tags):
        if 'pre' in parent_tags:
            return '\n'
        if '_inline' in parent_tags or '_noformat' in parent_tags:
            return ' '
        return '\\\n' if self.options['newline_style'].lower() == BACKSLASH else '  \n'

    def convert_code(self, el, text, parent_tags):
        if '_noformat' in parent_tags:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            return ''
        fence = '`' * (max((len(run) for run in _BACKTICKS.findall(text)), default=0) + 1)
        if text.startswith('`') or text.endswith('`'):
            text = f' {text} '
        return f'{prefix}{fence}{text}{fence}{suffix}'

    convert_kbd = convert_code
    convert_samp = convert_code

    def convert_div(self, el, text, parent_tags):
        text = text.strip(_HTML_SPACE)
        if '_inline' in parent_tags:
            return f' {text} ' if text else ' '
        return f'\n\n{text}\n\n' if text else ''

    convert_address = convert_div
    convert_article = convert_div
    convert_aside = convert_div
    convert_details = convert_div
    convert_fieldset = convert_div
    convert_figure = convert_div
    convert_footer = convert_div
    convert_header = convert_div
    convert_main = convert_div
    convert_nav = convert_div
    convert_section = convert_div
    convert_summary = convert_div
    convert_caption = convert_div
    convert_figcaption = convert_div
    convert_dl = convert_div

    def convert_p(self, el, text, parent_tags):
        if self.options['wrap'] and '_inline' not in parent_tags:
            lines = []
            for line in text.split('\n'):
                hard_break = line[-2:] if line.endswith('  ') else ''
                line = textwrap.fill(
                    line, width=self.options['wrap_width'], break_long_words=False,
                    break_on_hyphens=False,
                )
                lines.append(line + hard_break)
            text = '\n'.join(lines)
        return self.convert_div(el, text, parent_tags)

    def convert_hN(self, n, el, text, parent_tags):
        text = _HTML_WHITESPACE.sub(' ', text).strip(_HTML_SPACE)
        if '_inline' in parent_tags or not text:
            return text
        level = min(6, max(1, n))
        style = self.options['heading_style'].lower()
        if level <= 2 and style in {UNDERLINED, 'setext'}:
            heading = self.underline(text, '=' if level == 1 else '-')
        else:
            marker = '#' * level
            heading = f'{marker} {text}'
            if style == ATX_CLOSED:
                heading += f' {marker}'
        return f'\n\n{heading}\n\n'

    def convert_hr(self, el, text, parent_tags):
        return ' ' if '_inline' in parent_tags else '\n\n---\n\n'

    def _allow_inline_media(self, el, parent_tags):
        if '_noformat' in parent_tags:
            return False
        allowed = self.options['keep_inline_images_in'] or ()
        return '_inline' not in parent_tags or (el.parent and el.parent.name in allowed)

    def convert_img(self, el, text, parent_tags):
        alt = el.get('alt', '')
        if not self._allow_inline_media(el, parent_tags):
            return self.escape(alt, parent_tags)
        src = _markdown_destination(el.get('src', ''))
        return f'![{_link_label(self.escape(alt, parent_tags))}]({src}{_markdown_title(el.get("title"))})'

    def convert_video(self, el, text, parent_tags):
        alt = el.get('alt') or text.strip(_HTML_SPACE)
        if not self._allow_inline_media(el, parent_tags):
            return alt
        source = el.find('source', src=True)
        src = el.get('src') or (source['src'] if source else '')
        poster = el.get('poster')
        if poster:
            image = f'![{_link_label(alt)}]({_markdown_destination(poster)})'
            return f'[{image}]({_markdown_destination(src)})' if src else image
        if src:
            return f'![{_link_label(alt)}]({_markdown_destination(src)})'
        return alt

    def convert_pre(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return f' {_HTML_WHITESPACE.sub(" ", text).strip(_HTML_SPACE)} ' if text else ' '
        policy = str(self.options['strip_pre']).lower()
        if policy == STRIP:
            text = strip_pre(text)
        elif policy == STRIP_ONE:
            text = strip1_pre(text)
        if not text:
            return ''
        language = self.options['code_language'] or ''
        callback = self.options['code_language_callback']
        if callback:
            language = callback(el) or language
        fence = '`' * max(3, max((len(run) for run in _BACKTICKS.findall(text)), default=0) + 1)
        return f'\n\n{fence}{language}\n{text}\n{fence}\n\n'

    def convert_q(self, el, text, parent_tags):
        prefix, suffix, label = chomp(text)
        return f'{prefix}"{label}"{suffix}' if label else ''

    def convert_script(self, el, text, parent_tags):
        return ''

    convert_style = convert_script

    def convert_list(self, el, text, parent_tags):
        text = text.strip(_HTML_SPACE)
        if not text:
            return ''
        if '_inline' in parent_tags:
            return f' {text} '
        if 'li' in parent_tags:
            return f'\n{text}\n'
        following = _next_block_content_sibling(el)
        postfix = '\n\n' if following is not None else '\n'
        return f'\n\n{text}{postfix}'

    convert_ol = convert_list
    convert_ul = convert_list

    def convert_li(self, el, text, parent_tags):
        text = text.strip(_HTML_SPACE)
        if '_inline' in parent_tags:
            return f'{text} ' if text else ''
        if el.parent and el.parent.name == 'ol':
            try:
                start = int(el.parent.get('start', 1))
            except (TypeError, ValueError):
                start = 1
            marker = f'{start + len(el.find_previous_siblings("li"))}.'
        else:
            depth = sum(ancestor.name == 'ul' for ancestor in el.parents) - 1
            bullets = self.options['bullets'] or ASTERISK
            marker = bullets[max(0, depth) % len(bullets)]
        marker += ' '
        indent = ' ' * len(marker)
        lines = text.split('\n')
        body = lines[0] + ''.join('\n' + (indent + line if line else '') for line in lines[1:])
        return (marker + body).rstrip(' ') + '\n'

    def convert_dt(self, el, text, parent_tags):
        text = text.strip(_HTML_SPACE)
        if '_inline' in parent_tags:
            return f'{text} ' if text else ' '
        return f'\n\n{text}\n' if text else '\n\n'

    def convert_dd(self, el, text, parent_tags):
        text = text.strip(_HTML_SPACE)
        if '_inline' in parent_tags:
            return f'{text} ' if text else ' '
        if not text:
            return ''
        lines = text.split('\n')
        body = lines[0] + ''.join('\n' + ('    ' + line if line else '') for line in lines[1:])
        return f':   {body}\n'

    def convert_table(self, el, text, parent_tags):
        return self.convert_div(el, text, parent_tags)

    def convert_td(self, el, text, parent_tags):
        text = _HTML_WHITESPACE.sub(' ', text.strip(_HTML_SPACE))
        text = re.sub(r'(?<!\\)\|', r'\\|', text)
        return f' {text} |' + ' |' * (_colspan(el) - 1)

    convert_th = convert_td

    def convert_tr(self, el, text, parent_tags):
        cells = el.find_all(['td', 'th'], recursive=False)
        if not cells:
            return text
        row = '|' + text + '\n'
        table = el.find_parent('table')
        first_row = table.find('tr') is el if table else _prev_block_content_sibling(el) is None
        if not first_row:
            return row
        separators = [_cell_separator(cell) for cell in cells for _ in range(_colspan(cell))]
        separator = '| ' + ' | '.join(separators) + ' |\n'
        if (all(cell.name == 'th' for cell in cells) or el.parent.name == 'thead'
                or self.options['table_infer_header']):
            return row + separator
        return '|' + '  |' * len(separators) + '\n' + separator + row


def markdownify(html, **options):
    """Return the Markdown representation of an HTML string."""
    return MarkdownConverter(**options).convert(html)
