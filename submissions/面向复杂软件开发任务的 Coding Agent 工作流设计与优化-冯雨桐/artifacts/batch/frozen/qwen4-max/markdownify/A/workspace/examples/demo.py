"""Example usage of Python-Markdownify.

Run with: python examples/demo.py
"""

from bs4 import BeautifulSoup

from markdownify import (
    markdownify, MarkdownConverter,
    ATX, ATX_CLOSED, UNDERLINED, BACKSLASH, UNDERSCORE,
)


def main():
    # Basic conversion
    print(markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>'))
    # -> **Hello** [GitHub](http://github.com)

    # Tag control
    print(markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>', strip=['a']))
    print(markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>', convert=['b']))

    # Heading styles
    print(markdownify('<h1>Title</h1>', heading_style=ATX))
    print(markdownify('<h1>Title</h1>', heading_style=ATX_CLOSED))
    print(markdownify('<h1>Title</h1>', heading_style=UNDERLINED))

    # Lists
    print(markdownify('<ul><li>a</li><li>b</li></ul>'))
    print(markdownify('<ol start="3"><li>a</li><li>b</li></ol>'))

    # Tables
    print(markdownify('<table><tr><th>Name</th><th>Age</th></tr>'
                      '<tr><td>Jill</td><td>50</td></tr></table>'))

    # Code blocks
    print(markdownify('<pre>print("Hello")</pre>', code_language='python'))

    # Links and line breaks
    print(markdownify('<a href="https://google.com">https://google.com</a>'))
    print(markdownify('a<br />b', newline_style=BACKSLASH))
    print(markdownify('<b>bold</b>', strong_em_symbol=UNDERSCORE))

    # Custom converter
    class ImageBlockConverter(MarkdownConverter):
        def convert_img(self, el, text, parent_tags):
            return super().convert_img(el, text, parent_tags) + '\n\n'

    print(ImageBlockConverter().convert('<img src="/x.png" alt="Alt" />text'))

    # Converting a BeautifulSoup object
    soup = BeautifulSoup('<h1>Title</h1>', 'html.parser')
    print(MarkdownConverter(heading_style=ATX).convert_soup(soup))


if __name__ == '__main__':
    main()