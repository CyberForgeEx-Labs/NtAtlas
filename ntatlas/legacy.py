"""Parsers for the legacy curated ``API.txt`` source lists."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .taxonomy import COMPONENTS, ComponentDef

# Lines are ``Name  // description`` or just ``Name``.  Names are plain ASCII
# identifiers; the comment separator is always ``//``.
_LINE_RE = re.compile(r"^(?P<name>[^\s/]+)\s*(?://\s*(?P<desc>.*))?$")


class LegacyParseError(ValueError):
    """Raised when a legacy API list file cannot be parsed."""


@dataclass(frozen=True)
class LegacyRecord:
    name: str
    description: str | None
    component_id: str
    line: int
    raw: str


def parse_api_file(path: Path, component: ComponentDef) -> list[LegacyRecord]:
    """Parse one legacy API list file into records.

    Blank lines are ignored.  Line numbers remain 1-based in the original file.
    Entries without a trailing comment have ``description=None`` - nothing is
    invented for them.
    """
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:  # pragma: no cover - surfaced to the caller
        raise LegacyParseError(f"cannot read {path}: {exc}") from exc

    records: list[LegacyRecord] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        match = _LINE_RE.match(line)
        if not match:
            raise LegacyParseError(
                f"{path}:{line_no}: malformed legacy entry: {raw_line!r}"
            )
        name = match.group("name")
        desc = match.group("desc")
        description = desc.strip() if desc is not None else None
        if description == "":
            description = None
        records.append(
            LegacyRecord(
                name=name,
                description=description,
                component_id=component.id,
                line=line_no,
                raw=raw_line,
            )
        )
    return records


def parse_all(legacy_root: Path) -> list[LegacyRecord]:
    """Parse every configured legacy component under ``legacy_root``."""
    all_records: list[LegacyRecord] = []
    for component in COMPONENTS:
        path = legacy_root.joinpath(*component.legacy_path.split("/"))
        if not path.is_file():
            raise LegacyParseError(f"missing legacy component file: {path}")
        all_records.extend(parse_api_file(path, component))
    return all_records
