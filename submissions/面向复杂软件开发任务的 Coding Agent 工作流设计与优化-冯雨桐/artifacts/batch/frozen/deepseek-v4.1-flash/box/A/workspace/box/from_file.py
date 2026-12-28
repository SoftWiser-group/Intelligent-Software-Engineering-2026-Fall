"""High-level loading helpers for Box data files."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional, Union

from box.box import Box
from box.converters import _from_json, _from_msgpack, _from_toml, _from_yaml
from box.exceptions import BoxError


def _infer_file_type(file: Any) -> str:
    name = getattr(file, "name", file)
    try:
        suffix = Path(name).suffix
    except (TypeError, ValueError) as err:
        raise BoxError("Unable to determine file type; provide file_type explicitly") from err
    if not suffix:
        raise BoxError("Unable to determine file type; provide file_type explicitly")
    return suffix.lstrip(".").lower()


def _normalise_file_type(file_type: str) -> str:
    value = str(file_type).lower().lstrip(".")
    aliases = {
        "yml": "yaml",
        "mpack": "msgpack",
        "msg": "msgpack",
        "mp": "msgpack",
    }
    return aliases.get(value, value)


def box_from_file(
    file: Union[str, Path, Any],
    file_type: Optional[str] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Box:
    """Load *file* and return it as a :class:`Box`.

    The format is inferred from the filename suffix unless ``file_type`` is
    supplied.  Extra keyword arguments are forwarded to :class:`Box` (for
    example ``default_box=True``).
    """

    resolved_type = _normalise_file_type(file_type) if file_type else _infer_file_type(file)
    if resolved_type == "json":
        data = _from_json(filename=file, encoding=encoding, errors=errors)
    elif resolved_type == "yaml":
        data = _from_yaml(filename=file, encoding=encoding, errors=errors)
    elif resolved_type == "toml":
        data = _from_toml(filename=file, encoding=encoding, errors=errors)
    elif resolved_type == "msgpack":
        data = _from_msgpack(filename=file, encoding=encoding, errors=errors)
    else:
        raise BoxError(f"Unsupported file type: {resolved_type!r}")
    return Box(data, **kwargs)


def box_from_string(
    content: Union[str, bytes],
    string_type: str = "json",
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Box:
    """Parse a serialized string and return it as a :class:`Box`."""

    resolved_type = _normalise_file_type(string_type)
    if resolved_type == "json":
        data = _from_json(content, encoding=encoding, errors=errors)
    elif resolved_type == "yaml":
        data = _from_yaml(content, encoding=encoding, errors=errors)
    elif resolved_type == "toml":
        data = _from_toml(content, encoding=encoding, errors=errors)
    elif resolved_type == "msgpack":
        data = _from_msgpack(content, encoding=encoding, errors=errors)
    else:
        raise BoxError(f"Unsupported string type: {resolved_type!r}")
    return Box(data, **kwargs)


__all__ = ["box_from_file", "box_from_string"]
