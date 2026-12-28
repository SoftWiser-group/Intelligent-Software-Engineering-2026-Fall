"""
JSON Lines reader/writer library.

This module implements efficient line-by-line reading and writing of
JSON Lines (.jsonl / ndjson) data, with support for multiple JSON
backends (orjson, ujson, stdlib json), typed reads, flexible error
handling and RFC 7464 text sequences.
"""

import builtins
import codecs
import enum
import io
import json
from typing import (
    Any,
    Callable,
    Iterable,
    Iterator,
    Literal,
    Optional,
    Tuple,
    Type,
    TypeVar,
    Union,
    overload,
)

import attr

__all__ = [
    "Reader",
    "Writer",
    "open",
    "Error",
    "InvalidLineError",
    "SKIPPABLE_SINGLE_INITIAL_CHARS",
    "DumpsResultConversion",
    "ReaderWriterBase",
    "repr_for_fp",
]


#
# Type annotations
#

T = TypeVar("T")

Openable = Union[str, bytes, int]  # anything open() accepts (path or fd)
LoadsCallable = Callable[[Union[str, bytes]], Any]
DumpsCallable = Callable[[Any], Union[str, bytes]]

FPType = Union[io.TextIOBase, io.BufferedIOBase, io.RawIOBase]


#
# Errors
#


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

    The invalid line or its representation is available as the
    ``line`` attribute, and the line number as ``lineno``.
    """

    #: The invalid line
    line: Union[str, bytes]

    #: The line number
    lineno: int

    def __init__(self, message: str, line: Union[str, bytes], lineno: int) -> None:
        self.line = line.rstrip()
        self.lineno = lineno
        super().__init__(f"{message} (line {lineno})")


#
# JSON backend selection: prefer orjson, then ujson, then stdlib json.
#

try:
    import orjson  # type: ignore[import]
except ImportError:  # pragma: no cover
    orjson = None  # type: ignore[assignment]

try:
    import ujson  # type: ignore[import]
except ImportError:  # pragma: no cover
    ujson = None  # type: ignore[assignment]


if orjson is not None:
    _default_loads: LoadsCallable = orjson.loads
    _default_dumps: DumpsCallable = orjson.dumps
elif ujson is not None:
    _default_loads = ujson.loads
    _default_dumps = ujson.dumps
else:  # pragma: no cover
    _default_loads = json.loads
    _default_dumps = json.dumps


#
# Helpers
#

#: Characters that may appear as a single initial character of a line
#: and should be ignored: the RFC 7464 record separator and the UTF-8
#: BOM (which some tools prepend to the first line of a file).
SKIPPABLE_SINGLE_INITIAL_CHARS = (
    "\x1e",  # RFC 7464 record separator
    codecs.BOM_UTF8.decode(),  # UTF-8 BOM
)


class DumpsResultConversion(enum.Enum):
    """
    How to convert the result of a dumps callable to the type expected
    by the wrapped file object.
    """

    Nothing = enum.auto()
    EncodeToBytes = enum.auto()
    DecodeToString = enum.auto()


def repr_for_fp(fp: Any) -> str:
    """
    Return a sensible string representation of a file-like object.
    """
    if fp is None:
        return "None"
    if isinstance(fp, io.StringIO):
        return "<io.StringIO>"
    if isinstance(fp, io.BytesIO):
        return "<io.BytesIO>"
    name = getattr(fp, "name", None)
    if name is not None:
        return f"file {name!r}"
    return repr(fp)


def _is_binary_fp(fp: Any) -> bool:
    return isinstance(fp, (io.RawIOBase, io.BufferedIOBase))


@attr.s(auto_attribs=True, repr=False)
class ReaderWriterBase:
    """
    Shared behavior for readers and writers.
    """

    _fp: Optional[FPType] = attr.ib(default=None)
    _should_close_fp: bool = attr.ib(default=False)
    _closed: bool = attr.ib(default=False)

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
        return (
            f"<jsonlines.{type(self).__name__} at {id(self):#x}"
            f" {self._repr_for_wrapped()}>"
        )

    def __enter__(self: T) -> T:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()


# Sentinel used internally to signal that a line should be skipped.
_SKIPPED = object()


@attr.s(auto_attribs=True, repr=False, init=False)
class Reader(ReaderWriterBase):
    """
    Reader for the JSON Lines format.

    Use :meth:`read` to read a single line, or :meth:`iter` to get an
    iterator over the decoded lines. Can wrap either a file-like object
    opened for reading, or an iterable of lines (str or bytes).
    """

    _loads: LoadsCallable = attr.ib(default=_default_loads)
    _line_iter: Iterator[Tuple[int, Union[str, bytes]]] = attr.ib(
        init=False, factory=lambda: iter(())
    )

    def __init__(
        self,
        fp_or_iterable: Union[FPType, Iterable[Union[str, bytes]]],
        *,
        loads: Optional[LoadsCallable] = None,
    ) -> None:
        super().__init__()
        self._loads = loads if loads is not None else _default_loads
        if isinstance(fp_or_iterable, (io.RawIOBase, io.BufferedIOBase, io.TextIOBase)):
            self._fp = fp_or_iterable
            self._line_iter = enumerate(fp_or_iterable, 1)
        else:
            self._fp = None
            self._line_iter = enumerate(iter(fp_or_iterable), 1)

    def _parse_line(
        self,
        line: Union[str, bytes],
        lineno: int,
        *,
        type: Optional[Type[Any]] = None,
        allow_none: bool = False,
        skip_empty: bool = False,
    ) -> Any:
        if not line.strip():
            if skip_empty:
                return _SKIPPED
            raise InvalidLineError("empty line", line, lineno)

        # Ignore a single leading record separator or UTF-8 BOM. More
        # than one such character is considered invalid JSON.
        if isinstance(line, str):
            if line[0] in SKIPPABLE_SINGLE_INITIAL_CHARS:
                line = line[1:]
        else:
            for skippable in SKIPPABLE_SINGLE_INITIAL_CHARS:
                encoded = skippable.encode()
                if line.startswith(encoded):
                    line = line[len(encoded) :]
                    break

        try:
            value = self._loads(line)
        except ValueError as exc:
            raise InvalidLineError("invalid json", line, lineno) from exc

        if value is None and not allow_none:
            raise InvalidLineError("null value not allowed", line, lineno)

        if type is not None:
            # Note: isinstance(True, int) is True, but a boolean should
            # not match a requested int/float type.
            if not isinstance(value, type) or (
                isinstance(value, bool) and type is not bool
            ):
                if type is float and isinstance(value, int) and not isinstance(value, bool):
                    value = float(value)
                else:
                    raise InvalidLineError(
                        "value does not match requested type", line, lineno
                    )

        return value

    @overload
    def read(
        self,
        *,
        type: Type[T],
        allow_none: Literal[False] = False,
        skip_empty: bool = False,
    ) -> T:
        ...  # pragma: no cover

    @overload
    def read(
        self,
        *,
        type: Type[T],
        allow_none: Literal[True],
        skip_empty: bool = False,
    ) -> Optional[T]:
        ...  # pragma: no cover

    @overload
    def read(
        self,
        *,
        type: None = None,
        allow_none: bool = False,
        skip_empty: bool = False,
    ) -> Any:
        ...  # pragma: no cover

    def read(
        self,
        *,
        type: Optional[Type[Any]] = None,
        allow_none: bool = False,
        skip_empty: bool = False,
    ) -> Any:
        """
        Read and decode a single line.

        :param type: the type to check decoded values against
        :param allow_none: whether a ``null`` value is allowed
        :param skip_empty: whether to skip empty lines
        :return: the decoded value
        :raises EOFError: when there are no more lines
        :raises InvalidLineError: when the line is invalid
        """
        if self._closed:
            raise RuntimeError("reader is closed")
        if type is not None and not isinstance(type, builtins.type):
            raise ValueError("invalid type specified")

        while True:
            try:
                lineno, line = next(self._line_iter)
            except StopIteration:
                raise EOFError from None
            value = self._parse_line(
                line,
                lineno,
                type=type,
                allow_none=allow_none,
                skip_empty=skip_empty,
            )
            if value is not _SKIPPED:
                return value

    @overload
    def iter(
        self,
        *,
        type: Type[T],
        allow_none: Literal[False] = False,
        skip_empty: bool = False,
        skip_invalid: bool = False,
    ) -> Iterator[T]:
        ...  # pragma: no cover

    @overload
    def iter(
        self,
        *,
        type: Type[T],
        allow_none: Literal[True],
        skip_empty: bool = False,
        skip_invalid: bool = False,
    ) -> Iterator[Optional[T]]:
        ...  # pragma: no cover

    @overload
    def iter(
        self,
        *,
        type: None = None,
        allow_none: bool = False,
        skip_empty: bool = False,
        skip_invalid: bool = False,
    ) -> Iterator[Any]:
        ...  # pragma: no cover

    def iter(
        self,
        *,
        type: Optional[Type[Any]] = None,
        allow_none: bool = False,
        skip_empty: bool = False,
        skip_invalid: bool = False,
    ) -> Iterator[Any]:
        """
        Iterate over decoded lines.

        :param type: the type to check decoded values against
        :param allow_none: whether ``null`` values are allowed
        :param skip_empty: whether to skip empty lines
        :param skip_invalid: whether to skip invalid lines
        :return: an iterator over decoded values
        """
        if type is not None and not isinstance(type, builtins.type):
            raise ValueError("invalid type specified")
        return self._iter(
            type=type,
            allow_none=allow_none,
            skip_empty=skip_empty,
            skip_invalid=skip_invalid,
        )

    def _iter(
        self,
        *,
        type: Optional[Type[Any]],
        allow_none: bool,
        skip_empty: bool,
        skip_invalid: bool,
    ) -> Iterator[Any]:
        while True:
            try:
                value = self.read(
                    type=type,
                    allow_none=allow_none,
                    skip_empty=skip_empty,
                )
            except EOFError:
                break
            except InvalidLineError:
                if not skip_invalid:
                    raise
                continue
            yield value

    def __iter__(self) -> Iterator[Any]:
        return self.iter()


def _make_dumps(
    *,
    compact: Optional[bool],
    sort_keys: Optional[bool],
) -> Tuple[DumpsCallable, bool]:
    """
    Build a default dumps callable for the best available JSON backend.

    Returns the callable and whether it produces bytes.
    """
    if compact is False:
        # Non-compact output requires stdlib json formatting.
        def json_dumps(obj: Any) -> str:
            return json.dumps(obj, sort_keys=bool(sort_keys))

        return json_dumps, False

    if orjson is not None:
        option = orjson.OPT_SORT_KEYS if sort_keys else 0

        def orjson_dumps(obj: Any) -> bytes:
            return orjson.dumps(obj, option=option)

        return orjson_dumps, True

    if ujson is not None:

        def ujson_dumps(obj: Any) -> str:
            return ujson.dumps(obj, ensure_ascii=False, sort_keys=bool(sort_keys))

        return ujson_dumps, False

    def stdlib_dumps(obj: Any) -> str:  # pragma: no cover
        return json.dumps(
            obj, separators=(",", ":"), sort_keys=bool(sort_keys)
        )

    return stdlib_dumps, False  # pragma: no cover


@attr.s(auto_attribs=True, repr=False, init=False)
class Writer(ReaderWriterBase):
    """
    Writer for the JSON Lines format.

    Use :meth:`write` or :meth:`write_all` to encode and write objects
    to a file-like object opened for writing (text or binary).
    """

    _dumps: DumpsCallable = attr.ib(default=_default_dumps)
    _compact: Optional[bool] = attr.ib(default=None)
    _sort_keys: Optional[bool] = attr.ib(default=None)
    _flush: bool = attr.ib(default=False)
    _fp_is_binary: bool = attr.ib(init=False, default=False)
    _dumps_result_conversion: DumpsResultConversion = attr.ib(
        init=False, default=DumpsResultConversion.Nothing
    )
    _dumps_returns_bytes: Optional[bool] = attr.ib(init=False, default=None)

    def __init__(
        self,
        fp: FPType,
        *,
        compact: Optional[bool] = None,
        sort_keys: Optional[bool] = None,
        dumps: Optional[DumpsCallable] = None,
        flush: bool = False,
    ) -> None:
        super().__init__(fp=fp)
        self._compact = compact
        self._sort_keys = sort_keys
        self._flush = flush
        self._fp_is_binary = _is_binary_fp(fp)

        if dumps is None:
            self._dumps, returns_bytes = _make_dumps(
                compact=compact, sort_keys=sort_keys
            )
            self._dumps_returns_bytes = returns_bytes
            self._dumps_result_conversion = DumpsResultConversion.Nothing
            if returns_bytes and not self._fp_is_binary:
                self._dumps_result_conversion = DumpsResultConversion.DecodeToString
            elif not returns_bytes and self._fp_is_binary:
                self._dumps_result_conversion = DumpsResultConversion.EncodeToBytes
        else:
            if compact is not None or sort_keys is not None:
                raise ValueError(
                    "compact and sort_keys are not supported with a custom dumps"
                )
            self._dumps = dumps
            # Conversion for a custom dumps callable is determined at
            # write time, based on the type it actually returns.
            self._dumps_returns_bytes = None
            self._dumps_result_conversion = DumpsResultConversion.Nothing

    def write(self, obj: Any) -> int:
        """
        Encode and write a single object.

        :param obj: the object to encode
        :return: number of characters or bytes written, incl. newline
        """
        if self._closed:
            raise RuntimeError("writer is closed")

        line = self._dumps(obj)

        if self._dumps_returns_bytes is None:
            # Custom dumps callable: adapt to whatever it returns.
            if isinstance(line, bytes) and not self._fp_is_binary:
                line = line.decode()
            elif isinstance(line, str) and self._fp_is_binary:
                line = line.encode()
        else:
            # This handles either str or bytes, but the type checker does
            # not know that this code always passes the right type of
            # arguments.
            if self._dumps_result_conversion == DumpsResultConversion.EncodeToBytes:
                line = line.encode()  # type: ignore[union-attr]
            elif self._dumps_result_conversion == DumpsResultConversion.DecodeToString:
                line = line.decode()  # type: ignore[union-attr]

        fp = self._fp
        assert fp is not None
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
        return sum(self.write(obj) for obj in iterable)

    def _repr_for_wrapped(self) -> str:
        return repr_for_fp(self._fp)


@overload
def open(
    file: Openable,
    mode: Literal["r"] = "r",
    *,
    loads: Optional[LoadsCallable] = None,
    dumps: None = None,
    compact: None = None,
    sort_keys: None = None,
    flush: None = None,
) -> Reader:
    ...  # pragma: no cover


@overload
def open(
    file: Openable,
    mode: Literal["w", "a", "x"],
    *,
    loads: None = None,
    dumps: Optional[DumpsCallable] = None,
    compact: Optional[bool] = None,
    sort_keys: Optional[bool] = None,
    flush: Optional[bool] = None,
) -> Writer:
    ...  # pragma: no cover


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

    The file is opened in binary mode using UTF-8 (JSON) encoding; a
    leading UTF-8 BOM or RFC 7464 record separator is handled by the
    reader. The returned reader/writer owns the file and closes it when
    its :meth:`~ReaderWriterBase.close` method is called.

    :param file: path-like or file descriptor to open
    :param mode: one of 'r', 'w', 'a', 'x'
    :param loads: custom JSON decoder (reading only)
    :param dumps: custom JSON encoder (writing only)
    :param compact: whether to use compact encoding (writing only)
    :param sort_keys: whether to sort object keys (writing only)
    :param flush: whether to flush after each written line (writing only)
    :return: a :class:`Reader` or :class:`Writer`
    """
    if mode not in {"r", "w", "a", "x"}:
        raise ValueError("invalid mode")

    if mode == "r":
        if (
            dumps is not None
            or compact is not None
            or sort_keys is not None
            or flush is not None
        ):
            raise ValueError(
                "dumps, compact, sort_keys and flush are not supported in read mode"
            )
        reader = Reader(
            builtins.open(file, mode + "b"),
            loads=loads,
        )
        reader._should_close_fp = True
        return reader

    if loads is not None:
        raise ValueError("loads is not supported in write mode")
    writer = Writer(
        builtins.open(file, mode + "b"),
        dumps=dumps,
        compact=compact,
        sort_keys=sort_keys,
        flush=flush if flush is not None else False,
    )
    writer._should_close_fp = True
    return writer
