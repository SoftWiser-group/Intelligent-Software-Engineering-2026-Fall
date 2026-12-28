"""Enhanced mappings with recursive containers and attribute access."""

from collections.abc import Mapping
from copy import deepcopy
from keyword import iskeyword
import re
import warnings

from ._core import (NO_DEFAULT, check_mutable, convert, dot_paths, get_path,
                    native, parse_path, set_path)
from .converters import FormatMixin
from .exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning


def _camel_killer(name):
    name = re.sub(r'(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', name).lower()


def _get_dot_paths(bx, current=''):
    yield from dot_paths(bx, current)


def _recursive_tuples(iterable, method):
    return tuple(_recursive_tuples(v, method) if isinstance(v, tuple) else method(v)
                 for v in iterable)


class Box(FormatMixin, dict):
    """A dictionary whose nested values inherit its conversion options."""

    def __init__(self, *args, default_box=False, default_box_attr=NO_DEFAULT,
                 default_box_none_transform=True, default_box_create_on_get=True,
                 frozen_box=False, camel_killer_box=False, conversion_box=True,
                 modify_tuples_box=False, box_safe_prefix='x', box_duplicates='ignore',
                 box_intact_types=(), box_recast=None, box_dots=False, box_class=None,
                 box_namespace=(), **kwargs):
        if box_duplicates not in ('ignore', 'warn', 'error'):
            raise BoxValueError('box_duplicates must be ignore, warn, or error')
        config = locals().copy()
        for name in ('self', 'args', 'kwargs'):
            del config[name]
        config['box_class'] = box_class or type(self)
        object.__setattr__(self, '_box_config', config)
        object.__setattr__(self, '_aliases', {})
        # Only keys whose spelling changed need an entry here.
        object.__setattr__(self, '_spellings', {})
        for key, value in dict(*args, **kwargs).items():
            self._store(key, value)

    def __setstate__(self, state):
        super().__setstate__(state)
        # Earlier pickles only retain normalized keys.
        vars(self).setdefault('_spellings', {})

    def _key(self, key):
        if self._box_config['camel_killer_box'] and isinstance(key, str):
            return _camel_killer(key)
        return key

    def _safe_attr(self, attr):
        prefix = self._box_config['box_safe_prefix']
        if isinstance(attr, tuple):
            attr = '_'.join(map(str, attr))
        attr = attr.decode('utf-8', 'ignore') if isinstance(attr, bytes) else str(attr)
        attr = self._key(attr)
        if attr.isidentifier() and not iskeyword(attr):
            return attr
        if not any(ch.isidentifier() for ch in attr):
            attr = prefix + attr
        out = []
        last_safe = 0
        for index, ch in enumerate(attr):
            if ('x' + ch).isidentifier():
                out.append(ch)
                last_safe = index
            elif out and last_safe == index - 1:
                out.append('_')
        name = ''.join(out)[:last_safe + 1]
        if not name.isidentifier() or iskeyword(name):
            name = prefix + name
        return name

    def _store(self, spelling, value, *, converted=False):
        cfg = self._box_config
        key = self._key(spelling)
        alias = self._safe_attr(key) if cfg['conversion_box'] else key
        if cfg['box_duplicates'] != 'ignore':
            other = self._aliases.get(alias, key)
            if dict.__contains__(self, other):
                previous = self._spellings.get(other, other)
                if previous != spelling:
                    msg = f'{spelling!r} and {previous!r} share attribute {alias!r}'
                    if cfg['box_duplicates'] == 'error':
                        raise BoxValueError(msg)
                    warnings.warn(msg, BoxWarning, stacklevel=3)
        if not converted:
            casts = cfg['box_recast'] or {}
            if key in casts:
                try:
                    value = casts[key](value)
                except (ValueError, TypeError) as exc:
                    raise BoxTypeError(f'Cannot convert value for key {key!r}') from exc
            value = convert(value, cfg)
        dict.__setitem__(self, key, value)
        if spelling != key:
            self._spellings[key] = spelling
        else:
            self._spellings.pop(key, None)
        if cfg['conversion_box']:
            self._aliases[alias] = key

    def _default(self, key):
        cfg = self._box_config
        factory = cfg['default_box_attr']
        if factory is NO_DEFAULT:
            raw = {}
        else:
            raw = factory() if callable(factory) else deepcopy(factory)
        if cfg['default_box_create_on_get'] and not cfg['frozen_box']:
            self._store(self._spellings.get(key, key), raw)
            return dict.__getitem__(self, key)
        return convert(raw, cfg)

    def _path(self, key):
        if (self._box_config['box_dots'] and isinstance(key, str)
                and ('.' in key or '[' in key) and not dict.__contains__(self, key)):
            return parse_path(key)
        return ()

    def __getitem__(self, key, _ignore_default=False):
        key = self._key(key)
        parts = self._path(key)
        if parts:
            return get_path(self, parts, strict=_ignore_default)
        value = dict.get(self, key, NO_DEFAULT)
        if value is NO_DEFAULT or (value is None and self._box_config['default_box_none_transform']):
            if self._box_config['default_box'] and not _ignore_default:
                return self._default(key)
            if value is NO_DEFAULT:
                raise BoxKeyError(key)
        return value

    def __getattr__(self, name):
        if name.startswith('__') and name.endswith('__'):
            raise BoxKeyError(name)
        return self[self._attr_key(name)]

    def _attr_key(self, name):
        key = self._key(name)
        if dict.__contains__(self, key) or not self._box_config['conversion_box']:
            return key
        return self._aliases.get(self._safe_attr(key), key)

    def __setattr__(self, name, value):
        if name in ('_box_config', '_aliases', '_spellings') or hasattr(type(self), name):
            raise BoxKeyError(f'Attribute {name!r} is reserved, use item access')
        key = self._attr_key(name)
        spelling = self._spellings.get(key, key) if dict.__contains__(self, key) else name
        self[spelling] = value

    def __delattr__(self, name):
        del self[self._attr_key(name)]

    def __setitem__(self, key, value):
        check_mutable(self)
        parts = self._path(self._key(key))
        if parts:
            set_path(self, parts, value, self._box_config['default_box'])
        else:
            self._store(key, value)

    def __delitem__(self, key):
        check_mutable(self)
        key = self._key(key)
        parts = self._path(key)
        if parts:
            del get_path(self, parts[:-1], strict=True)[parts[-1]]
            return
        try:
            dict.__delitem__(self, key)
        except KeyError as exc:
            raise BoxKeyError(key) from exc
        self._spellings.pop(key, None)
        if self._box_config['conversion_box']:
            alias = self._safe_attr(key)
            if self._aliases.get(alias) == key:
                del self._aliases[alias]
                for other in reversed(self):
                    if self._safe_attr(other) == alias:
                        self._aliases[alias] = other
                        break

    def __contains__(self, key):
        try:
            self.__getitem__(key, _ignore_default=True)
            return True
        except (KeyError, IndexError):
            return False

    def keys(self, dotted=False):
        return list(dot_paths(self)) if dotted else dict.keys(self)

    def get(self, key, default=None):
        try:
            return self.__getitem__(key, _ignore_default=True)
        except (KeyError, IndexError):
            return default

    def setdefault(self, key, default=None):
        if key not in self:
            self[key] = default
        return self.__getitem__(key, _ignore_default=True)

    def pop(self, key, default=NO_DEFAULT):
        check_mutable(self)
        if key not in self and default is not NO_DEFAULT:
            return default
        result = self.__getitem__(key, _ignore_default=True)
        del self[key]
        return result

    def popitem(self):
        check_mutable(self)
        if not self:
            raise BoxKeyError('popitem(): dictionary is empty')
        key = next(reversed(self))
        return key, self.pop(key)

    def clear(self):
        check_mutable(self)
        dict.clear(self)
        self._aliases.clear()
        self._spellings.clear()

    def to_dict(self):
        return native(self)

    def _copy_stored(self, frozen):
        """Copy owned containers without feeding their stored values through recast rules."""
        from .box_list import BoxList

        intact = self._box_config['box_intact_types']

        def clone(value):
            if isinstance(value, intact):
                return value
            if isinstance(value, Box):
                return value._copy_stored(frozen)
            if isinstance(value, BoxList):
                result = type(value)(**dict(value._box_config, frozen_box=frozen))
                list.extend(result, map(clone, value))
                return result
            if isinstance(value, tuple) and (frozen or self._box_config['modify_tuples_box']
                                            or self._box_config['frozen_box']):
                return tuple(map(clone, value))
            return value

        result = type(self)(**dict(self._box_config, frozen_box=frozen))
        dict.update(result, ((key, clone(value)) for key, value in self.items()))
        result._aliases.update(self._aliases)
        result._spellings.update(self._spellings)
        return result

    def copy(self):
        return self._copy_stored(self._box_config['frozen_box'])

    def update(self, *args, **kwargs):
        check_mutable(self)
        for key, value in dict(*args, **kwargs).items():
            self[key] = value

    def merge_update(self, *args, box_merge_lists=None, **kwargs):
        check_mutable(self)
        for key, value in dict(*args, **kwargs).items():
            old = self.get(key)
            if isinstance(old, Box) and isinstance(value, Mapping):
                old.merge_update(value, box_merge_lists=box_merge_lists)
            elif isinstance(old, list) and isinstance(value, list) and box_merge_lists == 'extend':
                old.extend(value)
            elif isinstance(old, list) and isinstance(value, list) and box_merge_lists == 'unique':
                for item in value:
                    if item not in old:
                        old.append(item)
            else:
                self[key] = value

    def __iadd__(self, other):
        self.merge_update(other)
        return self

    def __ior__(self, other):
        self.update(other)
        return self

    def __isub__(self, other):
        check_mutable(self)
        for key in tuple(other):
            self.pop(key, None)
        return self

    def _combine(self, other, operation, reflected=False):
        if not isinstance(other, Mapping):
            return NotImplemented
        first, second = (other, self) if reflected else (self, other)
        cfg = self._box_config
        if first is self:
            result = self._copy_stored(False)
        else:
            result = type(self)(first, **dict(cfg, frozen_box=False))
        if operation is Box.update and isinstance(second, Box) and second._box_config == cfg:
            overlay = second._copy_stored(False)
            for key, value in overlay.items():
                result._store(overlay._spellings.get(key, key), value, converted=True)
        else:
            operation(result, second)
        return result._copy_stored(True) if cfg['frozen_box'] else result

    def __add__(self, other):
        return self._combine(other, Box.merge_update)

    def __radd__(self, other):
        return self._combine(other, Box.merge_update, reflected=True)

    def __or__(self, other):
        return self._combine(other, Box.update)

    def __ror__(self, other):
        return self._combine(other, Box.update, reflected=True)

    def __sub__(self, other):
        return self._combine(other, Box.__isub__)

    def __dir__(self):
        return sorted(set(super().__dir__()) | set(self._aliases))
