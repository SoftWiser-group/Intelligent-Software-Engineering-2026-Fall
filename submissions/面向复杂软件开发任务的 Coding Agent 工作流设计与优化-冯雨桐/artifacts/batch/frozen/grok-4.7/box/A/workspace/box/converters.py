"""Format conversion helpers for Box and BoxList."""

import json
import warnings
from pathlib import Path

from box.exceptions import BoxError

try:
    import ruamel.yaml as _ruamel_yaml  # type: ignore

    yaml_available = True
    YAML = _ruamel_yaml.YAML
    _YAML_LIB = "ruamel"
except Exception:  # pragma: no cover
    try:
        import yaml as _pyyaml  # type: ignore

        yaml_available = True
        YAML = None
        _YAML_LIB = "pyyaml"
    except Exception:
        yaml_available = False
        YAML = None
        _YAML_LIB = None

try:
    import toml as _toml_pkg  # type: ignore

    toml_read_library = _toml_pkg
    toml_write_library = _toml_pkg
    toml_available = True
except Exception:  # pragma: no cover
    toml_read_library = None
    toml_write_library = None
    toml_available = False

try:  # Python 3.11+
    import tomllib as _tomllib  # type: ignore

    if toml_read_library is None:
        toml_read_library = _tomllib
        toml_available = True
except Exception:  # pragma: no cover
    _tomllib = None

try:
    import tomli as _tomli  # type: ignore

    if toml_read_library is None:
        toml_read_library = _tomli
        toml_available = True
except Exception:  # pragma: no cover
    _tomli = None

try:
    import tomli_w as _tomli_w  # type: ignore

    if toml_write_library is None or not hasattr(toml_write_library, "dumps"):
        # Prefer a writer that actually supports dumps/dump.
        if not (toml_write_library and hasattr(toml_write_library, "dumps")):
            toml_write_library = _tomli_w
            toml_available = True
except Exception:  # pragma: no cover
    _tomli_w = None

try:
    import msgpack  # type: ignore

    msgpack_available = True
except Exception:  # pragma: no cover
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


def _to_json(obj, filename=None, encoding="utf-8", errors="strict", multiline=False, **json_kwargs):
    if filename:
        with open(filename, "w", encoding=encoding, errors=errors) as file_handle:
            if multiline and isinstance(obj, list):
                for item in obj:
                    file_handle.write(json.dumps(item, **json_kwargs))
                    file_handle.write("\n")
            else:
                json.dump(obj, file_handle, **json_kwargs)
        return None
    if multiline and isinstance(obj, list):
        return "\n".join(json.dumps(item, **json_kwargs) for item in obj)
    return json.dumps(obj, **json_kwargs)


def _from_json(json_string=None, filename=None, encoding="utf-8", errors="strict", multiline=False, **kwargs):
    if filename:
        with open(filename, "r", encoding=encoding, errors=errors) as file_handle:
            if multiline:
                return [json.loads(line) for line in file_handle if line.strip()]
            return json.load(file_handle)
    if json_string is None:
        raise BoxError("from_json requires a string or filename")
    if multiline:
        return [json.loads(line) for line in str(json_string).splitlines() if line.strip()]
    return json.loads(json_string)


def _to_yaml(obj, filename=None, default_flow_style=False, encoding="utf-8", errors="strict", **yaml_kwargs):
    if not yaml_available:
        raise BoxError("YAML library is not installed. Install ruamel.yaml or PyYAML.")
    if _YAML_LIB == "ruamel":
        yaml_dumper = YAML()
        yaml_dumper.default_flow_style = default_flow_style
        if filename:
            with open(filename, "w", encoding=encoding, errors=errors) as file_handle:
                yaml_dumper.dump(obj, file_handle)
            return None
        from io import StringIO

        stream = StringIO()
        yaml_dumper.dump(obj, stream)
        return stream.getvalue()
    import yaml as pyyaml

    if filename:
        with open(filename, "w", encoding=encoding, errors=errors) as file_handle:
            pyyaml.safe_dump(obj, file_handle, default_flow_style=default_flow_style, **yaml_kwargs)
        return None
    return pyyaml.safe_dump(obj, default_flow_style=default_flow_style, **yaml_kwargs)


def _from_yaml(yaml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
    if not yaml_available:
        raise BoxError("YAML library is not installed. Install ruamel.yaml or PyYAML.")
    if _YAML_LIB == "ruamel":
        yaml_loader = YAML(typ="safe", pure=True)
        if filename:
            with open(filename, "r", encoding=encoding, errors=errors) as file_handle:
                data = yaml_loader.load(file_handle)
        else:
            if yaml_string is None:
                raise BoxError("from_yaml requires a string or filename")
            data = yaml_loader.load(yaml_string)
    else:
        import yaml as pyyaml

        if filename:
            with open(filename, "r", encoding=encoding, errors=errors) as file_handle:
                data = pyyaml.safe_load(file_handle)
        else:
            if yaml_string is None:
                raise BoxError("from_yaml requires a string or filename")
            data = pyyaml.safe_load(yaml_string)
    return {} if data is None else data


def _loads_toml(text):
    if toml_read_library is None:
        raise BoxError("TOML library is not installed. Install toml or tomli.")
    if hasattr(toml_read_library, "loads"):
        return toml_read_library.loads(text)
    raise BoxError("Installed TOML reader does not support loads()")


def _load_toml_file(file_handle):
    if toml_read_library is None:
        raise BoxError("TOML library is not installed. Install toml or tomli.")
    if hasattr(toml_read_library, "load"):
        try:
            return toml_read_library.load(file_handle)
        except TypeError:
            pass
    text = file_handle.read()
    if isinstance(text, bytes):
        text = text.decode("utf-8")
    return _loads_toml(text)


def _dumps_toml(obj):
    if toml_write_library is None:
        raise BoxError("TOML writer is not installed. Install toml or tomli-w.")
    if hasattr(toml_write_library, "dumps"):
        return toml_write_library.dumps(obj)
    raise BoxError("Installed TOML writer does not support dumps()")


def _to_toml(obj, filename=None, encoding="utf-8", errors="strict", **toml_kwargs):
    if filename:
        text = _dumps_toml(obj)
        with open(filename, "w", encoding=encoding, errors=errors) as file_handle:
            file_handle.write(text)
        return None
    return _dumps_toml(obj)


def _from_toml(toml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
    if filename:
        # tomli expects binary; the toml package accepts text.
        try:
            with open(filename, "rb") as file_handle:
                data = toml_read_library.load(file_handle)
                return {} if data is None else data
        except Exception:
            with open(filename, "r", encoding=encoding, errors=errors) as file_handle:
                data = _load_toml_file(file_handle)
                return {} if data is None else data
    if toml_string is None:
        raise BoxError("from_toml requires a string or filename")
    if isinstance(toml_string, (bytes, bytearray)):
        if hasattr(toml_read_library, "loads"):
            try:
                return toml_read_library.loads(toml_string)
            except Exception:
                toml_string = toml_string.decode(encoding, errors)
        else:
            toml_string = toml_string.decode(encoding, errors)
    return _loads_toml(toml_string)


def _to_msgpack(obj, filename=None, **kwargs):
    if not msgpack_available:
        raise BoxError("msgpack library is not installed. Install msgpack.")
    packed = msgpack.packb(obj, use_bin_type=True)
    if filename:
        with open(filename, "wb") as file_handle:
            file_handle.write(packed)
        return None
    return packed


def _from_msgpack(msgpack_bytes=None, filename=None, **kwargs):
    if not msgpack_available:
        raise BoxError("msgpack library is not installed. Install msgpack.")
    if filename:
        with open(filename, "rb") as file_handle:
            raw = file_handle.read()
        return msgpack.unpackb(raw, raw=False)
    if msgpack_bytes is None:
        raise BoxError("from_msgpack requires bytes or filename")
    return msgpack.unpackb(msgpack_bytes, raw=False)


def _to_csv(rows, filename=None, encoding="utf-8", errors="strict", **csv_kwargs):
    import csv
    from io import StringIO

    if not rows:
        fieldnames = []
        records = []
    else:
        records = []
        fieldnames = []
        seen = set()
        for row in rows:
            if isinstance(row, dict):
                records.append(row)
                for key in row.keys():
                    if key not in seen:
                        seen.add(key)
                        fieldnames.append(key)
            else:
                records.append({"value": row})
                if "value" not in seen:
                    seen.add("value")
                    fieldnames.append("value")

    def _write(handle):
        writer = csv.DictWriter(handle, fieldnames=fieldnames, **csv_kwargs)
        if fieldnames:
            writer.writeheader()
            for record in records:
                writer.writerow({key: record.get(key, "") for key in fieldnames})

    if filename:
        with open(filename, "w", encoding=encoding, errors=errors, newline="") as file_handle:
            _write(file_handle)
        return None
    buffer = StringIO()
    _write(buffer)
    return buffer.getvalue()


def _from_csv(csv_string=None, filename=None, encoding="utf-8", errors="strict", **csv_kwargs):
    import csv
    from io import StringIO

    if filename:
        with open(filename, "r", encoding=encoding, errors=errors, newline="") as file_handle:
            reader = csv.DictReader(file_handle, **csv_kwargs)
            return [dict(row) for row in reader]
    if csv_string is None:
        raise BoxError("from_csv requires a string or filename")
    reader = csv.DictReader(StringIO(csv_string), **csv_kwargs)
    return [dict(row) for row in reader]


def _recursive_copy(obj):
    """Deep-copy plain structures without importing copy for speed on simple types."""
    if isinstance(obj, dict):
        return {key: _recursive_copy(value) for key, value in obj.items()}
    if isinstance(obj, list):
        return [_recursive_copy(value) for value in obj]
    if isinstance(obj, tuple):
        return tuple(_recursive_copy(value) for value in obj)
    return obj


def _atomic_save(filename, data, mode="w", encoding="utf-8", errors="strict"):
    """Write data atomically by using a sibling temporary file then replacing it."""
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    if "b" in mode:
        with open(tmp_path, "wb") as handle:
            handle.write(data)
    else:
        with open(tmp_path, mode, encoding=encoding, errors=errors) as handle:
            handle.write(data)
    tmp_path.replace(path)


def _warn_missing(library_name):
    warnings.warn(f"{library_name} is not installed; related converters are unavailable", BoxError)
