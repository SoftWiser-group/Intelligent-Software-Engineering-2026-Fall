#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ShorthandBox (SBox) and DefaultValueBox (DDBox) convenience classes.
"""

from box.box import Box


class SBox(Box):
    """
    ShorthandBox: gives property style access to the common conversions.

    ``sbox.dict``, ``sbox.json``, ``sbox.yaml`` and ``sbox.toml`` are
    shorthands for ``to_dict()`` / ``to_json()`` / ``to_yaml()`` /
    ``to_toml()``.  Sub boxes are automatically SBox instances as well,
    so shorthand and safe access work at every level.
    """

    @property
    def dict(self):
        return self.to_dict()

    @property
    def json(self):
        return self.to_json()

    @property
    def yaml(self):
        return self.to_yaml()

    @property
    def toml(self):
        return self.to_toml()


class DDBox(Box):
    """
    DefaultValueBox: a Box that never raises on missing keys.

    Missing keys return ``None`` (``default_box=True`` with
    ``default_box_attr=None``), which makes it safe to probe arbitrary
    configuration paths without try/except blocks.
    """

    def __new__(cls, *args, **kwargs):
        kwargs["default_box"] = True
        kwargs["default_box_attr"] = None
        return super().__new__(cls, *args, **kwargs)

    def __init__(self, *args, **kwargs):
        kwargs["default_box"] = True
        kwargs["default_box_attr"] = None
        super().__init__(*args, **kwargs)