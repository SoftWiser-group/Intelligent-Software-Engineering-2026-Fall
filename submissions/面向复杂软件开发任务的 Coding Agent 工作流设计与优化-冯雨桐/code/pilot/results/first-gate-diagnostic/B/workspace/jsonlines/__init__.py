"""
jsonlines: Library for reading and writing JSON Lines
(https://jsonlines.org/) data.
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
    "DumpsResultConversion",
    "Error",
    "InvalidLineError",
    "Reader",
    "ReaderWriterBase",
    "SKIPPABLE_SINGLE_INITIAL_CHARS",
    "Writer",
    "open",
    "repr_for_fp",
    "__version__",
]
