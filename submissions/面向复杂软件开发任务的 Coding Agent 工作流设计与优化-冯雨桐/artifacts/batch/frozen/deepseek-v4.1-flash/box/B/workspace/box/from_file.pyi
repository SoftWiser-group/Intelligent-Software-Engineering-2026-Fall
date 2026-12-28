from typing import Any, Type

from .box import Box

def box_from_file(
    file: Any,
    file_type: Any = ...,
    encoding: str = ...,
    errors: str = ...,
    box_class: Type[Box] = ...,
    **kwargs: Any,
) -> Any: ...
def box_from_string(
    content: Any,
    string_type: Any = ...,
    encoding: str = ...,
    errors: str = ...,
    box_class: Type[Box] = ...,
    file_type: Any = ...,
    **kwargs: Any,
) -> Any: ...
