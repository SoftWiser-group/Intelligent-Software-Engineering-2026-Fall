Python-Markdownify
==================

Python-Markdownify converts HTML to readable Markdown.  It is built on
BeautifulSoup and exposes both a convenience function and an extensible
converter class.

Installation
------------

.. code-block:: bash

   pip install .

The project requires Python 3.9 or newer and depends on BeautifulSoup 4 and
six.  On Python versions before 3.11 the ``tomli`` backport is installed so
that ``import tomllib`` works everywhere.

Quick start
-----------

.. code-block:: python

   from markdownify import markdownify

   markdownify('<b>Hello</b> <a href="http://github.com">GitHub</a>')
   # '**Hello** [GitHub](http://github.com)'

   markdownify('<h1>Title</h1>')
   # 'Title\n====='

Use ``MarkdownConverter`` when the same options are reused or when conversion
methods need to be customised:

.. code-block:: python

   from markdownify import MarkdownConverter

   converter = MarkdownConverter(heading_style='atx', bullets='-')
   print(converter.convert('<h1>Title</h1><ul><li>Item</li></ul>'))

Custom converters
-----------------

Every tag is handled by a ``convert_<tag>`` method.  Override a method while
keeping the rest of the default behaviour:

.. code-block:: python

   from markdownify import MarkdownConverter

   class ImageBlockConverter(MarkdownConverter):
       def convert_img(self, el, text, parent_tags):
           return super().convert_img(el, text, parent_tags) + '\n\n'

   ImageBlockConverter().convert('<img src="x.png" alt="x">text')
   # '![x](x.png)\n\ntext'

Options
-------

============================ ====================== ==========================================
Option                       Default                Description
============================ ====================== ==========================================
``strip``                    ``None``               Tags to leave out of the conversion.
``convert``                  ``None``               Tags to convert (exclusive with ``strip``).
``autolinks``                ``True``               Use ``<url>`` when link text equals its href.
``default_title``            ``False``              Use the href as a default link title.
``heading_style``            ``UNDERLINED``         ``UNDERLINED``, ``ATX`` or ``ATX_CLOSED``.
``bullets``                  ``'*+-'``              Bullet characters by nesting depth.
``strong_em_symbol``         ``ASTERISK``           ``ASTERISK`` or ``UNDERSCORE``.
``sub_symbol``               ``''``                 Optional subscript marker.
``sup_symbol``               ``''``                 Optional superscript marker.
``newline_style``            ``SPACES``             ``SPACES`` or ``BACKSLASH``.
``code_language``            ``''``                 Default fenced-code language.
``code_language_callback``   ``None``               Callable returning a code language.
``escape_asterisks``         ``True``               Escape literal asterisks.
``escape_underscores``       ``True``               Escape literal underscores.
``escape_misc``              ``False``              Escape additional Markdown punctuation.
``keep_inline_images_in``    ``[]``                 Parent tags where table-cell images stay.
``table_infer_header``       ``False``              Use the first table row as a header.
``wrap``                     ``False``              Wrap long text.
``wrap_width``               ``80``                 Wrap width.
``strip_document``           ``STRIP``              ``LSTRIP``, ``RSTRIP``, ``STRIP`` or ``None``.
``strip_pre``                ``STRIP``              ``STRIP``, ``STRIP_ONE`` or ``None``.
``bs4_options``              ``'html.parser'``      BeautifulSoup parser options.
============================ ====================== ==========================================

Command line
------------

.. code-block:: bash

   markdownify input.html > output.md
   cat input.html | markdownify > output.md
   markdownify -h

The command line accepts the same option names in kebab case, for example
``--heading-style atx``, ``--bullets=-+*``, ``--code-language python``,
``--table-infer-header`` and ``--wrap --wrap-width 80``.

Running the tests
-----------------

.. code-block:: bash

   python -m pytest -q
