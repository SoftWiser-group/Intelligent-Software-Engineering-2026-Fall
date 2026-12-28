"""Public conversion API examples and edge cases."""

from bs4 import BeautifulSoup
import pytest

from markdownify import (
    ATX, ATX_CLOSED, BACKSLASH, LSTRIP, RSTRIP, SETEXT, STRIP, STRIP_ONE,
    UNDERSCORE, MarkdownConverter, abstract_inline_conversion, chomp,
    markdownify, strip1_pre, strip_pre,
)
from markdownify import (
    _is_block_content_element, _next_block_content_sibling,
    _prev_block_content_sibling, _todict, should_remove_whitespace_inside,
    should_remove_whitespace_outside,
)


@pytest.mark.parametrize('options, expected', [
    ({}, '**Hello** [GitHub](http://github.com)'),
    ({'strip': ['a']}, '**Hello** GitHub'),
    ({'convert': ['b']}, '**Hello** GitHub'),
    ({'convert': []}, 'Hello GitHub'),
])
def test_first_example(options, expected):
    html = '<b>Hello</b> <a href="http://github.com">GitHub</a>'
    assert markdownify(html, **options) == expected


def test_conversion_filters_are_exclusive():
    with pytest.raises(ValueError, match='mutually exclusive'):
        MarkdownConverter(strip=[], convert=[])


def test_links_and_titles():
    url = 'https://example.com/Get_Involved'
    assert markdownify(f'<a href="{url}">{url}</a>') == f'<{url}>'
    assert markdownify('<a href="/elsewhere">Visit</a>', default_title=True) == (
        '[Visit](/elsewhere "/elsewhere")'
    )
    assert markdownify('<a href="/" title="The &quot;title&quot;">Link</a>') == (
        r'[Link](/ "The \"title\"")'
    )
    assert markdownify('<a href="https://example.com">https://example.com</a>', autolinks=False) == (
        '[https://example.com](https://example.com)'
    )
    assert markdownify('<a> anchor </a>') == ' anchor '


@pytest.mark.parametrize('style, expected', [
    (ATX, '# Title\n\n## Subtitle'),
    (ATX_CLOSED, '# Title #\n\n## Subtitle ##'),
    (SETEXT, 'Title\n=====\n\nSubtitle\n--------'),
])
def test_headings(style, expected):
    assert markdownify('<h1>Title</h1><h2>Subtitle</h2>', heading_style=style) == expected
    assert markdownify('<h10>A <strong>deep</strong> title</h10>') == '###### A **deep** title'


def test_inline_formatting():
    assert markdownify('<strong>strong</strong> <i>em</i>', strong_em_symbol=UNDERSCORE) == (
        '__strong__ _em_'
    )
    assert markdownify('<q>a <s>deleted</s> word</q>') == '"a ~~deleted~~ word"'
    assert markdownify('H<sub>2</sub>O and x<sup>2</sup>', sub_symbol='<sub>', sup_symbol='^') == (
        'H<sub>2</sub>O and x^2^'
    )
    assert markdownify(' <b> </b> ') == '  '
    assert markdownify(' <b> s </b> ') == '  **s**  '
    assert chomp(' bold ') == (' ', ' ', 'bold')


def test_media_and_inline_fallback():
    image = '<img src="photo.jpg" alt="Photo" title="A photo">'
    assert markdownify(image) == '![Photo](photo.jpg "A photo")'
    assert markdownify(f'<h2>{image}</h2>', heading_style=ATX) == '## Photo'
    assert markdownify(f'<h2>{image}</h2>', heading_style=ATX, keep_inline_images_in=['h2']) == (
        '## ![Photo](photo.jpg "A photo")'
    )
    assert markdownify('<video poster="cover.png"><source src="clip.mp4">Clip</video>') == (
        '[![Clip](cover.png)](clip.mp4)'
    )


def test_nested_lists_and_numbering():
    html = '''
<ul>
    <li>1
        <ul><li>a<ul><li>I</li><li>II</li></ul></li><li>b</li></ul>
    </li>
    <li>2</li>
</ul>'''
    assert markdownify(html, strip_document=None) == '\n\n* 1\n  + a\n    - I\n    - II\n  + b\n* 2\n'
    assert markdownify('<ol start="9"><li>a</li><li>b<ul><li>c</li></ul></li></ol>') == (
        '9. a\n10. b\n    * c'
    )
    assert markdownify('<ul><li><p>first para</p><p>second para</p></li></ul>', bullets='-') == (
        '- first para\n\n  second para'
    )


def test_table_header_alignment_colspan_and_content():
    html = '''<table><caption>People</caption><thead>
<tr><th colspan="2">Name</th><th style="text-align: right">Age</th></tr>
</thead><tbody><tr><td><b>Jill</b></td><td>Smith<br>Jones</td><td>50</td></tr>
</tbody></table>'''
    assert markdownify(html) == (
        'People\n\n| Name | | Age |\n| --- | --- | ---: |\n| **Jill** | Smith Jones | 50 |'
    )


def test_headerless_and_inferred_tables():
    html = '<table><tr><td>a|b</td><td>c</td></tr><tr><td>d</td><td>e</td></tr></table>'
    assert markdownify(html, table_infer_header=True) == '| a\\|b | c |\n| --- | --- |\n| d | e |'
    assert markdownify(html) == '|  |  |\n| --- | --- |\n| a\\|b | c |\n| d | e |'


def test_code_fencing_and_language():
    assert markdownify('<code>`backticks`</code>') == '`` `backticks` ``'
    assert markdownify('<code> a_<b>*b*</b> </code>', escape_misc=True) == ' `a_*b*` '
    html = '<pre class="python">  \n  <code>print("Hello")  \n````</code>\n  </pre>'
    converter = MarkdownConverter(code_language_callback=lambda el: el['class'][0])
    assert converter.convert(html) == '`````python\n  print("Hello")  \n````\n`````'
    assert markdownify('<pre>\n\n  Hello  \n\n</pre>', strip_pre=STRIP_ONE) == (
        '```\n\n  Hello  \n\n```'
    )
    assert strip_pre('  \n  Hello  \n  ') == '  Hello'
    assert strip1_pre('\r\n\n  Hello\n\r\n') == '\n  Hello\n'


def test_escape_options():
    assert markdownify('*hey* _there_') == r'\*hey\* \_there\_'
    assert markdownify('*hey* _there_', escape_asterisks=False, escape_underscores=False) == '*hey* _there_'
    assert markdownify('&lt;foo&gt; # ~~ `x` 1. x', escape_misc=True) == r'\<foo\> \# \~\~ \`x\` 1\. x'


@pytest.mark.parametrize('policy, expected', [
    (STRIP, 'Hello'), (LSTRIP, 'Hello\n\n'), (RSTRIP, '\n\nHello'),
    (None, '\n\nHello\n\n'),
])
def test_document_whitespace(policy, expected):
    assert markdownify('<p>Hello</p>', strip_document=policy) == expected


def test_block_whitespace_wrapping_and_breaks():
    assert markdownify(' a  b \n\n c ') == ' a b\nc '
    assert markdownify('<div>  \n  Hello  \n  </div>', strip_document=None) == '\n\nHello\n\n'
    assert markdownify('a<br>b<br>c') == 'a  \nb  \nc'
    assert markdownify('<p>a <br>\n b</p>') == 'a  \nb'
    assert markdownify('a<br>b', newline_style=BACKSLASH) == 'a\\\nb'
    assert markdownify('<p>One two three<br>four five</p>', wrap=True, wrap_width=7) == (
        'One two\nthree  \nfour\nfive'
    )
    assert markdownify('<blockquote><p>One</p><p>Two</p></blockquote><hr><p>End</p>') == (
        '> One\n> \n> Two\n\n---\n\nEnd'
    )


def test_convert_soup_and_sibling_helpers():
    soup = BeautifulSoup('<!doctype html><p>a</p> <!-- gap --> <b>bold</b> text', 'html.parser')
    original = str(soup)
    converter = MarkdownConverter(bs4_options={'features': 'html.parser'})
    assert converter.convert_soup(soup) == 'a\n\n**bold** text'
    assert str(soup) == original
    assert should_remove_whitespace_inside(soup.p)
    assert should_remove_whitespace_outside(soup.p)
    assert not should_remove_whitespace_inside(None)
    assert _prev_block_content_sibling(soup.b) is soup.p
    assert _next_block_content_sibling(soup.b) == ' text'
    assert _is_block_content_element(soup.b.next_sibling)
    assert not _is_block_content_element(soup.p.next_sibling)
    assert converter.convert('<script>bad()</script><style>p {}</style><p>safe</p>') == 'safe'


def test_custom_converters_and_option_snapshot():
    class CustomConverter(MarkdownConverter):
        class Options:
            heading_style = ATX

        convert_custom_tag = abstract_inline_conversion(lambda self: '<mark>')

        def convert_h1(self, el, text, parent_tags):
            return 'h1: ' + text

        def convert_hN(self, n, el, text, parent_tags):
            return f'h{n}: {text}'

    converter = CustomConverter()
    assert converter.convert('<custom-tag>text</custom-tag>') == '<mark>text</mark>'
    assert converter.convert('<h1>text</h1>') == 'h1: text'
    assert converter.convert('<h3>text</h3>') == 'h3: text'
    assert converter.get_conv_fn_cached('h3') is converter.get_conv_fn_cached('h3')
    assert converter.get_conv_fn_cached('unknown') is None
    assert _todict(MarkdownConverter.DefaultOptions)['wrap_width'] == 80
