# Data Analysis

This document records what the original curated lists actually contain, how they were normalized, and what the export-table check revealed. Every number here is measured from the repository data; `python -m ntatlas build && python -m ntatlas validate` reproduces it.

## 1. Source inventory

The original repository contained 17 curated list files across 10 top-level folders, each named after a Windows binary family. Three paths spell "Internal" as `Internel` (`Security-Registry Internel`, `Internel Process Thread`, `User-GDI Internel`), one top-level folder is `KERNEL32DLL` (no `.DLL`), and one list file has no `.txt` extension (`ADVAPI32.DLL/Security-Registry Internel`).

| Legacy file | Component id | Entries | Unique | Missing desc |
| --- | --- | --- | --- | --- |
| `NTDLL/File System/API.txt` | `ntdll/file-system` | 96 | 96 | 1 |
| `NTDLL/Memory Management/API.txt` | `ntdll/memory-management` | 197 | 196 | 166 |
| `NTDLL/PT Management/API.txt` | `ntdll/process-thread` | 119 | 119 | 54 |
| `NTDLL/Registry/API.txt` | `ntdll/registry` | 72 | 72 | 0 |
| `NTDLL/Security/API.txt` | `ntdll/security` | 83 | 83 | 0 |
| `KERNEL32DLL/Internal File System/API.txt` | `kernel32/file-system` | 75 | 75 | 0 |
| `KERNEL32DLL/Internal Memory Management/API.txt` | `kernel32/memory-management` | 91 | 91 | 0 |
| `KERNEL32DLL/Internel Process Thread/API.txt` | `kernel32/process-thread` | 92 | 92 | 0 |
| `KERNELBASE.DLL/API.txt` | `kernelbase/core` | 119 | 118 | 0 |
| `ADVAPI32.DLL/Security-Registry Internel` | `advapi32/security-registry` | 144 | 144 | 0 |
| `BCrypt.dll/API.txt` | `bcrypt/cng` | 78 | 78 | 0 |
| `COMBASE.DLL/API.txt` | `combase/com` | 135 | 135 | 0 |
| `GDI32.DLL/API.txt` | `gdi32/graphics` | 82 | 82 | 0 |
| `USER32.DLL/API.txt` | `user32/windowing` | 150 | 150 | 0 |
| `WIN32K.SYS/User-GDI Internel/API.txt` | `win32k/user-gdi` | 142 | 142 | 0 |
| `WIN32K.SYS/Window Management/API.txt` | `win32k/window-management` | 150 | 150 | 0 |
| `HAL.DLL/Hardware Abstraction Layer/API.txt` | `hal/hardware` | 139 | 139 | 0 |
| **Total** | **17 components** | **1,964** | **1,930** | **221** |

All 17 files are archived byte-for-byte under `data/legacy/` and their SHA-256 fingerprints are recorded in `data/catalog.json` under `source.files`.

### Format facts

- Every file was UTF-8 without BOM, CRLF line endings, with a trailing newline.
- Entries are `Name    // description` or bare `Name`.
- All 1,930 names are valid ASCII identifiers (`[A-Za-z_][A-Za-z0-9_]*`).
- 1,743 entries carry a description; 221 do not.
- No name spans two modules; every duplicate is within one module.

## 2. Normalization rules

1. **One record per unique name** (`apis[]` in `data/catalog.json`).
2. **Every original line becomes an occurrence** with `component`, 1-based `line`, and its own `description` (or `null`).
3. **Primary component** is chosen by fixed priority, specific before generic:
   - NTDLL: `registry` → `security` → `file-system` → `process-thread` → `memory-management`
   - Kernel32: `file-system` → `process-thread` → `memory-management`
4. **Primary description** is the first non-empty description in that priority order. A bare duplicate in Memory Management never erases a curated comment from the owning component.
5. **Case-sensitive uniqueness.** No case collisions exist in the data, so the catalog is also safe for case-insensitive lookups.
6. **Statistics** in `stats` are recomputed from the records and checked by `ntatlas validate` (record count, occurrence count, duplicate count, missing-description count, module sum, category sum, source-file sum).

### Why the priority matters

The `NTDLL/Memory Management` list contains many names that semantically belong to other components. Without a priority, `NtAccessCheckByType` (Security) and `NtCreateFileEx` (File System) would be "owned" by Memory Management simply because they appear there too. The catalog keeps them in their expected component and records the Memory Management listing as a secondary occurrence.

## 3. Duplicate analysis

32 names are listed more than once, accounting for 34 extra occurrences (1,964 entries − 1,930 unique names).

| Name | Occurrences | Primary component |
| --- | --- | --- |
| `BaseGetModuleHandleExInternal` | 2: kernelbase/core (line 1), kernelbase/core (line 13) | `kernelbase/core` |
| `BasepCreateFileEx` | 2: kernel32/file-system (line 1), kernel32/memory-management (line 68) | `kernel32/file-system` |
| `NtAccessCheckByType` | 2: ntdll/security (line 4), ntdll/process-thread (line 22) | `ntdll/security` |
| `NtAccessCheckByTypeResultList` | 2: ntdll/security (line 5), ntdll/process-thread (line 23) | `ntdll/security` |
| `NtAdjustGroupsToken` | 2: ntdll/security (line 10), ntdll/process-thread (line 28) | `ntdll/security` |
| `NtAdjustPrivilegesToken` | 2: ntdll/security (line 9), ntdll/process-thread (line 27) | `ntdll/security` |
| `NtCompareTokens` | 2: ntdll/security (line 3), ntdll/process-thread (line 21) | `ntdll/security` |
| `NtCreateAppContainerToken` | 2: ntdll/security (line 16), ntdll/process-thread (line 30) | `ntdll/security` |
| `NtCreateDirectoryObjectEx` | 2: ntdll/file-system (line 85), ntdll/memory-management (line 54) | `ntdll/file-system` |
| `NtCreateFileEx` | 2: ntdll/file-system (line 1), ntdll/memory-management (line 57) | `ntdll/file-system` |
| `NtCreateKeyedEvent` | 2: ntdll/registry (line 49), ntdll/memory-management (line 59) | `ntdll/registry` |
| `NtCreateLowBoxToken` | 2: ntdll/security (line 15), ntdll/process-thread (line 29) | `ntdll/security` |
| `NtCreatePagingFile` | 2: ntdll/file-system (line 32), ntdll/memory-management (line 13) | `ntdll/file-system` |
| `NtCreateProcessEx` | 2: ntdll/process-thread (line 3), ntdll/memory-management (line 64) | `ntdll/process-thread` |
| `NtCreateSectionEx` | 3: ntdll/file-system (line 80), ntdll/memory-management (line 21), ntdll/memory-management (line 66) | `ntdll/file-system` |
| `NtCreateSymbolicLinkObjectEx` | 2: ntdll/file-system (line 89), ntdll/memory-management (line 68) | `ntdll/file-system` |
| `NtCreateThreadEx` | 2: ntdll/process-thread (line 2), ntdll/memory-management (line 69) | `ntdll/process-thread` |
| `NtCreateTokenEx` | 3: ntdll/security (line 1), ntdll/process-thread (line 19), ntdll/memory-management (line 71) | `ntdll/security` |
| `NtExtendPagingFile` | 2: ntdll/file-system (line 33), ntdll/memory-management (line 14) | `ntdll/file-system` |
| `NtExtendSection` | 2: ntdll/file-system (line 84), ntdll/memory-management (line 22) | `ntdll/file-system` |
| `NtFilterToken` | 2: ntdll/security (line 2), ntdll/process-thread (line 20) | `ntdll/security` |
| `NtGetNextProcess` | 2: ntdll/process-thread (line 4), ntdll/memory-management (line 26) | `ntdll/process-thread` |
| `NtGetNextThread` | 2: ntdll/process-thread (line 5), ntdll/memory-management (line 27) | `ntdll/process-thread` |
| `NtImpersonateAnonymousToken` | 2: ntdll/security (line 22), ntdll/process-thread (line 15) | `ntdll/security` |
| `NtImpersonateThread` | 2: ntdll/security (line 24), ntdll/process-thread (line 16) | `ntdll/security` |
| `NtLockFile` | 2: ntdll/file-system (line 6), ntdll/memory-management (line 42) | `ntdll/file-system` |
| `NtPrivilegeCheck` | 2: ntdll/security (line 6), ntdll/process-thread (line 24) | `ntdll/security` |
| `NtPrivilegeObjectAuditAlarm` | 2: ntdll/security (line 8), ntdll/process-thread (line 26) | `ntdll/security` |
| `NtPrivilegedServiceAuditAlarm` | 2: ntdll/security (line 7), ntdll/process-thread (line 25) | `ntdll/security` |
| `NtQuerySecurityObject` | 2: ntdll/security (line 11), ntdll/process-thread (line 31) | `ntdll/security` |
| `NtSetSecurityObject` | 2: ntdll/security (line 12), ntdll/process-thread (line 32) | `ntdll/security` |
| `NtUnlockFile` | 2: ntdll/file-system (line 7), ntdll/memory-management (line 43) | `ntdll/file-system` |

Observations:

- 30 duplicates are in `ntdll`, almost all because `Memory Management` repeats names from Security, Process/Thread, File System, and Registry. The other two are `BasepCreateFileEx` (kernel32) and `BaseGetModuleHandleExInternal` (kernelbase, listed twice on lines 1 and 13 of the same file).
- Duplicate descriptions differ in wording, e.g. `NtCreateSectionEx`: "Extended section creation" (File System), "Create section with extended parameters" (Memory Management line 21), and no description (line 66). The catalog preserves all three.

## 4. Description coverage

- 221 of 1,964 entries lack a description: 166 in `NTDLL/Memory Management`, 54 in `NTDLL/PT Management`, 1 in `NTDLL/File System` (`NtQueryDirectoryFile`, line 9).
- After collapsing duplicates, 209 unique names have no curated description. The catalog stores `null` for these and never invents text.
- 112 of the 221 missing descriptions are the `64`-suffixed names in `NTDLL/Memory Management` (lines 5–8 and 85–197). The one `64`-suffixed name with a curated description is `NtAllocateVirtualMemory64` (line 5, "64-bit specific allocation").
- 1,442 distinct description strings exist across 1,743 described entries; the most repeated are generic phrases such as "Extended internal for caller" (6×), "Internal for caller" (4×), "Internal window region" (4×), "Extended internal window region" (4×). Uniqueness of descriptions is low, which is another sign the text is annotation rather than documentation.

## 5. Name families and structure

Unique-name prefixes partition cleanly by module:

| Prefix | Module | Unique names |
| --- | --- | --- |
| `Nt` | ntdll | 535 |
| `Basep` | kernel32 | 257 |
| `Base` | kernelbase | 118 |
| `Reg` | advapi32 | 144 |
| `BCrypt` | bcrypt | 78 |
| `Co` | combase | 135 |
| `Gdi` | gdi32 | 82 |
| `Internal` | user32 | 150 |
| `NtUser` | win32k | 292 |
| `Hal` | hal | 139 |

Structural patterns worth noting:

- **`NtUserCall*` dispatch family** (`WIN32K.SYS/User-GDI Internel`, 142 unique names): `NtUserCallOneParam` through `NtUserCallSevenParam`, plus `NtUserCallHwnd*`, `NtUserCallPwnd*`, `NtUserCallDesktop*`, `NtUserCallMenu*`, `NtUserCallDwm*`, and more — a regular suffix matrix (`Lock`, `Param`, `ParamLock`) over 43 base subsystems.
- **`NtUser*` window family** (`WIN32K.SYS/Window Management`, 150 unique names): a regular `Set`/`Get` + `Ex` matrix over 39 window properties (owner, parent, children, z-order, focus, alpha, color key, update region, …). The remaining 142 `NtUser*` names in `WIN32K.SYS` are the dispatch family in `WIN32K.SYS/User-GDI Internel`.
- **The `64`-suffixed family** (`NTDLL/Memory Management`, 113 unique names): lines 5–8 (`NtAllocateVirtualMemory64`, `NtFreeVirtualMemory64`, `NtProtectVirtualMemory64`, `NtQueryVirtualMemory64`) and the tail block at lines 85–197 (including `NtClose64`, `NtCreateTransactionManager64`, `NtCreatePartition64`, and the `*64Ex` variants such as `NtAllocateVirtualMemory64Ex`). The suffix is applied to transaction, port/channel, registry, partition, license, and process/thread names too, producing entries such as `NtReplyWaitReceivePort64`.
- **COM family** (`COMBASE.DLL`, 135 unique names): `CoCreateInstance*Internal` and `CoCreateObject*Internal` across a `From*` / `With*` / `ExInternal` matrix.
- **HAL family** (`HAL.DLL`, 139 unique names): 59 `HalGetSlot*` / `HalSetSlot*` pairs (118 names: power, temperature, fan, sensor, callback, …) plus 21 interrupt, DMA, and bus entries.

## 6. Category classification

The catalog assigns each unique name one of 18 categories as a navigation aid. Rules live in `ntatlas/taxonomy.py`; they are deterministic, keyword-based on the curated name and description, and documented as classification of label text, not a kernel subsystem claim.

| Category | Unique names |
| --- | --- |
| window | 300 |
| process-thread | 224 |
| security | 176 |
| file-system | 146 |
| registry | 142 |
| user-dispatch | 142 |
| hardware | 139 |
| com | 135 |
| memory | 99 |
| graphics | 82 |
| cryptography | 78 |
| system-info | 56 |
| debug | 54 |
| ipc | 45 |
| transaction | 45 |
| synchronization | 41 |
| modules | 26 |
| other | 0 |

`other` is empty: every unique name matched a rule or a component fallback.

## 7. Export-table verification

`ntatlas/exports.py` reads the PE named-export table of each target binary with a small pure-Python parser (PE32 and PE32+), then `ntatlas verify` intersects it with the catalog. Matching is exact and case-sensitive.

Snapshot captured 2026-12-27 from `C:\Windows\System32`: Windows build 26300 (UBR 10253, product string "Windows 10 Home Single Language", display version 26H2), Python 3.13.1.

| Module | Library checked | Named exports in binary | Curated unique | Exported | Not exported |
| --- | --- | --- | --- | --- | --- |
| ntdll | `ntdll.dll` | 2,522 | 535 | 152 | 383 |
| kernel32 | `kernel32.dll` | 1,698 | 257 | 0 | 257 |
| kernelbase | `kernelbase.dll` | 2,037 | 118 | 0 | 118 |
| advapi32 | `advapi32.dll` | 853 | 144 | 0 | 144 |
| bcrypt | `bcrypt.dll` | 60 | 78 | 0 | 78 |
| combase | `combase.dll` | 466 | 135 | 0 | 135 |
| gdi32 | `gdi32.dll` | 995 | 82 | 0 | 82 |
| user32 | `user32.dll` | 1,050 | 150 | 1 | 149 |
| win32k | `win32k.sys` + `win32u.dll` | 1,811 + 1,555 | 292 | 27 | 265 |
| hal | `hal.dll` | 91 | 139 | 13 | 126 |
| **Total** | | | **1,930** | **193** | **1,737** |

Occurrence-weighted (original entry lines whose name is exported somewhere): 221 of 1,964.

Findings:

- Exact hits: 193 unique names, 221 occurrences. Zero case-insensitive-only matches.
- All 152 ntdll hits are real `ntdll.dll` exports; examples include `NtAccessCheckByType`, `NtAddAtom`, `NtAddAtomEx`, `NtAdjustGroupsToken`, `NtCreateSectionEx`, `NtCreateTokenEx`.
- The 27 win32k hits come from `win32u.dll`, not `win32k.sys` (`win32k.sys` contains none of the 292 names): `NtUserCallHwnd*`, `NtUserCallOneParam`, `NtUserCreateWindowEx`, `NtUserDestroyWindow`, `NtUserGetWindowCompositionAttribute`, `NtUserSetWindowLongPtr`, `NtUserShowWindow`, and 19 others.
- The 13 HAL hits are `HalAllocateCommonBuffer`, `HalAssignSlotResources`, `HalDisableInterrupt`, `HalEnableInterrupt`, `HalFlushCommonBuffer`, `HalFreeCommonBuffer`, `HalGetBusData`, `HalGetBusDataByOffset`, `HalGetInterruptVector`, `HalReadDmaCounter`, `HalSetBusData`, `HalSetBusDataByOffset`, `HalTranslateBusAddress`.
- **`user32.dll` hit**: `InternalGetWindowText` — a genuine exported name in `user32.dll` and the single match for that module. The other 149 curated `Internal*` entries do not appear in its export table.
- `kernel32`, `kernelbase`, `advapi32`, `bcrypt`, `combase`, `gdi32` have zero curated hits. Most of their curated names are constructed by appending `Internal`, `InternalW`, or `ExInternal` to real public API names (e.g. `RegCreateKeyExInternalW`, `BCryptCreateHashInternal`, `GdiCreateBitmapInternal`, `BaseGetModuleHandleExInternal`). Those suffixed names are not exports on this build.
- All 113 `64`-suffixed names are absent from `ntdll.dll`'s exports on this build. Curated descriptions for that family are also absent except `NtAllocateVirtualMemory64`.
- Verification proves presence only for the captured build. A name absent here may exist on another Windows version, and a present name is not thereby documented.

### What verification does not mean

"Naming" is not "export". A curated name matching an export confirms only that the binary's export table contains that string. It says nothing about signature, stability, or whether calling it is safe or supported. Conversely, a non-match does not disprove the name — it may exist on another build, be internal/non-exported, or be a curation artifact.

## 8. Reproducing this analysis

```bash
python -m ntatlas validate               # integrity of the catalog
python -m ntatlas stats                  # totals
python -m ntatlas verify                 # against data/exports/windows-system32.json
python -m ntatlas snapshot-exports       # refresh snapshot on this machine
python -m unittest discover -s tests     # 27 tests
```

The snapshot used above is committed at `data/exports/windows-system32.json`. Re-running `snapshot-exports` overwrites it with the current machine's data.
