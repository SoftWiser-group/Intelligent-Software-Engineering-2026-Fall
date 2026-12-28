Python-Markdownify
==================

Python-Markdownify converts HTML to readable Markdown.  It uses
BeautifulSoup_ to parse HTML and exposes both a convenient ``markdownify``
function and a configurable ``MarkdownConverter`` class.

Installation
------------

.. code-block:: console

   pip install .

Usage
-----

.. code-block:: python

   from markdownify import markdownify

   markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>')
   # '**Hello** [GitHub](http://github.com)'

For more control, create a converter:

.. code-block:: python

   from markdownify import ATX, MarkdownConverter

   converter = MarkdownConverter(heading_style=ATX, bullets='*+-')
   converter.convert('<h1>Title</h1><ul><li>Item</li></ul>')

Custom converters subclass ``MarkdownConverter`` and override the method named
after the HTML tag:

.. code-block:: python

   class MyConverter(MarkdownConverter):
       def convert_img(self, el, text, parent_tags):
           return super().convert_img(el, text, parent_tags) + '\n\n'

Command line
------------

.. code-block:: console

   markdownify input.html > output.md
   cat input.html | markdownify --heading-style atx > output.md

Run ``markdownify --help`` for the full option list.

.. _BeautifulSoup: https://www.crummy.com/software/BeautifulSoup/
