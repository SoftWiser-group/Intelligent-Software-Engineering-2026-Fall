"""Small helpers shared by the test suite."""

from markdownify import MarkdownConverter


def md(html, **options):
    return MarkdownConverter(**options).convert(html)
