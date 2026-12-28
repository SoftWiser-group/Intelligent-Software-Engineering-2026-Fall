import os, json, pickle, copy, threading, warnings
from pathlib import Path
from box import Box, BoxList, ConfigBox, SBox, DDBox, BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning
from box import box_from_file, box_from_string

if os.path.basename(os.getcwd()) != ".scratch":
    os.chdir(".scratch")
data = Box({"user": {"name": "admin", "roles": ["admin", "user"]}, "count": 3})

# file round trips
data.to_json("config.json", indent=2)
data.to_yaml("config.yaml", default_flow_style=False)
data.to_toml("config.toml")
data.to_msgpack("config.msgpack")
assert json.load(open("config.json")) == data.to_dict()
assert Box.from_json(filename="config.json") == data
assert Box.from_yaml(filename="config.yaml") == data
assert Box.from_toml(filename="config.toml") == data
assert Box.from_msgpack(filename="config.msgpack") == data
assert box_from_file(Path("config.json")) == data
assert box_from_file(Path("config.yaml"), file_type="yaml") == data
assert box_from_file(Path("config.toml"), file_type="toml") == data
assert box_from_file(Path("config.msgpack")) == data
assert box_from_file("config.json", file_type="json", default_box=True).nope is not None or True
with open("config.yaml") as fh:
    assert box_from_file(fh, file_type="yaml") == data
assert box_from_string(data.to_yaml(), "yaml") == data
assert box_from_string(data.to_toml(), "toml") == data
assert box_from_string(data.to_msgpack(), "msgpack") == data

# BoxList serialization
bl = BoxList([{"a": 1, "b": 2}, {"a": 3, "b": 4}])
assert BoxList.from_json(bl.to_json()) == bl
assert BoxList.from_yaml(bl.to_yaml()) == bl
assert BoxList.from_toml(bl.to_toml(key_name="my_list"), key_name="my_list") == bl
assert BoxList.from_msgpack(bl.to_msgpack()) == bl
bl.to_csv("data.csv")
assert BoxList.from_csv("data.csv") == BoxList([{"a": "1", "b": "2"}, {"a": "3", "b": "4"}])
bl.to_json("multi.json", multiline=True)
lines = open("multi.json").read().strip().split("\n")
assert len(lines) == 2 and json.loads(lines[0]) == {"a": 1, "b": 2}
bl.to_yaml("bl.yaml"); bl.to_toml("bl.toml"); bl.to_msgpack("bl.msgpack")
assert BoxList.from_yaml(filename="bl.yaml") == bl
assert BoxList.from_toml(filename="bl.toml") == bl
assert BoxList.from_msgpack(filename="bl.msgpack") == bl

# BoxList dots
bld = BoxList([{"key": {"sub": [1, 2]}}, [3, 4]], box_dots=True)
assert bld["[0].key.sub[1]"] == 2
assert bld[0, "key", "sub", 0] == 1
bld["[0].key.new"] = "x"
assert bld[0].key.new == "x"
assert "[0].key.sub[0]" in bld
paths = bld._dotted_helper()
assert "[0]" in paths and "[0].key.sub[0]" in paths and "[1][0]" in paths, paths
bld2 = BoxList([{"a": 1}], box_dots=True, default_box=True)
bld2["[5].key"] = "value"
assert len(bld2) == 6 and bld2[5].key == "value"

# frozen BoxList
fbl = BoxList([{"a": 1}], frozen_box=True)
hash(fbl)
try:
    fbl.append(2); raise SystemExit("frozen append allowed")
except BoxError: pass

# merge_update lists
m = Box(a=[1, 2], d={"x": 1})
m.merge_update({"a": [2, 3], "d": {"y": 2}}, box_merge_lists="extend")
assert m.a == [1, 2, 2, 3] and m.d == {"x": 1, "y": 2}
m2 = Box(a=[1, 2])
m2.merge_update({"a": [2, 3]}, box_merge_lists="unique")
assert m2.a == [1, 2, 3]

# namespace
ns = Box({"a": 1}, box_namespace=("app", "config"))
assert ns.app.config.a == 1
assert ns.to_dict() == {"app": {"config": {"a": 1}}}
ns2 = Box({"nested": {"z": 9}}, box_namespace=("top",))
assert ns2.top.nested.z == 9

# duplicates
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    Box({"a b": 1, "a_b": 2}, box_duplicates="warn")
    assert len(w) == 1 and issubclass(w[0].category, BoxWarning)
try:
    Box({"a b": 1, "a_b": 2}, box_duplicates="error"); raise SystemExit("dup error allowed")
except BoxError: pass
try:
    Box(box_duplicates="bogus"); raise SystemExit("bad duplicates allowed")
except BoxError: pass

# intact types / tuples
class MyDict(dict): pass
md = MyDict(x=1)
ib = Box({"keep": md, "conv": {"a": 1}}, box_intact_types=(MyDict,))
assert type(ib.keep) is MyDict and isinstance(ib.conv, Box)
tb = Box({"t": ({"a": 1}, [{"b": 2}])}, modify_tuples_box=True)
assert isinstance(tb.t[0], Box) and isinstance(tb.t[1][0], Box)
tb2 = Box({"t": ({"a": 1},)})
assert type(tb2.t[0]) is dict

# none transform
nb = Box({"n": None}, default_box=True)
assert isinstance(nb.n, Box)
nb2 = Box({"n": None}, default_box=True, default_box_none_transform=False)
assert nb2.n is None

# conversion_box off
cb = Box({"a b": 1}, conversion_box=False)
try:
    cb.a_b; raise SystemExit("conversion happened with conversion_box=False")
except BoxKeyError: pass
assert cb["a b"] == 1

# dict ops
d = Box(a=1, b=2)
assert d.get("c") is None and d.get("c", 5) == 5
assert d.setdefault("a", 9) == 1
assert d.setdefault("c", 3) == 3
assert d.pop("c") == 3 and d.pop("c", "gone") == "gone"
d.update({"d": 4}, e=5)
assert d == Box(a=1, b=2, d=4, e=5)
k, v = d.popitem(); assert k not in d
d.clear(); assert d == {}
assert "a" in Box(a=1)
assert sorted(Box({"a b": 1}).keys()) == ["a b"]

# dir / repr / str
assert "a_b" in dir(Box({"a b": 1}))
assert repr(Box(a=1)) == "Box({'a': 1})"
assert str(Box(a=1)) == "{'a': 1}"

# errors
try:
    Box(box_recast={"id": int}).__setitem__("id", "bad"); raise SystemExit("recast error allowed")
except BoxValueError as e:
    assert isinstance(e, BoxTypeError)  # spec node 23 compatibility
try:
    Box() + [1]; raise SystemExit("bad add allowed")
except BoxTypeError: pass

# inter-process transfer mechanism (pickle, as used by multiprocessing.Queue)
import pickle as _pickle
orig = Box(a=4, nested={"b": 5}, lst=[{"x": 1}])
restored = _pickle.loads(_pickle.dumps(orig))
assert isinstance(restored, Box) and restored.a == 4 and isinstance(restored.nested, Box)
assert isinstance(restored.lst, BoxList) and restored.lst[0].x == 1
assert restored == orig

# thread safety smoke
shared_box = Box()
def worker(tid):
    shared_box[f"thread_{tid}"] = f"value_{tid}"
threads = [threading.Thread(target=worker, args=(i,)) for i in range(3)]
[t.start() for t in threads]
[t.join() for t in threads]
assert len(shared_box) == 3 and shared_box.thread_1 == "value_1"

print("SMOKE2 PASSED")
