Changelog
=========

7.0.0
-----

* Core ``Box`` with dot-notation access, recursive conversion, safe attribute
  mapping, default box, frozen box, camel killer, box dots, recast and
  intact types.
* ``BoxList`` with dotted/tuple indexing and automatic conversion.
* ``ConfigBox`` (bool/int/float/list casts and get* helpers), ``SBox`` and
  ``DDBox`` variants.
* Merge operators: ``+``/``+=`` deep merge, ``-``/``-=``, ``|``/``|=``,
  ``merge_update`` with list extend/unique modes.
* Converters for JSON, YAML (ruamel.yaml or PyYAML), TOML (tomllib/tomli/toml
  read, tomli-w/toml write), MessagePack and CSV, with atomic file writes.
* ``box_from_file`` / ``box_from_string`` unified loaders.
* Pickle/multiprocessing support, type stubs and ``py.typed``.
* Installable packaging with extras and ``python setup.py test``.
