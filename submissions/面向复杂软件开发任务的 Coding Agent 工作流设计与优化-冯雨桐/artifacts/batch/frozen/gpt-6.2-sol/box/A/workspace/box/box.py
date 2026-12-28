"""A dict with recursive conversion, safe attributes, and optional paths."""

import re
import warnings
from collections.abc import Mapping
from copy import deepcopy
from functools import lru_cache
from keyword import iskeyword

from ._common import (
    BOX_DEFAULTS, MISSING, NO_DEFAULT, as_bool, convert, dot_items, dot_paths, options,
    parse_path, path_get, path_parent, plain,
)
from .converters import FormatMixin
from .exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning


@lru_cache(maxsize=1024)
def _camel_killer(name):
    """Convert camelCase and PascalCase words to lowercase snake_case."""
    name = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2', name)
    return re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', name).lower()


def _get_dot_paths(bx, current=''):
    yield from dot_paths(bx, current)


def _recursive_tuples(value, box_class=None, **kwargs):
    """Box mappings and lists contained in a tuple, including nested tuples."""
    config = {**BOX_DEFAULTS, **kwargs, 'modify_tuples_box': True}
    if box_class is not None:
        config['box_class'] = box_class
    return convert(value, config, box_class or Box, '')


def _new_box(cls):
    return dict.__new__(cls)


class Box(FormatMixin, dict):
    """Dictionary whose entries can also be accessed as attributes."""

    _format_root = dict

    def __init__(self, *args, default_box=False, default_box_attr=NO_DEFAULT,
                 default_box_none_transform=True, default_box_create_on_get=True,
                 frozen_box=False, camel_killer_box=False, conversion_box=True,
                 modify_tuples_box=False, box_safe_prefix='x', box_duplicates='ignore',
                 box_intact_types=(), box_recast=None, box_dots=False,
                 box_class=None, box_namespace=(), **kwargs):
        if len(args) > 1:
            raise BoxTypeError(f'Box expected at most 1 argument, got {len(args)}')
        local = locals()
        config = {key: local[key] for key in BOX_DEFAULTS}
        if config['box_duplicates'] not in ('ignore', 'warn', 'error'):
            raise BoxValueError('box_duplicates must be ignore, warn, or error')
        if box_class is not None and (not isinstance(box_class, type) or not issubclass(box_class, Box)):
            raise BoxTypeError('box_class must be a Box subclass')
        if isinstance(box_intact_types, type):
            config['box_intact_types'] = (box_intact_types,)
        else:
            config['box_intact_types'] = tuple(box_intact_types)
        config['box_namespace'] = (box_namespace,) if isinstance(box_namespace, str) else tuple(box_namespace)
        config['box_recast'] = dict(box_recast) if box_recast is not None else None
        if hasattr(self, '_box_config'):
            self._check_mutable()
            config = options(self._box_config)
        self._initialize(args[0] if args else {}, config, {}, kwargs)

    def _initialize(self, source, config, memo, kwargs=None):
        if not hasattr(self, '_box_config'):
            object.__setattr__(self, '_box_config', {**config, '__safe_keys': {}})
        memo[id(source)] = (source, self)
        entries = source.items() if isinstance(source, Mapping) else dict(source).items()
        for key, value in entries:
            self._store(self._normalize(key), value, memo=memo)
        if kwargs:
            for key, value in kwargs.items():
                self._store(self._normalize(key), value, memo=memo)

    def _check_mutable(self):
        if self._box_config['frozen_box']:
            raise BoxError('Box is frozen')

    def _normalize(self, key):
        if isinstance(key, str) and self._box_config['camel_killer_box']:
            return _camel_killer(key)
        return key

    def _safe_attr(self, attr):
        """Convert a key into an attribute name using the configured prefix."""
        if isinstance(attr, str) and attr.isidentifier() and not iskeyword(attr):
            return attr
        if isinstance(attr, tuple):
            attr = '_'.join(map(str, attr))
        attr = attr.decode('utf-8', 'ignore') if isinstance(attr, bytes) else str(attr)
        attr = self._normalize(attr)
        if attr.isidentifier() and not iskeyword(attr):
            return attr
        prefix = self._box_config['box_safe_prefix']
        if not any(character.isidentifier() for character in attr):
            attr = f'{prefix}{attr}'
            if attr.isidentifier() and not iskeyword(attr):
                return attr
        output = []
        last_safe = 0
        for index, character in enumerate(attr):
            if f'x{character}'.isidentifier():
                last_safe = index
                output.append(character)
            elif output and last_safe == index - 1:
                output.append('_')
        name = ''.join(output)[:last_safe + 1]
        if name and (not name.isidentifier() or iskeyword(name)):
            return f'{prefix}{name}'
        return name

    def _register(self, key, *, check=True):
        config = self._box_config
        if not config['conversion_box']:
            return
        alias = self._safe_attr(key)
        if not alias:
            return
        aliases = config['__safe_keys']
        if check and alias in aliases and aliases[alias] != key:
            policy = config['box_duplicates']
            if policy != 'ignore':
                message = f'Keys {aliases[alias]!r} and {key!r} both map to {alias!r}'
                if policy == 'error':
                    raise BoxValueError(message)
                warnings.warn(message, BoxWarning, stacklevel=4)
        aliases[alias] = key

    def _store(self, key, value, *, memo=None, converted=False):
        if not converted:
            config = self._box_config
            recast = config['box_recast']
            if recast and key in recast:
                try:
                    cast = recast[key]
                    value = as_bool(value) if cast is bool and isinstance(value, str) else cast(value)
                except (TypeError, ValueError, OverflowError) as exc:
                    raise BoxTypeError(f'Cannot convert {key!r}: {exc}') from exc
            value = convert(value, config, type(self), key, memo)
        if not dict.__contains__(self, key):
            self._register(key)
        dict.__setitem__(self, key, value)

    def _remove(self, key):
        dict.__delitem__(self, key)
        if self._box_config['conversion_box']:
            aliases = self._box_config['__safe_keys']
            alias = self._safe_attr(key)
            if aliases.get(alias, MISSING) == key:
                aliases.pop(alias)
                for candidate in reversed(self):
                    if self._safe_attr(candidate) == alias:
                        aliases[alias] = candidate
                        break

    def _make_default(self, key, *, force_store=False):
        config = self._box_config
        factory = config['default_box_attr']
        cls = config['box_class'] or type(self)
        if factory is NO_DEFAULT or (isinstance(factory, type) and issubclass(factory, Box)):
            child_cls = cls if factory is NO_DEFAULT else factory
            value = child_cls(**options(config, box_class=child_cls,
                                        box_namespace=(*config['box_namespace'], key)))
        else:
            value = factory() if callable(factory) else deepcopy(factory)
            value = convert(value, config, type(self), key)
        if (config['default_box_create_on_get'] or force_store) and not config['frozen_box']:
            self._store(key, value, converted=True)
        return value

    def _get_direct(self, key, *, use_default=True):
        key = self._normalize(key)
        config = self._box_config
        if dict.__contains__(self, key):
            value = dict.__getitem__(self, key)
            if value is not None or not (use_default and config['default_box'] and config['default_box_none_transform']):
                return value
        if use_default and config['default_box']:
            return self._make_default(key)
        raise BoxKeyError(key)

    def _is_path(self, key):
        return self._box_config['box_dots'] and isinstance(key, str) and ('.' in key or '[' in key)

    def __getitem__(self, key, _ignore_default=False):
        normalized = self._normalize(key)
        if not dict.__contains__(self, normalized) and self._is_path(key):
            try:
                return path_get(self, parse_path(key), use_default=not _ignore_default)
            except (KeyError, IndexError, TypeError) as exc:
                raise BoxKeyError(key) from exc
        return self._get_direct(normalized, use_default=not _ignore_default)

    def _attribute_key(self, name):
        name = self._normalize(name)
        if not dict.__contains__(self, name) and self._box_config['conversion_box']:
            return self._box_config['__safe_keys'].get(self._safe_attr(name), name)
        return name

    def __getattr__(self, name):
        config = object.__getattribute__(self, '__dict__').get('_box_config')
        if config is None or (name.startswith('__') and name.endswith('__')):
            raise BoxKeyError(name)
        return self[self._attribute_key(name)]

    def __setitem__(self, key, value):
        self._check_mutable()
        normalized = self._normalize(key)
        if self._is_path(key) and not dict.__contains__(self, normalized):
            try:
                parts = parse_path(key)
            except BoxKeyError:
                parts = ()
            if len(parts) > 1:
                from .box_list import BoxList

                create = self._box_config['default_box']
                try:
                    parent, last = path_parent(self, parts, create=create)
                    if isinstance(parent, Box):
                        parent._check_mutable()
                        parent._store(parent._normalize(last), value)
                    elif isinstance(parent, BoxList) and isinstance(last, int):
                        parent._check_mutable()
                        parent._assign_index(last, value, extend=create)
                    else:
                        parent[last] = value
                except (KeyError, IndexError, TypeError) as exc:
                    if isinstance(exc, BoxError) and not isinstance(exc, BoxKeyError):
                        raise
                    raise BoxKeyError(key) from exc
                return
        self._store(normalized, value)

    def __setattr__(self, name, value):
        self._check_mutable()
        if name == '_box_config' or any(name in cls.__dict__ for cls in type(self).__mro__):
            raise BoxKeyError(name)
        self[self._attribute_key(name)] = value

    def __delitem__(self, key):
        self._check_mutable()
        normalized = self._normalize(key)
        try:
            if self._is_path(key) and not dict.__contains__(self, normalized):
                parent, last = path_parent(self, parse_path(key))
                if parent is not self:
                    del parent[last]
                    return
            self._remove(normalized)
        except (KeyError, IndexError, TypeError) as exc:
            raise BoxKeyError(key) from exc

    def __delattr__(self, name):
        self._check_mutable()
        if name == '_box_config' or any(name in cls.__dict__ for cls in type(self).__mro__):
            raise BoxKeyError(name)
        del self[self._attribute_key(name)]

    def __contains__(self, key):
        try:
            self.__getitem__(key, _ignore_default=True)
        except BoxKeyError:
            return False
        return True

    def __dir__(self):
        direct = (key for key in self if isinstance(key, str) and key.isidentifier())
        return sorted(set(super().__dir__()).union(direct, self._box_config['__safe_keys']))

    def __repr__(self):
        return f'{type(self).__name__}({dict.__repr__(self)})'

    def __str__(self):
        return dict.__repr__(self)

    def keys(self, dotted=False):
        return list(_get_dot_paths(self)) if dotted else dict.keys(self)

    def items(self, dotted=False):
        return list(dot_items(self)) if dotted else dict.items(self)

    def get(self, key, default=None):
        try:
            return self.__getitem__(key, _ignore_default=True)
        except BoxKeyError:
            return default

    def setdefault(self, key, default=None):
        value = self.get(key, MISSING)
        if value is MISSING:
            self[key] = default
            return self.__getitem__(key, _ignore_default=True)
        return value

    def pop(self, key, default=MISSING):
        self._check_mutable()
        value = self.get(key, MISSING)
        if value is MISSING:
            if default is MISSING:
                raise BoxKeyError(key)
            return default
        del self[key]
        return value

    def popitem(self):
        self._check_mutable()
        if not self:
            raise BoxKeyError('popitem(): Box is empty')
        key = next(reversed(self))
        value = dict.__getitem__(self, key)
        self._remove(key)
        return key, value

    def clear(self):
        self._check_mutable()
        dict.clear(self)
        self._box_config['__safe_keys'].clear()

    def update(self, *args, **kwargs):
        self._check_mutable()
        if len(args) > 1:
            raise BoxTypeError(f'update expected at most 1 argument, got {len(args)}')
        source = args[0] if args else {}
        entries = source.items() if isinstance(source, Mapping) else dict(source).items()
        for key, value in entries:
            self[key] = value
        for key, value in kwargs.items():
            self[key] = value

    @classmethod
    def fromkeys(cls, iterable, value=None):
        return cls((key, value) for key in iterable)

    def to_dict(self):
        """Export recursively to plain dictionaries and lists."""
        return plain(self)

    def _format_data(self):
        return self.to_dict()

    def copy(self):
        copy = _new_box(type(self))
        copy.__setstate__(self.__getstate__())
        return copy

    __copy__ = copy

    def __getstate__(self):
        return options(self._box_config), list(dict.items(self))

    def __setstate__(self, state):
        config, entries = state
        object.__setattr__(self, '_box_config', {**config, '__safe_keys': {}})
        for key, value in entries:
            self._register(key, check=False)
            dict.__setitem__(self, key, value)

    def __reduce_ex__(self, protocol):
        return _new_box, (type(self),), self.__getstate__()

    def __hash__(self):
        if not self._box_config['frozen_box']:
            raise BoxTypeError('unhashable type: mutable Box')
        return hash(frozenset(dict.items(self)))

    @staticmethod
    def _merge_mode(mode):
        if mode not in ('replace', 'extend', 'unique'):
            raise BoxValueError('box_merge_lists must be replace, extend, or unique')
        return mode

    def _merge(self, other, mode, *, copy_children):
        source = other.items() if isinstance(other, Mapping) else dict(other).items()
        for key, value in source:
            key = self._normalize(key)
            current = dict.get(self, key, MISSING)
            if isinstance(current, Box) and isinstance(value, Mapping):
                if copy_children:
                    current = current.copy()
                    current._merge(value, mode, copy_children=True)
                    self._store(key, current, converted=True)
                else:
                    current._check_mutable()
                    current._merge(value, mode, copy_children=False)
            elif mode != 'replace' and isinstance(current, list) and isinstance(value, (list, tuple)):
                merged = list(current)
                for item in value:
                    if mode == 'extend' or item not in merged:
                        merged.append(item)
                self._store(key, merged)
            else:
                self._store(key, value)

    def merge_update(self, *args, box_merge_lists='replace', **kwargs):
        """Merge mappings recursively, with replace, extend, or unique lists."""
        self._check_mutable()
        mode = self._merge_mode(box_merge_lists)
        for other in args:
            self._merge(other, mode, copy_children=False)
        self._merge(kwargs, mode, copy_children=False)

    def __add__(self, other):
        if not isinstance(other, Mapping):
            return NotImplemented
        result = self.copy()
        result._merge(other, 'replace', copy_children=True)
        return result

    def __radd__(self, other):
        if not isinstance(other, Mapping):
            return NotImplemented
        result = type(self)(other, **options(self._box_config))
        result._merge(self, 'replace', copy_children=True)
        return result

    def __iadd__(self, other):
        self.merge_update(other)
        return self

    def __sub__(self, other):
        if not hasattr(other, '__iter__'):
            return NotImplemented
        result = self.copy()
        result._subtract(other)
        return result

    def _subtract(self, other):
        for key in other:
            normalized = self._normalize(key)
            if dict.__contains__(self, normalized):
                self._remove(normalized)

    def __isub__(self, other):
        self._check_mutable()
        self._subtract(other)
        return self

    def __or__(self, other):
        if not isinstance(other, Mapping):
            return NotImplemented
        result = self.copy()
        for key, value in other.items():
            result._store(result._normalize(key), value)
        return result

    def __ror__(self, other):
        if not isinstance(other, Mapping):
            return NotImplemented
        result = type(self)(other, **options(self._box_config))
        for key, value in dict.items(self):
            result._store(key, value, converted=True)
        return result

    def __ior__(self, other):
        self.update(other)
        return self


# Preserve the core class-module import path alongside the package exports.
from .box_list import BoxList  # noqa: E402
from .config_box import ConfigBox  # noqa: E402
from .shorthand_box import DDBox, SBox  # noqa: E402
