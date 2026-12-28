from os import PathLike
from typing import Any, Optional, Union
from .box import Box
from .box_list import BoxList

def box_from_file(file: Union[str, PathLike], file_type: Optional[str] = ..., **kwargs: Any) -> Union[Box, BoxList]: ...
def box_from_string(string: Union[str, bytes], string_type: str = ..., **kwargs: Any) -> Union[Box, BoxList]: ...
