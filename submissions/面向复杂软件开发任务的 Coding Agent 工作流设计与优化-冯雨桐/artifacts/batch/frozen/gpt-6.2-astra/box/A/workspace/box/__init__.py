"""Enhanced dictionaries, recursive lists and configuration documents."""
from .box import Box
from .box_list import BoxList
from .config_box import ConfigBox
from .exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning
from .from_file import box_from_file, box_from_string
from .shorthand_box import SBox, DDBox

__version__ = '7.0.0'
__all__ = ['Box', 'BoxList', 'ConfigBox', 'SBox', 'DDBox', 'BoxError', 'BoxKeyError',
           'BoxTypeError', 'BoxValueError', 'BoxWarning', 'box_from_file', 'box_from_string',
           '__version__']
