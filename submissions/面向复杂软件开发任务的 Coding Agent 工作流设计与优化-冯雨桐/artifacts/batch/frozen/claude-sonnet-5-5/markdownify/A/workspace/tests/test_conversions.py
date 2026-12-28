import subprocess
import sys

import pytest
from bs4 import BeautifulSoup

from markdownify import (
    ATX, ATX_CLOSED, UNDERLINED, SPACES, BACKSLASH, ASTERISK, UNDERSCORE,
    LSTRIP, RSTRIP, STRIP, STRIP_ONE, MarkdownConverter, markdownify,
    abstract_inline_conversion, chomp, _todict,
    should_remove_whitespace_inside, should_remove_whitespace_outside,
    _is_block_content_element, _prev_block_content_sibling,
    _next_block_content_sibling,
)
from markdownify.main import main
from .utils import md, ImageBlockConverter, IgnoreParagraphsConverter, UnitTestConverter

NESTED = """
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


def test_basic():
    html = '<b>Hello</b> <a href="http://github.com">GitHub</a>'
    assert markdownify(html) == '**Hello** [GitHub](http://github.com)'
    assert markdownify(html, strip=['a']) == '**Hello** GitHub'
    assert markdownify(html, convert=['b']) == '**Hello** GitHub'


def test_strip_and_convert_exclusive():
    with pytest.raises(ValueError):
        markdownify('x', strip=['a'], convert=['b'])


def test_inline_tags():
    assert md('<img src="/path/to/img.jpg" alt="Alt text" title="Optional title" />') == \
        '![Alt text](/path/to/img.jpg "Optional title")'
    assert md('<code>print("Hello")</code>') == '`print("Hello")`'
    assert md('<del>deleted text</del>') == '~~deleted text~~'
    assert md('<code>`backticks`</code>') == '`` `backticks` ``'


def test_links():
    assert md('<a href="https://google.com">https://google.com</a>') == '<https://google.com>'
    assert md('<a href="http://google.com" title="The &quot;Goog&quot;">Google</a>') == \
        '[Google](http://google.com "The \\"Goog\\"")'
    assert md('<a href="https://google.com">https://google.com</a>', default_title=True) == \
        '[https://google.com](https://google.com "https://google.com")'
    assert md('<a href="https://google.com">https://google.com</a>', autolinks=False) == \
        '[https://google.com](https://google.com)'
    url = 'https://community.kde.org/Get_Involved'
    assert md('<a href="%s">%s</a>' % (url, url)) == '<%s>' % url


def test_headings():
    assert md('<h1>Title</h1><h2>Subtitle</h2>', strip_document=None) == '\n\nTitle\n=====\n\nSubtitle\n--------\n\n'.replace(
        '--------', '-' * 8)
    assert md('<h1>First</h1><h2>Second</h2>', heading_style=ATX, strip_document=None) == '\n\n# First\n\n## Second\n\n'
    assert md('<h1>Title</h1>', heading_style=ATX_CLOSED, strip_document=None) == '\n\n# Title #\n\n'
    assert md('<h10>Deep Title</h10>', strip_document=None) == '\n\n###### Deep Title\n\n'
    assert md('<h1>A <strong>strong</strong> title</h1>', heading_style=ATX, strip_document=None) == '\n\n# A **strong** title\n\n'
    assert md('<h1>Title</h1>', heading_style='ATX', strip_document=None) == '\n\n# Title\n\n'


def test_lists():
    assert md('<ul><li>a</li><li>b</li></ul>', strip_document=None) == '\n\n* a\n* b\n'
    assert md('<ol><li>a</li><li>b</li></ol>', strip_document=None) == '\n\n1. a\n2. b\n'
    assert md(NESTED, strip_document=None) == '\n\n* 1\n  + a\n    - I\n    - II\n  + b\n* 2\n'
    assert md(NESTED, bullets='-', strip_document=None) == '\n\n- 1\n  - a\n    - I\n    - II\n  - b\n- 2\n'
    assert md('<ol start="3"><li>a</li><li>b</li></ol>', strip_document=None) == '\n\n3. a\n4. b\n'
    assert md('<ul><li><p>first para</p><p>second para</p></li></ul>', strip_document=None) == \
        '\n\n* first para\n\n  second para\n'


def test_tables():
    assert md(TABLE, strip_document=None) == '\n\n| Firstname | Lastname | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |\n\n'
    html = TABLE.replace('<td>Jill', '<td><b>Jill</b>').replace('<td>Smith', '<td><i>Smith</i>') \
        .replace('<td>50', '<td><a href="#">50</a>')
    assert md(html, strip_document=None) == ('\n\n| Firstname | Lastname | Age |\n| --- | --- | --- |\n'
                        '| **Jill** | *Smith* | [50](#) |\n\n')
    html = TABLE.replace('<th>Firstname</th>\n        <th>Lastname</th>', '<th colspan="2">Name</th>')
    assert md(html, strip_document=None) == '\n\n| Name | | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |\n\n'
    html = TABLE.replace('th>', 'td>')
    assert md(html, table_infer_header=True, strip_document=None) == \
        '\n\n| Firstname | Lastname | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |\n\n'


def test_code():
    assert md('<pre>print("Hello World")</pre>', strip_document=None) == '\n\n```\nprint("Hello World")\n```\n\n'
    assert md('<pre>print("Hello")</pre>', code_language='python', strip_document=None) == '\n\n```python\nprint("Hello")\n```\n\n'

    def cb(el):
        if el.get('class') and 'python' in el['class']:
            return 'python'
        return None
    assert md('<pre class="python">print("Hello")</pre>', code_language_callback=cb, strip_document=None) == \
        '\n\n```python\nprint("Hello")\n```\n\n'
    assert md('<pre>  \n  Hello  \n  </pre>', strip_pre='STRIP', strip_document=None) == \
        '\n\n```\n  Hello\n```\n\n'
    assert md('<pre>\n\nx\n\n</pre>', strip_pre=STRIP_ONE, strip_document=None) == '\n\n```\n\nx\n\n```\n\n'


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
    assert md('<p>Hello</p>') == 'Hello'
    assert md('<p>Hello</p>', strip_document=LSTRIP) == 'Hello\n\n'
    assert md('<p>Hello</p>', strip_document=RSTRIP) == '\n\nHello'
    assert md('<p>Hello</p>', strip_document=None) == '\n\nHello\n\n'
    assert md('a<br />b<br />c') == 'a  \nb  \nc'
    assert md('a<br />b<br />c', newline_style=BACKSLASH) == 'a\\\nb\\\nc'
    assert md('<div>  \n  Hello  \n  </div>', strip_document=None) == '\n\nHello\n\n'
    assert md(' <b> </b> ') == '  '
    assert md(' <b> s </b> ') == '  **s**  '


def test_misc_inline():
    assert md('<p><b> bold </b></p>', strong_em_symbol=ASTERISK, strip_document=None) == '\n\n**bold**\n\n'
    assert md('<b>x</b><i>y</i>', strong_em_symbol=UNDERSCORE) == '__x___y_'
    assert md('<q>hi</q>') == '"hi"'
    assert md('<script>x</script><style>y</style>z') == 'z'
    assert md('x<sup>2</sup>', sup_symbol='^') == 'x^2^'
    assert md('<hr>', strip_document=None) == '\n\n---\n\n'
    assert md('<blockquote>a\nb</blockquote>') == '> a\n> b'


def test_custom_converters():
    assert ImageBlockConverter().convert('<img src="/path/to/img.jpg" alt="Alt text" />text') == \
        '![Alt text](/path/to/img.jpg)\n\ntext'
    assert IgnoreParagraphsConverter().convert('<p>x</p>y') == 'y'
    c = UnitTestConverter()
    assert c.convert('<custom-tag>text</custom-tag>') == 'convert_custom_tag(): text'
    assert c.convert('<h1>text</h1>') == 'convert_h1: text'
    assert c.convert('<h3>text</h3>') == 'convert_hN(3): text'


def test_helpers():
    handler = abstract_inline_conversion(lambda self: '**')
    assert handler.__name__ == 'implementation'
    assert chomp(' bold ') == (' ', ' ', 'bold')
    base = _todict(MarkdownConverter.DefaultOptions)
    assert base['wrap_width'] == 80
    assert base['escape_asterisks'] is True
    assert SETEXT_ALIAS()


def SETEXT_ALIAS():
    from markdownify import SETEXT
    return SETEXT == UNDERLINED


def test_whitespace_guards():
    soup = BeautifulSoup('<div> text </div><pre> code </pre>', 'html.parser')
    assert should_remove_whitespace_inside(soup.div)
    assert should_remove_whitespace_outside(soup.pre)
    assert not should_remove_whitespace_inside(None)
    assert not should_remove_whitespace_outside(soup.div.string)


def test_block_navigation():
    soup = BeautifulSoup('<p>a</p>\n<!-- gap -->\n<b>bold</b> text', 'html.parser')
    text_node = soup.find(string=' text')
    assert _is_block_content_element(text_node)
    assert not _is_block_content_element(soup.p.next_sibling)
    assert _prev_block_content_sibling(soup.b).name == 'p'
    assert _next_block_content_sibling(soup.b) == ' text'
    assert _next_block_content_sibling(text_node) is None


def test_convert_soup():
    soup = BeautifulSoup('<h1>Title</h1>', 'html.parser')
    assert MarkdownConverter(heading_style=ATX).convert_soup(soup) == '# Title'


def test_wrap():
    out = md('<p>' + 'word ' * 30 + '</p>', wrap=True, wrap_width=40)
    assert all(len(line) <= 40 for line in out.splitlines())
    assert len(out.splitlines()) > 1


def test_bs4_options_dict():
    assert md('<b>x</b>', bs4_options={'features': 'html.parser'}) == '**x**'


def test_cli(tmp_path, capsys):
    f = tmp_path / 'in.html'
    f.write_text('<h1>T</h1><a href="http://x.y">http://x.y</a>', encoding='utf-8')
    assert main(['--heading-style', 'atx', str(f)]) == 0
    assert capsys.readouterr().out == '# T\n\n<http://x.y>\n'
    main(['--no-autolinks', '--heading-style', 'atx', str(f)])
    assert '[http://x.y](http://x.y)' in capsys.readouterr().out
    main(['--strip', 'a,h1', str(f)])
    assert capsys.readouterr().out == 'Thttp://x.y\n'


def test_cli_exclusive():
    with pytest.raises(SystemExit):
        main(['--strip', 'a', '--convert', 'b'])


def test_cli_subprocess():
    r = subprocess.run([sys.executable, '-m', 'markdownify.main', '--wrap', '--bullets', '-'],
                       input='<ul><li>a</li></ul>', capture_output=True, text=True)
    assert r.returncode == 0
    assert r.stdout == '- a\n'
