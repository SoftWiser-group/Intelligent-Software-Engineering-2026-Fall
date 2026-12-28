"""Configuration, traversal and recursive conversion shared by both containers."""
import re
from collections.abc import Mapping
from enum import Enum
from functools import lru_cache
from .exceptions import BoxError, BoxKeyError


class _Missing(Enum):
    TOKEN = 0


NO_DEFAULT = _Missing.TOKEN
DEFAULTS = dict(default_box=False, default_box_attr=NO_DEFAULT,
                default_box_none_transform=True, default_box_create_on_get=True,
                frozen_box=False, camel_killer_box=False, conversion_box=True,
                modify_tuples_box=False, box_safe_prefix='x', box_duplicates='ignore',
                box_intact_types=(), box_recast=None, box_dots=False, box_class=None,
                box_namespace=(), maxsize=0, typed=False)
BOX_PARAMETERS = tuple(DEFAULTS)


def boolean(value):
    if isinstance(value, str):
        token = value.strip().lower()
        if token in ('1', 'true', 'yes', 'on', 'y', 't'):
            return True
        if token in ('0', 'false', 'no', 'off', 'n', 'f', ''):
            return False
        raise ValueError(f'Unknown boolean {value!r}')
    return bool(value)


def options(config):
    return {key: config[key] for key in BOX_PARAMETERS}


def plain(value, memo=None):
    """Strip container subclasses while preserving shared references."""
    if memo is None:
        memo = {}
    if id(value) in memo:
        return memo[id(value)]
    if isinstance(value, dict):
        result = memo[id(value)] = {}
        result.update((k, plain(v, memo)) for k, v in value.items())
        return result
    if isinstance(value, list):
        result = memo[id(value)] = []
        result.extend(plain(v, memo) for v in value)
        return result
    if isinstance(value, tuple):
        return tuple(plain(v, memo) for v in value)
    return value


_TOKEN = re.compile(r'(?:^|\.)([^.\[\]]+)|\[(-?\d+)\]')


def path_parts(path):
    parts = []
    offset = 0
    for token in _TOKEN.finditer(path):
        if token.start() != offset:
            raise BoxKeyError(path)
        key, index = token.groups()
        parts.append(key if index is None else int(index))
        offset = token.end()
    if offset != len(path) or not parts:
        raise BoxKeyError(path)
    return parts


def traverse(root, parts):
    for key in parts:
        root = root[key]
    return root


def dotted_items(value, current='', ancestors=None):
    if isinstance(value, Mapping):
        children = ((f'{current}.{k}' if current != '' else k, v) for k, v in value.items())
    elif isinstance(value, (list, tuple)):
        children = ((f'{current}[{i}]', v) for i, v in enumerate(value))
    else:
        return
    if ancestors is None:
        ancestors = set()
    if id(value) in ancestors:
        return
    ancestors.add(id(value))
    try:
        for path, child in children:
            yield path, child
            yield from dotted_items(child, path, ancestors)
    finally:
        ancestors.remove(id(value))


def dotted_paths(value, current=''):
    for path, _ in dotted_items(value, current):
        yield path


def _empty_container(cls, config):
    return cls(**config)


class Container:
    def _parse_path(self, path):
        config = self._box_config
        if config['maxsize'] == 0:
            return path_parts(path)
        if '_path_parser' not in config:
            config['_path_parser'] = lru_cache(maxsize=config['maxsize'], typed=config['typed'])(path_parts)
        return config['_path_parser'](path)

    def _check_mutable(self):
        if self._box_config['frozen_box']:
            raise BoxError(f'{type(self).__name__} is frozen')
        parent = self._box_config.pop('_pending', None)
        if parent is not None:
            owner, key = parent
            owner._check_mutable()
            owner._store(key, self, {}, converted=True)

    def _convert(self, value, key=None, memo=None):
        from .box_list import BoxList
        config = self._box_config
        if isinstance(value, config['box_intact_types']):
            return value
        if not isinstance(value, (Mapping, list, tuple)):
            return value
        if memo is None:
            memo = {}
        if id(value) in memo:
            return memo[id(value)]
        child_options = options(config)
        child_options['box_namespace'] = (*config['box_namespace'], key)
        if isinstance(value, Mapping):
            child = config['box_class'](**child_options)
            memo[id(value)] = child
            child._load(value, memo)
            return child
        if config['frozen_box'] or isinstance(value, tuple):
            if config['frozen_box'] or config['modify_tuples_box']:
                return tuple(self._convert(v, key, memo) for v in value)
            return value
        child = BoxList(**child_options)
        memo[id(value)] = child
        child._load(value, memo)
        return child

    def __reduce_ex__(self, protocol):
        # Restore already-converted values, including cycles, in pickle's state phase.
        state = list(self.items()) if isinstance(self, dict) else list(self)
        return _empty_container, (type(self), options(self._box_config)), state

    def __setstate__(self, state):
        if isinstance(self, dict):
            for key, value in state:
                self._store(key, value, {}, converted=True)
        else:
            list.extend(self, state)

    def copy(self):
        clone = _empty_container(type(self), options(self._box_config))
        clone.__setstate__(self.items() if isinstance(self, dict) else self)
        return clone

    __copy__ = copy
