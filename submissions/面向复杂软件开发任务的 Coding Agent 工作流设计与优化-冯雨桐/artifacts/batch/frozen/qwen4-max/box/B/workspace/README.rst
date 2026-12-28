Box: Python Dictionaries on Steroids
====================================

Box is a Python library for efficient operation and enhancement of Python
dictionaries: dot-notation access, recursive conversion, multiple file
formats (JSON, YAML, TOML, MessagePack, CSV), configuration management and
advanced dictionary operations.

Installation
------------

.. code-block:: bash

    pip install .            # regular install
    pip install -e .         # editable install
    pip install -e ".[all]"  # with all optional format libraries

Optional extras: ``yaml`` (ruamel.yaml), ``pyyaml``, ``toml`` (tomli/tomli-w),
``msgpack``, ``all``, ``dev``.

Quick start
-----------

.. code-block:: python

    from box import Box, BoxList, ConfigBox, SBox, DDBox
    from box import box_from_file, box_from_string

    # Dot notation access with automatic recursive conversion
    movie_box = Box({"Robin Hood: Men in Tights": {"imdb stars": 6.7}})
    movie_box.Robin_Hood_Men_in_Tights.imdb_stars   # 6.7

    Box({"user": {"name": "admin"}}).user.name      # "admin"

    # CamelCase to snake_case
    config = Box(camel_killer_box=True)
    config.userName = "admin"                        # stored as user_name

    # Configuration management
    cns = ConfigBox(bb={"b1": "yes", "i0": "34", "l0": "4,5,6"})
    cns.bb.bool("b1")     # True
    cns.bb.int("i0")      # 34
    cns.bb.list("l0")     # [4, 5, 6]

    # Deep merge / override / subtraction
    Box(c=1, d={"sub": 1}) + dict(d={"val": 2})     # deep merge
    Box(a=1) | dict(a=2)                             # override
    Box(a=1, b=2) - Box(b=2)                         # Box(a=1)

    # File formats
    data = Box({"user": {"name": "admin"}})
    data.to_json("config.json", indent=2)
    data.to_yaml("config.yaml", default_flow_style=False)
    data.to_toml("config.toml")
    data.to_msgpack("config.msgpack")
    loaded = box_from_file("config.json")
    parsed = box_from_string(data.to_json(), file_type="json")

    # Enhanced lists
    users = BoxList([{"name": "Alice"}, {"name": "Bob"}])
    users[0].name                                    # "Alice"
    users.to_csv("users.csv")

Key options
-----------

``default_box``, ``default_box_attr``, ``frozen_box``, ``camel_killer_box``,
``conversion_box``, ``box_dots``, ``box_recast``, ``box_intact_types``,
``modify_tuples_box``, ``box_safe_prefix``, ``box_duplicates``,
``box_class``, ``box_namespace``. See the API guide in the project
specification for details.

Testing
-------

.. code-block:: bash

    python -m pytest tests
    python setup.py test     # full-function verification

Examples
--------

Run ``python examples/box_demo.py`` for a tour of all features.

License
-------

MIT — see LICENSE.
