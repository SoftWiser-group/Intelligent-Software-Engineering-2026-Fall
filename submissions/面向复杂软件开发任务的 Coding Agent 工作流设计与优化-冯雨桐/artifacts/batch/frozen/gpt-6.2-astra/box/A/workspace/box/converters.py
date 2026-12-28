"""Safe format codecs and same-directory atomic file replacement."""
import csv
import io
import json
import os
import tempfile
from importlib import import_module
from pathlib import Path

from ._common import BOX_PARAMETERS, plain
from .exceptions import BoxError, BoxTypeError, BoxValueError


def _backend(*names):
    for name in names:
        try:
            return import_module(name)
        except ImportError:
            continue
    return None


_toml_reader = _backend('tomllib', 'tomli', 'toml')
_toml_writer = _backend('tomli_w', 'toml')
toml_read_library = _toml_reader.__name__ if _toml_reader else None
toml_write_library = _toml_writer.__name__ if _toml_writer else None
_yaml = _backend('yaml', 'ruamel.yaml')
yaml_library = _yaml.__name__ if _yaml else None
msgpack = _backend('msgpack')


def _require(backend, name):
    if backend is None:
        raise BoxError(f'Install the optional {name} dependency for this format')
    return backend


def _source(value, filename, encoding='utf-8', errors='strict', binary=False):
    if filename is None:
        if value is None:
            raise BoxValueError('Provide a serialized value or filename')
        return value
    path = Path(filename)
    return path.read_bytes() if binary else path.read_text(encoding, errors)


def _save(value, filename, encoding='utf-8', errors='strict'):
    if filename is None:
        return value
    path = Path(filename)
    data = value.encode(encoding, errors) if isinstance(value, str) else value
    temp = tempfile.NamedTemporaryFile(prefix=f'.{path.name}.', dir=path.parent, delete=False)
    try:
        with temp:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def _to_json(obj, filename=None, encoding='utf-8', errors='strict', multiline=False, **kwargs):
    if multiline:
        text = ''.join(json.dumps(row, **kwargs) + '\n' for row in obj)
    else:
        text = json.dumps(obj, **kwargs)
    return _save(text, filename, encoding, errors)


def _from_json(json_string=None, filename=None, encoding='utf-8', errors='strict', multiline=False, **kwargs):
    data = _source(json_string, filename, encoding, errors)
    if multiline:
        return [json.loads(line, **kwargs) for line in data.splitlines() if line.strip()]
    return json.loads(data, **kwargs)


def _ruamel(kwargs):
    codec = _yaml.YAML(typ='safe')
    for key, value in kwargs.items():
        if not hasattr(codec, key):
            raise BoxTypeError(f'Unknown YAML option {key!r}')
        setattr(codec, key, value)
    return codec


def _to_yaml(obj, filename=None, encoding='utf-8', errors='strict', **kwargs):
    _require(_yaml, 'YAML')
    if yaml_library == 'yaml':
        text = _yaml.safe_dump(plain(obj), **kwargs)
    else:
        buf = io.StringIO()
        _ruamel(kwargs).dump(plain(obj), buf)
        text = buf.getvalue()
    return _save(text, filename, encoding, errors)


def _from_yaml(yaml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
    _require(_yaml, 'YAML')
    text = _source(yaml_string, filename, encoding, errors)
    if yaml_library == 'yaml':
        loader = kwargs.pop('Loader', _yaml.SafeLoader)
        if not issubclass(loader, (_yaml.SafeLoader, getattr(_yaml, 'CSafeLoader', _yaml.SafeLoader))):
            raise BoxValueError('A safe YAML loader is required')
        return _yaml.load(text, Loader=loader, **kwargs)
    return _ruamel(kwargs).load(text)


def _to_toml(obj, filename=None, encoding='utf-8', errors='strict', **kwargs):
    text = _require(_toml_writer, 'TOML writer').dumps(plain(obj), **kwargs)
    return _save(text, filename, encoding, errors)


def _from_toml(toml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
    text = _source(toml_string, filename, encoding, errors)
    if isinstance(text, bytes):
        text = text.decode(encoding, errors)
    return _require(_toml_reader, 'TOML reader').loads(text, **kwargs)


def _to_msgpack(obj, filename=None, **kwargs):
    kwargs.setdefault('use_bin_type', True)
    return _save(_require(msgpack, 'msgpack').packb(plain(obj), **kwargs), filename)


def _from_msgpack(msgpack_bytes=None, filename=None, **kwargs):
    kwargs.setdefault('raw', False)
    kwargs.setdefault('strict_map_key', False)
    data = _source(msgpack_bytes, filename, binary=True)
    return _require(msgpack, 'msgpack').unpackb(data, **kwargs)


def _to_csv(obj, filename=None, encoding='utf-8', errors='strict', **kwargs):
    buf = io.StringIO(newline='')
    fields = kwargs.pop('fieldnames', list(obj[0]) if obj else [])
    writer = csv.DictWriter(buf, fields, **kwargs)
    writer.writeheader()
    writer.writerows(obj)
    return _save(buf.getvalue(), filename, encoding, errors)


def _from_csv(csv_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
    text = _source(csv_string, filename, encoding, errors)
    return list(csv.DictReader(io.StringIO(text, newline=''), **kwargs))


READERS = dict(json=_from_json, yaml=_from_yaml, toml=_from_toml, msgpack=_from_msgpack, csv=_from_csv)


def decode(fmt, source, filename, kwargs):
    config = {k: kwargs.pop(k) for k in BOX_PARAMETERS if k in kwargs}
    try:
        return READERS[fmt](source, filename=filename, **kwargs), config
    except (BoxError, OSError):
        raise
    except Exception as err:
        raise BoxValueError(f'Invalid {fmt} input: {err}') from err


class Formats:
    @classmethod
    def _read_format(cls, fmt, source, filename, kwargs):
        is_list = issubclass(cls, list)
        key_name = kwargs.pop('key_name', 'box_list') if fmt == 'toml' and is_list else None
        data, config = decode(fmt, source, filename, kwargs)
        if key_name is not None:
            if key_name not in data:
                raise BoxValueError(f'Missing TOML list {key_name!r}')
            data = data[key_name]
        if not isinstance(data, list if is_list else dict):
            raise BoxTypeError(f'{fmt} document has the wrong root type for {cls.__name__}')
        return cls(data, **config)

    def to_json(self, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return _to_json(plain(self), filename, encoding, errors, **kwargs)

    @classmethod
    def from_json(cls, json_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return cls._read_format('json', json_string, filename, dict(kwargs, encoding=encoding, errors=errors))

    def to_yaml(self, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return _to_yaml(self, filename, encoding, errors, **kwargs)

    @classmethod
    def from_yaml(cls, yaml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return cls._read_format('yaml', yaml_string, filename, dict(kwargs, encoding=encoding, errors=errors))

    def to_toml(self, filename=None, encoding='utf-8', errors='strict', **kwargs):
        data = self
        if isinstance(self, list):
            data = {kwargs.pop('key_name', 'box_list'): self}
        return _to_toml(data, filename, encoding, errors, **kwargs)

    @classmethod
    def from_toml(cls, toml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return cls._read_format('toml', toml_string, filename, dict(kwargs, encoding=encoding, errors=errors))

    def to_msgpack(self, filename=None, **kwargs):
        return _to_msgpack(self, filename, **kwargs)

    @classmethod
    def from_msgpack(cls, msgpack_bytes=None, filename=None, **kwargs):
        return cls._read_format('msgpack', msgpack_bytes, filename, kwargs)
