from markdownify import MarkdownConverter


def md(html, **options):
    options = {'strip_document': None, **options}
    return MarkdownConverter(**options).convert(html)