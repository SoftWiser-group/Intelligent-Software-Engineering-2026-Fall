jsonlines
=========

Python library to simplify working with `JSON Lines`_ (newline-delimited
JSON, ``.jsonl`` / ``.ndjson``) files.

.. _JSON Lines: https://jsonlines.org/

Features
--------

* Efficient line-by-line reading and writing: one JSON value per line.
* Streaming processing of large files via iterators.
* Support for all standard JSON data types.
* Typed reads with optional type validation.
* Robust error handling with line numbers and original line contents.
* Multiple character encodings (via the wrapped file objects) and
  automatic UTF-8 BOM detection.
* Support for RFC 7464 JSON text sequences (record separators are
  skipped).
* Uses the fastest available JSON library: orjson_, then ujson_, then
  the standard library ``json`` module. Custom ``loads``/``dumps``
  callables are also supported.
* Fully type-annotated (ships a ``py.typed`` marker) and supports mypy
  static type checking.

.. _orjson: https://pypi.org/project/orjson/
.. _ujson: https://pypi.org/project/ujson/

Installation
------------

.. code-block:: bash

    pip install .

Usage
-----

.. code-block:: python

    import jsonlines

    # Reading
    with jsonlines.open("input.jsonl") as reader:
        for obj in reader:
            print(obj)

    # Writing
    with jsonlines.open("output.jsonl", mode="w") as writer:
        writer.write({"a": 1})
        writer.write_all([{"b": 2}, {"c": 3}])

    # Working with file-like objects
    import io

    fp = io.StringIO()
    with jsonlines.Writer(fp, compact=True, sort_keys=True) as writer:
        writer.write({"b": 2, "a": 1})

    # Typed iteration, skipping empty and invalid lines
    with jsonlines.Reader(["1\n", "\n", "oops\n", "2\n"]) as reader:
        numbers = list(reader.iter(type=int, skip_empty=True, skip_invalid=True))
        assert numbers == [1, 2]

License
-------

BSD 3-clause license. See ``LICENSE.rst``.
