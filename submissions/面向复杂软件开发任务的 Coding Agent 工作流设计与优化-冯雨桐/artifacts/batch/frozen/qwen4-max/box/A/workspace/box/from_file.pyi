from typing import Any, Optional, Union

from box.box import Box
from box.box_list import BoxList

def box_from_file(file: Any, file_type: Optional[str] = ..., encoding: str = ..., errors: str = ..., **kwargs: Any) -> Union[Box, BoxList]: ...
def box_from_string(box_string: Union[str, bytes], string_type: str = ..., **kwargs: Any) -> Union[Box, BoxList]: ...