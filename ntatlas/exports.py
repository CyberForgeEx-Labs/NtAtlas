"""Portable PE export-table reader used for verification snapshots.

The original repository lists curated API names without proving that a name is
present in any binary.  This module inspects the export directory of real
DLLs/SYS files and answers, factually, which curated names exist as named
exports on the machine where the snapshot was captured.

It is a plain binary reader (no ctypes, no third-party packages).  It only
reads files; it never loads or executes a binary.
"""

from __future__ import annotations

import json
import os
import platform
import struct
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

IMAGE_FILE_MACHINE_NAMES = {
    0x14C: "x86",
    0x8664: "x64",
    0xAA64: "arm64",
    0x1C0: "arm",
}


class PEFormatError(ValueError):
    """Raised when a file is not a parseable PE image."""


@dataclass
class PEExportInfo:
    dll_name: str
    exports: list[str] = field(default_factory=list)
    machine: str | None = None
    timestamp: int | None = None


def _u16(data: bytes, offset: int) -> int:
    return struct.unpack_from("<H", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def _rva_to_offset(sections: list[tuple[int, int, int]], rva: int) -> int | None:
    for virtual_address, size, raw_offset in sections:
        if virtual_address <= rva < virtual_address + size:
            return rva - virtual_address + raw_offset
    return None


def read_pe_exports(path: Path) -> PEExportInfo:
    """Return the named exports of a PE image.

    Raises ``PEFormatError`` for non-PE files, truncated images, or malformed
    export directories.  An image with no export directory yields an empty
    export list rather than an error.
    """
    data = path.read_bytes()
    if len(data) < 64 or data[:2] != b"MZ":
        raise PEFormatError(f"{path}: missing MZ header")
    pe_offset = _u32(data, 0x3C)
    if pe_offset + 24 > len(data) or data[pe_offset : pe_offset + 4] != b"PE\0\0":
        raise PEFormatError(f"{path}: missing PE signature")

    coff = pe_offset + 4
    machine = _u16(data, coff)
    number_of_sections = _u16(data, coff + 2)
    timestamp = _u32(data, coff + 4)
    size_of_optional_header = _u16(data, coff + 16)
    optional = coff + 20
    magic = _u16(data, optional)
    if magic == 0x20B:  # PE32+
        export_dir_offset = optional + 112
    elif magic == 0x10B:  # PE32
        export_dir_offset = optional + 96
    else:
        raise PEFormatError(f"{path}: unsupported optional header magic {magic:#x}")
    if export_dir_offset + 8 > len(data):
        raise PEFormatError(f"{path}: truncated optional header")
    export_rva = _u32(data, export_dir_offset)
    export_size = _u32(data, export_dir_offset + 4)

    sections: list[tuple[int, int, int]] = []
    section_table = optional + size_of_optional_header
    for index in range(number_of_sections):
        entry = section_table + index * 40
        if entry + 40 > len(data):
            raise PEFormatError(f"{path}: truncated section table")
        virtual_size = _u32(data, entry + 8)
        virtual_address = _u32(data, entry + 12)
        raw_size = _u32(data, entry + 16)
        raw_offset = _u32(data, entry + 20)
        sections.append((virtual_address, max(virtual_size, raw_size), raw_offset))

    info = PEExportInfo(
        dll_name=path.name,
        machine=IMAGE_FILE_MACHINE_NAMES.get(machine, f"0x{machine:x}"),
        timestamp=timestamp,
    )
    if export_rva == 0 or export_size == 0:
        return info

    directory = _rva_to_offset(sections, export_rva)
    if directory is None or directory + 40 > len(data):
        raise PEFormatError(f"{path}: export directory outside image")
    number_of_names = _u32(data, directory + 24)
    names_rva = _u32(data, directory + 32)

    names_offset = _rva_to_offset(sections, names_rva)
    if number_of_names == 0:
        return info
    if names_offset is None:
        raise PEFormatError(f"{path}: export name table outside image")
    if names_offset + number_of_names * 4 > len(data):
        raise PEFormatError(f"{path}: truncated export name table")

    exports: set[str] = set()
    for i in range(number_of_names):
        name_rva = _u32(data, names_offset + i * 4)
        name_offset = _rva_to_offset(sections, name_rva)
        if name_offset is None or name_offset >= len(data):
            raise PEFormatError(f"{path}: export name RVA outside image")
        end = data.find(b"\0", name_offset)
        if end == -1:
            raise PEFormatError(f"{path}: unterminated export name")
        exports.add(data[name_offset:end].decode("ascii", "replace"))
    info.exports = sorted(exports)
    return info


def _system32() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    return Path("/windows/system32")


def _platform_info() -> dict[str, Any]:
    info: dict[str, Any] = {
        "os": platform.platform(),
        "python": platform.python_version(),
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if sys.platform == "win32":
        try:
            import winreg  # type: ignore

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",
            ) as key:
                for field_name, value_name in (
                    ("product_name", "ProductName"),
                    ("display_version", "DisplayVersion"),
                    ("build", "CurrentBuild"),
                    ("ubr", "UBR"),
                ):
                    try:
                        value, _ = winreg.QueryValueEx(key, value_name)
                        info[field_name] = str(value)
                    except OSError:
                        pass
        except ImportError:  # pragma: no cover - non-Windows
            pass
    return info


def build_export_snapshot(
    libraries: Iterable[str],
    search_dirs: Iterable[Path] | None = None,
) -> dict[str, Any]:
    """Read export tables for ``libraries`` and return a JSON-serializable dict."""
    dirs = [Path(d) for d in search_dirs] if search_dirs else [_system32()]
    entries: list[dict[str, Any]] = []
    for library in libraries:
        found_path: Path | None = None
        for directory in dirs:
            candidate = directory / library
            if candidate.is_file():
                found_path = candidate
                break
        if found_path is None:
            entries.append({"library": library, "found": False})
            continue
        try:
            pe = read_pe_exports(found_path)
        except (PEFormatError, OSError) as exc:
            entries.append(
                {"library": library, "found": True, "error": str(exc)}
            )
            continue
        entries.append(
            {
                "library": library,
                "found": True,
                "path": str(found_path),
                "machine": pe.machine,
                "timestamp": pe.timestamp,
                "named_exports": len(pe.exports),
                "exports": pe.exports,
            }
        )
    return {
        "schema_version": 1,
        "platform": _platform_info(),
        "libraries": entries,
    }


def save_export_snapshot(snapshot: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def load_export_snapshot(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_catalog(
    catalog: dict[str, Any], snapshot: dict[str, Any]
) -> dict[str, Any]:
    """Compare catalog names with export tables recorded in ``snapshot``.

    A module is checked against every ``verification_libraries`` entry listed
    for it.  A name counts as *exported* if it appears as a named export in
    any of those libraries.  Matching is exact and case-sensitive.
    """
    export_sets: dict[str, set[str]] = {}
    for entry in snapshot.get("libraries", []):
        if entry.get("found") and "exports" in entry:
            export_sets[entry["library"].lower()] = set(entry["exports"])

    module_reports: list[dict[str, Any]] = []
    exported_names: set[str] = set()
    all_apis = catalog["apis"]
    for module in catalog["modules"]:
        libs = module["verification_libraries"]
        combined: set[str] = set()
        missing_libs: list[str] = []
        for lib in libs:
            key = lib.lower()
            if key in export_sets:
                combined |= export_sets[key]
            else:
                missing_libs.append(lib)
        module_apis = [a for a in all_apis if a["module"] == module["id"]]
        hits = sorted(a["name"] for a in module_apis if a["name"] in combined)
        exported_names.update(hits)
        module_reports.append(
            {
                "module": module["id"],
                "library": module["library"],
                "checked_libraries": [l for l in libs if l.lower() in export_sets],
                "missing_libraries": missing_libs,
                "curated_unique": len(module_apis),
                "exported": len(hits),
                "not_exported": len(module_apis) - len(hits),
                "exported_names": hits,
            }
        )

    return {
        "snapshot_platform": snapshot.get("platform", {}),
        "modules": module_reports,
        "totals": {
            "curated_unique": len(all_apis),
            "exported_unique": len(exported_names),
            "not_exported_unique": len(all_apis) - len(exported_names),
            "exported_occurrences": sum(
                1
                for api in all_apis
                for occ in api["occurrences"]
                if api["name"] in exported_names
            ),
            "total_occurrences": sum(len(a["occurrences"]) for a in all_apis),
        },
    }
