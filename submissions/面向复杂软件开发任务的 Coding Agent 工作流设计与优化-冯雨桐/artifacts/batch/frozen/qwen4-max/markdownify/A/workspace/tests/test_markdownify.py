"""Tests for Python-Markdownify, derived from the project specification."""

import pytest
from bs4 import BeautifulSoup

from markdownify import (
    markdownify, MarkdownConverter,
    ATX, ATX_CLOSED, UNDERLINED, SETEXT, SPACES, BACKSLASH,
    ASTERISK, UNDERSCORE, LSTRIP, RSTRIP, STRIP, STRIP_ONE,
    abstract_inline_conversion, chomp, strip_pre, strip1_pre, _todict,
    should_remove_whitespace_inside, should_remove_whitespace_outside,
    _is_block_content_element, _prev_block_content_sibling,
    _next_block_content_sibling,
)

from .utils import md


def test_basic():
    assert markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>') \
        == '**Hello** [GitHub](http://github.com)'


def test_strip():
    assert markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>', strip=['a']) \
        == '**Hello** GitHub'


def test_convert():
    assert markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>', convert=['b']) \
        == '**Hello** GitHub'


def test_strip_convert_conflict():
    with pytest.raises(ValueError):
        markdownify('<b>x</b>', strip=['a'], convert=['b'])


def test_inline():
    assert md('<b>Yahoo</b>') == '**Yahoo**'
    assert md('<strong>Yahoo</strong>') == '**Yahoo**'
    assert md('<i>Yahoo</i>') == '*Yahoo*'
    assert md('<em>Yahoo</em>') == '*Yahoo*'
    assert md('<del>Yahoo</del>') == '~~Yahoo~~'
    assert md('<s>Yahoo</s>') == '~~Yahoo~~'
    assert md('<q>Yahoo</q>') == '"Yahoo"'
    assert md('<b>Yahoo</b>', strong_em_symbol=UNDERSCORE) == '__Yahoo__'
    assert md('<em>Yahoo</em>', strong_em_symbol=UNDERSCORE) == '_Yahoo_'
    assert md('<sub>sub</sub>', sub_symbol='~') == '~sub~'
    assert md('<sup>sup</sup>', sup_symbol='^') == '^sup^'


def test_links():
    assert md('<a href="https://google.com">https://google.com</a>') == '<https://google.com>'
    assert md('<a href="http://google.com" title="The &quot;Goog&quot;">Google</a>') \
        == '[Google](http://google.com "The \\"Goog\\"")'
    assert md('<a href="https://google.com">https://google.com</a>', default_title=True) \
        == '[https://google.com](https://google.com "https://google.com")'
    assert md('<a href="https://google.com">https://google.com</a>', autolinks=False) \
        == '[https://google.com](https://google.com)'
    assert md('<a href="https://community.kde.org/Get_Involved">https://community.kde.org/Get_Involved</a>') \
        == '<https://community.kde.org/Get_Involved>'


def test_headings():
    assert md('<h1>Title</h1><h2>Subtitle</h2>') == '\n\nTitle\n=====\n\nSubtitle\n--------\n\n'
    assert md('<h1>First</h1><h2>Second</h2>', heading_style=ATX) == '\n\n# First\n\n## Second\n\n'
    assert md('<h1>Title</h1>', heading_style=ATX_CLOSED) == '\n\n# Title #\n\n'
    assert md('<h10>Deep Title</h10>') == '\n\n###### Deep Title\n\n'
    assert md('<h1>A <strong>strong</strong> title</h1>', heading_style=ATX) \
        == '\n\n# A **strong** title\n\n'
    assert md('<h1>Title</h1>', heading_style=SETEXT) == '\n\nTitle\n=====\n\n'
    assert md('<h1>Title</h1>', heading_style='atx') == '\n\n# Title\n\n'


def test_images():
    assert md('<img src="/path/to/img.jpg" alt="Alt text" title="Optional title" />') \
        == '![Alt text](/path/to/img.jpg "Optional title")'
    assert md('<img src="/path/to/img.jpg" alt="Alt text" />') == '![Alt text](/path/to/img.jpg)'
    assert md('<p><img src="/x.png" alt="Alt" /></p>') == '\n\n![Alt](/x.png)\n\n'
    assert md('<a href="http://example.com"><img src="/x.png" alt="Alt" /></a>') \
        == '[Alt](http://example.com)'
    assert md('<a href="http://example.com"><img src="/x.png" alt="Alt" /></a>',
              keep_inline_images_in=['a']) \
        == '[![Alt](/x.png)](http://example.com)'


def test_lists():
    assert md('<ul><li>a</li><li>b</li></ul>') == '\n\n* a\n* b\n'
    assert md('<ol><li>a</li><li>b</li></ol>') == '\n\n1. a\n2. b\n'
    assert md('<ol start="3"><li>a</li><li>b</li></ol>') == '\n\n3. a\n4. b\n'
    assert md('<ul><li><p>first para</p><p>second para</p></li></ul>') \
        == '\n\n* first para\n\n  second para\n'


NESTED_HTML = """
<ul>
    <li>1
        <ul>
            <li>a
                <ul>
                    <li>I</li>
                    <li>II</li>
                </ul>
            </li>
            <li>b</li>
        </ul>
    </li>
    <li>2</li>
</ul>"""


def test_nested_lists():
    assert md(NESTED_HTML) == '\n\n* 1\n  + a\n    - I\n    - II\n  + b\n* 2\n'
    assert md(NESTED_HTML, bullets='-') == '\n\n- 1\n  - a\n    - I\n    - II\n  - b\n- 2\n'


TABLE_HTML = """<table>
    <tr>
        <th>Firstname</th>
        <th>Lastname</th>
        <th>Age</th>
    </tr>
    <tr>
        <td>Jill</td>
        <td>Smith</td>
        <td>50</td>
    </tr>
</table>"""


def test_tables():
    assert md(TABLE_HTML) == '\n\n| Firstname | Lastname | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |\n\n'


def test_table_with_html_content():
    html = TABLE_HTML.replace('<td>Jill</td>', '<td><b>Jill</b></td>') \
                     .replace('<td>Smith</td>', '<td><i>Smith</i></td>') \
                     .replace('<td>50</td>', '<td><a href="#">50</a></td>')
    assert md(html) == '\n\n| Firstname | Lastname | Age |\n| --- | --- | --- |\n| **Jill** | *Smith* | [50](#) |\n\n'


def test_table_colspan():
    html = TABLE_HTML.replace('<th>Firstname</th>\n        <th>Lastname</th>',
                              '<th colspan="2">Name</th>')
    assert md(html) == '\n\n| Name | | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |\n\n'


def test_table_infer_header():
    html = TABLE_HTML.replace('<th>', '<td>').replace('</th>', '</td>')
    assert md(html, table_infer_header=True) \
        == '\n\n| Firstname | Lastname | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |\n\n'
    assert md(html) == '\n\n|  |  |  |\n| --- | --- | --- |\n| Firstname | Lastname | Age |\n| Jill | Smith | 50 |\n\n'


def test_code():
    assert md('<pre>print("Hello World")</pre>') == '\n\n```\nprint("Hello World")\n```\n\n'
    assert md('<pre>print("Hello")</pre>', code_language='python') \
        == '\n\n```python\nprint("Hello")\n```\n\n'
    assert md('<code>print("Hello")</code>') == '`print("Hello")`'
    assert md('<code>`backticks`</code>') == '`` `backticks` ``'
    assert md('<pre><code>some code</code></pre>') == '\n\n```\nsome code\n```\n\n'


def test_code_language_callback():
    def lang_callback(el):
        if el.get('class') and 'python' in el['class']:
            return 'python'
        return None
    assert md('<pre class="python">print("Hello")</pre>', code_language_callback=lang_callback) \
        == '\n\n```python\nprint("Hello")\n```\n\n'


def test_strip_pre_helpers():
    assert strip_pre('\n\nfoo\n\n') == 'foo'
    assert strip1_pre('\n\nfoo\n\n') == '\nfoo\n'
    assert md('<pre>\nfoo\n</pre>', strip_pre=STRIP_ONE) == '\n\n```\nfoo\n```\n\n'
    assert md('<pre>\n\nfoo\n\n</pre>', strip_pre=STRIP_ONE) == '\n\n```\n\nfoo\n\n```\n\n'
    assert md('<pre>\n\nfoo\n\n</pre>', strip_pre=None) == '\n\n```\n\n\nfoo\n\n\n```\n\n'


def test_escapes():
    assert md('*hey*dude*') == r'\*hey\*dude\*'
    assert md('*hey*dude*', escape_asterisks=False) == '*hey*dude*'
    assert md('_hey_dude_') == r'\_hey\_dude\_'
    assert md('_hey_dude_', escape_underscores=False) == '_hey_dude_'
    assert md('&lt;foo&gt;', escape_misc=True) == r'\<foo\>'
    assert md('# foo', escape_misc=True) == r'\# foo'
    assert md('~~foo~~', escape_misc=True) == r'\~\~foo\~\~'
    assert md('`x`', escape_misc=True) == r'\`x\`'
    assert md('1. x', escape_misc=True) == r'1\. x'


def test_whitespace():
    assert md(' a  b \t\t c ') == ' a b c '
    assert md(' a  b \n\n c ') == ' a b\nc '
    assert markdownify('<p>Hello</p>') == 'Hello'
    assert markdownify('<p>Hello</p>', strip_document=LSTRIP) == 'Hello\n\n'
    assert markdownify('<p>Hello</p>', strip_document=RSTRIP) == '\n\nHello'
    assert markdownify('<p>Hello</p>', strip_document=None) == '\n\nHello\n\n'
    assert md('a<br />b<br />c') == 'a  \nb  \nc'
    assert md('a<br />b<br />c', newline_style=BACKSLASH) == 'a\\\nb\\\nc'
    assert md('<div>  \n  Hello  \n  </div>') == '\n\nHello\n\n'
    assert md(' <b> </b> ') == '  '
    assert md(' <b> s </b> ') == '  **s**  '


def test_blockquote():
    assert md('<blockquote>Foo</blockquote>') == '\n> Foo\n\n'
    assert md('<blockquote><blockquote>Foo</blockquote></blockquote>') == '\n> > Foo\n\n'


def test_hr():
    assert md('<hr/>') == '\n\n---\n\n'


def test_script_style():
    assert md('<script>var x = 1;</script>text') == 'text'
    assert md('<style>p {color: red;}</style>text') == 'text'


def test_custom_converters():
    class ImageBlockConverter(MarkdownConverter):
        def convert_img(self, el, text, parent_tags):
            return super().convert_img(el, text, parent_tags) + '\n\n'

    assert ImageBlockConverter(strip_document=None).convert('<img src="/path/to/img.jpg" alt="Alt text" />text') \
        == '![Alt text](/path/to/img.jpg)\n\ntext'

    class IgnoreParagraphsConverter(MarkdownConverter):
        def convert_p(self, el, text, parent_tags):
            return ''

    assert IgnoreParagraphsConverter().convert('<p>ignored</p>kept') == 'kept'

    class UnitTestConverter(MarkdownConverter):
        def convert_custom_tag(self, el, text, parent_tags):
            return "convert_custom_tag(): %s" % text

        def convert_h1(self, el, text, parent_tags):
            return "convert_h1: %s" % text

        def convert_hN(self, n, el, text, parent_tags):
            return "convert_hN(%d): %s" % (n, text)

    conv = UnitTestConverter()
    assert conv.convert('<custom-tag>text</custom-tag>') == 'convert_custom_tag(): text'
    assert conv.convert('<h1>text</h1>') == 'convert_h1: text'
    assert conv.convert('<h3>text</h3>') == 'convert_hN(3): text'


def test_convert_soup():
    converter = MarkdownConverter(heading_style=ATX, bullets='*+-')
    assert converter.convert('<h1>Title</h1><ul><li>Item</li></ul>') == '# Title\n\n* Item'
    soup = BeautifulSoup('<h1>Title</h1>', 'html.parser')
    assert converter.convert_soup(soup) == '# Title'


def test_abstract_inline_conversion():
    handler = abstract_inline_conversion(lambda self: '**')
    assert handler.__name__ == 'implementation'
    converter = MarkdownConverter(strong_em_symbol='*')
    assert converter.convert('<p><b> bold </b></p>') == '**bold**'


def test_chomp():
    assert chomp(' bold ') == (' ', ' ', 'bold')
    assert chomp('bold') == ('', '', 'bold')
    assert chomp('') == ('', '', '')


def test_todict():
    base_options = _todict(MarkdownConverter.DefaultOptions)
    assert base_options['wrap_width'] == 80
    assert base_options['escape_asterisks'] is True


def test_whitespace_guards():
    soup = BeautifulSoup('<div> text </div><pre> code </pre>', 'html.parser')
    assert should_remove_whitespace_inside(soup.div) is True
    assert should_remove_whitespace_outside(soup.pre) is True
    assert should_remove_whitespace_inside(None) is False
    assert should_remove_whitespace_outside(None) is False


def test_block_content_helpers():
    soup = BeautifulSoup('<p>a</p>\n<!-- gap -->\n<b>bold</b> text', 'html.parser')
    assert _is_block_content_element(soup.b) is True
    assert _is_block_content_element(soup.p) is True
    assert _prev_block_content_sibling(soup.b).name == 'p'
    assert str(_next_block_content_sibling(soup.b)) == ' text'
    assert _is_block_content_element('   ') is False


def test_definition_lists():
    assert md('<dl><dt>Term</dt><dd>Definition</dd></dl>') == '\n\nTerm\n:   Definition\n'


def test_video():
    assert md('<video src="movie.mp4">text</video>') == '[text](movie.mp4)'
    assert md('<video poster="poster.jpg" src="movie.mp4">text</video>') \
        == '[![text](poster.jpg)](movie.mp4)'
    assert md('<video><source src="movie.mp4">text</video>') == '[text](movie.mp4)'


def test_comments_and_doctype():
    assert md('<!DOCTYPE html><p>a</p><!-- comment -->') == '\n\na\n\n'


def test_wrap():
    assert md('a  b\t c', wrap=True) == 'a b c'

def test_more_edge_cases():
    assert md('<p>a</p><p>b</p>') == '\n\na\n\nb\n\n'
    assert md('a<b>b</b>c') == 'a**b**c'
    assert md('<b><i>x</i></b>') == '***x***'
    assert md('<a href="foo">*bar*</a>') == '[\\*bar\\*](foo)'
    assert md('<a href="foo_bar">foo_bar</a>') == '<foo_bar>'
    assert md('<ul><li>a<ul><li>b</li></ul></li></ul>') == '\n\n* a\n  + b\n'
    assert md('<ol><li>a<ol><li>b</li></ol></li></ol>') == '\n\n1. a\n   1. b\n'
    assert md('text<p>para</p>text') == 'text\n\npara\n\ntext'
    assert md('<h1>a<br>b</h1>', heading_style=ATX) == '\n\n# a b\n\n'
    assert md('<blockquote><p>a</p><p>b</p></blockquote>') == '\n> a\n> \n> b\n\n'
    assert md('<table><thead><tr><th>H</th></tr></thead><tbody><tr><td>x</td></tr></tbody></table>') \
        == '\n\n| H |\n| --- |\n| x |\n\n'
    assert md('<td><img src="x.png" alt="A"/></td>') == ' A |'
    assert md('<td><img src="x.png" alt="A"/></td>', keep_inline_images_in=['td']) == ' ![A](x.png) |'
    assert md('<h7>x</h7>', heading_style=ATX) == '\n\n###### x\n\n'
    assert md('<code>a ` b</code>') == '``a ` b``'
    assert md('<code>``x``</code>') == '` ``x`` `'
    assert md('a - b', escape_misc=True) == 'a \\- b'
    assert md('<ul><li>a</li></ul><p>p</p>') == '\n\n* a\n\np\n\n'
    assert md('<ul><li><pre>code</pre></li></ul>') == '\n\n* ```\n  code\n  ```\n'
    assert md('<pre><code class="language-python">x = 1</code></pre>', code_language='python') \
        == '\n\n```python\nx = 1\n```\n\n'
    assert MarkdownConverter(bs4_options={'features': 'html.parser'}).convert('<b>x</b>') == '**x**'
    assert MarkdownConverter(convert=['b']).convert('<p><b>x</b></p>') == '**x**'
    assert md('<table><caption>Caption</caption><tr><th>H</th></tr><tr><td>x</td></tr></table>') \
        == '\n\nCaption\n\n| H |\n| --- |\n| x |\n\n'
