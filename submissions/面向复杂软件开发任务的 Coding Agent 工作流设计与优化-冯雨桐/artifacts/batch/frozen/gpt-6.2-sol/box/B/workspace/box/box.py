"""A dictionary with attribute access and recursive container conversion."""

import re
import warnings
from collections.abc import Mapping
from enum import Enum
from functools import lru_cache
from keyword import iskeyword
from reprlib import recursive_repr

from ._paths import change_path, dot_paths, mapping_head, read_path
from ._serialization import _Serialization
from .exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning


class _Default(Enum):
    UNSET = 0


NO_DEFAULT = _Default.UNSET
_MISSING = object()
_CAMEL_WORD = re.compile(r"(.)([A-Z][a-z]+)")
_CAMEL_TAIL = re.compile(r"([a-z0-9])([A-Z])")


@lru_cache(maxsize=1024)
def _camel_killer(value):
    """Convert camelCase and PascalCase to snake_case."""
    if value.islower():
        return value
    words = _CAMEL_WORD.sub(r"\1_\2", value)
    return _CAMEL_TAIL.sub(r"\1_\2", words).lower()


def _get_dot_paths(bx, current=""):
    """Yield keys and descendants in dotted-path form."""
    yield from dot_paths(bx, current)


def _recursive_tuples(value, convert):
    """Apply a conversion function to each non-tuple member of a tuple tree."""
    return tuple(_recursive_tuples(item, convert) if isinstance(item, tuple) else convert(item)
                 for item in value)


def _as_bool(value):
    if isinstance(value, str):
        word = value.strip().lower()
        if word in {"1", "yes", "true", "on", "y", "t"}:
            return True
        if word in {"0", "no", "false", "off", "n", "f"}:
            return False
        raise ValueError(f"{value!r} is not a boolean")
    return bool(value)


def _new_container(cls, base):
    """Allocate an empty container for copying or unpickling without recasting."""
    return base.__new__(cls)


def _convert_value(value, options):
    if isinstance(value, options.get("box_intact_types", ())):
        return value
    if isinstance(value, Mapping):
        if type(value) is options["box_class"] and value._box_config == options:
            return value
        return options["box_class"](value, **options)
    if isinstance(value, list):
        from .box_list import BoxList

        if type(value) is BoxList and value._box_options == options:
            return value
        return BoxList(value, **options)
    if isinstance(value, tuple) and (options.get("modify_tuples_box") or options.get("frozen_box")):
        return _recursive_tuples(value, lambda item: _convert_value(item, options))
    return value


def _plain(value, memo, intact=()):
    if isinstance(value, intact):
        return value
    if id(value) in memo:
        return memo[id(value)]
    if isinstance(value, dict):
        result = {}
        memo[id(value)] = result
        intact = getattr(value, "_box_config", {}).get("box_intact_types", intact)
        result.update((key, _plain(item, memo, intact)) for key, item in value.items())
        return result
    if isinstance(value, list):
        result = []
        memo[id(value)] = result
        intact = getattr(value, "_box_options", {}).get("box_intact_types", intact)
        result.extend(_plain(item, memo, intact) for item in value)
        return result
    if isinstance(value, tuple):
        result = tuple(_plain(item, memo, intact) for item in value)
        return memo.setdefault(id(value), result)
    return value


def _merge_lists(left, right, mode):
    result = list(left)
    for item in right:
        if mode == "extend" or item not in result:
            result.append(item)
    return result


def _merge_plain(left, right, mode):
    result = dict(left)
    for key, value in right.items():
        previous = result.get(key)
        if isinstance(previous, Mapping) and isinstance(value, Mapping):
            value = _merge_plain(previous, value, mode)
        elif mode != "replace" and isinstance(previous, list) and isinstance(value, list):
            value = _merge_lists(previous, value, mode)
        result[key] = value
    return result


def _canonicalize_key(key, camel_killer_box):
    if camel_killer_box and isinstance(key, str) and key.isidentifier():
        return _camel_killer(key)
    return key


def _handle_duplicate(policy, first, second, alias):
    if policy == "ignore":
        return
    message = f"Keys {first!r} and {second!r} share attribute {alias!r}"
    if policy == "error":
        raise BoxValueError(message)
    warnings.warn(message, BoxWarning, stacklevel=4)


def _check_camel_duplicates(entries, options):
    policy = options["box_duplicates"]
    if not options["camel_killer_box"] or policy == "ignore":
        return
    originals = {}
    for key in entries:
        if isinstance(key, str):
            canonical = _canonicalize_key(key, True)
            first = originals.setdefault(canonical, key)
            if first != key:
                _handle_duplicate(policy, first, key, canonical)


def _canonicalize_recasts(rules, camel_killer_box):
    if rules is None:
        return {}
    return {_canonicalize_key(key, camel_killer_box): convert
            for key, convert in dict(rules).items()}


class Box(dict, _Serialization):
    """A dict that exposes keys as attributes and wraps nested dicts and lists."""

    def __init__(self, *args, default_box=False, default_box_attr=NO_DEFAULT,
                 default_box_none_transform=True, default_box_create_on_get=True,
                 frozen_box=False, camel_killer_box=False, conversion_box=True,
                 modify_tuples_box=False, box_safe_prefix="x", box_duplicates="ignore",
                 box_intact_types=(), box_recast=None, box_dots=False,
                 box_class=None, box_namespace=(), **kwargs):
        if "_box_config" in self.__dict__:
            self._guard_mutation()
        if box_duplicates not in {"ignore", "warn", "error"}:
            raise BoxValueError("box_duplicates must be 'ignore', 'warn', or 'error'")
        if not isinstance(box_safe_prefix, str):
            raise BoxTypeError("box_safe_prefix must be a string")
        if box_class is None:
            box_class = type(self)
        if not isinstance(box_class, type) or not issubclass(box_class, Box):
            raise BoxTypeError("box_class must be a Box subclass")
        if isinstance(box_namespace, str):
            box_namespace = (box_namespace,)
        options = dict(
            default_box=default_box, default_box_attr=default_box_attr,
            default_box_none_transform=default_box_none_transform,
            default_box_create_on_get=default_box_create_on_get, frozen_box=frozen_box,
            camel_killer_box=camel_killer_box, conversion_box=conversion_box,
            modify_tuples_box=modify_tuples_box, box_safe_prefix=box_safe_prefix,
            box_duplicates=box_duplicates, box_intact_types=tuple(box_intact_types),
            box_recast=_canonicalize_recasts(box_recast, camel_killer_box), box_dots=box_dots,
            box_class=box_class, box_namespace=tuple(box_namespace),
        )
        entries = dict(*args, **kwargs)
        _check_camel_duplicates(entries, options)
        object.__setattr__(self, "_box_config", options)
        object.__setattr__(self, "_aliases", {})
        dict.clear(self)
        for key, value in entries.items():
            self._store(self._canonical_key(key), value)

    def _options(self, key=_MISSING):
        options = self._box_config.copy()
        if key is not _MISSING:
            options["box_namespace"] += (key,)
        return options

    def _guard_mutation(self):
        if self._box_config["frozen_box"]:
            raise BoxError("Box is frozen")

    def _canonical_key(self, key):
        return _canonicalize_key(key, self._box_config["camel_killer_box"])

    def _safe_attr(self, attr):
        """Convert a key into a Python attribute spelling."""
        if isinstance(attr, tuple):
            attr = "_".join(map(str, attr))
        elif isinstance(attr, bytes):
            attr = attr.decode("utf-8", "ignore")
        elif not isinstance(attr, str):
            attr = str(attr)
        if self._box_config["camel_killer_box"]:
            attr = _camel_killer(attr)
        if attr.isidentifier() and not iskeyword(attr):
            return attr
        prefix = self._box_config["box_safe_prefix"]
        if not any(character.isidentifier() for character in attr):
            attr = prefix + attr
            if attr.isidentifier() and not iskeyword(attr):
                return attr
        out = []
        last_safe = -1
        for index, character in enumerate(attr):
            if f"x{character}".isidentifier():
                out.append(character)
                last_safe = index
            elif out and last_safe == index - 1:
                out.append("_")
        alias = "".join(out)[:last_safe + 1]
        if alias and (not alias.isidentifier() or iskeyword(alias)):
            alias = prefix + alias
        return alias

    def _store(self, key, value):
        recast = self._box_config["box_recast"].get(key, _MISSING)
        if recast is not _MISSING:
            try:
                value = _as_bool(value) if recast is bool else recast(value)
            except Exception as err:
                raise BoxTypeError(f"Cannot recast key {key!r}: {err}") from err
        self._store_raw(key, _convert_value(value, self._options(key)))

    def _store_raw(self, key, value):
        if self._box_config["conversion_box"] and not dict.__contains__(self, key):
            alias = self._safe_attr(key)
            if alias.isidentifier() and not iskeyword(alias):
                keys = self._aliases.get(alias)
                if keys:
                    _handle_duplicate(self._box_config["box_duplicates"], next(iter(keys)), key, alias)
                self._aliases.setdefault(alias, {})[key] = None
        dict.__setitem__(self, key, value)

    def _delete_raw(self, key):
        dict.__delitem__(self, key)
        if self._box_config["conversion_box"]:
            alias = self._safe_attr(key)
            keys = self._aliases.get(alias)
            if keys is not None:
                keys.pop(key, None)
                if not keys:
                    del self._aliases[alias]

    def _default(self, key):
        options = self._box_config
        factory = options["default_box_attr"]
        if factory is NO_DEFAULT or (isinstance(factory, type) and issubclass(factory, Box)):
            child_options = self._options(key)
            if factory is not NO_DEFAULT:
                child_options["box_class"] = factory
            value = child_options["box_class"](**child_options)
        else:
            value = factory() if callable(factory) else factory
            value = _convert_value(value, self._options(key))
        if options["default_box_create_on_get"] and not options["frozen_box"]:
            self._store_raw(key, value)
        return value

    def __getitem__(self, key, _ignore_default=False):
        requested = key
        key = self._canonical_key(key)
        options = self._box_config
        value = dict.get(self, key, _MISSING)
        if value is not _MISSING:
            if (value is None and not _ignore_default and options["default_box"]
                    and options["default_box_none_transform"]):
                return self._default(key)
            return value
        if options["box_dots"]:
            parts = mapping_head(key)
            if parts:
                first, rest = parts
                try:
                    return read_path(self.__getitem__(first, _ignore_default), rest, _ignore_default)
                except (KeyError, IndexError) as err:
                    raise BoxKeyError(requested) from err
        if not _ignore_default and options["default_box"]:
            return self._default(key)
        raise BoxKeyError(requested)

    _path_get = __getitem__

    def __getattr__(self, name):
        if name.startswith("__") or name in {"_box_config", "_aliases"}:
            raise BoxKeyError(name)
        key = self._canonical_key(name)
        if not dict.__contains__(self, key):
            keys = self._aliases.get(self._safe_attr(name)) if self._aliases else None
            if keys:
                key = next(iter(keys))
        try:
            if name.startswith("_") and name.endswith("_") and not dict.__contains__(self, key):
                return self.__getitem__(key, _ignore_default=True)
            return self.__getitem__(key)
        except BoxKeyError as err:
            if err.key == name:
                raise
            raise BoxKeyError(name) from err

    def __setattr__(self, name, value):
        if name in {"_box_config", "_aliases"}:
            raise BoxError(f"{name} is reserved")
        key = self._canonical_key(name)
        if not dict.__contains__(self, key) and self._aliases:
            keys = self._aliases.get(self._safe_attr(name))
            if keys:
                key = next(iter(keys))
        self[key] = value

    def __delattr__(self, name):
        if name in {"_box_config", "_aliases"}:
            raise BoxError(f"{name} is reserved")
        key = self._canonical_key(name)
        if not dict.__contains__(self, key) and self._aliases:
            keys = self._aliases.get(self._safe_attr(name))
            if keys:
                key = next(iter(keys))
        del self[key]

    def __dir__(self):
        keys = (key for key in self if isinstance(key, str) and key.isidentifier())
        return sorted(set(super().__dir__()).union(self._aliases, keys))

    def __setitem__(self, key, value):
        self._guard_mutation()
        key = self._canonical_key(key)
        if self._box_config["box_dots"] and not dict.__contains__(self, key):
            parts = mapping_head(key)
            if parts:
                first, rest = parts
                first = self._canonical_key(first)
                node = dict.get(self, first, _MISSING)
                if self._box_config["default_box"] and (node is _MISSING or (
                        node is None and self._box_config["default_box_none_transform"])):
                    node = _convert_value([] if rest.startswith("[") else {}, self._options(first))
                    change_path(node, rest, value)
                    self._store_raw(first, node)
                    return
                if node is _MISSING:
                    raise BoxKeyError(key)
                change_path(node, rest, value)
                return
        self._store(key, value)

    def __delitem__(self, key):
        self._guard_mutation()
        requested = key
        key = self._canonical_key(key)
        if dict.__contains__(self, key):
            self._delete_raw(key)
            return
        if self._box_config["box_dots"]:
            parts = mapping_head(key)
            if parts:
                first, rest = parts
                try:
                    change_path(self.__getitem__(first, True), rest, None, delete=True)
                    return
                except (KeyError, IndexError) as err:
                    raise BoxKeyError(requested) from err
        raise BoxKeyError(requested)

    def __contains__(self, key):
        if not self._box_config["box_dots"]:
            return dict.__contains__(self, self._canonical_key(key))
        try:
            self.__getitem__(key, True)
            return True
        except KeyError:
            return False

    def get(self, key, default=None):
        try:
            return self.__getitem__(key, True)
        except KeyError:
            return default

    def setdefault(self, key, default=None):
        self._guard_mutation()
        try:
            return self.__getitem__(key, True)
        except KeyError:
            self[key] = default
            return self.__getitem__(key, True)

    def pop(self, key, default=_MISSING):
        self._guard_mutation()
        try:
            value = self.__getitem__(key, True)
        except KeyError:
            if default is _MISSING:
                raise
            return default
        del self[key]
        return value

    def popitem(self):
        self._guard_mutation()
        try:
            key = next(reversed(self))
        except StopIteration:
            raise BoxKeyError("popitem(): Box is empty") from None
        value = dict.__getitem__(self, key)
        self._delete_raw(key)
        return key, value

    def clear(self):
        self._guard_mutation()
        dict.clear(self)
        self._aliases.clear()

    def update(self, *args, **kwargs):
        self._guard_mutation()
        for key, value in dict(*args, **kwargs).items():
            self[key] = value

    @classmethod
    def fromkeys(cls, iterable, value=None):
        return cls(dict.fromkeys(iterable, value))

    def to_dict(self):
        """Return native containers, preserving explicitly intact types."""
        return _plain(self, {})

    def _dotted_helper(self):
        return list(_get_dot_paths(self))

    def merge_update(self, *args, box_merge_lists="replace", **kwargs):
        """Deeply update mappings, optionally extending or deduplicating lists."""
        self._guard_mutation()
        if box_merge_lists not in {"replace", "extend", "unique"}:
            raise BoxValueError("box_merge_lists must be 'replace', 'extend', or 'unique'")
        self._merge(dict(*args, **kwargs), box_merge_lists)

    def _merge(self, other, mode="replace"):
        for key, value in other.items():
            key = self._canonical_key(key)
            previous = dict.get(self, key)
            if isinstance(previous, Box) and isinstance(value, Mapping):
                child = previous.copy()
                child._merge(value, mode)
                self._store_raw(key, child)
                continue
            if isinstance(previous, Mapping) and isinstance(value, Mapping):
                value = _merge_plain(previous, value, mode)
            elif mode != "replace" and isinstance(previous, list) and isinstance(value, list):
                value = _merge_lists(previous, value, mode)
            self._store(key, value)

    def __add__(self, other):
        if not isinstance(other, Mapping):
            return NotImplemented
        result = self.copy()
        result._merge(other)
        return result

    def __radd__(self, other):
        if not isinstance(other, Mapping):
            return NotImplemented
        result = type(self)(other, **self._options())
        result._merge(self)
        return result

    def __iadd__(self, other):
        if not isinstance(other, Mapping):
            return NotImplemented
        self.merge_update(other)
        return self

    def __sub__(self, other):
        result = self.copy()
        return result._subtract(other)

    def __isub__(self, other):
        self._guard_mutation()
        return self._subtract(other)

    def _subtract(self, keys):
        try:
            keys = (keys,) if isinstance(keys, str) else tuple(keys)
        except TypeError:
            return NotImplemented
        for key in keys:
            key = self._canonical_key(key)
            if dict.__contains__(self, key):
                self._delete_raw(key)
        return self

    def __or__(self, other):
        if not isinstance(other, Mapping):
            return NotImplemented
        result = self.copy()
        result._overlay(other)
        return result

    def __ror__(self, other):
        if not isinstance(other, Mapping):
            return NotImplemented
        result = type(self)(other, **self._options())
        for key, value in self.items():
            result._store_raw(key, value)
        return result

    def __ior__(self, other):
        self._guard_mutation()
        self._overlay(dict(other))
        return self

    def _overlay(self, other):
        for key, value in other.items():
            self._store(self._canonical_key(key), value)

    def copy(self):
        result = _new_container(type(self), dict)
        result.__setstate__((self._options(), list(self.items()), self._extra_state()))
        return result

    __copy__ = copy

    def _extra_state(self):
        return {key: value for key, value in vars(self).items()
                if key not in {"_box_config", "_aliases"}}

    def __reduce_ex__(self, protocol):
        state = self._options(), list(self.items()), self._extra_state()
        return _new_container, (type(self), dict), state

    def __setstate__(self, state):
        options, entries, extra = state
        self.__dict__.update(extra)
        object.__setattr__(self, "_box_config", options)
        object.__setattr__(self, "_aliases", {})
        for key, value in entries:
            dict.__setitem__(self, key, value)
            if options["conversion_box"]:
                alias = self._safe_attr(key)
                if alias.isidentifier() and not iskeyword(alias):
                    self._aliases.setdefault(alias, {})[key] = None

    def __hash__(self):
        if not self._box_config["frozen_box"]:
            raise TypeError(f"unhashable type: {type(self).__name__!r}")
        return hash(frozenset(self.items()))

    @recursive_repr()
    def __repr__(self):
        return f"{type(self).__name__}({dict.__repr__(self)})"

    __str__ = dict.__repr__
