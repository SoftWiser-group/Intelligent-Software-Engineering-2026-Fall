import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bs4 import BeautifulSoup

from markdownify import ATX_CLOSED, BACKSLASH, LSTRIP, STRIP_ONE, MarkdownConverter, markdownify
from markdownify import _next_block_content_sibling
from markdownify.main import main


class ConversionTests(unittest.TestCase):
    def test_soup_and_html(self):
        html = '<h1>Title</h1> <!-- gap --> <p><b>Hello</b> <a href="/hub">Hub</a></p>'
        expected = 'Title\n=====\n\n**Hello** [Hub](/hub)'
        converter = MarkdownConverter(bs4_options={'features': 'html.parser'})
        soup = BeautifulSoup(html, 'html.parser')
        self.assertEqual(converter.convert(html), expected)
        self.assertEqual(converter.convert_soup(soup), expected)
        self.assertIs(_next_block_content_sibling(soup.h1), soup.p)
        soup = BeautifulSoup('<b>bold</b> text', 'html.parser')
        self.assertEqual(_next_block_content_sibling(soup.b), ' text')

    def test_custom_dispatch_and_filters(self):
        class Custom(MarkdownConverter):
            class Options:
                strong_em_symbol = '_'

            def convert_custom_tag(self, el, text, parent_tags):
                return f'<{text}>'

            def convert_h1(self, el, text, parent_tags):
                return f'one {text}'

            def convert_hN(self, n, el, text, parent_tags):
                return f'{n} {text}'

        converter = Custom()
        self.assertEqual(converter.convert('<custom-tag><b>bold</b></custom-tag>'), '<__bold__>')
        self.assertEqual(converter.convert('<h1>T</h1><h3>U</h3>'), 'one T3 U')
        self.assertIs(converter.get_conv_fn_cached('h3'), converter.get_conv_fn_cached('h3'))
        self.assertEqual(Custom(convert=['b'], strong_em_symbol='*').convert('<custom-tag><b>x</b></custom-tag>'), '**x**')
        with self.assertRaises(ValueError):
            MarkdownConverter(strip=['a'], convert=['b'])

    def test_filtered_tags_do_not_set_rendering_context(self):
        html = '<code><b>bold</b></code>'
        self.assertEqual(markdownify(html), '`bold`')
        self.assertEqual(markdownify(html, strip=['code']), '**bold**')
        self.assertEqual(markdownify(html, convert=['b']), '**bold**')
        self.assertEqual(markdownify('<pre>a<br>b</pre>', strip=['pre']), 'a  \nb')
        self.assertEqual(
            markdownify('<h1><img src="cat.png" alt="Cat"></h1>', convert=['img']),
            '![Cat](cat.png)',
        )

    def test_document_styles_and_escaping(self):
        self.assertEqual(markdownify('<p>Hello</p>', strip_document=None), '\n\nHello\n\n')
        self.assertEqual(markdownify('<p>Hello</p>', strip_document=LSTRIP), 'Hello\n\n')
        self.assertEqual(markdownify('<h10>A<br>B</h10>', heading_style=ATX_CLOSED), '###### A B ######')
        self.assertEqual(markdownify('A<br>B', newline_style=BACKSLASH), 'A\\\nB')
        self.assertEqual(markdownify('1. &lt;tag&gt; _*', escape_misc=True), r'1\. \<tag\> \_\*')
        self.assertEqual(markdownify('<script>discard</script><style>discard</style>ok'), 'ok')

    def test_links_and_heading_media(self):
        url = 'https://example.com/a_b'
        self.assertEqual(markdownify(f'<a href="{url}">{url}</a>'), f'<{url}>')
        self.assertEqual(markdownify('<a href="/" title="&quot;t&quot;">go</a>'), r'[go](/ "\"t\"")')
        html = '<h1><img src="cat.png" alt="Cat"></h1>'
        self.assertEqual(markdownify(html), 'Cat\n===')
        self.assertEqual(markdownify(html, heading_style='atx', keep_inline_images_in=['h1']), '# ![Cat](cat.png)')

    def test_link_labels_escape_literal_brackets(self):
        html = '<a href="/docs">part] number</a>'
        self.assertEqual(markdownify(html), r'[part\] number](/docs)')
        self.assertEqual(markdownify(html, escape_misc=True), r'[part\] number](/docs)')
        self.assertEqual(markdownify(html, strip=['a']), 'part] number')
        self.assertEqual(markdownify('<a>part] number</a>'), 'part] number')
        self.assertEqual(
            markdownify('<a href="/docs"><b>[part]</b> <code>[x]</code> <img src="/cover.png" alt="Cover"></a>'),
            r'[**\[part\]** `[x]` ![Cover](/cover.png)](/docs)',
        )
        url = 'http://[::1]/'
        self.assertEqual(markdownify(f'<a href="{url}">{url}</a>'), f'<{url}>')

    def test_code(self):
        self.assertEqual(markdownify('<code>`x`</code>'), '`` `x` ``')
        self.assertEqual(markdownify('<code><b>*x*</b>  _y_</code>'), '`*x*  _y_`')
        html = '<pre>\n\n  x\n\n</pre>'
        self.assertEqual(markdownify(html), '```\n  x\n```')
        self.assertEqual(markdownify(html, strip_pre=STRIP_ONE), '```\n\n  x\n\n```')
        self.assertEqual(markdownify(html, strip_pre=None), '```\n\n\n  x\n\n\n```')
        self.assertEqual(
            markdownify('<pre>```</pre>', code_language='python', code_language_callback=lambda el: None),
            '````python\n```\n````',
        )

    def test_nested_and_ordered_lists(self):
        html = '<ul><li>1<ul><li>a<ul><li>I</li></ul></li><li>b</li></ul></li><li>2</li></ul>'
        self.assertEqual(markdownify(html, strip_document=None), '\n\n* 1\n  + a\n    - I\n  + b\n* 2\n')
        self.assertEqual(markdownify(html, bullets='-'), '- 1\n  - a\n    - I\n  - b\n- 2')
        html = '<ol start="9"><li>a</li><li><p>first</p><p>second</p></li></ol>'
        self.assertEqual(markdownify(html), '9. a\n10. first\n\n    second')
        self.assertEqual(markdownify('<dl><dt>Term</dt><dd>Definition</dd></dl>'), 'Term\n:   Definition')

    def test_tables(self):
        html = ('<table><caption>People</caption><thead><tr><th colspan="2">Name</th>'
                '<th style="text-align:right">Age</th></tr></thead><tbody><tr><td><b>Jill</b></td>'
                '<td><p>A</p><p>B | C</p></td><td>50</td></tr></tbody></table>')
        self.assertEqual(markdownify(html), (
            'People\n\n| Name | | Age |\n| --- | --- | ---: |\n| **Jill** | A B \\| C | 50 |'
        ))
        html = '<table><tr><td>A</td><td>B</td></tr><tr><td>C</td><td>D</td></tr></table>'
        self.assertEqual(markdownify(html), '|  |  |\n| --- | --- |\n| A | B |\n| C | D |')
        self.assertEqual(markdownify(html, table_infer_header=True), '| A | B |\n| --- | --- |\n| C | D |')


class CommandTests(unittest.TestCase):
    def test_standard_input_and_negated_flag(self):
        stdout = io.StringIO()
        with patch('sys.stdin', io.StringIO('<a href="https://x.test">https://x.test</a>')), redirect_stdout(stdout):
            self.assertEqual(main(['--no-autolinks']), 0)
        self.assertEqual(stdout.getvalue(), '[https://x.test](https://x.test)\n')

    def test_file_and_comma_separated_tags(self):
        with TemporaryDirectory() as directory:
            path = Path(directory, 'input.html')
            path.write_text('<h1>Title</h1><p><b>B</b> <i>I</i></p><ul><li>A</li></ul>', encoding='utf-8')
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(main(['--heading-style', 'ATX', '--bullets', '-+*', '--strip', 'b,i', str(path)]), 0)
        self.assertEqual(stdout.getvalue(), '# Title\n\nB I\n\n- A\n')

    def test_argparse_errors(self):
        for args in (['--strip', 'a', '--convert', 'b'], ['--wrap-width', '0'], ['--heading-style', 'bad']):
            with self.subTest(args=args), redirect_stderr(io.StringIO()) as stderr:
                with self.assertRaises(SystemExit) as error:
                    main(args)
                self.assertEqual(error.exception.code, 2)
                self.assertIn('markdownify: error:', stderr.getvalue())


if __name__ == '__main__':
    unittest.main()
