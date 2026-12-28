"""Focused tests mirroring the benchmark contract matrix (C1-C11)."""
import pytest
from bs4 import BeautifulSoup

from markdownify import (
    markdownify, MarkdownConverter,
    ATX, ATX_CLOSED, UNDERLINED, SETEXT, SPACES, BACKSLASH,
    ASTERISK, UNDERSCORE, LSTRIP, RSTRIP, STRIP, STRIP_ONE,
    abstract_inline_conversion, chomp, strip_pre, strip1_pre, _todict,
    should_remove_whitespace_inside, should_remove_whitespace_outside,
    _is_block_content_element, _prev_block_content_sibling, _next_block_content_sibling,
)
from tests.utils import md


# C1: facade, converter, options
def test_basic():
    assert markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>') == '**Hello** [GitHub](http://github.com)'


def test_strip():
    assert markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>', strip=['a']) == '**Hello** GitHub'


def test_convert():
    assert markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>', convert=['b']) == '**Hello** GitHub'


def test_strip_convert_conflict():
    with pytest.raises(ValueError):
        MarkdownConverter(strip=['a'], convert=['b'])


def test_convert_soup():
    soup = BeautifulSoup('<h1>Title</h1>', 'html.parser')
    assert MarkdownConverter().convert_soup(soup) == 'Title\n====='
    converter = MarkdownConverter(heading_style='ATX', bullets='*+-')
    assert converter.convert('<h1>Title</h1><ul><li>Item</li></ul>') == '# Title\n\n* Item'


def test_bs4_options_str_and_dict():
    assert markdownify('<b>x</b>', bs4_options='html.parser') == '**x**'
    assert markdownify('<b>x</b>', bs4_options={'features': 'html.parser'}) == '**x**'


# C2: links
def test_autolink():
    assert md('<a href="https://google.com">https://google.com</a>') == '<https://google.com>'


def test_autolink_underscore():
    assert md('<a href="https://community.kde.org/Get_Involved">https://community.kde.org/Get_Involved</a>') == '<https://community.kde.org/Get_Involved>'


def test_link_title():
    assert md('<a href="http://google.com" title="The &quot;Goog&quot;">Google</a>') == '[Google](http://google.com "The \\"Goog\\"")'


def test_default_title():
    assert md('<a href="https://google.com">https://google.com</a>', default_title=True) == '[https://google.com](https://google.com "https://google.com")'


def test_no_autolinks():
    assert md('<a href="https://google.com">https://google.com</a>', autolinks=False) == '[https://google.com](https://google.com)'


# C3: headings
def test_headings_underlined():
    assert md('<h1>Title</h1><h2>Subtitle</h2>') == 'Title\n=====\n\nSubtitle\n-----'
    assert md('<h1>Title</h1><h2>Subtitle</h2>', strip_document=None) == '\n\nTitle\n=====\n\nSubtitle\n-----\n\n'


def test_headings_atx():
    assert md('<h1>First</h1><h2>Second</h2>', heading_style=ATX) == '# First\n\n## Second'


def test_headings_atx_closed():
    assert md('<h1>Title</h1>', heading_style=ATX_CLOSED) == '# Title #'


def test_setext_alias():
    assert SETEXT == UNDERLINED


def test_heading_clamp():
    assert md('<h10>Deep Title</h10>') == '###### Deep Title'


def test_heading_nested():
    assert md('<h1>A <strong>strong</strong> title</h1>', heading_style=ATX) == '# A **strong** title'


# C4: lists
def test_ul():
    assert md('<ul><li>a</li><li>b</li></ul>') == '* a\n* b'
    assert md('<ul><li>a</li><li>b</li></ul>', strip_document=None) == '\n\n* a\n* b\n'


def test_ol():
    assert md('<ol><li>a</li><li>b</li></ol>') == '1. a\n2. b'


def test_ol_start():
    assert md('<ol start="3"><li>a</li><li>b</li></ol>') == '3. a\n4. b'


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


def test_nested_list():
    assert md(NESTED_HTML) == '* 1\n  + a\n    - I\n    - II\n  + b\n* 2'


def test_nested_list_custom_bullets():
    assert md(NESTED_HTML, bullets='-') == '- 1\n  - a\n    - I\n    - II\n  - b\n- 2'


def test_li_paragraphs():
    assert md('<ul><li><p>first para</p><p>second para</p></li></ul>') == '* first para\n\n  second para'


# C5: tables
TABLE = """<table>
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


def test_table():
    assert md(TABLE) == '| Firstname | Lastname | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |'


def test_table_colspan():
    html = TABLE.replace('<th>Firstname</th>\n        <th>Lastname</th>', '<th colspan="2">Name</th>')
    assert md(html) == '| Name | | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |'


def test_table_infer_header():
    html = TABLE.replace('<th>', '<td>').replace('</th>', '</td>')
    assert md(html, table_infer_header=True) == '| Firstname | Lastname | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |'


# C6: code
def test_pre():
    assert md('<pre>print("Hello World")</pre>') == '```\nprint("Hello World")\n```'


def test_pre_language():
    assert md('<pre>print("Hello")</pre>', code_language='python') == '```python\nprint("Hello")\n```'


def test_pre_language_callback():
    def lang_callback(el):
        if el.get('class') and 'python' in el['class']:
            return 'python'
        return None
    assert md('<pre class="python">print("Hello")</pre>', code_language_callback=lang_callback) == '```python\nprint("Hello")\n```'


def test_inline_code():
    assert md('<code>print("Hello")</code>') == '`print("Hello")`'


def test_code_backticks():
    assert md('<code>`backticks`</code>') == '`` `backticks` ``'


def test_strip_pre():
    assert md('<pre>  \n  Hello  \n  </pre>', strip_pre=STRIP) == '```\n  Hello\n```'
    assert strip_pre('\n\ncode\n\n') == 'code'
    assert strip1_pre('\ncode\n') == 'code'
    assert strip1_pre('\n\ncode\n\n') == '\ncode\n'


# C7: escaping
def test_escape_asterisks():
    assert md('*hey*dude*') == r'\*hey\*dude\*'
    assert md('*hey*dude*', escape_asterisks=False) == '*hey*dude*'


def test_escape_underscores():
    assert md('_hey_dude_') == r'\_hey\_dude\_'
    assert md('_hey_dude_', escape_underscores=False) == '_hey_dude_'


def test_escape_misc():
    assert md('&lt;foo&gt;', escape_misc=True) == r'\<foo\>'
    assert md('# foo', escape_misc=True) == r'\# foo'
    assert md('~~foo~~', escape_misc=True) == r'\~\~foo\~\~'
    assert md('`x`', escape_misc=True) == r'\`x\`'
    assert md('1. x', escape_misc=True) == r'1\. x'


# C8: whitespace
def test_whitespace_normalization():
    assert md(' a  b \t\t c ') == ' a b c '
    assert md(' a  b \n\n c ') == ' a b\nc '


def test_strip_document():
    assert MarkdownConverter.DefaultOptions.strip_document == STRIP
    assert md('<p>Hello</p>') == 'Hello'
    assert md('<p>Hello</p>', strip_document=STRIP) == 'Hello'
    assert md('<p>Hello</p>', strip_document=LSTRIP) == 'Hello\n\n'
    assert md('<p>Hello</p>', strip_document=RSTRIP) == '\n\nHello'
    assert md('<p>Hello</p>', strip_document=None) == '\n\nHello\n\n'


def test_newline_styles():
    assert md('a<br />b<br />c') == 'a  \nb  \nc'
    assert md('a<br />b<br />c', newline_style=BACKSLASH) == 'a\\\nb\\\nc'


def test_div_whitespace():
    assert md('<div>  \n  Hello  \n  </div>') == 'Hello'


def test_inline_spaces():
    assert md(' <b> </b> ') == '  '
    assert md(' <b> s </b> ') == '  **s**  '


# C9: inline closure helpers
def test_chomp():
    assert chomp(' bold ') == (' ', ' ', 'bold')


def test_abstract_inline_conversion():
    handler = abstract_inline_conversion(lambda self: '**')
    assert handler.__name__ == 'implementation'
    assert MarkdownConverter(strong_em_symbol='*').convert('<p><b> bold </b></p>') == '**bold**'


# C10: discovery / custom converters
def test_custom_converters():
    class UnitTestConverter(MarkdownConverter):
        def convert_custom_tag(self, el, text, parent_tags):
            return "convert_custom_tag(): %s" % text

        def convert_h1(self, el, text, parent_tags):
            return "convert_h1: %s" % text

        def convert_hN(self, n, el, text, parent_tags):
            return "convert_hN(%d): %s" % (n, text)

    assert UnitTestConverter().convert('<custom-tag>text</custom-tag>') == 'convert_custom_tag(): text'
    assert UnitTestConverter().convert('<h1>text</h1>') == 'convert_h1: text'
    assert UnitTestConverter().convert('<h3>text</h3>') == 'convert_hN(3): text'


def test_custom_img_converter():
    class ImageBlockConverter(MarkdownConverter):
        def convert_img(self, el, text, parent_tags):
            return super().convert_img(el, text, parent_tags) + '\n\n'

    assert ImageBlockConverter().convert('<img src="/path/to/img.jpg" alt="Alt text" />text') == '![Alt text](/path/to/img.jpg)\n\ntext'


def test_should_convert_tag():
    assert MarkdownConverter(strip=['a']).should_convert_tag('a') is False
    assert MarkdownConverter(convert=['b']).should_convert_tag('a') is False
    assert MarkdownConverter(convert=['b']).should_convert_tag('b') is True


# C11: media / misc
def test_img():
    assert md('<img src="/path/to/img.jpg" alt="Alt text" title="Optional title" />') == '![Alt text](/path/to/img.jpg "Optional title")'


def test_inline_img_fallback():
    assert md('<p><img src="/x.jpg" alt="Alt text" /></p>') == 'Alt text'
    assert markdownify('<p><img src="/i.png" alt="Alt"></p>') == 'Alt'
    assert md('<p><img src="/x.jpg" alt="Alt text" /></p>', keep_inline_images_in=['p']) == '![Alt text](/x.jpg)'


def test_del_q_script_style():
    assert md('<del>deleted text</del>') == '~~deleted text~~'
    assert md('<s>gone</s>') == '~~gone~~'
    assert md('<q>quoted</q>') == '"quoted"'
    assert md('<script>var x = 1;</script>') == ''
    assert md('<style>p { color: red; }</style>') == ''


def test_sub_sup():
    assert md('a<sub>b</sub>c', sub_symbol='~') == 'a~b~c'
    assert md('a<sup>b</sup>c', sup_symbol='^') == 'a^b^c'


def test_video():
    assert md('<video src="movie.mp4" poster="poster.jpg">text</video>') == '[![text](poster.jpg)](movie.mp4)'
    assert md('<video><source src="movie.mp4">text</video>') == '[text](movie.mp4)'


def test_blockquote_hr():
    assert md('<blockquote>Hello</blockquote>') == '> Hello'
    assert md('<hr/>') == '---'


# Node 12/13/14 helpers
def test_todict():
    base = _todict(MarkdownConverter.DefaultOptions)
    assert base['wrap_width'] == 80
    assert base['escape_asterisks'] is True


def test_whitespace_guards():
    soup = BeautifulSoup('<div> text </div><pre> code </pre>', 'html.parser')
    assert should_remove_whitespace_inside(soup.div) is True
    assert should_remove_whitespace_outside(soup.pre) is True
    assert should_remove_whitespace_inside(None) is False
    assert should_remove_whitespace_outside(None) is False


def test_sibling_navigation():
    soup = BeautifulSoup('<p>a</p>\n<!-- gap -->\n<b>bold</b> text', 'html.parser')
    assert _is_block_content_element(soup.b) is True
    assert _prev_block_content_sibling(soup.b).name == 'p'
    assert str(_next_block_content_sibling(soup.b)) == ' text'
