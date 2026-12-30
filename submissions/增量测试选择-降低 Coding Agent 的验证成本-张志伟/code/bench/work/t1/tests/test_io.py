import json

from faultlib.io_utils import atomic_write, ensure_dir, read_json


def test_ensure_dir_creates_nested(tmp_path):
    target = ensure_dir(tmp_path / "a" / "b")
    assert target.is_dir()


def test_atomic_write_roundtrip(tmp_path):
    path = atomic_write(tmp_path / "x" / "f.txt", "hello")
    assert path.read_text() == "hello"


def test_atomic_write_replaces(tmp_path):
    path = tmp_path / "f.txt"
    atomic_write(path, "one")
    atomic_write(path, "two")
    assert path.read_text() == "two"


def test_read_json(tmp_path):
    path = tmp_path / "d.json"
    path.write_text(json.dumps({"a": 1}))
    assert read_json(path) == {"a": 1}


def test_atomic_write_keeps_no_tmp(tmp_path):
    atomic_write(tmp_path / "f.txt", "x")
    assert [p.name for p in tmp_path.iterdir()] == ["f.txt"]
