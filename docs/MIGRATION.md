# Migration: The-Undoc-Win -> NtAtlas

This maps the old repository layout and names to the new project. The legacy files were not rewritten: they are archived verbatim under `data/legacy/` and all normalized outputs are generated from them.

## Project name

| Old | New |
| --- | --- |
| The-Undoc-Win (repository / folder / README title) | NtAtlas |
| "Officially Undocumented Windows Curated APIs." | "A structured atlas of curated undocumented Windows API names" |
| (no package) | Python package `ntatlas`, console command `ntatlas` |

Not changed automatically: the GitHub repository name / remote URL and the local folder name. Rename those on GitHub and on disk when ready (see below).

## Folder and file mapping

| Old path | New path | Notes |
| --- | --- | --- |
| `NTDLL/File System/API.txt` | `data/legacy/NTDLL/File System/API.txt` | verbatim; component `ntdll/file-system` |
| `NTDLL/Memory Management/API.txt` | `data/legacy/NTDLL/Memory Management/API.txt` | verbatim; `ntdll/memory-management` |
| `NTDLL/PT Management/API.txt` | `data/legacy/NTDLL/PT Management/API.txt` | verbatim; `ntdll/process-thread` (folder spelling `PT` kept in archive) |
| `NTDLL/Registry/API.txt` | `data/legacy/NTDLL/Registry/API.txt` | verbatim; `ntdll/registry` |
| `NTDLL/Security/API.txt` | `data/legacy/NTDLL/Security/API.txt` | verbatim; `ntdll/security` |
| `KERNEL32DLL/Internal File System/API.txt` | `data/legacy/KERNEL32DLL/Internal File System/API.txt` | verbatim; `kernel32/file-system` |
| `KERNEL32DLL/Internal Memory Management/API.txt` | `data/legacy/KERNEL32DLL/Internal Memory Management/API.txt` | verbatim; `kernel32/memory-management` |
| `KERNEL32DLL/Internel Process Thread/API.txt` | `data/legacy/KERNEL32DLL/Internel Process Thread/API.txt` | verbatim; `kernel32/process-thread` (`Internel` kept in archive) |
| `KERNELBASE.DLL/API.txt` | `data/legacy/KERNELBASE.DLL/API.txt` | verbatim; `kernelbase/core` |
| `ADVAPI32.DLL/Security-Registry Internel` | `data/legacy/ADVAPI32.DLL/Security-Registry Internel` | verbatim (extensionless file kept); `advapi32/security-registry` |
| `BCrypt.dll/API.txt` | `data/legacy/BCrypt.dll/API.txt` | verbatim; `bcrypt/cng` |
| `COMBASE.DLL/API.txt` | `data/legacy/COMBASE.DLL/API.txt` | verbatim; `combase/com` |
| `GDI32.DLL/API.txt` | `data/legacy/GDI32.DLL/API.txt` | verbatim; `gdi32/graphics` |
| `USER32.DLL/API.txt` | `data/legacy/USER32.DLL/API.txt` | verbatim; `user32/windowing` |
| `WIN32K.SYS/User-GDI Internel/API.txt` | `data/legacy/WIN32K.SYS/User-GDI Internel/API.txt` | verbatim; `win32k/user-gdi` |
| `WIN32K.SYS/Window Management/API.txt` | `data/legacy/WIN32K.SYS/Window Management/API.txt` | verbatim; `win32k/window-management` |
| `HAL.DLL/Hardware Abstraction Layer/API.txt` | `data/legacy/HAL.DLL/Hardware Abstraction Layer/API.txt` | verbatim; `hal/hardware` |
| `README.md` (2 lines) | `README.md` (full project documentation) | rewritten |

The ten top-level legacy folders were removed from the repository root after copying; they now exist only under `data/legacy/`. Archive integrity was verified with SHA-256 for all 17 files.

## Module ids

| Old folder | Module id | Binary family |
| --- | --- | --- |
| `NTDLL` | `ntdll` | `ntdll.dll` |
| `KERNEL32DLL` | `kernel32` | `kernel32.dll` |
| `KERNELBASE.DLL` | `kernelbase` | `kernelbase.dll` |
| `ADVAPI32.DLL` | `advapi32` | `advapi32.dll` |
| `BCrypt.dll` | `bcrypt` | `bcrypt.dll` |
| `COMBASE.DLL` | `combase` | `combase.dll` |
| `GDI32.DLL` | `gdi32` | `gdi32.dll` |
| `USER32.DLL` | `user32` | `user32.dll` |
| `WIN32K.SYS` | `win32k` | `win32k.sys` (verification also reads `win32u.dll`) |
| `HAL.DLL` | `hal` | `hal.dll` |

Module ids are lowercase and free of punctuation; the original folder spelling (including typos) is preserved in `legacy_root` and `data/legacy`.

## New files

| Path | Purpose |
| --- | --- |
| `ntatlas/taxonomy.py` | module, component, and category definitions |
| `ntatlas/legacy.py` | parser for the archived `API.txt` format |
| `ntatlas/model.py` | collapse occurrences to unique API records |
| `ntatlas/catalog.py` | build, load, save, search, resolve |
| `ntatlas/validate.py` | integrity checks |
| `ntatlas/exports.py` | PE export reader and verification |
| `ntatlas/generators.py` | Markdown and C header generation |
| `ntatlas/cli.py`, `ntatlas/__main__.py` | `python -m ntatlas` interface |
| `data/catalog.json` | normalized catalog (schema v1) |
| `data/exports/windows-system32.json` | captured export-table snapshot |
| `docs/ANALYSIS.md` | reanalysis of the original data |
| `docs/MIGRATION.md` | this file |
| `docs/api/*.md` | generated per-module API reference |
| `include/ntatlas.h` | generated C header of name strings |
| `tests/` | unittest suite (27 tests) |
| `pyproject.toml`, `.gitignore` | packaging and ignore rules |

## Behavior changes to be aware of

1. **One record per unique name.** The old lists repeated 32 names; the catalog keeps one record and lists all original occurrences inside it (`duplicate: true`).
2. **Primary component priority.** Repeated names in `NTDLL/Memory Management` that also appear in a more specific component are now listed under the specific component (Security, File System, Registry, Process/Thread). The Memory Management listing remains as a secondary occurrence.
3. **Missing descriptions are `null`.** 209 unique names have no curated description; nothing was written for them.
4. **Categories are generated.** The old repository had no categories; the new `category` field is a deterministic navigation aid from keyword rules.
5. **Export status is separate.** The catalog does not encode export presence; `ntatlas verify` computes it from a snapshot so it can go stale independently.

## Renaming the GitHub repository

The remote still points at `https://github.com/CyberForgeEx/The-Undoc-Win.git`. The tools in this repository do not change external hosting; when you want the remote name updated:

1. Rename the repository on GitHub to `NtAtlas` (Settings -> Repository name).
2. Update the local remote URL, e.g. `git remote set-url origin https://github.com/CyberForgeEx/NtAtlas.git`.
3. Optionally rename the local checkout folder from `The-Undoc-Win` to `NtAtlas`.
