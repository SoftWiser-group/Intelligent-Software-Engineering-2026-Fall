"""Shared recursive conversion and path traversal for both containers."""

import re
from collections.abc import Mapping
from enum import Enum

from .exceptions import BoxError, BoxKeyError


class _Sentinel(Enum):
    MISSING = 0


NO_DEFAULT = _Sentinel.MISSING


def check_mutable(container):
    if container._box_config['frozen_box']:
        raise BoxError('Cannot modify a frozen Box container')


def convert(value, config):
    if isinstance(value, config['box_intact_types']):
        return value
    if isinstance(value, Mapping):
        return config['box_class'](value, **config)
    if isinstance(value, list):
        from .box_list import BoxList
        return BoxList(value, **config)
    if isinstance(value, tuple) and (config['modify_tuples_box'] or config['frozen_box']):
        return tuple(convert(item, config) for item in value)
    return value


def native(value):
    if isinstance(value, dict):
        return {key: native(item) for key, item in value.items()}
    if isinstance(value, list):
        return [native(item) for item in value]
    if isinstance(value, tuple):
        return tuple(native(item) for item in value)
    return value


_PATH = re.compile(r'(?:[^.\[\]]+|\[-?\d+\])(?:\.[^.\[\]]+|\[-?\d+\])*')
_TOKEN = re.compile(r'\[(-?\d+)\]|([^.\[\]]+)')


def parse_path(text):
    if not _PATH.fullmatch(text):
        raise BoxKeyError(text)
    return tuple(int(index) if index else key for index, key in _TOKEN.findall(text))


def get_path(node, parts, *, strict=False):
    for key in parts:
        if strict and isinstance(node, dict):
            if key not in dict.keys(node):
                raise BoxKeyError(key)
            node = dict.__getitem__(node, key)
        else:
            node = node[key]
    return node


def set_path(node, parts, value, create):
    key = parts[0]
    if len(parts) == 1:
        node[key] = value
        return
    try:
        child = get_path(node, (key,), strict=True)
    except (KeyError, IndexError):
        if not create:
            raise
        child = convert([] if isinstance(parts[1], int) else {}, node._box_config)
        set_path(child, parts[1:], value, create)
        node[key] = child
    else:
        set_path(child, parts[1:], value, create)


def dot_paths(node, current=''):
    if isinstance(node, dict):
        children = ((f'{current}.{key}' if current else key, value)
                    for key, value in node.items())
    elif isinstance(node, list):
        children = ((f'{current}[{index}]', value) for index, value in enumerate(node))
    else:
        return
    for path, child in children:
        yield path
        yield from dot_paths(child, path)
