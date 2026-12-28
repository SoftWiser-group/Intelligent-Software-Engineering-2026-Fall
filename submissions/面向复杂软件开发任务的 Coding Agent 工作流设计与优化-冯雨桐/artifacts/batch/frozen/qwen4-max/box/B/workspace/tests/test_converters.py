"""Slice 2 tests: converters, entry points, packaging contracts C10-C12."""

from pathlib import Path

import pytest

from box import Box, BoxError, BoxList, ConfigBox, DDBox, SBox, __version__, box_from_file, box_from_string
from box.box import _camel_killer, _get_dot_paths, _recursive_tuples
from box.converters import (
    BOX_PARAMETERS,
    _from_toml,
    _to_json,
    _to_msgpack,
    _to_toml,
    _to_yaml,
    toml_read_library,
    toml_write_library,
)

movie_data = {
    "movies": {
        "Spaceballs": {"imdb_stars": 7.1, "rating": "PG", "length": 96, "Director": "Mel Brooks"},
    }
}


def test_spec_imports():
    assert callable(_camel_killer) and callable(_get_dot_paths) and callable(_recursive_tuples)
    assert "default_box" in BOX_PARAMETERS and "box_namespace" in BOX_PARAMETERS
    assert isinstance(__version__, str)
    assert toml_read_library in ("tomllib", "tomli", "toml", None)
    assert toml_write_library in ("tomli_w", "toml", None)


def test_json_roundtrip(tmp_path):
    bx = Box(movie_data)
    json_str = bx.to_json(indent=2, sort_keys=True)
    assert Box.from_json(json_str) == bx
    target = tmp_path / "data.json"
    assert bx.to_json(target, indent=2) is None
    assert Box.from_json(filename=target) == bx
    assert box_from_file(Path(target), file_type="json") == bx
    assert box_from_string(json_str, file_type="json") == bx


def test_yaml_roundtrip(tmp_path):
    bx = Box(movie_data)
    yaml_str = bx.to_yaml(default_flow_style=False)
    assert Box.from_yaml(yaml_str) == bx
    target = tmp_path / "config.yaml"
    assert bx.to_yaml(target, default_flow_style=False) is None
    assert Box.from_yaml(filename=target) == bx
    assert box_from_file(target) == bx
    assert box_from_string(yaml_str, file_type="yaml") == bx


def test_toml_roundtrip(tmp_path):
    bx = Box(movie_data)
    toml_str = bx.to_toml()
    assert Box.from_toml(toml_str) == bx
    target = tmp_path / "settings.toml"
    assert bx.to_toml(target) is None
    assert Box.from_toml(filename=target) == bx
    assert box_from_file(target, file_type="toml") == bx
    assert _from_toml(_to_toml({"toml": [1, 2]}), key_name="toml") == [1, 2]


def test_msgpack_roundtrip(tmp_path):
    bx = Box(movie_data)
    packed = bx.to_msgpack()
    assert isinstance(packed, bytes)
    assert Box.from_msgpack(packed) == bx
    target = tmp_path / "data.msgpack"
    assert bx.to_msgpack(target) is None
    assert Box.from_msgpack(filename=target) == bx
    assert box_from_file(target) == bx


def test_converter_functions_direct():
    bx = Box(movie_data)
    assert _to_json(bx) == bx.to_json()
    assert isinstance(_to_yaml(bx), str)
    assert isinstance(_to_toml(bx), str)
    assert isinstance(_to_msgpack(bx), bytes)


def test_box_list_formats(tmp_path):
    bl = BoxList([{"a": 1, "b": "x"}, {"a": 2, "b": "y"}])
    assert BoxList.from_json(bl.to_json()) == bl
    multiline = bl.to_json(multiline=True)
    assert len(multiline.splitlines()) == 2
    assert BoxList.from_yaml(bl.to_yaml()) == bl
    assert BoxList.from_toml(bl.to_toml(key_name="my_list"), key_name="my_list") == bl
    assert BoxList.from_msgpack(bl.to_msgpack()) == bl
    csv_file = tmp_path / "data.csv"
    assert bl.to_csv(csv_file) is None
    assert BoxList.from_csv(filename=csv_file) == BoxList([{"a": "1", "b": "x"}, {"a": "2", "b": "y"}])
    assert box_from_file(csv_file) == BoxList.from_csv(filename=csv_file)
    assert BoxList.from_json(filename=None, json_string=bl.to_json()) == bl


def test_top_level_list_loading(tmp_path):
    target = tmp_path / "list.json"
    target.write_text('[{"a": 1}, {"a": 2}]')
    loaded = box_from_file(target)
    assert isinstance(loaded, BoxList)
    assert loaded[0].a == 1
    assert isinstance(Box.from_json('[{"a": 1}]'), BoxList)


def test_unknown_file_type(tmp_path):
    bad = tmp_path / "data.unknown"
    bad.write_text("stuff")
    with pytest.raises(BoxError):
        box_from_file(bad)
    with pytest.raises(BoxError):
        box_from_string("stuff", file_type="unknown")


def test_box_list_default_extend():
    bl = BoxList(box_dots=True, default_box=True)
    bl["[5].key"] = "value"
    assert len(bl) == 6
    assert bl["[5].key"] == "value"
    assert bl[5].key == "value"


def test_json_kwargs_and_unicode(tmp_path):
    bx = Box({"user": {"name": "管理员"}})
    out = bx.to_json(ensure_ascii=False)
    assert "管理员" in out
    target = tmp_path / "uni.json"
    bx.to_json(target, ensure_ascii=False, indent=2)
    assert Box.from_json(filename=target).user.name == "管理员"


def test_variants_exported():
    for cls in (Box, BoxList, ConfigBox, SBox, DDBox):
        assert isinstance(cls, type)


def test_multiprocessing_pickle():
    import pickle

    main_box = Box(a=4, b=5, c=6)
    restored = pickle.loads(pickle.dumps(main_box))
    assert isinstance(restored, Box)
    assert restored.a == 4
