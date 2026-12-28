"""Load a mapping or sequence using its document type."""
from pathlib import Path

from .box import Box
from .box_list import BoxList
from .converters import READERS, decode
from .exceptions import BoxTypeError, BoxValueError


_ALIASES = {'yml': 'yaml', 'mpk': 'msgpack', 'pack': 'msgpack', 'jsonl': 'json', 'ndjson': 'json'}


def _read(source, filename, name, kwargs):
    name = str(name).lower().lstrip('.')
    if name in ('jsonl', 'ndjson'):
        kwargs.setdefault('multiline', True)
    fmt = _ALIASES.get(name, name)
    if fmt not in READERS:
        raise BoxValueError(f'Unknown document format {name!r}')
    data, config = decode(fmt, source, filename, kwargs)
    if isinstance(data, dict):
        return (config.get('box_class') or Box)(data, **config)
    if isinstance(data, list):
        return BoxList(data, **config)
    raise BoxTypeError(f'Expected a mapping or list in {fmt} document')


def box_from_file(file, file_type=None, **kwargs):
    path = Path(file)
    return _read(None, path, file_type or path.suffix, kwargs)


def box_from_string(string, string_type='json', **kwargs):
    return _read(string, None, kwargs.pop('file_type', string_type), kwargs)
