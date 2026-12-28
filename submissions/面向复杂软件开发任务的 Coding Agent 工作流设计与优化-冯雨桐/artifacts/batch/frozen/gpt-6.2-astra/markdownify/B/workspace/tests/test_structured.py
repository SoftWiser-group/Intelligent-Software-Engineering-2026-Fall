"""Regression cases for structured Markdown and the installed console script."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from markdownify import ATX_CLOSED, STRIP_ONE, markdownify


class BlockConversion(unittest.TestCase):
    def test_ordered_continuations(self):
        html = '<ol start="10"><li><p>first</p><p>more</p></li><li>next</li></ol>'
        self.assertEqual(markdownify(html), '10. first\n\n    more\n11. next')

    def test_nested_markers(self):
        html = '<ul><li>A<ul><li>B<ul><li>C</li></ul></li></ul></li><li>D</li></ul>'
        self.assertEqual(markdownify(html, bullets='-+'), '- A\n  + B\n    - C\n- D')

    def test_wrapping_preserves_explicit_breaks(self):
        html = '<p>first<br>second</p>'
        self.assertEqual(markdownify(html, wrap=True), 'first  \nsecond')
        html = '<p>one two three<br><br>four five six</p>'
        for style, marker in [('spaces', '  \n'), ('backslash', '\\\n')]:
            with self.subTest(style=style):
                self.assertEqual(markdownify(html, wrap=True, wrap_width=8, newline_style=style),
                                 'one two\nthree' + marker * 2 + 'four\nfive six')

    def test_inline_block_boundaries_in_cells(self):
        for body in ('before<div>middle</div>after', 'before <div>middle</div> after',
                     '<p>before</p><div>middle</div><section>after</section>'):
            with self.subTest(body=body):
                html = f'<table><tr><th>{body}</th></tr></table>'
                self.assertEqual(markdownify(html), '| before middle after |\n| --- |')

    def test_spanned_header(self):
        html = ('<table><thead><tr><th colspan="2">Name</th><th>Age</th></tr></thead>'
                '<tbody><tr><td>Jill</td><td>Smith</td><td>50</td></tr></tbody></table>')
        self.assertEqual(markdownify(html), '| Name | | Age |\n| --- | --- | --- |\n| Jill | Smith | 50 |')

    def test_caption_and_inferred_header(self):
        html = ('<table><caption>Names</caption><tr><td>Name</td></tr>'
                '<tr><td><strong>Jill</strong></td></tr></table>')
        self.assertEqual(markdownify(html, table_infer_header=True), 'Names\n\n| Name |\n| --- |\n| **Jill** |')
        self.assertEqual(markdownify(html), 'Names\n\n| |\n| --- |\n| Name |\n| **Jill** |')

    def test_pre_callback_and_whitespace(self):
        html = '<pre class="python"><code>\n\n  pass\n\n</code></pre>'
        self.assertEqual(markdownify(html, strip_pre=STRIP_ONE, code_language_callback=lambda el: el['class'][0]),
                         '```python\n\n  pass\n\n```')
        self.assertEqual(markdownify('<pre>  \n  Hello  \n  </pre>'), '```\n  Hello\n```')
        self.assertEqual(markdownify('<code>`literal`</code>'), '`` `literal` ``')

    def test_blocks_and_definitions(self):
        html = '<section><h7><em>Title</em></h7><hr><blockquote>Quote</blockquote></section>'
        self.assertEqual(markdownify(html, heading_style=ATX_CLOSED), '###### *Title* ######\n\n---\n\n> Quote')
        self.assertEqual(markdownify('<dl><dt>Term</dt><dd>One<p>Two</p></dd></dl>'), 'Term\n:   One\n\n    Two')


class CommandLine(unittest.TestCase):
    def test_stdin_and_file(self):
        args = ['markdownify', '--strip', 'b,i', '--heading-style', 'atx']
        html = '<h1><b>Heading</b></h1>'
        with TemporaryDirectory() as directory:
            path = Path(directory, 'input.html')
            path.write_text(html, encoding='utf-8')
            for command, data in [(args, html), (args + [str(path)], '')]:
                with self.subTest(command=command):
                    result = subprocess.run(command, input=data, text=True, capture_output=True, check=True)
                    self.assertEqual(result.stdout, '# Heading\n')

    def test_filters_conflict(self):
        result = subprocess.run(['markdownify', '--strip', 'a', '--convert', 'b'],
                                input='', text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('usage:', result.stderr)
