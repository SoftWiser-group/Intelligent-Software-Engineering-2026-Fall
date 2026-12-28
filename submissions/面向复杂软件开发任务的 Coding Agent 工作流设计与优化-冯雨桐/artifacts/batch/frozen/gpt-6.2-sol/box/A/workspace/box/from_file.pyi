from typing import Any

from .box import Box
from .box_list import BoxList

def box_from_file(file: Any, file_type: str | None = ..., **kwargs: Any) -> Box | BoxList: ...
def box_from_string(string: str | bytes | bytearray | memoryview, file_type: str | None = ..., **kwargs: Any) -> Box | BoxList: ...
