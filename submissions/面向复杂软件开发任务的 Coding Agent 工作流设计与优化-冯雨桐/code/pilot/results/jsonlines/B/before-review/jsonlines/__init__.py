"""
jsonlines: library for reading and writing JSON Lines
(line-by-line JSON) formatted data.

Basic usage::

    import jsonlines

    with jsonlines.open("data.jsonl", "w") as writer:
        writer.write_all([{"a": 1}, {"b": 2}])

    with jsonlines.open("data.jsonl") as reader:
        for obj in reader:
            print(obj)
"""

from .jsonlines import (
    DumpsResultConversion,
    Error,
    InvalidLineError,
    Reader,
    ReaderWriterBase,
    SKIPPABLE_SINGLE_INITIAL_CHARS,
    Writer,
    open,
    repr_for_fp,
)

__version__ = "4.0.0"

__all__ = [
    "Reader",
    "Writer",
    "open",
    "Error",
    "InvalidLineError",
    "ReaderWriterBase",
    "DumpsResultConversion",
    "SKIPPABLE_SINGLE_INITIAL_CHARS",
    "repr_for_fp",
    "__version__",
]
