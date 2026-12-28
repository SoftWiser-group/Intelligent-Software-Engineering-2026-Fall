"""
jsonlines: a Python library for processing data in the JSON Lines
(line-by-line JSON) format.

Usage::

    import jsonlines

    with jsonlines.open("data.jsonl") as reader:
        for obj in reader:
            ...

    with jsonlines.open("out.jsonl", mode="w") as writer:
        writer.write({"a": 1})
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
