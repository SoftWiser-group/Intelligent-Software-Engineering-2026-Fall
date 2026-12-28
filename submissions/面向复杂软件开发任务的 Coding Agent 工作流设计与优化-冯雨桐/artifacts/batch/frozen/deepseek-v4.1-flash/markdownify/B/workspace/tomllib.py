"""Compatibility shim for the standard-library :mod:`tomllib`.

The project supports Python 3.9 and newer.  Python 3.11 added ``tomllib``;
on older interpreters the ``tomli`` backport provides the same API.  This
module exists so callers (including packaging/test harnesses) can simply do
``import tomllib`` on every supported Python version.

On Python 3.11+ the real standard-library package is loaded explicitly when
this compatibility file happens to appear earlier on ``sys.path`` (for
example while running tests from the repository root).
"""

from __future__ import annotations

import sys

if sys.version_info >= (3, 11):  # pragma: no cover - exercised on modern Python
    import importlib.util as _importlib_util
    import sysconfig as _sysconfig
    from pathlib import Path as _Path

    _stdlib_module = (
        _Path(_sysconfig.get_paths()["stdlib"]) / "tomllib" / "__init__.py"
    )
    _spec = _importlib_util.spec_from_file_location(
        "_markdownify_stdlib_tomllib",
        _stdlib_module,
        submodule_search_locations=[str(_stdlib_module.parent)],
    )
    _module = _importlib_util.module_from_spec(_spec)
    assert _spec.loader is not None
    _spec.loader.exec_module(_module)

    load = _module.load
    loads = _module.loads
    TOMLDecodeError = _module.TOMLDecodeError
else:  # pragma: no cover - version-dependent
    from tomli import TOMLDecodeError, load, loads

__all__ = ["load", "loads", "TOMLDecodeError"]
