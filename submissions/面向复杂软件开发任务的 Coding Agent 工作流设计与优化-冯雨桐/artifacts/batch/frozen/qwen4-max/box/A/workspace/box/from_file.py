#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Load Box (or BoxList) objects directly from files or strings, with automatic
format detection based on the file extension.
"""

import os

from box import converters
from box.box import Box
from box.box_list import BoxList
from box.exceptions import BoxError

_FILE_TYPES = ("json", "yaml", "yml", "toml", "tml", "msgpack", "pack", "msg")
_ALIASES = {"yml": "yaml", "tml": "toml", "pack": "msgpack", "msg": "msgpack"}


def _wrap(data, kwargs):
    if isinstance(data, dict):
        return Box(data, **kwargs)
    if isinstance(data, list):
        return BoxList(data, **kwargs)
    raise BoxError(f"Cannot create a Box from {type(data)} data")


def box_from_string(box_string, string_type="json", **kwargs):
    """
    Parse a string into a Box or BoxList.

    :param box_string: the content to parse (bytes allowed for msgpack)
    :param string_type: one of 'json', 'yaml', 'toml', 'msgpack'
    :param kwargs: extra Box/BoxList configuration options
    """
    string_type = _ALIASES.get(str(string_type).lower(), str(string_type).lower())
    if string_type == "json":
        return _wrap(converters._from_json(box_string), kwargs)
    if string_type == "yaml":
        return _wrap(converters._from_yaml(box_string), kwargs)
    if string_type == "toml":
        return _wrap(converters._from_toml(box_string), kwargs)
    if string_type == "msgpack":
        return _wrap(converters._from_msgpack(box_string), kwargs)
    raise BoxError(f'Unsupported string type "{string_type}", must be one of json, yaml, toml, msgpack')


def box_from_file(file, file_type=None, encoding="utf-8", errors="strict", **kwargs):
    """
    Load a file (path or file-like object) as a Box or BoxList.

    :param file: path-like or an open file object (with a ``.name``)
    :param file_type: 'json', 'yaml', 'toml' or 'msgpack'; detected from the
        file extension when not provided
    :param encoding: text encoding used while reading
    :param errors: encoding error handling strategy
    :param kwargs: extra Box/BoxList configuration options
    """
    filename = file if isinstance(file, (str, bytes, os.PathLike)) else getattr(file, "name", None)
    if file_type is None:
        if filename is None:
            raise BoxError("Could not determine file type, please provide file_type")
        extension = os.path.splitext(os.fspath(filename))[1].lstrip(".").lower()
        file_type = _ALIASES.get(extension, extension)
    else:
        file_type = _ALIASES.get(str(file_type).lower(), str(file_type).lower())
    if file_type not in ("json", "yaml", "toml", "msgpack"):
        raise BoxError(f'Unsupported file type "{file_type}", must be one of json, yaml, toml, msgpack')

    if hasattr(file, "read"):
        content = file.read()
    else:
        content = converters._read_file(file, encoding=encoding, errors=errors, binary=file_type == "msgpack")

    if file_type == "json":
        return _wrap(converters._from_json(content, encoding=encoding, errors=errors), kwargs)
    if file_type == "yaml":
        return _wrap(converters._from_yaml(content, encoding=encoding, errors=errors), kwargs)
    if file_type == "toml":
        return _wrap(converters._from_toml(content, encoding=encoding, errors=errors), kwargs)
    if isinstance(content, str):
        content = content.encode(encoding, errors)
    return _wrap(converters._from_msgpack(content, encoding=encoding, errors=errors), kwargs)