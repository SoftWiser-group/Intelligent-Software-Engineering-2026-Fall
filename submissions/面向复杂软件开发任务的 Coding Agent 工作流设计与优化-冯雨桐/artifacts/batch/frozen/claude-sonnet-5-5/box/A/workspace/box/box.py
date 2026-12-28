#!/usr/bin/env python
# -*- coding: UTF-8 -*-
"""Box: a dictionary with dot-notation access and recursive conversion."""
import copy
import re
import warnings
from collections.abc import Callable, Iterable, Mapping
from keyword import iskeyword
from os import PathLike
from typing import Any, Dict, Generator, List, Optional, Tuple, Union

from box.box_list import BoxList
from box.converters import (
    BOX_PARAMETERS,
    _from_json,
    _from_msgpack,
    _from_toml,
    _from_yaml,
    _to_json,
    _to_msgpack,
    _to_toml,
    _to_yaml,
)
from box.exceptions import BoxConversionError, BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning

_first_cap_re = re.compile("(.)([A-Z][a-z]+)")
_all_cap_re = re.compile("([a-z0-9])([A-Z])")

_BASIC_TYPES = (int, float, str, bytes, bytearray, bool, complex, set, frozenset)


class _NoDefault:
    def __repr__(self):
        return "NO_DEFAULT"

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __reduce__(self):
        return "NO_DEFAULT"


NO_DEFAULT = _NoDefault()
NO_NAMESPACE = object()

_DEFAULT_PROBES = frozenset(
    {"getdoc", "shape", "mro", "_ipython_canary_method_should_not_exist_", "_repr_mimebundle_"}
)


def _exception_cause(exc):
    """Hook point for exception chaining (keeps the original error attached)."""
    return exc


def _camel_killer(attr):
    """Convert camelCase / CamelCase to snake_case."""
    attr = str(attr)
    s1 = _first_cap_re.sub(r"\1_\2", attr)
    s2 = _all_cap_re.sub(r"\1_\2", s1)
    return re.sub(" *_+", "_", s2.lower())


def _safe_attr(attr, camel_killer=False, replacement_char="x"):
    """Convert a key into something that is accessible as an attribute"""
    if isinstance(attr, str):
        # By assuming most people are using string first we get substantial speed ups
        if attr.isidentifier() and not iskeyword(attr):
            return attr

    if isinstance(attr, tuple):
        attr = "_".join([str(x) for x in attr])

    attr = attr.decode("utf-8", "ignore") if isinstance(attr, bytes) else str(attr)
    if camel_killer:
        attr = _camel_killer(attr)

    if attr.isidentifier() and not iskeyword(attr):
        return attr

    if sum(1 for character in attr if character.isidentifier() and not iskeyword(character)) == 0:
        attr = f"{replacement_char}{attr}"
        if attr.isidentifier() and not iskeyword(attr):
            return attr

    out = []
    last_safe = 0
    for i, character in enumerate(attr):
        if f"x{character}".isidentifier():
            last_safe = i
            out.append(character)
        elif not out:
            continue
        else:
            if last_safe == i - 1:
                out.append("_")

    out = "".join(out)[: last_safe + 1]

    try:
        int(out[0])
    except (ValueError, IndexError):
        pass
    else:
        out = f"{replacement_char}{out}"

    if iskeyword(out):
        out = f"{replacement_char}{out}"

    return out


def _get_dot_paths(bx, current=""):
    """A generator of all the end node keys in a box in box_dots format"""

    def handle_dicts(sub_bx, paths=""):
        for key, value in sub_bx.items():
            yield f"{paths}.{key}" if paths else key
            if isinstance(value, dict):
                yield from handle_dicts(value, f"{paths}.{key}" if paths else key)
            elif isinstance(value, list):
                yield from handle_lists(value, f"{paths}.{key}" if paths else key)

    def handle_lists(bx_list, paths=""):
        for i, value in enumerate(bx_list):
            yield f"{paths}[{i}]"
            if isinstance(value, list):
                yield from handle_lists(value, f"{paths}[{i}]")
            if isinstance(value, dict):
                yield from handle_dicts(value, f"{paths}[{i}]")

    yield from handle_dicts(bx, current)


def _has_dots(key):
    return isinstance(key, str) and ("." in key or "[" in key)


def _parse_box_dots(item, setting=False):
    """Split a dotted key into (first_key, remainder).

    ``"a.b.c"`` -> ``("a", "b.c")`` and ``"a[0].b"`` -> ``("a", "[0].b")``.
    """
    for idx, char in enumerate(item):
        if char == "[":
            if idx == 0:
                break
            return item[:idx], item[idx:]
        if char == ".":
            return item[:idx], item[idx + 1 :]
    raise BoxError("Could not split box dots properly")


def _recursive_tuples(iterable, box_class, recreate_tuples=False, frozen=True, **kwargs):
    """Convert dicts found in an iterable to ``box_class``; lists become tuples when frozen."""
    out_list = []
    for i in iterable:
        if isinstance(i, dict):
            out_list.append(box_class(i, **kwargs))
        elif isinstance(i, list):
            if frozen:
                out_list.append(_recursive_tuples(i, box_class, recreate_tuples, frozen, **kwargs))
            else:
                out_list.append(BoxList(i, box_class=box_class, **kwargs))
        elif recreate_tuples and type(i) is tuple:
            out_list.append(_recursive_tuples(i, box_class, recreate_tuples, frozen, **kwargs))
        else:
            out_list.append(i)
    return tuple(out_list)


def _to_plain(value, memo=None):
    """Recursively turn Box / BoxList (and containers holding them) into dict / list."""
    if memo is None:
        memo = {}
    if isinstance(value, dict):
        if id(value) in memo:
            return memo[id(value)]
        out = {}
        memo[id(value)] = out
        for k, v in dict.items(value):
            out[k] = _to_plain(v, memo)
        return out
    if isinstance(value, list):
        if id(value) in memo:
            return memo[id(value)]
        out = []
        memo[id(value)] = out
        for v in value:
            out.append(_to_plain(v, memo))
        return out
    if type(value) is tuple:
        return tuple(_to_plain(v, memo) for v in value)
    return value


# @@MORE@@
