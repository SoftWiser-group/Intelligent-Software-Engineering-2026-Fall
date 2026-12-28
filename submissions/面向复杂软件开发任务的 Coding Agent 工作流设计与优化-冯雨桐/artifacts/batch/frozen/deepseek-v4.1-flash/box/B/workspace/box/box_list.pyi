from typing import Any, Iterable, Iterator, List, Optional, Tuple, Type

from .box import Box

class BoxList(list):
    _box_config: dict[str, Any]
    def __new__(cls, *args: Any, **kwargs: Any) -> BoxList: ...
    def __init__(self, iterable: Iterable[Any] = ..., **kwargs: Any) -> None: ...
    def _convert(self, value: Any) -> Any: ...
    def __getitem__(self, item: Any) -> Any: ...
    def __setitem__(self, item: Any, value: Any) -> None: ...
    def __delitem__(self, item: Any) -> None: ...
    def __contains__(self, item: Any) -> bool: ...
    def append(self, item: Any) -> None: ...
    def extend(self, iterable: Iterable[Any]) -> None: ...
    def insert(self, index: int, item: Any) -> None: ...
    def pop(self, index: int = ...) -> Any: ...
    def remove(self, value: Any) -> None: ...
    def clear(self) -> None: ...
    def reverse(self) -> None: ...
    def sort(self, *args: Any, **kwargs: Any) -> None: ...
    def __add__(self, other: Iterable[Any]) -> BoxList: ...
    def __radd__(self, other: Iterable[Any]) -> BoxList: ...
    def __iadd__(self, other: Iterable[Any]) -> BoxList: ...
    def copy(self) -> BoxList: ...
    def to_list(self) -> List[Any]: ...
    def to_dict(self) -> List[Any]: ...
    def _dotted_helper(self) -> List[str]: ...
    def to_json(
        self,
        filename: Any = ...,
        encoding: str = ...,
        errors: str = ...,
        multiline: bool = ...,
        **kwargs: Any,
    ) -> Any: ...
    @classmethod
    def from_json(
        cls,
        obj: Any = ...,
        filename: Any = ...,
        encoding: str = ...,
        errors: str = ...,
        **kwargs: Any,
    ) -> BoxList: ...
    def to_yaml(
        self,
        filename: Any = ...,
        encoding: str = ...,
        errors: str = ...,
        **kwargs: Any,
    ) -> Any: ...
    @classmethod
    def from_yaml(
        cls,
        obj: Any = ...,
        filename: Any = ...,
        encoding: str = ...,
        errors: str = ...,
        **kwargs: Any,
    ) -> BoxList: ...
    def to_toml(
        self,
        filename: Any = ...,
        key_name: str = ...,
        encoding: str = ...,
        errors: str = ...,
        **kwargs: Any,
    ) -> Any: ...
    @classmethod
    def from_toml(
        cls,
        obj: Any = ...,
        filename: Any = ...,
        key_name: str = ...,
        encoding: str = ...,
        errors: str = ...,
        **kwargs: Any,
    ) -> BoxList: ...
    def to_csv(
        self,
        filename: Any = ...,
        encoding: str = ...,
        errors: str = ...,
        **kwargs: Any,
    ) -> Any: ...
    @classmethod
    def from_csv(
        cls,
        obj: Any = ...,
        filename: Any = ...,
        encoding: str = ...,
        errors: str = ...,
        **kwargs: Any,
    ) -> BoxList: ...
    def to_msgpack(
        self,
        filename: Any = ...,
        encoding: str = ...,
        errors: str = ...,
        **kwargs: Any,
    ) -> Any: ...
    @classmethod
    def from_msgpack(
        cls,
        obj: Any = ...,
        filename: Any = ...,
        encoding: str = ...,
        errors: str = ...,
        **kwargs: Any,
    ) -> BoxList: ...
