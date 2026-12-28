Box
===

Box is a Python library for efficient operation and enhancement of Python
dictionaries. It provides dot-notation access, recursive conversion of nested
dictionaries and lists, configuration helpers, and converters for JSON, YAML,
TOML and MessagePack.

Installation
------------

.. code-block:: bash

    pip install python-box

    # editable install for local development
    pip install -e .

    # run the verification suite configured by setup.py
    python setup.py test

Quick start
-----------

.. code-block:: python

    from box import Box, ConfigBox, BoxList, BoxError

    movie = Box({"Robin Hood: Men in Tights": {"imdb stars": 6.7, "length": 104}})
    movie["Robin Hood: Men in Tights"]["imdb stars"]

    data = Box({"user": {"name": "admin"}})
    assert data.user.name == "admin"

    config = ConfigBox(bb={"b1": "yes", "i0": "34", "f0": "5.5", "l0": "4,5,6,7,8"})
    assert config.bb.bool("b1") is True
    assert config.bb.int("i0") == 34

Core classes
------------

* ``Box`` — enhanced dictionary with attribute access
* ``BoxList`` — enhanced list that boxes nested mappings
* ``ConfigBox`` — configuration dictionary with type coercion
* ``SBox`` — shorthand Box with safe default access
* ``DDBox`` — default Box with bidirectional key/value lookup
* ``box_from_file`` / ``box_from_string`` — load a Box from a file or text

License
-------

MIT. See LICENSE.
