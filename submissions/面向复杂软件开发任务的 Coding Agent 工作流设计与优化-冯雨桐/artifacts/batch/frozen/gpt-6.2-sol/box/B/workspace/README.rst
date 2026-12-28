Box
===

Box wraps dictionaries and lists so you can access nested data as attributes.
The ``python-box`` distribution supports Python 3.9 and newer. Install a local
checkout with ``python -m pip install .`` or use ``python -m pip install -e .``
for an editable install.

Core containers
---------------

.. code-block:: python

    from box import Box, BoxList, ConfigBox

    data = Box({"user": {"name": "admin"}, "roles": [{"name": "editor"}]}, box_dots=True)
    assert data.user.name == "admin"
    assert isinstance(data.roles, BoxList)
    assert data["roles[0].name"] == "editor"

    config = ConfigBox(database={"enabled": "yes", "port": "5432"}, box_namespace=("app",))
    assert config.database.bool("enabled")
    port = config.database.int("port")  # APP_DATABASE_PORT takes precedence if set
    config.update_validated({"database": {"port": port}}, {"database": {"port": int}})

Use bracket access for keys that share a name with a dictionary method. With
``box_dots=True``, a literal key takes precedence over a nested path. Use
``default_box=True`` to create missing entries on access and ``frozen_box=True``
to prevent writes to the container and its boxed children. ``SBox`` returns
``None`` for an undefined data attribute. ``DDBox`` supports reverse lookups
through brackets when a direct key is absent.

Use ``+`` for deep dictionary merging, ``|`` for shallow overrides, and ``-``
to remove keys. ``merge_update`` accepts ``box_merge_lists="extend"`` or
``box_merge_lists="unique"`` when lists should be combined instead of replaced.

Formats
-------

JSON, JSON Lines, and CSV use the standard library. Install optional support
from a local checkout with ``python -m pip install '.[all]'``. The ``yaml``,
``ruamel``, ``toml``, and ``msgpack`` extras are also available individually.
TOML reading uses the standard library on Python 3.11 and newer.

.. code-block:: python

    from box import BoxList, box_from_file, box_from_string

    rows = BoxList([{"name": "Alice"}, {"name": "Bob"}])
    rows.to_json("users.jsonl", multiline=True)
    assert box_from_file("users.jsonl") == rows
    assert box_from_string(rows.to_csv(), "csv") == rows

A ``to_*`` method returns text or bytes when no filename is supplied. With a
filename, the method writes atomically by default and returns ``None``. Use
``key_name`` for a top-level ``BoxList`` stored as a TOML array. File loaders
infer the format from the extension, with an optional ``file_type`` override.

Run ``python setup.py test`` to verify the containers, process transfer, file
formats, and local installation.
