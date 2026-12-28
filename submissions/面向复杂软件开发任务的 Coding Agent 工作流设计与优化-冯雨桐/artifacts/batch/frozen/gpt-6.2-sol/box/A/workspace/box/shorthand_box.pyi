from typing import Any

from .box import Box

class SBox(Box):
    def __init__(self, *args: Any, **kwargs: Any) -> None: ...
    d = Box.to_dict
    j = Box.to_json
    y = Box.to_yaml
    t = Box.to_toml
    m = Box.to_msgpack

class DDBox(Box):
    def __init__(self, *args: Any, **kwargs: Any) -> None: ...
    def keys_for(self, value: Any) -> list[Any]: ...
    def key_for(self, value: Any) -> Any: ...
