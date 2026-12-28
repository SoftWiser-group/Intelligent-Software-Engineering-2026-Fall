Box
===

Install the local project with ``python -m pip install .`` or use
``python -m pip install -e .`` for an editable installation. The ``yaml``,
``toml``, ``msgpack`` and ``all`` extras install optional codecs.

Containers and configuration
----------------------------

Nested mappings and lists inherit their parent's settings. Brackets also
accept paths when ``box_dots=True``.

.. code-block:: python

    from box import Box, ConfigBox

    users = Box({'team': [{'name': 'Ada'}]}, box_dots=True)
    assert users.team[0].name == users['team[0].name']
    users['team[0].name'] = 'Grace'

    env = {'APP_DATABASE__PORT': '5432', 'APP_DATABASE__ENABLED': 'no'}
    cfg = ConfigBox.from_env('APP_', namespace='server', environ=env)
    assert cfg.server.database.int('port') == 5432
    assert cfg.server.database.bool('enabled') is False
    assert cfg.server.database.getfloat('timeout', 1.5) == 1.5

``update_from_env`` merges new settings into an existing configuration. It
strips the prefix, lowercases field names and splits nested names on ``__``.
Environment values remain strings until read through a typed getter or
converted by a ``box_recast`` rule. ``SBox`` supplies shorthand exports such
as ``.json``. ``DDBox`` creates missing children and supports reverse lookup
by a unique value. An existing key takes precedence over a reverse match.

Persistence
-----------

.. code-block:: python

    from box import BoxList, box_from_file, box_from_string

    rows = box_from_string('[{"name":"Grace"}]', 'json')
    rows.to_json('users.jsonl', multiline=True)
    assert box_from_file('users.jsonl')[0].name == 'Grace'
    text = rows.to_toml(key_name='users')
    assert BoxList.from_toml(text, key_name='users') == rows

File writes replace the destination atomically after encoding and writing
succeed. Omitting the filename returns text or MessagePack bytes. CSV reads
return string fields by default. YAML reads use a safe loader.

Run ``python setup.py test`` to exercise the public API, serialization,
process transfers, and offline regular and editable installs. Install the
optional codecs to run their round-trip tests.
