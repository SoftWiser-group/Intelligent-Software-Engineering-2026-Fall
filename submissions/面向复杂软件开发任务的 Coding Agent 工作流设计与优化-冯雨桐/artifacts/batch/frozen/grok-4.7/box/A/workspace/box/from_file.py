"""Load Box objects from files and strings."""

import os
from pathlib import Path

from box.box import Box
from box.converters import (
    _from_json,
    _from_msgpack,
    _from_toml,
    _from_yaml,
)
from box.exceptions import BoxError

_EXT_MAP = {
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".msgpack": "msgpack",
    ".mpack": "msgpack",
}


def _detect_type(file_path, file_type=None):
    if file_type:
        file_type = file_type.lower().lstrip(".")
        if file_type in {"yml", "yaml"}:
            return "yaml"
        if file_type in {"msgpack", "mpack", "messagepack"}:
            return "msgpack"
        return file_type
    suffix = Path(file_path).suffix.lower()
    if suffix in _EXT_MAP:
        return _EXT_MAP[suffix]
    raise BoxError(f"Cannot detect file type from {file_path!r}; pass file_type explicitly")


def _load_data(file_path, file_type, encoding, errors):
    if file_type == "json":
        return _from_json(filename=file_path, encoding=encoding, errors=errors)
    if file_type == "yaml":
        return _from_yaml(filename=file_path, encoding=encoding, errors=errors)
    if file_type == "toml":
        return _from_toml(filename=file_path, encoding=encoding, errors=errors)
    if file_type == "msgpack":
        return _from_msgpack(filename=file_path)
    raise BoxError(f"Unsupported file type: {file_type}")


def _load_string(content, file_type, encoding="utf-8"):
    if file_type == "json":
        return _from_json(json_string=content)
    if file_type == "yaml":
        return _from_yaml(yaml_string=content)
    if file_type == "toml":
        return _from_toml(toml_string=content)
    if file_type == "msgpack":
        if isinstance(content, str):
            content = content.encode(encoding)
        return _from_msgpack(msgpack_bytes=content)
    raise BoxError(f"Unsupported file type: {file_type}")


def box_from_file(file_path, file_type=None, encoding="utf-8", errors="strict", box_class=None, **kwargs):
    """Load a file and return it as a Box (or ``box_class``) object."""
    file_type = _detect_type(file_path, file_type)
    data = _load_data(file_path, file_type, encoding, errors)
    cls = box_class or Box
    if isinstance(data, list):
        from box.box_list import BoxList

        list_cls = BoxList if cls is Box else cls
        return list_cls(data, **kwargs)
    if not isinstance(data, dict):
        raise BoxError(f"File {file_path!r} did not contain a mapping or list")
    return cls(data, **kwargs)


def box_from_string(content, file_type="json", encoding="utf-8", box_class=None, **kwargs):
    """Parse a string (or bytes) and return it as a Box object."""
    file_type = _detect_type("dummy." + file_type, file_type)
    data = _load_string(content, file_type, encoding=encoding)
    cls = box_class or Box
    if isinstance(data, list):
        from box.box_list import BoxList

        list_cls = BoxList if cls is Box else cls
        return list_cls(data, **kwargs)
    if not isinstance(data, dict):
        raise BoxError("Parsed content did not contain a mapping or list")
    return cls(data, **kwargs)
