Python-Markdownify
==================

Python-Markdownify converts HTML strings and BeautifulSoup trees to Markdown.
It supports headings, links, media, lists, tables, and fenced code blocks.

Install the project from this directory with ``python -m pip install .``.

Python API
----------

.. code-block:: python

   from markdownify import markdownify

   html = '<b>Hello</b> <a href="http://github.com">GitHub</a>'
   assert markdownify(html) == '**Hello** [GitHub](http://github.com)'
   assert markdownify(html, strip=['a']) == '**Hello** GitHub'

Use ``MarkdownConverter`` to configure conversion once or override a tag
handler. Each handler receives the BeautifulSoup tag, the rendered child text,
and a set of ancestor tag names.

.. code-block:: python

   from bs4 import BeautifulSoup
   from markdownify import ATX, MarkdownConverter

   class CustomConverter(MarkdownConverter):
       def convert_mark(self, el, text, parent_tags):
           return f'=={text}=='

   soup = BeautifulSoup('<h1>Title</h1><p><mark>Note</mark></p>', 'html.parser')
   converter = CustomConverter(heading_style=ATX)
   assert converter.convert_soup(soup) == '# Title\n\n==Note=='

``strip`` and ``convert`` are mutually exclusive. Both preserve a filtered
tag's child content. Headings default to underlines for levels one and two.
``strip_document=None`` preserves rendered document padding. ``bs4_options``
accepts a parser name or a mapping of BeautifulSoup keyword arguments.

Command line
------------

Read a file directly or pipe HTML through standard input.

.. code-block:: console

   $ markdownify --heading-style atx --strip a,b input.html > output.md
   $ markdownify --no-autolinks --table-infer-header < input.html
   $ markdownify --bullets=-+* -- input.html
   $ markdownify --help

Tests
-----

Run ``python -m unittest discover -s tests`` from the project directory.
