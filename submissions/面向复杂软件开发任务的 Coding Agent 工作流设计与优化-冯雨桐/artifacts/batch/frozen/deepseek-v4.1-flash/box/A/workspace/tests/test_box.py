import copy
import pickle

import pytest

from box import (
    Box,
    BoxError,
    BoxKeyError,
    BoxList,
    ConfigBox,
    DDBox,
    SBox,
    box_from_file,
    box_from_string,
)
from box.box import _camel_killer, _get_dot_paths


def test_basic_box_and_attribute_access():
    data = Box({"user": {"name": "admin", "roles": ["admin", "user"]}})
    assert data.user.name == "admin"
    assert data["user"]["name"] == "admin"
    assert data.user.roles[0] == "admin"
    assert Box(one=1, two=2) == Box({"one": 1, "two": 2})


def test_safe_attributes_and_camel_killer():
    box = Box({"123-invalid": 1, "class": 2, "a b": 3})
    assert box.x123_invalid == 1
    assert box.xclass == 2
    assert box.a_b == 3
    assert _camel_killer("CamelCase") == "camel_case"
    killed = Box(camel_killer_box=True, conversion_box=False)
    killed.DeadCamel = 3
    assert killed["dead_camel"] == 3
    assert killed.dead_camel == 3


def test_default_box():
    box = Box(default_box=True, default_box_attr={"hi": "there"})
    assert box.key_88 == {"hi": "there"}
    assert box["test"] == {"hi": "there"}
    auto = Box(default_box=True)
    assert isinstance(auto.a, Box)
    assert auto.a.b is not None


def test_frozen_box_copy_pickle_hash():
    box = Box(frozen_box=True, a={"b": 1})
    with pytest.raises(BoxError):
        box.a = 2
    assert copy.copy(box) == box
    assert copy.deepcopy(box) == box
    assert pickle.loads(pickle.dumps(box)) == box
    assert hash(box) == hash(Box(frozen_box=True, a={"b": 1}))


def test_dot_access():
    box = Box(box_dots=True, default_box=True)
    box["a.b.c"] = 1
    assert box["a.b.c"] == 1
    assert box.a.b.c == 1
    assert "a.b.c" in box
    assert set(_get_dot_paths(box)) >= {"a", "a.b", "a.b.c"}


def test_merging_operators():
    first = Box(c=1, d={"sub": 1}, e=1)
    second = {"d": {"val": 2}, "e": 4}
    assert first + second == Box(c=1, d={"sub": 1, "val": 2}, e=4)
    assert first | second == Box(c=1, d={"val": 2}, e=4)
    assert Box(a=1, b=2) - Box(b=2) == Box(a=1)
    first += second
    assert first.d.val == 2


def test_box_list_and_serialization():
    users = BoxList([{"name": "Alice"}, {"name": "Bob"}])
    assert users[0].name == "Alice"
    users.append({"name": "Carol"})
    assert users[-1].name == "Carol"
    assert BoxList.from_json(users.to_json()) == users
    assert BoxList.from_yaml(users.to_yaml()) == users
    assert BoxList.from_toml(users.to_toml()) == users
    assert BoxList.from_msgpack(users.to_msgpack()) == users


def test_config_box():
    values = {
        "b0": "no",
        "b1": "yes",
        "b2": "True",
        "b3": "false",
        "i0": "34",
        "f0": "5.5",
        "l0": "4,5,6,7,8",
    }
    config = ConfigBox(bb=values)
    assert not config.bb.bool("b0")
    assert config.bb.bool("b1")
    assert config.bb.bool("b2")
    assert not config.bb.bool("b3")
    assert config.bb.int("i0") == 34
    assert config.bb.float("f0") == 5.5
    assert config.bb.list("l0") == [4, 5, 6, 7, 8]
    assert config.bb.getint("Hello!", 5) == 5
    assert config.bb.getfloat("Wooo", 4.4) == 4.4
    assert config.bb.getboolean("huh", True)


def test_shorthand_boxes():
    box = SBox({"inner": {"CamelCase": "Item"}}, camel_killer_box=True)
    assert isinstance(box.inner, SBox)
    assert box.inner.camel_case == "Item"
    dotted = DDBox()
    dotted.a.b = 1
    assert dotted["a.b"] == 1


def test_file_roundtrip(tmp_path):
    data = Box({"app": {"name": "demo", "ports": [80, 443]}})
    for suffix, writer, loader in (
        ("json", data.to_json, Box.from_json),
        ("yaml", data.to_yaml, Box.from_yaml),
        ("toml", data.to_toml, Box.from_toml),
        ("msgpack", data.to_msgpack, Box.from_msgpack),
    ):
        target = tmp_path / f"config.{suffix}"
        assert writer(target) is None
        assert loader(filename=target) == data
        assert box_from_file(target) == data
    assert box_from_string(data.to_json(), "json") == data
