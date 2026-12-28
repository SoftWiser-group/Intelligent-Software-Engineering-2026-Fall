"""Convert HTML documents or BeautifulSoup trees to Markdown."""

import re
import textwrap
from collections.abc import Mapping
from functools import partial

from bs4 import BeautifulSoup, Comment, Declaration, Doctype, NavigableString, Tag
from bs4 import ProcessingInstruction

ATX = "atx"
ATX_CLOSED = "atx_closed"
UNDERLINED = "underlined"
SETEXT = UNDERLINED
SPACES = "spaces"
BACKSLASH = "backslash"
ASTERISK = "*"
UNDERSCORE = "_"
LSTRIP = "lstrip"
RSTRIP = "rstrip"
STRIP = "strip"
STRIP_ONE = "strip_one"

__version__ = "1.0.0"

__all__ = [
    "ATX", "ATX_CLOSED", "UNDERLINED", "SETEXT", "SPACES", "BACKSLASH",
    "ASTERISK", "UNDERSCORE", "LSTRIP", "RSTRIP", "STRIP", "STRIP_ONE",
    "MarkdownConverter", "markdownify", "__version__",
]

_HEADING = re.compile(r"h([0-9]+)\Z")
_HTML_SPACE = " \t\r\n\f\v"
_LINE_WHITESPACE = re.compile(r"[ \t\f\v]*[\r\n][ \t\r\n\f\v]*")
_HORIZONTAL_WHITESPACE = re.compile(r"[ \t\f\v]+")
_LEADING_NEWLINES = re.compile(r"\A\n+")
_TRAILING_NEWLINES = re.compile(r"\n+\Z")
_BACKTICKS = re.compile(r"`+")
_IGNORABLE_NODES = (Comment, Doctype, Declaration, ProcessingInstruction)
_BLOCK_TAGS = {
    "address", "article", "aside", "blockquote", "caption", "dd", "div", "dl",
    "dt", "figure", "figcaption", "footer", "header", "hr", "li", "main", "nav",
    "ol", "p", "section", "table", "tbody", "td", "tfoot", "th", "thead", "tr",
    "ul",
}


def _todict(obj):
    """Take a shallow snapshot of an option object's public attributes."""
    return {name: getattr(obj, name) for name in dir(obj) if not name.startswith("_")}


def chomp(text):
    """Return one surrounding space per occupied boundary and the inner text."""
    prefix = " " if text[:1].isspace() else ""
    suffix = " " if text[-1:].isspace() else ""
    return prefix, suffix, text.strip()


def strip_pre(text):
    """Remove surrounding blank lines and trailing whitespace, keeping indentation."""
    return re.sub(r"\A(?:[^\S\r\n]*\r?\n)+", "", text).rstrip(_HTML_SPACE)


def strip1_pre(text):
    """Remove one newline from each end of a code block, when present."""
    text = re.sub(r"\A(?:\r\n|\r|\n)", "", text)
    return re.sub(r"(?:\r\n|\r|\n)\Z", "", text)


def should_remove_whitespace_inside(el):
    """Whether a tag has insignificant whitespace at its inner boundaries."""
    return isinstance(el, Tag) and (el.name in _BLOCK_TAGS or bool(_HEADING.fullmatch(el.name)))


def should_remove_whitespace_outside(el):
    """Whether whitespace adjacent to this tag is insignificant."""
    return should_remove_whitespace_inside(el) or (isinstance(el, Tag) and el.name == "pre")


def _is_block_content_element(el):
    return isinstance(el, Tag) or (
        isinstance(el, NavigableString)
        and not isinstance(el, _IGNORABLE_NODES)
        and bool(el.strip())
    )


def _prev_block_content_sibling(el):
    sibling = el.previous_sibling
    while sibling is not None and not _is_block_content_element(sibling):
        sibling = sibling.previous_sibling
    return sibling


def _next_block_content_sibling(el):
    sibling = el.next_sibling
    while sibling is not None and not _is_block_content_element(sibling):
        sibling = sibling.next_sibling
    return sibling


def abstract_inline_conversion(markup_fn):
    """Build a tag handler that places markup inside the text's outer spaces."""
    def implementation(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        markup_prefix = markup_fn(self)
        if not markup_prefix:
            return text
        prefix, suffix, text = chomp(text)
        if not text:
            return ""
        tag = re.fullmatch(r"<([\w:-]+)(?:\s+[^<>]*)?>", markup_prefix)
        markup_suffix = f"</{tag[1]}>" if tag else markup_prefix
        return prefix + markup_prefix + text + markup_suffix + suffix

    return implementation


def _tag_names(names):
    if isinstance(names, str):
        names = names.split(",")
    return frozenset(name.strip().lower() for name in names or ())


def _as_inline(text):
    return re.sub(r"\s*\n\s*", " ", text.strip())


def _join_blocks(parts):
    """Share overlapping newline padding at the boundary between two tags."""
    output = []
    for part in parts:
        if not part:
            continue
        if output and part.startswith("\n") and output[-1].endswith("\n"):
            leading = _LEADING_NEWLINES.match(part).end()
            trailing = len(_TRAILING_NEWLINES.search(output[-1])[0])
            part = part[min(leading, trailing):]
        if part:
            output.append(part)
    return "".join(output)


def _link_destination(url):
    if any(character.isspace() for character in url) or "<" in url or ">" in url:
        url = url.replace("\\", r"\\").replace("<", r"\<").replace(">", r"\>")
        return f"<{url}>"
    # Balanced parentheses are valid in a bare Markdown destination.
    depth = 0
    for character in url:
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth < 0:
                break
    if depth:
        return url.replace("(", r"\(").replace(")", r"\)")
    return url


def _link_title(title):
    if not title:
        return ""
    title = _as_inline(title).replace("\\", r"\\").replace('"', r'\"')
    return f' "{title}"'


def _integer_attribute(el, name, default):
    try:
        return int(el.get(name, default))
    except (TypeError, ValueError):
        return default


def _colspan(el):
    return min(1000, max(1, _integer_attribute(el, "colspan", 1)))


def _table_alignment(el):
    style = el.get("style", "")
    declarations = re.findall(r"(?:^|;)\s*text-align\s*:\s*(left|center|right)\b", style, re.I)
    if declarations:
        return declarations[-1].lower()
    return (el.get("align") or "").strip().lower()


def _indent_item(text, marker):
    lines = text.strip().split("\n")
    indentation = " " * len(marker)
    first = marker + lines[0] if lines[0] else marker.rstrip()
    return "\n".join([first] + [indentation + line if line else "" for line in lines[1:]])


class MarkdownConverter:
    """Render HTML using configurable options and overridable ``convert_*`` methods."""

    class DefaultOptions:
        strip = None
        convert = None
        autolinks = True
        default_title = False
        heading_style = UNDERLINED
        bullets = "*+-"
        strong_em_symbol = ASTERISK
        sub_symbol = ""
        sup_symbol = ""
        newline_style = SPACES
        code_language = ""
        code_language_callback = None
        escape_asterisks = True
        escape_underscores = True
        escape_misc = False
        keep_inline_images_in = []
        table_infer_header = False
        wrap = False
        wrap_width = 80
        strip_document = STRIP
        strip_pre = STRIP
        bs4_options = "html.parser"

    class Options:
        """Subclass this option namespace or define one on a custom converter."""

    def __init__(self, **options):
        self.options = _todict(self.DefaultOptions)
        self.options["keep_inline_images_in"] = list(self.options["keep_inline_images_in"])
        for converter_class in reversed(type(self).__mro__):
            custom = vars(converter_class).get("Options")
            if custom is not None:
                self.options.update(_todict(custom))
        self.options.update(options)

        if self.options["strip"] is not None and self.options["convert"] is not None:
            raise ValueError("You may specify either strip or convert, but not both.")
        parser = self.options["bs4_options"]
        if isinstance(parser, Mapping):
            parser = dict(parser)
        else:
            parser = {"features": parser}
        self.options["bs4_options"] = parser
        self.convert_fn_cache = {}

    def convert(self, html):
        """Parse an HTML string and return its Markdown representation."""
        soup = BeautifulSoup(html, **self.options["bs4_options"])
        return self.convert_soup(soup)

    def convert_soup(self, soup):
        """Render an existing BeautifulSoup tree without modifying it."""
        text = self.process_tag(soup, set())
        if soup.name != "[document]":
            return self.convert__document_(soup, text, set())
        return text

    def process_element(self, node, parent_tags):
        if isinstance(node, NavigableString):
            return self.process_text(node, parent_tags)
        return self.process_tag(node, parent_tags)

    def process_tag(self, node, parent_tags):
        """Render a tag's children, then pass their Markdown to the tag handler."""
        handler = self.get_conv_fn_cached(node.name)
        children_tags = parent_tags | {node.name}
        if handler is not None:
            if _HEADING.fullmatch(node.name) or node.name in {"td", "th"}:
                children_tags.add("_inline")
            if node.name in {"pre", "code", "kbd", "samp", "tt"}:
                children_tags.add("_noformat")
            if node.name == "pre":
                children_tags.add("_pre")
            if node.name == "a" and node.get("href"):
                children_tags.add("_link_label")

        parts = (
            self.process_element(child, children_tags)
            for child in node.children
            if not isinstance(child, _IGNORABLE_NODES)
        )
        text = "".join(parts) if "_pre" in children_tags else _join_blocks(parts)
        return handler(node, text, parent_tags) if handler is not None else text

    def process_text(self, el, parent_tags):
        if isinstance(el, _IGNORABLE_NODES):
            return ""
        text = str(el)
        if "_noformat" in parent_tags:
            return text

        newline = " " if self.options["wrap"] else "\n"
        text = _LINE_WHITESPACE.sub(newline, text)
        text = _HORIZONTAL_WHITESPACE.sub(" ", text)
        if text and (text[0] in _HTML_SPACE or text[-1] in _HTML_SPACE):
            previous = _prev_block_content_sibling(el) if text[0] in _HTML_SPACE else None
            following = _next_block_content_sibling(el) if text[-1] in _HTML_SPACE else None
            inside_block = should_remove_whitespace_inside(el.parent)
            if should_remove_whitespace_outside(previous) or (inside_block and previous is None):
                text = text.lstrip(_HTML_SPACE)
            if should_remove_whitespace_outside(following) or (inside_block and following is None):
                text = text.rstrip(_HTML_SPACE)
        return self.escape(text, parent_tags)

    def get_conv_fn_cached(self, tag_name):
        if tag_name not in self.convert_fn_cache:
            self.convert_fn_cache[tag_name] = self.get_conv_fn(tag_name)
        return self.convert_fn_cache[tag_name]

    def get_conv_fn(self, tag_name):
        tag_name = tag_name.lower()
        if tag_name == "[document]":
            return self.convert__document_
        if not self.should_convert_tag(tag_name):
            return None
        method_name = re.sub(r"[^\w]", "_", tag_name)
        handler = getattr(self, f"convert_{method_name}", None)
        if callable(handler):
            return handler
        heading = _HEADING.fullmatch(tag_name)
        if heading:
            digits = heading[1].lstrip("0")
            level = int(digits or "0") if len(digits) < 4300 else 6
            return partial(self.convert_hN, level)
        return None

    def should_convert_tag(self, tag):
        tag = tag.lower()
        if self.options["strip"] is not None:
            return tag not in _tag_names(self.options["strip"])
        if self.options["convert"] is not None:
            return tag in _tag_names(self.options["convert"])
        return True

    def escape(self, text, parent_tags=None):
        if parent_tags and "_noformat" in parent_tags:
            return text
        if self.options["escape_misc"]:
            text = re.sub(r"([\\&<>\[\]~`#=+|!-])", r"\\\1", text)
            text = re.sub(r"(?m)^(\s*\d+)([.)])(?=\s|$)", r"\1\\\2", text)
        elif parent_tags and "_link_label" in parent_tags:
            text = re.sub(r"([\\\[\]])", r"\\\1", text)
        if self.options["escape_asterisks"]:
            text = text.replace("*", r"\*")
        if self.options["escape_underscores"]:
            text = text.replace("_", r"\_")
        return text

    def convert__document_(self, el, text, parent_tags):
        policy = str(self.options["strip_document"]).lower()
        if policy in (LSTRIP, STRIP):
            text = text.lstrip()
        if policy in (RSTRIP, STRIP):
            text = text.rstrip()
        return text

    def convert_a(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        prefix, suffix, label = chomp(text)
        if not label:
            return ""
        href = el.get("href")
        if not href:
            return text
        title = el.get("title")
        if self.options["default_title"] and not title:
            title = href
        if (self.options["autolinks"] and not title
                and label == self.escape(href, parent_tags | {"_link_label"})
                and not re.search(r"[\s<>]", href)):
            return f"{prefix}<{href}>{suffix}"
        return f"{prefix}[{label}]({_link_destination(href)}{_link_title(title)}){suffix}"

    def _emphasis_symbol(self):
        symbol = self.options["strong_em_symbol"]
        return {"asterisk": ASTERISK, "underscore": UNDERSCORE}.get(symbol.lower(), symbol)

    convert_b = abstract_inline_conversion(lambda self: self._emphasis_symbol() * 2)
    convert_strong = convert_b
    convert_em = abstract_inline_conversion(lambda self: self._emphasis_symbol())
    convert_i = convert_em
    convert_del = abstract_inline_conversion(lambda self: "~~")
    convert_s = convert_del
    convert_strike = convert_del
    convert_q = abstract_inline_conversion(lambda self: '"')
    convert_sub = abstract_inline_conversion(lambda self: self.options["sub_symbol"])
    convert_sup = abstract_inline_conversion(lambda self: self.options["sup_symbol"])

    def _media_is_inline(self, parent_tags):
        allowed = _tag_names(self.options["keep_inline_images_in"])
        return "_inline" in parent_tags and parent_tags.isdisjoint(allowed)

    def convert_img(self, el, text, parent_tags):
        alt = el.get("alt") or ""
        if "_noformat" in parent_tags:
            return alt
        alt = self.escape(_as_inline(alt), parent_tags)
        if self._media_is_inline(parent_tags):
            return alt
        src = _link_destination(el.get("src") or "")
        title = _link_title(el.get("title"))
        return f"![{alt}]({src}{title})"

    def convert_video(self, el, text, parent_tags):
        label = text.strip() or self.escape(el.get("alt") or "", parent_tags)
        if "_noformat" in parent_tags or self._media_is_inline(parent_tags):
            return label
        src = el.get("src")
        if not src:
            source = el.find("source", src=True)
            src = source.get("src") if source is not None else None
        poster = el.get("poster")
        if poster:
            label = f"![{label}]({_link_destination(poster)})"
        if src:
            return f"[{label}]({_link_destination(src)})"
        return label

    def underline(self, text, pad_char):
        text = text.strip()
        return f"{text}\n{pad_char * len(text)}" if text else ""

    def convert_hN(self, n, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        text = _as_inline(text)
        if not text or "_inline" in parent_tags:
            return text
        n = max(1, min(6, n))
        style = self.options["heading_style"].lower()
        if style in (UNDERLINED, "setext") and n <= 2:
            heading = self.underline(text, "=" if n == 1 else "-")
        else:
            hashes = "#" * n
            heading = f"{hashes} {text}"
            if style == ATX_CLOSED:
                heading += f" {hashes}"
        return f"\n\n{heading}\n\n"

    def _convert_text_block(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return f"\n{_as_inline(text)}\n"
        text = text.strip()
        if self.options["wrap"] and text and not any(
            should_remove_whitespace_outside(child) for child in el.descendants
        ):
            wrapper = textwrap.TextWrapper(
                width=self.options["wrap_width"],
                break_long_words=False,
                break_on_hyphens=False,
            )
            lines = []
            for line in text.split("\n"):
                body = line.rstrip(" ")
                lines.append(wrapper.fill(body) + line[len(body):])
            text = "\n".join(lines)
        return f"\n\n{text}\n\n" if text else ""

    def convert_p(self, el, text, parent_tags):
        return self._convert_text_block(el, text, parent_tags)

    def convert_div(self, el, text, parent_tags):
        return self._convert_text_block(el, text, parent_tags)

    convert_address = convert_article = convert_aside = convert_div
    convert_figure = convert_footer = convert_header = convert_div
    convert_main = convert_nav = convert_section = convert_div

    def convert_blockquote(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return f"\n{_as_inline(text)}\n"
        text = text.strip()
        if not text:
            return ""
        quoted = "\n".join(f"> {line}" for line in text.split("\n"))
        return f"\n\n{quoted}\n\n"

    def convert_br(self, el, text, parent_tags):
        if "_pre" in parent_tags:
            return "\n"
        if "_inline" in parent_tags or "_noformat" in parent_tags:
            return " "
        return "\\\n" if self.options["newline_style"].lower() == BACKSLASH else "  \n"

    def convert_hr(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return " "
        return "\n\n---\n\n"

    def convert_code(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        prefix, suffix, code = chomp(text)
        if not code:
            return ""
        runs = {len(run[0]) for run in _BACKTICKS.finditer(code)}
        fence_size = 1
        while fence_size in runs:
            fence_size += 1
        fence = "`" * fence_size
        padding = " " if code.startswith("`") or code.endswith("`") else ""
        return f"{prefix}{fence}{padding}{code}{padding}{fence}{suffix}"

    convert_kbd = convert_samp = convert_tt = convert_code

    def convert_pre(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return self.convert_code(el, _as_inline(text), parent_tags)
        policy = str(self.options["strip_pre"]).lower()
        if policy == STRIP:
            text = strip_pre(text)
        elif policy == STRIP_ONE:
            text = strip1_pre(text)
        if not text:
            return ""
        language = self.options["code_language"] or ""
        callback = self.options["code_language_callback"]
        if callback is not None:
            detected = callback(el)
            if detected is not None:
                language = detected
        longest_run = max((len(run[0]) for run in _BACKTICKS.finditer(text)), default=0)
        fence = "`" * max(3, longest_run + 1)
        if "`" in language:
            fence = "~" * max(3, 1 + max(map(len, re.findall(r"~+", text)), default=0))
        return f"\n\n{fence}{language}\n{text}\n{fence}\n\n"

    def convert_list(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return f"\n{_as_inline(text)}\n"
        text = text.strip()
        if not text:
            return ""
        nested = "li" in parent_tags
        leading = "\n" if nested else "\n\n"
        trailing = "\n\n" if _next_block_content_sibling(el) is not None else "\n"
        return leading + text + trailing

    def convert_ul(self, el, text, parent_tags):
        return self.convert_list(el, text, parent_tags)

    def convert_ol(self, el, text, parent_tags):
        return self.convert_list(el, text, parent_tags)

    def convert_li(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return f"{_as_inline(text)}\n"
        parent = el.parent
        if parent is not None and parent.name == "ol":
            start = _integer_attribute(parent, "start", 1)
            previous = el.find_previous_siblings("li")
            number = _integer_attribute(el, "value", None)
            if number is None:
                number = start + len(previous)
                for distance, sibling in enumerate(previous, 1):
                    value = _integer_attribute(sibling, "value", None)
                    if value is not None:
                        number = value + distance
                        break
            marker = f"{number}. "
        else:
            depth = len(el.find_parents("ul"))
            bullets = self.options["bullets"] or ASTERISK
            marker = f"{bullets[max(0, depth - 1) % len(bullets)]} "
        return _indent_item(text, marker) + "\n"

    def convert_dl(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return f"\n{_as_inline(text)}\n"
        text = text.strip()
        return f"\n\n{text}\n\n" if text else ""

    def convert_dt(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        text = _as_inline(text)
        if "_inline" in parent_tags:
            return f"{text}\n"
        return f"\n\n{text}\n" if text else "\n\n"

    def convert_dd(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return f"{_as_inline(text)}\n"
        return f"\n{_indent_item(text, ':   ')}\n" if text.strip() else "\n"

    def convert_table(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return f"\n{_as_inline(text)}\n"
        text = text.strip()
        return f"\n\n{text}\n\n" if text else ""

    def convert_caption(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return f"\n{_as_inline(text)}\n"
        text = text.strip()
        return f"\n\n{text}\n\n" if text else ""

    convert_figcaption = convert_caption

    def convert_td(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        text = _as_inline(text)
        if "_inline" in parent_tags:
            return f"{text}\n"
        text = re.sub(
            r"(\\*)\|",
            lambda match: match[0] if len(match[1]) % 2 else match[1] + r"\|",
            text,
        )
        return f" {text}" + " |" * _colspan(el)

    convert_th = convert_td

    def convert_tr(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        if "_inline" in parent_tags:
            return f"{_as_inline(text)}\n"
        cells = el.find_all(["td", "th"], recursive=False)
        if not cells:
            return text
        row = f"|{text.rstrip()}\n"
        table = el.find_parent("table")
        if table is not None:
            first_row = table.find("tr")
        else:
            first_row = el.find_previous_sibling("tr") is None and el
        if first_row is not el:
            return row

        alignments = {"left": ":---", "center": ":---:", "right": "---:"}
        row_alignment = _table_alignment(el)
        separators = []
        for cell in cells:
            separator = alignments.get(_table_alignment(cell) or row_alignment, "---")
            separators.extend([separator] * _colspan(cell))
        divider = "| " + " | ".join(separators) + " |\n"
        explicit_header = (el.parent is not None and el.parent.name == "thead") or all(
            cell.name == "th" for cell in cells
        )
        if explicit_header or self.options["table_infer_header"]:
            return row + divider
        empty_header = "| " + " | ".join([""] * len(separators)) + " |\n"
        return empty_header + divider + row

    def convert_script(self, el, text, parent_tags):
        return ""

    convert_style = convert_script


def markdownify(html, **options):
    """Convert an HTML string to Markdown with the given conversion options."""
    return MarkdownConverter(**options).convert(html)
