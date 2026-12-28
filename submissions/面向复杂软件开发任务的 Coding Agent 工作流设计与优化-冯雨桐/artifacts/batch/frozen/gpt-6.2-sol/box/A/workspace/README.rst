Box
===

Box wraps dictionaries and lists so nested data can be accessed through
attributes, subscriptions, or dotted paths. The distribution is named
``python-box`` and its import package is ``box``. Core usage needs only
Python 3.9 or later.

Install
-------

.. code-block:: console

   python -m pip install .
   python -m pip install -e .

The ``yaml``, ``ruamel``, ``toml``, and ``msgpack`` extras enable optional
formats. Install ``.[all]`` to enable all common formats together. JSON and
CSV use the standard library.

Use
---

.. code-block:: python

   from box import Box, BoxList, ConfigBox, box_from_file

   data = Box({'user': {'name': 'admin'}, 'roles': [{'name': 'owner'}]}, box_dots=True)
   assert data.user.name == 'admin'
   assert data['roles[0].name'] == 'owner'
   data.to_json('users.json', indent=2)
   assert box_from_file('users.json') == data

   users = BoxList([{'name': 'Alice'}, {'name': 'Bob'}])
   assert users[0].name == 'Alice'

   config = ConfigBox(default_box=True)
   config.database.port = '5432'
   assert config.database.int('port') == 5432

Configuration
-------------

``default_box=True`` creates nested boxes for missing keys. Set
``default_box_attr`` to a factory or template to customize those values.
``get`` and membership tests do not create entries. ``SBox`` returns ``None``
for missing entries by default and leaves the mapping unchanged. ``DDBox``
also supports reverse subscription by value. A direct key takes precedence,
and the first match wins when multiple keys have the same value.

``camel_killer_box=True`` normalizes camelCase keys to snake_case. With
``conversion_box=True``, keys like ``'first name'`` can be accessed as
``first_name`` without changing the stored key. Built-in attributes such as
``items`` take precedence over data containing that name. Use subscription
to access those entries. ``box_namespace`` sets the starting namespace for
nested containers. ``box_recast`` maps keys to conversion callables.

``ConfigBox.from_env('APP_')`` reads prefixed environment variables. For
example, ``APP_DATABASE__PORT=5432`` becomes ``config.database.port``.
``update_from_env`` overlays environment values, ``with_defaults`` fills in
missing settings, and ``validate`` checks required fields using types,
predicates, or nested schemas. ``from_env`` accepts an explicit mapping via
``environ`` for reproducible tests.

Merging and formats
-------------------

Addition merges nested mappings. The ``|`` operator replaces each duplicate
key with the right-hand value. Subtraction removes named top-level keys.
``merge_update`` also accepts ``box_merge_lists='extend'`` or ``'unique'``.
Use ``frozen_box=True`` for read-only containers. Nested input lists are
stored as tuples in frozen boxes and exported as lists by ``to_dict``.
Coordinate compound reads and writes if multiple threads share a mutable box.

``to_json``, ``to_yaml``, ``to_toml``, and ``to_msgpack`` return serialized
content if no filename is supplied. Writing to a path is atomic by default.
Matching class methods accept contents or ``filename=``. File loaders select
the format from the file extension unless ``file_type`` is given. ``BoxList``
also supports CSV and newline-delimited JSON. To store a list in a TOML table,
use ``key_name`` on both the read and write methods.

Run the tests with ``python setup.py test`` or
``python -m unittest discover -s tests``. ``examples/`` contains usage and
performance examples.
