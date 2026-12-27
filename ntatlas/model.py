"""Data model helpers for normalized catalog records."""

from __future__ import annotations

from typing import Any, Iterable

from .legacy import LegacyRecord
from .taxonomy import (
    COMPONENT_BY_ID,
    MODULE_BY_ID,
    component_priority,
    infer_category,
)


def build_api_records(records: Iterable[LegacyRecord]) -> list[dict[str, Any]]:
    """Collapse legacy records into one catalog entry per unique API name.

    Duplicate occurrences inside a module are preserved in ``occurrences`` and
    flagged with ``duplicate=True``.  The primary component is the occurrence
    with the lowest component priority (see ``taxonomy.COMPONENT_PRIORITY``),
    ties broken by original line order.  The chosen description is the first
    non-empty description in that same priority order, so repeated listings
    without a comment never erase a curated comment elsewhere.
    """
    grouped: dict[str, list[LegacyRecord]] = {}
    for record in records:
        grouped.setdefault(record.name, []).append(record)

    apis: list[dict[str, Any]] = []
    for name, occurrences in grouped.items():
        modules = {COMPONENT_BY_ID[occ.component_id].module_id for occ in occurrences}
        if len(modules) != 1:
            raise ValueError(
                f"API {name!r} spans multiple modules: {sorted(modules)}"
            )
        ordered = sorted(
            occurrences,
            key=lambda occ: (component_priority(occ.component_id), occ.line),
        )
        primary = ordered[0]
        module_id = MODULE_BY_ID[primary.component_id.split("/")[0]].id
        description = next(
            (occ.description for occ in ordered if occ.description), None
        )
        category = infer_category(name, description, module_id, primary.component_id)
        apis.append(
            {
                "name": name,
                "module": module_id,
                "category": category,
                "primary_component": primary.component_id,
                "description": description,
                "duplicate": len(occurrences) > 1,
                "occurrences": [
                    {
                        "component": occ.component_id,
                        "line": occ.line,
                        "description": occ.description,
                    }
                    for occ in ordered
                ],
            }
        )

    module_order = {m: i for i, m in enumerate(MODULE_BY_ID)}
    component_order = {
        cid: i for i, cid in enumerate(COMPONENT_BY_ID)
    }
    apis.sort(
        key=lambda api: (
            module_order[api["module"]],
            component_order[api["primary_component"]],
            api["name"].lower(),
            api["name"],
        )
    )
    return apis
