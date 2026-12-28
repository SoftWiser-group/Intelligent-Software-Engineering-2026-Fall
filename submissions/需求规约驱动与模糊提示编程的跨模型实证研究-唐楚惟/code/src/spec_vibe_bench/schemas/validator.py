"""JSON Schema validation for Executable Specification contracts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parent / "spec_contract.schema.json"


def load_spec_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def validate_spec_contract(spec: dict[str, Any]) -> tuple[bool, list[str]]:
    """Validate a SPEC.json dictionary against spec_contract.schema.json."""
    validator = Draft202012Validator(load_spec_schema())
    errors = sorted(validator.iter_errors(spec), key=lambda e: list(e.path))
    if not errors:
        return True, []
    msgs = [
        f"{'.'.join(str(p) for p in err.path) or '<root>'}: {err.message}"
        for err in errors
    ]
    return False, msgs
