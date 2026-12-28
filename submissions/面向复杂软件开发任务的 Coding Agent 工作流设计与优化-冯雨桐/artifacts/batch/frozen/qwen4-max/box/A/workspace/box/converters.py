#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Converters between Box/BoxList objects and external data formats.

Supported formats: JSON (stdlib), YAML (ruamel.yaml or PyYAML),
TOML (tomllib/tomli/toml for reading, tomli-w/toml for writing) and
MessagePack (msgpack).  All non-JSON libraries are optional; when they are
missing a friendly :class:`BoxError` is raised only if the format is used.

File output is performed atomically: data is written to a temporary file in
the target directory and then moved into place with ``os.replace`` so readers
never observe a half written file.
"""

import json
import os
import tempfile
from pathlib import Path

from box.exceptions import BoxError

# --- optional YAML support -------------------------------------------------
yaml_available = True
_yaml_impl = None
try:
    from ruamel.yaml import YAML

    _yaml_impl = "ruamel"
except ImportError:
    try:
        import yaml as _pyyaml

        _yaml_impl = "pyyaml"
    except ImportError:
        yaml_available = False

# --- optional TOML support -------------------------------------------------
toml_read_library = None
toml_write_library = None

try:
    import tomllib as toml_read_library  # Python 3.11+
except ImportError:
    try:
        import tomli as toml_read_library
    except ImportError:
        try:
            import toml as toml_read_library
        except ImportError:
            toml_read_library = None

try:
    import tomli_w as toml_write_library
except ImportError:
    try:
        import toml as toml_write_library
    except ImportError:
        toml_write_library = None

toml_available = toml_read_library is not None and toml_write_library is not None

# --- optional MessagePack support ------------------------------------------
try:
    import msgpack

    msgpack_available = True
except ImportError:
    msgpack = None
    msgpack_available = False


BOX_PARAMETERS = (
    "default_box",
    "default_box_attr",
    "default_box_none_transform",
    "default_box_create_on_get",
    "frozen_box",
    "camel_killer_box",
    "conversion_box",
    "modify_tuples_box",
    "box_safe_prefix",
    "box_duplicates",
    "box_intact_types",
    "box_recast",
    "box_dots",
    "box_class",
    "box_namespace",
)


def _exists(filename):
    """Ensure the parent directory exists, return a usable path string."""
    filename = os.fspath(filename)
    parent = Path(filename).expanduser().resolve().parent
    if not parent.exists():
        raise BoxError(f'Directory "{parent}" does not exist, cannot save file')
    return filename


def _atomic_write(filename, data, encoding="utf-8", errors="strict", binary=False):
    """Write *data* to *filename* atomically (temp file + os.replace)."""
    filename = _exists(filename)
    directory = os.path.dirname(os.path.abspath(filename)) or "."
    mode = "wb" if binary else "w"
    fd, tmp_path = tempfile.mkstemp(prefix=".box-", dir=directory)
    try:
        if binary:
            with os.fdopen(fd, mode) as handle:
                handle.write(data)
        else:
            with os.fdopen(fd, mode, encoding=encoding, errors=errors) as handle:
                handle.write(data)
        os.replace(tmp_path, filename)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def _read_file(filename, encoding="utf-8", errors="strict", binary=False):
    filename = os.fspath(filename)
    if binary:
        with open(filename, "rb") as handle:
            return handle.read()
    with open(filename, "r", encoding=encoding, errors=errors) as handle:
        return handle.read()


def _plain_data(box_object):
    """Convert Box/BoxList into plain python structures (duck-type safe)."""
    from box.box import Box
    from box.box_list import BoxList

    if isinstance(box_object, BoxList):
        return box_object.to_list()
    if isinstance(box_object, Box):
        return box_object.to_dict()
    return box_object


# --- JSON -------------------------------------------------------------------


def _to_json(box_object, filename=None, encoding="utf-8", errors="strict", multiline=False, **json_kwargs):
    if multiline:
        lines = [json.dumps(item, **json_kwargs) for item in _plain_data(box_object)]
        json_dump = "\n".join(lines)
    else:
        json_dump = json.dumps(_plain_data(box_object), **json_kwargs)
    if filename:
        _atomic_write(filename, json_dump, encoding=encoding, errors=errors)
        return None
    return json_dump


def _from_json(json_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
    if filename:
        json_string = _read_file(filename, encoding=encoding, errors=errors)
    if json_string is None:
        raise BoxError("No JSON string or filename provided")
    if isinstance(json_string, bytes):
        json_string = json_string.decode(encoding, errors)
    return json.loads(json_string, **kwargs)


# --- YAML -------------------------------------------------------------------


def _to_yaml(box_object, filename=None, default_flow_style=False, encoding="utf-8", errors="strict", **yaml_kwargs):
    data = _plain_data(box_object)
    if _yaml_impl == "ruamel":
        import io

        yaml = YAML(typ="safe", pure=True)
        yaml.default_flow_style = default_flow_style
        for key, value in yaml_kwargs.items():
            setattr(yaml, key, value)
        stream = io.StringIO()
        yaml.dump(data, stream)
        yaml_dump = stream.getvalue()
    elif _yaml_impl == "pyyaml":
        yaml_dump = _pyyaml.safe_dump(data, default_flow_style=default_flow_style, **yaml_kwargs)
    else:
        raise BoxError('No YAML library found, please install "ruamel.yaml" or "PyYAML"')
    if filename:
        _atomic_write(filename, yaml_dump, encoding=encoding, errors=errors)
        return None
    return yaml_dump


def _from_yaml(yaml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
    if filename:
        yaml_string = _read_file(filename, encoding=encoding, errors=errors)
    if yaml_string is None:
        raise BoxError("No YAML string or filename provided")
    if _yaml_impl == "ruamel":
        yaml = YAML(typ="safe", pure=True)
        for key, value in kwargs.items():
            setattr(yaml, key, value)
        return yaml.load(yaml_string)
    if _yaml_impl == "pyyaml":
        return _pyyaml.safe_load(yaml_string, **kwargs)
    raise BoxError('No YAML library found, please install "ruamel.yaml" or "PyYAML"')


# --- TOML -------------------------------------------------------------------


def _to_toml(box_object, filename=None, encoding="utf-8", errors="strict", **kwargs):
    if toml_write_library is None:
        raise BoxError('No TOML write library found, please install "tomli-w" or "toml"')
    data = _plain_data(box_object)
    try:
        toml_dump = toml_write_library.dumps(data, **kwargs)
    except TypeError:
        # tomli_w does not accept arbitrary keyword arguments
        toml_dump = toml_write_library.dumps(data)
    if filename:
        _atomic_write(filename, toml_dump, encoding=encoding, errors=errors)
        return None
    return toml_dump


def _from_toml(toml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
    if toml_read_library is None:
        raise BoxError('No TOML read library found, please install "tomli" or "toml"')
    if filename:
        toml_string = _read_file(filename, encoding=encoding, errors=errors)
    if toml_string is None:
        raise BoxError("No TOML string or filename provided")
    if isinstance(toml_string, bytes):
        toml_string = toml_string.decode(encoding, errors)
    return toml_read_library.loads(toml_string, **kwargs)


# --- MessagePack --------------------------------------------------------------


def _to_msgpack(box_object, filename=None, encoding="utf-8", errors="strict", **msgpack_kwargs):
    if not msgpack_available:
        raise BoxError('No MessagePack library found, please install "msgpack"')
    packed = msgpack.packb(_plain_data(box_object), **msgpack_kwargs)
    if filename:
        _atomic_write(filename, packed, binary=True)
        return None
    return packed


def _from_msgpack(msgpack_bytes=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
    if not msgpack_available:
        raise BoxError('No MessagePack library found, please install "msgpack"')
    if filename:
        msgpack_bytes = _read_file(filename, binary=True)
    if msgpack_bytes is None:
        raise BoxError("No MessagePack bytes or filename provided")
    kwargs.setdefault("raw", False)
    kwargs.setdefault("unicode_errors", errors)
    kwargs.setdefault("strict_map_key", False)
    return msgpack.unpackb(msgpack_bytes, **kwargs)