"""Convenience variants of the core Box container."""

from .box import Box
from .exceptions import BoxKeyError


class SBox(Box):
    """A Box with non-inserting safe defaults and shorthand format methods."""

    _option_aliases = {
        'default': 'default_box',
        'frozen': 'frozen_box',
        'camel_killer': 'camel_killer_box',
        'conversion': 'conversion_box',
        'dots': 'box_dots',
    }

    def __init__(self, *args, **kwargs):
        for short, full in self._option_aliases.items():
            if short in kwargs:
                kwargs.setdefault(full, kwargs.pop(short))
        if not any(key.startswith('default_box') for key in kwargs):
            kwargs.update(default_box=True, default_box_attr=None, default_box_create_on_get=False)
        super().__init__(*args, **kwargs)

    d = Box.to_dict
    j = Box.to_json
    y = Box.to_yaml
    t = Box.to_toml
    m = Box.to_msgpack


class DDBox(Box):
    """A default Box that can also look up keys by their values.

    A stored key takes precedence over reverse lookup. When multiple entries
    share a value, subscription returns the first matching key.
    """

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('default_box', True)
        super().__init__(*args, **kwargs)

    def keys_for(self, value):
        return [key for key, item in dict.items(self) if item is value or item == value]

    def key_for(self, value):
        for key, item in dict.items(self):
            if item is value or item == value:
                return key
        raise BoxKeyError(value)

    def __getitem__(self, key, _ignore_default=False):
        if _ignore_default:
            return super().__getitem__(key, _ignore_default=True)
        try:
            return super().__getitem__(key, _ignore_default=True)
        except (KeyError, TypeError):
            try:
                return self.key_for(key)
            except BoxKeyError:
                return super().__getitem__(key)
