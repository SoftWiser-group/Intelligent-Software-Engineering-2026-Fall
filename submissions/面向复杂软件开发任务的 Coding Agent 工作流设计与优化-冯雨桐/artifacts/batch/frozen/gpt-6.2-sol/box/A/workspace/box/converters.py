"""Format backends shared by Box, BoxList, and the generic loaders."""

import csv
import io
import json
import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

from ._common import BOX_DEFAULTS
from .exceptions import BoxError, BoxTypeError, BoxValueError

try:
    import yaml as _pyyaml
except ImportError:
    _pyyaml = None
try:
    from ruamel.yaml import YAML as _RuamelYAML
except ImportError:
    _RuamelYAML = None
try:
    import tomllib as _toml_reader
except ImportError:
    try:
        import tomli as _toml_reader
    except ImportError:
        _toml_reader = None
try:
    import tomli_w as _toml_writer
except ImportError:
    _toml_writer = None
if _toml_reader is None or _toml_writer is None:
    try:
        import toml as _toml
    except ImportError:
        _toml = None
    _toml_reader = _toml_reader or _toml
    _toml_writer = _toml_writer or _toml
try:
    import msgpack as _msgpack
except ImportError:
    _msgpack = None

yaml_available = _pyyaml is not None or _RuamelYAML is not None
msgpack_available = _msgpack is not None
toml_read_library = _toml_reader.__name__ if _toml_reader else None
toml_write_library = _toml_writer.__name__ if _toml_writer else None
BOX_PARAMETERS = tuple(BOX_DEFAULTS)


def _read(data, filename, encoding, errors, *, binary=False):
    if (data is None) == (filename is None):
        raise BoxValueError('Provide exactly one of data or filename')
    if filename is not None:
        if hasattr(filename, 'read'):
            data = filename.read()
        elif binary:
            data = Path(filename).read_bytes()
        else:
            with open(filename, encoding=encoding, errors=errors, newline='') as stream:
                data = stream.read()
    if binary:
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise BoxTypeError('Expected binary data')
    elif isinstance(data, (bytes, bytearray)):
        data = data.decode(encoding, errors)
    return data


def _write(data, filename, encoding, errors, *, atomic=True):
    if filename is None:
        return data
    if hasattr(filename, 'write'):
        filename.write(data)
        return None
    path = Path(filename)
    binary = isinstance(data, bytes)
    settings = {} if binary else {'encoding': encoding, 'errors': errors, 'newline': ''}
    mode = 'wb' if binary else 'w'
    if not atomic:
        with path.open(mode, **settings) as stream:
            stream.write(data)
        return None
    destination = path.resolve() if path.is_symlink() else path
    try:
        permissions = stat.S_IMODE(destination.stat().st_mode)
    except FileNotFoundError:
        permissions = None
    temporary = None
    try:
        with NamedTemporaryFile(mode, dir=destination.parent, delete=False, **settings) as stream:
            temporary = Path(stream.name).resolve()
            stream.write(data)
            if permissions is not None:
                os.chmod(temporary, permissions)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return None


def _from_json(json_string=None, filename=None, encoding='utf-8', errors='strict', multiline=False, **kwargs):
    source = _read(json_string, filename, encoding, errors)
    if multiline:
        return [json.loads(line, **kwargs) for line in source.splitlines() if line.strip()]
    return json.loads(source, **kwargs)


def _to_json(obj, filename=None, encoding='utf-8', errors='strict', multiline=False, atomic=True, **kwargs):
    if multiline:
        if not isinstance(obj, list):
            raise BoxTypeError('Multiline JSON requires a list')
        kwargs.pop('indent', None)
        data = ''.join(json.dumps(value, **kwargs) + '\n' for value in obj)
    else:
        data = json.dumps(obj, **kwargs)
    return _write(data, filename, encoding, errors, atomic=atomic)


def _from_yaml(yaml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
    if not yaml_available:
        raise BoxError('YAML support requires PyYAML or ruamel.yaml')
    source = _read(yaml_string, filename, encoding, errors)
    if _pyyaml is not None:
        loader = kwargs.pop('Loader', _pyyaml.SafeLoader)
        if loader not in (_pyyaml.SafeLoader, getattr(_pyyaml, 'CSafeLoader', _pyyaml.SafeLoader)):
            raise BoxValueError('Use a safe YAML loader')
        return _pyyaml.load(source, Loader=loader, **kwargs)
    yaml = _RuamelYAML(typ='safe')
    for key, value in kwargs.items():
        setattr(yaml, key, value)
    return yaml.load(source)


def _to_yaml(obj, filename=None, encoding='utf-8', errors='strict', atomic=True, **kwargs):
    if _pyyaml is not None:
        data = _pyyaml.safe_dump(obj, **kwargs)
    elif _RuamelYAML is not None:
        yaml = _RuamelYAML(typ='safe')
        for key, value in kwargs.items():
            setattr(yaml, key, value)
        stream = io.StringIO()
        yaml.dump(obj, stream)
        data = stream.getvalue()
    else:
        raise BoxError('YAML support requires PyYAML or ruamel.yaml')
    return _write(data, filename, encoding, errors, atomic=atomic)


def _from_toml(toml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
    if _toml_reader is None:
        raise BoxError('TOML reading requires tomllib, tomli, or toml')
    return _toml_reader.loads(_read(toml_string, filename, encoding, errors), **kwargs)


def _to_toml(obj, filename=None, encoding='utf-8', errors='strict', atomic=True, **kwargs):
    if _toml_writer is None:
        raise BoxError('TOML writing requires tomli-w or toml')
    return _write(_toml_writer.dumps(obj, **kwargs), filename, encoding, errors, atomic=atomic)


def _from_msgpack(msgpack_bytes=None, filename=None, **kwargs):
    if _msgpack is None:
        raise BoxError('MessagePack support requires msgpack')
    source = _read(msgpack_bytes, filename, None, None, binary=True)
    kwargs.setdefault('raw', False)
    kwargs.setdefault('strict_map_key', False)
    return _msgpack.unpackb(source, **kwargs)


def _to_msgpack(obj, filename=None, atomic=True, **kwargs):
    if _msgpack is None:
        raise BoxError('MessagePack support requires msgpack')
    kwargs.setdefault('use_bin_type', True)
    return _write(_msgpack.packb(obj, **kwargs), filename, None, None, atomic=atomic)


def _from_csv(csv_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
    source = _read(csv_string, filename, encoding, errors)
    return list(csv.DictReader(io.StringIO(source, newline=''), **kwargs))


def _to_csv(obj, filename=None, encoding='utf-8', errors='strict', atomic=True, fieldnames=None, **kwargs):
    if any(not isinstance(row, dict) for row in obj):
        raise BoxTypeError('CSV requires a list of row dictionaries')
    if fieldnames is None:
        fieldnames = list(dict.fromkeys(key for row in obj for key in row))
    stream = io.StringIO(newline='')
    if fieldnames:
        writer = csv.DictWriter(stream, fieldnames, **kwargs)
        writer.writeheader()
        writer.writerows(obj)
    return _write(stream.getvalue(), filename, encoding, errors, atomic=atomic)


def _split_options(kwargs, cls=None):
    keys = (*BOX_PARAMETERS, *getattr(cls, '_option_aliases', ()))
    return {key: kwargs.pop(key) for key in keys if key in kwargs}


class FormatMixin:
    """Public format methods for mapping and sequence containers."""

    @classmethod
    def _from_format(cls, reader, data, filename, kwargs, *, key_name=None):
        config = _split_options(kwargs, cls)
        result = reader(data, filename=filename, **kwargs)
        if key_name is not None:
            if not isinstance(result, dict) or key_name not in result:
                raise BoxValueError(f'Missing TOML list key {key_name!r}')
            result = result[key_name]
        if not isinstance(result, cls._format_root):
            raise BoxTypeError(f'{cls.__name__} requires a {cls._format_root.__name__} document')
        return cls(result, **config)

    def to_json(self, filename=None, encoding='utf-8', errors='strict', **json_kwargs):
        return _to_json(self._format_data(), filename, encoding, errors, **json_kwargs)

    @classmethod
    def from_json(cls, json_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return cls._from_format(_from_json, json_string, filename, dict(kwargs, encoding=encoding, errors=errors))

    def to_yaml(self, filename=None, encoding='utf-8', errors='strict', **yaml_kwargs):
        return _to_yaml(self._format_data(), filename, encoding, errors, **yaml_kwargs)

    @classmethod
    def from_yaml(cls, yaml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return cls._from_format(_from_yaml, yaml_string, filename, dict(kwargs, encoding=encoding, errors=errors))

    def to_toml(self, filename=None, encoding='utf-8', errors='strict', *, key_name=None, **toml_kwargs):
        data = self._format_data()
        if self._format_root is list:
            data = {'list' if key_name is None else key_name: data}
        return _to_toml(data, filename, encoding, errors, **toml_kwargs)

    @classmethod
    def from_toml(cls, toml_string=None, filename=None, encoding='utf-8', errors='strict', *, key_name=None, **kwargs):
        if cls._format_root is list and key_name is None:
            key_name = 'list'
        return cls._from_format(_from_toml, toml_string, filename, dict(kwargs, encoding=encoding, errors=errors), key_name=key_name)

    def to_msgpack(self, filename=None, **msgpack_kwargs):
        return _to_msgpack(self._format_data(), filename, **msgpack_kwargs)

    @classmethod
    def from_msgpack(cls, msgpack_bytes=None, filename=None, **kwargs):
        return cls._from_format(_from_msgpack, msgpack_bytes, filename, kwargs)
