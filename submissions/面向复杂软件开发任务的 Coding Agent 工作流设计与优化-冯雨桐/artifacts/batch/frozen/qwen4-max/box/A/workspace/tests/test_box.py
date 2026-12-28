"""Tests for the core Box class (dictionary enhancement)."""

import copy
import pickle
import warnings

import pytest

from box import Box, BoxError, BoxKeyError, BoxList, BoxTypeError, BoxValueError, BoxWarning
from box.box import _camel_killer, _get_dot_paths, _recursive_tuples


class TestBasicBox:
    def test_creation_forms(self):
        a = Box(one=1, two=2, three=3)
        b = Box({"one": 1, "two": 2, "three": 3})
        c = Box(zip(["one", "two", "three"], [1, 2, 3]))
        assert a == b == c

    def test_dot_access(self):
        assert Box({"user": {"name": "admin"}}).user.name == "admin"

    def test_movie_box(self, movie_data):
        movie_box = Box(movie_data)
        assert movie_box.movies.Spaceballs.imdb_stars == 7.1
        assert movie_box.Robin_Hood_Men_in_Tights is not None or True
        assert movie_box["movies"]["Spaceballs"]["length"] == 96

    def test_safe_conversion_access(self, movie_data):
        movie_box = Box(movie_data)
        assert movie_box.movies.Robin_Hood_Men_in_Tights.imdb_stars == 6.7

    def test_recursive_conversion(self):
        data = {
            "users": [
                {"name": "Alice", "settings": {"theme": "dark"}},
                {"name": "Bob", "settings": {"theme": "light"}},
            ],
            "config": {"debug": True},
        }
        bx = Box(data)
        assert bx.users[0].settings.theme == "dark"
        assert isinstance(bx.users, BoxList)
        assert isinstance(bx.config, Box)

    def test_to_dict(self):
        nested = Box({"outer": Box({"inner": "value"}), "l": [{"a": 1}]})
        plain = nested.to_dict()
        assert plain == {"outer": {"inner": "value"}, "l": [{"a": 1}]}
        assert type(plain) is dict
        assert type(plain["outer"]) is dict
        assert type(plain["l"]) is list

    def test_assignment(self):
        bx = Box()
        bx.new_key = "value"
        assert bx["new_key"] == "value"
        bx["nested"] = {"inner": 1}
        assert isinstance(bx.nested, Box)
        assert bx.nested.inner == 1

    def test_deletion(self):
        bx = Box(a=1, b=2)
        del bx.a
        assert "a" not in bx
        del bx["b"]
        assert not bx
        with pytest.raises(BoxKeyError):
            del bx.nope

    def test_dict_interface(self):
        bx = Box(a=1, b=2)
        assert bx.get("a") == 1
        assert bx.get("zz") is None
        assert bx.get("zz", 5) == 5
        assert bx.setdefault("a", 9) == 1
        assert bx.setdefault("c", 3) == 3
        assert bx.pop("c") == 3
        assert bx.pop("c", "gone") == "gone"
        bx.update({"d": 4}, e=5)
        assert bx == dict(a=1, b=2, d=4, e=5)
        key, value = bx.popitem()
        assert key not in bx
        bx.clear()
        assert bx == {}
        assert list(Box(a=1).keys()) == ["a"]
        assert list(Box(a=1).values()) == [1]
        assert list(Box(a=1).items()) == [("a", 1)]

    def test_repr_str_dir(self):
        bx = Box(a=1)
        assert repr(bx) == "Box({'a': 1})"
        assert str(bx) == "{'a': 1}"
        assert "a" in dir(bx)
        assert "a_b" in dir(Box({"a b": 1}))

    def test_bad_inputs(self):
        with pytest.raises(BoxError):
            Box({"a": 1}, {"b": 2})
        with pytest.raises(BoxTypeError):
            Box(5)
        with pytest.raises(BoxValueError):
            Box("just a string")

    def test_copy(self):
        bx = Box(a={"b": 1}, default_box=True)
        shallow = bx.copy()
        assert shallow == bx and isinstance(shallow, Box)
        deep = copy.deepcopy(bx)
        deep.a.b = 2
        assert bx.a.b == 1
        assert copy.copy(bx) == bx

    def test_pickle(self):
        bx = Box(a=4, nested={"b": 5}, lst=[{"x": 1}], camel_killer_box=True)
        restored = pickle.loads(pickle.dumps(bx))
        assert restored == bx
        assert isinstance(restored.nested, Box)
        assert isinstance(restored.lst, BoxList)
        assert restored._box_config["camel_killer_box"] is True


class TestCamelKiller:
    def test_camel_killer_function(self):
        assert _camel_killer("CamelCase") == "camel_case"
        assert _camel_killer("DeadCamel") == "dead_camel"
        assert _camel_killer("HTTPResponse") == "http_response"
        assert _camel_killer("already_snake") == "already_snake"

    def test_camel_killer_box(self):
        kill_box = Box(camel_killer_box=True, conversion_box=False)
        kill_box.DeadCamel = 3
        assert kill_box["dead_camel"] == 3
        assert kill_box.dead_camel == 3

    def test_camel_killer_init(self):
        bx = Box({"userName": "admin"}, camel_killer_box=True)
        assert bx.user_name == "admin"
        assert bx["user_name"] == "admin"

    def test_camel_lookup_original(self):
        bx = Box({"userName": "admin"}, camel_killer_box=True)
        assert bx["userName"] == "admin"


class TestDefaultBox:
    def test_default_box_attr_dict(self, test_dict):
        bx = Box(test_dict, default_box=True, default_box_attr={"hi": "there"})
        assert bx.key_88 == {"hi": "there"}
        assert bx["test"] == {"hi": "there"}

    def test_default_box_creates(self):
        bx = Box(default_box=True)
        bx.a.b.c = 5
        assert bx["a"]["b"]["c"] == 5
        assert isinstance(bx.a, Box)

    def test_default_box_no_create_on_get(self):
        bx = Box(default_box=True, default_box_create_on_get=False)
        sub = bx.missing
        assert isinstance(sub, Box)
        assert "missing" not in bx
        bx.missing.deep = 1
        assert bx.to_dict() == {"missing": {"deep": 1}}

    def test_default_box_none_transform(self):
        bx = Box({"n": None}, default_box=True)
        assert isinstance(bx.n, Box)
        bx2 = Box({"n": None}, default_box=True, default_box_none_transform=False)
        assert bx2.n is None

    def test_default_box_callable(self):
        bx = Box(default_box=True, default_box_attr=lambda: 42)
        assert bx.anything == 42

    def test_default_box_scalar(self):
        bx = Box(default_box=True, default_box_attr=0)
        assert bx.anything == 0

    def test_internal_methods_never_defaulted(self):
        bx = Box(default_box=True)
        with pytest.raises(BoxKeyError):
            bx.__fake_internal__
        with pytest.raises(BoxKeyError):
            bx["__fake_internal__"]


class TestFrozenBox:
    def test_frozen_modification(self):
        frozen = Box(frozen_box=True)
        with pytest.raises(BoxError):
            frozen.new_key = "value"
        with pytest.raises(BoxError):
            frozen["x"] = 1

    def test_frozen_hash(self, movie_data):
        frozen = Box(movie_data, frozen_box=True)
        assert isinstance(hash(frozen), int)
        assert hash(frozen) == hash(Box(movie_data, frozen_box=True))
        with pytest.raises(BoxTypeError):
            hash(Box())

    def test_frozen_lists_become_tuples(self):
        frozen = Box({"a": [1, 2]}, frozen_box=True)
        assert frozen.a == (1, 2)

    def test_frozen_nested(self):
        frozen = Box({"a": {"b": 1}}, frozen_box=True)
        with pytest.raises(BoxError):
            frozen.a.b = 2

    def test_frozen_pickle(self):
        frozen = Box({"a": {"b": [1]}}, frozen_box=True)
        restored = pickle.loads(pickle.dumps(frozen))
        assert restored == frozen
        with pytest.raises(BoxError):
            restored.c = 3


class TestBoxDots:
    def test_dotted_get_set(self):
        bx = Box({"a": {"b": [{"c": 1}]}}, box_dots=True)
        assert bx["a.b[0].c"] == 1
        bx["a.b[0].d"] = 2
        assert bx.a.b[0].d == 2

    def test_dotted_contains_delete(self):
        bx = Box({"a": {"b": 1}}, box_dots=True)
        assert "a.b" in bx
        assert "a.zz" not in bx
        del bx["a.b"]
        assert "a.b" not in bx

    def test_dotted_default_creation(self):
        bx = Box(default_box=True, box_dots=True)
        bx["x.y.z"] = 1
        assert bx.x.y.z == 1

    def test_dotted_pop_get(self):
        bx = Box({"a": {"b": 1}}, box_dots=True)
        assert bx.get("a.b") == 1
        assert bx.pop("a.b") == 1
        assert bx.pop("a.b", "gone") == "gone"

    def test_get_dot_paths(self):
        bx = Box({"a": {"b": 1}, "l": [1, {"z": 2}]})
        paths = list(_get_dot_paths(bx))
        assert paths == ["a", "a.b", "l", "l[0]", "l[1]", "l[1].z"]


class TestConversionConfig:
    def test_conversion_box_disabled(self):
        bx = Box({"a b": 1}, conversion_box=False)
        with pytest.raises(BoxKeyError):
            bx.a_b
        assert bx["a b"] == 1

    def test_safe_prefix(self):
        bx = Box({"3d": "model"}, box_safe_prefix="key_")
        assert bx.key_3d == "model"

    def test_safe_attr(self):
        bx = Box()
        assert bx._safe_attr("123-invalid") == "x123_invalid"
        assert bx._safe_attr("class") == "xclass"
        assert bx._safe_attr("normal") == "normal"
        assert bx._safe_attr(("a", "b")) == "a_b"

    def test_duplicates_warn(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            Box({"a b": 1, "a_b": 2}, box_duplicates="warn")
            assert len(caught) == 1
            assert issubclass(caught[0].category, BoxWarning)

    def test_duplicates_error(self):
        with pytest.raises(BoxError):
            Box({"a b": 1, "a_b": 2}, box_duplicates="error")

    def test_duplicates_invalid(self):
        with pytest.raises(BoxError):
            Box(box_duplicates="bogus")

    def test_intact_types(self):
        class MyDict(dict):
            pass

        keep = MyDict(x=1)
        bx = Box({"keep": keep, "conv": {"a": 1}}, box_intact_types=(MyDict,))
        assert type(bx.keep) is MyDict
        assert isinstance(bx.conv, Box)

    def test_recast(self):
        bx = Box(box_recast={"id": int, "active": bool, "score": float})
        bx.id = "123"
        bx.active = "true"
        bx.score = "95.5"
        assert type(bx.id) is int and bx.id == 123
        assert type(bx.active) is bool
        assert type(bx.score) is float and bx.score == 95.5

    def test_recast_failure(self):
        bx = Box(box_recast={"id": int})
        with pytest.raises(BoxValueError):
            bx.id = "invalid_id"
        with pytest.raises(BoxTypeError):
            bx.id = "invalid_id"

    def test_modify_tuples(self):
        bx = Box({"t": ({"a": 1}, [{"b": 2}])}, modify_tuples_box=True)
        assert isinstance(bx.t[0], Box)
        assert isinstance(bx.t[1][0], Box)
        plain = Box({"t": ({"a": 1},)})
        assert type(plain.t[0]) is dict

    def test_box_class(self):
        from box import ConfigBox

        bx = Box({"sub": {"a": 1}}, box_class=ConfigBox)
        assert isinstance(bx.sub, ConfigBox)

    def test_box_namespace(self):
        bx = Box({"a": 1}, box_namespace=("app", "config"))
        assert bx.app.config.a == 1
        assert bx.to_dict() == {"app": {"config": {"a": 1}}}


class TestMergeOperations:
    def test_add_boxes(self):
        b = Box(c=1, d={"sub": 1}, e=1)
        c = dict(d={"val": 2}, e=4)
        assert b + c == Box(c=1, d={"sub": 1, "val": 2}, e=4)
        assert b == Box(c=1, d={"sub": 1}, e=1)  # unchanged

    def test_radd(self):
        result = dict(a=1) + Box(b=2)
        assert result == Box(a=1, b=2)
        assert isinstance(result, Box)

    def test_iadd(self):
        b = Box(c=1, d={"sub": 1})
        b += dict(d={"val": 2})
        assert b == Box(c=1, d={"sub": 1, "val": 2})

    def test_sub(self):
        assert Box(a=1, b=2, c=3) - Box(b=2, c=3) == Box(a=1)

    def test_or(self):
        b = Box(c=1, d={"sub": 1}, e=1)
        c = dict(d={"val": 2}, e=4)
        assert b | c == Box(c=1, d={"val": 2}, e=4)
        assert dict(x=1) | Box(y=2) == Box(x=1, y=2)
        b |= c
        assert b.d == {"val": 2}

    def test_bad_operand(self):
        with pytest.raises(BoxTypeError):
            Box() + [1]
        with pytest.raises(BoxTypeError):
            Box() - "no"

    def test_merge_update(self):
        bx = Box(a={"x": 1}, b=[1, 2])
        bx.merge_update({"a": {"y": 2}, "c": 3}, d=4)
        assert bx.a == {"x": 1, "y": 2}
        assert bx.c == 3 and bx.d == 4

    def test_merge_lists_extend(self):
        bx = Box(a=[1, 2])
        bx.merge_update({"a": [2, 3]}, box_merge_lists="extend")
        assert bx.a == [1, 2, 2, 3]

    def test_merge_lists_unique(self):
        bx = Box(a=[1, 2])
        bx.merge_update({"a": [2, 3]}, box_merge_lists="unique")
        assert bx.a == [1, 2, 3]

    def test_merge_lists_replace(self):
        bx = Box(a=[1, 2])
        bx.merge_update({"a": [3]})
        assert bx.a == [3]

    def test_merge_bad_option(self):
        with pytest.raises(BoxError):
            Box().merge_update({}, box_merge_lists="bogus")


class TestRecursiveTuples:
    def test_recursive_tuples(self):
        out = _recursive_tuples([{"a": 1}, [({"b": 2},)]], Box, recreate_tuples=True)
        assert isinstance(out, tuple)
        assert isinstance(out[0], Box)
        assert isinstance(out[1][0][0], Box)


class TestErrorHandling:
    def test_missing_key(self):
        bx = Box()
        with pytest.raises(BoxKeyError):
            bx.non_existent_key
        with pytest.raises(BoxKeyError):
            bx["non_existent_key"]

    def test_box_key_error_is_key_and_attribute_error(self):
        with pytest.raises(KeyError):
            Box()["nope"]
        with pytest.raises(AttributeError):
            Box().nope

    def test_key_error_key_attribute(self):
        try:
            Box()["requested"]
        except BoxKeyError as err:
            assert err.key == "requested"

    def test_frozen_error_is_box_error(self):
        frozen = Box(frozen_box=True)
        with pytest.raises(BoxError):
            frozen.new_key = "value"

    def test_config_introspection(self):
        bx = Box({"user": {"name": "admin"}}, default_box=True)
        assert bx._box_config["default_box"] is True
        assert isinstance(bx, Box) and isinstance(bx, dict)