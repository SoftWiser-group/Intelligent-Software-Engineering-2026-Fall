Python-Markdownify
==================

Convert HTML strings, files, or BeautifulSoup trees to Markdown. Install the
project with ``python -m pip install .``. The Python API and the ``markdownify``
command share the same options.

Python API
----------

.. code-block:: python

    from markdownify import ATX, MarkdownConverter, markdownify

    html = '<b>Hello</b> <a href="http://github.com">GitHub</a>'
    assert markdownify(html) == '**Hello** [GitHub](http://github.com)'
    assert markdownify(html, strip=['a']) == '**Hello** GitHub'

    converter = MarkdownConverter(heading_style=ATX)
    soup = converter.parse('<h1>Draft</h1>')
    soup.h1.string.replace_with('Notes')
    assert converter.convert_soup(soup) == '# Notes'

Use ``convert`` to include specific tag handlers or ``strip`` to exclude them.
Both filters preserve the rendered contents of the selected elements. By
default the converter strips outer document newlines. Set ``strip_document``
to ``None`` to retain them. ``strip_pre`` independently controls blank lines
inside fenced code. ``code_language_callback`` accepts a function that takes
a BeautifulSoup ``pre`` element and returns its language label.

Headings use underlines at levels one and two by default. ``heading_style``
also accepts ``atx`` and ``atx_closed``. ``bullets`` selects a sequence of
markers for nested unordered lists. Set ``table_infer_header=True`` to use the
first row of a headerless table as its heading. ``bs4_options`` accepts a
parser name or a dictionary of BeautifulSoup keyword arguments.

Custom handlers
---------------

Subclass ``MarkdownConverter`` to change the rendering of a tag. Each handler
receives the element, its converted contents, and its ancestor context.

.. code-block:: python

    class HighlightConverter(MarkdownConverter):
        def convert_mark(self, el, text, parent_tags):
            return '==' + text + '=='

    assert HighlightConverter().convert('<mark>review</mark>') == '==review=='

Command line
------------

.. code-block:: console

    $ markdownify --heading-style atx input.html > output.md
    $ printf '<p>Hello <i>there</i></p>' | markdownify
    Hello *there*
    $ markdownify --strip a,b --wrap --wrap-width 72 input.html
    $ markdownify --help

Run the tests with ``python -m pip install '.[test]'`` and ``python -m pytest``.
