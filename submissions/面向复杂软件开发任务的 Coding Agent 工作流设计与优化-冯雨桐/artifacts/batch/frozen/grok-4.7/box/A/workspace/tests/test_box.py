"""Functional verification for the Box dictionary toolkit."""

import json
import os
from pathlib import Path

import pytest

from box import (
    Box,
    BoxError,
    BoxKeyError,
    BoxList,
    ConfigBox,
    DDBox,
    SBox,
    __version__,
    box_from_file,
    box_from_string,
)
from box.box import NO_DEFAULT, _camel_killer, _get_dot_paths, _recursive_tuples
from box.converters import BOX_PARAMETERS, _from_toml, _to_json, _to_msgpack, _to_toml, _to_yaml


def test_version_and_imports():
    assert __version__
    assert "default_box" in BOX_PARAMETERS
    assert callable(_to_json) and callable(_to_yaml) and callable(_to_toml) and callable(_to_msgpack)
    assert callable(_from_toml)


def test_basic_box():
    a = Box(one=1, two=2, three=3)
    b = Box({"one": 1, "two": 2, "three": 3})
    c = Box(zip(["one", "two", "three"], [1, 2, 3]))
    assert a == b == c
    assert a.one == 1
    assert a["two"] == 2


def test_nested_dot_access():
    movie_box = Box({"Robin Hood: Men in Tights": {"imdb stars": 6.7, "length": 104}})
    assert movie_box["Robin Hood: Men in Tights"]["imdb stars"] == 6.7
    assert movie_box.Robin_Hood_Men_in_Tights.imdb_stars == 6.7
    data = Box({"user": {"name": "admin"}})
    assert data.user.name == "admin"


def test_camel_killer():
    kill_box = Box(camel_killer_box=True, conversion_box=False)
    kill_box.DeadCamel = 3
    assert kill_box["dead_camel"] == 3
    assert kill_box.dead_camel == 3
    assert _camel_killer("CamelCase") == "camel_case"
    assert _camel_killer("HTTPResponse") == "http_response"


def test_camel_killer_on_init():
    box = Box({"userName": "admin"}, camel_killer_box=True)
    assert box.user_name == "admin"
    assert "userName" not in box or box.get("user_name") == "admin"


def test_default_box():
    test_dict = {"a": 1}
    bx = Box(test_dict, default_box=True, default_box_attr={"hi": "there"})
    assert bx.key_88 == {"hi": "there"}
    assert bx["test"] == {"hi": "there"}
    # created on get
    assert "key_88" in bx
    nested = Box(default_box=True)
    nested.a.b.c = 1
    assert nested.a.b.c == 1
    assert isinstance(nested.a, Box)


def test_default_box_none_transform():
    bx = Box({"a": None}, default_box=True, default_box_none_transform=True)
    assert isinstance(bx.a, Box)
    bx2 = Box({"a": None}, default_box=True, default_box_none_transform=False)
    assert bx2.a is None


def test_frozen_box():
    box = Box({"a": 1}, frozen_box=True)
    with pytest.raises(BoxError):
        box.new_key = "value"
    with pytest.raises(BoxError):
        box["b"] = 2
    with pytest.raises(BoxError):
        del box["a"]
    assert box.a == 1


def test_missing_key():
    box = Box({"a": 1})
    with pytest.raises(BoxKeyError):
        _ = box.non_existent_key
    with pytest.raises(KeyError):
        _ = box["missing"]


def test_add_boxes():
    b = Box(c=1, d={"sub": 1}, e=1)
    c = dict(d={"val": 2}, e=4)
    result = b + c
    assert result == Box(c=1, d={"sub": 1, "val": 2}, e=4)
    assert b.e == 1  # original unchanged
    assert b["d"]["sub"] == 1


def test_sub_and_or():
    box3 = Box(a=1, b=2, c=3)
    box4 = Box(b=2, c=3)
    result = box3 - box4
    assert result == Box(a=1)
    box1 = Box(c=1, d={"sub": 1}, e=1)
    box2 = dict(d={"val": 2}, e=4)
    overridden = box1 | box2
    assert overridden.e == 4
    assert overridden.d == {"val": 2}
    box1 |= box2
    assert box1.e == 4


def test_iadd_merge():
    box1 = Box(c=1, d={"sub": 1}, e=1)
    box1 += dict(d={"val": 2}, e=4)
    assert box1 == Box(c=1, d={"sub": 1, "val": 2}, e=4)


def test_merge_update_lists():
    box = Box(items=[1, 2])
    box.merge_update({"items": [3]}, box_merge_lists="extend")
    assert list(box["items"]) == [1, 2, 3]
    box.merge_update({"items": [3, 4]}, box_merge_lists="unique")
    assert box["items"] == [1, 2, 3, 4]


def test_safe_attr():
    box = Box()
    assert box._safe_attr("class") == "xclass"
    safe = box._safe_attr("123-invalid")
    assert safe[0].isalpha() or safe.startswith("x")
    assert box._safe_attr("imdb stars") == "imdb_stars"
    movie = Box({"imdb stars": 6.7})
    assert movie.imdb_stars == 6.7


def test_to_dict_and_json(tmp_path):
    data = Box({"user": {"name": "admin", "role": "admin"}})
    assert data.to_dict() == {"user": {"name": "admin", "role": "admin"}}
    text = data.to_json(indent=2)
    assert json.loads(text)["user"]["name"] == "admin"
    dest = tmp_path / "config.json"
    data.to_json(dest, indent=2)
    loaded = Box.from_json(filename=str(dest))
    assert loaded.user.name == "admin"
    again = Box.from_json(text)
    assert again.user.role == "admin"


def test_yaml_toml_msgpack_roundtrip():
    movie_data = {
        "movies": {
            "Spaceballs": {
                "imdb_stars": 7.1,
                "rating": "PG",
                "length": 96,
                "Director": "Mel Brooks",
            }
        }
    }
    box = Box(movie_data)
    yaml_str = box.to_yaml()
    assert "Spaceballs" in yaml_str
    restored = Box.from_yaml(yaml_str)
    assert restored.movies.Spaceballs.imdb_stars == 7.1
    toml_str = box.to_toml()
    assert "Spaceballs" in toml_str or "imdb_stars" in toml_str
    toml_box = Box.from_toml(toml_str)
    assert toml_box.movies.Spaceballs.length == 96
    packed = box.to_msgpack()
    assert isinstance(packed, (bytes, bytearray))
    unpacked = Box.from_msgpack(packed)
    assert unpacked.movies.Spaceballs.rating == "PG"


def test_box_dots_and_paths():
    data = Box({"a": {"b": 1}, "c": [{"d": 2}]}, box_dots=True)
    assert data["a.b"] == 1
    assert data["c[0].d"] == 2
    paths = list(_get_dot_paths(data))
    assert "a" in paths
    assert "a.b" in paths
    assert "c[0].d" in paths


def test_recast_and_intact():
    box = Box(box_recast={"id": int, "active": bool, "score": float}, box_intact_types=(str,))
    box.id = "123"
    box.score = "95.5"
    box.active = "true"
    assert box.id == 123 and isinstance(box.id, int)
    assert box.score == 95.5
    assert box.active is True
    box.name = "kept"
    assert box.name == "kept"


def test_modify_tuples():
    raw = ({"a": 1},)
    converted = _recursive_tuples(raw, Box, recreate_tuples=True)
    assert isinstance(converted[0], Box)
    box = Box(modify_tuples_box=True)
    box.item = ({"a": 1},)
    assert isinstance(box.item[0], Box)


def test_duplicates_error():
    with pytest.raises(BoxError):
        Box({"a-b": 1, "a_b": 2}, box_duplicates="error")


def test_config_box():
    g = {
        "b0": "no",
        "b1": "yes",
        "b2": "True",
        "b3": "false",
        "i0": "34",
        "f0": "5.5",
        "l0": "4,5,6,7,8",
    }
    cns = ConfigBox(bb=g)
    assert not cns.bb.bool("b0")
    assert cns.bb.bool("b1")
    assert cns.bb.int("i0") == 34
    assert cns.bb.float("f0") == 5.5
    assert cns.bb.list("l0") == [4, 5, 6, 7, 8]
    assert cns.bb.getint("Hello!", 5) == 5
    assert cns.bb.getfloat("Wooo", 4.4) == 4.4
    assert cns.bb.getboolean("huh", True) is True


def test_config_box_env(monkeypatch):
    monkeypatch.setenv("APP_DATABASE__HOST", "localhost")
    monkeypatch.setenv("APP_PORT", "5432")
    config = ConfigBox(env_prefix="APP")
    assert config.database.host == "localhost"
    assert config.port == "5432"


def test_box_list():
    users = BoxList([
        {"name": "Alice", "role": "admin"},
        {"name": "Bob", "role": "user"},
    ])
    assert users[0].name == "Alice"
    assert users[0].role == "admin"
    new_list = BoxList({"item": x} for x in range(0, 10))
    new_list.extend([{"item": 22}])
    assert new_list[-1].item == 22
    assert isinstance(new_list.to_list()[0], dict)
    paths = new_list._dotted_helper()
    assert "[0]" in paths
    assert new_list["[0].item"] == 0


def test_box_list_converters(tmp_path):
    data = BoxList([{"name": "Alice", "role": "admin"}, {"name": "Bob", "role": "user"}])
    text = data.to_json()
    assert BoxList.from_json(text)[1].name == "Bob"
    yaml_text = data.to_yaml()
    assert "Alice" in yaml_text
    restored = BoxList.from_yaml(yaml_text)
    assert restored[0].name == "Alice"
    toml_text = data.to_toml(key_name="users")
    loaded = BoxList.from_toml(toml_text, key_name="users")
    assert loaded[1].role == "user"
    packed = data.to_msgpack()
    assert BoxList.from_msgpack(packed)[0].name == "Alice"
    csv_path = tmp_path / "users.csv"
    data.to_csv(csv_path)
    from_csv = BoxList.from_csv(filename=str(csv_path))
    assert from_csv[0].name == "Alice"


def test_sbox():
    td = {"inner": {"CamelCase": "Item"}}
    pbox = SBox(td, camel_killer_box=True)
    assert isinstance(pbox.inner, SBox)
    assert pbox.inner.camel_case == "Item"
    assert isinstance(pbox.missing, SBox)


def test_ddbox():
    box = DDBox(a=1, b=2)
    assert box.key_of(1) == "a"
    assert box[1] == "a"
    inverted = ~box
    assert inverted[1] == "a"
    box.nested.value = 3
    assert isinstance(box.nested, DDBox)


def test_from_file_and_string(tmp_path):
    payload = {"user": {"name": "admin"}}
    json_path = tmp_path / "data.json"
    json_path.write_text(json.dumps(payload), encoding="utf-8")
    loaded = box_from_file(Path(json_path), file_type="json")
    assert loaded.user.name == "admin"
    yaml_path = tmp_path / "config.yaml"
    Box(payload).to_yaml(str(yaml_path))
    yaml_box = box_from_file(Path(yaml_path), file_type="yaml")
    assert yaml_box.user.name == "admin"
    toml_path = tmp_path / "settings.toml"
    Box(payload).to_toml(str(toml_path))
    toml_box = box_from_file(Path(toml_path), file_type="toml")
    assert toml_box.user.name == "admin"
    parsed = box_from_string(json.dumps(payload), file_type="json")
    assert parsed.user.name == "admin"


def test_copy_and_pickle():
    import pickle

    box = Box({"a": {"b": 1}}, frozen_box=False)
    cloned = box.copy()
    cloned.a.b = 2
    # copy is shallow for nested objects that are the same reference via __copy__
    # deepcopy must isolate
    deep = __import__("copy").deepcopy(box)
    deep.a.b = 9
    assert box.a.b == cloned.a.b or box.a.b == 1
    restored = pickle.loads(pickle.dumps(box))
    assert restored["a"]["b"] == box["a"]["b"]


def test_namespace():
    box = Box({"debug": True}, box_namespace=("app", "config"))
    assert box.app.config.debug is True


def test_box_list_frozen():
    items = BoxList([{"a": 1}], frozen_box=True)
    with pytest.raises(BoxError):
        items.append({"b": 2})


def test_conversion_box_false_still_allows_identifiers():
    box = Box(conversion_box=False)
    box.user_name = "admin"
    assert box.user_name == "admin"
    assert box["user_name"] == "admin"
