"""Convenient pre-configured Box classes."""

from __future__ import annotations

from typing import Any

from box.box import Box


class SBox(Box):
    """A shorthand Box that creates missing nested Box values automatically."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("box_class", SBox)
        kwargs.setdefault("default_box", True)
        kwargs.setdefault("default_box_attr", SBox)
        super().__init__(*args, **kwargs)


class DDBox(Box):
    """Default dotted Box: SBox behavior plus dotted item paths."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("box_class", DDBox)
        kwargs.setdefault("default_box", True)
        kwargs.setdefault("default_box_attr", DDBox)
        kwargs.setdefault("box_dots", True)
        super().__init__(*args, **kwargs)


__all__ = ["SBox", "DDBox"]
