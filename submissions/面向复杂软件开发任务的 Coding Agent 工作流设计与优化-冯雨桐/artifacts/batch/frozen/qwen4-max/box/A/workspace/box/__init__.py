#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Box: efficient dictionary enhancement for Python.

Unified API entry point::

    from box import Box, BoxList, ConfigBox, SBox, DDBox
    from box import BoxError, BoxKeyError, box_from_file, box_from_string
"""

__author__ = "Box Project Contributors"
__version__ = "7.3.2"

from box.box import Box
from box.box_list import BoxList
from box.config_box import ConfigBox
from box.exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning
from box.from_file import box_from_file, box_from_string
from box.shorthand_box import DDBox, SBox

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
    "__version__",
]