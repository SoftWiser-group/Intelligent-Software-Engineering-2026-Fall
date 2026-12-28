"""
Black-box acceptance pilot for the jsonlines project.

Written from the benchmark specification only (contract matrix C1-C12).
Expectations are limited to publicly documented behavior; exact JSON
spacing is only asserted when explicitly requested via compact/sort_keys
or a custom dumps, since the default backend (orjson/ujson/json) may vary.
"""

import builtins
import codecs
import io
import json
import os
import tempfile

import pytest

import jsonlines


def is_json_decode_error(exc: object) -> bool:
    if type(exc).__module__ == "ujson":
        import ujson

        return isinstance(exc, ujson.JSONDecodeError)
    return isinstance(exc, json.JSONDecodeError)


# C1: basic reading from a binary file object, iteration, EOF behavior.
def test_reader_bytesio_basic() -> None:
    fp = io.BytesIO(b'{"a": 1}\n{"b": 2}\n')
    with jsonlines.Reader(fp) as reader:
        it = iter(reader)
        assert next(it) == {"a": 1}
        assert next(it) == {"b": 2}
        with pytest.raises(StopIteration):
            next(it)
        with pytest.raises(EOFError):
            reader.read()


# C1: readers accept plain iterables of str and bytes lines.
def test_reader_iterable_str_and_bytes() -> None:
    assert list(jsonlines.Reader(["1\n", "2\n"])) == [1, 2]
    assert list(jsonlines.Reader([b'"x"\n', b"true\n"])) == ["x", True]
    assert jsonlines.Reader([b"[1, 2, 3]\n"]).read() == [1, 2, 3]


# C1/C10: malformed line -> InvalidLineError with lineno, stripped line,
# "invalid json" message and a JSON-library decode error as __cause__.
def test_invalid_line_error_details() -> None:
    reader = jsonlines.Reader(["1\n", "not json  \n"])
    assert reader.read() == 1
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    exc = excinfo.value
    assert "invalid json" in str(exc)
    assert "(line 2)" in str(exc)
    assert exc.lineno == 2
    assert exc.line == "not json"
    assert is_json_decode_error(exc.__cause__)


# C2: typed reads and mismatch reporting.
def test_typed_reads() -> None:
    with jsonlines.Reader(io.StringIO('12\ntrue\n"foo"\n')) as reader:
        assert reader.read(type=int) == 12
        with pytest.raises(jsonlines.InvalidLineError) as excinfo:
            reader.read(type=int)
        assert "does not match requested type" in str(excinfo.value)
        assert excinfo.value.line == "true"
        with pytest.raises(jsonlines.InvalidLineError) as excinfo:
            reader.read(type=float)
        assert "does not match requested type" in str(excinfo.value)
        assert excinfo.value.line == '"foo"'


# C2: a non-type argument must raise plain ValueError, not InvalidLineError.
def test_typed_read_invalid_type() -> None:
    reader = jsonlines.Reader([])
    with pytest.raises(ValueError) as excinfo:
        reader.read(type="nope")  # type: ignore[call-overload]
    assert str(excinfo.value) == "invalid type specified"


# C3: null handling via allow_none.
def test_allow_none() -> None:
    with pytest.raises(jsonlines.InvalidLineError):
        jsonlines.Reader(["null\n"]).read()
    assert jsonlines.Reader(["null\n"]).read(allow_none=True) is None
    assert list(jsonlines.Reader(["null\n", "1\n"]).iter(allow_none=True)) == [
        None,
        1,
    ]


# C3: blank lines are invalid by default, skipped with skip_empty.
def test_skip_empty() -> None:
    with pytest.raises(jsonlines.InvalidLineError):
        jsonlines.Reader(["\n"]).read()
    reader = jsonlines.Reader(["1\n", "\n", "  \n", "2\n", "\n"])
    assert list(reader.iter(skip_empty=True)) == [1, 2]


# C4: iter(skip_invalid=True) silently skips bad lines; read() has no
# skip_invalid parameter per the documented signatures.
def test_iter_skip_invalid() -> None:
    lines = ["1\n", "garbage\n", "2\n", "\n"]
    assert list(jsonlines.Reader(lines).iter(skip_invalid=True)) == [1, 2]
    reader = jsonlines.Reader(lines)
    assert reader.read() == 1
    with pytest.raises(jsonlines.InvalidLineError):
        reader.read()
    with pytest.raises(TypeError):
        reader.read(skip_invalid=True)  # type: ignore[call-arg]


# C5: writer works on text and binary file objects; output round-trips
# and every line is newline-terminated.
def test_writer_text_and_binary_roundtrip() -> None:
    objects = [{"a": 1}, {"b": [None, True, 2.5, "é"]}]
    tfp = io.StringIO()
    with jsonlines.Writer(tfp) as writer:
        for obj in objects:
            writer.write(obj)
    text = tfp.getvalue()
    assert text.endswith("\n")
    assert [json.loads(line) for line in text.splitlines()] == objects

    bfp = io.BytesIO()
    with jsonlines.Writer(bfp) as writer:
        writer.write_all(objects)
    data = bfp.getvalue()
    assert isinstance(data, bytes)
    assert [json.loads(line) for line in data.splitlines()] == objects


# C5/C6: compact + sort_keys output is deterministic; write() returns
# number of characters written including the newline.
def test_writer_compact_sortkeys_return_count() -> None:
    fp = io.StringIO()
    writer = jsonlines.Writer(fp, compact=True, sort_keys=True)
    n = writer.write({"b": 2, "a": 1})
    assert fp.getvalue() == '{"a":1,"b":2}\n'
    assert n == len('{"a":1,"b":2}') + 1
    writer.close()

    bfp = io.BytesIO()
    with jsonlines.Writer(bfp, compact=True, sort_keys=True) as writer:
        n = writer.write({"a": 1})
    assert bfp.getvalue() == b'{"a":1}\n'
    assert n == len(b'{"a":1}') + 1


# C6: flush per line, custom dumps, write_all sum and empty iterable.
def test_writer_flush_custom_dumps_write_all() -> None:
    class CountingStringIO(io.StringIO):
        flushes = 0

        def flush(self) -> None:
            self.flushes += 1
            super().flush()

    fp = CountingStringIO()
    with jsonlines.Writer(fp, flush=True) as writer:
        total = writer.write_all([1, 2, 3])
    assert fp.getvalue() == "1\n2\n3\n"
    assert total == 6
    assert fp.flushes >= 3

    fp2 = io.StringIO()
    with jsonlines.Writer(fp2, dumps=lambda obj: json.dumps(obj)) as writer:
        assert writer.write({"a": 1}) == len('{"a": 1}') + 1
    assert fp2.getvalue() == '{"a": 1}\n'

    fp3 = io.StringIO()
    with jsonlines.Writer(fp3) as writer:
        assert writer.write_all([]) == 0
    assert fp3.getvalue() == ""


# C7: open() for r/w/a/x modes, UTF-8 content, correct instance types.
def test_open_modes_and_utf8() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, "w") as writer:
            assert isinstance(writer, jsonlines.Writer)
            writer.write({"msg": "héllo"})
        with jsonlines.open(filename) as reader:
            assert isinstance(reader, jsonlines.Reader)
            assert list(reader) == [{"msg": "héllo"}]
        with open(filename, "rb") as fp:
            assert "héllo".encode("utf-8") in fp.read()
        with jsonlines.open(filename, "a") as writer:
            writer.write(2)
        with jsonlines.open(filename, "r") as reader:
            assert list(reader) == [{"msg": "héllo"}, 2]
        newfile = os.path.join(temp_dir, "new.jsonl")
        with jsonlines.open(newfile, "x") as writer:
            writer.write("x")
        with pytest.raises(FileExistsError):
            jsonlines.open(newfile, "x")


# C7: invalid mode and reader/writer-only kwargs must raise ValueError.
def test_open_invalid_mode_and_kwargs() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "t.jsonl")
        with pytest.raises(ValueError):
            jsonlines.open(filename, "bogus")
        with pytest.raises(ValueError):
            jsonlines.open(filename, "w", loads=json.loads)
        with pytest.raises(ValueError):
            jsonlines.open(filename, "r", dumps=json.dumps)


# C8: one leading UTF-8 BOM or RFC7464 \x1e is tolerated per line;
# multiple BOMs are invalid json with a decode-error cause.
def test_bom_and_rfc7464() -> None:
    bom = codecs.BOM_UTF8.decode()
    assert jsonlines.Reader([bom + "1\n"]).read() == 1
    assert list(jsonlines.Reader(["\x1e1\n", "\x1e2\n"])) == [1, 2]
    reader = jsonlines.Reader([bom * 3 + "1\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    assert "invalid json" in str(excinfo.value)
    assert is_json_decode_error(excinfo.value.__cause__)


# C9: close() is idempotent; closed reader/writer raise RuntimeError;
# caller-provided file objects are NOT closed by reader/writer.close().
def test_closing_semantics() -> None:
    reader = jsonlines.Reader([])
    reader.close()
    reader.close()  # no-op
    with pytest.raises(RuntimeError):
        reader.read()

    fp = io.BytesIO()
    writer = jsonlines.Writer(fp)
    writer.close()
    writer.close()  # no-op
    assert not fp.closed
    with pytest.raises(RuntimeError):
        writer.write(123)

    tfp = io.StringIO("1\n")
    with jsonlines.Reader(tfp) as r:
        assert r.read() == 1
    assert not tfp.closed
    with pytest.raises(RuntimeError):
        r.read()


# C10/C12: exception hierarchy and formatting; public API surface,
# version info, and setup.py dependency declarations.
def test_error_classes_and_api_surface() -> None:
    exc = jsonlines.InvalidLineError("invalid json", "bad line  \n", 3)
    assert isinstance(exc, jsonlines.Error)
    assert isinstance(exc, ValueError)
    assert isinstance(exc, Exception)
    assert str(exc) == "invalid json (line 3)"
    assert exc.line == "bad line"
    assert exc.lineno == 3
    assert str(jsonlines.Error("boom")) == "boom"

    from jsonlines import Error, InvalidLineError, Reader, Writer, open  # noqa

    assert isinstance(jsonlines.__version__, str)
    assert jsonlines.__version__

    setup_py = os.path.join(os.path.dirname(__file__), "setup.py")
    with builtins.open(setup_py, encoding="utf-8") as fp:
        setup_src = fp.read()
    assert "attrs" in setup_src and "19.2" in setup_src
    assert "pytest" in setup_src
    assert "types-ujson" in setup_src