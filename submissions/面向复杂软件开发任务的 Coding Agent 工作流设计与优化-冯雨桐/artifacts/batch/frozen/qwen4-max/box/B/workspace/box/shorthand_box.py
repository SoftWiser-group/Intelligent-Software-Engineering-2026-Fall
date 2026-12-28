"""Shorthand Box variants: SBox and DDBox."""

from box.box import NO_DEFAULT, Box


class SBox(Box):
    """Shorthand Box: no need to type ``box["item"]["item2"]``.

    Behaves like Box, and propagates its own class to all children so
    shorthand style access (and options such as ``camel_killer_box``)
    work at every level of nesting.
    """


class DDBox(Box):
    """Default Dictionary Box.

    A Box that returns a recursive default DDBox for any missing key
    instead of raising, at any depth. An explicitly supplied
    ``default_box_attr`` (e.g. ``None`` or a scalar) overrides the default.
    """

    def __new__(cls, *args, default_box=True, default_box_attr=NO_DEFAULT, **kwargs):
        return super().__new__(cls, *args, default_box=default_box, default_box_attr=default_box_attr, **kwargs)

    def __init__(self, *args, default_box=True, default_box_attr=NO_DEFAULT, **kwargs):
        super().__init__(*args, default_box=default_box, default_box_attr=default_box_attr, **kwargs)
