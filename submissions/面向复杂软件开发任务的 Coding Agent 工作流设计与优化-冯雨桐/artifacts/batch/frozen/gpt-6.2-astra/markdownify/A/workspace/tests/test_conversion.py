import pytest
from bs4 import BeautifulSoup

from markdownify import (
    ATX, ATX_CLOSED, BACKSLASH, LSTRIP, RSTRIP, STRIP, STRIP_ONE,
    MarkdownConverter, _next_block_content_sibling, _prev_block_content_sibling,
    _todict, abstract_inline_conversion, chomp, markdownify,
    should_remove_whitespace_inside, should_remove_whitespace_outside,
)
from .utils import md


@pytest.mark.parametrize(('html', 'expected', 'options'), [
    ('<b>Hello</b> <a href="http://github.com">GitHub</a>', '**Hello** [GitHub](http://github.com)', {}),
    ('<b>Hello</b> <i>world</i>', '**Hello** world', {'strip': ['i']}),
    ('<b>Hello</b> <i>world</i>', 'Hello *world*', {'convert': ['i']}),
    ('<a href="https://a/b_c">https://a/b_c</a>', '<https://a/b_c>', {}),
    ('<a href="x" title="&quot;y&quot;"> a </a>', ' [a](x "\\"y\\"") ', {}),
    ('<a href="x">x</a>', '[x](x "x")', {'default_title': True}),
    ('<a href="x">x</a>', '[x](x)', {'autolinks': False}),
    ('<h1>A <em>new</em> title</h1>', '# A *new* title', {'heading_style': ATX}),
    ('<h10>A</h10>', '###### A ######', {'heading_style': ATX_CLOSED}),
    ('<h1>A</h1><h2>B</h2>', 'A\n=\n\nB\n-', {}),
    ('<p>a<br>b</p>', 'a\\\nb', {'newline_style': BACKSLASH}),
    ('<p>a<br>b</p>', 'a  \nb', {}),
    ('<blockquote><p>a</p><p>b</p></blockquote>', '> a\n> \n> b', {}),
    ('<img src="a" alt="b" title="c">', '![b](a "c")', {}),
    ('<h3><img src="a" alt="b"></h3>', '### b', {}),
    ('<h3><img src="a" alt="b"></h3>', '### ![b](a)', {'keep_inline_images_in': ['h3']}),
    ('<video poster="p"><source src="s">Clip</video>', '[![Clip](p)](s)', {}),
    ('<pre><code>_a_  *b*</code></pre>', '```py\n_a_  *b*\n```', {'code_language': 'py'}),
    ('<pre class="cpp">\n\nx\n\n</pre>', '```cpp\n\nx\n\n```', {'strip_pre': STRIP_ONE,
                                                                      'code_language_callback': lambda el: el['class'][0]}),
    ('<pre>  \n  Hello  \n  </pre>', '```\n  Hello\n```', {}),
    ('<code>`x`</code>', '`` `x` ``', {}),
    ('<code><b>*x*</b></code>', '`*x*`', {}),
    ('<del>a</del><sub>b</sub>', '~~a~~<sub>b</sub>', {'sub_symbol': '<sub>'}),
    ('<s>x</s><q>y</q>', '~~x~~"y"', {}),
    ('<script>a()</script><!--x--><style>x{}</style>', '', {}),
    ('_hi_ *bye*', r'\_hi\_ \*bye\*', {}),
    ('_hi_ *bye*', '_hi_ *bye*', {'escape_asterisks': False, 'escape_underscores': False}),
    ('1. ~~foo~~ &lt;bar&gt;', r'1\. \~\~foo\~\~ \<bar\>', {'escape_misc': True}),
    (' a  b \n\n c ', ' a b\nc ', {}),
    (' <b> s </b> ', '  **s**  ', {}),
    (' <b> </b> ', '  ', {}),
    ('<p>some long\n words</p>', 'some long\nwords', {'wrap': True, 'wrap_width': 10}),
])
def test_render(html, expected, options):
    assert markdownify(html, **options) == expected


@pytest.mark.parametrize(('policy', 'expected'), [
    (STRIP, 'Hello'), (LSTRIP, 'Hello\n\n'), (RSTRIP, '\n\nHello'), (None, '\n\nHello\n\n'),
])
def test_document(policy, expected):
    assert markdownify('<p>Hello</p>', strip_document=policy) == expected


def test_lists():
    html = '<ul><li>1\n<ul><li>a<ul><li>I</li><li>II</li></ul></li><li>b</li></ul></li><li>2</li></ul>'
    assert md(html) == '\n\n* 1\n  + a\n    - I\n    - II\n  + b\n* 2\n'
    assert md('<ol start="9"><li>A</li><li><p>B</p><p>C</p></li></ol>') == '\n\n9. A\n10. B\n\n    C\n'


def test_tables():
    html = '<table><thead><tr><th colspan="2">Name</th><th>Age</th></tr></thead>\n<tbody><tr><td><b>J</b></td><td>S</td><td>50</td></tr></tbody></table>'
    assert md(html) == '\n\n| Name | | Age |\n| --- | --- | --- |\n| **J** | S | 50 |\n\n'
    first = '<table><tr><td>A</td><td>B</td></tr></table>'
    assert markdownify(first) == '| | |\n| --- | --- |\n| A | B |'
    assert markdownify(first, table_infer_header=True) == '| A | B |\n| --- | --- |'


def test_table_alignment_and_literal_pipes():
    html = '<table><tr><th align="right">Count</th></tr><tr><td><p>a</p><p>b|c</p></td></tr></table>'
    assert markdownify(html) == '| Count |\n| ---: |\n| a b\\|c |'


def test_custom_handlers():
    class Converter(MarkdownConverter):
        class Options:
            strong_em_symbol = '_'

        def convert_special_tag(self, el, text, parent_tags):
            assert 'h1' in parent_tags
            return text.upper()

        def convert_h1(self, el, text, parent_tags):
            return '(' + text + ')'

        def convert_hN(self, n, el, text, parent_tags):
            return str(n) + text

    converter = Converter(bs4_options={'features': 'html.parser'})
    soup = converter.parse('<h1><special-tag>a</special-tag></h1><h2><i>b</i></h2>')
    assert isinstance(soup, BeautifulSoup)
    assert converter.convert_soup(soup) == '(A)2_b_'
    assert converter.get_conv_fn_cached('h2') is converter.get_conv_fn_cached('h2')
    with pytest.raises(ValueError):
        Converter(strip=[], convert=[])


def test_helpers():
    assert _todict(MarkdownConverter.DefaultOptions)['wrap_width'] == 80
    assert abstract_inline_conversion(lambda self: '**').__name__ == 'implementation'
    assert chomp(' bold ') == (' ', ' ', 'bold')
    soup = BeautifulSoup('<p>a</p>\n<!-- gap -->\n<b>bold</b> text<pre>x</pre>', 'html.parser')
    assert _prev_block_content_sibling(soup.b) is soup.p
    assert _next_block_content_sibling(soup.b) == ' text'
    assert should_remove_whitespace_inside(soup.p)
    assert should_remove_whitespace_outside(soup.pre)
    assert not should_remove_whitespace_inside(soup.pre)
    assert not should_remove_whitespace_outside(None)
