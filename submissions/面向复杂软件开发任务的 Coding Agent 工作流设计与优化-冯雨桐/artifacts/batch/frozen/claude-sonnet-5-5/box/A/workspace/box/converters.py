#!/usr/bin/env python
# -*- coding: UTF-8 -*-
"""Conversion helpers between Box objects and external formats."""
import csv
import json
import os
import tempfile
import warnings
from io import StringIO
from pathlib import Path
from typing import Union

from box.exceptions import BoxError

yaml_available = True
toml_read_library = None
toml_write_library = None
toml_decode_error = None
msgpack_available = True

try:
    from ruamel.yaml import YAML
except ImportError:
    YAML = None
    try:
        import yaml  # noqa: F401
    except ImportError:
        yaml_available = False

try:
    import tomllib as _toml_reader  # Python 3.11+

    toml_read_library = "tomllib"
    toml_decode_error = _toml_reader.TOMLDecodeError
except ImportError:
    try:
        import tomli as _toml_reader

        toml_read_library = "tomli"
        toml_decode_error = _toml_reader.TOMLDecodeError
    except ImportError:
        try:
            import toml as _toml_reader

            toml_read_library = "toml"
            toml_decode_error = _toml_reader.TomlDecodeError
        except ImportError:
            _toml_reader = None

try:
    import tomli_w as _toml_writer

    toml_write_library = "tomli_w"
except ImportError:
    try:
        import toml as _toml_writer

        toml_write_library = "toml"
    except ImportError:
        _toml_writer = None

try:
    import msgpack
except ImportError:
    msgpack = None
    msgpack_available = False

BOX_PARAMETERS = (
    "default_box",
    "default_box_attr",
    "conversion_box",
    "frozen_box",
    "camel_killer_box",
    "box_safe_prefix",
    "box_duplicates",
    "default_box_none_transform",
    "default_box_create_on_get",
    "modify_tuples_box",
    "box_intact_types",
    "box_recast",
    "box_dots",
    "box_class",
    "box_namespace",
)


def _exists(filename: Union[str, os.PathLike], create: bool = False) -> Path:
    path = Path(filename)
    if create:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as err:
            raise BoxError(f"Could not create directory {path.parent}") from err
        return path
    if not path.exists():
        raise BoxError(f'File "{filename}" does not exist')
    if not path.is_file():
        raise BoxError(f"{filename} is not a file")
    return path


def _write_atomic(path: Path, data, encoding="utf-8", errors="strict"):
    """Write data to a temp file in the same directory, then rename over target."""
    binary = isinstance(data, (bytes, bytearray))
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    try:
        if binary:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
        else:
            with os.fdopen(fd, "w", encoding=encoding, errors=errors, newline="") as handle:
                handle.write(data)
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _write_out(filename, data, encoding="utf-8", errors="strict"):
    path = _exists(filename, create=True)
    _write_atomic(path, data, encoding=encoding, errors=errors)


def _read_text(filename, encoding="utf-8", errors="strict") -> str:
    path = _exists(filename)
    with open(path, "r", encoding=encoding, errors=errors) as handle:
        return handle.read()


def _read_bytes(filename) -> bytes:
    path = _exists(filename)
    with open(path, "rb") as handle:
        return handle.read()


# JSON ---------------------------------------------------------------------


def _to_json(
    obj,
    filename: Union[str, os.PathLike, None] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **json_kwargs,
):
    data = json.dumps(obj, **json_kwargs)
    if filename:
        _write_out(filename, data, encoding=encoding, errors=errors)
    else:
        return data


def _from_json(
    json_string: Union[str, None] = None,
    filename: Union[str, os.PathLike, None] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    multiline: bool = False,
    **kwargs,
):
    if filename:
        json_string = _read_text(filename, encoding, errors)
    if json_string is None:
        raise BoxError("from_json requires a string or a filename")
    if multiline:
        return [json.loads(line, **kwargs) for line in json_string.split("\n") if line.strip()]
    return json.loads(json_string, **kwargs)


# YAML ---------------------------------------------------------------------


def _to_yaml(
    obj,
    filename: Union[str, os.PathLike, None] = None,
    default_flow_style: bool = False,
    encoding: str = "utf-8",
    errors: str = "strict",
    **yaml_kwargs,
):
    if not yaml_available:
        raise BoxError("yaml is unavailable, please install ruamel.yaml or PyYAML")
    if YAML is not None:
        yaml_dumper = YAML(typ="safe", pure=True)
        yaml_dumper.default_flow_style = default_flow_style
        if yaml_kwargs.get("width"):
            yaml_dumper.width = yaml_kwargs.pop("width")
        buffer = StringIO()
        yaml_dumper.dump(obj, buffer)
        text = buffer.getvalue()
    else:
        import yaml as pyyaml

        text = pyyaml.dump(
            obj,
            default_flow_style=default_flow_style,
            Dumper=pyyaml.SafeDumper,
            sort_keys=yaml_kwargs.pop("sort_keys", False),
            allow_unicode=yaml_kwargs.pop("allow_unicode", True),
            **yaml_kwargs,
        )
    if filename:
        _write_out(filename, text, encoding=encoding, errors=errors)
    else:
        return text


def _from_yaml(
    yaml_string: Union[str, None] = None,
    filename: Union[str, os.PathLike, None] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs,
):
    if not yaml_available:
        raise BoxError("yaml is unavailable, please install ruamel.yaml or PyYAML")
    if filename:
        yaml_string = _read_text(filename, encoding, errors)
    if yaml_string is None:
        raise BoxError("from_yaml requires a string or a filename")
    if YAML is not None:
        loader = YAML(typ="safe", pure=True)
        data = loader.load(yaml_string)
    else:
        import yaml as pyyaml

        data = pyyaml.load(yaml_string, Loader=pyyaml.SafeLoader)
    return data


# TOML ---------------------------------------------------------------------


def _to_toml(
    obj,
    filename: Union[str, os.PathLike, None] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
):
    if _toml_writer is None:
        raise BoxError("toml writing is unavailable, please install tomli-w or toml")
    text = _toml_writer.dumps(obj)
    if filename:
        _write_out(filename, text, encoding=encoding, errors=errors)
    else:
        return text


def _from_toml(
    toml_string: Union[str, None] = None,
    filename: Union[str, os.PathLike, None] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
):
    if _toml_reader is None:
        raise BoxError("toml reading is unavailable, please install tomli or toml")
    if filename:
        toml_string = _read_text(filename, encoding, errors)
    if toml_string is None:
        raise BoxError("from_toml requires a string or a filename")
    return _toml_reader.loads(toml_string)


# MessagePack --------------------------------------------------------------


def _to_msgpack(obj, filename: Union[str, os.PathLike, None] = None, **kwargs):
    if not msgpack_available:
        raise BoxError("msgpack is unavailable, please install msgpack")
    packed = msgpack.packb(obj, **kwargs)
    if filename:
        _write_out(filename, packed)
    else:
        return packed


def _from_msgpack(
    msgpack_bytes: Union[bytes, None] = None,
    filename: Union[str, os.PathLike, None] = None,
    **kwargs,
):
    if not msgpack_available:
        raise BoxError("msgpack is unavailable, please install msgpack")
    if filename:
        msgpack_bytes = _read_bytes(filename)
    if msgpack_bytes is None:
        raise BoxError("from_msgpack requires bytes or a filename")
    return msgpack.unpackb(msgpack_bytes, **kwargs)


# CSV (BoxList only) -------------------------------------------------------


def _to_csv(box_list, filename: Union[str, os.PathLike, None] = None, encoding: str = "utf-8", errors: str = "strict", **kwargs):
    csv_column_names = []
    for item in box_list:
        if not isinstance(item, dict):
            raise BoxError("CSV export requires a list of dictionaries")
        for key in item.keys():
            if key not in csv_column_names:
                csv_column_names.append(key)
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=csv_column_names, lineterminator="\n", **kwargs)
    writer.writeheader()
    for row in box_list:
        writer.writerow(row)
    text = buffer.getvalue()
    if filename:
        _write_out(filename, text, encoding=encoding, errors=errors)
    else:
        return text


def _from_csv(
    csv_string: Union[str, None] = None,
    filename: Union[str, os.PathLike, None] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs,
):
    if filename:
        path = _exists(filename)
        with open(path, "r", encoding=encoding, errors=errors, newline="") as handle:
            return [dict(row) for row in csv.DictReader(handle, **kwargs)]
    if csv_string is None:
        raise BoxError("from_csv requires a string or a filename")
    return [dict(row) for row in csv.DictReader(StringIO(csv_string), **kwargs)]
