#!/usr/bin/env python
# -*- coding: UTF-8 -*-

"""
Box: a dict subclass with dot-notation access and advanced features
"""

import re
import copy
from keyword import iskeyword
from typing import Any, Iterable, Tuple, Dict, List, Union

from box.exceptions import BoxError, BoxKeyError, BoxValueError, BoxTypeError


__all__ = ["Box", "_camel_killer", "_get_dot_paths", "_recursive_tuples"]


class _NoDefault:
    """Sentinel for 'no default provided'"""
    def __repr__(self):
        return "<NO_DEFAULT>"


NO_DEFAULT = _NoDefault()


def _camel_killer(attr: str) -> str:
    """
    Convert camelCase to snake_case
    
    Example: 'CamelCase' -> 'camel_case'
    """
    s1 = re.sub(r'(.)([A-Z][a-z]+)', r'\1_\2', attr)
    return re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', s1).lower()


def _recursive_tuples(iterable: Iterable, box_class: type, **kwargs) -> List:
    """
    Recursively convert tuples and their contents to lists with Box conversion
    """
    result = []
    for item in iterable:
        if isinstance(item, dict):
            result.append(box_class(item, **kwargs))
        elif isinstance(item, (list, tuple)):
            result.append(_recursive_tuples(item, box_class, **kwargs))
        else:
            result.append(item)
    return result


def _get_dot_paths(bx: "Box", current: str = "") -> Iterable[str]:
    """
    A generator of all the end node keys in a box in box_dots format
    """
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


def _exception_cause(exc):
    """Return the exception cause for chaining"""
    return exc


class Box(dict):
    """
    Enhanced dictionary supporting dot notation access and advanced features
    
    Parameters:
        default_box (bool): Enable defaultdict-like behavior
        default_box_attr: Default value/callable for missing keys
        default_box_none_transform (bool): Treat None as missing
        default_box_create_on_get (bool): Auto-create missing keys
        frozen_box (bool): Make read-only (and hashable)
        camel_killer_box (bool): Convert camelCase to snake_case
        conversion_box (bool): Enable key name conversion checks
        modify_tuples_box (bool): Convert dicts in tuples
        box_safe_prefix (str): Prefix for unsafe attribute names
        box_duplicates (str): How to handle duplicate keys ('ignore'/'warn'/'error')
        box_intact_types (tuple): Types to leave unconverted
        box_recast (dict): Type conversion map {key: type}
        box_dots (bool): Enable dot-path access
        box_class (type): Custom Box subclass for nested items
        box_namespace (tuple): Nested namespace path
    """
    
    _protected_keys = dir({})
    
    def __new__(cls, *args, **kwargs):
        """Create a new Box instance"""
        obj = super(Box, cls).__new__(cls)
        
        # Extract config parameters before they're consumed by __init__
        config = {
            'default_box': kwargs.get('default_box', False),
            'default_box_attr': kwargs.get('default_box_attr', NO_DEFAULT),
            'default_box_none_transform': kwargs.get('default_box_none_transform', True),
            'default_box_create_on_get': kwargs.get('default_box_create_on_get', True),
            'frozen_box': kwargs.get('frozen_box', False),
            'camel_killer_box': kwargs.get('camel_killer_box', False),
            'conversion_box': kwargs.get('conversion_box', True),
            'modify_tuples_box': kwargs.get('modify_tuples_box', False),
            'box_safe_prefix': kwargs.get('box_safe_prefix', 'x'),
            'box_duplicates': kwargs.get('box_duplicates', 'ignore'),
            'box_intact_types': kwargs.get('box_intact_types', ()),
            'box_recast': kwargs.get('box_recast', None),
            'box_dots': kwargs.get('box_dots', False),
            'box_class': kwargs.get('box_class', None),
            'box_namespace': kwargs.get('box_namespace', ()),
            '__safe_keys': {},
        }
        
        # Store config
        object.__setattr__(obj, '_box_config', config)
        
        return obj
    
    def __init__(self, *args, default_box=False, default_box_attr=NO_DEFAULT,
                 default_box_none_transform=True, default_box_create_on_get=True,
                 frozen_box=False, camel_killer_box=False, conversion_box=True,
                 modify_tuples_box=False, box_safe_prefix='x', box_duplicates='ignore',
                 box_intact_types=(), box_recast=None, box_dots=False,
                 box_class=None, box_namespace=(), **kwargs):
        """Initialize Box with data and configuration"""
        
        # Build initial data
        if args:
            if len(args) == 1:
                arg = args[0]
                if isinstance(arg, dict):
                    kwargs.update(arg)
                elif hasattr(arg, '__iter__'):
                    # Support iterables like zip
                    kwargs.update(dict(arg))
            else:
                raise BoxError(f"Box expected at most 1 argument, got {len(args)}")
        
        # Initialize dict
        super(Box, self).__init__()
        
        # Convert and store data
        for key, value in kwargs.items():
            if key in ('default_box', 'default_box_attr', 'default_box_none_transform',
                      'default_box_create_on_get', 'frozen_box', 'camel_killer_box',
                      'conversion_box', 'modify_tuples_box', 'box_safe_prefix',
                      'box_duplicates', 'box_intact_types', 'box_recast', 'box_dots',
                      'box_class', 'box_namespace'):
                continue
            self.__setitem__(key, value)
    
    def __box_config(self):
        """Get Box configuration"""
        return object.__getattribute__(self, '_box_config')
    
    def _safe_attr(self, attr):
        """Convert a key into something that is accessible as an attribute"""
        if isinstance(attr, str):
            # By assuming most people are using string first we get substantial speed ups
            if attr.isidentifier() and not iskeyword(attr):
                return attr

        if isinstance(attr, tuple):
            attr = "_".join([str(x) for x in attr])

        attr = attr.decode("utf-8", "ignore") if isinstance(attr, bytes) else str(attr)
        if self.__box_config()["camel_killer_box"]:
            attr = _camel_killer(attr)

        if attr.isidentifier() and not iskeyword(attr):
            return attr

        if sum(1 for character in attr if character.isidentifier() and not iskeyword(character)) == 0:
            attr = f'{self.__box_config()["box_safe_prefix"]}{attr}'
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
            out = f'{self.__box_config()["box_safe_prefix"]}{out}'

        if iskeyword(out):
            out = f'{self.__box_config()["box_safe_prefix"]}{out}'

        return out
    
    def _convert_and_store(self, key, value):
        """Convert value according to config and store"""
        config = self.__box_config()
        
        # Handle box_recast type conversion
        if config['box_recast'] and key in config['box_recast']:
            target_type = config['box_recast'][key]
            try:
                value = target_type(value)
            except (ValueError, TypeError) as e:
                # Create an error that is both BoxValueError and BoxTypeError
                class BoxRecastError(BoxValueError, BoxTypeError):
                    pass
                raise BoxRecastError(
                    f"Cannot convert {key}={value!r} to {target_type.__name__}"
                ) from e
        
        # Handle intact types
        if config['box_intact_types'] and isinstance(value, config['box_intact_types']):
            dict.__setitem__(self, key, value)
            return
        
        # Recursive boxing
        box_class = config['box_class'] or Box
        
        if isinstance(value, dict) and not isinstance(value, Box):
            value = box_class(value, **self._box_config_for_child())
        elif isinstance(value, list):
            # Import BoxList here to avoid circular import
            from box.box_list import BoxList
            value = BoxList(value, **self._box_config_for_child())
        elif isinstance(value, tuple) and config['modify_tuples_box']:
            value = _recursive_tuples(value, box_class, **self._box_config_for_child())
        
        dict.__setitem__(self, key, value)
    
    def _box_config_for_child(self):
        """Get config dict to pass to child Box/BoxList"""
        config = self.__box_config()
        return {
            'default_box': config['default_box'],
            'default_box_attr': config['default_box_attr'],
            'default_box_none_transform': config['default_box_none_transform'],
            'default_box_create_on_get': config['default_box_create_on_get'],
            'frozen_box': config['frozen_box'],
            'camel_killer_box': config['camel_killer_box'],
            'conversion_box': config['conversion_box'],
            'modify_tuples_box': config['modify_tuples_box'],
            'box_safe_prefix': config['box_safe_prefix'],
            'box_duplicates': config['box_duplicates'],
            'box_intact_types': config['box_intact_types'],
            'box_recast': config['box_recast'],
            'box_dots': config['box_dots'],
            'box_class': config['box_class'],
        }
    
    def __get_default(self, key, attr=False):
        """Get default value for missing key"""
        config = self.__box_config()
        default_value = config['default_box_attr']
        
        if default_value is NO_DEFAULT:
            default_value = Box(**self._box_config_for_child())
        elif callable(default_value):
            default_value = default_value()
        elif isinstance(default_value, dict):
            default_value = Box(default_value, **self._box_config_for_child())
        
        if config['default_box_create_on_get']:
            self.__setitem__(key, default_value)
        
        return default_value
    
    def __getitem__(self, key, _ignore_default=False):
        """Get item with dot-path support"""
        config = self.__box_config()
        
        # Handle dot-path access
        if config['box_dots'] and isinstance(key, str) and ('.' in key or '[' in key):
            return self._dot_get(key)
        
        # Try normal access
        try:
            return dict.__getitem__(self, key)
        except KeyError as e:
            if not _ignore_default and config['default_box']:
                if config['default_box_none_transform'] and key in self and self[key] is None:
                    pass
                else:
                    return self.__get_default(key)
            raise BoxKeyError(str(key)) from _exception_cause(e)
    
    def __getattr__(self, item):
        try:
            try:
                value = self.__getitem__(item, _ignore_default=True)
            except KeyError:
                value = object.__getattribute__(self, item)
        except AttributeError as err:
            if item == "__getstate__":
                raise BoxKeyError(item) from _exception_cause(err)
            if item == "_box_config":
                raise BoxError("_box_config key must exist") from _exception_cause(err)
            if self._box_config["conversion_box"]:
                safe_key = self._safe_attr(item)
                if safe_key in self._box_config["__safe_keys"]:
                    return self.__getitem__(self._box_config["__safe_keys"][safe_key])
            if self._box_config["default_box"]:
                if item.startswith("_") and item.endswith("_"):
                    raise BoxKeyError(f"{item}: Does not exist and internal methods are never defaulted")
                return self.__get_default(item, attr=True)
            raise BoxKeyError(str(err)) from _exception_cause(err)
        return value
    
    def __setitem__(self, key, value):
        """Set item with frozen check and conversion"""
        config = self.__box_config()
        
        if config['frozen_box']:
            raise BoxError("Box is frozen")
        
        # Handle dot-path setting
        if config['box_dots'] and isinstance(key, str) and ('.' in key or '[' in key):
            return self._dot_set(key, value)
        
        # Update safe_keys mapping
        if config['conversion_box']:
            safe_key = self._safe_attr(key)
            config['__safe_keys'][safe_key] = key
        
        self._convert_and_store(key, value)
    
    def __setattr__(self, key, value):
        """Set attribute with frozen check"""
        if key == '_box_config':
            return object.__setattr__(self, key, value)
        
        config = self.__box_config()
        
        if config['frozen_box']:
            raise BoxError("Box is frozen")
        
        # Map attribute name back to key
        if config['conversion_box']:
            safe_key = self._safe_attr(key)
            if safe_key in config['__safe_keys']:
                key = config['__safe_keys'][safe_key]
            elif config['camel_killer_box']:
                # Store with the snake_case version
                key = _camel_killer(key)
        
        self.__setitem__(key, value)
    
    def __delitem__(self, key):
        """Delete item with frozen check"""
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        dict.__delitem__(self, key)
    
    def __delattr__(self, item):
        """Delete attribute with frozen check"""
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        try:
            dict.__delitem__(self, item)
        except KeyError as e:
            raise BoxKeyError(str(e)) from _exception_cause(e)
    
    def __hash__(self):
        """Make frozen boxes hashable"""
        if self.__box_config()['frozen_box']:
            hashed = 54321
            for key, value in self.items():
                hashed ^= hash(key)
                try:
                    hashed ^= hash(value)
                except TypeError:
                    hashed ^= hash(str(value))
            return hashed
        raise TypeError("unhashable type: 'Box'")
    
    def _dot_get(self, path):
        """Get value by dot path like 'a.b.c' or 'a[0].b'"""
        current = self
        
        # Parse the path
        parts = []
        current_part = ""
        in_bracket = False
        
        for char in path:
            if char == '[':
                if current_part:
                    parts.append(('key', current_part))
                    current_part = ""
                in_bracket = True
            elif char == ']':
                if in_bracket:
                    parts.append(('index', int(current_part)))
                    current_part = ""
                in_bracket = False
            elif char == '.' and not in_bracket:
                if current_part:
                    parts.append(('key', current_part))
                    current_part = ""
            else:
                current_part += char
        
        if current_part:
            parts.append(('key', current_part))
        
        # Navigate the path
        for part_type, part_value in parts:
            if part_type == 'key':
                current = current[part_value]
            else:  # index
                current = current[part_value]
        
        return current
    
    def _dot_set(self, path, value):
        """Set value by dot path"""
        # Navigate to parent
        parts = []
        current_part = ""
        in_bracket = False
        
        for char in path:
            if char == '[':
                if current_part:
                    parts.append(('key', current_part))
                    current_part = ""
                in_bracket = True
            elif char == ']':
                if in_bracket:
                    parts.append(('index', int(current_part)))
                    current_part = ""
                in_bracket = False
            elif char == '.' and not in_bracket:
                if current_part:
                    parts.append(('key', current_part))
                    current_part = ""
            else:
                current_part += char
        
        if current_part:
            parts.append(('key', current_part))
        
        # Navigate to parent and set
        current = self
        for i, (part_type, part_value) in enumerate(parts[:-1]):
            if part_type == 'key':
                if part_value not in current:
                    current[part_value] = Box(**self._box_config_for_child())
                current = current[part_value]
            else:  # index
                current = current[part_value]
        
        # Set the final value
        final_type, final_value = parts[-1]
        if final_type == 'key':
            current[final_value] = value
        else:
            current[final_value] = value
    
    def to_dict(self):
        """Recursively convert Box and nested Box/BoxList to native dict/list"""
        result = {}
        for key, value in self.items():
            if isinstance(value, Box):
                result[key] = value.to_dict()
            elif hasattr(value, 'to_list'):  # BoxList
                result[key] = value.to_list()
            elif isinstance(value, list):
                result[key] = [
                    item.to_dict() if isinstance(item, Box)
                    else item.to_list() if hasattr(item, 'to_list')
                    else item
                    for item in value
                ]
            else:
                result[key] = value
        return result
    
    def __repr__(self):
        return f"Box({dict.__repr__(self)})"
    
    def __str__(self):
        return str(self.to_dict())
    
    def copy(self):
        """Return a shallow copy"""
        return Box(self, **self._box_config_for_child())
    
    def __copy__(self):
        """Return a shallow copy"""
        return self.copy()
    
    def __deepcopy__(self, memo):
        """Return a deep copy"""
        return Box(copy.deepcopy(self.to_dict(), memo), **self._box_config_for_child())
    
    # Merge operations
    def __add__(self, other):
        """Merge two dictionaries deeply"""
        if not isinstance(other, dict):
            raise BoxTypeError(f"unsupported operand type(s) for +: 'Box' and '{type(other).__name__}'")
        
        new_box = self.copy()
        new_box.merge_update(other)
        return new_box
    
    def __iadd__(self, other):
        """In-place merge"""
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        self.merge_update(other)
        return self
    
    def __sub__(self, other):
        """Remove keys present in other"""
        if not isinstance(other, dict):
            raise BoxTypeError(f"unsupported operand type(s) for -: 'Box' and '{type(other).__name__}'")
        
        new_box = self.copy()
        for key in other.keys():
            if key in new_box:
                del new_box[key]
        return new_box
    
    def __isub__(self, other):
        """In-place key removal"""
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        for key in list(other.keys()):
            if key in self:
                del self[key]
        return self
    
    def __or__(self, other):
        """Override with other (shallow)"""
        if not isinstance(other, dict):
            raise BoxTypeError(f"unsupported operand type(s) for |: 'Box' and '{type(other).__name__}'")
        
        new_box = self.copy()
        for key, value in other.items():
            new_box[key] = value
        return new_box
    
    def __ior__(self, other):
        """In-place override"""
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        for key, value in other.items():
            self[key] = value
        return self
    
    def merge_update(self, other, box_merge_lists='replace', **kwargs):
        """
        Deeply merge another dict into this Box
        
        Parameters:
            other: dict to merge
            box_merge_lists: 'replace', 'extend', or 'unique'
        """
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        
        for key, value in other.items():
            if key in self and isinstance(self[key], dict) and isinstance(value, dict):
                # Deep merge nested dicts
                if isinstance(self[key], Box):
                    self[key].merge_update(value, box_merge_lists=box_merge_lists)
                else:
                    self[key] = Box(self[key], **self._box_config_for_child())
                    self[key].merge_update(value, box_merge_lists=box_merge_lists)
            elif key in self and isinstance(self[key], list) and isinstance(value, list):
                # Merge lists according to strategy
                if box_merge_lists == 'extend':
                    self[key].extend(value)
                elif box_merge_lists == 'unique':
                    for item in value:
                        if item not in self[key]:
                            self[key].append(item)
                else:  # replace
                    self[key] = value
            else:
                self[key] = value
    
    def pop(self, key, *args):
        """Pop with frozen check"""
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        return dict.pop(self, key, *args)
    
    def popitem(self):
        """Pop item with frozen check"""
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        return dict.popitem(self)
    
    def clear(self):
        """Clear with frozen check"""
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        return dict.clear(self)
    
    def setdefault(self, key, default=None):
        """Set default value if key doesn't exist"""
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        if key in self:
            return self[key]
        self[key] = default
        return self[key]
    
    def update(self, *args, **kwargs):
        """Update with frozen check"""
        if self.__box_config()['frozen_box']:
            raise BoxError("Box is frozen")
        if args:
            other = args[0]
            if isinstance(other, dict):
                for key, value in other.items():
                    self[key] = value
            else:
                for key, value in other:
                    self[key] = value
        for key, value in kwargs.items():
            self[key] = value
    
    # Pickle support
    def __getstate__(self):
        """Support pickling"""
        return self.to_dict(), self.__box_config()
    
    def __setstate__(self, state):
        """Support unpickling"""
        data, config = state
        object.__setattr__(self, '_box_config', config)
        for key, value in data.items():
            self._convert_and_store(key, value)
