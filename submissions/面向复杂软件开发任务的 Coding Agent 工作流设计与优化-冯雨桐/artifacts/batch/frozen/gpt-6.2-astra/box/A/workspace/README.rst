Box
===

Box wraps nested mappings and lists so that Python code can access data by
attribute, key, index or path. Install the project with ``pip install .`` or
use ``pip install -e .`` for development. The core runs on Python 3.9 and later.

.. code-block:: python

    from box import Box, ConfigBox, box_from_string

    app = Box({'active users': [{'name': 'Ada'}]}, box_dots=True)
    assert app.active_users[0].name == app['active users[0].name']
    app.active_users.append({'name': 'Lin'})
    assert box_from_string(app.to_json()) == app

    config = ConfigBox.from_env('APP_', environ={'APP_DB__PORT': '5432'})
    assert config.db.getint('port') == 5432
    config.merge_update({'db': {'host': 'localhost'}})

Working with keys
-----------------

Dictionary methods keep their standard attribute names. Use ``box['items']``
for a data key named ``items``. Safe names such as ``active_users`` refer to
the original key. Set ``box_duplicates='error'`` to reject ambiguous aliases.
``camel_killer_box=True`` normalizes keys as they are stored. ``box_recast``
accepts a mapping of keys to conversion callables. A failed conversion raises
``BoxTypeError`` before the value is stored. Set ``box_class`` to your Box
subclass to use it for nested mappings. A child's ``_box_config['box_namespace']``
records the path at which it was created.

Use ``default_box=True`` to create missing branches on access. With
``default_box_create_on_get=False`` a missing branch becomes visible when you
write to it. ``SBox`` adds defaults and properties such as ``.json`` and
``.dict``. ``DDBox`` also enables paths and reverse lookup. An existing key
takes precedence, followed by the first matching value in insertion order.
``frozen_box=True`` prevents mutation and represents nested lists as tuples.

Use ``a + b`` for recursive merging, ``a | b`` for top-level replacement and
``a - b`` to remove keys. ``merge_update`` accepts ``box_merge_lists='extend'``
or ``'unique'``. Use ``to_dict()`` and ``to_list()`` to export native containers.

Files and strings
-----------------

``box_from_file(path)`` selects a reader by extension. Use ``file_type`` to
override it. ``box_from_string(text, 'yaml')`` selects the root container from
the parsed data. Writers return serialized text or bytes. With ``filename``
they atomically replace the destination and return ``None``.

JSON and CSV use Python's standard library. Install ``.[yaml,toml,msgpack]``
for optional codecs. YAML uses a safe loader. TOML reading uses ``tomllib``,
``tomli`` or ``toml`` and writing uses ``tomli-w`` or ``toml``. A BoxList can
write JSON Lines with ``multiline=True`` or store its rows under a TOML table
key with ``key_name``. CSV readers preserve field values as strings.

Verification
------------

Run ``python setup.py test`` for functional verification. The package build
also imports the built modules and exercises the public API. The examples
directory contains a configuration workflow and a local timing and allocation
benchmark. Concurrent read-modify-write operations on shared containers need
application-level synchronization. Pickle preserves Box options when sending
a container through a multiprocessing queue. Custom factories and recast
callables used with multiprocessing must themselves support pickling.
