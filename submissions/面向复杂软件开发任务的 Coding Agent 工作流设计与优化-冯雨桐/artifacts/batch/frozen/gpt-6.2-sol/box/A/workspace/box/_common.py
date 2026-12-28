"""Shared container conversion and path handling."""

import re
from collections.abc import Mapping

from .exceptions import BoxKeyError, BoxValueError


class _Sentinel:
    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return self.name

    def __reduce__(self):
        return self.name


NO_DEFAULT = _Sentinel('NO_DEFAULT')
MISSING = _Sentinel('MISSING')

BOX_DEFAULTS = {
    'default_box': False,
    'default_box_attr': NO_DEFAULT,
    'default_box_none_transform': True,
    'default_box_create_on_get': True,
    'frozen_box': False,
    'camel_killer_box': False,
    'conversion_box': True,
    'modify_tuples_box': False,
    'box_safe_prefix': 'x',
    'box_duplicates': 'ignore',
    'box_intact_types': (),
    'box_recast': None,
    'box_dots': False,
    'box_class': None,
    'box_namespace': (),
}


def options(config, **overrides):
    return {**{key: config[key] for key in BOX_DEFAULTS}, **overrides}


class FrozenList(tuple):
    """Tuple storage for lists in frozen Boxes, retaining their export type."""


def convert(value, config, owner, key, memo=None):
    from .box import Box
    from .box_list import BoxList

    if isinstance(value, config['box_intact_types']):
        return value
    if not isinstance(value, (Mapping, list, tuple)):
        return value
    if memo is None:
        memo = {}
    if id(value) in memo:
        result = memo[id(value)][1]
        if result is MISSING:
            raise BoxValueError('Cannot freeze a cyclic list')
        return result
    cls = config['box_class'] or owner
    child_config = options(config, box_class=cls, box_namespace=(*config['box_namespace'], key))
    if isinstance(value, (Box, BoxList)) and not config['frozen_box']:
        return value
    if isinstance(value, Mapping):
        child = cls.__new__(cls)
        Box._initialize(child, value, child_config, memo)
    elif isinstance(value, list):
        if config['frozen_box']:
            memo[id(value)] = (value, MISSING)
            try:
                child = FrozenList(convert(item, child_config, cls, i, memo) for i, item in enumerate(value))
            except Exception:
                memo.pop(id(value))
                raise
            memo[id(value)] = (value, child)
            return child
        child = BoxList.__new__(BoxList)
        BoxList._initialize(child, value, child_config, memo)
    elif config['modify_tuples_box'] or config['frozen_box']:
        tuple_type = FrozenList if isinstance(value, FrozenList) else tuple
        return tuple_type(convert(item, child_config, cls, i, memo) for i, item in enumerate(value))
    else:
        return value
    return child


def plain(value, memo=None):
    if memo is None:
        memo = {}
    if id(value) in memo:
        return memo[id(value)]
    if isinstance(value, dict):
        result = {}
        memo[id(value)] = result
        result.update((key, plain(item, memo)) for key, item in value.items())
        return result
    if isinstance(value, (list, FrozenList)):
        result = []
        memo[id(value)] = result
        result.extend(plain(item, memo) for item in value)
        return result
    if isinstance(value, tuple):
        return tuple(plain(item, memo) for item in value)
    return value


_INDEX = re.compile(r'\[(-?\d+)\]')
_NAME = re.compile(r'[^.\[\]]+')


def parse_path(path):
    if isinstance(path, tuple) and path:
        return path
    if not isinstance(path, str) or not path:
        raise BoxKeyError(path)
    parts = []
    pos = 0
    while pos < len(path):
        if path[pos] == '[':
            match = _INDEX.match(path, pos)
            if not match:
                raise BoxKeyError(path)
            parts.append(int(match[1]))
        else:
            match = _NAME.match(path, pos)
            if not match:
                raise BoxKeyError(path)
            parts.append(match[0])
        pos = match.end()
        if pos < len(path) and path[pos] != '[':
            if path[pos] != '.' or pos + 1 == len(path) or path[pos + 1] == '[':
                raise BoxKeyError(path)
            pos += 1
    return tuple(parts)


def path_get(node, parts, *, use_default=True):
    from .box import Box

    for part in parts:
        if isinstance(node, Box):
            node = node._get_direct(part, use_default=use_default)
        elif isinstance(node, list):
            node = list.__getitem__(node, part)
        else:
            node = node[part]
    return node


def path_parent(node, parts, *, create=False):
    from .box import Box
    from .box_list import BoxList

    for part, next_part in zip(parts, parts[1:]):
        try:
            child = path_get(node, (part,), use_default=False)
            config = getattr(node, '_box_config', {})
            if child is None and create and config.get('default_box_none_transform'):
                raise BoxKeyError(part)
        except (KeyError, IndexError):
            if not create:
                raise
            seed = [] if isinstance(next_part, int) else {}
            if isinstance(node, Box):
                node._check_mutable()
                if isinstance(next_part, int):
                    node._store(node._normalize(part), seed)
                else:
                    node._make_default(node._normalize(part), force_store=True)
            elif isinstance(node, BoxList) and isinstance(part, int):
                node._assign_index(part, seed, extend=True)
            else:
                raise
            child = path_get(node, (part,), use_default=False)
        node = child
    return node, parts[-1]


def dot_paths(value, current=''):
    for path, _ in dot_items(value, current):
        yield path


def dot_items(value, current='', seen=None):
    if seen is None:
        seen = set()
    if id(value) in seen:
        return
    seen.add(id(value))
    try:
        if isinstance(value, Mapping):
            children = ((f'{current}.{key}' if current else key, child) for key, child in value.items())
        elif isinstance(value, (list, FrozenList)):
            children = ((f'{current}[{index}]', child) for index, child in enumerate(value))
        else:
            return
        for path, child in children:
            yield path, child
            yield from dot_items(child, path, seen)
    finally:
        seen.remove(id(value))


def as_bool(value):
    if isinstance(value, str):
        token = value.strip().lower()
        if token in {'1', 'yes', 'true', 'on', 'y', 't'}:
            return True
        if token in {'0', 'no', 'false', 'off', 'n', 'f'}:
            return False
        raise BoxValueError(f'Invalid boolean value {value!r}')
    if isinstance(value, bool) or value in (0, 1):
        return bool(value)
    raise BoxValueError(f'Invalid boolean value {value!r}')
