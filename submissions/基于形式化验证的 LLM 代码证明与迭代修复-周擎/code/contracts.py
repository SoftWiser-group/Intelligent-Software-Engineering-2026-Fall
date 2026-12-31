"""Parse function contracts."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

CONTRACT_SECTIONS = ("Definitions", "Requires", "Ensures")
ENTRY_PATTERN = re.compile(r"Entry function: ([A-Za-z_]\w*)\Z")


class ContractFormatError(ValueError):
    pass


@dataclass(frozen=True)
class PlainContract:
    entry_function: str
    definitions: tuple[str, ...]
    requires: tuple[str, ...]
    ensures: tuple[str, ...]

    @property
    def fixed_contract(self) -> dict[str, object]:

        return {
            "global": list(self.definitions),
            self.entry_function: {
                "requires": list(self.requires),
                "ensures": list(self.ensures),
            },
        }


def _format_error(
    source: str | Path, line_number: int | None, message: str
) -> ContractFormatError:
    location = str(source)
    if line_number is not None:
        location += f":{line_number}"
    return ContractFormatError(f"{location}: {message}")


def parse_plain_contract(
    text: str,
    *,
    source: str | Path = "<contract>",
) -> PlainContract:

    if not text.strip():
        raise _format_error(source, None, "empty contract")

    entry_function: str | None = None
    section_values: dict[str, list[str]] = {
        section: [] for section in CONTRACT_SECTIONS
    }
    seen_sections: set[str] = set()
    current_section: str | None = None

    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        if "\t" in line:
            raise _format_error(
                source, line_number, "tabs are not allowed; clauses use two spaces"
            )

        if line[0].isspace():
            leading_spaces = len(line) - len(line.lstrip(" "))
            if leading_spaces != 2:
                raise _format_error(
                    source,
                    line_number,
                    "contract clauses must be indented by exactly two spaces",
                )
            if current_section is None:
                raise _format_error(
                    source, line_number, "indented clause appears outside a section"
                )
            clause = line[2:].strip()
            if not clause:
                raise _format_error(source, line_number, "empty contract clause")
            section_values[current_section].append(clause)
            continue

        entry_match = ENTRY_PATTERN.fullmatch(line)
        if entry_match:
            if entry_function is not None:
                raise _format_error(source, line_number, "duplicate Entry function")
            if seen_sections:
                raise _format_error(
                    source, line_number, "Entry function must precede all sections"
                )
            entry_function = entry_match.group(1)
            current_section = None
            continue

        if line.endswith(":") and line[:-1] in CONTRACT_SECTIONS:
            section = line[:-1]
            if section in seen_sections:
                raise _format_error(source, line_number, f"duplicate {section} section")
            if entry_function is None:
                raise _format_error(
                    source, line_number, f"{section} appears before Entry function"
                )
            expected = (
                "Definitions"
                if not seen_sections and section == "Definitions"
                else "Requires"
                if not seen_sections
                else "Requires"
                if seen_sections == {"Definitions"}
                else "Ensures"
                if seen_sections in ({"Requires"}, {"Definitions", "Requires"})
                else None
            )
            if section != expected:
                raise _format_error(
                    source,
                    line_number,
                    f"unexpected {section} section; expected {expected or 'end of contract'}",
                )
            seen_sections.add(section)
            current_section = section
            continue

        if line.startswith("Entry function:"):
            raise _format_error(
                source,
                line_number,
                "Entry function must be a valid C identifier",
            )
        raise _format_error(
            source, line_number, f"unrecognized contract line: {line!r}"
        )

    if entry_function is None:
        raise _format_error(source, None, "missing Entry function")
    if "Requires" not in seen_sections:
        raise _format_error(source, None, "missing Requires section")
    if "Ensures" not in seen_sections:
        raise _format_error(source, None, "missing Ensures section")
    if "Definitions" in seen_sections and not section_values["Definitions"]:
        raise _format_error(source, None, "Definitions section has no clauses")
    if not section_values["Ensures"]:
        raise _format_error(source, None, "Ensures section has no clauses")

    return PlainContract(
        entry_function=entry_function,
        definitions=tuple(section_values["Definitions"]),
        requires=tuple(section_values["Requires"]),
        ensures=tuple(section_values["Ensures"]),
    )
