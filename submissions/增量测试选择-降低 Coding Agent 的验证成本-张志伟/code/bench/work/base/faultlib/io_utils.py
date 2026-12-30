"""Filesystem helpers."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


def ensure_dir(path):
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def atomic_write(path, text):
    target = Path(path)
    ensure_dir(target.parent)
    fd, tmp = tempfile.mkstemp(dir=str(target.parent), prefix=target.name, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
    os.replace(tmp, target)
    return target


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)
