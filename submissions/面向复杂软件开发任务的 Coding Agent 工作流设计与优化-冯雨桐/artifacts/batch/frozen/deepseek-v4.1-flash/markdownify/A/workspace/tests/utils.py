"""Small helpers shared by the example tests."""

from markdownify import markdownify


def md(html, **options):
    """Convert HTML, retaining surrounding block whitespace by default.

    Most conversion tests compare complete block output (including the blank
    lines that separate Markdown blocks), while the library's public default
    strips those outer line breaks from the final document.
    """

    options.setdefault("strip_document", None)
    return markdownify(html, **options)
