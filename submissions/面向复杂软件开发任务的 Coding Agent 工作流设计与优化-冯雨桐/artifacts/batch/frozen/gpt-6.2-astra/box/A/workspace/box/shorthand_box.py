"""Convenience variants for interactive use."""
from .box import Box
from .exceptions import BoxKeyError


class SBox(Box):
    """Box with shorthand serialization properties and safe missing-key access."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('default_box', True)
        super().__init__(*args, **kwargs)

    dict = property(Box.to_dict)
    json = property(Box.to_json)
    yaml = property(Box.to_yaml)
    toml = property(Box.to_toml)
    msgpack = property(Box.to_msgpack)


class DDBox(SBox):
    """Default, dotted Box. A value can also be used to look up its key."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('box_dots', True)
        super().__init__(*args, **kwargs)

    def __getitem__(self, key, _ignore_default=False):
        try:
            return super().__getitem__(key, _ignore_default=True)
        except BoxKeyError:
            for name, value in self.items():
                if value == key:
                    return name
            if _ignore_default:
                raise
        return super().__getitem__(key)
