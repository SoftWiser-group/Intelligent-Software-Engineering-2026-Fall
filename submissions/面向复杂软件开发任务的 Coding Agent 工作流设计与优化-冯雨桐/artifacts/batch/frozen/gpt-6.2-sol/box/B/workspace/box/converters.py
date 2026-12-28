"""Serialization backends and local file I/O shared by the containers."""

import csv
import importlib
import importlib.util
import io
import json
import os
import stat
import tempfile
from collections.abc import Mapping
from pathlib import Path

from .exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError

BOX_PARAMETERS = (
    "default_box", "default_box_attr", "default_box_none_transform", "default_box_create_on_get",
    "frozen_box", "camel_killer_box", "conversion_box", "modify_tuples_box", "box_safe_prefix",
    "box_duplicates", "box_intact_types", "box_recast", "box_dots", "box_class", "box_namespace",
)


def _split_options(options):
    box_options = {key: options.pop(key) for key in BOX_PARAMETERS if key in options}
    return box_options, options


def _installed(*names):
    return next((name for name in names if importlib.util.find_spec(name) is not None), None)


toml_read_library = _installed("tomllib", "tomli", "toml")
toml_write_library = _installed("tomli_w", "toml")


def _load_backend(names, requirement):
    last_error = None
    for name in names:
        if name is None:
            continue
        try:
            return importlib.import_module(name)
        except ImportError as error:
            last_error = error
    raise BoxError(requirement) from last_error


def _read(data, filename, encoding, errors, *, binary=False):
    if (data is None) == (filename is None):
        raise BoxValueError("Provide exactly one of serialized data or filename")
    if filename is not None:
        path = Path(filename)
        if binary:
            return path.read_bytes()
        with path.open(encoding=encoding, errors=errors, newline="") as stream:
            return stream.read()
    if not binary and isinstance(data, (bytes, bytearray)):
        return data.decode(encoding, errors)
    return data


def _write(data, filename, encoding, errors, *, atomic=True):
    if filename is None:
        return data
    path = Path(filename)
    payload = data.encode(encoding, errors) if isinstance(data, str) else data
    if not atomic:
        path.write_bytes(payload)
        return None

    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        mode = None
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".box-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
            stream.flush()
            if mode is not None and stat.S_ISREG(mode):
                os.chmod(temporary, stat.S_IMODE(mode))
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return None


def _plain_container(data):
    from .box import Box
    from .box_list import BoxList

    if isinstance(data, Box):
        return data.to_dict()
    if isinstance(data, BoxList):
        return data.to_list()
    return data


def _from_json(json_string=None, filename=None, encoding="utf-8", errors="strict", *,
               multiline=False, **json_kwargs):
    data = _read(json_string, filename, encoding, errors)
    if multiline:
        return [json.loads(line, **json_kwargs) for line in data.split("\n") if line.strip()]
    return json.loads(data, **json_kwargs)


def _to_json(data, filename=None, encoding="utf-8", errors="strict", *,
             multiline=False, atomic=True, **json_kwargs):
    data = _plain_container(data)
    if multiline:
        if not isinstance(data, (list, tuple)):
            raise BoxTypeError("JSON Lines requires a list of records")
        if json_kwargs.get("indent") is not None:
            raise BoxValueError("JSON Lines requires indent=None")
        result = "".join(json.dumps(item, **json_kwargs) + "\n" for item in data)
    else:
        result = json.dumps(data, **json_kwargs)
    return _write(result, filename, encoding, errors, atomic=atomic)


def _yaml_backend():
    return _load_backend(("yaml", "ruamel.yaml"), "YAML support requires PyYAML or ruamel.yaml")


def _from_yaml(yaml_string=None, filename=None, encoding="utf-8", errors="strict", **yaml_kwargs):
    data = _read(yaml_string, filename, encoding, errors)
    backend = _yaml_backend()
    if backend.__name__ == "yaml":
        loader = yaml_kwargs.pop("Loader", backend.SafeLoader)
        if loader not in (backend.SafeLoader, getattr(backend, "CSafeLoader", None)) or loader is None:
            raise BoxValueError("YAML reads require a safe loader")
        return backend.load(data, Loader=loader, **yaml_kwargs)
    reader = backend.YAML(typ="safe")
    _set_yaml_options(reader, yaml_kwargs, {"allow_duplicate_keys", "version"})
    return reader.load(data)


def _set_yaml_options(instance, options, allowed):
    unsupported = options.keys() - allowed
    if unsupported:
        raise BoxTypeError(f"Unsupported ruamel.yaml options: {', '.join(sorted(unsupported))}")
    for name, value in options.items():
        setattr(instance, name, value)


def _to_yaml(data, filename=None, encoding="utf-8", errors="strict", *, atomic=True, **yaml_kwargs):
    data = _plain_container(data)
    backend = _yaml_backend()
    if backend.__name__ == "yaml":
        result = backend.safe_dump(data, **yaml_kwargs)
    else:
        writer = backend.YAML(typ="safe", pure=True)
        if "sort_keys" in yaml_kwargs:
            writer.sort_base_mapping_type_on_output = yaml_kwargs.pop("sort_keys")
        if "indent" in yaml_kwargs:
            indent = yaml_kwargs.pop("indent")
            writer.indent(mapping=indent, sequence=indent)
        _set_yaml_options(writer, yaml_kwargs, {
            "allow_unicode", "canonical", "default_flow_style", "default_style", "explicit_end",
            "explicit_start", "line_break", "version", "width",
        })
        stream = io.StringIO()
        writer.dump(data, stream)
        result = stream.getvalue()
    return _write(result, filename, encoding, errors, atomic=atomic)


def _from_toml(toml_string=None, filename=None, encoding="utf-8", errors="strict", **toml_kwargs):
    data = _read(toml_string, filename, encoding, errors)
    backend = _load_backend((toml_read_library,), "TOML reading requires tomllib, tomli, or toml")
    return backend.loads(data, **toml_kwargs)


def _to_toml(data, filename=None, encoding="utf-8", errors="strict", *, atomic=True, **toml_kwargs):
    backend = _load_backend((toml_write_library,), "TOML writing requires tomli-w or toml")
    result = backend.dumps(_plain_container(data), **toml_kwargs)
    return _write(result, filename, encoding, errors, atomic=atomic)


def _toml_list(data, key_name):
    try:
        result = data[key_name]
    except KeyError as error:
        raise BoxKeyError(key_name) from error
    if not isinstance(result, list):
        raise BoxTypeError(f"Expected a TOML array at {key_name!r}")
    return result


def _from_msgpack(msgpack_bytes=None, filename=None, **msgpack_kwargs):
    data = _read(msgpack_bytes, filename, None, None, binary=True)
    backend = _load_backend(("msgpack",), "MessagePack support requires msgpack")
    msgpack_kwargs.setdefault("raw", False)
    msgpack_kwargs.setdefault("strict_map_key", False)
    return backend.unpackb(data, **msgpack_kwargs)


def _to_msgpack(data, filename=None, *, atomic=True, **msgpack_kwargs):
    backend = _load_backend(("msgpack",), "MessagePack support requires msgpack")
    msgpack_kwargs.setdefault("use_bin_type", True)
    return _write(backend.packb(_plain_container(data), **msgpack_kwargs), filename, None, None,
                  atomic=atomic)


def _from_csv(csv_string=None, filename=None, encoding="utf-8", errors="strict", **csv_kwargs):
    data = _read(csv_string, filename, encoding, errors)
    return list(csv.DictReader(io.StringIO(data, newline=""), **csv_kwargs))


def _to_csv(data, filename=None, encoding="utf-8", errors="strict", *, fieldnames=None,
            atomic=True, **csv_kwargs):
    if not isinstance(data, (list, tuple)) or not all(isinstance(row, Mapping) for row in data):
        raise BoxTypeError("CSV requires a list of mappings")
    if fieldnames is None:
        fieldnames = list(dict.fromkeys(key for row in data for key in row))
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(fieldnames), **csv_kwargs)
    if writer.fieldnames:
        writer.writeheader()
        writer.writerows(data)
    return _write(stream.getvalue(), filename, encoding, errors, atomic=atomic)
