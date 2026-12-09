"""A repeated block is counted in code lines (decision 039), as every length is, and an import declaration is none of
them (decision 056)."""

from __future__ import annotations

import shutil
import unittest

from support import BroomCase

from broom.clones import find_clones
from broom.smells import find_smells


class CloneLinesTest(BroomCase):
    @unittest.skipUnless(shutil.which("jscpd"), "jscpd missing")
    def test_a_copy_counts_the_code_lines_of_its_span_not_its_comments_and_blanks(self) -> None:
        notes = "".join(f"    # note {i} on the thing\n\n" for i in range(25))  # 50 lines, no code
        body = "".join(f"    x += {i}\n" for i in range(4))
        r = self.repo({"a.py": f"def one(x):\n{notes}{body}    return x\n"})
        (r / "b.py").write_text(f"def two(x):\n{notes}{body}    return x\n")
        found, _ = find_smells(r, [r / "b.py"], "HEAD")
        self.assertEqual([s for s in found if s.metric == "duplicate_lines"], [], "6 code lines in 56 lines")
        longer = "".join(f"    x += {i}\n" for i in range(12))
        (r / "c.py").write_text(f"def three(x):\n{notes}{longer}    return x\n")
        (r / "d.py").write_text(f"def four(x):\n{notes}{longer}    return x\n")
        found, _ = find_smells(r, [r / "d.py"], "HEAD")
        self.assertEqual([(s.level, s.value) for s in found if s.metric == "duplicate_lines"], [("hint", 14)],
                         "14 code lines in 64 lines")

    @unittest.skipUnless(shutil.which("jscpd") and shutil.which("ast-grep"), "jscpd or ast-grep missing")
    def test_modules_that_import_the_same_helpers_repeat_no_line(self) -> None:
        names = "".join(f"  helper{i},\n" for i in range(30))
        head = f'import {{ a, b }} from "./c.ts";\nimport {{\n{names}}} from "./turns.ts";\n'  # 33 lines
        r = self.repo({"one.ts": f"{head}export function one(): number {{\n  return 1;\n}}\n"})
        (r / "two.ts").write_text(f"{head}const two = 2;\nexport default two;\n")
        clones = find_clones(r, None, 10, [], [])
        self.assertEqual([(c.lines, c.other_lines) for c in clones], [(0, 0)], "jscpd sees 33 lines; none counts")
        body = "".join(f"  y += {i};\n" for i in range(10))
        same = f"{head}export function f(x: number): number {{\n  let y = x;\n{body}  return y;\n}}\n"
        (r / "three.ts").write_text(same)
        (r / "four.ts").write_text(same)
        found, _ = find_smells(r, [r / "four.ts"], "HEAD")
        self.assertEqual([(s.level, s.value) for s in found if s.metric == "duplicate_lines"], [("hint", 14)],
                         "the 14 lines of the function, not the 47 with its imports")

    @unittest.skipUnless(shutil.which("jscpd"), "jscpd missing")
    def test_a_worktree_inside_the_repo_is_no_copy_of_it(self) -> None:
        body = "".join(f"    x += {i}\n" for i in range(40))
        r = self.repo({"a.py": f"def one(x):\n{body}    return x\n"})
        self.sh(r, "git", "worktree", "add", "-q", "wt-inside", "-b", "wt-inside")
        (r / "b.py").write_text(f"def two(x):\n{body}    return x\n")
        pairs = {tuple(sorted((c.rel, c.other))) for c in find_clones(r, None, 10, [], [])}
        self.assertEqual(pairs, {("a.py", "b.py")}, "the worktree's a.py is a.py, not a copy of it")

if __name__ == "__main__":
    unittest.main()
