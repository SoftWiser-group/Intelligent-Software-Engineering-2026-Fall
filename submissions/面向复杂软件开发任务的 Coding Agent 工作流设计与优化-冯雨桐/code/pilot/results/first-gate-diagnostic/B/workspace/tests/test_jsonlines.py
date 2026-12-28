"""
Behavioral tests for the jsonlines library (Slice 1, contracts C1–C20).
"""

import codecs
import io
import json
import os
import tempfile
from typing import Any, Iterator, List, Optional, Union

import pytest

import jsonlines

SAMPLE_TEXT = '{"a":1}\n{"b":2}\n'
SAMPLE_BYTES = b'{"a":1}\n{"b":2}\n'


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


#
# Node 1 / C1, C2, C10: basic reading
#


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


def test_reader_text_fp() -> None:
    with jsonlines.Reader(io.StringIO(SAMPLE_TEXT)) as reader:
        assert reader.read() == {"a": 1}
        assert reader.read() == {"b": 2}
        with pytest.raises(EOFError):
            reader.read()


def test_reader_iterables() -> None:
    assert list(jsonlines.Reader(['{"a":1}\n', '{"b":2}\n'])) == [{"a": 1}, {"b": 2}]
    assert list(jsonlines.Reader([b'{"a":1}\n', b'{"b":2}\n'])) == [{"a": 1}, {"b": 2}]
    assert list(jsonlines.Reader(iter(["1\n", "2\n"]))) == [1, 2]


def test_reader_empty_iterable() -> None:
    reader = jsonlines.Reader([])
    assert list(reader) == []
    with pytest.raises(EOFError):
        reader.read()


def test_reader_iter_is_lazy() -> None:
    consumed: List[int] = []

    def lines() -> Iterator[str]:
        for i in range(5):
            consumed.append(i)
            yield f"{i}\n"

    reader = jsonlines.Reader(lines())
    it = reader.iter()
    assert next(it) == 0
    assert consumed == [0]  # only one line pulled, stream not buffered whole
    assert next(it) == 1
    assert consumed == [0, 1]


def test_all_json_types() -> None:
    values = [
        {"nested": {"list": [1, 2.5, True, False, None, "s"]}},
        [1, 2, 3],
        "text",
        123,
        -1.25,
        True,
        False,
    ]
    fp = io.StringIO()
    with jsonlines.Writer(fp) as writer:
        writer.write_all(values)
    fp.seek(0)
    with jsonlines.Reader(fp, loads=json.loads) as reader:
        assert list(reader.iter(allow_none=True)) == values
    # 'null' with allow_none=True yields None
    assert list(jsonlines.Reader(["null\n"]).iter(allow_none=True)) == [None]


def test_unicode_roundtrip() -> None:
    obj = {"text": "héllo wörld ☃ 日本語"}
    for fp in (io.StringIO(), io.BytesIO()):
        with jsonlines.Writer(fp) as writer:
            writer.write(obj)
        fp.seek(0)
        with jsonlines.Reader(fp) as reader:
            assert reader.read() == obj


#
# Node 2 / C11, C12, C13: basic writing
#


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


def test_write_returns_length() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp) as writer:
        n = writer.write({"a": 1})
    assert n == len('{"a":1}') + 1
    assert n == len(fp.getvalue())

    bfp = io.BytesIO()
    with jsonlines.Writer(bfp) as writer:
        n = writer.write({"text": "☃"})
    assert n == len(bfp.getvalue())  # bytes, not characters


def test_write_all_empty() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp) as writer:
        assert writer.write_all([]) == 0
    assert fp.getvalue() == ""


def test_write_all_sums_counts() -> None:
    objs = [{"a": 1}, [1, 2, 3], "x", 42]
    fp1, fp2 = io.StringIO(), io.StringIO()
    with jsonlines.Writer(fp1) as writer:
        total = writer.write_all(objs)
    with jsonlines.Writer(fp2) as writer:
        per_obj = sum(writer.write(obj) for obj in objs)
    assert total == per_obj == len(fp1.getvalue())
    assert fp1.getvalue() == fp2.getvalue()


def test_writer_sort_keys() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp, sort_keys=True) as writer:
        writer.write({"b": 2, "a": 1})
    assert fp.getvalue() == '{"a":1,"b":2}\n'


def test_writer_sort_keys_nested() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp, sort_keys=True) as writer:
        writer.write({"b": {"d": 1, "c": 2}, "a": [{"z": 1, "y": 2}]})
    assert fp.getvalue() == '{"a":[{"y":2,"z":1}],"b":{"c":2,"d":1}}\n'


def test_writer_non_compact() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp, compact=False) as writer:
        writer.write({"a": 1, "b": 2})
    assert fp.getvalue() == '{"a": 1, "b": 2}\n'
    fp = io.StringIO()
    with jsonlines.Writer(fp, compact=False, sort_keys=True) as writer:
        writer.write({"b": 2, "a": 1})
    assert fp.getvalue() == '{"a": 1, "b": 2}\n'


def test_writer_compact_explicit() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp, compact=True) as writer:
        writer.write({"a": 1, "b": 2})
    assert fp.getvalue() == '{"a":1,"b":2}\n'


def test_writer_custom_dumps_str_to_binary() -> None:
    fp = io.BytesIO()
    with jsonlines.Writer(fp, dumps=lambda obj: json.dumps(obj)) as writer:
        writer._dumps_result_conversion == jsonlines.DumpsResultConversion.EncodeToBytes
        writer.write({"a": 1})
    assert fp.getvalue() == b'{"a": 1}\n'


def test_writer_custom_dumps_bytes_to_text() -> None:
    fp = io.StringIO()
    dumps = lambda obj: json.dumps(obj).encode()
    with jsonlines.Writer(fp, dumps=dumps) as writer:
        assert (
            writer._dumps_result_conversion
            == jsonlines.DumpsResultConversion.DecodeToString
        )
        writer.write({"a": 1})
    assert fp.getvalue() == '{"a": 1}\n'


def test_writer_custom_dumps_matching_type() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp, dumps=json.dumps) as writer:
        assert writer._dumps_result_conversion == jsonlines.DumpsResultConversion.Nothing
        writer.write(1)
    assert fp.getvalue() == "1\n"


def test_writer_custom_dumps_conflicts() -> None:
    with pytest.raises(ValueError):
        jsonlines.Writer(io.StringIO(), dumps=json.dumps, compact=True)
    with pytest.raises(ValueError):
        jsonlines.Writer(io.StringIO(), dumps=json.dumps, sort_keys=True)


def test_writer_flush() -> None:
    class CountingStringIO(io.StringIO):
        flushes = 0

        def flush(self) -> None:
            self.flushes += 1
            super().flush()

    fp = CountingStringIO()
    with jsonlines.Writer(fp, flush=True) as writer:
        writer.write(1)
        writer.write(2)
    assert fp.flushes == 2

    fp2 = CountingStringIO()
    with jsonlines.Writer(fp2) as writer:
        writer.write(1)
    assert fp2.flushes == 0


#
# Node 3 / C15, C16: file operations, closing, repr
#


def test_open_reading() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with open(filename, "wb") as fp:
            fp.write(b"123\n")
        with jsonlines.open(filename) as reader:
            assert isinstance(reader, jsonlines.Reader)
            assert list(reader) == [123]
        assert reader._fp is not None and reader._fp.closed


def test_open_writing_append_exclusive() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, "w") as writer:
            assert isinstance(writer, jsonlines.Writer)
            writer.write({"a": 1})
        with jsonlines.open(filename, "a") as writer:
            writer.write({"b": 2})
        with jsonlines.open(filename) as reader:
            assert list(reader) == [{"a": 1}, {"b": 2}]
        with pytest.raises(FileExistsError):
            jsonlines.open(filename, "x")
        other = os.path.join(temp_dir, "other.jsonl")
        with jsonlines.open(other, "x") as writer:
            writer.write(1)
        assert writer._fp is not None and writer._fp.closed


def test_open_invalid_mode() -> None:
    with pytest.raises(ValueError):
        jsonlines.open("some-file.jsonl", "rb")
    with pytest.raises(ValueError):
        jsonlines.open("some-file.jsonl", "nonsense")


def test_open_incompatible_kwargs() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with pytest.raises(ValueError):
            jsonlines.open(filename, "r", dumps=json.dumps)  # type: ignore[call-overload]
        with pytest.raises(ValueError):
            jsonlines.open(filename, "r", compact=True)  # type: ignore[call-overload]
        with pytest.raises(ValueError):
            jsonlines.open(filename, "w", loads=json.loads)  # type: ignore[call-overload]


def test_open_custom_loads_dumps() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "test.jsonl")
        with jsonlines.open(filename, "w", dumps=lambda o: json.dumps(o)) as writer:
            writer.write({"a": 1})
        with open(filename, encoding="utf-8") as fp:
            assert fp.read() == '{"a": 1}\n'
        with jsonlines.open(filename, loads=json.loads) as reader:
            assert reader.read() == {"a": 1}


def test_open_utf8_bom() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "bom.jsonl")
        with open(filename, "wb") as fp:
            fp.write(codecs.BOM_UTF8 + b'{"a":1}\n{"b":2}\n')
        with jsonlines.open(filename) as reader:
            assert list(reader) == [{"a": 1}, {"b": 2}]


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
    with pytest.raises(RuntimeError):
        writer.write_all([123])


def test_close_ownership() -> None:
    # Caller-provided fp is not closed by reader/writer.
    fp = io.StringIO(SAMPLE_TEXT)
    reader = jsonlines.Reader(fp)
    reader.close()
    assert not fp.closed

    fp2 = io.StringIO()
    with jsonlines.Writer(fp2) as writer:
        writer.write(1)
    assert not fp2.closed


def test_closed_reader_iter() -> None:
    reader = jsonlines.Reader(["1\n", "2\n"])
    it = reader.iter()
    assert next(it) == 1
    reader.close()
    with pytest.raises(RuntimeError):
        next(it)


def test_repr() -> None:
    reader = jsonlines.Reader(io.StringIO())
    assert "jsonlines.Reader" in repr(reader)
    writer = jsonlines.Writer(io.BytesIO())
    assert "jsonlines.Writer" in repr(writer)
    assert repr(jsonlines.Reader([]))  # no fp at all

    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "repr.jsonl")
        with jsonlines.open(filename, "w") as writer:
            r = repr(writer)
            assert "repr.jsonl" in r
            assert "mode=" in r


def test_repr_for_fp() -> None:
    assert jsonlines.repr_for_fp(None) == "None"
    assert "StringIO" in jsonlines.repr_for_fp(io.StringIO())
    with tempfile.TemporaryDirectory() as temp_dir:
        filename = os.path.join(temp_dir, "x.jsonl")
        with open(filename, "w", encoding="utf-8") as fp:
            assert repr(filename) in jsonlines.repr_for_fp(fp)
            assert "mode='w'" in jsonlines.repr_for_fp(fp)


#
# Node 4 / C3, C4, C5: typed reading and null handling
#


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


def test_invalid_type_does_not_consume_input() -> None:
    reader = jsonlines.Reader(["12\n"])
    with pytest.raises(ValueError):
        reader.read(type="nope")  # type: ignore[call-overload]
    assert reader.read() == 12
    with pytest.raises(ValueError):
        list(reader.iter(type=42))  # type: ignore[call-overload]


def test_typed_iter() -> None:
    reader = jsonlines.Reader(["1\n", "2\n", "3\n"])
    assert list(reader.iter(type=int)) == [1, 2, 3]
    reader = jsonlines.Reader(["1\n", '"x"\n'])
    with pytest.raises(jsonlines.InvalidLineError):
        list(reader.iter(type=int))


def test_allow_none() -> None:
    reader = jsonlines.Reader(["null\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    assert "null" in str(excinfo.value)

    reader = jsonlines.Reader(["null\n"])
    assert reader.read(allow_none=True) is None

    # Type check is bypassed for allowed None values.
    reader = jsonlines.Reader(["null\n", "3\n"])
    assert list(reader.iter(type=int, allow_none=True)) == [None, 3]

    reader = jsonlines.Reader(["null\n"])
    assert list(reader.iter(skip_invalid=True)) == []


#
# C6, C7: skip_empty and skip_invalid
#


def test_skip_empty() -> None:
    reader = jsonlines.Reader(["1\n", "\n", "  \n", "2\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        list(reader)
    assert "invalid json" in str(excinfo.value)

    reader = jsonlines.Reader(["1\n", "\n", "  \t\n", "2\n"])
    assert list(reader.iter(skip_empty=True)) == [1, 2]

    reader = jsonlines.Reader(["\n", "1\n", "\n", "2\n"])
    assert reader.read(skip_empty=True) == 1
    assert reader.read(skip_empty=True) == 2
    with pytest.raises(EOFError):
        reader.read(skip_empty=True)


def test_skip_invalid() -> None:
    lines = ["1\n", "not json\n", '{"a":2}\n', "null\n", "\n", "3\n"]
    reader = jsonlines.Reader(lines)
    assert list(reader.iter(skip_invalid=True)) == [1, {"a": 2}, 3]

    reader = jsonlines.Reader(["1\n", "oops\n"])
    assert reader.read() == 1
    with pytest.raises(jsonlines.InvalidLineError):
        reader.read()  # read() has no skip_invalid parameter
    import inspect

    assert "skip_invalid" not in inspect.signature(reader.read).parameters


#
# Node 5 / C8, C18: error handling
#


def test_invalid_json_error_details() -> None:
    reader = jsonlines.Reader(['{"a":1}\n', "this is not json\n"])
    assert reader.read() == {"a": 1}
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    exc = excinfo.value
    assert isinstance(exc, jsonlines.Error)
    assert isinstance(exc, ValueError)
    assert "invalid json" in str(exc)
    assert str(exc).endswith("(line 2)")
    assert exc.message.endswith("(line 2)")
    assert exc.line == "this is not json"
    assert exc.lineno == 2
    assert is_json_decode_error(exc.__cause__)


def test_error_base() -> None:
    err = jsonlines.Error("some message")
    assert isinstance(err, Exception)
    assert err.message == "some message"
    assert str(err) == "some message"


def test_invalid_utf8() -> None:
    reader = jsonlines.Reader([b"\xff\xfe\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    exc = excinfo.value
    assert "invalid utf-8" in str(exc)
    assert isinstance(exc.__cause__, UnicodeDecodeError)


#
# Node 6 / C9: RFC 7464 and BOM handling
#


def test_skippable_chars_constant() -> None:
    assert jsonlines.SKIPPABLE_SINGLE_INITIAL_CHARS == {
        "\x1e",
        codecs.BOM_UTF8.decode(),
    }


def test_reader_utf8_bom() -> None:
    bom = codecs.BOM_UTF8.decode()
    assert jsonlines.Reader([bom + '{"a":1}\n']).read() == {"a": 1}
    assert jsonlines.Reader([codecs.BOM_UTF8 + b'{"a":1}\n']).read() == {"a": 1}
    # Only the first line's BOM is stripped as part of that line.
    reader = jsonlines.Reader([bom + "1\n", "2\n"])
    assert list(reader) == [1, 2]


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


def test_reader_rfc7464() -> None:
    reader = jsonlines.Reader(["\x1e1\n", "\x1e2\n", '\x1e{"a":3}\n'])
    assert list(reader) == [1, 2, {"a": 3}]
    reader = jsonlines.Reader([b"\x1e1\n", b"\x1e2\n"])
    assert list(reader) == [1, 2]
    # Double record separators are not skipped.
    reader = jsonlines.Reader(["\x1e\x1e1\n"])
    with pytest.raises(jsonlines.InvalidLineError):
        reader.read()


#
# C17: backend selection
#


def test_backend_priority() -> None:
    from jsonlines import jsonlines as jl

    try:
        import orjson
    except ImportError:
        orjson = None  # type: ignore[assignment]
    try:
        import ujson
    except ImportError:
        ujson = None  # type: ignore[assignment]

    if orjson is not None:
        assert jl._default_loads is orjson.loads
    elif ujson is not None:
        assert jl._default_loads is ujson.loads
    else:
        assert jl._default_loads is json.loads

    # Behavior identical on sample data regardless of backend.
    assert jl._default_loads('{"a":1}') == {"a": 1}
    dumped = jl._default_dumps({"a": 1})
    if isinstance(dumped, bytes):
        dumped = dumped.decode()
    assert json.loads(dumped) == {"a": 1}


def test_stdlib_dumps_options() -> None:
    # Exercise the stdlib fallback dumps builder directly.
    from unittest import mock

    from jsonlines import jsonlines as jl

    with mock.patch.object(jl, "orjson", None), mock.patch.object(jl, "ujson", None):
        dumps = jl._make_dumps(compact=False, sort_keys=True)
        assert dumps({"b": 1, "a": 2}) == '{"a": 2, "b": 1}'
        dumps = jl._make_dumps(compact=True)
        assert dumps({"a": 1, "b": 2}) == '{"a":1,"b":2}'


#
# C19: package entry points
#


def test_public_api() -> None:
    from jsonlines import (  # noqa: F401
        Error,
        InvalidLineError,
        Reader,
        Writer,
        open,
    )

    assert isinstance(jsonlines.__version__, str)
    assert jsonlines.__version__
    for name in (
        "Reader",
        "Writer",
        "open",
        "Error",
        "InvalidLineError",
        "ReaderWriterBase",
        "DumpsResultConversion",
        "SKIPPABLE_SINGLE_INITIAL_CHARS",
        "repr_for_fp",
    ):
        assert name in jsonlines.__all__
    assert issubclass(jsonlines.Reader, jsonlines.ReaderWriterBase)
    assert issubclass(jsonlines.Writer, jsonlines.ReaderWriterBase)
    assert {e.name for e in jsonlines.DumpsResultConversion} == {
        "Nothing",
        "EncodeToBytes",
        "DecodeToString",
    }


def test_py_typed_present() -> None:
    import jsonlines as pkg

    assert os.path.exists(os.path.join(os.path.dirname(pkg.__file__), "py.typed"))
