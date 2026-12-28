"""Convenience Box subclasses."""

from __future__ import annotations

from typing import Any

from .box import Box


class SBox(Box):
    """Safe shorthand Box with nested SBox values and ``None`` defaults."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("box_class", type(self))
        kwargs.setdefault("default_box", True)
        kwargs.setdefault("default_box_attr", None)
        super().__init__(*args, **kwargs)


class DDBox(Box):
    """Default-Dots Box: enables default_box and box_dots by default."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("default_box", True)
        kwargs.setdefault("box_dots", True)
        super().__init__(*args, **kwargs)


__all__ = ["SBox", "DDBox"]
