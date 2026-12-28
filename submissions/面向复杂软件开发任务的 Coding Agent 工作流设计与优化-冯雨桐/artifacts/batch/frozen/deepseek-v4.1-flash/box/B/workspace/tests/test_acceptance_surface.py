"""Regression tests for the public API, I/O, and packaging surface."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

import box
from box import (
    Box,
    BoxError,
    BoxKeyError,
    BoxList,
    BoxTypeError,
    ConfigBox,
    DDBox,
    SBox,
    box_from_file,
    box_from_string,
)

ROOT = Path(__file__).resolve().parents[1]
STUBS = (
    "box.pyi",
    "box_list.pyi",
    "config_box.pyi",
    "converters.pyi",
    "exceptions.pyi",
    "from_file.pyi",
    "shorthand_box.pyi",
)


def test_public_api_and_packaging_files():
    assert box.__version__
    assert issubclass(BoxKeyError, (BoxError, KeyError))
    assert (ROOT / "setup.py").is_file()
    assert (ROOT / "box" / "py.typed").is_file()
    for stub in STUBS:
        path = ROOT / "box" / stub
        assert path.is_file(), stub
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    setup_text = (ROOT / "setup.py").read_text(encoding="utf-8")
    assert '"test": TestCommand' in setup_text
    assert "pytest.main" in setup_text


def test_core_containers_and_config_box():
    data = Box({"user": {"name": "admin"}, "items": [{"id": 1}]})
    assert data.user.name == "admin"
    assert isinstance(data.items(), type({}.items()))
    assert isinstance(data["items"], BoxList)
    safe = SBox({"inner": {"x": 1}})
    assert isinstance(safe.inner, SBox)
    assert safe.missing is None
    assert safe.inner.missing is None
    dotted = Box({"a": {"b": 1}}, box_dots=True)
    assert dotted.get("a.b") == 1
    assert dotted.get("a.missing", "fallback") == "fallback"
    assert "a.missing" not in dotted
    assert Box({"a": {"b": None}}, box_dots=True, default_box=True).get("a.b", "fallback") is None
    dd = DDBox()
    dd.a.b = 2
    assert dd.a.b == 2
    cfg = ConfigBox({"yes": "yes", "no": "no", "n": "5", "f": "2.5", "values": "1,2,3"})
    assert cfg.bool("yes") is True
    assert cfg.bool("no") is False
    assert cfg.int("n") == 5
    assert cfg.float("f") == 2.5
    assert cfg.list("values") == [1, 2, 3]
    assert cfg.getint("missing", 9) == 9
    with pytest.raises(BoxError):
        cfg.int("yes")


def test_json_file_and_string_helpers(tmp_path):
    payload = json.dumps({"user": {"name": "admin"}, "numbers": [1, 2]})
    assert box_from_string(payload) == json.loads(payload)
    assert box_from_string(payload, file_type="json") == json.loads(payload)
    path = tmp_path / "data.json"
    path.write_text(payload, encoding="utf-8")
    assert box_from_file(path).user.name == "admin"
    assert box_from_file(path, file_type="json").user.name == "admin"
    with pytest.raises(BoxError):
        box_from_file(tmp_path / "unknown.data")
    with pytest.raises(BoxError):
        box_from_file(path, file_type="not-a-format")


def test_atomic_failure_preserves_destination(tmp_path):
    destination = tmp_path / "settings.json"
    destination.write_text('{"old": true}', encoding="utf-8")
    broken = Box({"value": object()})
    with pytest.raises(BoxTypeError):
        broken.to_json(destination)
    assert destination.read_text(encoding="utf-8") == '{"old": true}'
    assert not list(tmp_path.glob(".box-*"))

    with pytest.raises(UnicodeEncodeError):
        Box({"value": "✓"}).to_json(destination, encoding="ascii")
    assert destination.read_text(encoding="utf-8") == '{"old": true}'
    assert not list(tmp_path.glob(".box-*"))


def test_optional_format_round_trips(tmp_path):
    data = Box({"section": {"enabled": True, "items": [1, 2]}})

    pytest.importorskip("yaml")
    assert Box.from_yaml(data.to_yaml()).section.enabled is True
    yaml_path = tmp_path / "data.yaml"
    data.to_yaml(yaml_path)
    assert box_from_file(yaml_path).section.enabled is True

    pytest.importorskip("tomli_w")
    assert Box.from_toml(data.to_toml()).section.enabled is True
    toml_path = tmp_path / "data.toml"
    data.to_toml(toml_path)
    assert box_from_file(toml_path).section.enabled is True

    msgpack = pytest.importorskip("msgpack")
    assert msgpack is not None
    assert Box.from_msgpack(data.to_msgpack()).section.enabled is True


def test_box_list_csv_round_trip(tmp_path):
    rows = BoxList([{"name": "Ada", "role": "admin"}, {"name": "Grace", "role": "user"}])
    text = rows.to_csv()
    restored = BoxList.from_csv(text)
    assert [row.name for row in restored] == ["Ada", "Grace"]
    path = tmp_path / "rows.csv"
    rows.to_csv(path)
    assert BoxList.from_csv(filename=path)[1].role == "user"
