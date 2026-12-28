"""
JSON Lines (https://jsonlines.org/) reader and writer.

This module provides :class:`Reader` and :class:`Writer` classes for
line-by-line processing of JSON Lines data, plus a convenience
:func:`open` function.  It prefers the ``orjson`` library for
encoding/decoding when available, falls back to ``ujson``, and finally
to the standard library :mod:`json` module.
"""

import builtins
import codecs
import enum
import functools
import io
import json
import os
import reprlib
from typing import (
    IO,
    Any,
    Callable,
    Iterable,
    Iterator,
    Literal,
    Optional,
    Set,
    Type,
    TypeVar,
    Union,
    overload,
)

import attr

try:
    import orjson
except ImportError:  # pragma: no cover - depends on environment
    orjson = None  # type: ignore[assignment]

try:
    import ujson
except ImportError:  # pragma: no cover - depends on environment
    ujson = None  # type: ignore[assignment]


__all__ = [
    "DumpsResultConversion",
    "Error",
    "InvalidLineError",
    "Reader",
    "ReaderWriterBase",
    "SKIPPABLE_SINGLE_INITIAL_CHARS",
    "Writer",
    "open",
    "repr_for_fp",
]


#: Generic type variable used for typed reads.
T = TypeVar("T")

#: Type variable bound to reader/writer instances (for context managers).
ReaderWriterT = TypeVar("ReaderWriterT", bound="ReaderWriterBase")

#: Things that can be passed to :func:`open`.
Openable = Union[str, bytes, int, "os.PathLike[str]", "os.PathLike[bytes]"]

#: A callable that decodes a JSON string/bytes into a Python value.
LoadsCallable = Callable[[Union[str, bytes]], Any]

#: A callable that encodes a Python value into a JSON string/bytes.
DumpsCallable = Callable[[Any], Union[str, bytes]]

#: Characters that may appear at the start of a line and that should be
#: skipped when parsing: the RFC 7464 record separator and the UTF-8 BOM.
SKIPPABLE_SINGLE_INITIAL_CHARS: Set[str] = {
    "\x1e",  # RFC 7464 record separator
    codecs.BOM_UTF8.decode(),  # UTF-8 byte order mark
}


#
# Default JSON backend selection: prefer orjson, then ujson, then json.
#

if orjson is not None:

    _default_loads: LoadsCallable = orjson.loads

    def _default_dumps(obj: Any) -> bytes:
        return orjson.dumps(obj)

elif ujson is not None:

    _default_loads = ujson.loads

    def _default_dumps(obj: Any) -> str:
        return ujson.dumps(obj, ensure_ascii=False, escape_forward_slashes=False)

else:

    _default_loads = json.loads

    def _default_dumps(obj: Any) -> str:
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _sort_object_keys(obj: Any) -> Any:
    """
    Return a copy of a value with all dict keys sorted recursively,
    for backends without native key-sorting support.
    """
    if isinstance(obj, dict):
        return {key: _sort_object_keys(obj[key]) for key in sorted(obj)}
    if isinstance(obj, (list, tuple)):
        return [_sort_object_keys(value) for value in obj]
    return obj


def _make_dumps(
    *,
    compact: Optional[bool] = None,
    sort_keys: Optional[bool] = None,
) -> DumpsCallable:
    """
    Build a dumps callable for the selected JSON backend, honoring the
    ``compact`` and ``sort_keys`` options.  Output is compact by default.
    """
    if compact is False:
        # Only the stdlib json module supports non-compact separators.
        result: DumpsCallable = functools.partial(
            json.dumps, ensure_ascii=False, sort_keys=bool(sort_keys)
        )
        return result

    if orjson is not None:
        option = orjson.OPT_SORT_KEYS if sort_keys else 0

        def dumps(obj: Any) -> bytes:
            return orjson.dumps(obj, option=option)

        return dumps

    if ujson is not None:
        if sort_keys:

            def dumps(obj: Any) -> str:
                return ujson.dumps(
                    _sort_object_keys(obj),
                    ensure_ascii=False,
                    escape_forward_slashes=False,
                )

            return dumps
        return _default_dumps

    result = functools.partial(
        json.dumps,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=bool(sort_keys),
    )
    return result


class DumpsResultConversion(enum.Enum):
    """
    How the result of a dumps callable must be converted before it can be
    written to the underlying (text or binary) file object.
    """

    Nothing = enum.auto()
    EncodeToBytes = enum.auto()
    DecodeToString = enum.auto()


def repr_for_fp(fp: Optional[Union[IO[str], IO[bytes]]]) -> str:
    """
    Return a readable string representation of a file object, using its
    name and mode when available.
    """
    if fp is None:
        return "None"
    name = getattr(fp, "name", None)
    mode = getattr(fp, "mode", None)
    if name is not None and mode is not None:
        return f"{name!r} mode={mode!r}"
    if name is not None:
        return repr(name)
    return reprlib.repr(fp)


@attr.s(auto_exc=True, auto_attribs=True)
class Error(Exception):
    """
    Base error class.
    """

    message: str


@attr.s(auto_exc=True, auto_attribs=True, init=False)
class InvalidLineError(Error, ValueError):
    """
    Error raised when an invalid line is encountered.

    The invalid line is available as the :attr:`line` attribute, and the
    line number as :attr:`lineno`.  Lines are numbered starting at one.
    """

    #: The invalid line
    line: Union[str, bytes]

    #: The line number
    lineno: int

    def __init__(self, message: str, line: Union[str, bytes], lineno: int) -> None:
        self.line = line.rstrip()
        self.lineno = lineno
        super().__init__(f"{message} (line {lineno})")


@attr.s(auto_attribs=True, repr=False)
class ReaderWriterBase:
    """
    Shared behaviour for readers and writers: closing, representation,
    and context manager support.
    """

    _fp: Optional[Union[IO[str], IO[bytes]]] = None
    _should_close_fp: bool = False
    _closed: bool = False

    def close(self) -> None:
        """
        Close this reader/writer.

        This closes the underlying file if that file has been opened by
        this reader/writer. When an already opened file-like object was
        provided, the caller is responsible for closing it.
        """
        if self._closed:
            return
        self._closed = True
        if self._fp is not None and self._should_close_fp:
            self._fp.close()

    def _repr_for_wrapped(self) -> str:
        return repr_for_fp(self._fp)

    def __repr__(self) -> str:
        return "<jsonlines.{} at 0x{:x} {}>".format(
            type(self).__name__, id(self), self._repr_for_wrapped()
        )

    def __enter__(self: ReaderWriterT) -> ReaderWriterT:
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.close()


def _is_binary_fp(fp: Any) -> bool:
    return isinstance(fp, (io.RawIOBase, io.BufferedIOBase))


@attr.s(auto_attribs=True, repr=False, init=False)
class Reader(ReaderWriterBase):
    """
    Reader for the JSON Lines format.

    Use :meth:`read` to read a single value, or :meth:`iter` (or
    ``iter(reader)``) to iterate over all values.

    :param file_or_iterable: a file-like object opened for reading, or an
        iterable yielding lines (either ``str`` or ``bytes``)
    :param loads: a custom JSON decoding function, defaulting to the
        loads callable of the best available JSON backend
    """

    _loads: LoadsCallable = attr.ib(kw_only=True)
    _line_iter: Iterator[Union[str, bytes]] = attr.ib(kw_only=True)
    _lineno: int = attr.ib(kw_only=True, default=0)

    def __init__(
        self,
        file_or_iterable: Union[IO[str], IO[bytes], Iterable[Union[str, bytes]]],
        *,
        loads: Optional[LoadsCallable] = None,
    ) -> None:
        fp = file_or_iterable if isinstance(file_or_iterable, io.IOBase) else None
        super().__init__(fp=fp, should_close_fp=False)
        self._loads = loads if loads is not None else _default_loads
        self._line_iter = iter(file_or_iterable)
        self._lineno = 0

    @overload
    def read(
        self,
        *,
        type: None = None,
        allow_none: Literal[False] = False,
        skip_empty: bool = False,
    ) -> Any: ...

    @overload
    def read(
        self,
        *,
        type: Type[T],
        allow_none: Literal[False] = False,
        skip_empty: bool = False,
    ) -> T: ...

    @overload
    def read(
        self,
        *,
        type: Optional[Type[T]] = None,
        allow_none: Literal[True],
        skip_empty: bool = False,
    ) -> Optional[T]: ...

    def read(
        self,
        *,
        type: Optional[Type[Any]] = None,
        allow_none: bool = False,
        skip_empty: bool = False,
    ) -> Any:
        """
        Read and decode a single value from the stream.

        :param type: the type of value to expect; a mismatch raises
            :class:`InvalidLineError`
        :param allow_none: whether a JSON ``null`` value is allowed
        :param skip_empty: whether to skip empty lines
        :return: the decoded value
        :raises EOFError: when the stream is exhausted
        :raises InvalidLineError: when the line is invalid
        """
        if self._closed:
            raise RuntimeError("reader is closed")
        if type is not None and not isinstance(type, builtins.type):
            raise ValueError("invalid type specified")
        try:
            return next(
                self.iter(type=type, allow_none=allow_none, skip_empty=skip_empty)
            )
        except StopIteration:
            raise EOFError from None

    @overload
    def iter(
        self,
        *,
        type: None = None,
        allow_none: Literal[False] = False,
        skip_empty: bool = False,
        skip_invalid: bool = False,
    ) -> Iterator[Any]: ...

    @overload
    def iter(
        self,
        *,
        type: Type[T],
        allow_none: Literal[False] = False,
        skip_empty: bool = False,
        skip_invalid: bool = False,
    ) -> Iterator[T]: ...

    @overload
    def iter(
        self,
        *,
        type: Optional[Type[T]] = None,
        allow_none: Literal[True],
        skip_empty: bool = False,
        skip_invalid: bool = False,
    ) -> Iterator[Optional[T]]: ...

    def iter(
        self,
        *,
        type: Optional[Type[Any]] = None,
        allow_none: bool = False,
        skip_empty: bool = False,
        skip_invalid: bool = False,
    ) -> Iterator[Any]:
        """
        Iterate over all values in the stream.

        :param type: the type of value to expect
        :param allow_none: whether JSON ``null`` values are allowed
        :param skip_empty: whether to skip empty lines
        :param skip_invalid: whether to skip invalid lines instead of
            raising :class:`InvalidLineError`
        :return: an iterator of decoded values
        """
        if type is not None and not isinstance(type, builtins.type):
            raise ValueError("invalid type specified")
        while True:
            if self._closed:
                raise RuntimeError("reader is closed")
            try:
                line = next(self._line_iter)
            except StopIteration:
                return
            self._lineno += 1
            lineno = self._lineno
            if skip_empty and not line.strip():
                continue
            try:
                yield self._parse_line(
                    line,
                    lineno,
                    type=type,
                    allow_none=allow_none,
                )
            except InvalidLineError:
                if not skip_invalid:
                    raise

    def __iter__(self) -> Iterator[Any]:
        return self.iter()

    def _parse_line(
        self,
        line: Union[str, bytes],
        lineno: int,
        *,
        type: Optional[Type[Any]],
        allow_none: bool,
    ) -> Any:
        if isinstance(line, bytes):
            try:
                line = line.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise InvalidLineError("invalid utf-8", line, lineno) from exc

        # Strip a single RFC 7464 record separator or UTF-8 BOM. Multiple
        # such characters are not skipped and will cause a parse error.
        if line and line[0] in SKIPPABLE_SINGLE_INITIAL_CHARS:
            line = line[1:]

        try:
            value = self._loads(line)
        except ValueError as exc:
            raise InvalidLineError("invalid json", line, lineno) from exc

        if value is None:
            if allow_none:
                return None
            raise InvalidLineError("value is null", line, lineno)

        if type is not None and value.__class__ is not type:
            raise InvalidLineError("value does not match requested type", line, lineno)

        return value


@attr.s(auto_attribs=True, repr=False, init=False)
class Writer(ReaderWriterBase):
    """
    Writer for the JSON Lines format.

    Use :meth:`write` to write a single value, or :meth:`write_all` to
    write multiple values.

    :param fp: a file-like object opened for writing (text or binary)
    :param compact: whether to use a compact encoding without redundant
        whitespace (compact by default)
    :param sort_keys: whether to sort object keys
    :param dumps: a custom JSON encoding function returning ``str`` or
        ``bytes``; may not be combined with ``compact``/``sort_keys``
    :param flush: whether to flush the underlying file after each write
    """

    _dumps: DumpsCallable = attr.ib(kw_only=True)
    _dumps_result_conversion: DumpsResultConversion = attr.ib(kw_only=True)
    _fp_is_binary: bool = attr.ib(kw_only=True)
    _flush: bool = attr.ib(kw_only=True)

    def __init__(
        self,
        fp: Union[IO[str], IO[bytes]],
        *,
        compact: Optional[bool] = None,
        sort_keys: Optional[bool] = None,
        dumps: Optional[DumpsCallable] = None,
        flush: bool = False,
    ) -> None:
        super().__init__(fp=fp, should_close_fp=False)
        self._fp_is_binary = _is_binary_fp(fp)
        self._flush = flush

        if dumps is not None:
            if compact is not None or sort_keys is not None:
                raise ValueError(
                    "compact and sort_keys options cannot be combined "
                    "with a custom dumps callable"
                )
        else:
            dumps = _make_dumps(compact=compact, sort_keys=sort_keys)
        self._dumps = dumps

        # Probe the dumps callable to see whether its result must be
        # converted to match the (text or binary) file object.
        sample = dumps(None)
        if isinstance(sample, str):
            self._dumps_result_conversion = (
                DumpsResultConversion.EncodeToBytes
                if self._fp_is_binary
                else DumpsResultConversion.Nothing
            )
        elif isinstance(sample, bytes):
            self._dumps_result_conversion = (
                DumpsResultConversion.Nothing
                if self._fp_is_binary
                else DumpsResultConversion.DecodeToString
            )
        else:
            raise TypeError("dumps callable must return str or bytes")

    def write(self, obj: Any) -> int:
        """
        Encode and write a single object.

        :param obj: the object to encode
        :return: number of characters or bytes written, including the
            trailing newline
        """
        if self._closed:
            raise RuntimeError("writer is closed")

        line = self._dumps(obj)

        # This handles either str or bytes, but the type checker does not know
        # that this code always passes the right type of arguments.
        if self._dumps_result_conversion == DumpsResultConversion.EncodeToBytes:
            line = line.encode()  # type: ignore[union-attr]
        elif self._dumps_result_conversion == DumpsResultConversion.DecodeToString:
            line = line.decode()  # type: ignore[union-attr]

        fp = self._fp
        fp.write(line)  # type: ignore[arg-type]
        fp.write(b"\n" if self._fp_is_binary else "\n")  # type: ignore[call-overload]

        if self._flush:
            fp.flush()

        return len(line) + 1  # including newline

    def write_all(self, iterable: Iterable[Any]) -> int:
        """
        Encode and write multiple objects.

        :param iterable: an iterable of objects
        :return: number of characters or bytes written
        """
        if self._closed:
            raise RuntimeError("writer is closed")
        return sum(self.write(obj) for obj in iterable)


@overload
def open(
    file: Openable,
    mode: Literal["r"] = "r",
    *,
    loads: Optional[LoadsCallable] = None,
) -> Reader: ...


@overload
def open(
    file: Openable,
    mode: Literal["w", "a", "x"],
    *,
    dumps: Optional[DumpsCallable] = None,
    compact: Optional[bool] = None,
    sort_keys: Optional[bool] = None,
    flush: Optional[bool] = None,
) -> Writer: ...


def open(
    file: Openable,
    mode: str = "r",
    *,
    loads: Optional[LoadsCallable] = None,
    dumps: Optional[DumpsCallable] = None,
    compact: Optional[bool] = None,
    sort_keys: Optional[bool] = None,
    flush: Optional[bool] = None,
) -> Union[Reader, Writer]:
    """
    Open a JSON Lines file for reading or writing.

    When the mode is ``'r'``, return a :class:`Reader`.  When the mode is
    ``'w'``, ``'a'``, or ``'x'``, return a :class:`Writer`.  The returned
    reader/writer owns the underlying file and closes it when closed.

    Files are opened using the UTF-8 encoding; a leading UTF-8 BOM is
    ignored when reading.

    :param file: path-like object or file descriptor of the file to open
    :param mode: the mode to open the file with ('r', 'w', 'a', or 'x')
    :param loads: custom JSON decoding function (reading only)
    :param dumps: custom JSON encoding function (writing only)
    :param compact: whether to use compact encoding (writing only)
    :param sort_keys: whether to sort object keys (writing only)
    :param flush: whether to flush after each written line (writing only)
    :return: a reader or writer
    """
    if mode == "r":
        if dumps is not None:
            raise ValueError("dumps is not supported in read mode")
        if compact is not None or sort_keys is not None or flush is not None:
            raise ValueError("writer options are not supported in read mode")
        fp = builtins.open(file, "rt", encoding="utf-8")
        reader = Reader(fp, loads=loads)
        reader._should_close_fp = True
        return reader

    if mode in {"w", "a", "x"}:
        if loads is not None:
            raise ValueError("loads is not supported in write mode")
        fp = builtins.open(file, mode + "t", encoding="utf-8")
        writer = Writer(
            fp,
            dumps=dumps,
            compact=compact,
            sort_keys=sort_keys,
            flush=flush if flush is not None else False,
        )
        writer._should_close_fp = True
        return writer

    raise ValueError(f"invalid mode {mode!r}")
