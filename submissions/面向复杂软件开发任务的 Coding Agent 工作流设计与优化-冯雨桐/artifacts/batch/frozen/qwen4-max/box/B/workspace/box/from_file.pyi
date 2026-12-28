from typing import Any, Union

from box.box import Box
from box.box_list import BoxList

def box_from_file(file: Any, file_type: Optional[str] = ..., encoding: str = ..., errors: str = ..., **kwargs: Any) -> Union[Box, BoxList]: ...
def box_from_string(string: Union[str, bytes], file_type: str = ..., encoding: str = ..., errors: str = ..., **kwargs: Any) -> Union[Box, BoxList]: ...
