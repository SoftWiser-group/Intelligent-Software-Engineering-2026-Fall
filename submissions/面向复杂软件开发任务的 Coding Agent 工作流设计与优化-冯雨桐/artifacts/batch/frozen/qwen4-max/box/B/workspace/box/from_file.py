"""Load Box/BoxList objects from files or strings of various formats."""

import os

from box.exceptions import BoxError

__all__ = ["box_from_file", "box_from_string"]

_EXTENSIONS = {
    "json": "json",
    "yaml": "yaml",
    "yml": "yaml",
    "toml": "toml",
    "tml": "toml",
    "msgpack": "msgpack",
    "msg": "msgpack",
    "pack": "msgpack",
    "csv": "csv",
}


def _wrap(data, **kwargs):
    from box.box import Box
    from box.box_list import BoxList

    if isinstance(data, list):
        return BoxList(data, **kwargs)
    if isinstance(data, dict):
        return Box(data, **kwargs)
    raise BoxError(f"Cannot create a Box from {type(data).__name__} data")


def _load(file_type, filename=None, string=None, encoding="utf-8", errors="strict", **kwargs):
    from box.box_list import BoxList
    from box.converters import _from_csv, _from_json, _from_msgpack, _from_toml, _from_yaml

    if file_type == "json":
        return _wrap(_from_json(string, filename=filename, encoding=encoding, errors=errors), **kwargs)
    if file_type == "yaml":
        return _wrap(_from_yaml(string, filename=filename, encoding=encoding, errors=errors), **kwargs)
    if file_type == "toml":
        return _wrap(_from_toml(string, filename=filename, encoding=encoding, errors=errors), **kwargs)
    if file_type == "msgpack":
        if filename:
            return _wrap(_from_msgpack(filename=filename), **kwargs)
        return _wrap(_from_msgpack(string), **kwargs)
    if file_type == "csv":
        return BoxList.from_csv(filename=filename, csv_string=string, encoding=encoding, errors=errors)
    raise BoxError(f"Unsupported file type: {file_type!r} (supported: json, yaml, toml, msgpack, csv)")


def box_from_file(file, file_type=None, encoding="utf-8", errors="strict", **kwargs):
    """Load a file as a Box (or BoxList for lists/CSV).

    :param file: path to the file (str or PathLike)
    :param file_type: override the extension-based type detection
    """
    path = os.fspath(file)
    if file_type is None:
        extension = os.path.splitext(path)[1].lstrip(".").lower()
        file_type = _EXTENSIONS.get(extension)
        if file_type is None:
            raise BoxError(f"Cannot determine file type from extension {extension!r}; pass file_type=")
    file_type = _EXTENSIONS.get(str(file_type).lower(), str(file_type).lower())
    return _load(file_type, filename=path, encoding=encoding, errors=errors, **kwargs)


def box_from_string(string, file_type="json", encoding="utf-8", errors="strict", **kwargs):
    """Parse a string of the given format as a Box (or BoxList for lists)."""
    file_type = _EXTENSIONS.get(str(file_type).lower(), str(file_type).lower())
    return _load(file_type, string=string, encoding=encoding, errors=errors, **kwargs)
