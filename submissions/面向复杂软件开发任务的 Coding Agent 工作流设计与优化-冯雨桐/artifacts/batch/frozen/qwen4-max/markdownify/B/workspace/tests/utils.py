from markdownify import MarkdownConverter


def md(html, **options):
    return MarkdownConverter(**options).convert(html)
