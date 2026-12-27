"""Command-line interface for NtAtlas."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .catalog import (
    build_catalog,
    find_apis,
    load_catalog,
    resolve_component,
    resolve_module,
    save_catalog,
    summarize,
)
from .exports import (
    build_export_snapshot,
    load_export_snapshot,
    save_export_snapshot,
    verify_catalog,
)
from .generators import render_api_card, write_c_header, write_docs
from .taxonomy import CATEGORIES, PROJECT_NAME
from .validate import validate_catalog

DEFAULT_ROOT = Path(__file__).resolve().parent.parent


def _root(args: argparse.Namespace) -> Path:
    return Path(args.root).resolve() if getattr(args, "root", None) else DEFAULT_ROOT


def _catalog_path(root: Path) -> Path:
    return root / "data" / "catalog.json"


def _load(root: Path) -> dict[str, Any]:
    path = _catalog_path(root)
    if not path.is_file():
        raise SystemExit(
            f"catalog not found at {path}; run `python -m ntatlas build` first"
        )
    return load_catalog(path)


def cmd_build(args: argparse.Namespace) -> int:
    root = _root(args)
    legacy_root = root / "data" / "legacy"
    if not legacy_root.is_dir():
        raise SystemExit(f"legacy archive not found: {legacy_root}")
    catalog = build_catalog(legacy_root)
    errors = validate_catalog(catalog)
    if errors:
        for error in errors:
            print(f"VALIDATION ERROR: {error}", file=sys.stderr)
        return 1
    catalog_path = _catalog_path(root)
    save_catalog(catalog, catalog_path)
    print(f"catalog written: {catalog_path}")
    stats = catalog["stats"]
    print(
        f"  {stats['legacy_entries']} entries -> {stats['unique_apis']} unique names, "
        f"{stats['duplicate_names']} duplicate names, "
        f"{stats['unique_missing_description']} without description"
    )
    if not args.no_docs:
        written = write_docs(catalog, root / "docs" / "api")
        print(f"docs written: {len(written)} files in {root / 'docs' / 'api'}")
    if not args.no_header:
        header = write_c_header(catalog, root / "include" / "ntatlas.h")
        print(f"header written: {header}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    root = _root(args)
    catalog = _load(root)
    errors = validate_catalog(catalog)
    if errors:
        for error in errors:
            print(f"INVALID: {error}", file=sys.stderr)
        return 1
    print(
        f"OK: schema v{catalog['schema_version']}, {catalog['stats']['unique_apis']} "
        f"unique APIs, {catalog['stats']['legacy_entries']} legacy entries"
    )
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    root = _root(args)
    catalog = _load(root)
    if args.json:
        print(json.dumps(summarize(catalog), indent=2))
        return 0
    stats = catalog["stats"]
    print(f"{PROJECT_NAME} v{__version__} - schema v{catalog['schema_version']}")
    print()
    print(f"Legacy files:                {stats['legacy_files']}")
    print(f"Legacy entries (with dups):  {stats['legacy_entries']}")
    print(f"Unique names:                {stats['unique_apis']}")
    print(f"Duplicate names:             {stats['duplicate_names']}")
    print(f"Entries with description:    {stats['entries_with_description']}")
    print(f"Entries missing description: {stats['entries_missing_description']}")
    print(f"Unique missing description:  {stats['unique_missing_description']}")
    print()
    print("Per module:")
    for module in catalog["modules"]:
        print(
            f"  {module['id']:11s} {module['unique_apis']:4d} unique"
            f"  ({module['duplicate_apis']} dup)"
            f"  {module['title']} [{module['library']}]"
        )
    print()
    print("Per category:")
    for category, count in sorted(
        catalog["category_counts"].items(), key=lambda kv: (-kv[1], kv[0])
    ):
        print(f"  {category:15s} {count:4d}")
    return 0


def cmd_list_modules(args: argparse.Namespace) -> int:
    root = _root(args)
    catalog = _load(root)
    for module in catalog["modules"]:
        print(
            f"{module['id']:11s} {module['unique_apis']:4d} names  "
            f"{module['library']:14s} {module['title']}"
        )
    return 0


def cmd_list_components(args: argparse.Namespace) -> int:
    root = _root(args)
    catalog = _load(root)
    module_filter = None
    if args.module:
        module_filter = resolve_module(catalog, args.module)
        if module_filter is None:
            print(f"unknown module: {args.module}", file=sys.stderr)
            return 2
    for component in catalog["components"]:
        if module_filter and component["module"] != module_filter:
            continue
        print(
            f"{component['id']:28s} entries={component['entries']:4d} "
            f"primary={component['primary_apis']:4d}  {component['title']}"
        )
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    root = _root(args)
    catalog = _load(root)
    module_filter = None
    component_filter = None
    if args.module:
        module_filter = resolve_module(catalog, args.module)
        if module_filter is None:
            print(f"unknown module: {args.module}", file=sys.stderr)
            return 2
    if args.component:
        component_filter = resolve_component(catalog, args.component)
        if component_filter is None:
            print(f"unknown component: {args.component}", file=sys.stderr)
            return 2
    results = find_apis(
        catalog,
        query=args.query,
        module=module_filter,
        component=component_filter,
        category=args.category,
    )
    if args.json:
        print(json.dumps(results, indent=2))
        return 0
    if not results:
        print("no matches")
        return 1
    print(f"{len(results)} match(es):")
    for api in results:
        desc = api["description"] or "(no description)"
        flag = " [dup]" if api["duplicate"] else ""
        print(
            f"{api['name']:44s} {api['module']:10s} {api['category']:13s} "
            f"{desc}{flag}"
        )
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    root = _root(args)
    catalog = _load(root)
    results = find_apis(catalog, name=args.name)
    if not results:
        # fall back to prefix search for convenience
        results = [
            a
            for a in catalog["apis"]
            if a["name"].lower().startswith(args.name.lower())
        ]
    if not results:
        print(f"not found: {args.name}", file=sys.stderr)
        return 1
    for api in results:
        print(render_api_card(api))
        print()
    return 0


def cmd_snapshot_exports(args: argparse.Namespace) -> int:
    root = _root(args)
    catalog = _load(root)
    libraries: list[str] = []
    for module in catalog["modules"]:
        for lib in module["verification_libraries"]:
            if lib not in libraries:
                libraries.append(lib)
    search_dirs = [Path(d) for d in args.search_dir] if args.search_dir else None
    snapshot = build_export_snapshot(libraries, search_dirs)
    out = (
        Path(args.out).resolve()
        if args.out
        else root / "data" / "exports" / "windows-system32.json"
    )
    save_export_snapshot(snapshot, out)
    print(f"snapshot written: {out}")
    for entry in snapshot["libraries"]:
        if not entry["found"]:
            print(f"  {entry['library']:14s} NOT FOUND")
        elif "error" in entry:
            print(f"  {entry['library']:14s} ERROR {entry['error']}")
        else:
            print(
                f"  {entry['library']:14s} {entry['named_exports']:5d} named exports"
            )
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    root = _root(args)
    catalog = _load(root)
    snapshot_path = (
        Path(args.snapshot).resolve()
        if args.snapshot
        else root / "data" / "exports" / "windows-system32.json"
    )
    if not snapshot_path.is_file():
        print(
            f"snapshot not found: {snapshot_path}; run `python -m ntatlas snapshot-exports`",
            file=sys.stderr,
        )
        return 2
    snapshot = load_export_snapshot(snapshot_path)
    report = verify_catalog(catalog, snapshot)
    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    platform_info = report["snapshot_platform"]
    print(
        "snapshot platform: "
        + ", ".join(f"{k}={v}" for k, v in platform_info.items() if k != "captured_at")
    )
    print()
    print(f"{'module':11s} {'library':14s} {'curated':>8s} {'exported':>9s} {'not-exported':>12s}")
    for mod in report["modules"]:
        print(
            f"{mod['module']:11s} {mod['library']:14s} {mod['curated_unique']:8d} "
            f"{mod['exported']:9d} {mod['not_exported']:12d}"
        )
        if mod["missing_libraries"]:
            print(f"  (snapshot missing libraries: {', '.join(mod['missing_libraries'])})")
    totals = report["totals"]
    print()
    print(
        f"total unique: {totals['curated_unique']}, exported: {totals['exported_unique']}, "
        f"not exported in this snapshot: {totals['not_exported_unique']}"
    )
    print(
        f"total occurrences matching export: {totals['exported_occurrences']} "
        f"of {totals['total_occurrences']}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ntatlas",
        description=(
            f"{PROJECT_NAME} {__version__} - curated undocumented Windows API name atlas: "
            "build, validate, search, and verify the catalog."
        ),
    )
    parser.add_argument("--root", help="project root (default: repository root)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="parse legacy lists and regenerate all outputs")
    p_build.add_argument("--no-docs", action="store_true", help="skip docs/api generation")
    p_build.add_argument("--no-header", action="store_true", help="skip include/ntatlas.h")
    p_build.set_defaults(func=cmd_build)

    p_validate = sub.add_parser("validate", help="validate the generated catalog")
    p_validate.set_defaults(func=cmd_validate)

    p_stats = sub.add_parser("stats", help="show catalog statistics")
    p_stats.add_argument("--json", action="store_true")
    p_stats.set_defaults(func=cmd_stats)

    p_modules = sub.add_parser("list-modules", help="list modules")
    p_modules.set_defaults(func=cmd_list_modules)

    p_components = sub.add_parser("list-components", help="list components")
    p_components.add_argument("--module", help="restrict to a module id")
    p_components.set_defaults(func=cmd_list_components)

    p_search = sub.add_parser("search", help="search names, descriptions, and categories")
    p_search.add_argument("query", nargs="?", help="text to search for")
    p_search.add_argument("--module", help="module id")
    p_search.add_argument("--component", help="component id or legacy path fragment")
    p_search.add_argument("--category", choices=CATEGORIES, help="category")
    p_search.add_argument("--json", action="store_true")
    p_search.set_defaults(func=cmd_search)

    p_show = sub.add_parser("show", help="show one API record in detail")
    p_show.add_argument("name", help="API name (exact or prefix)")
    p_show.set_defaults(func=cmd_show)

    p_snap = sub.add_parser(
        "snapshot-exports", help="read export tables of the binaries on this machine"
    )
    p_snap.add_argument("--out", help="output snapshot path")
    p_snap.add_argument(
        "--search-dir",
        action="append",
        help="directory to look for binaries in (repeatable; default System32)",
    )
    p_snap.set_defaults(func=cmd_snapshot_exports)

    p_verify = sub.add_parser(
        "verify", help="compare catalog names against an export snapshot"
    )
    p_verify.add_argument("--snapshot", help="snapshot path")
    p_verify.add_argument("--json", action="store_true")
    p_verify.set_defaults(func=cmd_verify)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
