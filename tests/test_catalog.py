"""Tests for catalog building, validation, and lookup."""

from __future__ import annotations

import unittest
from pathlib import Path

from ntatlas.catalog import build_catalog, find_apis, resolve_component, resolve_module
from ntatlas.validate import validate_catalog

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LEGACY_ROOT = PROJECT_ROOT / "data" / "legacy"


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = build_catalog(LEGACY_ROOT)

    def test_statistics(self) -> None:
        stats = self.catalog["stats"]
        self.assertEqual(stats["legacy_files"], 17)
        self.assertEqual(stats["legacy_entries"], 1964)
        self.assertEqual(stats["unique_apis"], 1930)
        self.assertEqual(stats["duplicate_names"], 32)
        self.assertEqual(stats["duplicate_extra_occurrences"], 34)
        self.assertEqual(stats["entries_missing_description"], 221)
        self.assertEqual(stats["unique_missing_description"], 209)
        self.assertEqual(stats["modules"], 10)
        self.assertEqual(stats["components"], 17)

    def test_validation_passes(self) -> None:
        self.assertEqual(validate_catalog(self.catalog), [])

    def test_committed_catalog_matches_fresh_build(self) -> None:
        from ntatlas.catalog import load_catalog

        committed = load_catalog(PROJECT_ROOT / "data" / "catalog.json")
        self.assertEqual(committed["stats"], self.catalog["stats"])
        self.assertEqual(committed["apis"], self.catalog["apis"])
        self.assertEqual(committed["modules"], self.catalog["modules"])
        self.assertEqual(committed["components"], self.catalog["components"])

    def test_duplicate_records_keep_all_occurrences(self) -> None:
        by_name = {a["name"]: a for a in self.catalog["apis"]}
        section = by_name["NtCreateSectionEx"]
        self.assertTrue(section["duplicate"])
        self.assertEqual(len(section["occurrences"]), 3)
        self.assertEqual(section["primary_component"], "ntdll/file-system")
        self.assertEqual(section["description"], "Extended section creation")

        token = by_name["NtCreateTokenEx"]
        self.assertEqual(len(token["occurrences"]), 3)
        self.assertEqual(token["primary_component"], "ntdll/security")

        handle = by_name["BaseGetModuleHandleExInternal"]
        self.assertEqual(
            [o["line"] for o in handle["occurrences"]], [1, 13]
        )

    def test_missing_description_is_not_invented(self) -> None:
        by_name = {a["name"]: a for a in self.catalog["apis"]}
        self.assertIsNone(by_name["NtFreeVirtualMemory64"]["description"])
        self.assertEqual(by_name["NtFreeVirtualMemory64"]["category"], "memory")
        self.assertIsNone(by_name["NtQueryDirectoryFile"]["description"])

    def test_all_categories_known_and_no_fallback(self) -> None:
        from ntatlas.taxonomy import CATEGORIES

        self.assertEqual(
            sum(self.catalog["category_counts"].values()),
            self.catalog["stats"]["unique_apis"],
        )
        self.assertEqual(set(self.catalog["category_counts"]), set(CATEGORIES))
        self.assertEqual(self.catalog["category_counts"]["other"], 0)

    def test_find_and_resolve(self) -> None:
        found = find_apis(self.catalog, name="nTcreateSectionex")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["name"], "NtCreateSectionEx")

        ntdll_memory = find_apis(self.catalog, module="ntdll", category="registry")
        self.assertTrue(ntdll_memory)
        self.assertTrue(all(a["module"] == "ntdll" for a in ntdll_memory))

        self.assertEqual(
            resolve_component(self.catalog, "NTDLL/Memory Management/API.txt"),
            "ntdll/memory-management",
        )
        self.assertEqual(resolve_module(self.catalog, "ntdll.dll"), "ntdll")
        self.assertIsNone(resolve_module(self.catalog, "does-not-exist"))
        self.assertIsNone(resolve_component(self.catalog, "does-not-exist"))

    def test_primary_component_priority_moves_security_from_memory(self) -> None:
        by_name = {a["name"]: a for a in self.catalog["apis"]}
        # Listed in both Security and PT Management; Security must own it.
        self.assertEqual(by_name["NtAccessCheckByType"]["primary_component"], "ntdll/security")
        self.assertEqual(by_name["NtAccessCheckByType"]["category"], "security")
        # Listed in both File System and Memory Management; File System owns it.
        self.assertEqual(by_name["NtCreateFileEx"]["primary_component"], "ntdll/file-system")
        # Listed in both Registry and Memory Management; Registry owns it.
        self.assertEqual(by_name["NtCreateKeyedEvent"]["primary_component"], "ntdll/registry")


if __name__ == "__main__":
    unittest.main()
