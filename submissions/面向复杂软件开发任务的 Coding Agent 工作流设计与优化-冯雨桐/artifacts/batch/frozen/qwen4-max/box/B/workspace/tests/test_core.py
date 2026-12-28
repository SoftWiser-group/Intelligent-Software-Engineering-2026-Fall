"""Slice 1 tests: core engine contracts C1-C9 plus variants."""

import pickle

import pytest

from box import Box, BoxError, BoxKeyError, BoxList, BoxTypeError, ConfigBox, DDBox, SBox
from box.box import _camel_killer, _get_dot_paths, _recursive_tuples


# C1: recursive conversion + dot access + safe attrs
def test_basic_box():
    a = Box(one=1, two=2, three=3)
    b = Box({"one": 1, "two": 2, "three": 3})
    c = Box(zip(["one", "two", "three"], [1, 2, 3]))
    assert a == b == c


def test_dot_access_recursive():
    bx = Box({"user": {"name": "admin"}})
    assert bx.user.name == "admin"
    assert isinstance(bx.user, Box)
    data = {"users": [{"name": "Alice", "settings": {"theme": "dark"}}]}
    assert Box(data).users[0].settings.theme == "dark"


def test_safe_attr():
    bx = Box({"class": 1, "123-invalid": 2, "with space": 3})
    assert bx._safe_attr("class") == "xclass"
    assert bx._safe_attr("123-invalid") == "x123_invalid"
    assert bx.xclass == 1
    assert bx.x123_invalid == 2
    assert bx.with_space == 3
    assert Box({"Robin Hood: Men in Tights": {"imdb stars": 6.7}}).Robin_Hood_Men_in_Tights.imdb_stars == 6.7


def test_to_dict_roundtrip():
    data = {"a": {"b": [{"c": 1}, [2, 3]]}}
    bx = Box(data)
    assert bx.to_dict() == data
    assert type(bx.to_dict()["a"]) is dict
    assert type(bx.to_dict()["a"]["b"]) is list


# C2: configuration
def test_box_config():
    bx = Box(default_box=True, box_dots=True, box_namespace=("app", "config"))
    assert bx._box_config["default_box"] is True
    assert bx._box_config["box_namespace"] == ("app", "config")
    with pytest.raises(BoxError):
        Box(box_duplicates="bad-mode")


def test_box_duplicates():
    with pytest.raises(BoxError):
        Box({"a b": 1, "a-b": 2}, box_duplicates="error")
    with pytest.warns(UserWarning):
        Box({"a b": 1, "a-b": 2}, box_duplicates="warn")


# C3: default box
def test_default_box():
    bx = Box(default_box=True, default_box_attr={"hi": "there"})
    assert bx.key_88 == {"hi": "there"}
    assert bx["test"] == {"hi": "there"}
    plain = Box(default_box=True)
    assert isinstance(plain.missing.deeper, Box)
    assert "missing" in plain
    with pytest.raises(BoxKeyError):
        plain.__fake__
    with pytest.raises(BoxKeyError):
        plain["_fake_"]
    scalar = Box(default_box=True, default_box_attr=5)
    assert scalar.whatever == 5
    assert "whatever" not in scalar
    no_create = Box(default_box=True, default_box_create_on_get=False)
    assert isinstance(no_create.missing, Box)
    assert "missing" not in no_create


def test_default_box_none_transform():
    bx = Box({"a": None}, default_box=True)
    assert isinstance(bx.a, Box)
    bx2 = Box({"a": None}, default_box=True, default_box_none_transform=False)
    assert bx2.a is None


# C4: frozen box
def test_frozen_box():
    bx = Box({"a": {"b": 1}}, frozen_box=True)
    assert bx.a.b == 1
    assert hash(bx) == hash(Box({"a": {"b": 1}}, frozen_box=True))
    for op in (
        lambda: bx.__setitem__("c", 2),
        lambda: setattr(bx, "c", 2),
        lambda: bx.update(c=2),
        lambda: bx.pop("a"),
        lambda: bx.clear(),
        lambda: bx.setdefault("z", 1),
    ):
        with pytest.raises(BoxError):
            op()
    with pytest.raises(BoxError):
        bx.a.c = 2


# C5: camel killer
def test_camel_killer():
    kill_box = Box(camel_killer_box=True, conversion_box=False)
    kill_box.DeadCamel = 3
    assert kill_box["dead_camel"] == 3
    assert kill_box.dead_camel == 3
    assert _camel_killer("HTTPResponse") == "http_response"
    assert _camel_killer("already_snake") == "already_snake"
    assert Box({"CamelCase": "Item"}, camel_killer_box=True).camel_case == "Item"
    config = Box(camel_killer_box=True)
    config.userName = "admin"
    assert config["user_name"] == "admin"


# C6: box dots
def test_box_dots():
    bx = Box({"a": {"b": [{"c": 1}]}}, box_dots=True)
    assert bx["a.b[0].c"] == 1
    bx["a.b[0].c"] = 5
    assert bx.a.b[0].c == 5
    bx2 = Box(box_dots=True, default_box=True)
    bx2["x.y.z"] = 7
    assert bx2["x.y.z"] == 7
    with pytest.raises(BoxKeyError):
        Box({"a": 1}, box_dots=True)["a.b.c"]


def test_get_dot_paths():
    bx = Box({"a": {"b": 1}, "l": [{"c": 2}, [3, 4]]})
    paths = list(_get_dot_paths(bx))
    assert "a" in paths and "a.b" in paths
    assert "l[0].c" in paths and "l[1][0]" in paths and "l[1][1]" in paths


# C7: merge operations
def test_add_boxes():
    b = Box(c=1, d={"sub": 1}, e=1)
    c = dict(d={"val": 2}, e=4)
    assert b + c == Box(c=1, d={"sub": 1, "val": 2}, e=4)
    b += c
    assert b == Box(c=1, d={"sub": 1, "val": 2}, e=4)


def test_sub_and_or():
    box3 = Box(a=1, b=2, c=3)
    box4 = Box(b=2, c=3)
    assert box3 - box4 == Box(a=1)
    box1 = Box(c=1, d={"sub": 1}, e=1)
    box2 = dict(d={"val": 2}, e=4)
    assert box1 | box2 == Box(c=1, d={"val": 2}, e=4)
    box1 |= box2
    assert box1 == Box(c=1, d={"val": 2}, e=4)


def test_merge_update_lists():
    bx = Box(a={"b": [1, 2]})
    bx.merge_update({"a": {"b": [2, 3]}}, box_merge_lists="extend")
    assert bx.a.b == [1, 2, 2, 3]
    bx2 = Box(a={"b": [1, 2]})
    bx2.merge_update({"a": {"b": [2, 3]}}, box_merge_lists="unique")
    assert bx2.a.b == [1, 2, 3]
    bx3 = Box(a={"b": [1, 2]})
    bx3.merge_update({"a": {"b": [9]}})
    assert bx3.a.b == [9]


# C8: recast / intact / tuples
def test_recast():
    bx = Box(box_recast={"id": int, "score": float})
    bx.id = "123"
    bx.score = "95.5"
    assert bx.id == 123 and type(bx.id) is int
    assert bx.score == 95.5
    with pytest.raises(BoxTypeError):
        bx.id = "invalid"


def test_intact_types_and_tuples():
    class MyDict(dict):
        pass

    md = MyDict(a=1)
    bx = Box({"keep": md}, box_intact_types=(MyDict,))
    assert bx["keep"] is md
    tb = Box({"t": ({"a": 1}, [{"b": 2}])}, modify_tuples_box=True)
    assert tb.t[0].a == 1
    assert tb.t[1][0].b == 2
    assert isinstance(_recursive_tuples(({"a": 1},), Box)[0], Box)


# C9: exceptions
def test_exceptions():
    assert issubclass(BoxKeyError, BoxError)
    assert issubclass(BoxKeyError, KeyError)
    assert issubclass(BoxTypeError, BoxError)
    bx = Box()
    with pytest.raises(BoxKeyError):
        bx.non_existent_key
    with pytest.raises(BoxKeyError):
        bx["nope"]
    object.__delattr__(bx, "_box_config")
    with pytest.raises(BoxError, match="_box_config key must exist"):
        bx.anything


# Variants (C12 partial)
def test_config_box():
    g = {"b0": "no", "b1": "yes", "b2": "True", "b3": "false", "i0": "34", "f0": "5.5", "l0": "4,5,6,7,8"}
    cns = ConfigBox(bb=g)
    assert not cns.bb.bool("b0")
    assert cns.bb.bool("b1")
    assert cns.bb.bool("b2")
    assert not cns.bb.bool("b3")
    assert cns.bb.int("i0") == 34
    assert cns.bb.float("f0") == 5.5
    assert cns.bb.list("l0") == [4, 5, 6, 7, 8]
    assert cns.bb.getint("Hello!", 5) == 5
    assert cns.bb.getfloat("Wooo", 4.4) == 4.4
    assert cns.bb.getboolean("huh", True) is True
    assert isinstance(cns.bb, ConfigBox)


def test_config_box_default_chain():
    config = ConfigBox(default_box=True, default_box_attr=ConfigBox)
    config.database.host = "localhost"
    config.database.port = 5432
    assert config["database"]["host"] == "localhost"
    assert config.database.port == 5432


def test_sbox():
    pbox = SBox({"inner": {"CamelCase": "Item"}}, camel_killer_box=True)
    assert isinstance(pbox.inner, SBox)
    assert pbox.inner.camel_case == "Item"


def test_ddbox():
    dd = DDBox(a=1)
    assert dd.a == 1
    assert isinstance(dd.missing, DDBox)
    assert isinstance(dd["missing"], DDBox)
    assert isinstance(DDBox({}).missing_branch, DDBox)
    assert isinstance(dd.a_missing.b_missing, DDBox)
    dd.deep.branch.value = 7
    assert dd["deep"]["branch"]["value"] == 7
    assert isinstance(DDBox({"inner": {"x": 1}}).inner, DDBox)
    # Explicit default_box_attr overrides still work
    assert DDBox(a=1, default_box_attr=None).missing is None
    assert DDBox(a=1, default_box_attr=5).missing == 5


def test_box_list():
    new_list = BoxList({"item": x} for x in range(0, 10))
    new_list.extend([{"item": 22}])
    assert new_list[-1].item == 22
    new_list.append({"item": 33})
    assert isinstance(new_list[0], Box)
    assert new_list.to_list()[0] == {"item": 0}
    users = BoxList([{"name": "Alice", "role": "admin"}])
    assert users[0].name == "Alice"
    nested = BoxList([{"key": {"sub": 1}}, [1, 2]], box_dots=True)
    assert nested["[0].key.sub"] == 1
    assert nested[0, "key", "sub"] == 1
    assert nested["[1][0]"] == 1
    assert "[0].key.sub" in nested._dotted_helper()


def test_pickle_roundtrip():
    bx = Box({"a": {"b": [1, {"c": 2}]}}, camel_killer_box=True)
    loaded = pickle.loads(pickle.dumps(bx))
    assert loaded == bx
    assert loaded._box_config["camel_killer_box"] is True
    bl = BoxList([{"a": 1}])
    assert pickle.loads(pickle.dumps(bl)) == bl
    frozen = Box({"a": 1}, frozen_box=True)
    assert pickle.loads(pickle.dumps(frozen)) == frozen
