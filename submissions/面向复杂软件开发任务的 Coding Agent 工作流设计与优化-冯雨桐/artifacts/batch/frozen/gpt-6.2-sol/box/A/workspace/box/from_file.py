"""Load a mapping or a list from a file or serialized value."""

from pathlib import Path

from .box import Box
from .box_list import BoxList
from .converters import (
    _from_csv, _from_json, _from_msgpack, _from_toml, _from_yaml, _split_options,
    toml_read_library, yaml_available,
)
from .exceptions import BoxError, BoxTypeError, BoxValueError


_READERS = {
    'csv': _from_csv,
    'json': _from_json,
    'jsonl': _from_json,
    'msgpack': _from_msgpack,
    'toml': _from_toml,
    'yaml': _from_yaml,
}
_ALIASES = {'yml': 'yaml', 'mp': 'msgpack', 'mpk': 'msgpack', 'mpack': 'msgpack', 'ndjson': 'jsonl'}


def _format(file_type):
    name = file_type.lower().lstrip('.')
    name = _ALIASES.get(name, name)
    if name not in _READERS:
        raise BoxValueError(f'Unsupported file type {file_type!r}')
    return name


def _load(name, data, filename, config, kwargs):
    kwargs = dict(kwargs)
    if name == 'jsonl':
        kwargs.setdefault('multiline', True)
    if name == 'msgpack':
        kwargs.pop('encoding', None)
        kwargs.pop('errors', None)
    key_name = kwargs.pop('key_name', None) if name == 'toml' else None
    value = _READERS[name](data, filename=filename, **kwargs)
    if key_name is not None:
        if not isinstance(value, dict) or key_name not in value:
            raise BoxValueError(f'Missing TOML key {key_name!r}')
        value = value[key_name]
    if isinstance(value, dict):
        return Box(value, **config)
    if isinstance(value, list):
        return BoxList(value, **config)
    raise BoxTypeError(f'{name.upper()} document must contain a mapping or list')


def box_from_file(file, file_type=None, **kwargs):
    """Load a document using an explicit format or the file extension."""
    if file_type is None:
        path = getattr(file, 'name', '') if hasattr(file, 'read') else file
        file_type = Path(path).suffix if isinstance(path, (str, Path)) else ''
    config = _split_options(kwargs)
    return _load(_format(file_type), None, file, config, kwargs)


def box_from_string(string, file_type=None, **kwargs):
    """Load text or bytes, inferring JSON, TOML, or YAML when possible."""
    config = _split_options(kwargs)
    if file_type is not None:
        return _load(_format(file_type), string, None, config, kwargs)
    formats = ['json']
    if toml_read_library:
        formats.append('toml')
    if yaml_available:
        formats.append('yaml')
    if isinstance(string, (bytes, bytearray, memoryview)):
        formats.append('msgpack')
    last_error = None
    for name in formats:
        try:
            return _load(name, string, None, config, kwargs)
        except (ValueError, TypeError, BoxError) as exc:
            last_error = exc
        except Exception as exc:
            # YAML backends have their own parser exception types.
            if name != 'yaml':
                raise
            last_error = exc
    raise BoxValueError('Could not parse a mapping or list. Specify file_type to select a parser.') from last_error
