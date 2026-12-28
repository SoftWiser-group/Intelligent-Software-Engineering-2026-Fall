"""Convert HTML fragments or parsed BeautifulSoup trees to Markdown."""

import re
import textwrap
from functools import partial

from bs4 import BeautifulSoup, Comment, Doctype, NavigableString, Tag

__version__ = "0.1.0"
ATX = "atx"
ATX_CLOSED = "atx_closed"
UNDERLINED = SETEXT = "underlined"
SPACES = "spaces"
BACKSLASH = "backslash"
ASTERISK = "*"
UNDERSCORE = "_"
LSTRIP = "lstrip"
RSTRIP = "rstrip"
STRIP = "strip"
STRIP_ONE = "strip_one"

_HEADING = re.compile(r"h(\d+)$")
_BLOCKS = frozenset("article aside blockquote caption dd div dl dt figcaption figure footer "
                    "header hr li main nav ol p section table tbody td tfoot th thead tr ul".split())
_IGNORED = (Comment, Doctype)
_HTML_SPACE = " \t\r\n\f"


def _todict(obj):
    return {key: getattr(obj, key) for key in dir(obj) if not key.startswith("_")}


def chomp(text):
    """Move a single boundary space on each side outside inline markup."""
    return (" " if text.startswith(" ") else "",
            " " if text.endswith(" ") else "", text.strip())


def abstract_inline_conversion(markup_fn):
    def implementation(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        prefix, suffix, body = chomp(text)
        if not body:
            return ""
        opening = markup_fn(self)
        closing = re.sub(r"^<([\w:-]+)>$", r"</\1>", opening)
        return prefix + opening + body + closing + suffix
    return implementation


def should_remove_whitespace_inside(el):
    return isinstance(el, Tag) and (el.name in _BLOCKS or bool(_HEADING.fullmatch(el.name)))


def should_remove_whitespace_outside(el):
    return should_remove_whitespace_inside(el) or (isinstance(el, Tag) and el.name == "pre")


def _is_block_content_element(el):
    if isinstance(el, Tag):
        return True
    return (isinstance(el, NavigableString) and not isinstance(el, _IGNORED)
            and bool(el.strip(_HTML_SPACE)))


def _prev_block_content_sibling(el):
    return next((node for node in el.previous_siblings if _is_block_content_element(node)), None)


def _next_block_content_sibling(el):
    return next((node for node in el.next_siblings if _is_block_content_element(node)), None)


def _join_fragments(fragments, inline=False):
    """Overlap block separators where adjacent fragments meet."""
    parts = []
    trailing = 0
    for part in fragments:
        if not part:
            continue
        if inline and parts and parts[-1].endswith(" "):
            part = part.lstrip(" ")
        if trailing and part.startswith("\n"):
            leading = len(part) - len(part.lstrip("\n"))
            part = part[min(trailing, leading):]
        if part:
            parts.append(part)
            if part.strip("\n"):
                trailing = len(part) - len(part.rstrip("\n"))
            else:
                trailing += len(part)
    return "".join(parts)


def strip1_pre(text):
    """Remove at most one blank boundary line from each end."""
    text = re.sub(r"\A[ \t]*(?:\r\n|[\r\n])", "", text, count=1)
    return re.sub(r"(?:\r\n|[\r\n])[ \t]*\Z", "", text, count=1)


def strip_pre(text):
    """Strip blank boundary lines while keeping the first code line's indentation."""
    lines = text.splitlines(keepends=True)
    start, end = 0, len(lines)
    while start < end and not lines[start].strip():
        start += 1
    while end > start and not lines[end - 1].strip():
        end -= 1
    body = "".join(lines[start:end])
    return body.rstrip() if body.endswith(("\r", "\n")) else body


def _colspan(cell):
    try:
        return max(1, min(1000, int(cell.get("colspan", 1))))
    except (ValueError, TypeError):
        return 1


def _marked_lines(marker, text):
    """Indent nonempty continuation lines by the width of the marker."""
    first, *rest = text.strip().split("\n")
    lines = [marker + first]
    for line in rest:
        lines.append(" " * len(marker) + line if line else "")
    return "\n".join(lines)


def _destination(url, title):
    if not title:
        return url
    title = title.replace('"', '\\"')
    return f'{url} "{title}"'


class MarkdownConverter:
    """Override convert_TAG or supply an Options class to customize conversion."""

    class DefaultOptions:
        autolinks = True
        bs4_options = "html.parser"
        bullets = "*+-"
        code_language = ""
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
        sub_symbol = ""
        sup_symbol = ""
        table_infer_header = False
        wrap = False
        wrap_width = 80

    class Options(DefaultOptions):
        pass

    def __init__(self, **options):
        self.options = {**_todict(self.DefaultOptions), **_todict(self.Options), **options}
        if self.options["strip"] is not None and self.options["convert"] is not None:
            raise ValueError("strip and convert are mutually exclusive")
        parser = self.options["bs4_options"]
        if isinstance(parser, dict):
            parser = {"features": "html.parser", **parser}
        else:
            parser = {"features": parser}
        self.options["bs4_options"] = parser
        self.options["keep_inline_images_in"] = list(self.options["keep_inline_images_in"])
        self.convert_fn_cache = {}

    def convert(self, html):
        return self.convert_soup(BeautifulSoup(html, **self.options["bs4_options"]))

    def convert_soup(self, soup):
        return self.process_tag(soup, set())

    def process_element(self, node, parent_tags=None):
        if isinstance(node, _IGNORED):
            return ""
        if isinstance(node, NavigableString):
            return self.process_text(node, parent_tags)
        return self.process_tag(node, parent_tags)

    def process_tag(self, node, parent_tags=None):
        parent_tags = parent_tags or set()
        child_tags = parent_tags | {node.name}
        if _HEADING.fullmatch(node.name) or node.name in {"th", "td", "dt"}:
            child_tags.add("_inline")
        if node.name in {"pre", "code", "kbd", "samp"}:
            child_tags.add("_noformat")
        parts = (self.process_element(child, child_tags) for child in node.children
                 if not isinstance(child, _IGNORED))
        if "_noformat" in child_tags:
            text = "".join(parts)
        else:
            text = _join_fragments(parts, inline="_inline" in child_tags)
        handler = self.get_conv_fn_cached(node.name)
        return handler(node, text, parent_tags) if handler else text

    def process_text(self, el, parent_tags=None):
        parent_tags = parent_tags or set()
        text = str(el)
        if "pre" in parent_tags:
            return text
        if self.options["wrap"] or "_inline" in parent_tags:
            text = re.sub(r"[ \t\r\n\f]+", " ", text)
        else:
            text = re.sub(r"[ \t\f]+", " ", text)
            text = re.sub(r" *(?:[\r\n] *)+", "\n", text)
        trim_inside = should_remove_whitespace_inside(el.parent)
        if text[:1] in _HTML_SPACE:
            prev = _prev_block_content_sibling(el)
            if should_remove_whitespace_outside(prev) or (prev is None and trim_inside):
                text = text.lstrip(_HTML_SPACE)
        if text[-1:] in _HTML_SPACE:
            following = _next_block_content_sibling(el)
            if should_remove_whitespace_outside(following) or (following is None and trim_inside):
                text = text.rstrip(_HTML_SPACE)
        return self.escape(text, parent_tags)

    def get_conv_fn_cached(self, tag_name):
        if tag_name not in self.convert_fn_cache:
            self.convert_fn_cache[tag_name] = self.get_conv_fn(tag_name)
        return self.convert_fn_cache[tag_name]

    def get_conv_fn(self, tag_name):
        tag_name = tag_name.lower()
        if tag_name != "[document]" and not self.should_convert_tag(tag_name):
            return None
        name = re.sub(r"\W", "_", tag_name)
        handler = getattr(self, "convert_" + name, None)
        if handler is None:
            match = _HEADING.fullmatch(tag_name)
            if match:
                handler = partial(self.convert_hN, int(match[1]))
        return handler

    def should_convert_tag(self, tag):
        if self.options["convert"] is not None:
            return tag in self.options["convert"]
        return tag not in (self.options["strip"] or ())

    def convert__document_(self, el, text, parent_tags):
        mode = (self.options["strip_document"] or "").lower()
        if mode in {STRIP, LSTRIP}:
            text = text.lstrip("\n")
        if mode in {STRIP, RSTRIP}:
            text = text.rstrip("\n")
        return text

    def escape(self, text, parent_tags=None):
        if parent_tags and "_noformat" in parent_tags:
            return text
        if self.options["escape_misc"]:
            text = re.sub(r"([\\<>`~\[\]#|])", r"\\\1", text)
            text = re.sub(r"(?m)^( *)(\d+)([.)])(?=\s)", r"\1\2\\\3", text)
            text = re.sub(r"(?m)^( *)([-+=])(?=\s|\2)", r"\1\\\2", text)
        if self.options["escape_asterisks"]:
            text = text.replace("*", r"\*")
        if self.options["escape_underscores"]:
            text = text.replace("_", r"\_")
        return text

    def _em_symbol(self):
        symbol = self.options["strong_em_symbol"]
        return {"asterisk": ASTERISK, "underscore": UNDERSCORE}.get(symbol.lower(), symbol)

    convert_strong = convert_b = abstract_inline_conversion(lambda self: self._em_symbol() * 2)
    convert_i = convert_em = abstract_inline_conversion(lambda self: self._em_symbol())
    convert_s = convert_del = abstract_inline_conversion(lambda self: "~~")
    convert_q = abstract_inline_conversion(lambda self: '"')
    convert_sub = abstract_inline_conversion(lambda self: self.options["sub_symbol"])
    convert_sup = abstract_inline_conversion(lambda self: self.options["sup_symbol"])

    def convert_br(self, el, text, parent_tags):
        if "_inline" in parent_tags:
            return " "
        return "\\\n" if self.options["newline_style"].lower() == BACKSLASH else "  \n"

    def convert_code(self, el, text, parent_tags):
        if "_noformat" in parent_tags:
            return text
        prefix, suffix, body = chomp(text)
        if not body:
            return ""
        runs = re.findall(r"`+", body)
        fence = "`" * (1 + max(map(len, runs), default=0))
        if body.startswith("`") or body.endswith("`"):
            body = " " + body + " "
        return prefix + fence + body + fence + suffix

    convert_kbd = convert_samp = convert_code

    def convert_a(self, el, text, parent_tags):
        href = el.get("href")
        if not href or "_noformat" in parent_tags:
            return text
        prefix, suffix, label = chomp(text)
        if not label:
            return ""
        title = el.get("title") or (href if self.options["default_title"] else None)
        if self.options["autolinks"] and not title and label == self.escape(href, parent_tags):
            link = f"<{href}>"
        else:
            link = f"[{label}]({_destination(href, title)})"
        return prefix + link + suffix

    def _allow_media(self, parent_tags):
        return "_inline" not in parent_tags or bool(
            parent_tags.intersection(self.options["keep_inline_images_in"]))

    def convert_img(self, el, text, parent_tags):
        alt = el.get("alt", "")
        if not self._allow_media(parent_tags) or "_noformat" in parent_tags:
            return alt
        return f"![{alt}]({_destination(el.get('src', ''), el.get('title'))})"

    def convert_video(self, el, text, parent_tags):
        src = el.get("src")
        if not src:
            source = el.find("source", src=True)
            src = source.get("src") if source else None
        label = text.strip() or el.get("alt", "")
        if not src or not self._allow_media(parent_tags) or "_noformat" in parent_tags:
            return label
        if el.get("poster"):
            label = f"![{label}]({el['poster']})"
        return f"[{label}]({_destination(src, el.get('title'))})"

    def convert_p(self, el, text, parent_tags):
        text = text.strip()
        if not text:
            return ""
        if "_inline" in parent_tags:
            return " " + text + " "
        if self.options["wrap"]:
            # Keep explicit break markers outside the text passed to fill().
            segments = re.split(r"((?: {2}|\\)?\n)", text)
            wrapper = textwrap.TextWrapper(width=self.options["wrap_width"],
                                           break_long_words=False, break_on_hyphens=False)
            segments[::2] = [wrapper.fill(segment) for segment in segments[::2]]
            text = "".join(segments)
        return "\n\n" + text + "\n\n"

    def convert_div(self, el, text, parent_tags):
        body = text.strip()
        if not body:
            return ""
        if "_inline" in parent_tags:
            return " " + body + " "
        return "\n\n" + body + "\n\n"

    convert_article = convert_section = convert_div
    convert_aside = convert_header = convert_footer = convert_div
    convert_main = convert_nav = convert_figure = convert_div
    convert_caption = convert_figcaption = convert_div
    convert_dl = convert_div

    def convert_blockquote(self, el, text, parent_tags):
        body = text.strip()
        if not body:
            return ""
        if "_inline" in parent_tags:
            return " ".join(body.splitlines()) + " "
        quoted = "\n".join("> " + line for line in body.split("\n"))
        return "\n\n" + quoted + "\n\n"

    def convert_hr(self, el, text, parent_tags):
        return " " if "_inline" in parent_tags else "\n\n---\n\n"

    def convert_li(self, el, text, parent_tags):
        if "_inline" in parent_tags:
            return text.strip() + " "
        parent = el.parent
        if parent and parent.name == "ol":
            try:
                start = int(parent.get("start", 1))
            except (TypeError, ValueError):
                start = 1
            index = sum(1 for node in el.previous_siblings if getattr(node, "name", None) == "li")
            marker = f"{start + index}. "
        else:
            depth = sum(node.name in {"ul", "ol"} for node in el.parents)
            bullets = self.options["bullets"]
            if not bullets:
                raise ValueError("bullets must contain at least one marker")
            marker = bullets[max(0, depth - 1) % len(bullets)] + " "
        return _marked_lines(marker, text) + "\n"

    def convert_list(self, el, text, parent_tags):
        if "_inline" in parent_tags:
            return text
        body = text.strip("\n")
        if not body:
            return ""
        if "li" in parent_tags:
            return "\n" + body + "\n"
        end = "\n\n" if _next_block_content_sibling(el) is not None else "\n"
        return "\n\n" + body + end

    convert_ol = convert_ul = convert_list

    def convert_dt(self, el, text, parent_tags):
        term = " ".join(text.split())
        if "_inline" in parent_tags:
            return term + " "
        return "\n\n" + term + "\n"

    def convert_dd(self, el, text, parent_tags):
        if "_inline" in parent_tags:
            return text.strip() + " "
        return _marked_lines(":   ", text) + "\n"

    def convert_pre(self, el, text, parent_tags):
        if not text:
            return ""
        mode = (self.options["strip_pre"] or "").lower()
        if mode == STRIP:
            text = strip_pre(text)
        elif mode == STRIP_ONE:
            text = strip1_pre(text)
        callback = self.options["code_language_callback"]
        language = (callback(el) if callback else None) or self.options["code_language"] or ""
        longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
        fence = "`" * max(3, longest + 1)
        return f"\n\n{fence}{language}\n{text}\n{fence}\n\n"

    def convert_td(self, el, text, parent_tags):
        body = re.sub(r"\s*\n\s*", " ", text.strip())
        body = re.sub(r"(?<!\\)\|", r"\\|", body)
        return f" {body} |" + " |" * (_colspan(el) - 1)

    convert_th = convert_td

    def convert_tr(self, el, text, parent_tags):
        cells = el.find_all(["td", "th"], recursive=False)
        if not cells:
            return ""
        row = "|" + text + "\n"
        table = el.find_parent("table")
        if table is not None and table.find("tr") is not el:
            return row
        aligns = {"center": ":---:", "left": ":---", "right": "---:"}
        columns = []
        for cell in cells:
            separator = aligns.get(cell.get("align", "").lower(), "---")
            columns.extend([separator] * _colspan(cell))
        rule = "| " + " | ".join(columns) + " |\n"
        header = (el.parent.name == "thead" or all(cell.name == "th" for cell in cells)
                  or self.options["table_infer_header"])
        if header:
            return row + rule
        return "|" + " |" * len(columns) + "\n" + rule + row

    def convert_table(self, el, text, parent_tags):
        return "\n\n" + text.strip() + "\n\n"

    def convert_script(self, el, text, parent_tags):
        return ""

    convert_style = convert_script

    def underline(self, text, pad_char):
        text = text.strip()
        return "\n\n" + text + "\n" + pad_char * len(text) + "\n\n" if text else ""

    def convert_hN(self, n, el, text, parent_tags):
        text = text.strip()
        if not text or "_inline" in parent_tags:
            return text
        level = min(6, max(1, n))
        style = self.options["heading_style"].lower()
        if style in {UNDERLINED, "setext"} and level <= 2:
            return self.underline(text, "=" if level == 1 else "-")
        marks = "#" * level
        suffix = " " + marks if style == ATX_CLOSED else ""
        return f"\n\n{marks} {text}{suffix}\n\n"


def markdownify(html, **options):
    """Convert HTML using a new converter configured with the given options."""
    return MarkdownConverter(**options).convert(html)
