"""Converters between Box objects and JSON/YAML/TOML/MessagePack/CSV formats.

All external format libraries are optional; a missing library raises a
helpful :class:`BoxError` only when the corresponding format is used.
"""

import csv
import importlib
import io
import json
import os
import tempfile

from box.box_list import BOX_PARAMETERS
from box.exceptions import BoxError

__all__ = [
    "BOX_PARAMETERS",
    "yaml_library",
    "toml_read_library",
    "toml_write_library",
    "msgpack_available",
    "_to_json",
    "_from_json",
    "_to_yaml",
    "_from_yaml",
    "_to_toml",
    "_from_toml",
    "_to_msgpack",
    "_from_msgpack",
    "_to_csv",
    "_from_csv",
]

# --- Optional dependency detection -------------------------------------------

yaml_library = None
try:
    from ruamel.yaml import YAML

    yaml_library = "ruamel.yaml"
except ImportError:
    try:
        import yaml as _pyyaml

        yaml_library = "pyyaml"
    except ImportError:
        _pyyaml = None

toml_read_library = None
for _candidate in ("tomllib", "tomli", "toml"):
    try:
        _toml_read = importlib.import_module(_candidate)
        toml_read_library = _candidate
        break
    except ImportError:
        continue
else:
    _toml_read = None

toml_write_library = None
for _candidate in ("tomli_w", "toml"):
    try:
        _toml_write = importlib.import_module(_candidate)
        toml_write_library = _candidate
        break
    except ImportError:
        continue
else:
    _toml_write = None

try:
    import msgpack

    msgpack_available = True
except ImportError:
    msgpack = None
    msgpack_available = False


# --- Helpers ------------------------------------------------------------------


def _to_plain(data):
    """Convert Box/BoxList (or any mixed structure) to plain python objects."""
    if hasattr(data, "to_dict"):
        return data.to_dict()
    if hasattr(data, "to_list"):
        return data.to_list()
    if isinstance(data, dict):
        return {key: _to_plain(value) for key, value in data.items()}
    if isinstance(data, list):
        return [_to_plain(value) for value in data]
    if isinstance(data, tuple):
        return tuple(_to_plain(value) for value in data)
    return data


def _atomic_write(filename, content, encoding="utf-8", errors="strict", binary=False):
    """Write to a temporary file in the target directory then atomically rename."""
    filename = os.fspath(filename)
    directory = os.path.dirname(os.path.abspath(filename))
    mode = "wb" if binary else "w"
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".box-tmp-")
    try:
        if binary:
            with os.fdopen(fd, mode) as handle:
                handle.write(content)
        else:
            with os.fdopen(fd, mode, encoding=encoding, errors=errors, newline="") as handle:
                handle.write(content)
        os.replace(tmp_path, filename)
    except BaseException:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def _read_text(filename, encoding="utf-8", errors="strict"):
    with open(filename, encoding=encoding, errors=errors) as handle:
        return handle.read()


def _read_bytes(filename):
    with open(filename, "rb") as handle:
        return handle.read()


def _require(library, package_hint):
    if library is None:
        raise BoxError(f"No {package_hint} library available. Install it with `pip install {package_hint}`.")


# --- JSON ---------------------------------------------------------------------


def _to_json(data, filename=None, encoding="utf-8", errors="strict", multiline=False, **json_kwargs):
    plain = _to_plain(data)
    if multiline and isinstance(plain, list):
        output = "\n".join(json.dumps(item, **json_kwargs) for item in plain)
    else:
        output = json.dumps(plain, **json_kwargs)
    if filename:
        _atomic_write(filename, output, encoding=encoding, errors=errors)
        return None
    return output


def _from_json(json_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
    if filename:
        json_string = _read_text(filename, encoding=encoding, errors=errors)
    if json_string is None:
        raise BoxError("No JSON string or filename provided")
    if isinstance(json_string, bytes):
        json_string = json_string.decode(encoding, errors)
    return json.loads(json_string, **kwargs)


# --- YAML ---------------------------------------------------------------------


def _to_yaml(data, filename=None, default_flow_style=False, encoding="utf-8", errors="strict", **yaml_kwargs):
    _require(yaml_library, "ruamel.yaml or PyYAML")
    plain = _to_plain(data)
    if yaml_library == "ruamel.yaml":
        yaml = YAML(typ="safe", pure=True)
        yaml.default_flow_style = default_flow_style
        for key, value in yaml_kwargs.items():
            setattr(yaml, key, value)
        stream = io.StringIO()
        yaml.dump(plain, stream)
        output = stream.getvalue()
    else:
        output = _pyyaml.safe_dump(plain, default_flow_style=default_flow_style, **yaml_kwargs)
    if filename:
        _atomic_write(filename, output, encoding=encoding, errors=errors)
        return None
    return output


def _from_yaml(yaml_string=None, filename=None, encoding="utf-8", errors="strict", **yaml_kwargs):
    _require(yaml_library, "ruamel.yaml or PyYAML")
    if filename:
        yaml_string = _read_text(filename, encoding=encoding, errors=errors)
    if yaml_string is None:
        raise BoxError("No YAML string or filename provided")
    if yaml_library == "ruamel.yaml":
        yaml = YAML(typ="safe", pure=True)
        for key, value in yaml_kwargs.items():
            setattr(yaml, key, value)
        return yaml.load(yaml_string)
    return _pyyaml.safe_load(yaml_string, **yaml_kwargs)


# --- TOML ---------------------------------------------------------------------


def _to_toml(data, filename=None, key_name="toml", encoding="utf-8", errors="strict", **toml_kwargs):
    _require(toml_write_library, "tomli-w (or toml)")
    plain = _to_plain(data)
    if not isinstance(plain, dict):
        plain = {key_name: plain}
    if toml_write_library == "tomli_w":
        output = _toml_write.dumps(plain, **toml_kwargs)
    else:
        output = _toml_write.dumps(plain, **toml_kwargs)
    if filename:
        _atomic_write(filename, output, encoding=encoding, errors=errors)
        return None
    return output


def _from_toml(toml_string=None, filename=None, key_name=None, encoding="utf-8", errors="strict"):
    _require(toml_read_library, "tomli (or toml)")
    if filename:
        toml_string = _read_text(filename, encoding=encoding, errors=errors)
    if toml_string is None:
        raise BoxError("No TOML string or filename provided")
    if toml_read_library in ("tomllib", "tomli"):
        data = _toml_read.loads(toml_string)
    else:
        data = _toml_read.loads(toml_string)
    if key_name is not None:
        if not isinstance(data, dict) or key_name not in data:
            raise BoxError(f"Key {key_name!r} not found in TOML data")
        return data[key_name]
    return data


# --- MessagePack ----------------------------------------------------------------


def _to_msgpack(data, filename=None, **msgpack_kwargs):
    _require(msgpack, "msgpack")
    packed = msgpack.packb(_to_plain(data), use_bin_type=True, **msgpack_kwargs)
    if filename:
        _atomic_write(filename, packed, binary=True)
        return None
    return packed


def _from_msgpack(msgpack_bytes=None, filename=None, **msgpack_kwargs):
    _require(msgpack, "msgpack")
    if filename:
        msgpack_bytes = _read_bytes(filename)
    if msgpack_bytes is None:
        raise BoxError("No msgpack bytes or filename provided")
    return msgpack.unpackb(msgpack_bytes, raw=False, **msgpack_kwargs)


# --- CSV ------------------------------------------------------------------------


def _to_csv(box_list, filename=None, encoding="utf-8", errors="strict", **csv_kwargs):
    items = _to_plain(box_list)
    if not isinstance(items, list):
        raise BoxError("to_csv only supports list-like data")
    if items and not all(isinstance(item, dict) for item in items):
        raise BoxError("to_csv requires each list item to be a dict")
    fieldnames = csv_kwargs.pop("fieldnames", None)
    if fieldnames is None:
        fieldnames = []
        for item in items:
            for key in item:
                if key not in fieldnames:
                    fieldnames.append(key)
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=fieldnames, **csv_kwargs)
    writer.writeheader()
    for item in items:
        writer.writerow(item)
    output = stream.getvalue()
    if filename:
        _atomic_write(filename, output, encoding=encoding, errors=errors)
        return None
    return output


def _from_csv(filename=None, csv_string=None, encoding="utf-8", errors="strict", **csv_kwargs):
    if filename:
        csv_string = _read_text(filename, encoding=encoding, errors=errors)
    if csv_string is None:
        raise BoxError("No CSV string or filename provided")
    reader = csv.DictReader(io.StringIO(csv_string), **csv_kwargs)
    return [dict(row) for row in reader]
