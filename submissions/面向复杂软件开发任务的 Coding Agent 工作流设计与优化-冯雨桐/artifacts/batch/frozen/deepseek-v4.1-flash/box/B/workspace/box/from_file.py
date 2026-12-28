"""Load Box objects from files and strings using their format suffix."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .box import Box
from .box_list import BoxList
from .converters import _from_json, _from_msgpack, _from_toml, _from_yaml
from .exceptions import BoxError

_FILE_TYPES = {
    "json": _from_json,
    "yaml": _from_yaml,
    "yml": _from_yaml,
    "toml": _from_toml,
    "msgpack": _from_msgpack,
    "mpack": _from_msgpack,
}


def _normalise_type(file_type: Any) -> str:
    value = str(file_type).lower().lstrip(".")
    if value not in _FILE_TYPES:
        raise BoxError(f"Unsupported file type: {file_type!r}")
    return value


def _wrap_loaded(data: Any, box_class: type, box_options: dict[str, Any]) -> Any:
    if isinstance(data, dict):
        return box_class(data, **box_options)
    if isinstance(data, list):
        return BoxList(data, **box_options)
    raise BoxError(f"File did not contain a dictionary or list, got {type(data).__name__}")


def box_from_file(
    file: Any,
    file_type: Any = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    box_class: type = Box,
    **kwargs: Any,
) -> Any:
    """Load a Box from *file*, selecting the reader by suffix or override."""
    path = Path(os.fspath(file))
    selected = file_type or path.suffix.lstrip(".")
    if not selected:
        raise BoxError(f"Unable to determine file type for {path}")
    reader = _FILE_TYPES[_normalise_type(selected)]
    data = reader(path, encoding=encoding, errors=errors)
    return _wrap_loaded(data, box_class, kwargs)


def box_from_string(
    content: Any,
    string_type: Any = "json",
    encoding: str = "utf-8",
    errors: str = "strict",
    box_class: type = Box,
    file_type: Any = None,
    **kwargs: Any,
) -> Any:
    """Parse a serialized string into a Box or BoxList.

    JSON is the default because it is the only text format available in the
    standard library and it is the most common representation used with Box.
    ``file_type`` is accepted as a friendly alias for callers which also use
    it with :func:`box_from_file`.
    """
    selected = file_type or string_type or "json"
    reader = _FILE_TYPES[_normalise_type(selected)]
    data = reader(content, encoding=encoding, errors=errors)
    return _wrap_loaded(data, box_class, kwargs)


__all__ = ["box_from_file", "box_from_string"]
