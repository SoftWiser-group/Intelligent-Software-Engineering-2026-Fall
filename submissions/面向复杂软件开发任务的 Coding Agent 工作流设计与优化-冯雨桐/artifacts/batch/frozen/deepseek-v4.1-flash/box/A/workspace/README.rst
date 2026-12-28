Box
===

Box is a pure-Python dictionary enhancement library.  It provides recursive
conversion of nested dictionaries and lists, dot-notation access, configuration
helpers, and serialization to JSON, YAML, TOML, MessagePack, and CSV.

Quick start
-----------

.. code-block:: python

   from box import Box, BoxList, ConfigBox

   data = Box({"user": {"name": "admin"}})
   assert data.user.name == "admin"

   values = ConfigBox({"port": "5432"})
   assert values.int("port") == 5432

   users = BoxList([{"name": "Alice"}])
   assert users[0].name == "Alice"

   data.to_json("config.json", indent=2)

Optional formats are enabled when the corresponding library is installed.
