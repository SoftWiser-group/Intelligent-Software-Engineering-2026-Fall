"""Public API for the Box dictionary enhancement library."""

from box.box import Box
from box.box_list import BoxList
from box.config_box import ConfigBox
from box.exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError
from box.from_file import box_from_file, box_from_string
from box.shorthand_box import DDBox, SBox

__version__ = "7.2.0"
__author__ = "Box contributors"
__license__ = "MIT"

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
    "box_from_file",
    "box_from_string",
    "__version__",
]
