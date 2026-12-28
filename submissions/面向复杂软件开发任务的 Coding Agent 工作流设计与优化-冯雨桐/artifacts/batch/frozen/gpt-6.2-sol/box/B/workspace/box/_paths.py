"""Shared navigation helpers for dotted mapping keys and bracketed indexes."""

import re
from collections.abc import Mapping

from .exceptions import BoxKeyError

_INDEX = re.compile(r"\[(-?\d+)\]")


def mapping_head(path):
    """Split off a leading mapping key, leaving the remaining path intact."""
    if not isinstance(path, str):
        return None
    match = re.search(r"[.\[]", path)
    if not match or match.start() == 0:
        return None
    boundary = match.start()
    if path[boundary] == "[":
        return (path[:boundary], path[boundary:]) if _INDEX.match(path, boundary) else None
    if boundary + 1 < len(path) and path[boundary + 1] not in ".[":
        return path[:boundary], path[boundary + 1:]
    return None


def list_head(path):
    """Split off a bracketed list index and its optional descendant path."""
    match = _INDEX.match(path)
    if match is None:
        raise BoxKeyError(path)
    rest = path[match.end():]
    if rest.startswith(".") and len(rest) > 1 and rest[1] not in ".[":
        rest = rest[1:]
    elif rest and not rest.startswith("["):
        raise BoxKeyError(path)
    return int(match[1]), rest


def read_path(node, path, ignore_default=False):
    reader = getattr(type(node), "_path_get", None)
    if reader is not None:
        return reader(node, path, _ignore_default=ignore_default)
    if isinstance(node, Mapping):
        if path in node:
            return node[path]
        parts = mapping_head(path)
        if parts:
            key, rest = parts
            return read_path(node[key], rest, ignore_default)
    elif isinstance(node, (list, tuple)) and path.startswith("["):
        index, rest = list_head(path)
        value = node[index]
        return read_path(value, rest, ignore_default) if rest else value
    raise BoxKeyError(path)


def change_path(node, path, value, *, delete=False):
    writer = getattr(type(node), "_path_get", None)
    if writer is not None:
        if delete:
            del node[path]
        else:
            node[path] = value
        return
    if isinstance(node, Mapping):
        parts = None if path in node else mapping_head(path)
        if parts:
            key, rest = parts
            change_path(node[key], rest, value, delete=delete)
            return
        index = path
    elif isinstance(node, (list, tuple)) and path.startswith("["):
        index, rest = list_head(path)
        if rest:
            change_path(node[index], rest, value, delete=delete)
            return
    else:
        raise BoxKeyError(path)
    if delete:
        del node[index]
    else:
        node[index] = value


def dot_paths(container, current=""):
    """Yield each parent and descendant path in insertion or index order."""
    if isinstance(container, Mapping):
        for key, value in container.items():
            path = f"{current}.{key}" if current else key
            yield path
            yield from dot_paths(value, path)
    elif isinstance(container, (list, tuple)):
        for index, value in enumerate(container):
            path = f"{current}[{index}]"
            yield path
            yield from dot_paths(value, path)
