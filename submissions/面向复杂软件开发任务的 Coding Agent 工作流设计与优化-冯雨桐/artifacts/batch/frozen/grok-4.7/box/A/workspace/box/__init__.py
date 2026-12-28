"""Box: efficient dictionary operations and beautification.

Users can access the public API with::

    from box import Box, ConfigBox, BoxList, BoxError
"""

from box.box import NO_DEFAULT, Box, _camel_killer, _get_dot_paths, _recursive_tuples
from box.box_list import BoxList
from box.config_box import ConfigBox
from box.converters import (
    BOX_PARAMETERS,
    _from_toml,
    _to_json,
    _to_msgpack,
    _to_toml,
    _to_yaml,
    msgpack_available,
    toml_available,
    toml_read_library,
    toml_write_library,
    yaml_available,
)
from box.exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning
from box.from_file import box_from_file, box_from_string
from box.shorthand_box import DDBox, SBox

__version__ = "7.2.0"

__all__ = [
    "Box",
    "BoxList",
    "BoxError",
    "BoxKeyError",
    "BoxTypeError",
    "BoxValueError",
    "BoxWarning",
    "ConfigBox",
    "SBox",
    "DDBox",
    "NO_DEFAULT",
    "box_from_file",
    "box_from_string",
    "__version__",
    "BOX_PARAMETERS",
]
