"""Tests for pure-Python cross-os-lint rules, discovery, and CLI."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from cross_os_lint.discover import discover_paths
from cross_os_lint.rules import lint_paths


class TestCrossOsLintPy(unittest.TestCase):
    def test_detects_case_collisions_and_windows_rules(self) -> None:
        result = lint_paths(
            [
                "Src/User.py",
                "src/user.py",
                "src/User.py",
                "con.txt",
                "dir/bad:file.txt",
                "trailing./ok.txt",
                "a" * 260,
                "ok/" + "x" * 210,
            ],
            strict=True,
        )
        rules = {issue.rule for issue in result.issues}
        self.assertIn("case-collision", rules)
        self.assertIn("windows-reserved-name", rules)
        self.assertIn("windows-illegal-char", rules)
        self.assertIn("trailing-dot-or-space", rules)
        self.assertIn("segment-too-long", rules)
        self.assertIn("max-path-length", rules)
        self.assertFalse(result.ok)

    def test_ignore_glob_and_non_strict_warning(self) -> None:
        long_path = "docs/" + ("nested/" * 30) + "guide.md"
        res_warn = lint_paths([long_path], max_path_length=80, strict=False)
        self.assertTrue(res_warn.ok)
        self.assertEqual(res_warn.warnings, 1)

        res_ignored = lint_paths([long_path], max_path_length=80, ignore=["docs/**"])
        self.assertEqual(res_ignored.files_checked, 0)
        self.assertEqual(res_ignored.warnings, 0)

    def test_refuses_traversal_outside_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                discover_paths(Path(tmp), targets=["../outside"], use_git=False)

    def test_cli_json_output_and_exit_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "valid_file.py").write_text("print('ok')\n", encoding="utf-8")
            env = {**os.environ, "PYTHONPATH": str(SRC_DIR)}
            res = subprocess.run(
                [sys.executable, "-m", "cross_os_lint", "--cwd", str(root), "--no-git", "--strict", "--format", "json"],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            payload = json.loads(res.stdout)
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["filesChecked"], 1)


if __name__ == "__main__":
    unittest.main()
