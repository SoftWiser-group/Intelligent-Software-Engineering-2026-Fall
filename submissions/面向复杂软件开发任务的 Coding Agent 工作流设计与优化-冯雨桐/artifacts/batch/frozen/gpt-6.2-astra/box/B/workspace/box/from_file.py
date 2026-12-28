"""Load structured files or in-memory documents, dispatching on root type."""

from pathlib import Path

from .box import Box
from .box_list import BoxList
from .converters import READERS, split_options
from .exceptions import BoxTypeError, BoxValueError


_ALIASES = {'yml': 'yaml', 'mpk': 'msgpack', 'pack': 'msgpack', 'msg': 'msgpack',
            'jsonl': 'json', 'ndjson': 'json'}


def _load(content, filename, file_type, options):
    name = file_type.lower().lstrip('.')
    fmt = _ALIASES.get(name, name)
    if fmt not in READERS:
        raise BoxValueError(f'Unsupported file type {file_type!r}')
    config = split_options(options)
    if name in ('jsonl', 'ndjson'):
        options.setdefault('multiline', True)
    key_name = options.pop('key_name', None) if fmt == 'toml' else None
    data = READERS[fmt](content, filename=filename, **options)
    if key_name is not None:
        data = data[key_name]
    if isinstance(data, list):
        return BoxList(data, **config)
    if isinstance(data, dict):
        return (config.get('box_class') or Box)(data, **config)
    raise BoxTypeError(f'Expected a mapping or list in {fmt} document')


def box_from_file(file, file_type=None, **kwargs):
    path = Path(file)
    return _load(None, path, file_type or path.suffix, kwargs)


def box_from_string(content, file_type='json', **kwargs):
    return _load(content, None, file_type, kwargs)
