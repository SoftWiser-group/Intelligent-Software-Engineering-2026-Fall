"""Focused examples for the public converter and its extension hooks."""

import unittest

from bs4 import BeautifulSoup
from markdownify import (
    MarkdownConverter, _next_block_content_sibling, _prev_block_content_sibling,
    markdownify,
)


class InlineConversion(unittest.TestCase):
    def test_soup_traversal(self):
        html = '<!doctype html><p>Hello</p>\n<!-- gap --> next'
        soup = BeautifulSoup(html, 'html.parser')
        following = _next_block_content_sibling(soup.p)
        self.assertEqual(following, ' next')
        self.assertIs(_prev_block_content_sibling(following), soup.p)
        converter = MarkdownConverter(bs4_options={'features': 'html.parser'})
        self.assertEqual(converter.convert_soup(soup), 'Hello\n\nnext')
        self.assertEqual(converter.convert(html), converter.convert_soup(soup))

    def test_custom_dispatch_and_filters(self):
        class Custom(MarkdownConverter):
            class Options:
                strong_em_symbol = '_'

            def convert_custom_tag(self, el, text, parent_tags):
                return '(' + text + ')'

            def convert_h1(self, el, text, parent_tags):
                return 'one:' + text

            def convert_hN(self, n, el, text, parent_tags):
                return f'{n}:{text}'

        html = '<h1>A</h1><custom-tag><b>B</b></custom-tag><h3>C</h3>'
        self.assertEqual(Custom().convert(html), 'one:A(__B__)3:C')
        self.assertEqual(Custom(strip=['h1'], strong_em_symbol='*').convert(html), 'A(**B**)3:C')
        converter = Custom(convert=['b'])
        self.assertEqual(converter.convert(html), 'A__B__C')
        self.assertIs(converter.get_conv_fn_cached('b'), converter.get_conv_fn_cached('b'))
        with self.assertRaises(ValueError):
            Custom(strip=[], convert=[])

    def test_spacing_and_escapes(self):
        self.assertEqual(markdownify(' <b> s </b> '), '  **s**  ')
        self.assertEqual(markdownify('<p>Hello</p>'), 'Hello')
        self.assertEqual(markdownify('<p>Hello</p>', strip_document=None), '\n\nHello\n\n')
        self.assertEqual(markdownify('<p>one two three</p>', wrap=True, wrap_width=7), 'one two\nthree')
        self.assertEqual(markdownify('1. _*x*_', escape_misc=True), r'1\. \_\*x\*\_')
        self.assertEqual(markdownify('<code><i>_*x*_</i></code>'), '`_*x*_`')
        self.assertEqual(markdownify('<h2>a<br>b</h2>', heading_style='atx'), '## a b')
        self.assertEqual(markdownify('x<sub>2</sub>', sub_symbol='<sub>'), 'x<sub>2</sub>')

    def test_links_and_media(self):
        url = 'https://example.org/a_b'
        link = f'<a href="{url}">{url}</a>'
        self.assertEqual(markdownify(link), f'<{url}>')
        self.assertEqual(markdownify(link, default_title=True),
                         f'[https://example.org/a\\_b]({url} "{url}")')
        img = '<img alt="map" src="pic" title="Location">'
        self.assertEqual(markdownify(img), '![map](pic "Location")')
        self.assertEqual(markdownify('<h1>' + img + '</h1>'), 'map\n===')
        video = '<video poster="pic"><source src="clip">Watch</video>'
        self.assertEqual(markdownify(video), '[![Watch](pic)](clip)')
