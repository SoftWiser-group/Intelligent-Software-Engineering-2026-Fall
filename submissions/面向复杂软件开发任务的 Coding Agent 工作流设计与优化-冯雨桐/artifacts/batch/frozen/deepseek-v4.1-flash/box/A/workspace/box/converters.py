"""Serialization helpers used by :mod:`box`.

The optional format libraries are imported lazily/eagerly in the same spirit as
the upstream project: the core dictionary implementation has no hard third
party dependencies, while JSON works out of the box and YAML/TOML/MessagePack
are available whenever their corresponding package is installed.
"""

from __future__ import annotations

import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, BinaryIO, Mapping, Optional, TextIO, Union

from box.exceptions import BoxError

# ---------------------------------------------------------------------------
# Optional dependencies
# ---------------------------------------------------------------------------
try:  # pragma: no cover - availability depends on the environment
    import yaml as _pyyaml
except ImportError:  # pragma: no cover
    _pyyaml = None

try:  # pragma: no cover
    from ruamel.yaml import YAML as _RuamelYAML
except ImportError:  # pragma: no cover
    _RuamelYAML = None

# Prefer a read-only parser which cannot construct arbitrary Python objects.
# ``tomllib`` is part of Python 3.11+, ``tomli`` is its backport and ``toml`` is
# the older, widely available package.
try:  # pragma: no cover
    import tomllib as toml_read_library  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    try:
        import tomli as toml_read_library  # type: ignore[no-redef]
    except ImportError:
        try:
            import toml as toml_read_library  # type: ignore[no-redef]
        except ImportError:
            toml_read_library = None  # type: ignore[assignment]

try:  # pragma: no cover
    import tomli_w as toml_write_library
except ImportError:  # pragma: no cover
    try:
        import toml as toml_write_library  # type: ignore[no-redef]
    except ImportError:
        toml_write_library = None  # type: ignore[assignment]

try:  # pragma: no cover
    import msgpack as _msgpack
except ImportError:  # pragma: no cover
    _msgpack = None

# Publicly exported, matching the upstream package.  Keeping this as a tuple is
# intentional: the names form part of the public converter API and are useful
# to callers inspecting configurable Box parameters.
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


# ---------------------------------------------------------------------------
# File helpers
# ---------------------------------------------------------------------------
def _coerce_path(value: Any) -> Optional[Path]:
    if value is None:
        return None
    if isinstance(value, (str, bytes, os.PathLike)):
        return Path(value)
    return None


def _atomic_write_text(
    filename: Union[str, os.PathLike],
    content: str,
    encoding: str = "utf-8",
    errors: str = "strict",
) -> None:
    """Write *content* to *filename* atomically."""

    target = Path(filename)
    directory = target.parent if str(target.parent) else Path(".")
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=str(directory)
    )
    try:
        with os.fdopen(fd, "w", encoding=encoding, errors=errors, newline="") as handle:
            handle.write(content)
        os.replace(temp_name, target)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def _atomic_write_bytes(filename: Union[str, os.PathLike], content: bytes) -> None:
    """Write binary *content* to *filename* atomically."""

    target = Path(filename)
    directory = target.parent if str(target.parent) else Path(".")
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=str(directory)
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        os.replace(temp_name, target)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def _read_text(
    filename: Union[str, os.PathLike, TextIO],
    encoding: str = "utf-8",
    errors: str = "strict",
) -> str:
    if hasattr(filename, "read"):
        return filename.read()  # type: ignore[return-value]
    with open(filename, "r", encoding=encoding, errors=errors) as handle:
        return handle.read()


def _read_bytes(filename: Union[str, os.PathLike, BinaryIO]) -> bytes:
    if hasattr(filename, "read"):
        content = filename.read()
    else:
        with open(filename, "rb") as handle:
            content = handle.read()
    if isinstance(content, str):
        content = content.encode("utf-8")
    return content


def _plain_data(value: Any) -> Any:
    """Recursively strip dict/list subclasses before handing data to a writer."""

    if isinstance(value, Mapping):
        return {key: _plain_data(child) for key, child in value.items()}
    if isinstance(value, list):
        return [_plain_data(child) for child in value]
    if isinstance(value, tuple):
        return tuple(_plain_data(child) for child in value)
    return value


# ---------------------------------------------------------------------------
# JSON
# ---------------------------------------------------------------------------
def _from_json(
    json_string: Optional[Union[str, bytes]] = None,
    filename: Optional[Union[str, os.PathLike, TextIO]] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    """Load JSON from a string/document or a file."""

    if filename is not None:
        source = _read_text(filename, encoding=encoding, errors=errors)
    elif json_string is not None:
        source = json_string
    else:
        raise BoxError("JSON source must be provided as a string or filename")
    try:
        return json.loads(source, **kwargs)
    except (TypeError, ValueError) as err:
        raise BoxError(f"Unable to parse JSON: {err}") from err


def _to_json(
    data: Any,
    filename: Optional[Union[str, os.PathLike, TextIO]] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **json_kwargs: Any,
) -> Optional[str]:
    """Serialize *data* as JSON, returning a string when no filename is given."""

    try:
        content = json.dumps(_plain_data(data), **json_kwargs)
    except (TypeError, ValueError) as err:
        raise BoxError(f"Unable to serialize to JSON: {err}") from err
    if filename is None:
        return content
    if hasattr(filename, "write"):
        filename.write(content)  # type: ignore[union-attr]
        return None
    _atomic_write_text(filename, content, encoding=encoding, errors=errors)  # type: ignore[arg-type]
    return None


# ---------------------------------------------------------------------------
# YAML
# ---------------------------------------------------------------------------
def _yaml_load(
    source: Union[str, bytes],
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    if isinstance(source, bytes):
        source = source.decode(encoding, errors)
    if _pyyaml is not None:
        if kwargs:
            return _pyyaml.load(source, **kwargs)
        return _pyyaml.safe_load(source)
    if _RuamelYAML is not None:  # pragma: no cover - fallback path
        parser = _RuamelYAML(typ="safe")
        return parser.load(source)
    raise BoxError(
        "No YAML library available. Install PyYAML or ruamel.yaml to use YAML support"
    )


def _yaml_dump(data: Any, **kwargs: Any) -> str:
    if _pyyaml is not None:
        # safe_dump keeps the output limited to standard YAML types, which is
        # important when the source contains a Box or BoxList.
        return _pyyaml.safe_dump(data, **kwargs)
    if _RuamelYAML is not None:  # pragma: no cover - fallback path
        parser = _RuamelYAML()
        parser.default_flow_style = kwargs.pop("default_flow_style", False)
        stream = io.StringIO()
        parser.dump(data, stream)
        return stream.getvalue()
    raise BoxError(
        "No YAML library available. Install PyYAML or ruamel.yaml to use YAML support"
    )


def _from_yaml(
    yaml_string: Optional[Union[str, bytes]] = None,
    filename: Optional[Union[str, os.PathLike, TextIO]] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    """Load YAML from a string/document or a file."""

    if filename is not None:
        if hasattr(filename, "read"):
            source = filename.read()  # type: ignore[union-attr]
        else:
            with open(filename, "rb") as handle:
                source = handle.read()
    elif yaml_string is not None:
        source = yaml_string
    else:
        raise BoxError("YAML source must be provided as a string or filename")
    try:
        result = _yaml_load(source, encoding=encoding, errors=errors, **kwargs)
    except BoxError:
        raise
    except Exception as err:
        raise BoxError(f"Unable to parse YAML: {err}") from err
    return {} if result is None else result


def _to_yaml(
    data: Any,
    filename: Optional[Union[str, os.PathLike, TextIO]] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **yaml_kwargs: Any,
) -> Optional[str]:
    """Serialize *data* as YAML, returning a string when no filename is given."""

    yaml_kwargs.setdefault("default_flow_style", False)
    # Preserve mapping order, matching normal dict semantics and ruamel.yaml.
    if _pyyaml is not None:
        yaml_kwargs.setdefault("sort_keys", False)
    # PyYAML does not accept these as dump kwargs.
    yaml_kwargs.pop("encoding", None)
    yaml_kwargs.pop("errors", None)
    try:
        content = _yaml_dump(_plain_data(data), **yaml_kwargs)
    except BoxError:
        raise
    except Exception as err:
        raise BoxError(f"Unable to serialize to YAML: {err}") from err
    if filename is None:
        return content
    if hasattr(filename, "write"):
        filename.write(content)  # type: ignore[union-attr]
        return None
    _atomic_write_text(filename, content, encoding=encoding, errors=errors)  # type: ignore[arg-type]
    return None


# ---------------------------------------------------------------------------
# TOML
# ---------------------------------------------------------------------------
def _from_toml(
    toml_string: Optional[Union[str, bytes]] = None,
    filename: Optional[Union[str, os.PathLike, BinaryIO, TextIO]] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    """Load TOML from a string/document or a file."""

    if toml_read_library is None:
        raise BoxError(
            "No TOML read library available. Install tomli or toml to use TOML support"
        )
    try:
        if filename is not None:
            if hasattr(filename, "read"):
                source = filename.read()  # type: ignore[union-attr]
            else:
                source = _read_text(filename, encoding=encoding, errors=errors)
        elif toml_string is not None:
            source = toml_string
        else:
            raise BoxError("TOML source must be provided as a string or filename")

        # Recent tomli releases accept text, as do tomllib in the Python
        # versions this project supports via its backport interface.  Decode
        # bytes here so either API route works.
        if isinstance(source, bytes):
            source = source.decode(encoding, errors=errors)
        return toml_read_library.loads(source, **kwargs)  # type: ignore[union-attr]
    except BoxError:
        raise
    except Exception as err:
        raise BoxError(f"Unable to parse TOML: {err}") from err


def _to_toml(
    data: Any,
    filename: Optional[Union[str, os.PathLike, TextIO]] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **toml_kwargs: Any,
) -> Optional[str]:
    """Serialize *data* as TOML, returning a string when no filename is given."""

    if toml_write_library is None:
        raise BoxError(
            "No TOML write library available. Install tomli-w or toml to use TOML support"
        )
    try:
        content = toml_write_library.dumps(_plain_data(data), **toml_kwargs)  # type: ignore[union-attr]
    except Exception as err:
        raise BoxError(f"Unable to serialize to TOML: {err}") from err
    if isinstance(content, bytes):
        content = content.decode(encoding, errors=errors)
    if filename is None:
        return content
    if hasattr(filename, "write"):
        filename.write(content)  # type: ignore[union-attr]
        return None
    _atomic_write_text(filename, content, encoding=encoding, errors=errors)  # type: ignore[arg-type]
    return None


# ---------------------------------------------------------------------------
# MessagePack
# ---------------------------------------------------------------------------
def _from_msgpack(
    msgpack_bytes: Optional[bytes] = None,
    filename: Optional[Union[str, os.PathLike, BinaryIO]] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **kwargs: Any,
) -> Any:
    """Load MessagePack data from bytes or a file."""

    if _msgpack is None:
        raise BoxError("No MessagePack library available. Install msgpack to use MessagePack support")
    if filename is not None:
        source = _read_bytes(filename)
    elif msgpack_bytes is not None:
        source = msgpack_bytes
    else:
        raise BoxError("MessagePack source must be provided as bytes or filename")
    kwargs.setdefault("raw", False)
    try:
        return _msgpack.loads(source, **kwargs)
    except Exception as err:
        raise BoxError(f"Unable to parse MessagePack: {err}") from err


def _to_msgpack(
    data: Any,
    filename: Optional[Union[str, os.PathLike, BinaryIO]] = None,
    encoding: str = "utf-8",
    errors: str = "strict",
    **msgpack_kwargs: Any,
) -> Optional[bytes]:
    """Serialize *data* as MessagePack, returning bytes when no filename is given."""

    if _msgpack is None:
        raise BoxError("No MessagePack library available. Install msgpack to use MessagePack support")
    msgpack_kwargs.setdefault("use_bin_type", True)
    try:
        content = _msgpack.dumps(_plain_data(data), **msgpack_kwargs)
    except Exception as err:
        raise BoxError(f"Unable to serialize to MessagePack: {err}") from err
    if filename is None:
        return content
    if hasattr(filename, "write"):
        filename.write(content)  # type: ignore[union-attr]
        return None
    _atomic_write_bytes(filename, content)  # type: ignore[arg-type]
    return None


__all__ = [
    "BOX_PARAMETERS",
    "toml_read_library",
    "toml_write_library",
    "_from_json",
    "_to_json",
    "_from_yaml",
    "_to_yaml",
    "_from_toml",
    "_to_toml",
    "_from_msgpack",
    "_to_msgpack",
]
