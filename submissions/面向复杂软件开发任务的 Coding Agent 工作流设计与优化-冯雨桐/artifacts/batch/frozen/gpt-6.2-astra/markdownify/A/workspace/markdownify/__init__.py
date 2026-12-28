"""Convert a BeautifulSoup tree or HTML document to Markdown."""

from functools import partial
import re
import textwrap

from bs4 import BeautifulSoup, Comment, Doctype, NavigableString, Tag

__version__ = '1.0.0'
ATX = 'atx'
ATX_CLOSED = 'atx_closed'
UNDERLINED = SETEXT = 'underlined'
SPACES = 'spaces'
BACKSLASH = 'backslash'
ASTERISK = '*'
UNDERSCORE = '_'
LSTRIP = 'lstrip'
RSTRIP = 'rstrip'
STRIP = 'strip'
STRIP_ONE = 'strip_one'

_BLOCKS = frozenset('address article aside blockquote caption dd div dl dt figcaption '
                    'figure footer form header hr li main nav ol p section table tbody '
                    'td tfoot th thead tr ul'.split())
_HEADING = re.compile(r'h(\d+)\Z')
_HTML_SPACE = ' \t\r\n\f'
_LINE_BREAK = re.compile(r'[ \t\f]*[\r\n][\r\n\t\f ]*')
_IGNORED = (Comment, Doctype)


def _todict(obj):
    return {key: getattr(obj, key) for key in dir(obj) if not key.startswith('_')}


def chomp(text):
    """Move a boundary space outside inline Markdown delimiters."""
    return (' ' if text.startswith(' ') else '',
            ' ' if text.endswith(' ') else '', text.strip())


def strip_pre(text):
    return re.sub(r'\A(?:[^\S\n]*\n)+|(?:[^\S\n]*\n)+[^\S\n]*\Z', '', text)


def strip1_pre(text):
    return re.sub(r'\A[^\S\n]*\n|[^\S\n]*\n[^\S\n]*\Z', '', text)


def should_remove_whitespace_inside(el):
    return isinstance(el, Tag) and (el.name in _BLOCKS or bool(_HEADING.fullmatch(el.name)))


def should_remove_whitespace_outside(el):
    return should_remove_whitespace_inside(el) or (isinstance(el, Tag) and el.name == 'pre')


def _is_block_content_element(el):
    return isinstance(el, Tag) or (isinstance(el, NavigableString)
                                   and not isinstance(el, _IGNORED)
                                   and bool(el.strip(_HTML_SPACE)))


def _prev_block_content_sibling(el):
    return next((node for node in el.previous_siblings if _is_block_content_element(node)), None)


def _next_block_content_sibling(el):
    return next((node for node in el.next_siblings if _is_block_content_element(node)), None)


def abstract_inline_conversion(markup_fn):
    def implementation(self, el, text, parent_tags):
        if '_noformat' in parent_tags:
            return text
        before, after, body = chomp(text)
        if not body:
            return ''
        opening = markup_fn(self)
        closing = re.sub(r'^<([\w:-]+)>$', r'</\1>', opening)
        return before + opening + body + closing + after
    return implementation


def _block(text):
    return '\n\n' + text + '\n\n'


def _title(title):
    return ' "' + title.replace('"', r'\"') + '"' if title else ''


def _span(cell):
    try:
        return min(1000, max(1, int(cell.get('colspan', 1))))
    except (TypeError, ValueError):
        return 1


def _tag_list(value):
    if isinstance(value, str):
        value = value.split(',')
    return [tag.strip().lower() for tag in value] if value is not None else None


class MarkdownConverter:
    """Configurable, reusable converter. Override convert_TAG to add a handler."""

    class DefaultOptions:
        strip = convert = None
        autolinks = True
        default_title = False
        heading_style = UNDERLINED
        bullets = '*+-'
        strong_em_symbol = ASTERISK
        sub_symbol = sup_symbol = ''
        newline_style = SPACES
        code_language = ''
        code_language_callback = None
        escape_asterisks = escape_underscores = True
        escape_misc = table_infer_header = wrap = False
        keep_inline_images_in = []
        wrap_width = 80
        strip_document = strip_pre = STRIP
        bs4_options = 'html.parser'

    class Options:
        """Subclasses may supply their own defaults here."""

    def __init__(self, **options):
        self.options = {**_todict(self.DefaultOptions), **_todict(self.Options), **options}
        opts = self.options
        if opts['strip'] is not None and opts['convert'] is not None:
            raise ValueError('strip and convert are mutually exclusive')
        for key in ('strip', 'convert', 'keep_inline_images_in'):
            opts[key] = _tag_list(opts[key])
        parser = opts['bs4_options']
        if isinstance(parser, dict):
            parser = {'features': 'html.parser', **parser}
        else:
            parser = {'features': parser or 'html.parser'}
        opts['bs4_options'] = parser
        for key in ('strip_document', 'strip_pre', 'heading_style', 'newline_style'):
            if isinstance(opts[key], str):
                opts[key] = opts[key].lower()
        symbol = opts['strong_em_symbol']
        opts['strong_em_symbol'] = {'asterisk': '*', 'underscore': '_'}.get(symbol.lower(), symbol)
        if not opts['bullets'] or any(not bullet for bullet in opts['bullets']):
            raise ValueError('bullets must contain at least one nonempty marker')
        if opts['wrap'] and opts['wrap_width'] <= 0:
            raise ValueError('wrap_width must be positive')
        self.convert_fn_cache = {}

    def parse(self, html):
        """Return the parsed DOM for inspection or modification before conversion."""
        return BeautifulSoup(html, **self.options['bs4_options'])

    def convert(self, html):
        return self.convert_soup(self.parse(html))

    def convert_soup(self, soup):
        return self.process_tag(soup, parent_tags=set())

    def process_element(self, node, parent_tags=None):
        if isinstance(node, _IGNORED):
            return ''
        if isinstance(node, NavigableString):
            return self.process_text(node, parent_tags or set())
        return self.process_tag(node, parent_tags or set())

    def process_tag(self, node, parent_tags=None):
        parents = parent_tags or set()
        context = parents | {node.name}
        if node.name in ('pre', 'code', 'kbd', 'samp'):
            context.add('_noformat')
        if node.name in ('td', 'th') or _HEADING.fullmatch(node.name):
            context.add('_inline')
        parts = []
        for child in node.children:
            piece = self.process_element(child, context)
            if not piece:
                continue
            # Neighbouring blocks share their separating blank line. Leave all
            # newlines inside each piece (especially fenced code) untouched.
            if parts and piece.startswith('\n') and 'pre' not in context:
                previous = parts[-1]
                overlap = min(len(previous) - len(previous.rstrip('\n')),
                              len(piece) - len(piece.lstrip('\n')))
                piece = piece[overlap:]
            if piece:
                parts.append(piece)
        text = ''.join(parts)
        handler = self.get_conv_fn_cached(node.name)
        return handler(node, text, parents) if handler else text

    def process_text(self, el, parent_tags=None):
        context = parent_tags or set()
        text = str(el)
        if 'pre' in context:
            return text
        if self.options['wrap']:
            text = re.sub(r'[ \t\r\n\f]+', ' ', text)
        else:
            text = re.sub(r'[ \t\f]+', ' ', _LINE_BREAK.sub('\n', text))
        previous = _prev_block_content_sibling(el)
        following = _next_block_content_sibling(el)
        trim_inside = should_remove_whitespace_inside(el.parent)
        if should_remove_whitespace_outside(previous) or (trim_inside and previous is None):
            text = text.lstrip(_HTML_SPACE)
        if should_remove_whitespace_outside(following) or (trim_inside and following is None):
            text = text.rstrip(_HTML_SPACE)
        return self.escape(text, context)

    def get_conv_fn_cached(self, tag_name):
        if tag_name not in self.convert_fn_cache:
            self.convert_fn_cache[tag_name] = self.get_conv_fn(tag_name)
        return self.convert_fn_cache[tag_name]

    def get_conv_fn(self, tag_name):
        tag = tag_name.lower()
        if tag != '[document]' and not self.should_convert_tag(tag):
            return None
        handler = getattr(self, 'convert_' + re.sub(r'\W', '_', tag), None)
        if handler is None:
            heading = _HEADING.fullmatch(tag)
            if heading:
                return partial(self.convert_hN, int(heading[1]))
        return handler

    def should_convert_tag(self, tag):
        exclude, include = self.options['strip'], self.options['convert']
        return (exclude is None or tag not in exclude) and (include is None or tag in include)

    def escape(self, text, parent_tags=None):
        if '_noformat' in (parent_tags or ()):
            return text
        if self.options['escape_misc']:
            text = re.sub(r'([\\<>\[\]`|~])', r'\\\1', text)
            text = re.sub(r'(?m)^(\s*)([#>+\-=])(?=\s|[#=\-]|$)', r'\1\\\2', text)
            text = re.sub(r'(?m)^(\s*\d+)([.)])(?=\s)', r'\1\\\2', text)
        if self.options['escape_asterisks']:
            text = text.replace('*', r'\*')
        if self.options['escape_underscores']:
            text = text.replace('_', r'\_')
        return text

    def convert__document_(self, el, text, parent_tags):
        policy = self.options['strip_document']
        if policy in (LSTRIP, STRIP):
            text = text.lstrip('\n')
        if policy in (RSTRIP, STRIP):
            text = text.rstrip('\n')
        if policy not in (LSTRIP, RSTRIP, STRIP, None):
            raise ValueError('unknown strip_document policy: %s' % policy)
        return text

    convert_b = convert_strong = abstract_inline_conversion(lambda self: self.options['strong_em_symbol'] * 2)
    convert_i = convert_em = abstract_inline_conversion(lambda self: self.options['strong_em_symbol'])
    convert_del = convert_s = convert_strike = abstract_inline_conversion(lambda self: '~~')
    convert_sub = abstract_inline_conversion(lambda self: self.options['sub_symbol'])
    convert_sup = abstract_inline_conversion(lambda self: self.options['sup_symbol'])
    convert_q = abstract_inline_conversion(lambda self: '"')

    def convert_a(self, el, text, parent_tags):
        before, after, body = chomp(text)
        url = el.get('href')
        if not url or not body or '_noformat' in parent_tags:
            return text
        title = el.get('title') or (url if self.options['default_title'] else '')
        if self.options['autolinks'] and not title and body == self.escape(url, parent_tags):
            return before + '<' + url + '>' + after
        return f'{before}[{body}]({url}{_title(title)}){after}'

    def convert_img(self, el, text, parent_tags):
        alt = el.get('alt', '')
        if '_inline' in parent_tags and not parent_tags.intersection(self.options['keep_inline_images_in'] or ()):
            return alt
        return f'![{alt}]({el.get("src", "")}{_title(el.get("title"))})'

    def convert_video(self, el, text, parent_tags):
        src = el.get('src')
        if not src:
            source = el.find('source', src=True)
            src = source.get('src') if source else None
        if not src or '_inline' in parent_tags:
            return text
        label = text.strip() or el.get('title', '')
        if el.get('poster'):
            label = f'![{label}]({el["poster"]})'
        return f'[{label}]({src}{_title(el.get("title"))})'

    def convert_br(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return ' '
        if 'pre' in parent_tags:
            return '\n'
        return '\\\n' if self.options['newline_style'] == BACKSLASH else '  \n'

    def convert_blockquote(self, el, text, parent_tags):
        text = text.strip()
        if '_inline' in parent_tags:
            return ' ' + ' '.join(text.split()) + ' '
        return _block('\n'.join('> ' + line for line in text.split('\n'))) if text else ''

    def convert_div(self, el, text, parent_tags):
        if '_inline' in parent_tags:
            return ' ' + text.strip() + ' '
        return _block(text.strip()) if text.strip() else ''

    convert_article = convert_section = convert_main = convert_div
    convert_aside = convert_header = convert_footer = convert_div
    convert_figure = convert_figcaption = convert_caption = convert_div
    convert_dl = convert_div

    def convert_p(self, el, text, parent_tags):
        if self.options['wrap'] and '_inline' not in parent_tags:
            # Wrap each hard-break-delimited segment independently.
            segments = re.split(r'( {2}\n|\\\n)', text.strip())
            for index in range(0, len(segments), 2):
                segments[index] = textwrap.fill(segments[index], self.options['wrap_width'],
                                                break_long_words=False, break_on_hyphens=False)
            text = ''.join(segments)
        return self.convert_div(el, text, parent_tags)

    def convert_hr(self, el, text, parent_tags):
        return _block('---')

    def underline(self, text, pad_char):
        text = text.strip()
        return _block(text + '\n' + pad_char * len(text)) if text else ''

    def convert_hN(self, n, el, text, parent_tags):
        text = re.sub(r'\s*\n\s*', ' ', text.strip())
        if not text or '_inline' in parent_tags:
            return text
        level = min(6, max(1, n))
        style = self.options['heading_style']
        if style in (UNDERLINED, 'setext') and level <= 2:
            return self.underline(text, '=' if level == 1 else '-')
        marker = '#' * level
        return _block(marker + ' ' + text + (' ' + marker if style == ATX_CLOSED else ''))

    def convert_code(self, el, text, parent_tags):
        if '_noformat' in parent_tags:
            return text
        before, after, body = chomp(text)
        if not body:
            return ''
        lengths = {len(run) for run in re.findall(r'`+', body)}
        length = 1
        while length in lengths:
            length += 1
        fence = '`' * length
        padding = ' ' if body.startswith('`') or body.endswith('`') else ''
        return before + fence + padding + body + padding + fence + after

    convert_kbd = convert_samp = convert_code

    def convert_pre(self, el, text, parent_tags):
        policy = self.options['strip_pre']
        if policy == STRIP:
            text = strip_pre(text)
        elif policy == STRIP_ONE:
            text = strip1_pre(text)
        elif policy is not None:
            raise ValueError('unknown strip_pre policy: %s' % policy)
        callback = self.options['code_language_callback']
        language = (callback(el) if callback else None) or self.options['code_language'] or ''
        longest = max((len(run) for run in re.findall(r'(?m)^ {0,3}(`+)', text)), default=0)
        fence = '`' * max(3, longest + 1)
        return _block(f'{fence}{language}\n{text}\n{fence}')

    def convert_script(self, el, text, parent_tags):
        return ''

    convert_style = convert_script

    def convert_list(self, el, text, parent_tags):
        body = text.strip('\n')
        if not body:
            return ''
        if 'li' in parent_tags:
            return '\n' + body + '\n'
        following = _next_block_content_sibling(el)
        ending = '\n\n' if should_remove_whitespace_outside(following) else '\n'
        return '\n\n' + body + ending

    convert_ul = convert_ol = convert_list

    def convert_li(self, el, text, parent_tags):
        if el.parent and el.parent.name == 'ol':
            try:
                start = int(el.parent.get('start', 1))
            except ValueError:
                start = 1
            index = sum(1 for _ in el.find_previous_siblings('li'))
            marker = f'{start + index}. '
        else:
            depth = sum(p.name == 'ul' for p in el.parents)
            bullets = self.options['bullets']
            marker = bullets[max(0, depth - 1) % len(bullets)] + ' '
        lines = text.strip().split('\n')
        indent = ' ' * len(marker)
        continuation = ''.join('\n' + (indent + line if line else '') for line in lines[1:])
        return marker + lines[0] + continuation + '\n'

    def convert_dt(self, el, text, parent_tags):
        term = ' '.join(text.split())
        return ' ' + term + ' ' if '_inline' in parent_tags else '\n\n' + term + '\n'

    def convert_dd(self, el, text, parent_tags):
        body = text.strip()
        if '_inline' in parent_tags:
            return ' ' + body + ' '
        return ':   ' + textwrap.indent(body, '    ').lstrip() + '\n'

    def convert_table(self, el, text, parent_tags):
        return _block(text.strip())

    def convert_td(self, el, text, parent_tags):
        body = re.sub(r'[ \t\r\n\f]+', ' ', text.strip())
        body = re.sub(r'(?<!\\)\|', r'\\|', body)
        return ' ' + body + ' |' + ' |' * (_span(el) - 1)

    convert_th = convert_td

    def convert_tr(self, el, text, parent_tags):
        row = '|' + text + '\n'
        table = el.find_parent('table')
        if table and table.find('tr') is not el:
            return row
        cells = el.find_all(['th', 'td'], recursive=False)
        alignment = {'left': ':---', 'center': ':---:', 'right': '---:'}
        markers = [alignment.get(cell.get('align', '').lower(), '---')
                   for cell in cells for _ in range(_span(cell))]
        separator = '|' + ''.join(f' {marker} |' for marker in markers) + '\n'
        if (cells and all(cell.name == 'th' for cell in cells)
                or el.find_parent('thead') or self.options['table_infer_header']):
            return row + separator
        return '|' + ' |' * len(markers) + '\n' + separator + row


def markdownify(html, **options):
    """Render HTML with a new converter configured from the supplied options."""
    return MarkdownConverter(**options).convert(html)
