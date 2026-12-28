Python-Markdownify
==================

Python-Markdownify converts HTML strings and BeautifulSoup trees to Markdown.

Installation
------------

Install the project from its source directory.

.. code-block:: console

   python -m pip install .

Python API
----------

.. code-block:: python

   from markdownify import ATX, MarkdownConverter, markdownify
   from bs4 import BeautifulSoup

   assert markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>') == (
       '**Hello** [GitHub](http://github.com)'
   )

   converter = MarkdownConverter(heading_style=ATX)
   soup = BeautifulSoup('<h1>Title</h1><ul><li>Item</li></ul>', 'html.parser')
   assert converter.convert_soup(soup) == '# Title\n\n* Item'

The default ``strip_document=STRIP`` trims line breaks at the edges of the
result. Use ``strip_document=None`` to preserve block padding. The ``LSTRIP``
and ``RSTRIP`` constants trim line breaks from one edge only.

Use ``strip=['a']`` to keep link text while skipping link formatting. Use
``convert=['b']`` to apply only bold conversion. These options are mutually
exclusive. Other options control heading syntax, emphasis markers, nested list
bullets, hard line breaks, escaping, paragraph wrapping, images in inline
contexts, and table header inference. Pass a BeautifulSoup parser name or a
keyword argument dictionary as ``bs4_options``.

For fenced code, set ``code_language`` or supply ``code_language_callback``.
The callback receives the ``pre`` tag and can return a language or ``None`` to
use the default. Set ``strip_pre`` to ``STRIP``, ``STRIP_ONE``, or ``None`` to
adjust the treatment of code block boundaries.

Custom converters
-----------------

Override ``convert_<tag>`` to customize a tag. The handler receives the
BeautifulSoup tag, its rendered children, and the set of ancestor tag names.
Use underscores in method names for hyphenated tag names. Override
``convert_hN`` to customize headings of any level.

.. code-block:: python

   class ImageBlockConverter(MarkdownConverter):
       def convert_img(self, el, text, parent_tags):
           image = super().convert_img(el, text, parent_tags)
           return image + '\n\n' if image else ''

   converter = ImageBlockConverter()
   assert converter.convert('<img src="photo.jpg" alt="Photo">Text') == (
       '![Photo](photo.jpg)\n\nText'
   )

Command line
------------

.. code-block:: console

   markdownify input.html > output.md
   markdownify --strip a,b --heading-style atx input.html
   markdownify --wrap --wrap-width 80 < input.html
   python -m markdownify --help

Use ``--`` to delimit the filename after a space-separated tag list when the
filename could also be a tag name. Pass an importable Python function as
``--code-language-callback MODULE:FUNCTION`` to derive the language from
individual code blocks.

Tests
-----

.. code-block:: console

   python -m pip install '.[test]'
   python -m pytest
