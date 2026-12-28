from markdownify import (
    ATX,
    ATX_CLOSED,
    BACKSLASH,
    LSTRIP,
    RSTRIP,
    STRIP,
    MarkdownConverter,
    markdownify,
)

from .utils import md


def test_basic_conversion():
    assert md('<b>Hello</b> <a href="http://github.com">GitHub</a>') == (
        "**Hello** [GitHub](http://github.com)"
    )


def test_tag_filters():
    html = '<b>Hello</b> <a href="http://github.com">GitHub</a>'
    assert md(html, strip=["a"]) == "**Hello** GitHub"
    assert md(html, convert=["b"]) == "**Hello** GitHub"


def test_links():
    assert md('<a href="https://google.com">https://google.com</a>') == (
        "<https://google.com>"
    )
    assert md(
        '<a href="http://google.com" title="The &quot;Goog&quot;">Google</a>'
    ) == '[Google](http://google.com "The \\"Goog\\"")'


def test_headings():
    assert markdownify(
        "<h1>First</h1><h2>Second</h2>",
        heading_style=ATX,
        strip_document=None,
    ) == "\n\n# First\n\n## Second\n\n"
    assert markdownify(
        "<h1>Title</h1>", heading_style=ATX_CLOSED, strip_document=None
    ) == "\n\n# Title #\n\n"


def test_nested_lists():
    html = """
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
    assert markdownify(html, strip_document=None) == (
        "\n\n* 1\n  + a\n    - I\n    - II\n  + b\n* 2\n"
    )


def test_table():
    html = (
        "<table><tr><th>Firstname</th><th>Lastname</th><th>Age</th></tr>"
        "<tr><td>Jill</td><td>Smith</td><td>50</td></tr></table>"
    )
    assert markdownify(html, strip_document=None) == (
        "\n\n| Firstname | Lastname | Age |\n"
        "| --- | --- | --- |\n"
        "| Jill | Smith | 50 |\n\n"
    )


def test_code():
    assert md('<code>print("Hello")</code>') == '`print("Hello")`'
    assert md("<code>`backticks`</code>") == "`` `backticks` ``"
    assert markdownify(
        '<pre>print("Hello")</pre>', code_language="python", strip_document=None
    ) == '\n\n```python\nprint("Hello")\n```\n\n'


def test_escaping():
    assert md("*hey*dude*") == r"\*hey\*dude\*"
    assert md("_hey_dude_") == r"\_hey\_dude\_"
    assert md("# foo", escape_misc=True) == r"\# foo"
    assert md("1. x", escape_misc=True) == r"1\. x"


def test_whitespace_and_document_strip():
    assert md(" a  b \t\t c ") == " a b c "
    assert md(" a  b \n\n c ") == " a b\nc "
    assert markdownify("<p>Hello</p>") == "Hello"
    assert markdownify("<p>Hello</p>", strip_document=LSTRIP) == "Hello\n\n"
    assert markdownify("<p>Hello</p>", strip_document=RSTRIP) == "\n\nHello"
    assert markdownify("<p>Hello</p>", strip_document=None) == "\n\nHello\n\n"
    assert md("a<br />b<br />c") == "a  \nb  \nc"
    assert md("a<br />b<br />c", newline_style=BACKSLASH) == "a\\\nb\\\nc"


def test_custom_converter():
    class CustomConverter(MarkdownConverter):
        def convert_h1(self, el, text, parent_tags):
            return "convert_h1: %s" % text

        def convert_hN(self, n, el, text, parent_tags):
            return "convert_hN(%d): %s" % (n, text)

    converter = CustomConverter()
    assert converter.convert("<h1>text</h1>") == "convert_h1: text"
    assert converter.convert("<h3>text</h3>") == "convert_hN(3): text"


def test_default_title():
    assert markdownify(
        '<a href="https://google.com">https://google.com</a>', default_title=True
    ) == '[https://google.com](https://google.com "https://google.com")'
