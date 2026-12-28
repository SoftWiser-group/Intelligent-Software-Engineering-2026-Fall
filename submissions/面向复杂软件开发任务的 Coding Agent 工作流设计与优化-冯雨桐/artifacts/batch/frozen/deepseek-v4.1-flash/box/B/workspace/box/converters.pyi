from typing import Any, Callable, Dict, Mapping, Optional, Sequence, Tuple, Type

BOX_PARAMETERS: Tuple[str, ...]

toml_read_library: Any
toml_write_library: Any

def _to_plain(value: Any) -> Any: ...
def _to_json(
    obj: Any,
    filename: Any = ...,
    encoding: str = ...,
    errors: str = ...,
    **kwargs: Any,
) -> Any: ...
def _from_json(
    obj: Any,
    filename: Any = ...,
    encoding: str = ...,
    errors: str = ...,
    **kwargs: Any,
) -> Any: ...
def _to_yaml(
    obj: Any,
    filename: Any = ...,
    encoding: str = ...,
    errors: str = ...,
    **kwargs: Any,
) -> Any: ...
def _from_yaml(
    obj: Any,
    filename: Any = ...,
    encoding: str = ...,
    errors: str = ...,
    **kwargs: Any,
) -> Any: ...
def _to_toml(
    obj: Any,
    filename: Any = ...,
    encoding: str = ...,
    errors: str = ...,
    **kwargs: Any,
) -> Any: ...
def _from_toml(
    obj: Any,
    filename: Any = ...,
    encoding: str = ...,
    errors: str = ...,
    **kwargs: Any,
) -> Any: ...
def _to_msgpack(
    obj: Any,
    filename: Any = ...,
    encoding: str = ...,
    errors: str = ...,
    **kwargs: Any,
) -> Any: ...
def _from_msgpack(
    obj: Any,
    filename: Any = ...,
    encoding: str = ...,
    errors: str = ...,
    **kwargs: Any,
) -> Any: ...
