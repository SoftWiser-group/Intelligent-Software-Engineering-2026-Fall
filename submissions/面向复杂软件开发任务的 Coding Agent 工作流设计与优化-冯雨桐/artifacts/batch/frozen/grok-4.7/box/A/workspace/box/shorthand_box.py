"""Shorthand Box variants: SBox (safe defaults) and DDBox (default + bidirectional)."""

from box.box import Box, NO_DEFAULT
from box.exceptions import BoxError, BoxKeyError


class SBox(Box):
    """Shorthand Box.

    Equivalent to ``Box(..., conversion_box=False, default_box=True,
    box_safe_prefix="x")`` unless the caller overrides those flags. Attribute
    access never raises for missing keys; a new SBox is created instead.
    """

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("conversion_box", False)
        kwargs.setdefault("default_box", True)
        kwargs.setdefault("default_box_attr", SBox)
        kwargs.setdefault("box_safe_prefix", "x")
        super().__init__(*args, **kwargs)


class DDBox(Box):
    """Default-dictionary Box with bidirectional key/value lookup.

    Missing keys are created on access (like ``collections.defaultdict``).
    ``key_of(value)`` and value-based ``__getitem__`` lookups return the key
    that stores an equal value, providing bidirectional subscript access
    between keys and values.
    """

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("default_box", True)
        kwargs.setdefault("default_box_attr", DDBox)
        super().__init__(*args, **kwargs)
        object.__setattr__(self, "_reverse", {})
        self._rebuild_reverse()

    def _rebuild_reverse(self):
        reverse = {}
        for key, value in super().items():
            try:
                reverse[value] = key
            except TypeError:
                # Unhashable values cannot participate in reverse lookup.
                continue
        object.__setattr__(self, "_reverse", reverse)

    def _reverse_map(self):
        try:
            return object.__getattribute__(self, "_reverse")
        except AttributeError:
            mapping = {}
            object.__setattr__(self, "_reverse", mapping)
            return mapping

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        try:
            stored = dict.__getitem__(self, key)
        except KeyError:
            stored = value
        try:
            self._reverse_map()[stored] = key
        except TypeError:
            pass

    def __delitem__(self, key):
        try:
            current = dict.__getitem__(self, key)
        except KeyError:
            current = None
        super().__delitem__(key)
        reverse = self._reverse_map()
        if current in reverse and reverse.get(current) == key:
            reverse.pop(current, None)

    def __getitem__(self, item, _ignore_default=False):
        # Value-based lookup must happen before default-box creation, otherwise
        # a missing integer/string that equals a stored value becomes a new box.
        if not dict.__contains__(self, item):
            reverse = self._reverse_map()
            if item in reverse:
                return reverse[item]
        return super().__getitem__(item, _ignore_default=_ignore_default)

    def key_of(self, value, default=NO_DEFAULT):
        """Return the key that maps to ``value``."""
        reverse = self._reverse_map()
        if value in reverse:
            return reverse[value]
        for key, stored in super().items():
            if stored == value:
                return key
        if default is NO_DEFAULT:
            raise BoxKeyError(value)
        return default

    def __invert__(self):
        """Return a DDBox with keys and values swapped (hashable values only)."""
        swapped = {}
        for key, value in super().items():
            try:
                hash(value)
            except TypeError:
                continue
            swapped[value] = key
        return DDBox(swapped, **self._box_config_kwargs())

    def get(self, key, default=None):
        try:
            return self.__getitem__(key, _ignore_default=True)
        except KeyError:
            return default
