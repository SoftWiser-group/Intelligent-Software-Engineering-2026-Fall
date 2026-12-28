from markdownify import MarkdownConverter


class ImageBlockConverter(MarkdownConverter):
    def convert_img(self, el, text, parent_tags):
        return super().convert_img(el, text, parent_tags) + '\n\n'


class IgnoreParagraphsConverter(MarkdownConverter):
    def convert_p(self, el, text, parent_tags):
        return ''


class UnitTestConverter(MarkdownConverter):
    def convert_custom_tag(self, el, text, parent_tags):
        return "convert_custom_tag(): %s" % text

    def convert_h1(self, el, text, parent_tags):
        return "convert_h1: %s" % text

    def convert_hN(self, n, el, text, parent_tags):
        return "convert_hN(%d): %s" % (n, text)


def md(html, **options):
    return MarkdownConverter(**options).convert(html)
