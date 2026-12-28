"""Convert HTML to Markdown.

This module provides the :func:`markdownify` convenience function and the
:class:`MarkdownConverter` class.  The converter is deliberately small and
hackable: every HTML tag is handled by a ``convert_<tag>`` method which can be
overridden in a subclass.
"""

from __future__ import annotations

import re
import textwrap
from argparse import ArgumentParser
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple, Union

from bs4 import BeautifulSoup
from bs4 import Comment, CData, Declaration, Doctype, NavigableString
from bs4 import ProcessingInstruction, Tag

__version__ = "1.1.0"


# ---------------------------------------------------------------------------
# Public constants
# ---------------------------------------------------------------------------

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


# Tags whose boundary whitespace is insignificant for block rendering.
_WHITESPACE_INSIDE_TAGS = {
    "address",
    "article",
    "aside",
    "blockquote",
    "dd",
    "details",
    "div",
    "dl",
    "dt",
    "figcaption",
    "figure",
    "footer",
    "form",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "hgroup",
    "li",
    "main",
    "nav",
    "ol",
    "p",
    "section",
    "summary",
    "table",
    "tbody",
    "td",
    "tfoot",
    "th",
    "thead",
    "tr",
    "ul",
}

# Tags which switch off Markdown escaping/formatting for their children.
_PREFORMATTED_TAGS = {"pre", "code", "script", "style", "textarea"}

# Tags in which block-level constructs are reduced to inline text.
_INLINE_CONTEXT_TAGS = {"td", "th"}

_PARAGRAPH_LEVEL_TAGS = {
    "address",
    "article",
    "aside",
    "blockquote",
    "details",
    "div",
    "dl",
    "fieldset",
    "figcaption",
    "figure",
    "footer",
    "form",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "hgroup",
    "hr",
    "main",
    "nav",
    "ol",
    "p",
    "pre",
    "section",
    "table",
    "ul",
}

_IGNORED_NODES = (Comment, Doctype, Declaration, ProcessingInstruction)


# ---------------------------------------------------------------------------
# Small public helpers
# ---------------------------------------------------------------------------


def _todict(obj: object) -> Dict[str, object]:
    """Return a shallow dictionary of the public attributes of *obj*."""

    return {name: getattr(obj, name) for name in dir(obj) if not name.startswith("_")}


def chomp(text: str) -> Tuple[str, str, str]:
    """Split leading/trailing spaces from *text*.

    The returned tuple is ``(prefix, suffix, stripped_text)``.  Inline
    converters use it so that neighbouring text keeps the spaces which belong
    to it.
    """

    if not text:
        return ("", "", "")
    prefix = " " if text[0] == " " else ""
    suffix = " " if text[-1] == " " else ""
    return (prefix, suffix, text.strip())


def abstract_inline_conversion(markup_fn: Callable[["MarkdownConverter"], str]):
    """Create an inline conversion function from a markup-producing callable.

    ``markup_fn`` is called with the converter instance and returns the
    opening markup (for example ``**``).  Tag-shaped markup such as
    ``<strong>`` is automatically closed with the matching closing tag.
    """

    def implementation(self, el, text, parent_tags):
        markup_prefix = markup_fn(self)
        if markup_prefix.startswith("<") and markup_prefix.endswith(">"):
            markup_suffix = "</" + markup_prefix[1:]
        else:
            markup_suffix = markup_prefix

        if "_noformat" in parent_tags:
            return text

        prefix, suffix, text = chomp(text)
        if not text:
            return ""

        if not markup_prefix:
            return prefix + text + suffix

        return prefix + markup_prefix + text + markup_suffix + suffix

    return implementation


def _normalize_tag_name(name: Optional[str]) -> Optional[str]:
    """Map an HTML tag name to the suffix of its ``convert_*`` method."""

    if not name:
        return name
    if name == "[document]":
        return "_document_"
    # Custom elements use a hyphen, which is not valid in a Python method
    # name.  Colons (from namespaced tags) are treated likewise.
    return name.replace("-", "_").replace(":", "_")


def strip_pre(text: str) -> str:
    """Remove leading/trailing blank lines from a ``<pre>`` payload."""

    text = re.sub(r"^\s*\n", "", text)
    text = re.sub(r"[ \t]*\n\s*$", "", text)
    return text


def strip1_pre(text: str) -> str:
    """Remove a single leading and trailing line break."""

    if text.startswith("\n"):
        text = text[1:]
    if text.endswith("\n"):
        text = text[:-1]
    return text


def should_remove_whitespace_inside(el) -> bool:
    """Whether whitespace at the boundaries of *el* is insignificant."""

    if not isinstance(el, Tag):
        return False
    return el.name in _WHITESPACE_INSIDE_TAGS


def should_remove_whitespace_outside(el) -> bool:
    """Whether whitespace adjacent to *el* should be dropped.

    This extends :func:`should_remove_whitespace_inside` with ``<pre>``,
    because whitespace next to a preformatted block is structural rather than
    part of the surrounding prose.
    """

    if should_remove_whitespace_inside(el):
        return True
    return isinstance(el, Tag) and el.name == "pre"


def _is_block_content_element(el) -> bool:
    """Return ``True`` for tags and non-blank text nodes.

    Comments, doctypes and whitespace-only strings are not content.
    """

    if isinstance(el, Tag):
        return True
    if isinstance(el, _IGNORED_NODES):
        return False
    if isinstance(el, NavigableString):
        return bool(str(el).strip())
    return False


def _prev_block_content_sibling(el):
    """Find the nearest meaningful previous sibling of *el*."""

    if el is None:
        return None
    sibling = getattr(el, "previous_sibling", None)
    while sibling is not None:
        if _is_block_content_element(sibling):
            return sibling
        sibling = sibling.previous_sibling
    return None


def _next_block_content_sibling(el):
    """Find the nearest meaningful next sibling of *el*."""

    if el is None:
        return None
    sibling = getattr(el, "next_sibling", None)
    while sibling is not None:
        if _is_block_content_element(sibling):
            return sibling
        sibling = sibling.next_sibling
    return None


def _is_fence_line(line: str) -> bool:
    """Whether *line* starts a fenced code block, ignoring block wrappers."""

    stripped = line.lstrip()
    while stripped.startswith(">"):
        stripped = stripped[1:].lstrip()
    match = re.match(r"(?:[*+-]|\d+\.)\s+", stripped)
    if match:
        stripped = stripped[match.end() :].lstrip()
    return stripped.startswith("```") or stripped.startswith("~~~")


def _collapse_blank_lines(text: str) -> str:
    """Collapse internal runs of blank lines outside fenced code blocks.

    Block converters intentionally surround their output with blank lines.
    When two block elements are adjacent those boundaries can meet and produce
    more than one empty line.  Markdown only needs one between elements.
    Leading/trailing document whitespace and fenced code are left untouched.
    """

    if "\n\n\n" not in text:
        return text

    lines = text.split("\n")
    result: List[str] = []
    in_fence = False
    index = 0

    while index < len(lines):
        line = lines[index]
        stripped = line.lstrip()
        if _is_fence_line(line):
            in_fence = not in_fence
            result.append(line)
            index += 1
            continue

        if in_fence or line:
            result.append(line)
            index += 1
            continue

        # A run of empty lines outside a fence.  Preserve runs at the
        # document edges, but collapse internal runs to one empty line.
        run_end = index
        while run_end < len(lines) and not lines[run_end]:
            run_end += 1

        if index == 0 or run_end == len(lines):
            result.extend(lines[index:run_end])
        else:
            result.append("")
        index = run_end

    return "\n".join(result)



# ---------------------------------------------------------------------------
# Converter
# ---------------------------------------------------------------------------


class MarkdownConverter:
    """Convert a BeautifulSoup tree (or an HTML string) to Markdown."""

    class DefaultOptions:
        autolinks = True
        bullets = "*+-"
        bs4_options = "html.parser"
        code_language = ""
        code_language_callback = None
        convert = None
        default_title = False
        escape_asterisks = True
        escape_misc = False
        escape_underscores = True
        heading_style = UNDERLINED
        keep_inline_images_in: List[str] = []
        newline_style = SPACES
        strip = None
        strip_document = STRIP
        strip_pre = STRIP
        strong_em_symbol = ASTERISK
        sub_symbol = ""
        sup_symbol = ""
        table_infer_header = False
        wrap = False
        wrap_width = 80

    def __init__(self, **options):
        self.options = _todict(self.DefaultOptions)
        self.options.update(options)

        # A caller may pass a single tag as a string.
        for key in ("strip", "convert"):
            value = self.options.get(key)
            if isinstance(value, str):
                value = [value]
            elif value is not None:
                value = list(value)
            self.options[key] = value

        if self.options.get("strip") and self.options.get("convert"):
            raise ValueError("Only one of strip and convert options can be set.")

        if self.options.get("strip_document") not in (LSTRIP, RSTRIP, STRIP, None):
            raise ValueError(
                "strip_document must be one of LSTRIP, RSTRIP, STRIP or None"
            )
        if self.options.get("strip_pre") not in (STRIP, STRIP_ONE, None):
            raise ValueError("strip_pre must be one of STRIP, STRIP_ONE or None")

        # Accept the symbolic option values as well as the actual constants.
        heading_style = self.options.get("heading_style")
        if isinstance(heading_style, str):
            heading_style = heading_style.lower()
            if heading_style == "setext":
                heading_style = UNDERLINED
            self.options["heading_style"] = heading_style

        newline_style = self.options.get("newline_style")
        if isinstance(newline_style, str):
            self.options["newline_style"] = newline_style.lower()

        strong_em_symbol = self.options.get("strong_em_symbol")
        if isinstance(strong_em_symbol, str):
            upper = strong_em_symbol.upper()
            if upper == "ASTERISK":
                strong_em_symbol = ASTERISK
            elif upper == "UNDERSCORE":
                strong_em_symbol = UNDERSCORE
            self.options["strong_em_symbol"] = strong_em_symbol

        keep_inline = self.options.get("keep_inline_images_in")
        if isinstance(keep_inline, str):
            keep_inline = [keep_inline]
        self.options["keep_inline_images_in"] = list(keep_inline or [])

        bs4_options = self.options.get("bs4_options")
        if bs4_options is None:
            bs4_options = "html.parser"
        if isinstance(bs4_options, str):
            bs4_options = {"features": bs4_options}
        self.options["bs4_options"] = bs4_options

        self.convert_fn_cache: Dict[str, Optional[Callable]] = {}

    # -- parsing ---------------------------------------------------------

    def convert(self, html: str) -> str:
        """Convert an HTML string to Markdown."""

        soup = BeautifulSoup(html, **self.options["bs4_options"])
        return self.convert_soup(soup)

    def convert_soup(self, soup: BeautifulSoup) -> str:
        """Convert an already parsed BeautifulSoup object to Markdown."""

        text = self.process_tag(soup, parent_tags=set())
        return _collapse_blank_lines(text)

    # -- tree traversal --------------------------------------------------

    def process_element(self, node, parent_tags: Set[str]) -> str:
        """Dispatch a DOM node to the text or tag processor."""

        if isinstance(node, _IGNORED_NODES):
            return ""
        if isinstance(node, NavigableString):
            return self.process_text(node, parent_tags)
        return self.process_tag(node, parent_tags)

    def process_tag(self, node, parent_tags: Set[str]) -> str:
        """Convert *node* and all of its children."""

        if isinstance(node, _IGNORED_NODES):
            return ""

        tag_name = getattr(node, "name", None)
        normalized_name = _normalize_tag_name(tag_name)
        added: List[str] = []

        def add_marker(marker: str) -> None:
            if marker and marker not in parent_tags:
                parent_tags.add(marker)
                added.append(marker)

        # Ancestors are visible to process_text while the children are being
        # rendered.  ``_noformat`` keeps code/pre content verbatim, while
        # ``_inline`` tells block converters that they are inside a table cell.
        add_marker(normalized_name)
        if normalized_name in _PREFORMATTED_TAGS:
            add_marker("_noformat")
        if normalized_name in _INLINE_CONTEXT_TAGS:
            add_marker("_inline")

        try:
            parts: List[str] = []
            for child in node.children:
                if isinstance(child, _IGNORED_NODES):
                    continue
                if (
                    isinstance(child, NavigableString)
                    and should_remove_whitespace_inside(node)
                    and not str(child).strip()
                ):
                    continue
                parts.append(self.process_element(child, parent_tags))
            text = "".join(parts)

            convert_fn = self.get_conv_fn_cached(tag_name)
            if convert_fn is None:
                return text
            return convert_fn(node, text, parent_tags)
        finally:
            for marker in reversed(added):
                parent_tags.discard(marker)

    def process_text(self, el: NavigableString, parent_tags: Set[str]) -> str:
        """Normalise, escape and return a text node."""

        text = str(el)

        # Code, pre and similar regions are intentionally verbatim.
        if "_noformat" in parent_tags or "pre" in parent_tags:
            return text

        if self.options.get("wrap"):
            text = re.sub(r"\s+", " ", text)
            try:
                width = int(self.options.get("wrap_width") or 80)
            except (TypeError, ValueError):
                width = 80
            if width > 0 and len(text) > width:
                text = textwrap.fill(text, width=width)
        else:
            text = re.sub(r"[ \t]+", " ", text)
            text = re.sub(r" *\n *", "\n", text)
            text = re.sub(r"\n+", "\n", text)

        text = self.escape(text, parent_tags)

        # Drop insignificant boundary whitespace.  Looking past comments and
        # empty text nodes avoids leaving a stray space around a block.
        if not text.strip():
            if should_remove_whitespace_inside(el.parent):
                return ""
            prev_sibling = _prev_block_content_sibling(el)
            next_sibling = _next_block_content_sibling(el)
            if should_remove_whitespace_outside(
                prev_sibling
            ) or should_remove_whitespace_outside(next_sibling):
                return ""
            return text

        if text.startswith(" "):
            if should_remove_whitespace_outside(_prev_block_content_sibling(el)):
                text = text[1:]
        if text.endswith(" "):
            if should_remove_whitespace_outside(_next_block_content_sibling(el)):
                text = text[:-1]
        return text

    # -- converter lookup ------------------------------------------------

    def get_conv_fn_cached(self, tag_name: str):
        """Return (and cache) the conversion function for *tag_name*."""

        try:
            return self.convert_fn_cache[tag_name]
        except KeyError:
            convert_fn = self.get_conv_fn(tag_name)
            self.convert_fn_cache[tag_name] = convert_fn
            return convert_fn

    def get_conv_fn(self, tag_name: str):
        """Resolve the handler for *tag_name*, honouring strip/convert."""

        if tag_name == "[document]":
            return self.convert__document_

        normalized_name = _normalize_tag_name(tag_name)
        if normalized_name is None:
            return None

        if not self.should_convert_tag(tag_name):
            return None

        convert_fn = getattr(self, "convert_%s" % normalized_name, None)
        if convert_fn is not None:
            return convert_fn

        match = re.fullmatch(r"h(\d+)", normalized_name)
        if match:
            level = int(match.group(1))
            return lambda el, text, parent_tags: self.convert_hN(
                level, el, text, parent_tags
            )
        return None

    def should_convert_tag(self, tag: str) -> bool:
        """Return whether *tag* should be converted according to options."""

        if not tag:
            return False
        normalized_tag = _normalize_tag_name(tag)

        strip = self.options.get("strip")
        if strip is not None:
            return normalized_tag not in {
                _normalize_tag_name(item) for item in strip
            }

        convert = self.options.get("convert")
        if convert is not None:
            return normalized_tag in {
                _normalize_tag_name(item) for item in convert
            }

        return True

    # -- escaping and small formatting helpers ---------------------------

    def escape(self, text: str, parent_tags: Set[str]) -> str:
        """Escape Markdown-significant characters in *text*."""

        if "_noformat" in parent_tags:
            return text

        if self.options.get("escape_misc"):
            text = re.sub(r"([\\&<`\[>~#=+|-])", r"\\\1", text)
            # An ordered-list-looking sequence at the beginning of a line must
            # not turn into a list when it was plain text.
            text = re.sub(r"(^|\n)(\d+)\.(?=\s|$)", r"\1\2\\.", text)

        if self.options.get("escape_asterisks"):
            text = text.replace("*", r"\*")
        if self.options.get("escape_underscores"):
            text = text.replace("_", r"\_")

        return text

    def underline(self, text: str, pad_char: str) -> str:
        """Return a SETEXT underline matching the heading text."""

        text = (text or "").strip()
        if not text:
            return ""
        return pad_char * len(text)

    # -- document wrapper ------------------------------------------------

    def convert__document_(self, el, text: str, parent_tags: Set[str]) -> str:
        """Apply the ``strip_document`` policy to the final document."""

        mode = self.options.get("strip_document")
        # Document stripping operates on the structural newlines added by
        # block converters.  Spaces which were present in the source text are
        # content and must be retained.
        if mode == LSTRIP:
            return text.lstrip("\n")
        if mode == RSTRIP:
            return text.rstrip("\n")
        if mode == STRIP:
            return text.strip("\n")
        return text

    # -- inline elements -------------------------------------------------

    convert_b = abstract_inline_conversion(
        lambda self: self.options["strong_em_symbol"] * 2
    )
    convert_strong = convert_b

    convert_em = abstract_inline_conversion(
        lambda self: self.options["strong_em_symbol"]
    )
    convert_i = convert_em

    convert_del = abstract_inline_conversion(lambda self: "~~")
    convert_s = convert_del

    convert_q = abstract_inline_conversion(lambda self: '"')

    convert_sub = abstract_inline_conversion(lambda self: self.options["sub_symbol"])
    convert_sup = abstract_inline_conversion(lambda self: self.options["sup_symbol"])

    def convert_a(self, el, text: str, parent_tags: Set[str]) -> str:
        if "_noformat" in parent_tags:
            return text

        href = el.get("href")
        title = el.get("title")
        if self.options.get("default_title") and not title:
            title = href

        prefix, suffix, text = chomp(text)
        if not text:
            return ""

        if self.options.get("autolinks") and href and text == href and not title:
            return "%s<%s>%s" % (prefix, href, suffix)

        title_part = ' "%s"' % title.replace('"', r"\"") if title else ""
        return "%s[%s](%s%s)%s" % (
            prefix,
            text,
            href or "",
            title_part,
            suffix,
        )

    def convert_code(self, el, text: str, parent_tags: Set[str]) -> str:
        if el.parent is not None and el.parent.name == "pre":
            return text

        text = text.replace("\n", " ")
        run_lengths = [len(match) for match in re.findall(r"`+", text)]
        fence = "`" * (max(run_lengths, default=0) + 1)

        if text.startswith("`") and text.endswith("`"):
            text = " " + text + " "
        elif text.startswith("`"):
            text = " " + text
        elif text.endswith("`"):
            text = text + " "

        return fence + text + fence

    def convert_br(self, el, text: str, parent_tags: Set[str]) -> str:
        if "_inline" in parent_tags:
            return " "
        if self.options.get("newline_style") == BACKSLASH:
            return "\\\n"
        return "  \n"

    # -- blocks ----------------------------------------------------------

    def _convert_block(self, text: str, parent_tags: Set[str]) -> str:
        if "_inline" in parent_tags:
            text = text.strip()
            return " %s " % text if text else ""
        return "\n\n%s\n\n" % text.strip()

    def convert_p(self, el, text: str, parent_tags: Set[str]) -> str:
        return self._convert_block(text, parent_tags)

    def convert_div(self, el, text: str, parent_tags: Set[str]) -> str:
        return self._convert_block(text, parent_tags)

    def convert_article(self, el, text: str, parent_tags: Set[str]) -> str:
        return self._convert_block(text, parent_tags)

    def convert_section(self, el, text: str, parent_tags: Set[str]) -> str:
        return self._convert_block(text, parent_tags)

    # Other HTML5 sectioning containers use the same block behaviour.
    def convert_aside(self, el, text: str, parent_tags: Set[str]) -> str:
        return self._convert_block(text, parent_tags)

    def convert_header(self, el, text: str, parent_tags: Set[str]) -> str:
        return self._convert_block(text, parent_tags)

    def convert_footer(self, el, text: str, parent_tags: Set[str]) -> str:
        return self._convert_block(text, parent_tags)

    def convert_main(self, el, text: str, parent_tags: Set[str]) -> str:
        return self._convert_block(text, parent_tags)

    def convert_nav(self, el, text: str, parent_tags: Set[str]) -> str:
        return self._convert_block(text, parent_tags)

    def convert_blockquote(self, el, text: str, parent_tags: Set[str]) -> str:
        text = text.strip()
        if "_inline" in parent_tags:
            return " %s " % text if text else ""

        # Paragraph boundaries inside a quote become a single quoted blank
        # line rather than a run of empty quote markers.
        text = re.sub(r"\n{3,}", "\n\n", text)
        lines = text.splitlines() if text else [""]
        quoted = "\n".join(("> " + line) if line else ">" for line in lines)
        return "\n\n%s\n\n" % quoted

    def convert_hr(self, el, text: str, parent_tags: Set[str]) -> str:
        return "\n\n---\n\n"

    def convert_hN(self, n: int, el, text: str, parent_tags: Set[str]) -> str:
        if "_inline" in parent_tags:
            return text

        n = min(max(int(n), 1), 6)
        text = text.strip()
        style = self.options.get("heading_style", UNDERLINED)

        if style == UNDERLINED and n <= 2:
            pad = "=" if n == 1 else "-"
            return "\n\n%s\n%s\n\n" % (text, self.underline(text, pad))

        prefix = "#" * n
        if style == ATX_CLOSED:
            return "\n\n%s %s %s\n\n" % (prefix, text, prefix)
        return "\n\n%s %s\n\n" % (prefix, text)

    # -- lists -----------------------------------------------------------

    def convert_ul(self, el, text: str, parent_tags: Set[str]) -> str:
        return self.convert_list(el, text, parent_tags)

    def convert_ol(self, el, text: str, parent_tags: Set[str]) -> str:
        return self.convert_list(el, text, parent_tags)

    def convert_list(self, el, text: str, parent_tags: Set[str]) -> str:
        if "_inline" in parent_tags:
            return text

        content = text.strip("\n")
        if not content.strip():
            return ""

        # Nested lists are kept tight against their parent item.  A single
        # newline makes the parent <li> indent the nested block correctly.
        if el.parent is not None and el.parent.name == "li":
            return "\n" + content + "\n"

        return "\n\n" + content + "\n"

    def convert_li(self, el, text: str, parent_tags: Set[str]) -> str:
        if "_inline" in parent_tags:
            return text

        text = text.strip()
        if not text:
            return ""

        text = re.sub(r"\n{3,}", "\n\n", text)
        parent = el.parent

        if parent is not None and parent.name == "ol":
            try:
                start = int(parent.get("start", 1))
            except (TypeError, ValueError):
                start = 1
            index = len(el.find_previous_siblings("li"))
            if el.has_attr("value"):
                try:
                    number = int(el.get("value"))
                except (TypeError, ValueError):
                    number = start + index
            else:
                number = start + index
            bullet = "%d." % number
        else:
            bullets = self.options.get("bullets") or "*"
            if not isinstance(bullets, str):
                bullets = "".join(str(item) for item in bullets) or "*"
            depth = sum(
                1 for ancestor in el.parents if ancestor.name in ("ul", "ol")
            ) - 1
            depth = max(depth, 0)
            bullet = bullets[depth % len(bullets)]

        indent = " " * (len(bullet) + 1)
        lines = text.split("\n")
        lines[0] = bullet + " " + lines[0]
        for i in range(1, len(lines)):
            if lines[i]:
                lines[i] = indent + lines[i]

        return "\n".join(lines) + "\n"

    def convert_dt(self, el, text: str, parent_tags: Set[str]) -> str:
        text = re.sub(r"\s+", " ", text).strip()
        if "_inline" in parent_tags:
            return "%s " % text if text else ""
        if not text:
            return "\n\n"
        return "\n\n%s\n" % text

    def convert_dd(self, el, text: str, parent_tags: Set[str]) -> str:
        text = text.strip()
        if "_inline" in parent_tags:
            return ": %s " % text if text else ""
        if not text:
            return ""

        lines = text.split("\n")
        body = [lines[0]]
        body.extend(("    " + line) if line else line for line in lines[1:])
        return ": %s\n" % "\n".join(body)

    # -- tables ----------------------------------------------------------

    def convert_table(self, el, text: str, parent_tags: Set[str]) -> str:
        text = text.strip()
        if not text:
            return ""
        return "\n\n%s\n\n" % text

    def convert_caption(self, el, text: str, parent_tags: Set[str]) -> str:
        text = text.strip()
        if not text:
            return ""
        return "\n\n%s\n\n" % text

    convert_figcaption = convert_caption

    def convert_td(self, el, text: str, parent_tags: Set[str]) -> str:
        text = re.sub(r"\s+", " ", text).strip()
        try:
            colspan = int(el.get("colspan", 1))
        except (TypeError, ValueError):
            colspan = 1
        colspan = max(colspan, 1)
        return " " + text + " |" * colspan

    def convert_th(self, el, text: str, parent_tags: Set[str]) -> str:
        return self.convert_td(el, text, parent_tags)

    def convert_tr(self, el, text: str, parent_tags: Set[str]) -> str:
        row = "|" + text + "\n"
        cells = el.find_all(["th", "td"], recursive=False)
        if not cells:
            return row

        is_header = any(cell.name == "th" for cell in cells)
        is_first_row = not el.find_previous_siblings("tr")
        if self.options.get("table_infer_header") and is_first_row:
            is_header = True

        if is_header and is_first_row:
            column_count = 0
            for cell in cells:
                try:
                    colspan = int(cell.get("colspan", 1))
                except (TypeError, ValueError):
                    colspan = 1
                column_count += max(colspan, 1)
            column_count = column_count or len(cells)
            row += "|" + " --- |" * column_count + "\n"
        return row

    # -- media and non-content ------------------------------------------

    def convert_img(self, el, text: str, parent_tags: Set[str]) -> str:
        alt = el.get("alt", "") or ""
        src = el.get("src", "") or ""
        title = el.get("title", "") or ""

        if "_inline" in parent_tags:
            parent_name = el.parent.name if el.parent is not None else None
            if parent_name not in self.options.get("keep_inline_images_in", []):
                return alt

        title_part = ' "%s"' % title.replace('"', r"\"") if title else ""
        return "![%s](%s%s)" % (alt, src, title_part)

    def convert_video(self, el, text: str, parent_tags: Set[str]) -> str:
        alt = text.strip() or el.get("title", "") or ""

        if "_inline" in parent_tags:
            parent_name = el.parent.name if el.parent is not None else None
            if parent_name not in self.options.get("keep_inline_images_in", []):
                return alt

        src = el.get("src")
        if not src:
            source = el.find("source")
            if source is not None:
                src = source.get("src")
        poster = el.get("poster")

        if poster:
            return "![%s](%s)" % (alt, poster)
        if src:
            return "[%s](%s)" % (alt, src)
        return alt

    def convert_script(self, el, text: str, parent_tags: Set[str]) -> str:
        return ""

    def convert_style(self, el, text: str, parent_tags: Set[str]) -> str:
        return ""

    # -- preformatted code ----------------------------------------------

    def strip_pre(self, text: str) -> str:
        """Remove leading/trailing blank lines from a ``<pre>`` payload."""

        return strip_pre(text)

    def strip1_pre(self, text: str) -> str:
        """Remove a single leading and trailing line break."""

        return strip1_pre(text)

    def convert_pre(self, el, text: str, parent_tags: Set[str]) -> str:
        code_language = self.options.get("code_language") or ""
        callback = self.options.get("code_language_callback")
        if callback:
            language = callback(el)
            if language:
                code_language = language

        policy = self.options.get("strip_pre")
        if policy == STRIP:
            text = self.strip_pre(text)
        elif policy == STRIP_ONE:
            text = self.strip1_pre(text)

        return "\n\n```%s\n%s\n```\n\n" % (code_language, text)


# ---------------------------------------------------------------------------
# Convenience function
# ---------------------------------------------------------------------------


def markdownify(html: str, **options) -> str:
    """Convert *html* to Markdown using :class:`MarkdownConverter`."""

    return MarkdownConverter(**options).convert(html)


__all__ = [
    "markdownify",
    "MarkdownConverter",
    "abstract_inline_conversion",
    "chomp",
    "strip_pre",
    "strip1_pre",
    "ATX",
    "ATX_CLOSED",
    "UNDERLINED",
    "SETEXT",
    "SPACES",
    "BACKSLASH",
    "ASTERISK",
    "UNDERSCORE",
    "LSTRIP",
    "RSTRIP",
    "STRIP",
    "STRIP_ONE",
    "__version__",
]
