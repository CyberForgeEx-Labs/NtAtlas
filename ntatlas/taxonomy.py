"""Static taxonomy: modules, components, and category inference.

Modules map to the original top-level folders (one per Windows binary family).
Components map to the original curated list files (17 in total).  Component
ids are stable strings of the form ``<module>/<component>``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

PROJECT_NAME = "NtAtlas"
SCHEMA_VERSION = 1


@dataclass(frozen=True)
class ModuleDef:
    id: str
    title: str
    library: str
    verification_libraries: tuple[str, ...]
    legacy_root: str
    summary: str


@dataclass(frozen=True)
class ComponentDef:
    id: str
    module_id: str
    title: str
    legacy_path: str  # POSIX-style path relative to data/legacy
    summary: str


MODULES: tuple[ModuleDef, ...] = (
    ModuleDef(
        id="ntdll",
        title="NT Native Layer (NTDLL)",
        library="ntdll.dll",
        verification_libraries=("ntdll.dll",),
        legacy_root="NTDLL",
        summary=(
            "Native NT families spanning the file system, memory manager, "
            "process/thread management, registry, and security/auditing."
        ),
    ),
    ModuleDef(
        id="kernel32",
        title="Kernel32 Base Internals",
        library="kernel32.dll",
        verification_libraries=("kernel32.dll",),
        legacy_root="KERNEL32DLL",
        summary=(
            "Curated Basep* internals for files, memory, processes, threads, "
            "jobs, silos, and debugging."
        ),
    ),
    ModuleDef(
        id="kernelbase",
        title="KernelBase Internals",
        library="kernelbase.dll",
        verification_libraries=("kernelbase.dll",),
        legacy_root="KERNELBASE.DLL",
        summary=(
            "Curated Base* internals for module loading, process/thread, job, "
            "silo, and debug operations."
        ),
    ),
    ModuleDef(
        id="advapi32",
        title="Advapi32 Security & Registry Internals",
        library="advapi32.dll",
        verification_libraries=("advapi32.dll",),
        legacy_root="ADVAPI32.DLL",
        summary=(
            "Curated Reg*InternalW entries covering registry keys, transactions, "
            "security descriptors, SIDs, ACLs, policies, and audit objects."
        ),
    ),
    ModuleDef(
        id="bcrypt",
        title="CNG Cryptography (BCrypt)",
        library="bcrypt.dll",
        verification_libraries=("bcrypt.dll",),
        legacy_root="BCrypt.dll",
        summary=(
            "Curated BCrypt*Internal entries for hashing, keys, encryption, "
            "signatures, providers, contexts, and random generation."
        ),
    ),
    ModuleDef(
        id="combase",
        title="COM / OLE (COMBase)",
        library="combase.dll",
        verification_libraries=("combase.dll",),
        legacy_root="COMBASE.DLL",
        summary=(
            "Curated CoCreate*Internal entries for COM object creation across "
            "containers, streams, storage, monikers, security, and trust modes."
        ),
    ),
    ModuleDef(
        id="gdi32",
        title="GDI32 Graphics",
        library="gdi32.dll",
        verification_libraries=("gdi32.dll",),
        legacy_root="GDI32.DLL",
        summary=(
            "Curated Gdi*Internal entries for GDI objects, device contexts, "
            "regions, bitmaps, and blitting operations."
        ),
    ),
    ModuleDef(
        id="user32",
        title="USER32 Windowing",
        library="user32.dll",
        verification_libraries=("user32.dll",),
        legacy_root="USER32.DLL",
        summary=(
            "Curated Internal* window management entries covering geometry, "
            "styles, attributes, ownership, regions, and visibility."
        ),
    ),
    ModuleDef(
        id="win32k",
        title="Win32k / Win32u USER-GDI",
        library="win32k.sys",
        verification_libraries=("win32k.sys", "win32u.dll"),
        legacy_root="WIN32K.SYS",
        summary=(
            "Curated NtUser* kernel USER-GDI entries. The legacy folder is "
            "named WIN32K.SYS; on current Windows the curated names that exist "
            "in an export table are found in user-mode win32u.dll."
        ),
    ),
    ModuleDef(
        id="hal",
        title="Hardware Abstraction Layer",
        library="hal.dll",
        verification_libraries=("hal.dll",),
        legacy_root="HAL.DLL",
        summary=(
            "Curated Hal* entries for interrupts, DMA, bus data, slot resources, "
            "and hardware callbacks."
        ),
    ),
)

MODULE_BY_ID: dict[str, ModuleDef] = {m.id: m for m in MODULES}


COMPONENTS: tuple[ComponentDef, ...] = (
    ComponentDef("ntdll/file-system", "ntdll", "NTDLL File System", "NTDLL/File System/API.txt",
                 "File, directory, volume, reparse-point, symbolic-link, paging-file, I/O-ring, and section entries."),
    ComponentDef("ntdll/memory-management", "ntdll", "NTDLL Memory Management", "NTDLL/Memory Management/API.txt",
                 "Virtual memory, working sets, physical pages, sections, WNF, and a 64-suffixed family."),
    ComponentDef("ntdll/process-thread", "ntdll", "NTDLL Process & Thread", "NTDLL/PT Management/API.txt",
                 "Process/thread lifecycle, tokens and impersonation, jobs, silos, debugging, and timing."),
    ComponentDef("ntdll/registry", "ntdll", "NTDLL Registry", "NTDLL/Registry/API.txt",
                 "Registry keys, values, hives, transactions, callbacks, filters, and sessions."),
    ComponentDef("ntdll/security", "ntdll", "NTDLL Security", "NTDLL/Security/API.txt",
                 "Tokens, privileges, integrity and trust levels, SIDs, ACLs, descriptors, and auditing."),
    ComponentDef("kernel32/file-system", "kernel32", "Kernel32 File System", "KERNEL32DLL/Internal File System/API.txt",
                 "Basep* file, directory, volume, reparse, I/O-ring, and handle entries."),
    ComponentDef("kernel32/memory-management", "kernel32", "Kernel32 Memory Management", "KERNEL32DLL/Internal Memory Management/API.txt",
                 "Basep* virtual memory, sections, physical pages, WNF, and process/thread query entries."),
    ComponentDef("kernel32/process-thread", "kernel32", "Kernel32 Process & Thread", "KERNEL32DLL/Internel Process Thread/API.txt",
                 "Basep* process/thread lifecycle, handles, jobs, silos, state changes, and debugging."),
    ComponentDef("kernelbase/core", "kernelbase", "KernelBase Core", "KERNELBASE.DLL/API.txt",
                 "Base* module loading, caller-scoped lookups, process/thread, job, silo, and debug entries."),
    ComponentDef("advapi32/security-registry", "advapi32", "Advapi32 Security & Registry", "ADVAPI32.DLL/Security-Registry Internel",
                 "Reg*InternalW entries spanning registry operations, security objects, policies, and auditing."),
    ComponentDef("bcrypt/cng", "bcrypt", "BCrypt CNG", "BCrypt.dll/API.txt",
                 "BCrypt*Internal entries for hashes, keys, signatures, providers, contexts, and randomness."),
    ComponentDef("combase/com", "combase", "COMBase COM", "COMBASE.DLL/API.txt",
                 "CoCreate*Internal entries for COM class/object instantiation variants."),
    ComponentDef("gdi32/graphics", "gdi32", "GDI32 Graphics", "GDI32.DLL/API.txt",
                 "Gdi*Internal entries for GDI objects, device contexts, regions, and blitting."),
    ComponentDef("user32/windowing", "user32", "USER32 Windowing", "USER32.DLL/API.txt",
                 "Internal* entries for window geometry, styles, attributes, ownership, and regions."),
    ComponentDef("win32k/user-gdi", "win32k", "Win32k User-GDI Dispatch", "WIN32K.SYS/User-GDI Internel/API.txt",
                 "NtUserCall* dispatch-table entries grouped by subsystem (desktop, menu, cursor, input, DWM, and more)."),
    ComponentDef("win32k/window-management", "win32k", "Win32k Window Management", "WIN32K.SYS/Window Management/API.txt",
                 "NtUser* window creation, geometry, styles, ownership, regions, and visibility entries."),
    ComponentDef("hal/hardware", "hal", "HAL Hardware", "HAL.DLL/Hardware Abstraction Layer/API.txt",
                 "Hal* entries for hardware resources, interrupts, DMA, bus data, slots, and callbacks."),
)

COMPONENT_BY_ID: dict[str, ComponentDef] = {c.id: c for c in COMPONENTS}


def components_for_module(module_id: str) -> tuple[ComponentDef, ...]:
    return tuple(c for c in COMPONENTS if c.module_id == module_id)


# When the same API name is listed in more than one component of a module,
# the component with the lowest priority number owns the primary record.
# The legacy "Memory Management" list repeats many process/thread, security,
# and file-system names; ranking the specific components first keeps those
# entries in their semantically expected section.
COMPONENT_PRIORITY: dict[str, int] = {
    "ntdll/registry": 0,
    "ntdll/security": 1,
    "ntdll/file-system": 2,
    "ntdll/process-thread": 3,
    "ntdll/memory-management": 4,
    "kernel32/file-system": 2,
    "kernel32/process-thread": 3,
    "kernel32/memory-management": 4,
}


def component_priority(component_id: str) -> int:
    return COMPONENT_PRIORITY.get(component_id, 0)


CATEGORIES: tuple[str, ...] = (
    "transaction",
    "debug",
    "security",
    "registry",
    "synchronization",
    "ipc",
    "process-thread",
    "memory",
    "file-system",
    "modules",
    "system-info",
    "cryptography",
    "com",
    "graphics",
    "window",
    "user-dispatch",
    "hardware",
    "other",
)

# Modules whose entries all belong to one domain: no keyword rules run for them.
MODULE_DEFAULT_CATEGORY: dict[str, str] = {
    "bcrypt": "cryptography",
    "combase": "com",
    "gdi32": "graphics",
    "user32": "window",
    "hal": "hardware",
}

# Win32k is split between its two curated components.
COMPONENT_FIXED_CATEGORY: dict[str, str] = {
    "win32k/user-gdi": "user-dispatch",
    "win32k/window-management": "window",
}

# Fallback for mixed-domain modules when no keyword matches.
COMPONENT_FALLBACK_CATEGORY: dict[str, str] = {
    "ntdll/file-system": "file-system",
    "ntdll/memory-management": "memory",
    "ntdll/process-thread": "process-thread",
    "ntdll/registry": "registry",
    "ntdll/security": "security",
    "kernel32/file-system": "file-system",
    "kernel32/memory-management": "memory",
    "kernel32/process-thread": "process-thread",
    "kernelbase/core": "process-thread",
    "advapi32/security-registry": "security",
}


def _normalized_name(name: str) -> str:
    """Lowercase a name and drop trailing ``64`` / ``Ex`` decoration.

    This only affects navigation keywords; the stored API name is never
    modified.  It lets ``NtCreateProcess64`` and ``NtCreateProcessEx`` be
    classified via the same keyword as ``NtCreateProcess``.
    """
    text = name.lower()
    for _ in range(3):
        if text.endswith("ex"):
            text = text[:-2]
        elif text.endswith("64"):
            text = text[:-2]
        else:
            break
    return text


# Ordered substring rules for mixed modules.  First match wins.  The order is
# chosen so that a specific domain (security token, registry key, transaction)
# is recognised before a more generic word (process, object, event) that can
# also appear in its name.
_CATEGORY_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("process-thread", ("createprocess",)),
    ("debug", ("debug",)),
    (
        "security",
        (
            "token", "security", "privilege", "audit", "acl", "sid",
            "integrity", "impersonat", "accesscheck", "mandatorypolicy",
            "trustlevel", "descriptor", "reverttoself", "lowbox",
            "appcontainer", "filtertoken", "comparetokens",
        ),
    ),
    (
        "registry",
        (
            "registry", "hive", "keyvalue", "mergedkeys",
            "multiplevaluekey", "enumkey", "notifychangekey",
        ),
    ),
    (
        "transaction",
        (
            "transaction", "transacted", "transactional", "enlistment",
            "resourcemanager", "recover", "rollforward", "rollback",
            "commit", "prepare", "propagation", "singlephasereject",
        ),
    ),
    ("ipc", ("port", "channel", "requestdata")),
    (
        "synchronization",
        (
            "keyedevent", "event", "mutant", "semaphore", "wait", "alert",
            "signal", "timer", "completion", "delay", "yield",
        ),
    ),
    (
        "memory",
        (
            "memory", "virtual", "workingset", "paging", "physical",
            "writewatch", "section", "mapview", "unmapview", "viewoffile",
            "reserveobject", "numa", "partition", "filemapping",
            "mappedfiles",
        ),
    ),
    ("modules", ("module", "loadlibrary", "freelibrary", "procaddress")),
    (
        "file-system",
        (
            "file", "directory", "pipe", "mailslot", "reparse", "mountpoint",
            "symboliclink", "volume", "quota", "eafile", "extendedattribute",
            "ioring", "temporary", "fscontrol", "deviceio", "attributes",
            "scatter", "gather", "cancelio",
        ),
    ),
    (
        "process-thread",
        (
            "process", "thread", "job", "silo", "statechange", "context",
            "suspend", "resume", "terminate", "raiseexception", "raiseharderror",
            "callbackreturn", "continue", "handle", "close", "affinity",
            "priority", "iocounter", "times", "handlecount", "processid",
            "threadid", "object", "instructioncache",
        ),
    ),
    (
        "system-info",
        (
            "processor", "cycle", "performance", "locale", "language",
            "environment", "atom", "namespace", "wnf", "license", "power",
            "device", "locallyunique", "profile", "system",
        ),
    ),
)

_KEY_RE = re.compile(r"key(?!ed)")


def infer_category(name: str, description: str | None, module_id: str, primary_component: str) -> str:
    """Return a deterministic navigation category for an API entry.

    This is a lightweight classification of the *curated label text*, not a
    claim about the real kernel subsystem that any underlying export belongs to.
    """
    fixed = COMPONENT_FIXED_CATEGORY.get(primary_component) or MODULE_DEFAULT_CATEGORY.get(module_id)
    if fixed:
        return fixed
    normalized = _normalized_name(name)
    haystack = f"{normalized} {description or ''}".lower()
    for category, keywords in _CATEGORY_RULES:
        if any(keyword in haystack for keyword in keywords):
            return category
        if category == "registry" and _KEY_RE.search(haystack):
            return category
    return COMPONENT_FALLBACK_CATEGORY.get(primary_component, "other")
