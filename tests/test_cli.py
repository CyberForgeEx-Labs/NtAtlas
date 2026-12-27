"""Smoke tests for the command-line interface."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from ntatlas.cli import main


def run_cli(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_stats_json(self) -> None:
        code, out, _ = run_cli("stats", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["stats"]["unique_apis"], 1930)
        self.assertEqual(len(data["modules"]), 10)

    def test_validate(self) -> None:
        code, out, _ = run_cli("validate")
        self.assertEqual(code, 0)
        self.assertIn("OK:", out)

    def test_search_json_and_filters(self) -> None:
        code, out, _ = run_cli("search", "NtCreateSectionEx", "--json")
        self.assertEqual(code, 0)
        results = json.loads(out)
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["duplicate"])

        code, out, _ = run_cli("search", "--module", "ntdll", "--category", "registry", "--json")
        self.assertEqual(code, 0)
        results = json.loads(out)
        self.assertTrue(results)
        self.assertTrue(all(r["module"] == "ntdll" for r in results))

        code, _, _ = run_cli("search", "definitely-no-such-symbol-xyz")
        self.assertEqual(code, 1)

    def test_show_exact_and_prefix(self) -> None:
        code, out, _ = run_cli("show", "NtCreateSectionEx")
        self.assertEqual(code, 0)
        self.assertIn("ntdll/file-system line 80", out)

        code, out, _ = run_cli("show", "NtCreateFileEx")
        self.assertEqual(code, 0)
        self.assertIn("NtCreateFileEx", out)

        code, _, err = run_cli("show", "NoSuchApiName")
        self.assertEqual(code, 1)
        self.assertIn("not found", err)

    def test_list_commands(self) -> None:
        code, out, _ = run_cli("list-modules")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().splitlines()), 10)

        code, out, _ = run_cli("list-components", "--module", "ntdll")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().splitlines()), 5)

        code, _, err = run_cli("list-components", "--module", "nope")
        self.assertEqual(code, 2)
        self.assertIn("unknown module", err)

    def test_verify_against_committed_snapshot(self) -> None:
        code, out, _ = run_cli("verify", "--json")
        self.assertEqual(code, 0)
        report = json.loads(out)
        self.assertEqual(report["totals"]["curated_unique"], 1930)
        self.assertGreater(report["totals"]["exported_unique"], 0)
        self.assertEqual(
            report["totals"]["exported_unique"] + report["totals"]["not_exported_unique"],
            1930,
        )


if __name__ == "__main__":
    unittest.main()
