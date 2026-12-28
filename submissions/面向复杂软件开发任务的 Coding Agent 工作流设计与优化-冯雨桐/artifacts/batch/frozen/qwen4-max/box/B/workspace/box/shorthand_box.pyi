from typing import Any

from box.box import Box

class SBox(Box): ...

class DDBox(Box):
    def __init__(self, *args: Any, default_box: bool = ..., default_box_attr: Any = ..., **kwargs: Any) -> None: ...
