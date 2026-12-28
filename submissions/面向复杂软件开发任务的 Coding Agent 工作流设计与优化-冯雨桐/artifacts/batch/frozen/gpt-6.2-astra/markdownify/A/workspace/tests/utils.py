from markdownify import markdownify


def md(html, **options):
    """Render block examples with their surrounding blank lines visible."""
    options.setdefault('strip_document', None)
    return markdownify(html, **options)
