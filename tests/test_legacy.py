"""Tests for the legacy parser."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ntatlas.legacy import LegacyParseError, parse_all, parse_api_file
from ntatlas.taxonomy import COMPONENT_BY_ID, COMPONENTS


class LegacyParserTests(unittest.TestCase):
    def test_parse_line_with_and_without_description(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "API.txt"
            path.write_text(
                "NtFooEx    // Extended foo\n"
                "NtBar\n"
                "NtBaz   //   spaced description   \n"
                "\n"
                "NtQux //\n",
                encoding="utf-8",
            )
            component = COMPONENTS[0]
            records = parse_api_file(path, component)
        self.assertEqual([r.name for r in records], ["NtFooEx", "NtBar", "NtBaz", "NtQux"])
        self.assertEqual(records[0].description, "Extended foo")
        self.assertIsNone(records[1].description)
        self.assertEqual(records[2].description, "spaced description")
        self.assertIsNone(records[3].description)
        self.assertEqual([r.line for r in records], [1, 2, 3, 5])

    def test_malformed_line_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "API.txt"
            path.write_text("Bad Name // breaks\n", encoding="utf-8")
            with self.assertRaises(LegacyParseError):
                parse_api_file(path, COMPONENTS[0])

    def test_missing_file_raises(self) -> None:
        with self.assertRaises(LegacyParseError):
            parse_api_file(Path("does-not-exist.txt"), COMPONENTS[0])


class LegacyArchiveTests(unittest.TestCase):
    """Checks against the real archived repository data."""

    def test_archive_parses_completely(self) -> None:
        legacy_root = Path(__file__).resolve().parent.parent / "data" / "legacy"
        records = parse_all(legacy_root)
        self.assertEqual(len(records), 1964)
        self.assertEqual(len({r.name for r in records}), 1930)
        self.assertEqual(sum(1 for r in records if not r.description), 221)
        for component in COMPONENTS:
            path = legacy_root.joinpath(*component.legacy_path.split("/"))
            self.assertTrue(path.is_file(), component.legacy_path)
        self.assertEqual(len(COMPONENTS), 17)
        # Every record belongs to a known component.
        for record in records:
            self.assertIn(record.component_id, COMPONENT_BY_ID)


if __name__ == "__main__":
    unittest.main()
