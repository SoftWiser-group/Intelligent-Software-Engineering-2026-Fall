"""Box variants for safe attributes and bidirectional indexing."""

from .box import Box, _MISSING
from .exceptions import BoxKeyError


class SBox(Box):
    """Return None for an undefined data attribute unless a default is configured."""

    def __getattr__(self, name):
        try:
            return super().__getattr__(name)
        except BoxKeyError:
            if name.startswith("_"):
                raise
            return None


class DDBox(Box):
    """Look up keys by value when a direct key lookup fails."""

    def __getitem__(self, key, _ignore_default=False):
        if _ignore_default:
            return super().__getitem__(key, True)
        try:
            direct = super().__getitem__(key, True)
        except BoxKeyError:
            pass
        except TypeError:
            try:
                hash(key)
            except TypeError:
                pass
            else:
                raise
        else:
            return direct if direct is not None else super().__getitem__(key)

        match = _MISSING
        for forward_key, value in self.items():
            if value is key or value == key:
                if match is not _MISSING:
                    raise BoxKeyError(key, f"Ambiguous reverse lookup for {key!r}")
                match = forward_key
        if match is not _MISSING:
            return match
        if self._box_config["default_box"]:
            return super().__getitem__(key)
        raise BoxKeyError(key)
