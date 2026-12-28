import io
from argparse import Namespace

import pytest
from bs4 import BeautifulSoup

from markdownify import (
    ASTERISK,
    ATX,
    ATX_CLOSED,
    BACKSLASH,
    LSTRIP,
    RSTRIP,
    SETEXT,
    SPACES,
    STRIP,
    STRIP_ONE,
    UNDERLINED,
    UNDERSCORE,
    MarkdownConverter,
    _is_block_content_element,
    _next_block_content_sibling,
    _prev_block_content_sibling,
    _todict,
    abstract_inline_conversion,
    chomp,
    markdownify,
    should_remove_whitespace_inside,
    should_remove_whitespace_outside,
    strip1_pre,
    strip_pre,
)
from markdownify.main import main
from tests.utils import md


def test_public_api_and_constants():
    assert SETEXT == UNDERLINED
    assert (ATX, ATX_CLOSED, UNDERLINED) == ("atx", "atx_closed", "underlined")
    assert (SPACES, BACKSLASH) == ("spaces", "backslash")
    assert (ASTERISK, UNDERSCORE) == ("*", "_")
    assert (LSTRIP, RSTRIP, STRIP, STRIP_ONE) == (
        "lstrip",
        "rstrip",
        "strip",
        "strip_one",
    )


@pytest.mark.parametrize(
    ("html", "expected"),
    [
        ("<b>Hello</b>", "**Hello**"),
        ("<strong>Hello</strong>", "**Hello**"),
        ("<em>Hello</em>", "*Hello*"),
        ("<i>Hello</i>", "*Hello*"),
        ("<del>Hello</del>", "~~Hello~~"),
        ("<s>Hello</s>", "~~Hello~~"),
        ("<q>Hello</q>", '"Hello"'),
        ("<code>print('x')</code>", "`print('x')`"),
        ("<code>`x`</code>", "`` `x` ``"),
        ("<sub>x</sub>", "x"),
        ("<sup>x</sup>", "x"),
    ],
)
def test_inline_conversions(html, expected):
    assert md(html) == expected


def test_inline_symbols_and_spacing():
    assert md("<b> bold </b>") == " **bold** "
    assert md(" <b> s </b> ") == "  **s**  "
    assert md("<em>x</em>", strong_em_symbol=UNDERSCORE) == "_x_"
    assert md("<sub>x</sub>", sub_symbol="~") == "~x~"
    assert md("<sup>x</sup>", sup_symbol="^") == "^x^"


@pytest.mark.parametrize(
    ("html", "expected"),
    [
        ("<p>Hello</p>", "Hello"),
        ("<div>Hello</div>", "Hello"),
        ("<blockquote>quote</blockquote>", "> quote"),
        ("<hr>", "---"),
        ("a<br>b", "a  \nb"),
        ("a<br>b", "a\\\nb"),
    ],
)
def test_blocks(html, expected, request):
    if expected == "a\\\nb":
        assert md(html, newline_style=BACKSLASH) == expected
    else:
        assert md(html) == expected


@pytest.mark.parametrize("tag", ["div", "article", "section"])
def test_block_containers(tag):
    html = "<{0}>a</{0}><{0}>b</{0}>".format(tag)
    assert md(html) == "a\n\nb"


def test_headings_and_styles():
    assert md("<h1>Title</h1>") == "Title\n====="
    assert md("<h2>Title</h2>") == "Title\n-----"
    assert md("<h3>Title</h3>") == "### Title"
    assert md("<h10>Deep</h10>") == "###### Deep"
    assert md("<h1>Title</h1>", heading_style=ATX) == "# Title"
    assert md("<h1>Title</h1>", heading_style=ATX_CLOSED) == "# Title #"
    assert md("<h1>A <strong>bold</strong> title</h1>", heading_style=ATX) == "# A **bold** title"


def test_links_and_autolinks():
    assert md('<b>Hello</b> <a href="http://github.com">GitHub</a>') == (
        "**Hello** [GitHub](http://github.com)"
    )
    assert md('<a href="https://google.com">https://google.com</a>') == (
        "<https://google.com>"
    )
    assert md(
        '<a href="https://google.com">https://google.com</a>',
        default_title=True,
    ) == '[https://google.com](https://google.com "https://google.com")'
    assert md(
        '<a href="https://google.com">https://google.com</a>', autolinks=False
    ) == "[https://google.com](https://google.com)"
    assert md(
        '<a href="http://google.com" title="The &quot;Goog&quot;">Google</a>'
    ) == '[Google](http://google.com "The \\"Goog\\"")'
    assert md('<a href="x"> x </a>') == " <x> "


def test_lists():
    assert md("<ul><li>a</li><li>b</li></ul>") == "* a\n* b"
    assert md("<ol><li>a</li><li>b</li></ol>") == "1. a\n2. b"
    assert md('<ol start="3"><li>a</li><li>b</li></ol>') == "3. a\n4. b"
    assert md("<ul><li>a</li><li>b</li></ul>", bullets="-") == "- a\n- b"
    assert md("<ul><li><p>first</p><p>second</p></li></ul>") == (
        "* first\n\n  second"
    )

    html = (
        "<ul><li>1<ul><li>a<ul><li>I</li><li>II</li></ul></li>"
        "<li>b</li></ul></li><li>2</li></ul>"
    )
    assert md(html) == "* 1\n  + a\n    - I\n    - II\n  + b\n* 2"
    assert md(html, bullets="-") == "- 1\n  - a\n    - I\n    - II\n  - b\n- 2"


def test_tables():
    html = (
        "<table><tr><th>Firstname</th><th>Lastname</th><th>Age</th></tr>"
        "<tr><td>Jill</td><td>Smith</td><td>50</td></tr></table>"
    )
    assert md(html) == (
        "| Firstname | Lastname | Age |\n"
        "| --- | --- | --- |\n"
        "| Jill | Smith | 50 |"
    )

    html = (
        "<table><tr><th colspan=\"2\">Name</th><th>Age</th></tr>"
        "<tr><td>Jill</td><td>Smith</td><td>50</td></tr></table>"
    )
    assert md(html) == (
        "| Name | | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |"
    )

    html = (
        "<table><tr><td>Firstname</td><td>Lastname</td><td>Age</td></tr>"
        "<tr><td>Jill</td><td>Smith</td><td>50</td></tr></table>"
    )
    assert md(html) == (
        "| Firstname | Lastname | Age |\n| Jill | Smith | 50 |"
    )
    assert md(html, table_infer_header=True) == (
        "| Firstname | Lastname | Age |\n"
        "| --- | --- | --- |\n"
        "| Jill | Smith | 50 |"
    )


def test_table_cell_markup_and_inline_images():
    html = (
        "<table><tr><th>A</th></tr><tr><td><b>x</b><br>y</td></tr></table>"
    )
    assert md(html) == "| A |\n| --- |\n| **x** y |"
    image = '<table><tr><td><img src="x" alt="alt"></td></tr></table>'
    assert md(image) == "| alt |"
    assert md(image, keep_inline_images_in=["td"]) == "| ![alt](x) |"


def test_code_blocks():
    assert md('<pre>print("Hello World")</pre>') == '```\nprint("Hello World")\n```'
    assert md('<pre>print("Hello")</pre>', code_language="python") == (
        '```python\nprint("Hello")\n```'
    )
    assert md("<pre>  \n  Hello  \n  </pre>") == "```\n  Hello\n```"
    assert md("<pre>  \n  Hello  \n  </pre>", strip_pre=STRIP_ONE) == (
        "```\n  \n  Hello  \n  \n```"
    )
    assert md("<pre>a\n\nb</pre>") == "```\na\n\nb\n```"

    def callback(el):
        return "python" if "python" in (el.get("class") or []) else None

    assert md('<pre class="python">x</pre>', code_language_callback=callback) == (
        "```python\nx\n```"
    )


def test_escaping():
    assert md("*hey*dude*") == r"\*hey\*dude\*"
    assert md("*hey*dude*", escape_asterisks=False) == "*hey*dude*"
    assert md("_hey_dude_") == r"\_hey\_dude\_"
    assert md("_hey_dude_", escape_underscores=False) == "_hey_dude_"
    assert md("&lt;foo&gt;", escape_misc=True) == r"\<foo\>"
    assert md("# foo", escape_misc=True) == r"\# foo"
    assert md("~~foo~~", escape_misc=True) == r"\~\~foo\~\~"
    assert md("`x`", escape_misc=True) == r"\`x\`"
    assert md("1. x", escape_misc=True) == r"1\. x"
    assert md("<code>*x*</code>") == "`*x*`"


def test_whitespace_and_document_stripping():
    assert md(" a  b \t\t c ") == " a b c "
    assert md(" a  b \n\n c ") == " a b\nc "
    assert md("<div>  \n  Hello  \n  </div>") == "Hello"
    assert md(" <b> </b> ") == "  "
    assert md("<p>Hello</p>", strip_document=LSTRIP) == "Hello\n\n"
    assert md("<p>Hello</p>", strip_document=RSTRIP) == "\n\nHello"
    assert md("<p>Hello</p>", strip_document=None) == "\n\nHello\n\n"
    assert md("<p>one</p><p>two</p>") == "one\n\ntwo"


def test_whitespace_guard_helpers():
    soup = BeautifulSoup("<div> text </div><pre> code </pre>", "html.parser")
    assert should_remove_whitespace_inside(soup.div) is True
    assert should_remove_whitespace_inside(soup.pre) is False
    assert should_remove_whitespace_outside(soup.pre) is True
    assert should_remove_whitespace_inside(None) is False
    assert should_remove_whitespace_outside("text") is False


def test_block_content_navigation_helpers():
    soup = BeautifulSoup(
        "<p>a</p>\n<!-- gap -->\n<b>bold</b> text", "html.parser"
    )
    current = soup.b
    assert _prev_block_content_sibling(current).name == "p"
    assert str(_next_block_content_sibling(current)) == " text"
    whitespace = soup.find(string="\n")
    assert _is_block_content_element(whitespace) is False
    assert _is_block_content_element(current) is True


def test_strip_and_convert_filters():
    html = '<b>Hello</b> <a href="http://github.com">GitHub</a>'
    assert md(html, strip=["a"]) == "**Hello** GitHub"
    assert md(html, convert=["b"]) == "**Hello** GitHub"
    with pytest.raises(ValueError):
        MarkdownConverter(strip=["a"], convert=["b"])


def test_custom_converter_dispatch_and_cache():
    class CustomConverter(MarkdownConverter):
        def convert_custom_tag(self, el, text, parent_tags):
            return "convert_custom_tag(): %s" % text

        def convert_h1(self, el, text, parent_tags):
            return "convert_h1: %s" % text

        def convert_hN(self, n, el, text, parent_tags):
            return "convert_hN(%d): %s" % (n, text)

    converter = CustomConverter()
    assert converter.convert("<custom-tag>text</custom-tag>") == (
        "convert_custom_tag(): text"
    )
    assert converter.convert("<h1>text</h1>") == "convert_h1: text"
    assert converter.convert("<h3>text</h3>") == "convert_hN(3): text"
    assert converter.get_conv_fn_cached("b") is converter.get_conv_fn_cached("b")


def test_helpers():
    assert chomp(" bold ") == (" ", " ", "bold")
    handler = abstract_inline_conversion(lambda self: "**")
    assert handler.__name__ == "implementation"
    options = _todict(MarkdownConverter.DefaultOptions)
    assert options["wrap_width"] == 80
    assert options["escape_asterisks"] is True
    converter = MarkdownConverter()
    assert converter.underline("abc", "=") == "==="
    assert converter.strip_pre("\n\nx\n\n") == "x"
    assert converter.strip1_pre("\n\nx\n\n") == "\nx\n"
    assert strip_pre("\n\nx\n\n") == "x"
    assert strip1_pre("\n\nx\n\n") == "\nx\n"


def test_images_and_media():
    assert md('<img src="x" alt="Alt" title="Title">') == '![Alt](x "Title")'
    assert md('<p><img src="x" alt="Alt"></p>') == "![Alt](x)"
    assert md('<video src="movie.mp4">fallback</video>') == "[fallback](movie.mp4)"
    assert md('<video poster="poster.jpg">fallback</video>') == (
        "![fallback](poster.jpg)"
    )
    assert md(
        '<video><source src="movie.mp4"></video>'
    ) == "[](movie.mp4)"


def test_scripts_and_styles_are_dropped():
    assert md("<script>alert(1)</script><p>x</p><style>p{}</style>") == "x"


def test_bs4_options_dict():
    soup = BeautifulSoup("<h1>x</h1>", "html.parser")
    converter = MarkdownConverter(bs4_options={"features": "html.parser"})
    assert converter.convert_soup(soup) == "x\n="


def test_cli_file_and_stdin(monkeypatch, capsys, tmp_path):
    html_file = tmp_path / "input.html"
    html_file.write_text("<p>Hello</p>", encoding="utf-8")
    assert main([str(html_file)]) == 0
    assert capsys.readouterr().out == "Hello\n"

    monkeypatch.setattr("sys.stdin", io.StringIO("<b>x</b>"))
    assert main(["--heading-style", "atx"]) == 0
    assert capsys.readouterr().out == "**x**\n"


def test_cli_comma_separated_tags(capsys, tmp_path):
    html_file = tmp_path / "input.html"
    html_file.write_text('<b>x</b><a href="u">y</a>', encoding="utf-8")
    assert main(["--strip", "a,b", str(html_file)]) == 0
    assert capsys.readouterr().out == "xy\n"
