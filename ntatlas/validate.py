"""Integrity checks for the generated catalog."""

from __future__ import annotations

import re
from typing import Any

from .taxonomy import CATEGORIES, COMPONENT_BY_ID, MODULE_BY_ID, SCHEMA_VERSION

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def validate_catalog(catalog: dict[str, Any]) -> list[str]:
    """Return a list of human-readable problems; empty means valid."""
    errors: list[str] = []

    if catalog.get("schema_version") != SCHEMA_VERSION:
        errors.append(
            f"schema_version is {catalog.get('schema_version')!r}, "
            f"expected {SCHEMA_VERSION}"
        )

    apis = catalog.get("apis", [])
    if not isinstance(apis, list) or not apis:
        errors.append("catalog has no API records")
        return errors

    seen: set[str] = set()
    for index, api in enumerate(apis):
        where = f"apis[{index}]"
        name = api.get("name")
        if not isinstance(name, str) or not _IDENTIFIER_RE.match(name):
            errors.append(f"{where}: invalid identifier {name!r}")
            continue
        where = f"api {name}"
        folded = name.lower()
        if folded in seen:
            errors.append(f"{where}: duplicate name in normalized catalog")
        seen.add(folded)

        module_id = api.get("module")
        if module_id not in MODULE_BY_ID:
            errors.append(f"{where}: unknown module {module_id!r}")
        if api.get("category") not in CATEGORIES:
            errors.append(f"{where}: unknown category {api.get('category')!r}")

        occurrences = api.get("occurrences")
        if not isinstance(occurrences, list) or not occurrences:
            errors.append(f"{where}: missing occurrences")
            continue
        if api.get("duplicate") != (len(occurrences) > 1):
            errors.append(f"{where}: duplicate flag inconsistent with occurrences")

        primary = api.get("primary_component")
        if primary not in COMPONENT_BY_ID:
            errors.append(f"{where}: unknown primary component {primary!r}")
        elif module_id and COMPONENT_BY_ID[primary].module_id != module_id:
            errors.append(f"{where}: primary component is not in module {module_id}")

        for occ in occurrences:
            comp = occ.get("component")
            if comp not in COMPONENT_BY_ID:
                errors.append(f"{where}: unknown occurrence component {comp!r}")
            elif module_id and COMPONENT_BY_ID[comp].module_id != module_id:
                errors.append(
                    f"{where}: occurrence component {comp!r} is not in module {module_id}"
                )
            if not isinstance(occ.get("line"), int) or occ["line"] < 1:
                errors.append(f"{where}: invalid occurrence line {occ.get('line')!r}")

        description = api.get("description")
        if description is not None and not isinstance(description, str):
            errors.append(f"{where}: description must be a string or null")

    # Cross-check the aggregate stats against the records.
    stats = catalog.get("stats", {})
    if stats.get("unique_apis") != len(apis):
        errors.append(
            f"stats.unique_apis={stats.get('unique_apis')!r} != {len(apis)}"
        )
    occurrences_total = sum(len(a.get("occurrences", [])) for a in apis)
    if stats.get("legacy_entries") != occurrences_total:
        errors.append(
            f"stats.legacy_entries={stats.get('legacy_entries')!r} != {occurrences_total}"
        )
    duplicate_count = sum(1 for a in apis if a.get("duplicate"))
    if stats.get("duplicate_names") != duplicate_count:
        errors.append(
            f"stats.duplicate_names={stats.get('duplicate_names')!r} != {duplicate_count}"
        )
    missing_desc = sum(1 for a in apis if not a.get("description"))
    if stats.get("unique_missing_description") != missing_desc:
        errors.append(
            "stats.unique_missing_description="
            f"{stats.get('unique_missing_description')!r} != {missing_desc}"
        )

    module_sum = sum(m.get("unique_apis", 0) for m in catalog.get("modules", []))
    if module_sum != len(apis):
        errors.append(f"module unique_apis sum {module_sum} != {len(apis)}")

    category_sum = sum(catalog.get("category_counts", {}).values())
    if category_sum != len(apis):
        errors.append(f"category counts sum {category_sum} != {len(apis)}")

    # Every legacy occurrence listed in source.files must be accounted for.
    source_entries = sum(f.get("entries", 0) for f in catalog.get("source", {}).get("files", []))
    if source_entries != occurrences_total:
        errors.append(
            f"source.files entries sum {source_entries} != {occurrences_total}"
        )

    return errors
