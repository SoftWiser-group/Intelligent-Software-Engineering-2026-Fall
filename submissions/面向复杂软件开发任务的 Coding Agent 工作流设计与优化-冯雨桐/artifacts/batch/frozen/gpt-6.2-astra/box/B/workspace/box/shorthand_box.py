"""Convenience variants for shorthand exports and reversible lookups."""

from .box import Box
from .exceptions import BoxKeyError, BoxValueError


class SBox(Box):
    def __init__(self, *args, **options):
        options.setdefault('default_box', True)
        super().__init__(*args, **options)

    dict = property(lambda self: self.to_dict())
    json = property(lambda self: self.to_json())
    yaml = property(lambda self: self.to_yaml())
    toml = property(lambda self: self.to_toml())
    msgpack = property(lambda self: self.to_msgpack())


class DDBox(Box):
    def __init__(self, *args, **options):
        options.setdefault('default_box', True)
        options.setdefault('box_dots', True)
        super().__init__(*args, **options)

    def reverse_lookup(self, value):
        matches = (key for key, item in self.items() if item == value)
        try:
            key = next(matches)
        except StopIteration:
            raise BoxKeyError(value) from None
        if any(True for _ in matches):
            raise BoxValueError(f'Multiple keys have value {value!r}')
        return key

    def __getitem__(self, key, _ignore_default=False):
        try:
            hash(key)
        except TypeError:
            if _ignore_default:
                raise BoxKeyError(key) from None
            return self.reverse_lookup(key)
        try:
            return super().__getitem__(key, _ignore_default=True)
        except BoxKeyError:
            if _ignore_default:
                raise
        try:
            return self.reverse_lookup(key)
        except BoxKeyError:
            return super().__getitem__(key)
