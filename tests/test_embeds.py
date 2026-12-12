"""A file a Go or Rust program reads into itself is used: what `//go:embed`, `include_str!` and `include_bytes!` name
in code outside tests is no dead code, nor is what it imports. Sample code is a list of lines, so that none of it
stands in this file as code of its own."""

from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path

from support import BroomCase

from broom.embeds import directive_patterns, embedded, pattern_files
from broom.maintained import Maintained

JS = "console.log(1);\n"
TOOLS = shutil.which("jscpd") and shutil.which("ast-grep")


def lines(*code: str) -> str:
    return "\n".join(code) + "\n"


class DirectiveTest(BroomCase):
    def test_patterns_split_on_space_and_quotes_hold_spaces(self) -> None:
        self.assertEqual(directive_patterns("//go:embed a.js  b/*.js\tall:c"), ["a.js", "b/*.js", "all:c"])
        self.assertEqual(directive_patterns('//go:embed "two words.js" `back quoted.js` d'),
                         ["two words.js", "back quoted.js", "d"])
        self.assertEqual(directive_patterns('//go:embed "esc\\x61ped.js"'), ["escaped.js"])

    def test_a_pattern_quoted_wrongly_ends_the_list(self) -> None:
        self.assertEqual(directive_patterns('//go:embed a "open'), ["a"])
        self.assertEqual(directive_patterns('//go:embed a "b"c'), ["a"], "a quote must end at a space")
        self.assertEqual(directive_patterns("//go:embed `open"), [])


class PatternTest(BroomCase):
    def tree(self) -> Path:
        files = ["web/a.js", "web/.hidden.js", "web/_draft.js", "web/sub/b.js", "web/_parts/c.js", "web/.git/d.js",
                 "web/mod/go.mod", "web/mod/e.js", "web/f.css", "solo.js", "two words.js"]
        for rel in files:
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.tmp / rel).write_text(JS)
        return self.tmp

    def names(self, pattern: str) -> list:
        pkg = self.tree()
        return sorted(p.relative_to(pkg).as_posix() for p in pattern_files(pkg, pattern, set()))

    def test_a_file_is_itself(self) -> None:
        self.assertEqual(self.names("solo.js"), ["solo.js"])
        self.assertEqual(self.names("two words.js"), ["two words.js"])
        self.assertEqual(self.names("web/.hidden.js"), ["web/.hidden.js"], "a name given in full is embedded")

    def test_a_folder_is_its_files_but_hidden_ones_other_modules_and_version_control(self) -> None:
        self.assertEqual(self.names("web"), ["web/a.js", "web/f.css", "web/sub/b.js"])

    def test_all_keeps_the_names_that_start_with_a_dot_or_an_underscore(self) -> None:
        self.assertEqual(self.names("all:web"), ["web/.hidden.js", "web/_draft.js", "web/_parts/c.js", "web/a.js",
                                                 "web/f.css", "web/sub/b.js"])

    def test_a_wildcard_matches_within_one_element_leading_dot_included(self) -> None:
        self.assertEqual(self.names("web/*.js"), ["web/.hidden.js", "web/_draft.js", "web/a.js"])
        self.assertEqual(self.names("*/a.js"), ["web/a.js"])
        self.assertEqual(self.names("web/[^a]*.js"), ["web/.hidden.js", "web/_draft.js"])
        self.assertEqual(self.names("web/?.js"), ["web/a.js"])

    def test_a_pattern_go_refuses_names_nothing(self) -> None:
        for bad in ("../solo.js", "./solo.js", "web/", "", "."):
            self.assertEqual(self.names(bad), [], bad)


@unittest.skipUnless(shutil.which("ast-grep"), "ast-grep missing")
class EmbeddedTest(BroomCase):
    def test_directives_and_includes_outside_tests_name_the_code_files(self) -> None:
        go = lines("package main", "", 'import "embed"', "", "// the page", "//", "//go:embed web",
                   "//go:embed one.js \"two.js\"", "var page embed.FS", "",
                   'var fake = "//go:embed fake.js"', "/* //go:embed block.js */", "", "func main() {}")
        rust = lines('const A: &str = include_str!("../ui/app.js");', 'static B: &[u8] = std::include_bytes!(r"b.py");',
                     'const C: &str = include_str!(concat!(env!("OUT_DIR"), "/gen.js"));',
                     "#[cfg(test)]", "mod tests {", '    const T: &str = include_str!("t.js");', "}")
        test = lines("package main", "", 'import _ "embed"', "", "//go:embed only_tests.js", "var s string")
        r = self.repo({"main.go": go, "main_test.go": test, "web/w.js": JS, "web/style.css": "a {}\n", "one.js": JS,
                       "two.js": JS, "fake.js": JS, "block.js": JS, "only_tests.js": JS, "src/main.rs": rust,
                       "ui/app.js": JS, "src/b.py": "x = 1\n", "src/t.js": JS, "vendor/v.go": go})
        notes: list = []
        keep = Maintained(r)
        self.assertEqual(embedded(r, keep, keep.dead_code_skips(), notes),
                         ["one.js", "src/b.py", "two.js", "ui/app.js", "web/w.js"])
        self.assertEqual(notes, [])


@unittest.skipUnless(TOOLS, "jscpd or ast-grep missing")
class DeadCodeTest(BroomCase):
    def test_an_embedded_file_and_what_it_imports_are_used_and_the_rest_is_still_dead(self) -> None:
        go = lines("package main", "", 'import "embed"', "", "//go:embed one.js all:dir static/*.js two.mjs",
                   "var files embed.FS", "", "func main() {}")
        r = self.repo({"main.go": go, "one.js": JS, "two.mjs": JS, "dir/_x.js": JS, "dir/deep/y.js": JS,
                       "static/s.js": "import { h } from './helper.js';\nconsole.log(h);\n",
                       "static/helper.js": "export const h = 1;\n", "lost.js": JS,
                       "lib.rs": lines('pub const UI: &str = include_str!("ui.js");'), "ui.js": JS})
        out = self.cli(r, "smells", "--only", "dead_code", "--json")
        self.assertEqual(out.returncode, 0, out.stderr)
        dead = [(s["file"], s["text"]) for s in json.loads(out.stdout)["smells"]]
        self.assertEqual(dead, [("lost.js", "this file is never used outside tests")])


if __name__ == "__main__":
    unittest.main()
