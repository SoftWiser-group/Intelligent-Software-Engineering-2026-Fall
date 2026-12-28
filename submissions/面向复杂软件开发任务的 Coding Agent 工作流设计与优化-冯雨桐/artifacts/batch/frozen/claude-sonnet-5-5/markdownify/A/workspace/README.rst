Python-Markdownify
==================

Convert HTML to Markdown, built on BeautifulSoup4.

Installation
------------

.. code-block:: bash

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

``strip`` and ``convert`` are mutually exclusive.

Options
-------

autolinks
    Use ``<url>`` when the link text equals the href. Default ``True``.
default_title
    Use the href as the link title when none is set. Default ``False``.
heading_style
    ``UNDERLINED`` (default), ``ATX`` or ``ATX_CLOSED``.
bullets
    Bullet characters, cycled by nesting depth. Default ``'*+-'``.
strong_em_symbol
    ``ASTERISK`` (default) or ``UNDERSCORE``.
sub_symbol, sup_symbol
    Markup placed around ``<sub>`` and ``<sup>`` text. Default ``''``.
newline_style
    ``SPACES`` (default) or ``BACKSLASH``.
code_language, code_language_callback
    Language for fenced code blocks, or a function taking the ``<pre>``
    element and returning one.
escape_asterisks, escape_underscores, escape_misc
    Control escaping of Markdown characters.
keep_inline_images_in
    Parent tags in which ``<img>`` is converted even in inline contexts.
table_infer_header
    Treat the first row of a headerless table as the header.
wrap, wrap_width
    Wrap paragraphs at ``wrap_width`` (default 80).
strip_document
    ``STRIP`` (default), ``LSTRIP``, ``RSTRIP`` or ``None``.
strip_pre
    ``STRIP`` (default), ``STRIP_ONE`` or ``None``.
bs4_options
    Parser name or dict of ``BeautifulSoup`` keyword arguments.
    Default ``'html.parser'``.

Custom converters
-----------------

.. code-block:: python

    from markdownify import MarkdownConverter

    class ImageBlockConverter(MarkdownConverter):
        def convert_img(self, el, text, parent_tags):
            return super().convert_img(el, text, parent_tags) + '\n\n'

    ImageBlockConverter().convert(html)

A handler for ``<abc>`` is named ``convert_abc``. Headings fall back to
``convert_hN(n, el, text, parent_tags)``.

Command line
------------

.. code-block:: bash

    markdownify input.html > output.md
    cat input.html | markdownify --heading-style atx
    markdownify --strip a,b input.html
    markdownify -h

Testing
-------

.. code-block:: bash

    pip install -e .[test]
    pytest
