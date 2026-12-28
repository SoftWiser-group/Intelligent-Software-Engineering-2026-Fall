"""Convert HTML to Markdown.

The public API of :mod:`markdownify` consists of the :func:`markdownify`
convenience function and the :class:`MarkdownConverter` class.  The class is
deliberately easy to subclass: every HTML tag is handled by a method named
``convert_<tag>``.
"""

from __future__ import annotations

import re
from functools import partial
from textwrap import fill
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union

from bs4 import BeautifulSoup, Comment, Doctype, NavigableString, ProcessingInstruction, Tag

__version__ = "1.1.0"


# ---------------------------------------------------------------------------
# Public constants
# ---------------------------------------------------------------------------

ATX = "atx"
ATX_CLOSED = "atx_closed"
UNDERLINED = "underlined"
# ``SETEXT`` is the name used by older releases of markdownify.
SETEXT = UNDERLINED

SPACES = "spaces"
BACKSLASH = "backslash"

ASTERISK = "*"
UNDERSCORE = "_"

LSTRIP = "lstrip"
RSTRIP = "rstrip"
STRIP = "strip"
STRIP_ONE = "strip_one"


__all__ = [
    "markdownify",
    "MarkdownConverter",
    "abstract_inline_conversion",
    "chomp",
    "strip_pre",
    "strip1_pre",
    "should_remove_whitespace_inside",
    "should_remove_whitespace_outside",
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


# ---------------------------------------------------------------------------
# Small public helpers
# ---------------------------------------------------------------------------

def _todict(obj: Any) -> Dict[str, Any]:
    """Return the public attributes of *obj* as a dictionary."""

    return {name: getattr(obj, name) for name in dir(obj) if not name.startswith("_")}


def chomp(text: str) -> Tuple[str, str, str]:
    """Split leading/trailing spaces from *text*.

    Inline Markdown constructs commonly need to keep the whitespace which
    surrounds them.  ``chomp(' bold ')`` returns ``(' ', ' ', 'bold')``.
    """

    if text is None:
        return "", "", ""
    prefix = " " if text.startswith(" ") else ""
    suffix = " " if text.endswith(" ") else ""
    return prefix, suffix, text.strip()


def abstract_inline_conversion(markup_fn: Callable[[Any], str]) -> Callable[..., str]:
    """Build a converter for a simple inline tag.

    *markup_fn* receives the converter instance and returns the opening
    markup.  If it looks like an HTML start tag (for example ``<strong>``),
    the matching end tag is generated automatically; otherwise the same
    string is used on both sides.
    """

    def implementation(self: "MarkdownConverter", el: Tag, text: str, parent_tags: Set[str]) -> str:
        if "_noformat" in parent_tags:
            return text

        markup_prefix = markup_fn(self)
        markup_suffix = markup_prefix
        if markup_prefix.startswith("<") and markup_prefix.endswith(">"):
            tag_name = markup_prefix[1:-1].split(None, 1)[0]
            markup_suffix = "</%s>" % tag_name

        prefix, suffix, text = chomp(text)
        if not text:
            return ""
        if not markup_prefix and not markup_suffix:
            return prefix + text + suffix
        return prefix + markup_prefix + text + markup_suffix + suffix

    return implementation


def strip_pre(text: str) -> str:
    """Remove leading and trailing blank lines from preformatted text.

    Horizontal indentation on the first and last content line is preserved;
    only a whitespace run which terminates in a newline is removed at either
    edge.
    """

    if not text:
        return text
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"^\s*\n", "", text)
    text = re.sub(r"[ \t]*\n\s*$", "", text)
    return text


def strip1_pre(text: str) -> str:
    """Remove at most one leading and one trailing line break."""

    if not text:
        return text
    text = re.sub(r"\r\n?", "\n", text)
    if text.startswith("\n"):
        text = text[1:]
    if text.endswith("\n"):
        text = text[:-1]
    return text


# ---------------------------------------------------------------------------
# Navigation / whitespace helpers
# ---------------------------------------------------------------------------

_BLOCK_TAGS = {
    "address",
    "article",
    "aside",
    "blockquote",
    "body",
    "caption",
    "center",
    "dd",
    "details",
    "dialog",
    "dir",
    "div",
    "dl",
    "dt",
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
    "html",
    "li",
    "main",
    "menu",
    "nav",
    "ol",
    "p",
    "pre",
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

# Tags whose immediate children form an inline context.  This is used by
# block converters to collapse their output when they occur somewhere where a
# blank line would be invalid (a link label or a table cell, for example).
_INLINE_CONTEXT_TAGS = {
    "a",
    "abbr",
    "acronym",
    "b",
    "bdi",
    "bdo",
    "cite",
    "code",
    "data",
    "del",
    "dfn",
    "em",
    "i",
    "ins",
    "kbd",
    "label",
    "legend",
    "mark",
    "q",
    "s",
    "samp",
    "small",
    "span",
    "strong",
    "sub",
    "sup",
    "td",
    "th",
    "time",
    "tt",
    "u",
    "var",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "dt",
}

_IGNORED_STRING_TYPES = (Comment, Doctype, ProcessingInstruction)


def _tag_name(el: Any) -> str:
    """Return a lower-case tag name, or an empty string for non-tags."""

    if isinstance(el, Tag) and el.name:
        return str(el.name).lower()
    return ""


def _is_comment_or_doctype(el: Any) -> bool:
    if el is None:
        return False
    if isinstance(el, _IGNORED_STRING_TYPES):
        return True
    return False


def _is_whitespace_string(el: Any) -> bool:
    return isinstance(el, NavigableString) and not _is_comment_or_doctype(el) and not str(el).strip()


def _is_block_tag(el: Any) -> bool:
    if not isinstance(el, Tag):
        return False
    name = _tag_name(el)
    return name in _BLOCK_TAGS or name == "pre"


def should_remove_whitespace_inside(el: Any) -> bool:
    """Whether whitespace at the inside edges of *el* is insignificant."""

    if not isinstance(el, Tag):
        return False
    return _tag_name(el) in _BLOCK_TAGS and _tag_name(el) != "pre"


def should_remove_whitespace_outside(el: Any) -> bool:
    """Whether whitespace immediately outside *el* should be dropped.

    This extends :func:`should_remove_whitespace_inside` with ``<pre>``, whose
    boundary whitespace must not leak into a fenced code block.
    """

    if not isinstance(el, Tag):
        return False
    name = _tag_name(el)
    return name == "pre" or should_remove_whitespace_inside(el)


def _is_block_content_element(el: Any) -> bool:
    """Return True for meaningful tags/text and False for spacer nodes."""

    if el is None or _is_comment_or_doctype(el):
        return False
    if isinstance(el, Tag):
        return True
    if isinstance(el, NavigableString):
        return bool(str(el).strip())
    return False


def _prev_block_content_sibling(el: Any) -> Any:
    if el is None:
        return None
    sibling = getattr(el, "previous_sibling", None)
    while sibling is not None:
        if _is_block_content_element(sibling):
            return sibling
        sibling = getattr(sibling, "previous_sibling", None)
    return None


def _next_block_content_sibling(el: Any) -> Any:
    if el is None:
        return None
    sibling = getattr(el, "next_sibling", None)
    while sibling is not None:
        if _is_block_content_element(sibling):
            return sibling
        sibling = getattr(sibling, "next_sibling", None)
    return None


# ---------------------------------------------------------------------------
# Main converter
# ---------------------------------------------------------------------------

class MarkdownConverter:
    """Convert a BeautifulSoup tree (or HTML string) to Markdown."""

    class DefaultOptions:
        autolinks = True
        bs4_options = "html.parser"
        bullets = "*+-"
        code_language = ""
        code_language_callback = None
        convert = None
        default_title = False
        escape_asterisks = True
        escape_underscores = True
        escape_misc = False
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

    def __init__(self, **options: Any) -> None:
        self.options = self.DefaultOptions()

        # Keep mutable defaults independent between converter instances.
        self.options.keep_inline_images_in = list(self.options.keep_inline_images_in)

        for key, value in options.items():
            setattr(self.options, key, value)

        self._normalise_options()

        if self.options.strip and self.options.convert:
            raise ValueError("Either strip or convert can be specified, but not both.")

        self._markdown: Optional[str] = None
        self.convert_fn_cache: Dict[str, Optional[Callable[[Tag, str, Set[str]], str]]] = {}

    # -- option handling -------------------------------------------------

    @staticmethod
    def _normalise_tag_list(value: Any) -> Optional[List[str]]:
        if value is None:
            return None
        if isinstance(value, str):
            value = [value]
        result: List[str] = []
        for item in value:
            if item is None:
                continue
            # A comma separated value is convenient for the command line.
            for part in str(item).split(","):
                part = part.strip().lower().replace("-", "_")
                if part:
                    result.append(part)
        return result or None

    @staticmethod
    def _normalise_choice(value: Any, mapping: Dict[str, str], default: str) -> str:
        if value is None:
            return default
        text = str(value).strip().lower().replace("-", "_")
        return mapping.get(text, text)

    def _normalise_options(self) -> None:
        opts = self.options

        opts.strip = self._normalise_tag_list(opts.strip)
        opts.convert = self._normalise_tag_list(opts.convert)

        opts.heading_style = self._normalise_choice(
            opts.heading_style,
            {"setext": UNDERLINED},
            UNDERLINED,
        )
        if opts.heading_style not in (ATX, ATX_CLOSED, UNDERLINED):
            raise ValueError("Unknown heading style: %r" % (opts.heading_style,))

        opts.newline_style = self._normalise_choice(
            opts.newline_style,
            {},
            SPACES,
        )
        if opts.newline_style not in (SPACES, BACKSLASH):
            raise ValueError("Unknown newline style: %r" % (opts.newline_style,))

        symbol = opts.strong_em_symbol
        if isinstance(symbol, str):
            symbol_lower = symbol.strip().lower()
            if symbol_lower == "asterisk":
                symbol = ASTERISK
            elif symbol_lower == "underscore":
                symbol = UNDERSCORE
        opts.strong_em_symbol = symbol

        if opts.strip_pre is not None:
            strip_pre_value = str(opts.strip_pre).strip().lower().replace("-", "_")
            if strip_pre_value in ("none", "null", ""):
                opts.strip_pre = None
            elif strip_pre_value in (STRIP, STRIP_ONE):
                opts.strip_pre = strip_pre_value
            else:
                raise ValueError("Unknown strip_pre value: %r" % (opts.strip_pre,))

        if opts.strip_document is not None:
            strip_document_value = str(opts.strip_document).strip().lower().replace("-", "_")
            if strip_document_value in ("none", "null", ""):
                opts.strip_document = None
            elif strip_document_value in (LSTRIP, RSTRIP, STRIP):
                opts.strip_document = strip_document_value
            else:
                raise ValueError("Unknown strip_document value: %r" % (opts.strip_document,))

        if isinstance(opts.bullets, str):
            opts.bullets = opts.bullets or "*"
        elif opts.bullets is not None:
            opts.bullets = list(opts.bullets) or ["*"]

        if isinstance(opts.keep_inline_images_in, str):
            opts.keep_inline_images_in = [opts.keep_inline_images_in]
        elif opts.keep_inline_images_in is None:
            opts.keep_inline_images_in = []
        else:
            keep_tags: List[str] = []
            for tag in opts.keep_inline_images_in:
                for part in str(tag).split(","):
                    part = part.strip().lower().replace("-", "_")
                    if part:
                        keep_tags.append(part)
            opts.keep_inline_images_in = keep_tags

        opts.bs4_options = self._normalise_bs4_options(opts.bs4_options)

    @staticmethod
    def _normalise_bs4_options(value: Any) -> Dict[str, Any]:
        if value is None:
            return {"features": "html.parser"}
        if isinstance(value, str):
            return {"features": value}
        if isinstance(value, dict):
            result = dict(value)
            if "features" not in result and "parser" in result:
                result["features"] = result.pop("parser")
            result.setdefault("features", "html.parser")
            return result
        # Let BeautifulSoup produce a useful error later on.
        return {"features": value}

    # -- public entry points --------------------------------------------

    def convert(self, html: Union[str, bytes]) -> str:
        """Convert an HTML string to Markdown."""

        soup = BeautifulSoup(html, **self.options.bs4_options)
        return self.convert_soup(soup)

    def convert_soup(self, soup: Any) -> str:
        """Convert a BeautifulSoup object (or a tag subtree) to Markdown."""

        text = self.process_tag(soup, set())
        return self.convert__document_(soup, text, set())

    # -- traversal -------------------------------------------------------

    def process_element(self, node: Any, parent_tags: Set[str]) -> str:
        """Convert one child of a tag."""

        if isinstance(node, NavigableString):
            if _is_comment_or_doctype(node):
                return ""
            return self.process_text(node, parent_tags)
        if isinstance(node, Tag):
            return self.process_tag(node, parent_tags)
        return ""

    @staticmethod
    def _append_part(parts: List[str], part: str) -> None:
        """Join converted pieces without duplicating block separators."""

        if not part:
            return
        if not parts:
            parts.append(part)
            return

        previous = parts[-1]
        if previous.endswith("\n") and part.startswith("\n"):
            trailing = len(previous) - len(previous.rstrip("\n"))
            leading = len(part) - len(part.lstrip("\n"))
            separator = "\n" * min(2, max(trailing, leading))
            parts[-1] = previous.rstrip("\n") + separator + part.lstrip("\n")
        else:
            parts.append(part)

    def _should_ignore_whitespace_child(self, node: Tag, child: NavigableString) -> bool:
        """Whether a whitespace-only text child is structural HTML spacing."""

        name = _tag_name(node)
        if name == "pre" or name == "code":
            return False

        previous = _prev_block_content_sibling(child)
        following = _next_block_content_sibling(child)

        # The document wrapper needs to preserve deliberately provided text
        # padding, but not the indentation around block elements.
        if name in ("[document]", ""):
            return _is_block_tag(previous) or _is_block_tag(following)

        if should_remove_whitespace_inside(node):
            if previous is None or following is None:
                return True
            if _is_block_tag(previous) or _is_block_tag(following):
                return True
            if should_remove_whitespace_outside(previous) or should_remove_whitespace_outside(following):
                return True
            return False

        return should_remove_whitespace_outside(previous) or should_remove_whitespace_outside(following)

    def process_tag(self, node: Any, parent_tags: Set[str]) -> str:
        """Convert a tag and all of its children."""

        name = _tag_name(node)
        child_parent_tags = set(parent_tags)
        if name:
            child_parent_tags.add(name)
        if name in ("pre", "code"):
            child_parent_tags.add("_noformat")
        if name in _INLINE_CONTEXT_TAGS:
            child_parent_tags.add("_inline")

        parts: List[str] = []
        for child in getattr(node, "contents", []):
            if _is_comment_or_doctype(child):
                continue
            if _is_whitespace_string(child) and self._should_ignore_whitespace_child(node, child):
                continue
            self._append_part(parts, self.process_element(child, child_parent_tags))

        text = "".join(parts)

        # Inside a pre/code element, tags are data rather than formatting.
        if "_noformat" in parent_tags and name != "pre":
            return text

        convert_fn = self.get_conv_fn_cached(name)
        if convert_fn is not None:
            converted = convert_fn(node, text, set(parent_tags))
            if converted is not None:
                text = converted
        return text

    # -- converter lookup ------------------------------------------------

    @staticmethod
    def _normalise_tag_name(tag_name: str) -> str:
        return str(tag_name).lower().replace("-", "_")

    def get_conv_fn_cached(
        self, tag_name: str
    ) -> Optional[Callable[[Tag, str, Set[str]], str]]:
        """Cached version of :meth:`get_conv_fn`."""

        key = self._normalise_tag_name(tag_name)
        if key not in self.convert_fn_cache:
            self.convert_fn_cache[key] = self.get_conv_fn(key)
        return self.convert_fn_cache[key]

    def get_conv_fn(
        self, tag_name: str
    ) -> Optional[Callable[[Tag, str, Set[str]], str]]:
        """Find the converter for *tag_name*.

        Explicit ``convert_<tag>`` methods take precedence.  ``h1`` through
        ``h6`` have small adapters which delegate to :meth:`convert_hN`, so a
        subclass only needs to override that method once.  Tags named
        ``h7`` and above are clamped and handled through the same adapter.
        """

        tag_name = self._normalise_tag_name(tag_name)
        if not self.should_convert_tag(tag_name):
            return None

        explicit = getattr(self, "convert_%s" % tag_name, None)
        if callable(explicit):
            return explicit

        match = re.fullmatch(r"h(\d+)", tag_name)
        if match:
            level = int(match.group(1))
            return partial(self.convert_hN, level)

        return None

    def should_convert_tag(self, tag: str) -> bool:
        """Apply the ``strip``/``convert`` configuration to *tag*."""

        tag = self._normalise_tag_name(tag)
        strip = self.options.strip
        convert = self.options.convert
        if strip:
            return tag not in strip
        if convert:
            return tag in convert
        return True

    # -- text and escaping ----------------------------------------------

    @staticmethod
    def _normalise_text_whitespace(text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        # Collapse horizontal whitespace (including non-breaking spaces) but
        # retain line structure.
        text = re.sub(r"[^\S\n]+", " ", text)
        # Whitespace which merely surrounds a line break is insignificant.
        text = re.sub(r" *\n *", "\n", text)
        text = re.sub(r"\n+", "\n", text)
        return text

    @staticmethod
    def _trim_text_around_blocks(el: NavigableString, text: str) -> str:
        parent = el.parent
        parent_is_block = should_remove_whitespace_inside(parent)
        previous = _prev_block_content_sibling(el)
        following = _next_block_content_sibling(el)

        left_block = previous is None if parent_is_block else False
        right_block = following is None if parent_is_block else False
        if _is_block_tag(previous):
            left_block = True
        if _is_block_tag(following):
            right_block = True

        if left_block:
            text = text.lstrip()
        if right_block:
            text = text.rstrip()
        return text

    def process_text(self, el: NavigableString, parent_tags: Set[str]) -> str:
        """Convert a text node."""

        text = str(el) or ""

        if "_noformat" in parent_tags or "pre" in parent_tags:
            return text

        if not self.options.wrap:
            text = self._normalise_text_whitespace(text)

        text = self._trim_text_around_blocks(el, text)

        if "_noformat" not in parent_tags:
            text = self.escape(text, parent_tags)
        return text

    def escape(self, text: str, parent_tags: Optional[Set[str]] = None) -> str:
        """Escape Markdown punctuation in a text node."""

        if not text:
            return text
        if parent_tags and "_noformat" in parent_tags:
            return text

        if self.options.escape_misc:
            text = re.sub(r"([\\&<`\[>~#=+|-])", r"\\\1", text)
            text = re.sub(r"^(\d+)\.", r"\1\\.", text, flags=re.MULTILINE)

        if self.options.escape_asterisks:
            text = text.replace("*", r"\*")
        if self.options.escape_underscores:
            text = text.replace("_", r"\_")
        return text

    # -- document wrapper ------------------------------------------------

    def convert__document_(self, el: Any, text: str, parent_tags: Set[str]) -> str:
        """Apply the configured final-document whitespace policy."""

        policy = self.options.strip_document
        # Only line breaks are removed here.  Ordinary leading/trailing
        # spaces in a text-only document are meaningful and must survive.
        if policy == LSTRIP:
            return text.lstrip("\r\n")
        if policy == RSTRIP:
            return text.rstrip("\r\n")
        if policy == STRIP:
            return text.strip("\r\n")
        return text

    # -- block helpers ---------------------------------------------------

    @staticmethod
    def underline(text: str, pad_char: str) -> str:
        """Return *text* followed by a matching SETEXT underline."""

        text = (text or "").rstrip()
        if not text:
            return ""
        return "%s\n%s" % (text, pad_char * len(text))

    def _block(self, text: str) -> str:
        text = text.strip()
        if not text:
            return ""
        return "\n\n%s\n\n" % text

    # -- basic inline tags ----------------------------------------------

    convert_b = abstract_inline_conversion(lambda self: self.options.strong_em_symbol * 2)
    convert_strong = convert_b
    convert_em = abstract_inline_conversion(lambda self: self.options.strong_em_symbol)
    convert_i = convert_em
    convert_del = abstract_inline_conversion(lambda self: "~~")
    convert_s = convert_del
    convert_q = abstract_inline_conversion(lambda self: '"')
    convert_sub = abstract_inline_conversion(lambda self: self.options.sub_symbol)
    convert_sup = abstract_inline_conversion(lambda self: self.options.sup_symbol)

    def convert_br(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        if "_inline" in parent_tags:
            return " "
        if self.options.newline_style == BACKSLASH:
            return "\\\n"
        return "  \n"

    def convert_a(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        href = el.get("href")
        if not href:
            return text
        href = str(href)

        title = el.get("title")
        if self.options.default_title and not title:
            title = href
        title_suffix = ""
        if title:
            title_suffix = ' "%s"' % str(title).replace('"', '\\"')

        prefix, suffix, body = chomp(text)
        if not body:
            return ""

        # Compare against both the raw and escaped forms: text children are
        # escaped before the anchor converter runs (notably underscores).
        escaped_href = self.escape(href, parent_tags)
        autolink = (
            self.options.autolinks
            and not title_suffix
            and body
            and (body == href or body == escaped_href)
        )
        if autolink:
            return prefix + "<%s>" % href + suffix

        return prefix + "[%s](%s%s)" % (body, href, title_suffix) + suffix

    def convert_img(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        alt = el.get("alt") or ""
        src = el.get("src") or ""
        title = el.get("title") or ""

        # If a list of permitted parents is configured, inline images are
        # only emitted when one of those tags is an ancestor.
        allowed = self.options.keep_inline_images_in
        if allowed and not any(tag in parent_tags for tag in allowed):
            return str(alt) if alt else text

        title_suffix = ""
        if title:
            title_suffix = ' "%s"' % str(title).replace('"', '\\"')
        return "![%s](%s%s)" % (alt, src, title_suffix)

    def convert_video(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        src = el.get("src")
        if not src:
            src = el.get("poster")
        if not src:
            source = el.find("source")
            if source is not None:
                src = source.get("src")
        if not src:
            return text

        allowed = self.options.keep_inline_images_in
        if allowed and not any(tag in parent_tags for tag in allowed):
            return text.strip()

        label = text.strip()
        if not label:
            label = el.get("title") or el.get("alt") or ""
        return "![%s](%s)" % (label, src)

    # -- code ------------------------------------------------------------

    def convert_code(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        if "pre" in parent_tags:
            return text

        prefix, suffix, body = chomp(text)
        if not body:
            return ""

        runs = re.findall(r"`+", body)
        fence = "`" * (max((len(run) for run in runs), default=0) + 1)
        if body.startswith("`") or body.endswith("`"):
            body = " %s " % body
        return prefix + fence + body + fence + suffix

    def convert_pre(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        if not text:
            return ""

        policy = self.options.strip_pre
        if policy == STRIP:
            text = strip_pre(text)
        elif policy == STRIP_ONE:
            text = strip1_pre(text)

        if not text:
            return ""

        language = self.options.code_language or ""
        callback = self.options.code_language_callback
        if callback is not None:
            callback_language = callback(el)
            if callback_language:
                language = callback_language
        language = str(language).strip()

        fenced = "```%s\n%s\n```" % (language, text)
        return self._block(fenced)

    # -- headings --------------------------------------------------------

    def convert_hN(self, n: int, el: Tag, text: str, parent_tags: Set[str]) -> str:
        n = max(1, min(6, int(n)))

        if "_inline" in parent_tags:
            return text.strip()

        text = text.strip()
        if not text:
            return ""

        style = self.options.heading_style
        if style == UNDERLINED:
            converted = self.underline(text, "=" if n == 1 else "-")
        elif style == ATX_CLOSED:
            converted = "%s %s %s" % ("#" * n, text, "#" * n)
        else:
            converted = "%s %s" % ("#" * n, text)
        return self._block(converted)

    def convert_h1(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self.convert_hN(1, el, text, parent_tags)

    def convert_h2(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self.convert_hN(2, el, text, parent_tags)

    def convert_h3(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self.convert_hN(3, el, text, parent_tags)

    def convert_h4(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self.convert_hN(4, el, text, parent_tags)

    def convert_h5(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self.convert_hN(5, el, text, parent_tags)

    def convert_h6(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self.convert_hN(6, el, text, parent_tags)

    # -- block elements --------------------------------------------------

    def convert_p(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        if "_inline" in parent_tags:
            body = text.strip()
            return (" %s " % body) if body else ""
        if self.options.wrap:
            text = fill(
                text.strip(),
                width=self.options.wrap_width,
                break_long_words=False,
                break_on_hyphens=False,
            )
        return self._block(text)

    def convert_div(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        if "_inline" in parent_tags:
            body = text.strip()
            return (" %s " % body) if body else ""
        return self._block(text)

    # Common container tags behave like <div>.
    convert_article = convert_div
    convert_aside = convert_div
    convert_center = convert_div
    convert_details = convert_div
    convert_dialog = convert_div
    convert_fieldset = convert_div
    convert_figure = convert_div
    convert_footer = convert_div
    convert_form = convert_div
    convert_header = convert_div
    convert_hgroup = convert_div
    convert_main = convert_div
    convert_nav = convert_div
    convert_section = convert_div
    convert_summary = convert_div

    def convert_blockquote(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        if "_inline" in parent_tags:
            body = text.strip()
            return (" %s " % body) if body else ""
        text = text.strip()
        if not text:
            return ""
        quoted = "\n".join("> " + line for line in text.splitlines())
        return self._block(quoted)

    def convert_hr(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        if "_inline" in parent_tags:
            return "---"
        return "\n\n---\n\n"

    def convert_caption(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self._block(text)

    convert_figcaption = convert_caption

    def convert_script(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return ""

    def convert_style(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return ""

    # -- lists -----------------------------------------------------------

    def _list_marker(self, el: Tag) -> str:
        parent = el.parent
        if isinstance(parent, Tag) and _tag_name(parent) == "ol":
            start = 1
            try:
                start = int(parent.get("start", 1))
            except (TypeError, ValueError):
                start = 1
            index = len(el.find_previous_siblings("li"))
            return "%d." % (start + index)

        bullets = self.options.bullets
        if isinstance(bullets, str):
            bullets = list(bullets) or ["*"]
        if not bullets:
            bullets = ["*"]

        depth = 0
        ancestor = el
        while isinstance(ancestor, Tag):
            if _tag_name(ancestor) == "ul":
                depth += 1
            ancestor = ancestor.parent
        index = max(0, depth - 1) % len(bullets)
        return str(bullets[index])

    def convert_li(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        marker = self._list_marker(el)
        indent = " " * (len(marker) + 1)

        body = text.strip()
        if not body:
            return "%s \n" % marker

        lines = body.split("\n")
        result = marker + " " + lines[0]
        for line in lines[1:]:
            if line:
                result += "\n" + indent + line
            else:
                result += "\n"
        return result + "\n"

    def convert_list(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        body = text.strip("\n")
        if not body:
            return ""

        # Nested lists begin on a new line and are indented by their parent
        # <li>; they must not introduce a blank line of their own.
        if isinstance(el.parent, Tag) and _tag_name(el.parent) == "li":
            return "\n" + body + "\n"

        result = "\n\n%s\n" % body
        following = _next_block_content_sibling(el)
        if _is_block_tag(following) and _tag_name(following) in ("p", "div", "blockquote", "pre"):
            # The extra separator is supplied by the following block.  The
            # boundary joiner normally merges the two runs of newlines.
            result += "\n"
        return result

    def convert_ul(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self.convert_list(el, text, parent_tags)

    def convert_ol(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self.convert_list(el, text, parent_tags)

    # -- definition lists ------------------------------------------------

    def convert_dl(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        # <dt>/<dd> already provide the block spacing for a definition list.
        return text

    def convert_dt(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        body = " ".join(text.split())
        if "_inline" in parent_tags:
            return (" %s " % body) if body else ""
        if not body:
            return "\n\n"
        return "\n\n%s\n" % body

    def convert_dd(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        body = text.strip()
        if not body:
            return ""
        body = body.replace("\n", "\n    ")
        if "_inline" in parent_tags:
            return " %s " % body
        return ":   %s\n" % body

    # -- tables ----------------------------------------------------------

    def convert_table(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self._block(text)

    @staticmethod
    def _direct_cells(tr: Tag) -> List[Tag]:
        return [cell for cell in tr.find_all(["td", "th"], recursive=False)]

    def convert_tr(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        cells = self._direct_cells(el)
        if not cells:
            return text

        row = text.rstrip("\n") + "|\n"

        is_header = any(_tag_name(cell) == "th" for cell in cells)
        if not is_header and self.options.table_infer_header:
            table = el.find_parent("table")
            first_row = None
            if table is not None:
                first_row = table.find("tr")
                has_real_header = table.find("th") is not None
            else:
                has_real_header = False
            if first_row is el and not has_real_header:
                is_header = True

        if is_header and self._is_last_header_row(el):
            column_count = 0
            for cell in cells:
                try:
                    span = int(cell.get("colspan", 1))
                except (TypeError, ValueError):
                    span = 1
                column_count += max(1, span)
            row += "| " + " | ".join(["---"] * column_count) + " |\n"

        return row

    @staticmethod
    def _is_last_header_row(el: Tag) -> bool:
        sibling = el.next_sibling
        while sibling is not None:
            if _is_comment_or_doctype(sibling) or _is_whitespace_string(sibling):
                sibling = sibling.next_sibling
                continue
            if isinstance(sibling, Tag) and _tag_name(sibling) == "tr":
                return not bool(sibling.find("th"))
            if isinstance(sibling, Tag) and _tag_name(sibling) in ("thead", "tbody", "tfoot"):
                sibling = sibling.next_sibling
                continue
            break
        return True

    def convert_td(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        body = text.strip()
        body = body.replace("\n", " ")
        body = re.sub(r" {2,}", " ", body)
        try:
            colspan = int(el.get("colspan", 1))
        except (TypeError, ValueError):
            colspan = 1
        colspan = max(1, colspan)
        return "| %s %s" % (body, "| " * (colspan - 1))

    def convert_th(self, el: Tag, text: str, parent_tags: Set[str]) -> str:
        return self.convert_td(el, text, parent_tags)


# ---------------------------------------------------------------------------
# Public convenience function
# ---------------------------------------------------------------------------

def markdownify(html: Union[str, bytes], **options: Any) -> str:
    """Convert *html* to Markdown using :class:`MarkdownConverter`."""

    return MarkdownConverter(**options).convert(html)
