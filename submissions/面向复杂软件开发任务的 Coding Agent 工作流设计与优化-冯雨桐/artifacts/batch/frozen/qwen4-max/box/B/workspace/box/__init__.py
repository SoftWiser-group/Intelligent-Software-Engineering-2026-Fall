"""Box: available Python dictionaries on steroids.

Unified API entry point::

    from box import Box, ConfigBox, BoxList, BoxError
"""

from box.box import NO_DEFAULT, Box
from box.box_list import BoxList
from box.config_box import ConfigBox
from box.exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning
from box.from_file import box_from_file, box_from_string
from box.shorthand_box import DDBox, SBox

__version__ = "7.0.0"

__author__ = "Box project contributors"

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
    "NO_DEFAULT",
    "__version__",
]
