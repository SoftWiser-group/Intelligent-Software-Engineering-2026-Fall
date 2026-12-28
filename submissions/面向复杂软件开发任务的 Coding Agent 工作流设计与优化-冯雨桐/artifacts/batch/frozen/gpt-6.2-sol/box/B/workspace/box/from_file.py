"""Load a Box or BoxList according to a serialized document's root type."""

from collections.abc import Mapping
from pathlib import Path

from . import converters
from .box import Box
from .box_list import BoxList
from .exceptions import BoxTypeError, BoxValueError

_READERS = {
    "json": converters._from_json,
    "jsonl": converters._from_json,
    "yaml": converters._from_yaml,
    "toml": converters._from_toml,
    "msgpack": converters._from_msgpack,
    "csv": converters._from_csv,
}
_ALIASES = {
    "yml": "yaml",
    "ndjson": "jsonl",
    "messagepack": "msgpack",
    "mpack": "msgpack",
    "mpk": "msgpack",
    "pack": "msgpack",
}


def _load(file_type, string, filename, options):
    if not isinstance(file_type, str):
        raise BoxTypeError("file_type must be a string")
    name = file_type.strip().lower().lstrip(".")
    name = _ALIASES.get(name, name)
    try:
        reader = _READERS[name]
    except KeyError:
        raise BoxValueError(f"Unsupported file format: {file_type!r}") from None
    box_options, reader_options = converters._split_options(options)
    if name == "jsonl":
        reader_options["multiline"] = True
    key_name = reader_options.pop("key_name", None) if name == "toml" else None
    data = reader(string, filename=filename, **reader_options)
    if key_name is not None:
        data = converters._toml_list(data, key_name)
    if isinstance(data, Mapping):
        return Box(data, **box_options)
    if isinstance(data, list):
        return BoxList(data, **box_options)
    raise BoxTypeError(f"Expected a mapping or list in {name.upper()}, got {type(data).__name__}")


def box_from_file(filename, file_type=None, **kwargs):
    """Load a file using its extension or an explicit format override."""
    if file_type is None:
        file_type = Path(filename).suffix
    return _load(file_type, None, filename, kwargs)


def box_from_string(string, file_type="json", **kwargs):
    """Load serialized text or MessagePack bytes using the specified format."""
    return _load(file_type, string, None, kwargs)
