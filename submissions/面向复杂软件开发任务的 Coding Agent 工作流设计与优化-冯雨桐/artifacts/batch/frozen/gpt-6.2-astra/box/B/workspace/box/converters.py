"""Format codecs and atomic file IO. Core containers require no third-party codec."""

import csv
import io
import json
import os
from importlib import import_module
from pathlib import Path
from tempfile import NamedTemporaryFile

from ._core import native
from .exceptions import BoxError, BoxTypeError, BoxValueError

BOX_PARAMETERS = frozenset('default_box default_box_attr default_box_none_transform '
                           'default_box_create_on_get frozen_box camel_killer_box conversion_box '
                           'modify_tuples_box box_safe_prefix box_duplicates box_intact_types '
                           'box_recast box_dots box_class box_namespace'.split())


def _available(*names):
    for name in names:
        try:
            return import_module(name)
        except ImportError:
            continue
    return None


toml_read_library = _available('tomllib', 'tomli', 'toml')
toml_write_library = _available('tomli_w', 'toml')


def _required(module, format_name):
    if module is None:
        raise BoxError(f'Install box[{format_name}] for {format_name} support')
    return module


def _source(data, filename, encoding, errors, binary=False):
    if (data is None) == (filename is None):
        raise BoxValueError('Specify exactly one of data or filename')
    if filename is not None:
        data = Path(filename).read_bytes()
    if isinstance(data, bytes) and not binary:
        return data.decode(encoding, errors)
    return data


def _save(payload, filename, encoding, errors):
    if filename is None:
        return payload
    target = Path(filename)
    raw = payload.encode(encoding, errors) if isinstance(payload, str) else payload
    # Stage on the same filesystem so replacement is atomic.
    temp = NamedTemporaryFile(dir=target.parent, prefix=f'.{target.name}.', delete=False)
    try:
        with temp:
            temp.write(raw)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, target)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def _to_json(obj, filename=None, encoding='utf-8', errors='strict', multiline=False, **kwargs):
    data = native(obj)
    if multiline:
        if not isinstance(data, list):
            raise BoxTypeError('Multiline JSON requires a list')
        if kwargs.get('indent') is not None:
            raise BoxValueError('Multiline JSON stores one compact record per line')
        text = ''.join(json.dumps(item, **kwargs) + '\n' for item in data)
    else:
        text = json.dumps(data, **kwargs)
    return _save(text, filename, encoding, errors)


def _from_json(json_string=None, filename=None, encoding='utf-8', errors='strict', multiline=False, **kwargs):
    text = _source(json_string, filename, encoding, errors)
    if multiline:
        return [json.loads(line, **kwargs) for line in text.splitlines() if line.strip()]
    return json.loads(text, **kwargs)


def _yaml_engine(options):
    module = _required(_available('ruamel.yaml'), 'yaml')
    engine = module.YAML(typ='safe')
    for name, value in options.items():
        if not hasattr(engine, name):
            raise BoxValueError(f'Unknown YAML option {name!r}')
        setattr(engine, name, value)
    return engine


def _to_yaml(obj, filename=None, encoding='utf-8', errors='strict', **kwargs):
    yaml = _available('yaml')
    if yaml is not None:
        text = yaml.safe_dump(native(obj), **kwargs)
    else:
        stream = io.StringIO()
        _yaml_engine(kwargs).dump(native(obj), stream)
        text = stream.getvalue()
    return _save(text, filename, encoding, errors)


def _from_yaml(yaml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
    text = _source(yaml_string, filename, encoding, errors)
    yaml = _available('yaml')
    if yaml is None:
        return _yaml_engine(kwargs).load(text)
    return yaml.safe_load(text, **kwargs)


def _to_toml(obj, filename=None, encoding='utf-8', errors='strict', **kwargs):
    text = _required(toml_write_library, 'toml').dumps(native(obj), **kwargs)
    return _save(text, filename, encoding, errors)


def _from_toml(toml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
    text = _source(toml_string, filename, encoding, errors)
    return _required(toml_read_library, 'toml').loads(text, **kwargs)


def _to_msgpack(obj, filename=None, **kwargs):
    packer = _required(_available('msgpack'), 'msgpack')
    kwargs.setdefault('use_bin_type', True)
    return _save(packer.packb(native(obj), **kwargs), filename, None, None)


def _from_msgpack(msgpack_bytes=None, filename=None, **kwargs):
    data = _source(msgpack_bytes, filename, None, None, binary=True)
    kwargs.setdefault('raw', False)
    kwargs.setdefault('strict_map_key', False)
    return _required(_available('msgpack'), 'msgpack').unpackb(data, **kwargs)


def _to_csv(rows, filename=None, encoding='utf-8', errors='strict', **kwargs):
    stream = io.StringIO(newline='')
    fields = kwargs.pop('fieldnames', None)
    if fields is None:
        fields = list(dict.fromkeys(key for row in rows for key in row.keys()))
    writer = csv.DictWriter(stream, fieldnames=fields, **kwargs)
    writer.writeheader()
    writer.writerows(rows)
    return _save(stream.getvalue(), filename, encoding, errors)


def _from_csv(csv_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
    text = _source(csv_string, filename, encoding, errors)
    return list(csv.DictReader(io.StringIO(text, newline=''), **kwargs))


def split_options(kwargs):
    return {key: kwargs.pop(key) for key in BOX_PARAMETERS.intersection(kwargs)}


READERS = {'json': _from_json, 'yaml': _from_yaml, 'toml': _from_toml,
           'msgpack': _from_msgpack, 'csv': _from_csv}


def load_container(cls, fmt, source, filename, kwargs):
    options = split_options(kwargs)
    as_list = issubclass(cls, list)
    key_name = kwargs.pop('key_name', 'box_list') if as_list and fmt == 'toml' else None
    data = READERS[fmt](source, filename=filename, **kwargs)
    if key_name is not None:
        if key_name not in data:
            raise BoxValueError(f'Missing TOML list key {key_name!r}')
        data = data[key_name]
    required = list if as_list else dict
    if not isinstance(data, required):
        raise BoxTypeError(f'{cls.__name__} requires a {required.__name__} root in {fmt}')
    return cls(data, **options)


def _empty_container(cls):
    return cls.__new__(cls)


class FormatMixin:
    def __reduce_ex__(self, protocol):
        # Restore stored values directly: user-defined recasts may be non-idempotent.
        values = dict(self) if isinstance(self, dict) else list(self)
        return _empty_container, (type(self),), (vars(self).copy(), values)

    def __setstate__(self, state):
        attrs, values = state
        vars(self).update(attrs)
        if isinstance(self, dict):
            dict.update(self, values)
        else:
            list.extend(self, values)
    def to_json(self, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return _to_json(self, filename, encoding, errors, **kwargs)

    @classmethod
    def from_json(cls, json_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return load_container(cls, 'json', json_string, filename, dict(kwargs, encoding=encoding, errors=errors))

    def to_yaml(self, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return _to_yaml(self, filename, encoding, errors, **kwargs)

    @classmethod
    def from_yaml(cls, yaml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return load_container(cls, 'yaml', yaml_string, filename, dict(kwargs, encoding=encoding, errors=errors))

    def to_toml(self, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return _to_toml(self, filename, encoding, errors, **kwargs)

    @classmethod
    def from_toml(cls, toml_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return load_container(cls, 'toml', toml_string, filename, dict(kwargs, encoding=encoding, errors=errors))

    def to_msgpack(self, filename=None, **kwargs):
        return _to_msgpack(self, filename, **kwargs)

    @classmethod
    def from_msgpack(cls, msgpack_bytes=None, filename=None, **kwargs):
        return load_container(cls, 'msgpack', msgpack_bytes, filename, kwargs)
