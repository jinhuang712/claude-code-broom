"""Rules seldom fixed in a repo (F9.4, decision 059): counted by the blocks they made, named to Claude when one blocks
and to the user in the report, and never turned off by broom."""

from __future__ import annotations

import json
import time
from pathlib import Path

from support import BroomCase, py_function

from broom import ledger
from broom.seldom import seldom_fixed


def block(t: float, key: str, rule: str = "debug_output", tool: str = "smells", where: str = "commit") -> dict:
    return {"t": t, "repo": "/r", "event": "block", "where": where, "key": key, "tool": tool, "rule": rule}


def fix(t: float, key: str) -> dict:
    return {"t": t, "repo": "/r", "event": "fix", "where": "commit", "key": key, "tool": "smells"}


class SeldomFixedTest(BroomCase):
    def test_a_rule_counts_by_its_blocks_and_reads_seldom_fixed_at_a_quarter_or_less(self) -> None:
        one_answer = [block(100.1, f"q{n}") for n in range(30)]  # one block of 30 findings, ended by one question
        self.assertEqual(seldom_fixed(one_answer), {}, "one block is one sign, however many findings it holds")
        rows = [block(200 + 10 * n, f"k{n}") for n in range(8)] + [fix(300, "k0"), fix(300, "k1")]
        self.assertEqual(seldom_fixed(rows), {("debug_output", "smells"): (8, 2)}, "2 of 8 is a quarter")
        self.assertEqual(seldom_fixed(rows + [fix(300, "k2")]), {}, "3 of 8 is more")
        self.assertEqual(seldom_fixed(rows[:4]), {}, "4 blocks are too few to tell")

    def test_only_the_last_twenty_blocks_count_and_a_type_error_never_does(self) -> None:
        early = [block(100 + n, f"e{n}") for n in range(10)] + [fix(150, f"e{n}") for n in range(10)]
        late = [block(200 + n, f"l{n}") for n in range(20)]
        self.assertEqual(seldom_fixed(early + late), {("debug_output", "smells"): (20, 0)}, "fixed long ago")
        hard = [block(100 + n, f"t{n}", "TS2305", "tsc") for n in range(6)]
        hard += [block(100 + n, f"g{n}", "typecheck", "golangci-lint") for n in range(6)]
        self.assertEqual(seldom_fixed(hard), {}, "no setting makes a broken build noise")

    def test_one_check_is_one_block_for_each_hook(self) -> None:
        rows = [block(100.2, "a"), block(100.7, "b"), block(100.5, "c", where="stop")]
        rows += [block(110 + n, f"k{n}") for n in range(3)]
        self.assertEqual(seldom_fixed(rows), {("debug_output", "smells"): (5, 0)}, "the commit's 2, the stop, 3 more")


class SeldomToldTest(BroomCase):
    def seed(self, r: Path, blocks: int) -> None:
        """`blocks` earlier commit checks of the repo, each blocked on function_lines and none of them fixed."""
        now = time.time() - 1000
        ledger.write([{"t": now + 10 * n, "repo": str(r), "event": "block", "where": "commit", "key": f"old{n}",
                       "tool": "smells", "rule": "function_lines", "file": "old.py"} for n in range(blocks)])

    def test_the_report_names_the_rule_and_its_blocks_and_changes_nothing(self) -> None:
        r = self.repo({"a.py": "x = 1\n"})
        self.seed(r, 6)
        data = json.loads(self.cli(r, "report", "--json").stdout)
        self.assertEqual(data["seldom"], [{"repo": str(r), "rule": "function_lines", "tool": "smells", "blocks": 6,
                                           "fixed_blocks": 0}])
        text = self.cli(r, "report").stdout
        self.assertIn(": function_lines (smells) had a fix in 0 of 6 blocks", text)
        self.assertFalse((r / ".broom.json").exists(), "broom turns nothing off")

    def test_a_block_of_such_a_rule_tells_claude_that_turning_it_off_is_the_users_call(self) -> None:
        r = self.repo({"a.py": "x = 1\n"})
        self.seed(r, 5)
        (r / "a.py").write_text(py_function("medium", 60))  # a hint: past the soft limit
        self.sh(r, "git", "add", "a.py")
        reason = self.denied(self.commit(r, "git commit -m x"))
        self.assertIn("function_lines (smells) had a fix in 0 of its last 6 blocks in this repo. If it is noise here, "
                      "fix or accept this one, and ask the user whether to turn the rule off: that is theirs to say.",
                      reason)
        (r / "a.py").write_text(py_function("huge", 120))  # severe: past the hard limit
        self.sh(r, "git", "add", "a.py")
        self.assertNotIn("had a fix in", self.denied(self.commit(r, "git commit -m x")),
                         "a smell past its hard limit is no noise")


if __name__ == "__main__":
    import unittest

    unittest.main()
