Box
===

Box provides enhanced Python dictionaries and lists with recursive conversion,
attribute-style access, dotted paths, configuration helpers, and serialization
to JSON, YAML, TOML, MessagePack, and CSV.

Installation
------------

Install from the project directory::

    pip install .
    pip install -e .

The core package is pure Python and has no required third-party dependencies.
Optional format support can be installed with setuptools extras::

    pip install ".[yaml,toml,msgpack]"

Quick start
-----------

.. code-block:: python

    from box import Box, BoxList, ConfigBox

    movie = Box({"user": {"name": "admin", "roles": ["admin", "user"]}})
    assert movie.user.name == "admin"
    assert movie.user.roles[0] == "admin"
    assert isinstance(movie.user.roles, BoxList)

    config = ConfigBox(port="8080", enabled="yes")
    assert config.int("port") == 8080
    assert config.bool("enabled") is True

Features
--------

* Recursive conversion of mappings and lists.
* Dot access and optional dotted-path access through ``box_dots=True``.
* Safe attribute names, keyword handling, and camelCase conversion.
* Default-box behaviour with immutable copies of mutable defaults.
* Frozen read-only boxes and nested frozen containers.
* Deep dictionary merging with ``+`` and ``merge_update``.
* JSON, YAML, TOML, MessagePack, and CSV serialization.
* Atomic file replacement for failed or interrupted writes.
* Type information through ``py.typed`` and bundled ``.pyi`` stubs.

Serialization
-------------

.. code-block:: python

    from box import Box, box_from_file, box_from_string

    data = Box({"users": [{"name": "Ada"}]})
    payload = data.to_json(indent=2)
    restored = Box.from_json(payload)
    assert restored == data

    from_text = box_from_string(payload)          # JSON by default
    from_yaml = box_from_file("settings.yaml")   # dispatches on suffix

Tests
-----

Run the local regression suite with::

    python -m pytest -q

The package also exposes a dependency-free verification command::

    python setup.py test

License
-------

MIT. See ``LICENSE``.
