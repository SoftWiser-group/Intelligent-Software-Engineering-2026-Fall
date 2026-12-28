from os import PathLike
from typing import Any, Optional, TypeVar, Union

_Path = Union[str, PathLike[str]]
_Text = Union[str, bytes, bytearray]
_Binary = Union[bytes, bytearray, memoryview]
_C = TypeVar("_C", bound="_Serialization")

class _Serialization:
    def to_json(self, filename: Optional[_Path] = ..., encoding: str = ..., errors: str = ...,
                **json_kwargs: Any) -> Optional[str]: ...
    @classmethod
    def from_json(cls: type[_C], json_string: Optional[_Text] = ..., filename: Optional[_Path] = ...,
                  encoding: str = ..., errors: str = ..., **json_kwargs: Any) -> _C: ...
    def to_yaml(self, filename: Optional[_Path] = ..., encoding: str = ..., errors: str = ...,
                **yaml_kwargs: Any) -> Optional[str]: ...
    @classmethod
    def from_yaml(cls: type[_C], yaml_string: Optional[_Text] = ..., filename: Optional[_Path] = ...,
                  encoding: str = ..., errors: str = ..., **yaml_kwargs: Any) -> _C: ...
    def to_toml(self, filename: Optional[_Path] = ..., encoding: str = ..., errors: str = ...,
                *, key_name: str = ..., **toml_kwargs: Any) -> Optional[str]: ...
    @classmethod
    def from_toml(cls: type[_C], toml_string: Optional[_Text] = ..., filename: Optional[_Path] = ...,
                  encoding: str = ..., errors: str = ..., *, key_name: str = ...,
                  **toml_kwargs: Any) -> _C: ...
    def to_msgpack(self, filename: Optional[_Path] = ..., **msgpack_kwargs: Any) -> Optional[bytes]: ...
    @classmethod
    def from_msgpack(cls: type[_C], msgpack_bytes: Optional[_Binary] = ...,
                     filename: Optional[_Path] = ..., **msgpack_kwargs: Any) -> _C: ...
