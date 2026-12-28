from box import Box, BoxList, ConfigBox, SBox, DDBox, BoxError, BoxKeyError, box_from_file, box_from_string
from box.box import _get_dot_paths, _camel_killer, _recursive_tuples
from box.converters import toml_read_library, toml_write_library, BOX_PARAMETERS, _from_toml, _to_json, _to_msgpack, _to_toml, _to_yaml

a = Box(one=1, two=2, three=3); b = Box({"one": 1, "two": 2, "three": 3}); c = Box(zip(["one","two","three"],[1,2,3]))
assert a == b == c
assert Box({"user": {"name": "admin"}}).user.name == "admin"
movie_box = Box({"Robin Hood: Men in Tights": {"imdb stars": 6.7, "length": 104}})
assert movie_box.Robin_Hood_Men_in_Tights.imdb_stars == 6.7
kill_box = Box(camel_killer_box=True, conversion_box=False)
kill_box.DeadCamel = 3
assert kill_box["dead_camel"] == 3 and kill_box.dead_camel == 3
config = Box(camel_killer_box=True); config.userName = "admin"; assert config["user_name"] == "admin"
bx = Box({"a": 1}, default_box=True, default_box_attr={"hi": "there"})
assert bx.key_88 == {"hi": "there"} and bx["test"] == {"hi": "there"}
bx2 = Box(default_box=True); bx2.a.b.c = 5; assert bx2["a"]["b"]["c"] == 5
bx3 = Box(default_box=True, default_box_create_on_get=False); bx3.x.y = 7
assert bx3.to_dict() == {"x": {"y": 7}}, bx3.to_dict()
bb = Box(c=1, d={"sub": 1}, e=1); cc = dict(d={"val": 2}, e=4)
assert bb + cc == Box(c=1, d={"sub": 1, "val": 2}, e=4)
assert bb | cc == Box(c=1, d={"val": 2}, e=4)
assert Box(a=1,b=2,c=3) - Box(b=2,c=3) == Box(a=1)
bb += cc; assert bb == Box(c=1, d={"sub": 1, "val": 2}, e=4)
bb |= cc; assert bb.d == {"val": 2}
g = {"b0":"no","b1":"yes","b2":"True","b3":"false","i0":"34","f0":"5.5","l0":"4,5,6,7,8"}
cns = ConfigBox(bb=g)
assert not cns.bb.bool("b0") and cns.bb.bool("b1") and cns.bb.bool("b2") and not cns.bb.bool("b3")
assert cns.bb.int("i0") == 34 and cns.bb.float("f0") == 5.5 and cns.bb.list("l0") == [4,5,6,7,8]
cfg = ConfigBox(default_box=True, default_box_attr=ConfigBox, default_box_none_transform=True)
cfg.database.host = "localhost"; cfg.database.port = 5432
assert cfg.database.host == "localhost"
assert cfg.bb.getint("Hello!", 5) == 5 and cfg.bb.getfloat("Wooo", 4.4) == 4.4 and cfg.bb.getboolean("huh", True) is True
new_list = BoxList({"item": x} for x in range(0,10)); new_list.extend([{"item": 22}]); assert new_list[-1].item == 22
users = BoxList([{"name":"Alice","role":"admin"},{"name":"Bob","role":"user"}]); assert users[0].name == "Alice"
assert users.to_list() == [{"name":"Alice","role":"admin"},{"name":"Bob","role":"user"}]
pbox = SBox({"inner": {"CamelCase": "Item"}}, camel_killer_box=True)
assert isinstance(pbox.inner, SBox) and pbox.inner.camel_case == "Item"
assert pbox.dict == {"inner": {"camel_case": "Item"}}
dd = DDBox({"a": 1}); assert dd.missing is None and dd.a == 1
fr = Box({"a": {"b": [1, 2]}}, frozen_box=True)
assert fr.a.b == (1, 2); hash(fr)
try: fr.new = 1; raise SystemExit("frozen set did not raise")
except BoxError: pass
try: Box().missing; raise SystemExit("missing did not raise")
except BoxKeyError as e: assert e.key is not None
try: Box()["missing"]
except BoxKeyError as e: assert e.key == "missing"
db = Box({"a": {"b": [{"c": 1}]}}, box_dots=True)
assert db["a.b[0].c"] == 1
db["a.b[0].d"] = 2; assert db.a.b[0].d == 2
assert "a.b[0].c" in db
del db["a.b[0].c"]; assert "a.b[0].c" not in db
assert list(_get_dot_paths(Box({"a": {"b": 1}, "l": [1, {"z": 2}]}))) == ["a","a.b","l","l[0]","l[1]","l[1].z"]
rb = Box(box_recast={"id": int, "score": float}); rb.id = "123"; rb.score = "95.5"
assert type(rb.id) is int and type(rb.score) is float
data = Box({"movies": {"Spaceballs": {"imdb_stars": 7.1, "rating": "PG", "length": 96, "Director": "Mel Brooks"}}})
assert Box.from_json(data.to_json()) == data
assert Box.from_yaml(data.to_yaml()) == data
assert Box.from_toml(data.to_toml()) == data
assert Box.from_msgpack(data.to_msgpack()) == data
assert box_from_string(data.to_json(), "json") == data
import pickle, copy
p = pickle.loads(pickle.dumps(data)); assert p == data and isinstance(p.movies, Box)
assert copy.deepcopy(data) == data and copy.copy(data) == data
sb = Box(); assert sb._safe_attr("123-invalid") == "x123_invalid" and sb._safe_attr("class") == "xclass"
print("ALL SMOKE TESTS PASSED")
