"""Recursive dictionary with attribute access and configurable key conversion."""
import re
import warnings
from collections.abc import Mapping
from copy import deepcopy
from keyword import iskeyword
from reprlib import recursive_repr

from ._common import (BOX_PARAMETERS, Container, NO_DEFAULT, boolean, dotted_items, dotted_paths,
                      options, plain, traverse)
from .converters import Formats
from .exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning


_FIRST_CAP = re.compile(r'(.)([A-Z][a-z]+)')
_NEXT_CAP = re.compile(r'([a-z0-9])([A-Z])')


def _camel_killer(name):
    return _NEXT_CAP.sub(r'\1_\2', _FIRST_CAP.sub(r'\1_\2', name)).lower()


def _get_dot_paths(bx, current=''):
    yield from dotted_paths(bx, current)


def _recursive_tuples(iterable, box_class=None, **kwargs):
    owner = (box_class or Box)(**dict(kwargs, modify_tuples_box=True))
    return owner._convert(tuple(iterable))


class Box(Container, Formats, dict):
    """A dict whose nested mappings and lists inherit the parent's options."""

    def __init__(self, *args, default_box=False, default_box_attr=NO_DEFAULT,
                 default_box_none_transform=True, default_box_create_on_get=True,
                 frozen_box=False, camel_killer_box=False, conversion_box=True,
                 modify_tuples_box=False, box_safe_prefix='x', box_duplicates='ignore',
                 box_intact_types=(), box_recast=None, box_dots=False,
                 box_class=None, box_namespace=(), maxsize=0, typed=False, **kwargs):
        params = locals()
        config = {key: params[key] for key in BOX_PARAMETERS}
        config['box_class'] = box_class or type(self)
        config['box_intact_types'] = tuple(box_intact_types)
        config['box_namespace'] = tuple(box_namespace)
        config['__safe_keys'] = {}
        if box_duplicates not in ('ignore', 'error', 'warn'):
            raise BoxValueError('box_duplicates must be ignore, error, or warn')
        if len(args) > 1:
            raise BoxTypeError('Box accepts at most one positional argument')
        if '_box_config' in vars(self):
            self._check_mutable()
            dict.clear(self)
        object.__setattr__(self, '_box_config', config)
        if args:
            source = args[0]
            if not isinstance(source, Mapping):
                try:
                    source = dict(source)
                except (TypeError, ValueError) as err:
                    raise BoxValueError('Expected a mapping or iterable of key/value pairs') from err
            self._load(source, {id(source): self})
        self._load(kwargs, {})

    def _load(self, mapping, memo):
        for key, value in mapping.items():
            self._store(self._normalize(key), value, memo)

    def _normalize(self, key):
        if self._box_config['camel_killer_box'] and isinstance(key, str):
            return _camel_killer(key)
        return key

    def _safe_attr(self, attr):
        if isinstance(attr, tuple):
            attr = '_'.join(map(str, attr))
        attr = attr.decode('utf-8', 'ignore') if isinstance(attr, bytes) else str(attr)
        attr = self._normalize(attr)
        if attr.isidentifier() and not iskeyword(attr):
            return attr
        prefix = self._box_config['box_safe_prefix']
        if not any(c.isidentifier() for c in attr):
            attr = prefix + attr
        out = []
        last_safe = -1
        for i, char in enumerate(attr):
            if ('x' + char).isidentifier():
                out.append(char)
                last_safe = i
            elif out and last_safe == i - 1:
                out.append('_')
        result = ''.join(out)[:last_safe + 1]
        if iskeyword(result) or (result and result[0].isdigit()):
            return prefix + result
        return result or prefix

    def _store(self, key, value, memo, converted=False):
        config = self._box_config
        safe = self._safe_attr(key) if config['conversion_box'] else None
        aliases = config['__safe_keys']
        policy = config['box_duplicates']
        if safe in aliases and aliases[safe] != key and policy != 'ignore':
            message = f'Keys {aliases[safe]!r} and {key!r} both convert to {safe!r}'
            if policy == 'error':
                raise BoxError(message)
            warnings.warn(message, BoxWarning, stacklevel=3)
        if not converted:
            recast = config['box_recast'] or {}
            if key in recast:
                try:
                    cast = recast[key]
                    value = boolean(value) if cast is bool else cast(value)
                except (TypeError, ValueError) as err:
                    raise BoxTypeError(f'Cannot convert value for {key!r}: {err}') from err
            value = self._convert(value, key, memo)
        dict.__setitem__(self, key, value)
        if safe is not None:
            aliases[safe] = key

    def _default(self, key):
        cfg = self._box_config
        template = cfg['default_box_attr']
        if template is NO_DEFAULT:
            template = {}
        raw = template() if callable(template) else deepcopy(template)
        value = self._convert(raw, key)
        if cfg['default_box_create_on_get'] and not cfg['frozen_box']:
            self._check_mutable()
            self._store(key, value, {}, converted=True)
        elif isinstance(value, Container) and not cfg['frozen_box']:
            value._box_config['_pending'] = (self, key)
        return value

    def _parts(self, key):
        if (self._box_config['box_dots'] and isinstance(key, str) and
                ('.' in key or '[' in key) and not dict.__contains__(self, key)):
            parts = self._parse_path(key)
            if len(parts) > 1:
                return parts
        return None

    def __getitem__(self, key, _ignore_default=False):
        key = self._normalize(key)
        try:
            value = dict.__getitem__(self, key)
        except KeyError:
            parts = self._parts(key)
            if parts:
                try:
                    return traverse(self, parts)
                except (IndexError, TypeError, KeyError) as err:
                    raise BoxKeyError(key) from err
            if _ignore_default or not self._box_config['default_box']:
                raise BoxKeyError(key) from None
            return self._default(key)
        if value is None and self._box_config['default_box'] and self._box_config['default_box_none_transform']:
            return self._default(key)
        return value

    def __getattr__(self, key):
        if key == '_box_config' or key.startswith('__') and key.endswith('__'):
            raise BoxKeyError(key)
        try:
            return self.__getitem__(key, _ignore_default=True)
        except KeyError:
            cfg = self._box_config
            if cfg['conversion_box']:
                aliases = cfg['__safe_keys']
                safe = self._safe_attr(key)
                if safe in aliases:
                    return self[aliases[safe]]
            if cfg['default_box'] and not (key.startswith('_') and key.endswith('_')):
                return self._default(self._normalize(key))
            raise BoxKeyError(key) from None

    def __setitem__(self, key, value):
        self._check_mutable()
        key = self._normalize(key)
        parts = self._parts(key)
        if parts:
            parent, leaf = self._parent(parts)
            parent[leaf] = value
        else:
            self._store(key, value, {id(self): self})

    def _parent(self, parts):
        node = self
        for i, key in enumerate(parts[:-1]):
            if self._box_config['default_box'] and isinstance(node, dict) and key not in node:
                node[key] = [] if isinstance(parts[i+1], int) else {}
            node = node[key]
        return node, parts[-1]

    def _attr_key(self, key):
        if hasattr(type(self), key) or key == '_box_config':
            raise BoxKeyError(f'{key!r} is reserved; use item notation')
        key = self._normalize(key)
        if self._box_config['conversion_box'] and not dict.__contains__(self, key):
            return self._box_config['__safe_keys'].get(self._safe_attr(key), key)
        return key

    def __setattr__(self, key, value):
        self[self._attr_key(key)] = value

    def __delattr__(self, key):
        del self[self._attr_key(key)]

    def __delitem__(self, key):
        self._check_mutable()
        key = self._normalize(key)
        parts = self._parts(key)
        if parts:
            del traverse(self, parts[:-1])[parts[-1]]
            return
        try:
            dict.__delitem__(self, key)
        except KeyError as err:
            raise BoxKeyError(key) from err
        if self._box_config['conversion_box']:
            safe = self._safe_attr(key)
            aliases = self._box_config['__safe_keys']
            if aliases.get(safe) == key:
                aliases.pop(safe, None)
                for other in reversed(self):
                    if self._safe_attr(other) == safe:
                        aliases[safe] = other
                        break

    def __dir__(self):
        return sorted(set(super().__dir__()) | set(self._box_config['__safe_keys']) |
                      {key for key in self if isinstance(key, str) and key.isidentifier()})

    def keys(self, dotted=False):
        return list(_get_dot_paths(self)) if dotted else dict.keys(self)

    def items(self, dotted=False):
        if dotted:
            return list(dotted_items(self))
        return dict.items(self)

    def __contains__(self, key):
        key = self._normalize(key)
        if dict.__contains__(self, key):
            return True
        try:
            parts = self._parts(key)
            if not parts:
                return False
            node = self
            for part in parts:
                if isinstance(node, dict):
                    node = dict.__getitem__(node, part)
                elif isinstance(node, list):
                    node = list.__getitem__(node, part)
                else:
                    node = node[part]
            return True
        except (TypeError, KeyError, IndexError):
            return False

    def get(self, key, default=None):
        return self[key] if key in self else default

    def setdefault(self, key, default=None):
        if key not in self:
            self[key] = default
        return self[key]

    def pop(self, key, default=NO_DEFAULT):
        self._check_mutable()
        if key not in self:
            if default is NO_DEFAULT:
                raise BoxKeyError(key)
            return default
        value = self[key]
        del self[key]
        return value

    def popitem(self):
        self._check_mutable()
        if not self:
            raise BoxKeyError('popitem(): empty Box')
        key = next(reversed(self))
        return key, self.pop(key)

    def clear(self):
        self._check_mutable()
        dict.clear(self)
        self._box_config['__safe_keys'].clear()

    def update(self, *args, **kwargs):
        self._check_mutable()
        for key, value in dict(*args, **kwargs).items():
            self[key] = value

    def merge_update(self, *args, box_merge_lists=None, **kwargs):
        self._check_mutable()
        if box_merge_lists not in (None, 'extend', 'unique', 'replace'):
            raise BoxValueError('Unknown list merge mode')
        for key, value in dict(*args, **kwargs).items():
            current = self.get(key)
            if isinstance(current, Box) and isinstance(value, Mapping):
                current.merge_update(value, box_merge_lists=box_merge_lists)
            elif isinstance(current, list) and isinstance(value, list) and box_merge_lists == 'extend':
                current.extend(value)
            elif isinstance(current, list) and isinstance(value, list) and box_merge_lists == 'unique':
                for item in value:
                    if item not in current:
                        current.append(item)
            else:
                self[key] = value

    def _combine(self, other, operation, reverse=False):
        if not isinstance(other, Mapping):
            return NotImplemented
        left, right = (other, self) if reverse else (self, other)
        cfg = options(self._box_config)
        result = type(self)(left, **dict(cfg, frozen_box=False))
        operation(result, right)
        return type(self)(result, **cfg) if cfg['frozen_box'] else result

    def __add__(self, other):
        return self._combine(other, Box.merge_update)

    def __radd__(self, other):
        return self._combine(other, Box.merge_update, True)

    def __iadd__(self, other):
        self.merge_update(other)
        return self

    def __or__(self, other):
        return self._combine(other, Box.update)

    def __ror__(self, other):
        return self._combine(other, Box.update, True)

    def __ior__(self, other):
        self.update(other)
        return self

    def __isub__(self, other):
        self._check_mutable()
        for key in tuple(other):
            self.pop(key, None)
        return self

    def __sub__(self, other):
        return self._combine(other, Box.__isub__)

    def to_dict(self):
        return plain(self)

    def __hash__(self):
        if not self._box_config['frozen_box']:
            raise BoxTypeError('Only frozen Boxes are hashable')
        return hash(frozenset(self.items()))

    @recursive_repr()
    def __repr__(self):
        return f'{type(self).__name__}({dict.__repr__(self)})'

    def __str__(self):
        return dict.__repr__(self.to_dict())
