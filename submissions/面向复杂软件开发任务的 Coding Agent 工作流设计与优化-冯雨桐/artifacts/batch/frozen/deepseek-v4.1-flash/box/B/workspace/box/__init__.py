"""Public API for the Box dictionary enhancement library."""

from __future__ import annotations

from .box import Box, NO_DEFAULT, _camel_killer, _get_dot_paths, _recursive_tuples
from .box_list import BoxList
from .config_box import ConfigBox
from .converters import (
    BOX_PARAMETERS,
    _from_json,
    _from_msgpack,
    _from_toml,
    _from_yaml,
    _to_json,
    _to_msgpack,
    _to_toml,
    _to_yaml,
    toml_read_library,
    toml_write_library,
)
from .exceptions import (
    BoxError,
    BoxKeyError,
    BoxTypeError,
    BoxValueError,
    BoxWarning,
)
from .from_file import box_from_file, box_from_string
from .shorthand_box import DDBox, SBox

__version__ = "7.0.0"

__all__ = [
    "Box",
    "BoxList",
    "ConfigBox",
    "SBox",
    "DDBox",
    "BoxError",
    "BoxKeyError",
    "BoxTypeError",
    "BoxValueError",
    "BoxWarning",
    "box_from_file",
    "box_from_string",
    "BOX_PARAMETERS",
    "__version__",
]
