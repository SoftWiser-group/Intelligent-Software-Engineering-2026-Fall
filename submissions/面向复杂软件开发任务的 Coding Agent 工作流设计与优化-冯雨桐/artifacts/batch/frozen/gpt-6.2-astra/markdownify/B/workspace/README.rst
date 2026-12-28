Python-Markdownify
==================

Install the library from the project directory with ``python -m pip install .``.
Use ``markdownify`` to convert an HTML string into Markdown.

.. code-block:: python

    from markdownify import markdownify

    html = '<b>Hello</b> <a href="http://github.com">GitHub</a>'
    assert markdownify(html) == '**Hello** [GitHub](http://github.com)'
    assert markdownify(html, strip=['a']) == '**Hello** GitHub'

Use ``MarkdownConverter.convert_soup`` to convert an existing BeautifulSoup
object. Subclasses can override ``convert_TAG(self, el, text, parent_tags)``.
Each handler receives the original element, its rendered children and the set
of ancestor tags. In handler names, hyphens in custom tag names become
underscores.

Structured content
------------------

Ordered lists preserve their starting number. Continuation lines align beneath
the item text, including when the number has two or more digits.

.. code-block:: python

    html = '<ol start="10"><li><p>first</p><p>more</p></li><li>next</li></ol>'
    assert markdownify(html) == '10. first\n\n    more\n11. next'

Set ``table_infer_header=True`` to use the first data row as a header. Cells
with ``colspan`` expand into multiple Markdown columns. Use ``code_language``
for a fixed fence label or supply ``code_language_callback`` to choose the
language from each ``pre`` element. ``strip_pre='strip_one'`` removes one
boundary line break on each side of the code.

Command line
------------

The installed ``markdownify`` command reads a UTF-8 HTML file or standard
input and writes Markdown to standard output.

.. code-block:: console

    $ printf '<h1><b>Heading</b></h1>' | markdownify --strip b --heading-style atx
    # Heading
    $ markdownify --table-infer-header input.html > output.md
    $ markdownify --help

Supply tag names as a comma-separated list or as separate arguments. Use
``--strip`` to omit markup for particular tags or ``--convert`` to select
which tags receive markup. Both filters preserve the tags' child content.

To run the tests after installing, use ``python -m unittest discover -s tests -v``
with the installation's scripts directory on ``PATH``.
