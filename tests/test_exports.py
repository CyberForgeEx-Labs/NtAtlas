"""Tests for the PE export reader and verification logic."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ntatlas.exports import (
    PEFormatError,
    build_export_snapshot,
    read_pe_exports,
    verify_catalog,
)

from tests.helpers import make_synthetic_pe


class PEExportReaderTests(unittest.TestCase):
    def _write(self, data: bytes) -> Path:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".dll")
        tmp.write(data)
        tmp.close()
        self.addCleanup(lambda: Path(tmp.name).unlink(missing_ok=True))
        return Path(tmp.name)

    def test_reads_named_exports_pe64(self) -> None:
        path = self._write(make_synthetic_pe(["Zeta", "Alpha", "Beta"]))
        info = read_pe_exports(path)
        self.assertEqual(info.exports, ["Alpha", "Beta", "Zeta"])
        self.assertEqual(info.machine, "x64")

    def test_reads_named_exports_pe32(self) -> None:
        path = self._write(make_synthetic_pe(["Foo", "Bar"], magic=0x10B))
        info = read_pe_exports(path)
        self.assertEqual(info.exports, ["Bar", "Foo"])

    def test_rejects_non_pe(self) -> None:
        path = self._write(b"not a pe file at all")
        with self.assertRaises(PEFormatError):
            read_pe_exports(path)

    def test_rejects_truncated_pe(self) -> None:
        path = self._write(b"MZ" + b"\0" * 10)
        with self.assertRaises(PEFormatError):
            read_pe_exports(path)

    def test_snapshot_and_verify(self) -> None:
        directory = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: [f.unlink(missing_ok=True) for f in directory.iterdir()] or directory.rmdir())
        (directory / "test.dll").write_bytes(
            make_synthetic_pe(["NtAlpha", "NtBeta", "Other"])
        )

        catalog = {
            "apis": [
                {"name": "NtAlpha", "module": "mod", "occurrences": [{"component": "mod/c"}]},
                {"name": "NtBeta", "module": "mod", "occurrences": [{"component": "mod/c"}]},
                {"name": "NtMissing", "module": "mod", "occurrences": [{"component": "mod/c"}]},
                {"name": "NtAlpha", "module": "absent", "occurrences": [{"component": "absent/c"}]},
            ],
            "modules": [
                {"id": "mod", "library": "test.dll", "verification_libraries": ["test.dll"]},
                {"id": "absent", "library": "missing.dll", "verification_libraries": ["missing.dll"]},
            ],
        }
        snapshot = build_export_snapshot(["test.dll", "missing.dll"], [directory])
        self.assertTrue(snapshot["libraries"][0]["found"])
        self.assertFalse(snapshot["libraries"][1]["found"])
        self.assertEqual(snapshot["libraries"][0]["exports"], ["NtAlpha", "NtBeta", "Other"])

        report = verify_catalog(catalog, snapshot)
        by_module = {m["module"]: m for m in report["modules"]}
        self.assertEqual(by_module["mod"]["exported"], 2)
        self.assertEqual(by_module["mod"]["not_exported"], 1)
        self.assertEqual(by_module["absent"]["missing_libraries"], ["missing.dll"])
        self.assertEqual(by_module["absent"]["exported"], 0)


if __name__ == "__main__":
    unittest.main()
