"""
Behavior tests for the jsonlines library (spec nodes 1-6, contract C1-C11).
"""

import codecs
import io
import json
import os
import tempfile

import pytest

import jsonlines

SAMPLE_TEXT = '{"a":1}\n{"b":2}\n'
SAMPLE_BYTES = SAMPLE_TEXT.encode()


def is_json_decode_error(exc: object) -> bool:
    if type(exc).__module__ == "ujson":
        import ujson

        return isinstance(exc, ujson.JSONDecodeError)
    else:
        return isinstance(exc, json.JSONDecodeError)


# Node 1: basic reader


def test_reader() -> None:
    fp = io.BytesIO(SAMPLE_BYTES)
    with jsonlines.Reader(fp) as reader:
        it = iter(reader)
        assert next(it) == {"a": 1}
        assert next(it) == {"b": 2}
        with pytest.raises(StopIteration):
            next(it)
        with pytest.raises(EOFError):
            reader.read()


def test_reader_text() -> None:
    fp = io.StringIO(SAMPLE_TEXT)
    with jsonlines.Reader(fp) as reader:
        assert list(reader) == [{"a": 1}, {"b": 2}]


def test_reader_iterable() -> None:
    reader = jsonlines.Reader(['{"a": 1}', b'{"b": 2}\n'])
    assert list(reader) == [{"a": 1}, {"b": 2}]


def test_reader_invalid_json() -> None:
    reader = jsonlines.Reader(["nope\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    exc = excinfo.value
    assert "invalid json" in str(exc)
    assert exc.line == "nope"
    assert exc.lineno == 1
    assert str(exc).endswith("(line 1)")
    assert is_json_decode_error(exc.__cause__)
    assert isinstance(exc, ValueError)
    assert isinstance(exc, jsonlines.Error)


def test_reader_all_json_types() -> None:
    values = [1, 1.5, "str", True, False, [1, 2], {"k": "v"}]
    lines = [json.dumps(v) for v in values]
    reader = jsonlines.Reader(lines)
    assert list(reader.iter(allow_none=False)) == values
    assert jsonlines.Reader(["null"]).read(allow_none=True) is None


# Node 2: basic writer


def test_writer_text() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp) as writer:
        assert writer.write({"a": 1}) == len('{"a":1}') + 1
        writer.write({"b": 2})
    assert fp.getvalue() == SAMPLE_TEXT


def test_writer_binary() -> None:
    fp = io.BytesIO()
    with jsonlines.Writer(fp) as writer:
        written = writer.write_all([{"a": 1}, {"b": 2}])
    assert fp.getvalue() == SAMPLE_BYTES
    assert written == len(SAMPLE_BYTES)


def test_writer_write_all_empty() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp) as writer:
        assert writer.write_all([]) == 0
    assert fp.getvalue() == ""


def test_writer_options() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp, sort_keys=True) as writer:
        writer.write({"b": 1, "a": 2})
    assert fp.getvalue() == '{"a":2,"b":1}\n'

    fp = io.StringIO()
    with jsonlines.Writer(fp, compact=False) as writer:
        writer.write({"a": 1})
    assert fp.getvalue() == '{"a": 1}\n'


def test_writer_custom_dumps() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp, dumps=json.dumps) as writer:
        writer.write({"a": 1})
    assert fp.getvalue() == '{"a": 1}\n'

    fp = io.BytesIO()
    with jsonlines.Writer(fp, dumps=lambda obj: json.dumps(obj).encode()) as writer:
        writer.write({"a": 1})
    assert fp.getvalue() == b'{"a": 1}\n'


def test_writer_flush() -> None:
    class TrackedStringIO(io.StringIO):
        flushed = 0

        def flush(self) -> None:
            self.flushed += 1

    fp = TrackedStringIO()
    with jsonlines.Writer(fp, flush=True) as writer:
        writer.write_all([1, 2, 3])
    assert fp.flushed == 3


# Node 3: file operations


def test_open_reading() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with open(filename, "wb") as fp:
            fp.write(b"123\n")
        with jsonlines.open(filename) as reader:
            assert list(reader) == [123]
        assert reader._closed


def test_open_writing_appending_exclusive() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, "w") as writer:
            writer.write(1)
        with jsonlines.open(filename, "a") as writer:
            writer.write(2)
        with jsonlines.open(filename) as reader:
            assert list(reader) == [1, 2]
        with pytest.raises(FileExistsError):
            jsonlines.open(filename, "x")
        other = os.path.join(temp_dir, "other.jsonl")
        with jsonlines.open(other, "x") as writer:
            writer.write(3)
        with pytest.raises(ValueError):
            jsonlines.open(filename, "bogus")
        with pytest.raises(ValueError):
            jsonlines.open(filename, "r", dumps=json.dumps)
        with pytest.raises(ValueError):
            jsonlines.open(filename, "w", loads=json.loads)


def test_open_custom_loads_dumps() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, "w", dumps=json.dumps) as writer:
            writer.write({"a": 1})
        with open(filename, "rb") as fp:
            assert fp.read() == b'{"a": 1}\n'
        with jsonlines.open(filename, loads=json.loads) as reader:
            assert reader.read() == {"a": 1}


def test_closing() -> None:
    reader = jsonlines.Reader([])
    reader.close()
    with pytest.raises(RuntimeError):
        reader.read()
    writer = jsonlines.Writer(io.BytesIO())
    writer.close()
    writer.close()  # no-op
    with pytest.raises(RuntimeError):
        writer.write(123)


def test_closing_does_not_close_given_fp() -> None:
    fp = io.StringIO(SAMPLE_TEXT)
    reader = jsonlines.Reader(fp)
    reader.close()
    assert not fp.closed
    fp2 = io.StringIO()
    writer = jsonlines.Writer(fp2)
    writer.close()
    assert not fp2.closed


# Node 4: type conversion


def test_typed_reads() -> None:
    with jsonlines.Reader(io.StringIO('12\ntrue\n"foo"\n')) as reader:
        assert reader.read(type=int) == 12

        with pytest.raises(jsonlines.InvalidLineError) as excinfo:
            reader.read(type=int)
        exc = excinfo.value
        assert "does not match requested type" in str(exc)
        assert exc.line == "true"

        with pytest.raises(jsonlines.InvalidLineError) as excinfo:
            reader.read(type=float)
        exc = excinfo.value
        assert "does not match requested type" in str(exc)
        assert exc.line == '"foo"'


def test_typed_read_invalid_type() -> None:
    reader = jsonlines.Reader([])
    with pytest.raises(ValueError) as excinfo:
        reader.read(type="nope")  # type: ignore[call-overload]
    exc = excinfo.value
    assert str(exc) == "invalid type specified"


def test_typed_read_int_as_float() -> None:
    reader = jsonlines.Reader(["12"])
    value = reader.read(type=float)
    assert value == 12.0
    assert isinstance(value, float)


def test_typed_iter() -> None:
    reader = jsonlines.Reader(["1", "2", '"x"', "3"])
    assert list(reader.iter(type=int, skip_invalid=True)) == [1, 2, 3]


# Node 5: error handling / null / empty / skip


def test_null_not_allowed() -> None:
    reader = jsonlines.Reader(["null\n"])
    with pytest.raises(jsonlines.InvalidLineError):
        reader.read()


def test_empty_lines() -> None:
    reader = jsonlines.Reader(["\n", "  \n", "1\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    assert "empty line" in str(excinfo.value)

    reader = jsonlines.Reader(["\n", "  \n", "1\n"])
    assert reader.read(skip_empty=True) == 1

    reader = jsonlines.Reader(["\n", "1\n", "bad\n", "2\n"])
    assert list(reader.iter(skip_empty=True, skip_invalid=True)) == [1, 2]


def test_skip_invalid_iter() -> None:
    reader = jsonlines.Reader(["1\n", "oops\n", "2\n"])
    assert list(reader.iter(skip_invalid=True)) == [1, 2]
    reader = jsonlines.Reader(["1\n", "oops\n"])
    it = reader.iter()
    assert next(it) == 1
    with pytest.raises(jsonlines.InvalidLineError):
        next(it)


def test_invalid_line_error_attributes() -> None:
    exc = jsonlines.InvalidLineError("some problem", "raw line\n", 42)
    assert exc.line == "raw line"
    assert exc.lineno == 42
    assert str(exc) == "some problem (line 42)"
    assert exc.message == "some problem (line 42)"
    err = jsonlines.Error("base problem")
    assert str(err) == "base problem"
    assert isinstance(err, Exception)


# Node 6: advanced features


def test_reader_utf8_bom() -> None:
    reader = jsonlines.Reader([codecs.BOM_UTF8.decode() + "1\n"])
    assert reader.read() == 1
    reader = jsonlines.Reader([codecs.BOM_UTF8 + b"1\n"])
    assert reader.read() == 1


def test_reader_utf8_bom_bom_bom() -> None:
    """
    Too many UTF-8 BOM BOM BOM chars cause BOOM 💥 BOOM.
    """
    reader = jsonlines.Reader([codecs.BOM_UTF8.decode() * 3 + "1\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()

    exc = excinfo.value
    assert "invalid json" in str(exc)
    assert is_json_decode_error(exc.__cause__)


def test_reader_rfc7464_record_separator() -> None:
    reader = jsonlines.Reader(["\x1e1\n", "\x1e2\n"])
    assert list(reader) == [1, 2]
    reader = jsonlines.Reader([b"\x1e1\n"])
    assert reader.read() == 1


def test_streaming_large_file() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp) as writer:
        writer.write_all({"i": i} for i in range(10000))
    fp.seek(0)
    with jsonlines.Reader(fp) as reader:
        for i, obj in enumerate(reader):
            assert obj == {"i": i}
        assert i == 9999


def test_unicode_roundtrip() -> None:
    obj = {"text": "héllo wörld 💥 日本語"}
    fp = io.BytesIO()
    with jsonlines.Writer(fp) as writer:
        writer.write(obj)
    fp.seek(0)
    with jsonlines.Reader(fp) as reader:
        assert reader.read() == obj


def test_repr() -> None:
    reader = jsonlines.Reader(io.StringIO())
    assert "jsonlines.Reader" in repr(reader)
    assert "io.StringIO" in repr(reader)
    writer = jsonlines.Writer(io.BytesIO())
    assert "jsonlines.Writer" in repr(writer)
    assert "io.BytesIO" in repr(writer)
    assert jsonlines.repr_for_fp(None) == "None"


def test_constants_and_enum() -> None:
    assert "\x1e" in jsonlines.SKIPPABLE_SINGLE_INITIAL_CHARS
    assert codecs.BOM_UTF8.decode() in jsonlines.SKIPPABLE_SINGLE_INITIAL_CHARS
    assert jsonlines.DumpsResultConversion.EncodeToBytes
    assert jsonlines.DumpsResultConversion.DecodeToString
    assert jsonlines.DumpsResultConversion.Nothing
    assert jsonlines.__version__
