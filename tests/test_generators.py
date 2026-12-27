"""Tests for generated docs, C header, and API cards."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from ntatlas.catalog import build_catalog
from ntatlas.generators import render_api_card, render_c_header, render_module_doc

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LEGACY_ROOT = PROJECT_ROOT / "data" / "legacy"


class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = build_catalog(LEGACY_ROOT)
        cls.by_name = {a["name"]: a for a in cls.catalog["apis"]}

    def test_module_doc_lists_every_primary_api_once(self) -> None:
        for module in self.catalog["modules"]:
            text = render_module_doc(self.catalog, module)
            self.assertIn("do not edit", text)
            self.assertIn(module["title"], text)
            expected = [
                a["name"]
                for a in self.catalog["apis"]
                if a["module"] == module["id"]
                and a["primary_component"].startswith(module["id"] + "/")
            ]
            for name in expected:
                self.assertEqual(
                    text.count(f"| `{name}` |"),
                    1,
                    f"{name} should appear once as a primary row in {module['id']}.md",
                )
            # Secondary listings appear as bullet lines, not table rows, in
            # the component that lists them as a secondary occurrence.
            for api in self.catalog["apis"]:
                if api["module"] != module["id"] or not api["duplicate"]:
                    continue
                for occ in api["occurrences"]:
                    if occ["component"] == api["primary_component"]:
                        continue
                    if not occ["component"].startswith(module["id"] + "/"):
                        continue
                    comp_title = next(
                        c["title"]
                        for c in self.catalog["components"]
                        if c["id"] == occ["component"]
                    )
                    self.assertIn(f"### {comp_title}", text)
                    start = text.index(f"### {comp_title}")
                    end = text.find("\n### ", start + 1)
                    section = text[start : end if end != -1 else None]
                    self.assertIn(f"- `{api['name']}`", section)

    def test_header_counts_and_identifiers(self) -> None:
        header = render_c_header(self.catalog)
        self.assertIn("#ifndef NTATLAS_H", header)
        self.assertIn(f"#define NTATLAS_API_COUNT {len(self.catalog['apis'])}", header)
        self.assertIn("#define NTATLAS_MODULE_COUNT 10", header)
        for module in self.catalog["modules"]:
            macro = "NTATLAS_MODULE_" + re.sub(r"[^A-Za-z0-9]", "_", module["id"]).upper() + "_COUNT"
            self.assertIn(f"#define {macro} {module['unique_apis']}", header)
        names = re.findall(r'^\s+"([^"]+)",?$', header, flags=re.MULTILINE)
        self.assertEqual(len(names), len(self.catalog["apis"]))
        self.assertEqual(len(set(names)), len(names))

    def test_api_card_shows_occurrences(self) -> None:
        card = render_api_card(self.by_name["NtCreateSectionEx"])
        self.assertIn("NtCreateSectionEx", card)
        self.assertIn("ntdll/file-system line 80", card)
        self.assertIn("ntdll/memory-management line 21", card)
        self.assertIn("data/legacy/NTDLL/File System/API.txt", card)

        card_missing = render_api_card(self.by_name["NtFreeVirtualMemory64"])
        self.assertIn("(none curated)", card_missing)
        self.assertIn("(no description)", card_missing)

    def test_committed_docs_match_generator(self) -> None:
        docs_dir = PROJECT_ROOT / "docs" / "api"
        for module in self.catalog["modules"]:
            committed = (docs_dir / f"{module['id']}.md").read_text(encoding="utf-8")
            self.assertEqual(committed, render_module_doc(self.catalog, module))
        committed_header = (PROJECT_ROOT / "include" / "ntatlas.h").read_text(encoding="utf-8")
        self.assertEqual(committed_header, render_c_header(self.catalog))


if __name__ == "__main__":
    unittest.main()
