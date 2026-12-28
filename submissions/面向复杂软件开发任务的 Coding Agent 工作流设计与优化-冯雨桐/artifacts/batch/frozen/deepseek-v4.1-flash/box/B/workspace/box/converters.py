"""Serialization helpers for Box and BoxList.

The functions in this module deliberately return native Python containers.
The Box classes are responsible for wrapping those values again.
Optional serializers are imported lazily enough that Box itself has no hard
third-party dependencies.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .exceptions import BoxError, BoxTypeError

# Configuration options accepted by Box and BoxList.  Keeping this in one
# place makes it easy for a nested object to inherit its parent's behaviour.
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
    "box_merge_lists",
)

try:  # Python 3.11+
    import tomllib as toml_read_library  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - depends on interpreter version
    try:
        import tomli as toml_read_library  # type: ignore[no-redef]
    except ImportError:
        try:
            import toml as toml_read_library  # type: ignore[no-redef]
        except ImportError:
            toml_read_library = None  # type: ignore[assignment]

try:
    import tomli_w as toml_write_library  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - depends on environment
    try:
        import toml as toml_write_library  # type: ignore[no-redef]
    except ImportError:
        toml_write_library = None  # type: ignore[assignment]

try:  # pragma: no cover - exercised only when optional dependency exists
    import msgpack as _msgpack  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    _msgpack = None

try:  # PyYAML is the simplest, most predictable YAML backend.
    import yaml as _yaml  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    _yaml = None

try:  # pragma: no cover - only used when PyYAML is unavailable
    from ruamel.yaml import YAML as _RuamelYAML  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    _RuamelYAML = None


def _to_plain(value: Any) -> Any:
    """Return native containers, without importing Box (avoids cycles)."""
    if isinstance(value, dict):
        return {key: _to_plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_plain(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_to_plain(item) for item in value)
    return value


def _read_text(source: Any, encoding: str = "utf-8", errors: str = "strict") -> str:
    if hasattr(source, "read"):
        data = source.read()
    else:
        with open(os.fspath(source), "r", encoding=encoding, errors=errors) as handle:
            data = handle.read()
    if isinstance(data, bytes):
        return data.decode(encoding, errors)
    return data


def _read_bytes(source: Any) -> bytes:
    if hasattr(source, "read"):
        data = source.read()
    else:
        with open(os.fspath(source), "rb") as handle:
            data = handle.read()
    if isinstance(data, str):
        return data.encode()
    return data


def _save(
    filename: Any,
    data: Any,
    encoding: str = "utf-8",
    errors: str = "strict",
    binary: bool = False,
) -> None:
    """Write a file atomically where the platform permits it.

    A temporary file is created in the target directory and renamed only
    after the complete payload has been written.  A failed conversion or
    write therefore never leaves a truncated destination file behind.
    """
    if hasattr(filename, "write"):
        filename.write(data)
        return

    target = os.path.abspath(os.fspath(filename))
    directory = os.path.dirname(target) or "."
    fd, temporary = tempfile.mkstemp(prefix=".box-", suffix=".tmp", dir=directory)
    try:
        if binary:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        else:
            with os.fdopen(fd, "w", encoding=encoding, errors=errors, newline="") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        os.replace(temporary, target)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def _to_json(obj: Any, filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
    """Serialize *obj* to JSON, or to a JSON file when filename is given."""
    kwargs.setdefault("ensure_ascii", False)
    try:
        output = json.dumps(_to_plain(obj), **kwargs)
    except (TypeError, ValueError) as error:
        raise BoxTypeError(f"Unable to serialize object as JSON: {error}") from error
    if filename is not None:
        _save(filename, output, encoding=encoding, errors=errors)
        return None
    return output


def _from_json(
    obj: Any,
    filename: Any = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    """Deserialize JSON from a string, path, or open file."""
    if filename is not None:
        source = filename
    elif isinstance(obj, os.PathLike):
        source = obj
    else:
        source = None
    if source is not None:
        obj = _read_text(source, encoding=encoding, errors=errors)
    elif isinstance(obj, bytes):
        obj = obj.decode(encoding, errors)
    try:
        return json.loads(obj, **kwargs)
    except (TypeError, ValueError) as error:
        raise BoxTypeError(f"Unable to parse JSON: {error}") from error


def _yaml_available() -> bool:
    return _yaml is not None or _RuamelYAML is not None


def _to_yaml(
    obj: Any,
    filename: Any = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    """Serialize *obj* as YAML and return text unless a filename is given."""
    default_flow_style = kwargs.pop("default_flow_style", False)
    plain = _to_plain(obj)
    if _yaml is not None:
        kwargs.setdefault("sort_keys", False)
        try:
            output = _yaml.safe_dump(plain, default_flow_style=default_flow_style, **kwargs)
        except Exception as error:
            raise BoxError(f"Unable to serialize object as YAML: {error}") from error
    elif _RuamelYAML is not None:  # pragma: no cover - environment fallback
        yaml = _RuamelYAML(typ="safe")
        yaml.default_flow_style = default_flow_style
        from io import StringIO

        stream = StringIO()
        try:
            yaml.dump(plain, stream)
        except Exception as error:
            raise BoxError(f"Unable to serialize object as YAML: {error}") from error
        output = stream.getvalue()
    else:
        raise BoxError("YAML support requires either PyYAML or ruamel.yaml")
    if filename is not None:
        _save(filename, output, encoding=encoding, errors=errors)
        return None
    return output


def _from_yaml(
    obj: Any,
    filename: Any = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    if filename is not None:
        source = filename
    elif isinstance(obj, os.PathLike):
        source = obj
    else:
        source = None
    if source is not None:
        obj = _read_text(source, encoding=encoding, errors=errors)
    elif isinstance(obj, bytes):
        obj = obj.decode(encoding, errors)
    if _yaml is not None:
        try:
            return _yaml.safe_load(obj, **kwargs)
        except Exception as error:
            raise BoxError(f"Unable to parse YAML: {error}") from error
    if _RuamelYAML is not None:  # pragma: no cover - environment fallback
        yaml = _RuamelYAML(typ="safe")
        try:
            return yaml.load(obj)
        except Exception as error:
            raise BoxError(f"Unable to parse YAML: {error}") from error
    raise BoxError("YAML support requires either PyYAML or ruamel.yaml")


def _to_toml(
    obj: Any,
    filename: Any = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    if toml_write_library is None:
        raise BoxError("TOML writing requires tomli-w or toml")
    plain = _to_plain(obj)
    if not isinstance(plain, dict):
        raise BoxTypeError("TOML documents must have a mapping at the top level")
    try:
        if getattr(toml_write_library, "__name__", "") == "toml":
            output = toml_write_library.dumps(plain, **kwargs)
        else:
            output = toml_write_library.dumps(plain, **kwargs)
    except Exception as error:
        raise BoxError(f"Unable to serialize object as TOML: {error}") from error
    if isinstance(output, bytes):
        output = output.decode(encoding, errors)
    if filename is not None:
        _save(filename, output, encoding=encoding, errors=errors)
        return None
    return output


def _from_toml(
    obj: Any,
    filename: Any = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    if toml_read_library is None:
        raise BoxError("TOML reading requires tomllib, tomli, or toml")
    if filename is not None:
        source = filename
    elif isinstance(obj, os.PathLike):
        source = obj
    else:
        source = None
    if source is not None:
        data = _read_bytes(source)
    elif isinstance(obj, bytes):
        data = obj
    else:
        data = obj.encode(encoding, errors) if isinstance(obj, str) else obj
    text = data.decode(encoding, errors) if isinstance(data, bytes) else data
    try:
        return toml_read_library.loads(text, **kwargs)
    except Exception as error:
        raise BoxError(f"Unable to parse TOML: {error}") from error


def _to_msgpack(
    obj: Any,
    filename: Any = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    if _msgpack is None:
        raise BoxError("MessagePack support requires msgpack")
    kwargs.setdefault("use_bin_type", True)
    try:
        output = _msgpack.packb(_to_plain(obj), **kwargs)
    except Exception as error:
        raise BoxError(f"Unable to serialize object as MessagePack: {error}") from error
    if filename is not None:
        _save(filename, output, binary=True)
        return None
    return output


def _from_msgpack(
    obj: Any,
    filename: Any = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    if _msgpack is None:
        raise BoxError("MessagePack support requires msgpack")
    if filename is not None:
        source = filename
    elif isinstance(obj, os.PathLike):
        source = obj
    else:
        source = None
    if source is not None:
        data = _read_bytes(source)
    elif isinstance(obj, str):
        data = obj.encode(encoding, errors)
    else:
        data = obj
    kwargs.setdefault("raw", False)
    try:
        return _msgpack.unpackb(data, **kwargs)
    except Exception as error:
        raise BoxError(f"Unable to parse MessagePack: {error}") from error


__all__ = [
    "BOX_PARAMETERS",
    "toml_read_library",
    "toml_write_library",
    "_to_json",
    "_from_json",
    "_to_yaml",
    "_from_yaml",
    "_to_toml",
    "_from_toml",
    "_to_msgpack",
    "_from_msgpack",
]
