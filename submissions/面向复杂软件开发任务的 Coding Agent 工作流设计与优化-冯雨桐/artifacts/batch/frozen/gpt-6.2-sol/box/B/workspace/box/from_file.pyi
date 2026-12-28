from typing import Any, Optional, Union

from ._serialization import _Binary, _Path, _Text
from .box import Box
from .box_list import BoxList

def box_from_file(filename: _Path, file_type: Optional[str] = ..., **kwargs: Any) -> Union[Box, BoxList]: ...
def box_from_string(string: Union[_Text, _Binary], file_type: str = ...,
                    **kwargs: Any) -> Union[Box, BoxList]: ...
