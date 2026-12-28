"""Format methods shared by Box and BoxList."""

from collections.abc import Mapping

from . import converters
from .exceptions import BoxTypeError


class _Serialization:
    def _serialization_data(self):
        return self.to_list() if isinstance(self, list) else self.to_dict()

    @classmethod
    def _from_data(cls, data, options):
        expected = list if issubclass(cls, list) else Mapping
        if not isinstance(data, expected):
            shape = "list" if expected is list else "mapping"
            raise BoxTypeError(f"{cls.__name__} requires a {shape}, got {type(data).__name__}")
        return cls(data, **options)

    def to_json(self, filename=None, encoding="utf-8", errors="strict", **json_kwargs):
        """Serialize to JSON or, for lists, JSON Lines with multiline=True."""
        return converters._to_json(self._serialization_data(), filename, encoding, errors,
                                   **json_kwargs)

    @classmethod
    def from_json(cls, json_string=None, filename=None, encoding="utf-8", errors="strict",
                  **json_kwargs):
        options, kwargs = converters._split_options(json_kwargs)
        data = converters._from_json(json_string, filename, encoding, errors, **kwargs)
        return cls._from_data(data, options)

    def to_yaml(self, filename=None, encoding="utf-8", errors="strict", **yaml_kwargs):
        """Serialize using an optional safe YAML backend."""
        return converters._to_yaml(self._serialization_data(), filename, encoding, errors,
                                   **yaml_kwargs)

    @classmethod
    def from_yaml(cls, yaml_string=None, filename=None, encoding="utf-8", errors="strict",
                  **yaml_kwargs):
        options, kwargs = converters._split_options(yaml_kwargs)
        data = converters._from_yaml(yaml_string, filename, encoding, errors, **kwargs)
        return cls._from_data(data, options)

    def to_toml(self, filename=None, encoding="utf-8", errors="strict", *, key_name="box_list",
                **toml_kwargs):
        """Serialize to TOML, storing top-level lists under key_name."""
        data = self._serialization_data()
        if isinstance(self, list):
            data = {key_name: data}
        return converters._to_toml(data, filename, encoding, errors, **toml_kwargs)

    @classmethod
    def from_toml(cls, toml_string=None, filename=None, encoding="utf-8", errors="strict", *,
                  key_name="box_list", **toml_kwargs):
        options, kwargs = converters._split_options(toml_kwargs)
        data = converters._from_toml(toml_string, filename, encoding, errors, **kwargs)
        if issubclass(cls, list):
            data = converters._toml_list(data, key_name)
        return cls._from_data(data, options)

    def to_msgpack(self, filename=None, **msgpack_kwargs):
        """Serialize to MessagePack bytes or a binary file."""
        return converters._to_msgpack(self._serialization_data(), filename, **msgpack_kwargs)

    @classmethod
    def from_msgpack(cls, msgpack_bytes=None, filename=None, **msgpack_kwargs):
        options, kwargs = converters._split_options(msgpack_kwargs)
        data = converters._from_msgpack(msgpack_bytes, filename, **kwargs)
        return cls._from_data(data, options)
