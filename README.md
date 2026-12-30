# NtAtlas

**A structured catalog of curated undocumented Windows API names, with validation, generated docs, a C header, and export-table verification.**

NtAtlas (formerly *The-Undoc-Win*) converts the original hand-curated `API.txt` lists into a reproducible project: one normalized JSON catalog, generated documentation, a generated C header, a CLI tool, and a verification step that checks every curated name against the export tables of binaries on your Windows machine.

---

## What problem does it solve?

The original repository was a set of text files grouped into folders named after Windows binaries. It listed names, but couldn't answer basic maintenance questions:

- **Is a name listed twice or in the wrong folder?** (`NtAccessCheckByType` appeared in both `NTDLL/Security` and `NTDLL/PT Management`.)
- **Is the list complete?** (221 entries had no description.)
- **Is a name actually exported by a real binary?** (Nothing checked.)
- **Is there a stable schema for scripts or tools?** (No, only `.txt` files.)
- **Where are the typos?** (`Internel`, `KERNEL32DLL`, and a file missing the `API.txt` extension.)

NtAtlas handles this with a dependency-free Python toolchain:

1. **Archive:** Original 17 curated files are kept untouched under `data/legacy/` with SHA-256 recorded.
2. **Normalize:** Lists are parsed into a single validated JSON catalog (`data/catalog.json`) with module, component, category, and occurrence fields.
3. **Generate:** Markdown docs (`docs/api/`) and a C header (`include/ntatlas.h`) are generated from the catalog, not hand-edited.
4. **Verify:** A portable PE export-table reader (`ntatlas/exports.py`) checks which curated names appear as named exports on a real Windows install and prints a coverage report.

## Scope

NtAtlas is a **name catalog**. It records curated names, descriptions, where they were listed, and whether a name exists in an export table. It does **not** provide function signatures, calling conventions, parameter layouts, or behavior guarantees, and it does not prove that a listed name is undocumented or callable.

On the captured Windows build, **193 of 1,930 unique curated names (10.0%)** appear as named exports of the referenced binaries. The rest did not match an export table in that snapshot. They stay in the catalog unchanged and are marked "not exported in this snapshot" by `ntatlas verify`.

---

## Quick start

Requirements: **Python 3.9+**. No third-party packages required.

```bash
# From the repository root:
python -m ntatlas validate              # check catalog consistency
python -m ntatlas stats                 # totals per module and category
python -m ntatlas build                 # reparse data/legacy and regenerate outputs
python -m unittest discover -s tests    # run the test suite (27 tests)
```

Optional editable install to add the `ntatlas` console command:

```bash
pip install -e .
ntatlas stats
```

## Usage

### Search and inspect

```bash
# Find any curated name, description, or category text
python -m ntatlas search NtCreateSectionEx

# Filter by module, component, or category
python -m ntatlas search --module ntdll --category registry
python -m ntatlas search paging --component "memory management"

# Full detail for one record (exact name or prefix)
python -m ntatlas show NtCreateSectionEx

# JSON output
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

Snapshots are tied to the machine and build where they were captured. Platform metadata (build, UBR, Python version, timestamp) is saved inside the file. Use `--search-dir` to point `snapshot-exports` at a separate copy of binaries, or `--snapshot` to verify against another snapshot.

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

`include/ntatlas.h` exposes curated names as string arrays grouped by module:

```c
#include "ntatlas.h"
#include <stdio.h>

int main(void) {
    /* NTATLAS_API_COUNT == 1930, NTATLAS_MODULE_COUNT == 10 */
    printf("%s\n", ntatlas_module_ntdll_names[0]);
    return 0;
}
```

It is C89-compatible and compiles cleanly with `gcc -std=c89 -Wall -Wextra -pedantic`. The arrays contain **name strings only**, not function prototypes.

---

## Repository layout

```
NtAtlas/
├── README.md                  this file
├── pyproject.toml             package metadata, `ntatlas` console script
├── .gitignore
├── ntatlas/                   Python package (stdlib only)
│   ├── __init__.py
│   ├── __main__.py            `python -m ntatlas`
│   ├── taxonomy.py            modules, components, category rules
│   ├── legacy.py              parser for original API.txt lists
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
│   ├── ANALYSIS.md            data quality analysis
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

### Catalog schema (v1)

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

Design rules:

- **No invented descriptions.** Missing descriptions are stored as `null` and printed as `(none curated)`.
- **No dropped lines.** Every original line stays as an occurrence with its component and 1-based line number.
- **Deterministic ownership.** Duplicates pick a primary component by fixed priority (specific over generic: registry/security/file-system before memory-management), breaking ties by line order. The chosen description is the first non-empty one in that order.
- **Derived categories.** Categories are assigned from label text and module for navigation only.
- **Reproducible builds.** `python -m ntatlas build` regenerates `data/catalog.json`, `docs/api/*`, and `include/ntatlas.h`. Tests fail if committed files drift from the generator.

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

Key findings:

- **`64`-suffixed family is unverified.** All 113 unique names ending in `64` come from `NTDLL/Memory Management`, and none appear in `ntdll.dll`'s export table on this build.
- **`win32k` names live in user-mode `win32u.dll`.** `win32k.sys` exported none of the 292 curated `NtUser*` names; 27 are exported by `win32u.dll`. The taxonomy lists both libraries for verification.
- **`kernel32`, `kernelbase`, `advapi32`, `bcrypt`, `combase`, `gdi32`:** None of the curated names appear as named exports in these DLLs on this build. Many resemble real Windows APIs with suffixes like `Internal`, `InternalW`, or `ExInternal`. The catalog makes no claim that they exist as exports.
- **Case-insensitive matches: 0.** All 193 hits are exact matches.
- **`HAL`** has 13 hits (such as `HalAllocateCommonBuffer`, `HalGetInterruptVector`, and `HalTranslateBusAddress`), all in `hal.dll`.

Run `python -m ntatlas snapshot-exports` followed by `python -m ntatlas verify` on your own machine to refresh these numbers.

---

## Editing or extending the data

- To add a name, edit a list file under `data/legacy/...` using the `Name    // description` format, or add a new component in `ntatlas/taxonomy.py` pointing to a new file, then run `python -m ntatlas build`.
- To change how duplicates are resolved, edit `COMPONENT_PRIORITY` in `ntatlas/taxonomy.py` and rebuild.
- Do not edit `data/catalog.json`, `docs/api/*`, or `include/ntatlas.h` by hand; `build` overwrites them and the tests check for drift.

## Tests

```bash
python -m unittest discover -s tests -v   # 27 tests
python -m ntatlas validate                # catalog integrity
python -m ntatlas build                   # regenerates catalog, docs, header
```

The test suite covers legacy parsing (with/without descriptions, malformed lines), archive totals, catalog stats and validation, duplicate handling and priority, missing-description preservation, lookup and filter logic, docs/header generation and drift checks, PE export parsing (synthetic PE32/PE64 images, malformed input), and the CLI end to end.

## Project rename and history

The project was renamed from **The-Undoc-Win** to **NtAtlas**. The package, console command, docs, and `pyproject.toml` use the new name. The local checkout folder and GitHub remote URL still use `The-Undoc-Win`; rename those when ready. See [docs/MIGRATION.md](docs/MIGRATION.md) for the old-to-new mapping.

## Limitations

- Curated names, descriptions, and categories are unverified annotations, not a specification.
- Export coverage reflects one machine and build; absence does not prove a name is missing on other Windows versions.
- Duplicate and `64`-suffixed entries are kept as curated. Verify them yourself before relying on them.
- PE parsing reads only the named export table; forwarders, ordinal-only exports, and delay-load imports are not resolved.

## License and attribution

Original curated lists: [CyberForgeEx/The-Undoc-Win](https://github.com/CyberForgeEx/The-Undoc-Win), preserved verbatim under `data/legacy/`. Restructuring, tooling, and documentation: MIT.
