"""Which known issues a rerun of the checks can judge (decision 057): one a clean check of its own tool covers, and a
clone by the two files it joins. tests/test_gate.py runs `broom known --prune` end to end."""

from __future__ import annotations

import unittest
from pathlib import Path

from support import BroomCase

from broom.unraised import clone_pair, covered


class UnraisedTest(BroomCase):
    def test_only_a_clean_check_of_the_issues_own_tool_over_its_file_judges_it(self) -> None:
        clean = [(Path("/r/web"), {"oxlint"}), (Path("/r"), {"golangci-lint", "go vet"})]
        self.assertTrue(covered(Path("/r/web/a.ts"), "oxlint", clean))
        self.assertFalse(covered(Path("/r/web/a.ts"), "tsc", clean), "no tsc ran without a note")
        self.assertFalse(covered(Path("/r/api/a.ts"), "oxlint", clean), "that oxlint covers another folder")
        self.assertTrue(covered(Path("/r/cmd/main.go"), "go vet", clean), "the Go check runs go vet too")

    def test_a_known_clone_is_read_as_the_two_files_it_joins(self) -> None:
        r = self.repo({"src/a.ts": "export const a = 1;\n"}).resolve()
        e = {"file": str(r / "src/a.ts"), "rule": "duplicate_lines",
             "msg": "15 lines repeat src/b c.ts:8 (over 10; new)"}
        self.assertEqual(clone_pair(r, e), frozenset({"src/a.ts", "src/b c.ts"}), "a path with a space too")
        self.assertIsNone(clone_pair(r, {**e, "rule": "function_lines"}), "only a clone joins two files")


if __name__ == "__main__":
    unittest.main()
