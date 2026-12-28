jsonlines
=========

Python library to simplify working with JSON Lines (line-by-line JSON)
formatted data.

.. automodule:: jsonlines.jsonlines
   :members: Reader, Writer, open, Error, InvalidLineError
   :undoc-members:

Usage example
-------------

.. code-block:: python

   import jsonlines

   with jsonlines.open("data.jsonl", "w") as writer:
       writer.write_all([{"a": 1}, {"b": 2}])

   with jsonlines.open("data.jsonl") as reader:
       for obj in reader:
           print(obj)

Indices
-------

* :ref:`genindex`
* :ref:`modindex`
