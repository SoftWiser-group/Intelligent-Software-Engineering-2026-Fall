Python-Markdownify
==================

Python-Markdownify is a Python library for converting HTML to Markdown.
Built on the BeautifulSoup4 parser, it offers highly configurable conversion
options and intelligent conversion of many HTML tags, including links,
headings, lists, tables and code blocks.

Installation
------------

.. code-block:: shell

    pip install .

Usage
-----

Convert an HTML string with the ``markdownify()`` function:

.. code-block:: python

    from markdownify import markdownify

    markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>')
    # '**Hello** [GitHub](http://github.com)'

    markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>', strip=['a'])
    # '**Hello** GitHub'

    markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>', convert=['b'])
    # '**Hello** GitHub'

Use the ``MarkdownConverter`` class for advanced customization:

.. code-block:: python

    from markdownify import MarkdownConverter

    converter = MarkdownConverter(heading_style='ATX', bullets='*+-')
    converter.convert('<h1>Title</h1><ul><li>Item</li></ul>')

    # Process a BeautifulSoup object directly:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup('<h1>Title</h1>', 'html.parser')
    converter.convert_soup(soup)

Custom converters
-----------------

Subclass ``MarkdownConverter`` and override ``convert_<tag>`` methods.
The function for processing the ``<abc>`` tag is named ``convert_abc``;
headings fall back to ``convert_hN(n, el, text, parent_tags)``.

.. code-block:: python

    from markdownify import MarkdownConverter

    class ImageBlockConverter(MarkdownConverter):
        def convert_img(self, el, text, parent_tags):
            return super().convert_img(el, text, parent_tags) + '\n\n'

    ImageBlockConverter().convert('<img src="/x.png" alt="Alt" />text')

Options
-------

==========================  ============  =====================================================
Option                      Default       Description
==========================  ============  =====================================================
``strip``                   ``None``      Tags to exclude from conversion.
``convert``                 ``None``      Tags to convert (exclusive with ``strip``).
``autolinks``               ``True``      Use ``<url>`` when the link text equals the href.
``default_title``           ``False``     Use the href as the link title.
``heading_style``           ``UNDERLINED``  ``ATX``, ``ATX_CLOSED`` or ``UNDERLINED`` (``SETEXT``).
``bullets``                 ``'*+-'``     Bullet symbols for nested unordered lists.
``strong_em_symbol``        ``ASTERISK``  ``ASTERISK`` (``*``) or ``UNDERSCORE`` (``_``).
``sub_symbol``              ``''``        Subscript marker.
``sup_symbol``              ``''``        Superscript marker.
``newline_style``           ``SPACES``    ``SPACES`` (two spaces) or ``BACKSLASH``.
``code_language``           ``''``        Language identifier for fenced code blocks.
``code_language_callback``  ``None``      Callable returning a code language per ``<pre>``.
``escape_asterisks``        ``True``      Escape ``*`` in text.
``escape_underscores``      ``True``      Escape ``_`` in text.
``escape_misc``             ``False``     Escape other Markdown punctuation.
``keep_inline_images_in``   ``[]``        Parent tags that keep inline images as images.
``table_infer_header``      ``False``     Infer a table header from the first row.
``wrap``                    ``False``     Wrap text to ``wrap_width`` columns.
``wrap_width``              ``80``        Line wrap width.
``strip_document``          ``STRIP``     ``LSTRIP``, ``RSTRIP``, ``STRIP`` or ``None``.
``strip_pre``               ``STRIP``     ``STRIP``, ``STRIP_ONE`` or ``None``.
``bs4_options``             ``html.parser``  BeautifulSoup parser name or options dict.
==========================  ============  =====================================================

Command-line interface
----------------------

.. code-block:: shell

    markdownify input.html > output.md
    cat input.html | markdownify > output.md
    markdownify --strip a b --heading-style atx input.html
    markdownify --bullets "-+*" input.html
    markdownify --no-autolinks --code-language python input.html
    markdownify -h

Testing
-------

.. code-block:: shell

    python -m pytest

License
-------

MIT; see ``LICENSE``.