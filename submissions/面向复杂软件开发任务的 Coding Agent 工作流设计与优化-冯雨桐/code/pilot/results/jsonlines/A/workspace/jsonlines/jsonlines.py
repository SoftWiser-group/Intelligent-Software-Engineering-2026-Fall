"""
jsonlines implementation.

This module implements reading and writing of JSON Lines formatted
data: one JSON value per line of text. It supports streaming processing
of large files, all standard JSON data types, typed reads, flexible
error handling, multiple character encodings (via the file objects it
wraps) and multiple JSON libraries (orjson, ujson and the standard
library json module, in that order of preference).
"""

import codecs
import enum
import functools
import io
import json
import os
from typing import (
    Any,
    BinaryIO,
    Callable,
    Dict,
    Iterable,
    Iterator,
    List,
    Optional,
    TextIO,
    Tuple,
    Type,
    TypeVar,
    Union,
    cast,
    overload,
)

import attr

try:
    from typing import Literal
except ImportError:  # pragma: no cover
    from typing_extensions import Literal  # type: ignore[assignment]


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


#: Characters that may appear at the start of a line and that should be
#: skipped when parsing a line. This includes the RFC 7464 record
#: separator (RS) and the UTF-8 BOM (which some tools prepend to files).
SKIPPABLE_SINGLE_INITIAL_CHARS: Tuple[str, ...] = (
    "\x1e",  # RFC 7464 record separator
    codecs.BOM_UTF8.decode(),  # UTF-8 BOM
)


#: Type of an openable file: a path or a file descriptor.
Openable = Union[str, bytes, int, "os.PathLike[str]", "os.PathLike[bytes]"]

#: A callable that decodes a JSON string/bytes into a Python object.
LoadsCallable = Callable[[Union[str, bytes]], Any]

#: A callable that encodes a Python object into a JSON string or bytes.
DumpsCallable = Callable[[Any], Union[str, bytes]]

#: Any JSON value.
JSONType = Union[str, int, float, bool, None, Dict[str, Any], List[Any]]

#: A JSON number.
Number = Union[int, float]

T = TypeVar("T")


class DumpsResultConversion(enum.Enum):
    """
    How the result of a dumps callable should be converted before it is
    written to the underlying (text or binary) file object.
    """

    Nothing = enum.auto()
    EncodeToBytes = enum.auto()
    DecodeToString = enum.auto()


@attr.s(auto_exc=True, auto_attribs=True)
class Error(Exception):
    """
    Base error class for all JSON Lines errors.
    """

    message: str


@attr.s(auto_exc=True, auto_attribs=True, init=False)
class InvalidLineError(Error, ValueError):
    """
    Error raised when an invalid line is encountered.

    The line number is 1-based. The line itself is stored (stripped of
    trailing whitespace) in the ``line`` attribute, and the line number
    in the ``lineno`` attribute.
    """

    #: The invalid line
    line: Union[str, bytes]

    #: The line number
    lineno: int

    def __init__(self, message: str, line: Union[str, bytes], lineno: int) -> None:
        self.line = line.rstrip()
        self.lineno = lineno
        super().__init__(f"{message} (line {lineno})")


def repr_for_fp(fp: Union[TextIO, BinaryIO]) -> str:
    """
    Generate a readable string representation of a file object,
    preferring its name (if available) over the default repr.
    """
    name = getattr(fp, "name", None)
    if name is not None:
        return repr(name)
    return repr(fp)


def _default_loads() -> LoadsCallable:
    """
    Return the best available JSON loads callable: orjson if available,
    then ujson, then the standard library json module.
    """
    try:
        import orjson

        return cast(LoadsCallable, orjson.loads)
    except ImportError:
        pass
    try:
        import ujson

        return cast(LoadsCallable, ujson.loads)
    except ImportError:
        pass
    return json.loads


def _default_dumps(
    compact: Optional[bool],
    sort_keys: Optional[bool],
) -> DumpsCallable:
    """
    Build a dumps callable using the best available JSON library:
    orjson if available, then ujson, then the standard library json
    module. Note that orjson and ujson always produce compact output.
    """
    try:
        import orjson

        option = orjson.OPT_SORT_KEYS if sort_keys else 0

        def orjson_dumps(obj: Any) -> bytes:
            return cast(bytes, orjson.dumps(obj, option=option))

        return orjson_dumps
    except ImportError:
        pass
    try:
        import ujson

        return cast(
            DumpsCallable,
            functools.partial(
                ujson.dumps,
                ensure_ascii=False,
                sort_keys=bool(sort_keys),
            ),
        )
    except ImportError:
        pass
    separators = (",", ":") if compact else None
    return cast(
        DumpsCallable,
        functools.partial(
            json.dumps,
            ensure_ascii=False,
            sort_keys=bool(sort_keys),
            separators=separators,
        ),
    )


@attr.s(auto_attribs=True, repr=False)
class ReaderWriterBase:
    """
    Shared behavior of readers and writers: closing, representation and
    context manager support.
    """

    _fp: Optional[Union[TextIO, BinaryIO]] = attr.ib(default=None, eq=False)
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

    def __repr__(self) -> str:
        wrapped = self._repr_for_wrapped()
        suffix = " (closed)" if self._closed else ""
        return f"<{type(self).__module__}.{type(self).__name__} {wrapped}{suffix}>"

    def _repr_for_wrapped(self) -> str:
        raise NotImplementedError  # pragma: no cover

    def __enter__(self: T) -> T:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()


@attr.s(auto_attribs=True, repr=False, init=False)
class Reader(ReaderWriterBase):
    """
    Reader for the JSON Lines format.

    :param fp_or_iterable: a file-like object opened for reading, or an
        iterable of lines (str or bytes)
    :param loads: a custom JSON decoder; by default the fastest
        available JSON library is used (orjson, ujson, json)
    """

    _line_iter: Iterator[Union[str, bytes]] = attr.ib(factory=lambda: iter(()))
    _loads: LoadsCallable = attr.ib(factory=_default_loads)
    _lineno: int = 0

    def __init__(
        self,
        fp_or_iterable: Union[TextIO, BinaryIO, Iterable[Union[str, bytes]]],
        *,
        loads: Optional[LoadsCallable] = None,
    ) -> None:
        fp: Optional[Union[TextIO, BinaryIO]]
        if callable(getattr(fp_or_iterable, "read", None)):
            fp = cast(Union[TextIO, BinaryIO], fp_or_iterable)
            line_iter = iter(fp)
        else:
            fp = None
            line_iter = iter(cast(Iterable[Union[str, bytes]], fp_or_iterable))
        self._fp = fp
        self._should_close_fp = False
        self._closed = False
        self._line_iter = line_iter
        self._loads = loads if loads is not None else _default_loads()
        self._lineno = 0

    @overload
    def read(
        self,
        *,
        type: None = None,
        allow_none: Literal[False] = False,
        skip_empty: bool = False,
    ) -> JSONType: ...

    @overload
    def read(
        self,
        *,
        type: None = None,
        allow_none: Literal[True],
        skip_empty: bool = False,
    ) -> Optional[JSONType]: ...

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
        type: Type[T],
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
        Read and decode a single value from the underlying stream.

        :param type: the type of the value to read; the value is
            validated against this type (one of bool, dict, float, int,
            list, str)
        :param allow_none: whether a null value is allowed
        :param skip_empty: whether to skip empty lines
        :return: the decoded value
        :raises EOFError: if the stream is exhausted
        :raises InvalidLineError: if the line is invalid
        :raises ValueError: if an invalid type is specified
        :raises RuntimeError: if the reader is closed
        """
        if self._closed:
            raise RuntimeError("reader is closed")

        if type is not None and type not in (bool, dict, float, int, list, str):
            raise ValueError("invalid type specified")

        while True:
            try:
                line = next(self._line_iter)
            except StopIteration:
                raise EOFError("end of file") from None
            self._lineno += 1
            lineno = self._lineno

            if isinstance(line, bytes):
                try:
                    line = line.decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise InvalidLineError("invalid utf-8", line, lineno) from exc

            # Skip a single skippable initial character, if present.
            # This supports RFC 7464 text sequences and stray BOMs.
            if line and line[0] in SKIPPABLE_SINGLE_INITIAL_CHARS:
                line = line[1:]

            if skip_empty and not line.strip():
                continue
            break

        try:
            value = self._loads(line)
        except ValueError as exc:
            raise InvalidLineError("invalid json", line, lineno) from exc

        if value is None:
            if not allow_none:
                raise InvalidLineError("line contains null value", line, lineno)
        elif type is not None:
            if type is int:
                matches = isinstance(value, int) and not isinstance(value, bool)
            elif type is float:
                matches = isinstance(value, (int, float)) and not isinstance(
                    value, bool
                )
            else:
                matches = isinstance(value, type)
            if not matches:
                raise InvalidLineError(
                    "value does not match requested type", line, lineno
                )

        return value

    @overload
    def iter(
        self,
        *,
        type: None = None,
        allow_none: Literal[False] = False,
        skip_empty: bool = False,
        skip_invalid: bool = False,
    ) -> Iterator[JSONType]: ...

    @overload
    def iter(
        self,
        *,
        type: None = None,
        allow_none: Literal[True],
        skip_empty: bool = False,
        skip_invalid: bool = False,
    ) -> Iterator[Optional[JSONType]]: ...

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
        type: Type[T],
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
        Iterate over the values in the stream, yielding one value per
        line. This is a streaming interface suitable for large files.

        :param type: the type of the values to read
        :param allow_none: whether null values are allowed
        :param skip_empty: whether to skip empty lines
        :param skip_invalid: whether to skip invalid lines instead of
            raising an exception
        :return: an iterator of decoded values
        """
        while True:
            try:
                yield self.read(
                    type=type,
                    allow_none=allow_none,
                    skip_empty=skip_empty,
                )
            except EOFError:
                return
            except InvalidLineError:
                if not skip_invalid:
                    raise

    def __iter__(self) -> Iterator[JSONType]:
        return self.iter()

    def _repr_for_wrapped(self) -> str:
        if self._fp is not None:
            return repr_for_fp(self._fp)
        return repr(self._line_iter)


@attr.s(auto_attribs=True, repr=False, init=False)
class Writer(ReaderWriterBase):
    """
    Writer for the JSON Lines format.

    :param fp: a file-like object opened for writing (text or binary)
    :param compact: whether to use compact encoding without redundant
        whitespace (only supported by the stdlib json fallback)
    :param sort_keys: whether to sort object keys
    :param flush: whether to flush the underlying file after each write
    :param dumps: a custom JSON encoder; by default the fastest
        available JSON library is used (orjson, ujson, json)
    """

    _fp_is_binary: bool = False
    _dumps: DumpsCallable = attr.ib(factory=lambda: _default_dumps(None, None))
    _dumps_result_conversion: DumpsResultConversion = DumpsResultConversion.Nothing
    _flush: bool = False

    def __init__(
        self,
        fp: Union[TextIO, BinaryIO],
        *,
        compact: Optional[bool] = None,
        sort_keys: Optional[bool] = None,
        flush: Optional[bool] = None,
        dumps: Optional[DumpsCallable] = None,
    ) -> None:
        self._fp = fp
        self._should_close_fp = False
        self._closed = False
        self._flush = bool(flush)

        if isinstance(fp, io.TextIOBase):
            self._fp_is_binary = False
        elif isinstance(fp, (io.RawIOBase, io.BufferedIOBase)):
            self._fp_is_binary = True
        else:
            # Probe the file object with an empty write.
            try:
                fp.write("")  # type: ignore[arg-type]
            except TypeError:
                self._fp_is_binary = True
            else:
                self._fp_is_binary = False

        self._dumps = (
            dumps if dumps is not None else _default_dumps(compact, sort_keys)
        )

        # Figure out how to convert the dumps() result to the type of
        # data expected by the file object.
        self._dumps_result_conversion = DumpsResultConversion.Nothing
        sample = self._dumps("")
        if self._fp_is_binary and isinstance(sample, str):
            self._dumps_result_conversion = DumpsResultConversion.EncodeToBytes
        elif not self._fp_is_binary and isinstance(sample, bytes):
            self._dumps_result_conversion = DumpsResultConversion.DecodeToString

    def write(self, obj: Any) -> int:
        """
        Encode and write a single object.

        :param obj: the object to encode
        :return: number of characters or bytes written, including the
            newline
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
        fp.write(line)  # type: ignore[arg-type,union-attr]
        fp.write(b"\n" if self._fp_is_binary else "\n")  # type: ignore[call-overload,union-attr]

        if self._flush:
            fp.flush()  # type: ignore[union-attr]

        return len(line) + 1  # including newline

    def write_all(self, iterable: Iterable[Any]) -> int:
        """
        Encode and write multiple objects.

        :param iterable: an iterable of objects
        :return: number of characters or bytes written
        """
        return sum(self.write(obj) for obj in iterable)

    def _repr_for_wrapped(self) -> str:
        return repr_for_fp(cast(Union[TextIO, BinaryIO], self._fp))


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
) -> Reader: ...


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
    Open a JSON Lines file for reading or writing and return a
    :class:`Reader` or :class:`Writer` instance.

    Files are opened in binary mode using UTF-8 encoding; a leading
    UTF-8 BOM is detected and skipped when reading.

    :param file: a path or file descriptor
    :param mode: the opening mode: 'r' (reading), 'w' (writing),
        'a' (appending) or 'x' (exclusive creation)
    :param loads: a custom JSON decoder (reading only)
    :param dumps: a custom JSON encoder (writing only)
    :param compact: whether to use compact encoding (writing only)
    :param sort_keys: whether to sort object keys (writing only)
    :param flush: whether to flush after each write (writing only)
    """
    if mode == "r":
        if any(arg is not None for arg in (dumps, compact, sort_keys, flush)):
            raise ValueError(
                "dumps, compact, sort_keys and flush are not supported "
                "when opening a file for reading"
            )
        fp = io.open(file, "rb")
        # Detect and skip a leading UTF-8 BOM.
        if fp.seekable():
            if fp.read(len(codecs.BOM_UTF8)) != codecs.BOM_UTF8:
                fp.seek(0)
        reader = Reader(fp, loads=loads)
        reader._should_close_fp = True
        return reader

    elif mode in ("w", "a", "x"):
        if loads is not None:
            raise ValueError("loads is not supported when opening a file for writing")
        fp = io.open(file, mode + "b")
        writer = Writer(
            fp,
            compact=compact,
            sort_keys=sort_keys,
            flush=flush,
            dumps=dumps,
        )
        writer._should_close_fp = True
        return writer

    else:
        raise ValueError(f"invalid mode: {mode!r}")

