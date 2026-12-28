"""
Tests for the jsonlines library, based on the benchmark specification.
"""

import codecs
import functools
import io
import json
import os
import tempfile

import pytest

import jsonlines


def sample_dumps(obj: object) -> str:
    """
    Encode using the same library preference as jsonlines itself:
    orjson, then ujson, then stdlib json.
    """
    try:
        import orjson

        return orjson.dumps(obj).decode("utf-8")
    except ImportError:
        pass
    try:
        import ujson

        return ujson.dumps(obj, ensure_ascii=False)
    except ImportError:
        return json.dumps(obj, ensure_ascii=False)


SAMPLE_TEXT = sample_dumps({"a": 1}) + "\n" + sample_dumps({"b": 2}) + "\n"
SAMPLE_BYTES = SAMPLE_TEXT.encode("utf-8")


def is_json_decode_error(exc: object) -> bool:
    if type(exc).__module__ == "ujson":
        # The ujson package has its own ujson.JSONDecodeError; because of the
        # line above this function also works if it's not installed.
        import ujson

        return isinstance(exc, ujson.JSONDecodeError)
    else:
        # Otherwise, this should be a stdlib json.JSONDecodeError, which also
        # works for orjson since orjson.JSONDecodeError inherits from it.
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


def test_reader_iterable_of_str() -> None:
    with jsonlines.Reader(['{"a": 1}', '{"b": 2}']) as reader:
        assert list(reader) == [{"a": 1}, {"b": 2}]


def test_reader_iterable_of_bytes() -> None:
    with jsonlines.Reader([b'{"a": 1}', b'{"b": 2}']) as reader:
        assert list(reader) == [{"a": 1}, {"b": 2}]


# Node 2: basic writer


def test_writer_text() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp) as writer:
        writer.write({"a": 1})
        writer.write({"b": 2})
    assert fp.getvalue() == SAMPLE_TEXT


def test_writer_binary() -> None:
    fp = io.BytesIO()
    with jsonlines.Writer(fp) as writer:
        writer.write_all(
            [
                {"a": 1},
                {"b": 2},
            ]
        )
    assert fp.getvalue() == SAMPLE_BYTES


def test_write_returns_number_of_chars() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp) as writer:
        assert writer.write({"a": 1}) == len(sample_dumps({"a": 1})) + 1
        assert writer.write_all([1, 2, 3]) == 6


def test_writer_unicode() -> None:
    fp = io.BytesIO()
    with jsonlines.Writer(fp) as writer:
        n = writer.write({"text": "\u20ac \U0001f600"})
    expected = (sample_dumps({"text": "\u20ac \U0001f600"}) + "\n").encode("utf-8")
    assert fp.getvalue() == expected
    assert n == len(expected)


def test_writer_flush() -> None:
    class TrackingStringIO(io.StringIO):
        flushed = 0

        def flush(self) -> None:
            self.flushed += 1

    fp = TrackingStringIO()
    with jsonlines.Writer(fp, flush=True) as writer:
        writer.write(1)
        writer.write(2)
    assert fp.flushed >= 2


def test_writer_sort_keys() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp, sort_keys=True) as writer:
        writer.write({"b": 1, "a": 2})
    assert fp.getvalue().startswith('{"a":')


def test_writer_compact_stdlib() -> None:
    fp = io.StringIO()
    dumps = functools.partial(json.dumps, separators=(",", ":"))
    with jsonlines.Writer(fp, dumps=dumps) as writer:
        writer.write({"b": 1, "a": 2})
    assert fp.getvalue() == '{"b":1,"a":2}\n'


def test_writer_custom_dumps_str_to_binary() -> None:
    fp = io.BytesIO()
    with jsonlines.Writer(fp, dumps=json.dumps) as writer:
        writer.write({"a": 1})
    assert fp.getvalue() == b'{"a": 1}\n'


def test_writer_custom_dumps_bytes_to_text() -> None:
    def dumps(obj: object) -> bytes:
        return json.dumps(obj).encode("utf-8")

    fp = io.StringIO()
    with jsonlines.Writer(fp, dumps=dumps) as writer:
        writer.write({"a": 1})
    assert fp.getvalue() == '{"a": 1}\n'


# Node 3: file operations


def test_open_reading() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with open(filename, "wb") as fp:
            fp.write(b"123\n")
        with jsonlines.open(filename) as reader:
            assert list(reader) == [123]


def test_open_writing() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, mode="w") as writer:
            writer.write_all([{"a": 1}, {"b": 2}])
        with open(filename, "rb") as fp:
            assert fp.read() == SAMPLE_BYTES


def test_open_appending() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, mode="w") as writer:
            writer.write(1)
        with jsonlines.open(filename, mode="a") as writer:
            writer.write(2)
        with jsonlines.open(filename) as reader:
            assert list(reader) == [1, 2]


def test_open_exclusive_creation() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, mode="x") as writer:
            writer.write(1)
        with pytest.raises(FileExistsError):
            jsonlines.open(filename, mode="x")


def test_open_invalid_mode() -> None:
    with pytest.raises(ValueError):
        jsonlines.open("some-file", mode="rb")


def test_open_utf8_bom() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with open(filename, "wb") as fp:
            fp.write(codecs.BOM_UTF8 + b"123\n456\n")
        with jsonlines.open(filename) as reader:
            assert list(reader) == [123, 456]


def test_open_utf8_content() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, mode="w") as writer:
            writer.write({"text": "\u20ac \U0001f600"})
        with jsonlines.open(filename) as reader:
            assert list(reader) == [{"text": "\u20ac \U0001f600"}]


def test_open_custom_loads_dumps() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, mode="w", dumps=json.dumps) as writer:
            writer.write({"a": 1})
        with jsonlines.open(filename, loads=json.loads) as reader:
            assert list(reader) == [{"a": 1}]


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


def test_closing_opened_file() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        writer = jsonlines.open(filename, mode="w")
        writer.write(1)
        writer.close()
        assert writer._fp.closed  # type: ignore[union-attr]
        reader = jsonlines.open(filename)
        assert list(reader) == [1]
        reader.close()
        assert reader._fp.closed  # type: ignore[union-attr]


def test_wrapped_file_not_closed() -> None:
    fp = io.StringIO(SAMPLE_TEXT)
    reader = jsonlines.Reader(fp)
    reader.close()
    assert not fp.closed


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


def test_typed_iter() -> None:
    with jsonlines.Reader(io.StringIO("1\n2\n3\n")) as reader:
        assert list(reader.iter(type=int)) == [1, 2, 3]
    with jsonlines.Reader(io.StringIO('1\n"foo"\n')) as reader:
        with pytest.raises(jsonlines.InvalidLineError):
            list(reader.iter(type=int))


def test_all_json_types() -> None:
    values = [
        {"a": [1, 2.5, True, False, None, {"nested": "x"}]},
        [1, 2, 3],
        "string",
        123,
        -1.25,
        True,
        False,
    ]
    fp = io.BytesIO()
    with jsonlines.Writer(fp) as writer:
        writer.write_all(values)
    fp.seek(0)
    with jsonlines.Reader(fp) as reader:
        assert list(reader) == values


# Node 5: error handling


def test_invalid_json() -> None:
    reader = jsonlines.Reader(["1\n", "invalid\n"])
    assert reader.read() == 1
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    exc = excinfo.value
    assert "invalid json" in str(exc)
    assert exc.line == "invalid"
    assert exc.lineno == 2
    assert "(line 2)" in str(exc)
    assert is_json_decode_error(exc.__cause__)
    assert isinstance(exc, jsonlines.Error)
    assert isinstance(exc, ValueError)
    assert isinstance(exc, Exception)


def test_null_values() -> None:
    reader = jsonlines.Reader(["null\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    assert "null value" in str(excinfo.value)
    reader = jsonlines.Reader(["null\n"])
    assert reader.read(allow_none=True) is None
    reader = jsonlines.Reader(["null\n"])
    assert reader.read(type=int, allow_none=True) is None


def test_skip_empty() -> None:
    reader = jsonlines.Reader(["1\n", "\n", "  \n", "2\n"])
    assert list(reader.iter(skip_empty=True)) == [1, 2]
    reader = jsonlines.Reader(["1\n", "\n"])
    with pytest.raises(jsonlines.InvalidLineError):
        list(reader.iter())


def test_skip_invalid() -> None:
    reader = jsonlines.Reader(["1\n", "invalid\n", "null\n", "2\n"])
    assert list(reader.iter(skip_invalid=True)) == [1, 2]


def test_invalid_utf8() -> None:
    reader = jsonlines.Reader([b"\xff\xfe\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    assert "invalid utf-8" in str(excinfo.value)
    assert isinstance(excinfo.value.__cause__, UnicodeDecodeError)


def test_error_class() -> None:
    err = jsonlines.Error("some message")
    assert str(err) == "some message"
    assert err.message == "some message"


# Node 6: advanced features


def test_reader_utf8_bom_bom_bom() -> None:
    """
    Too many UTF-8 BOM BOM BOM chars cause BOOM \U0001f4a5 BOOM.
    """
    reader = jsonlines.Reader([codecs.BOM_UTF8.decode() * 3 + "1\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()

    exc = excinfo.value
    assert "invalid json" in str(exc)
    assert is_json_decode_error(exc.__cause__)


def test_reader_single_utf8_bom() -> None:
    reader = jsonlines.Reader([codecs.BOM_UTF8.decode() + "1\n"])
    assert reader.read() == 1


def test_reader_rfc7464_record_separator() -> None:
    reader = jsonlines.Reader(["\x1e1\n", "\x1e2\n"])
    assert list(reader) == [1, 2]
    fp = io.BytesIO(b"\x1e1\n\x1e2\n")
    with jsonlines.Reader(fp) as reader:
        assert list(reader) == [1, 2]


def test_custom_loads() -> None:
    def loads(line: object) -> str:
        return "custom"

    reader = jsonlines.Reader(["whatever\n"], loads=loads)
    assert reader.read() == "custom"


def test_streaming_large_file() -> None:
    def lines():
        for i in range(10000):
            yield json.dumps({"i": i})

    with jsonlines.Reader(lines()) as reader:
        total = sum(obj["i"] for obj in reader.iter(type=dict))
    assert total == sum(range(10000))


def test_repr() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, mode="w") as writer:
            assert "Writer" in repr(writer)
            assert "test.jsonl" in repr(writer)
        reader = jsonlines.Reader(io.StringIO())
        assert "Reader" in repr(reader)
        reader.close()
        assert "closed" in repr(reader)


def test_repr_for_fp() -> None:
    fp = io.StringIO()
    assert jsonlines.repr_for_fp(fp) == repr(fp)


def test_skippable_chars_constant() -> None:
    assert "\x1e" in jsonlines.SKIPPABLE_SINGLE_INITIAL_CHARS
    assert codecs.BOM_UTF8.decode() in jsonlines.SKIPPABLE_SINGLE_INITIAL_CHARS


def test_dumps_result_conversion_enum() -> None:
    names = {e.name for e in jsonlines.DumpsResultConversion}
    assert names == {"Nothing", "EncodeToBytes", "DecodeToString"}


def test_reader_writer_base() -> None:
    assert issubclass(jsonlines.Reader, jsonlines.ReaderWriterBase)
    assert issubclass(jsonlines.Writer, jsonlines.ReaderWriterBase)


def test_version() -> None:
    assert isinstance(jsonlines.__version__, str)
    assert jsonlines.__version__


def test_api_entry_points() -> None:
    from jsonlines import (  # noqa: F401
        Error,
        InvalidLineError,
        Reader,
        Writer,
        open,
    )
