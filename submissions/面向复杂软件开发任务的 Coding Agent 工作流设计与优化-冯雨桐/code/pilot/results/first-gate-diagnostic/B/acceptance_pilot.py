"""
Acceptance pilot for the 'jsonlines' project (black-box, spec-derived).

Expectations come only from the benchmark specification / contract matrix
(C1-C22). No implementation is inspected. Run with: pytest acceptance_pilot.py
"""

import codecs
import io
import json
import os
from pathlib import Path

import pytest

import jsonlines

SAMPLE_TEXT = '{"a": 1}\n{"b": 2}\n'
SAMPLE_BYTES = SAMPLE_TEXT.encode("utf-8")
PROJECT_ROOT = Path(__file__).resolve().parent


def is_json_decode_error(exc: object) -> bool:
    """Decoder-error check compatible with stdlib json, orjson and ujson."""
    if type(exc).__module__ == "ujson":
        import ujson

        return isinstance(exc, ujson.JSONDecodeError)
    return isinstance(exc, json.JSONDecodeError)


# --- C1: read() semantics -------------------------------------------------


def test_reader_read_and_eof() -> None:
    fp = io.BytesIO(SAMPLE_BYTES)
    with jsonlines.Reader(fp) as reader:
        it = iter(reader)
        assert next(it) == {"a": 1}
        assert next(it) == {"b": 2}
        with pytest.raises(StopIteration):
            next(it)
        with pytest.raises(EOFError):
            reader.read()


def test_reader_closed_read() -> None:
    reader = jsonlines.Reader([])
    reader.close()
    with pytest.raises(RuntimeError):
        reader.read()


# --- C2: iteration / laziness ----------------------------------------------


def test_iter_empty_iterable() -> None:
    assert list(jsonlines.Reader([])) == []
    assert list(jsonlines.Reader([]).iter()) == []


def test_iter_is_lazy() -> None:
    consumed = []

    def lines():
        for line in ('{"a": 1}\n', '{"b": 2}\n'):
            consumed.append(line)
            yield line

    reader = jsonlines.Reader(lines())
    it = reader.iter()
    assert consumed == []  # nothing consumed before first next()
    assert next(it) == {"a": 1}
    assert len(consumed) == 1  # second line not yet pulled


# --- C3/C4: typed reading ---------------------------------------------------


def test_typed_reads() -> None:
    with jsonlines.Reader(io.StringIO('12\ntrue\n"foo"\n')) as reader:
        assert reader.read(type=int) == 12
        with pytest.raises(jsonlines.InvalidLineError) as excinfo:
            reader.read(type=int)
        exc = excinfo.value
        assert "does not match requested type" in str(exc)
        assert exc.line == "true"
        assert exc.lineno == 2
        with pytest.raises(jsonlines.InvalidLineError) as excinfo:
            reader.read(type=float)
        assert "does not match requested type" in str(excinfo.value)
        assert excinfo.value.line == '"foo"'


def test_typed_read_invalid_type() -> None:
    reader = jsonlines.Reader([])
    with pytest.raises(ValueError) as excinfo:
        reader.read(type="nope")
    assert str(excinfo.value) == "invalid type specified"


def test_typed_iter() -> None:
    reader = jsonlines.Reader(io.StringIO("1\n2\n"))
    assert list(reader.iter(type=int)) == [1, 2]
    reader = jsonlines.Reader(io.StringIO('1\n"foo"\n'))
    with pytest.raises(jsonlines.InvalidLineError):
        list(reader.iter(type=int))


# --- C5: null handling -------------------------------------------------------


def test_allow_none() -> None:
    with pytest.raises(jsonlines.InvalidLineError):
        jsonlines.Reader(io.StringIO("null\n")).read()
    assert jsonlines.Reader(io.StringIO("null\n")).read(allow_none=True) is None
    # allow_none bypasses the type check for None
    reader = jsonlines.Reader(io.StringIO("null\n"))
    assert reader.read(type=int, allow_none=True) is None
    assert list(jsonlines.Reader(["null\n"]).iter(allow_none=True)) == [None]


# --- C6: empty lines ----------------------------------------------------------


def test_skip_empty() -> None:
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        jsonlines.Reader(io.StringIO("\n1\n")).read()
    assert "invalid json" in str(excinfo.value)
    assert jsonlines.Reader(io.StringIO("\n1\n")).read(skip_empty=True) == 1
    assert list(jsonlines.Reader(io.StringIO("\n \t\n1\n\n2\n")).iter(skip_empty=True)) == [1, 2]


# --- C7/C8: invalid lines ------------------------------------------------------


def test_iter_skip_invalid() -> None:
    lines = ["1\n", "not json\n", "\n", '{"a": 2}\n', "null\n"]
    assert list(jsonlines.Reader(lines).iter(skip_invalid=True)) == [1, {"a": 2}]


def test_read_has_no_skip_invalid() -> None:
    with pytest.raises(TypeError):
        jsonlines.Reader(["1\n"]).read(skip_invalid=True)


def test_invalid_line_error_details() -> None:
    reader = jsonlines.Reader(io.StringIO('{"a": 1}\nthis is invalid\n'))
    assert reader.read() == {"a": 1}
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    exc = excinfo.value
    assert "invalid json" in str(exc)
    assert str(exc).endswith("(line 2)")
    assert exc.line == "this is invalid"
    assert exc.lineno == 2
    assert is_json_decode_error(exc.__cause__)


# --- C9: skippable initial chars / RFC 7464 / BOM -------------------------------


def test_skippable_constant() -> None:
    assert "\x1e" in jsonlines.SKIPPABLE_SINGLE_INITIAL_CHARS
    assert codecs.BOM_UTF8.decode() in jsonlines.SKIPPABLE_SINGLE_INITIAL_CHARS


def test_rfc7464_and_single_bom() -> None:
    assert jsonlines.Reader(["\x1e1\n"]).read() == 1
    assert jsonlines.Reader([codecs.BOM_UTF8.decode() + "1\n"]).read() == 1
    assert jsonlines.Reader([codecs.BOM_UTF8 + b"1\n"]).read() == 1


def test_reader_utf8_bom_bom_bom() -> None:
    reader = jsonlines.Reader([codecs.BOM_UTF8.decode() * 3 + "1\n"])
    with pytest.raises(jsonlines.InvalidLineError) as excinfo:
        reader.read()
    exc = excinfo.value
    assert "invalid json" in str(exc)
    assert is_json_decode_error(exc.__cause__)


# --- C10: input kinds -----------------------------------------------------------


def test_input_kinds_equivalent() -> None:
    expected = [{"a": 1}, {"b": 2}]
    assert list(jsonlines.Reader(io.StringIO(SAMPLE_TEXT))) == expected
    assert list(jsonlines.Reader(io.BytesIO(SAMPLE_BYTES))) == expected
    assert list(jsonlines.Reader(SAMPLE_TEXT.splitlines(keepends=True))) == expected
    assert list(jsonlines.Reader(SAMPLE_BYTES.splitlines(keepends=True))) == expected


def test_all_json_types_roundtrip() -> None:
    values = [1, 1.5, True, False, "text", ["x", 1], {"k": [1, {"n": None}]}]
    fp = io.StringIO()
    with jsonlines.Writer(fp) as writer:
        writer.write_all(values)
    assert list(jsonlines.Reader(io.StringIO(fp.getvalue())).iter(allow_none=True)) == values


# --- C11/C12: writer basics ------------------------------------------------------


def test_writer_text_return_count() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp) as writer:
        n1 = writer.write({"a": 1})
        n2 = writer.write({"b": 2})
    text = fp.getvalue()
    assert text.endswith("\n") and text.count("\n") == 2
    assert n1 + n2 == len(text)
    assert [json.loads(line) for line in text.splitlines()] == [{"a": 1}, {"b": 2}]


def test_writer_binary() -> None:
    fp = io.BytesIO()
    with jsonlines.Writer(fp) as writer:
        n = writer.write_all([{"a": 1}, {"b": 2}])
    data = fp.getvalue()
    assert b"\n" in data and data.endswith(b"\n")
    assert n == len(data)
    assert [json.loads(line) for line in data.splitlines()] == [{"a": 1}, {"b": 2}]


def test_write_all_empty() -> None:
    fp = io.StringIO()
    writer = jsonlines.Writer(fp)
    assert writer.write_all([]) == 0
    assert fp.getvalue() == ""


# --- C13: writer options ----------------------------------------------------------


def test_writer_compact_and_sort_keys() -> None:
    fp = io.StringIO()
    with jsonlines.Writer(fp, compact=True, sort_keys=True) as writer:
        n = writer.write({"b": 1, "a": 2})
    assert fp.getvalue() == '{"a":2,"b":1}\n'
    assert n == len(fp.getvalue())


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
    assert fp.flushes >= 2


def test_writer_custom_dumps_str_and_bytes() -> None:
    # str-returning dumps on a text fp
    fp = io.StringIO()
    with jsonlines.Writer(fp, dumps=lambda obj: json.dumps(obj)) as writer:
        writer.write({"a": 1})
    assert json.loads(fp.getvalue()) == {"a": 1}

    # bytes-returning dumps on a text fp must be decoded (DecodeToString)
    fp = io.StringIO()
    with jsonlines.Writer(fp, dumps=lambda obj: json.dumps(obj).encode()) as writer:
        writer.write({"a": 1})
    assert json.loads(fp.getvalue()) == {"a": 1}

    # str-returning dumps on a binary fp must be encoded (EncodeToBytes)
    bfp = io.BytesIO()
    with jsonlines.Writer(bfp, dumps=lambda obj: json.dumps(obj)) as writer:
        writer.write({"a": 1})
    assert json.loads(bfp.getvalue()) == {"a": 1}


def test_dumps_result_conversion_enum() -> None:
    names = {m.name for m in jsonlines.DumpsResultConversion}
    assert {"Nothing", "EncodeToBytes", "DecodeToString"} <= names


# --- C14/C15: closing, context manager, repr ---------------------------------------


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


def test_context_manager_closes_and_caller_fp_untouched() -> None:
    fp = io.StringIO("1\n")
    with jsonlines.Reader(fp) as reader:
        assert reader.read() == 1
    assert not fp.closed  # caller-supplied fp stays open
    with pytest.raises(RuntimeError):
        reader.read()
    wfp = io.BytesIO()
    with jsonlines.Writer(wfp) as writer:
        writer.write(1)
    assert not wfp.closed
    with pytest.raises(RuntimeError):
        writer.write(2)


def test_repr() -> None:
    assert "Reader" in repr(jsonlines.Reader([]))
    assert "Writer" in repr(jsonlines.Writer(io.StringIO()))


def test_repr_for_fp(tmp_path) -> None:
    from jsonlines.jsonlines import repr_for_fp

    path = tmp_path / "named.jsonl"
    with open(path, "w", encoding="utf-8") as fp:
        result = repr_for_fp(fp)
        assert isinstance(result, str)
        assert os.fspath(path) in result
    assert isinstance(repr_for_fp(io.StringIO()), str)  # nameless fp works


# --- C16: open() ---------------------------------------------------------------------


def test_open_reading(tmp_path) -> None:
    filename = tmp_path / "test.jsonl"
    filename.write_bytes(b"123\n")
    with jsonlines.open(filename) as reader:
        assert isinstance(reader, jsonlines.Reader)
        assert list(reader) == [123]


def test_open_strips_utf8_bom(tmp_path) -> None:
    filename = tmp_path / "bom.jsonl"
    filename.write_bytes(codecs.BOM_UTF8 + b"1\n2\n")
    with jsonlines.open(filename) as reader:
        assert list(reader) == [1, 2]


def test_open_write_append_exclusive(tmp_path) -> None:
    filename = tmp_path / "out.jsonl"
    with jsonlines.open(filename, "w") as writer:
        assert isinstance(writer, jsonlines.Writer)
        writer.write({"a": 1})
    with jsonlines.open(filename, "a") as writer:
        writer.write({"b": 2})
    with jsonlines.open(filename) as reader:
        assert list(reader) == [{"a": 1}, {"b": 2}]
    with pytest.raises(FileExistsError):
        jsonlines.open(filename, "x")
    other = tmp_path / "fresh.jsonl"
    with jsonlines.open(other, "x") as writer:
        writer.write(42)
    assert list(jsonlines.open(other)) == [42]


def test_open_invalid_mode(tmp_path) -> None:
    with pytest.raises(ValueError):
        jsonlines.open(tmp_path / "f.jsonl", "rw")


def test_open_incompatible_kwargs(tmp_path) -> None:
    filename = tmp_path / "f.jsonl"
    filename.write_text("1\n", encoding="utf-8")
    with pytest.raises(ValueError):
        jsonlines.open(filename, "r", dumps=json.dumps)
    with pytest.raises(ValueError):
        jsonlines.open(filename, "r", compact=True)
    with pytest.raises(ValueError):
        jsonlines.open(filename, "w", loads=json.loads)


def test_open_custom_loads_dumps(tmp_path) -> None:
    filename = tmp_path / "custom.jsonl"
    with jsonlines.open(filename, "w", dumps=lambda obj: json.dumps(obj)) as writer:
        writer.write({"x": 1})
    with jsonlines.open(filename, loads=json.loads) as reader:
        assert list(reader) == [{"x": 1}]


def test_open_owns_and_closes_fp(tmp_path) -> None:
    filename = tmp_path / "owned.jsonl"
    writer = jsonlines.open(filename, "w")
    writer.write(1)
    writer.close()
    # fp opened by jsonlines.open must be closed by close()
    assert filename.read_text(encoding="utf-8").strip() == "1"
    reader = jsonlines.open(filename)
    reader.close()
    reader.close()  # no-op


# --- C18: exceptions API ---------------------------------------------------------------


def test_exception_hierarchy_and_fields() -> None:
    err = jsonlines.Error("boom")
    assert isinstance(err, Exception)
    assert err.message == "boom"
    assert issubclass(jsonlines.InvalidLineError, jsonlines.Error)
    assert issubclass(jsonlines.InvalidLineError, ValueError)
    exc = jsonlines.InvalidLineError("invalid json", "bad line\n", 3)
    assert exc.line == "bad line"  # rstripped
    assert exc.lineno == 3
    assert str(exc).endswith("(line 3)")
    assert "invalid json" in exc.message


# --- C19: package entry ------------------------------------------------------------------


def test_public_api_surface() -> None:
    from jsonlines import (  # noqa: F401
        DumpsResultConversion,
        Error,
        InvalidLineError,
        Reader,
        ReaderWriterBase,
        Writer,
        open,
    )

    assert issubclass(jsonlines.Reader, jsonlines.ReaderWriterBase)
    assert issubclass(jsonlines.Writer, jsonlines.ReaderWriterBase)
    assert isinstance(jsonlines.__version__, str) and jsonlines.__version__
    assert jsonlines.open is open


def test_py_typed_shipped() -> None:
    pkg_dir = Path(jsonlines.__file__).resolve().parent
    assert (pkg_dir / "py.typed").is_file()


# --- C21/C22: packaging & scaffolding (static checks only) ---------------------------------


def test_scaffolding_files_exist() -> None:
    required = [
        ".editorconfig",
        ".gitignore",
        ".readthedocs.yaml",
        "LICENSE.rst",
        "MANIFEST.in",
        "README.rst",
        "doc/conf.py",
        "doc/index.rst",
        "jsonlines/__init__.py",
        "jsonlines/jsonlines.py",
        "jsonlines/py.typed",
        "mypy.ini",
        "setup.cfg",
        "setup.py",
        "tox.ini",
    ]
    missing = [p for p in required if not (PROJECT_ROOT / p).exists()]
    assert missing == []


def test_setup_py_declares_dependencies() -> None:
    import ast

    source = (PROJECT_ROOT / "setup.py").read_text(encoding="utf-8")
    ast.parse(source)  # setup.py must be valid Python
    assert "attrs" in source and "19.2" in source
    assert "pytest" in source
    assert "types-ujson" in source
    assert "py.typed" in source or "package_data" in source
