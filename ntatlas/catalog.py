"""Build, load, save, and query the normalized NtAtlas catalog."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .legacy import parse_all
from .model import build_api_records
from .taxonomy import (
    CATEGORIES,
    COMPONENTS,
    MODULES,
    PROJECT_NAME,
    SCHEMA_VERSION,
)


def _file_fingerprint(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def build_catalog(legacy_root: Path) -> dict[str, Any]:
    """Parse the legacy lists and build a fresh catalog dictionary."""
    records = parse_all(legacy_root)
    apis = build_api_records(records)

    files: list[dict[str, Any]] = []
    for component in COMPONENTS:
        path = legacy_root.joinpath(*component.legacy_path.split("/"))
        entries = [r for r in records if r.component_id == component.id]
        fp = _file_fingerprint(path)
        files.append(
            {
                "component": component.id,
                "path": component.legacy_path,
                "entries": len(entries),
                "unique": len({r.name for r in entries}),
                "missing_descriptions": sum(1 for r in entries if not r.description),
                **fp,
            }
        )

    by_module: dict[str, list[dict[str, Any]]] = {}
    for api in apis:
        by_module.setdefault(api["module"], []).append(api)

    modules: list[dict[str, Any]] = []
    for module in MODULES:
        module_apis = by_module.get(module.id, [])
        module_components = [c.id for c in COMPONENTS if c.module_id == module.id]
        modules.append(
            {
                "id": module.id,
                "title": module.title,
                "library": module.library,
                "verification_libraries": list(module.verification_libraries),
                "legacy_root": module.legacy_root,
                "summary": module.summary,
                "components": module_components,
                "unique_apis": len(module_apis),
                "duplicate_apis": sum(1 for a in module_apis if a["duplicate"]),
            }
        )

    component_entries: dict[str, int] = {}
    for api in apis:
        for occ in api["occurrences"]:
            component_entries[occ["component"]] = (
                component_entries.get(occ["component"], 0) + 1
            )

    components: list[dict[str, Any]] = []
    for component in COMPONENTS:
        comp_apis = [a for a in apis if a["primary_component"] == component.id]
        components.append(
            {
                "id": component.id,
                "module": component.module_id,
                "title": component.title,
                "legacy_path": component.legacy_path,
                "summary": component.summary,
                "entries": component_entries.get(component.id, 0),
                "primary_apis": len(comp_apis),
            }
        )

    category_counts = {c: 0 for c in CATEGORIES}
    for api in apis:
        category_counts[api["category"]] += 1

    stats = {
        "legacy_files": len(files),
        "legacy_entries": len(records),
        "unique_apis": len(apis),
        "duplicate_names": sum(1 for a in apis if a["duplicate"]),
        "duplicate_extra_occurrences": len(records) - len(apis),
        "entries_with_description": sum(1 for r in records if r.description),
        "entries_missing_description": sum(1 for r in records if not r.description),
        "unique_with_description": sum(1 for a in apis if a["description"]),
        "unique_missing_description": sum(1 for a in apis if not a["description"]),
        "modules": len(MODULES),
        "components": len(COMPONENTS),
        "categories": len(CATEGORIES),
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "project": PROJECT_NAME,
        "source": {
            "legacy_root": "data/legacy",
            "files": files,
        },
        "stats": stats,
        "category_counts": category_counts,
        "modules": modules,
        "components": components,
        "apis": apis,
    }


def save_catalog(catalog: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def load_catalog(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def summarize(catalog: dict[str, Any]) -> dict[str, Any]:
    """Return a compact summary derived from the catalog."""
    apis = catalog["apis"]
    return {
        "stats": catalog["stats"],
        "category_counts": catalog["category_counts"],
        "modules": [
            {
                "id": m["id"],
                "title": m["title"],
                "library": m["library"],
                "unique_apis": m["unique_apis"],
                "duplicate_apis": m["duplicate_apis"],
                "components": m["components"],
            }
            for m in catalog["modules"]
        ],
    }


def _matches(api: dict[str, Any], needle: str) -> bool:
    needle_l = needle.lower()
    haystacks = [api["name"], api.get("description") or "", api["category"]]
    haystacks.extend(api["module"])
    haystacks.extend(api["primary_component"])
    haystacks.extend(o["component"] for o in api["occurrences"])
    return any(needle_l in h.lower() for h in haystacks)


def find_apis(
    catalog: dict[str, Any],
    *,
    query: str | None = None,
    module: str | None = None,
    component: str | None = None,
    category: str | None = None,
    name: str | None = None,
) -> list[dict[str, Any]]:
    """Filter catalog APIs by exact name, module, component, category, or text."""
    results: list[dict[str, Any]] = []
    for api in catalog["apis"]:
        if name is not None and api["name"].lower() != name.lower():
            continue
        if module is not None and api["module"].lower() != module.lower():
            continue
        if component is not None:
            components = {api["primary_component"]}
            components.update(o["component"] for o in api["occurrences"])
            if not any(c.lower() == component.lower() for c in components):
                continue
        if category is not None and api["category"].lower() != category.lower():
            continue
        if query is not None and not _matches(api, query):
            continue
        results.append(api)
    return results


def resolve_component(catalog: dict[str, Any], value: str) -> str | None:
    """Resolve a component id or the legacy path fragment to a component id."""
    lowered = value.lower()
    for component in catalog["components"]:
        if component["id"].lower() == lowered:
            return component["id"]
        if component["legacy_path"].lower() == lowered:
            return component["id"]
    for component in catalog["components"]:
        if lowered in component["id"].lower() or lowered in component["legacy_path"].lower():
            return component["id"]
    return None


def resolve_module(catalog: dict[str, Any], value: str) -> str | None:
    lowered = value.lower()
    for module in catalog["modules"]:
        if module["id"].lower() == lowered:
            return module["id"]
        if module["library"].lower() == lowered:
            return module["id"]
        if module["legacy_root"].lower().replace(".", "") == lowered.replace(".", ""):
            return module["id"]
    return None
