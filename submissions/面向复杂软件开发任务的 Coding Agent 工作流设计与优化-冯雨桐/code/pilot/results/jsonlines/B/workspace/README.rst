jsonlines
=========

Python library to simplify working with `JSON Lines`_ (line-by-line JSON)
formatted data, also known as newline-delimited JSON (ndjson).

.. _JSON Lines: https://jsonlines.org/

Features
--------

* Efficient, streaming line-by-line reading and writing of large files
* Support for all standard JSON data types
* Flexible error handling: typed reads, null handling, empty-line and
  invalid-line skipping
* Multiple character encodings (via text file objects) and automatic
  UTF-8 BOM / RFC 7464 record separator handling
* Python iterator interface and context manager (``with``) support
* Multiple JSON backends for performance: orjson_, then ujson_, falling
  back to the standard library ``json`` module
* Fully type annotated (PEP 561), with ``@overload`` hints for typed reads

.. _orjson: https://pypi.org/project/orjson/
.. _ujson: https://pypi.org/project/ujson/

Installation
------------

.. code-block:: console

   pip install .

Usage
-----

.. code-block:: python

   import jsonlines

   with jsonlines.open("data.jsonl", "w") as writer:
       writer.write_all([{"a": 1}, {"b": 2}])

   with jsonlines.open("data.jsonl") as reader:
       for obj in reader:
           print(obj)

Readers and writers can also wrap already opened file-like objects
(text or binary) or, for readers, any iterable of lines:

.. code-block:: python

   reader = jsonlines.Reader(['{"a": 1}', '{"b": 2}'])
   assert list(reader) == [{"a": 1}, {"b": 2}]

Typed reads and error handling:

.. code-block:: python

   with jsonlines.open("numbers.jsonl") as reader:
       for number in reader.iter(type=int, skip_invalid=True):
           ...

License
-------

BSD 3-clause license. See ``LICENSE.rst``.
