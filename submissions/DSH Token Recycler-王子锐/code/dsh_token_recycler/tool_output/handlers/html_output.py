"""Extract a localized article using visible text, structure and link density."""
from dataclasses import dataclass
from html.parser import HTMLParser
import re

from ..packing import ranked_lines


SKIP = {"script", "style", "template", "noscript", "nav", "footer", "aside", "form", "svg", "canvas"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
BLOCK = {"article", "main", "section", "div", "p", "li", "pre", "blockquote", "h1", "h2", "h3", "h4", "tr", "br"}
POSITIVE = re.compile(r"(?:article|story|post-body|entry-content|page-content|article-body)", re.I)
NEGATIVE = re.compile(r"(?:^|[\s_-])(?:nav|sidebar|footer|promo|comments?|breadcrumb|menu|cookie|share)(?:$|[\s_-])", re.I)
MARKUP_QUERY = re.compile(r"\b(?:href|xpath|css selector|html attributes?|form fields?)\b|表单字段|超链接地址|网页源码", re.I)


@dataclass
class Frame:
    tag: str
    start: int
    chars: int
    links: int
    paragraphs: int
    rank: int
    skip: bool


class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.parts = []
        self.regions = []
        self.chars = self.links = self.paragraphs = self.anchors = 0
        self.has_form = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        labels = (attrs.get("class") or "") + " " + (attrs.get("id") or "")
        inside_noise = bool(self.stack and self.stack[-1].skip)
        if tag == "form" and not inside_noise:
            self.has_form = True
        skip = inside_noise or (
            tag in SKIP or "hidden" in attrs or attrs.get("aria-hidden") == "true"
            or bool(NEGATIVE.search(labels))
        )
        if not skip and tag in BLOCK:
            self.parts.append("\n")
        if tag in VOID:
            return
        if len(self.stack) >= 256:
            raise ValueError("HTML nesting exceeds parser limit")
        rank = {"article": 4, "main": 3, "section": 1, "div": 1}.get(tag, 0)
        if rank and POSITIVE.search(labels):
            rank = max(rank, 3)
        self.stack.append(Frame(tag, len(self.parts), self.chars, self.links,
                                self.paragraphs, rank, skip))
        if not skip:
            self.anchors += int(tag == "a")
            self.paragraphs += int(tag == "p")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if not any(frame.tag == tag for frame in reversed(self.stack)):
            return
        while self.stack:
            frame = self.stack.pop()
            if not frame.skip:
                self.anchors -= int(frame.tag == "a")
                length = self.chars - frame.chars
                links = self.links - frame.links
                paragraphs = self.paragraphs - frame.paragraphs
                if frame.rank and length and links * 2 < length and (frame.rank >= 3 or paragraphs >= 2):
                    score = (length - links) * (1 + frame.rank / 2)
                    self.regions.append((score, frame.start, len(self.parts), frame.tag))
                if frame.tag in BLOCK:
                    self.parts.append("\n")
            if frame.tag == tag:
                break

    def handle_data(self, data):
        if not self.stack or self.stack[-1].skip:
            return
        self.parts.append(re.sub(r"\s+", " ", data))
        size = len(data.strip())
        self.chars += size
        if self.anchors:
            self.links += size


def compress(raw, question, budget, counter, *, command="", tool="", variant=""):
    if MARKUP_QUERY.search(question):
        return None
    parser = ArticleParser()
    try:
        parser.feed(raw)
        parser.close()
    except (ValueError, AssertionError):
        return None
    articles = [r for r in parser.regions if r[3] == "article"]
    if not parser.regions or (parser.has_form and not articles):
        return None
    regions = articles or parser.regions
    score, start, end, _ = max(regions)
    # Several similarly sized, disjoint stories usually form an index page.
    if any(s >= score * .7 and (b <= start or a >= end) for s, a, b, _ in regions):
        return None
    lines = [line.strip() for line in "".join(parser.parts[start:end]).split("\n") if line.strip()]
    visible = "\n".join(lines)
    if len(visible.encode("utf-8")) < 200:
        return None
    if counter.text(visible) <= budget:
        return visible
    words = set(re.findall(r"\w+", question.casefold()))
    def hits(index):
        return len(words.intersection(re.findall(r"\w+", lines[index].casefold())))
    priorities = sorted(range(len(lines)), key=hits, reverse=True)
    return ranked_lines(lines, priorities, budget, counter)
