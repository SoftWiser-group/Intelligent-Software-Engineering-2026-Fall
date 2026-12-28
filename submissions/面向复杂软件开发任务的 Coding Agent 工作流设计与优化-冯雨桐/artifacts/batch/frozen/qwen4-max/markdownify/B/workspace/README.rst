Python-Markdownify
==================

Python-Markdownify is a Python library for converting HTML to Markdown.
Built on the BeautifulSoup4 parser, it offers highly configurable
conversion options and intelligent conversion of links, headings, lists,
tables, code blocks, and more.

Installation
------------

.. code-block:: shell

    pip install .

Usage
-----

.. code-block:: python

    from markdownify import markdownify as md

    md('<b>Hello</b> <a href="http://github.com">GitHub</a>')
    # '**Hello** [GitHub](http://github.com)'

    md('<b>Hello</b> <a href="http://github.com">GitHub</a>', strip=['a'])
    # '**Hello** GitHub'

    md('<b>Hello</b> <a href="http://github.com">GitHub</a>', convert=['b'])
    # '**Hello** GitHub'

Custom converters
-----------------

.. code-block:: python

    from markdownify import MarkdownConverter

    class ImageBlockConverter(MarkdownConverter):
        def convert_img(self, el, text, parent_tags):
            return super().convert_img(el, text, parent_tags) + '\n\n'

    ImageBlockConverter().convert(html)

The function for processing the ``<abc>`` tag is named ``convert_abc``;
``<hN>`` tags fall back to ``convert_hN(n, el, text, parent_tags)``.

Options
-------

``autolinks`` (True), ``bullets`` ('*+-'), ``code_language`` (''),
``code_language_callback`` (None), ``convert`` (None), ``default_title``
(False), ``escape_asterisks`` (True), ``escape_misc`` (False),
``escape_underscores`` (True), ``heading_style`` (UNDERLINED),
``keep_inline_images_in`` ([]), ``newline_style`` (SPACES), ``strip``
(None), ``strip_document`` (STRIP), ``strip_pre`` (STRIP),
``strong_em_symbol`` (ASTERISK), ``sub_symbol`` (''), ``sup_symbol`` (''),
``table_infer_header`` (False), ``wrap`` (False), ``wrap_width`` (80),
``bs4_options`` ('html.parser').

Command line
------------

.. code-block:: shell

    markdownify input.html > output.md
    cat input.html | markdownify > output.md
    markdownify --heading-style atx --bullets "-+*" input.html
    markdownify -h

Testing
-------

.. code-block:: shell

    python -m pytest

License
-------

MIT. See ``LICENSE``.
