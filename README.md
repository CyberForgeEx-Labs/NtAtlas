# NtAtlas

**A structured atlas of curated undocumented Windows API names — built, validated, documented, and verifiable.**

NtAtlas (formerly *The-Undoc-Win*) takes the original hand-curated `API.txt` lists of undocumented Windows APIs and turns them into a proper, reproducible project: one normalized catalog, one source of truth, generated documentation, a generated C header, a command-line tool, and a verification step that compares every curated name against the real export tables of the binaries on your own Windows machine.

---

## What problem does it solve?

The original repository was little more than a collection of text files in folders named after Windows binaries. It answered "what names did someone curate?" but not:

- **Is a name listed twice, or in the wrong folder?** (For example, `NtAccessCheckByType` appeared in both `NTDLL/Security` and `NTDLL/PT Management`.)
- **Is the curation complete?** (221 entries had no description at all.)
- **Is a curated name actually present in a real binary?** (Nothing checked.)
- **What is the stable schema to consume this from code?** (There was none — just `.txt` files.)
- **Where are the typos?** (`Internel`, `KERNEL32DLL`, a file with no `API.txt` extension.)

NtAtlas fixes those problems with a small, dependency-free Python toolchain:

1. **Archive** — the original 17 curated files are preserved untouched under `data/legacy/` (byte-for-byte, SHA-256 recorded).
2. **Normalize** — all lists are parsed into a single validated JSON catalog (`data/catalog.json`) with stable module, component, category, and occurrence fields.
3. **Generate** — Markdown documentation (`docs/api/`) and a C header (`include/ntatlas.h`) are generated from the catalog, never hand-edited.
4. **Verify** — a portable PE export-table reader (`ntatlas/exports.py`) checks which curated names exist as named exports on a real Windows installation, producing a snapshot and an honest coverage report.

## Honest scope: what this data is — and is not

NtAtlas is a **name catalog**. It records the names and descriptions that were curated, where they were listed, and whether a name exists in an export table. It does **not** provide function signatures, calling conventions, parameter layouts, or behavior guarantees, and it does not prove that a listed name is undocumented or even callable.

The verification numbers below make this concrete: on the captured Windows build, **193 of 1,930 unique curated names (10.0%)** appear as named exports of the binaries the lists refer to. The remaining names did not match an export table in that snapshot. They are kept verbatim in the catalog — NtAtlas never silently drops or rewrites curated data — and are marked "not exported in this snapshot" by `ntatlas verify`.

---

## Quick start

Requirements: **Python 3.9+**. No third-party packages are needed.

```bash
# From the repository root:
python -m ntatlas validate        # check the catalog is internally consistent
python -m ntatlas stats           # totals per module and category
python -m ntatlas build           # reparse data/legacy and regenerate everything
python -m unittest discover -s tests   # run the test suite (27 tests)
```

Optional editable install that adds an `ntatlas` console command:

```bash
pip install -e .
ntatlas stats
```

## How to use it

### Search and inspect

```bash
# Find any curated name, description, or category text
python -m ntatlas search NtCreateSectionEx

# Filter by module, component, or category
python -m ntatlas search --module ntdll --category registry
python -m ntatlas search paging --component "memory management"

# Full detail for one record (exact name or prefix)
python -m ntatlas show NtCreateSectionEx

# Machine-readable output everywhere
python -m ntatlas search token --category security --json
```

Example `show` output:

```
NtCreateSectionEx
  Module:      ntdll (ntdll.dll)
  Category:    memory
  Description: Extended section creation
  Occurrences:
    - ntdll/file-system line 80: Extended section creation  [data/legacy/NTDLL/File System/API.txt]
    - ntdll/memory-management line 21: Create section with extended parameters  [data/legacy/NTDLL/Memory Management/API.txt]
    - ntdll/memory-management line 66: (no description)  [data/legacy/NTDLL/Memory Management/API.txt]
```

### Verify against real binaries

```bash
# 1. Read the export tables of this machine's System32 binaries into a snapshot
python -m ntatlas snapshot-exports
#    -> data/exports/windows-system32.json

# 2. Compare the catalog with that snapshot
python -m ntatlas verify
python -m ntatlas verify --json
```

A snapshot is tied to the machine and build where it was captured; its platform metadata (build, UBR, Python version, timestamp) is stored inside the file. Use `--search-dir` to point `snapshot-exports` at a copy of binaries elsewhere, or `--snapshot` to verify against a different snapshot.

### List the taxonomy

```bash
python -m ntatlas list-modules
python -m ntatlas list-components --module ntdll
```

### Use the catalog from Python

```python
from pathlib import Path

from ntatlas.catalog import load_catalog, find_apis
from ntatlas.exports import load_export_snapshot, verify_catalog

catalog = load_catalog(Path("data/catalog.json"))

# Every unique curated ntdll name in the security category
security = find_apis(catalog, module="ntdll", category="security")
print(len(security), security[0]["name"])

# One record keeps every original listing
section = find_apis(catalog, name="NtCreateSectionEx")[0]
print(section["duplicate"], [o["component"] for o in section["occurrences"]])

# Export verification as data
snapshot = load_export_snapshot(Path("data/exports/windows-system32.json"))
report = verify_catalog(catalog, snapshot)
print(report["totals"])
```

### Use the generated C header

`include/ntatlas.h` exposes every curated name as a string array grouped by module:

```c
#include "ntatlas.h"
#include <stdio.h>

int main(void) {
    /* NTATLAS_API_COUNT == 1930, NTATLAS_MODULE_COUNT == 10 */
    printf("%s\n", ntatlas_module_ntdll_names[0]);
    return 0;
}
```

It is generated in C89-compatible style and was compiled cleanly with
`gcc -std=c89 -Wall -Wextra -pedantic`. The arrays hold **name strings only** —
they are not function prototypes and must not be used to call anything.

---

## Repository layout

```
NtAtlas/
├── README.md                  this file
├── pyproject.toml             package metadata, `ntatlas` console script
├── .gitignore
├── ntatlas/                   the Python package (stdlib only)
│   ├── __init__.py
│   ├── __main__.py            `python -m ntatlas`
│   ├── taxonomy.py            modules, components, category rules
│   ├── legacy.py              parser for the original API.txt lists
│   ├── model.py               collapse entries -> unique records
│   ├── catalog.py             build / load / save / search / resolve
│   ├── validate.py            catalog integrity checks
│   ├── exports.py             PE export-table reader + verification
│   ├── generators.py          Markdown docs + C header generators
│   └── cli.py                 command-line interface
├── data/
│   ├── legacy/                original curated files, archived verbatim
│   ├── catalog.json           generated normalized catalog (schema v1)
│   └── exports/
│       └── windows-system32.json   captured export-table snapshot
├── docs/
│   ├── ANALYSIS.md            full reanalysis of the data and its quality
│   ├── MIGRATION.md           old folder -> new project mapping
│   └── api/                   generated per-module reference pages
├── include/
│   └── ntatlas.h              generated C header of curated name strings
└── tests/                     unittest suite
```

### Data pipeline

```
data/legacy/**/API.txt
        │  ntatlas.legacy.parse_all      (parse names + descriptions, keep line numbers)
        ▼
  LegacyRecord list (1,964 records)
        │  ntatlas.model.build_api_records (one record per unique name)
        ▼
  data/catalog.json (1,930 unique names, 10 modules, 17 components)
        │  ntatlas.generators
        ├──────────────► docs/api/*.md
        ├──────────────► include/ntatlas.h
        └──────────────► ntatlas search / show / stats
                                     ▲
data/exports/windows-system32.json ──┘  ntatlas verify  (export coverage report)
```

### Catalog schema (schema v1)

```json
{
  "name": "NtCreateSectionEx",
  "module": "ntdll",
  "category": "memory",
  "primary_component": "ntdll/file-system",
  "description": "Extended section creation",
  "duplicate": true,
  "occurrences": [
    { "component": "ntdll/file-system", "line": 80, "description": "Extended section creation" },
    { "component": "ntdll/memory-management", "line": 21, "description": "Create section with extended parameters" },
    { "component": "ntdll/memory-management", "line": 66, "description": null }
  ]
}
```

Design rules that make the data trustworthy:

- **Nothing is invented.** A missing curated description is stored as `null` and shown as `(none curated)`; it is never guessed.
- **Nothing is dropped.** Every original line survives as an occurrence with its component and 1-based line number.
- **Primary ownership is deterministic.** When a name is listed in more than one component of a module, the primary component is chosen by a fixed priority (specific over generic: registry/security/file-system before memory-management); ties break by line order. The chosen description is the first non-empty one in that order.
- **Categories are navigation aids, not claims.** A category is derived deterministically from the curated label text and module, and is documented as such.
- **Outputs are reproducible.** `python -m ntatlas build` regenerates `data/catalog.json`, `docs/api/*`, and `include/ntatlas.h`; the tests fail if committed files drift from the generator.

---

## Catalog at a glance

| Metric | Value |
| --- | --- |
| Legacy list files | 17 |
| Listed entries (with duplicates) | 1,964 |
| Unique API names | 1,930 |
| Names listed more than once | 32 (+34 extra occurrences) |
| Entries with a curated description | 1,743 |
| Entries without a description | 221 (209 unique names) |
| Modules | 10 |
| Components | 17 |
| Categories | 18 defined, 17 in use (`other` = 0) |

### Modules

| Module id | Binary family | Unique names | Listed duplicates | Reference |
| --- | --- | --- | --- | --- |
| `ntdll` | `ntdll.dll` | 535 | 30 | [docs/api/ntdll.md](docs/api/ntdll.md) |
| `kernel32` | `kernel32.dll` | 257 | 1 | [docs/api/kernel32.md](docs/api/kernel32.md) |
| `kernelbase` | `kernelbase.dll` | 118 | 1 | [docs/api/kernelbase.md](docs/api/kernelbase.md) |
| `advapi32` | `advapi32.dll` | 144 | 0 | [docs/api/advapi32.md](docs/api/advapi32.md) |
| `bcrypt` | `bcrypt.dll` | 78 | 0 | [docs/api/bcrypt.md](docs/api/bcrypt.md) |
| `combase` | `combase.dll` | 135 | 0 | [docs/api/combase.md](docs/api/combase.md) |
| `gdi32` | `gdi32.dll` | 82 | 0 | [docs/api/gdi32.md](docs/api/gdi32.md) |
| `user32` | `user32.dll` | 150 | 0 | [docs/api/user32.md](docs/api/user32.md) |
| `win32k` | `win32k.sys` (verify: `win32k.sys` + `win32u.dll`) | 292 | 0 | [docs/api/win32k.md](docs/api/win32k.md) |
| `hal` | `hal.dll` | 139 | 0 | [docs/api/hal.md](docs/api/hal.md) |

### Categories

`window` 300 · `process-thread` 224 · `security` 176 · `file-system` 146 · `registry` 142 · `user-dispatch` 142 · `hardware` 139 · `com` 135 · `memory` 99 · `graphics` 82 · `cryptography` 78 · `system-info` 56 · `debug` 54 · `ipc` 45 · `transaction` 45 · `synchronization` 41 · `modules` 26 · `other` 0

---

## Export verification results (captured snapshot)

Snapshot: `data/exports/windows-system32.json`, captured 2026-12-27 from `C:\Windows\System32` on Windows build 26300 (UBR 10253, Python 3.13.1).

| Module | Curated names | Present as named exports | Not exported in snapshot |
| --- | --- | --- | --- |
| `ntdll` | 535 | 152 | 383 |
| `kernel32` | 257 | 0 | 257 |
| `kernelbase` | 118 | 0 | 118 |
| `advapi32` | 144 | 0 | 144 |
| `bcrypt` | 78 | 0 | 78 |
| `combase` | 135 | 0 | 135 |
| `gdi32` | 82 | 0 | 82 |
| `user32` | 150 | 1 | 149 |
| `win32k` | 292 | 27 (via `win32u.dll`) | 265 |
| `hal` | 139 | 13 | 126 |
| **Total** | **1,930** | **193** | **1,737** |

Occurrence-weighted: **221 of 1,964** listed entries match a named export (duplicates of an exported name also count).

Notable findings:

- **The `64`-suffixed family is unverified.** All 113 unique names ending in `64` come from `NTDLL/Memory Management` and none appear in `ntdll.dll`'s export table on this build.
- **`win32k` names live in user-mode `win32u.dll`.** `win32k.sys` exported none of the 292 curated `NtUser*` names; 27 of them are exported by `win32u.dll`. The taxonomy lists both libraries for verification.
- **`kernel32`, `kernelbase`, `advapi32`, `bcrypt`, `combase`, `gdi32`** — curated names do not appear as named exports of the corresponding DLLs on this build. The names often resemble real Windows APIs with an added suffix (`Internal`, `InternalW`, `ExInternal`); the catalog makes no claim that those exports exist.
- **Case-insensitive matches: 0** — the 193 hits are exact matches.
- **`HAL`** contributes 13 classic-looking hits (for example `HalAllocateCommonBuffer`, `HalGetInterruptVector`, `HalTranslateBusAddress`), all in `hal.dll`.

Run `python -m ntatlas snapshot-exports` then `python -m ntatlas verify` on your own machine to refresh these numbers.

---

## Editing or extending the data

- To add a name, edit a list file under `data/legacy/...` in the original `Name    // description` format, or add a new component in `ntatlas/taxonomy.py` pointing at a new file, then run `python -m ntatlas build`.
- To change how duplicates are resolved, edit `COMPONENT_PRIORITY` in `ntatlas/taxonomy.py` and rebuild.
- Never edit `data/catalog.json`, `docs/api/*`, or `include/ntatlas.h` by hand — the build overwrites them and the tests compare them to the generator.

## Tests and verification

```bash
python -m unittest discover -s tests -v   # 27 tests
python -m ntatlas validate                # catalog integrity
python -m ntatlas build                   # regenerates catalog, docs, header
```

The suite covers: legacy parsing (with and without descriptions, malformed lines), archive totals, catalog statistics and validation, duplicate handling and priority, missing-description preservation, lookup and filter logic, docs/header generation and drift against committed outputs, PE export parsing (synthetic PE32/PE64 images, malformed input), and the CLI end to end.

## Project rename and history

The project was renamed from **The-Undoc-Win** to **NtAtlas** as part of this restructuring. The package, console command, documentation, and `pyproject.toml` use the new name. The local checkout folder and the GitHub remote URL still read `The-Undoc-Win`; those are external names to change on GitHub / on disk when you are ready. See [docs/MIGRATION.md](docs/MIGRATION.md) for the full old-to-new mapping.

## Limitations

- Curated names, descriptions, and categories are unverified annotations, not a specification.
- Export coverage is a snapshot of one machine/build and does not prove absence on other Windows versions.
- Duplicated or 64-suffixed families are preserved as curated; whether they correspond to real functions is for you to verify.
- PE parsing reads only the named export table; forwarders, ordinal-only exports, and delay-load imports are not resolved.

## License and attribution

Original curated lists: [CyberForgeEx/The-Undoc-Win](https://github.com/CyberForgeEx/The-Undoc-Win), preserved verbatim under `data/legacy/`. Restructuring, tooling, and documentation: MIT.
