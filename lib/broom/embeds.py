"""The files a program reads into itself as it is built, which no JavaScript, TypeScript or Python code imports:
what Go's `//go:embed` and Rust's `include_str!` and `include_bytes!` name, in code outside tests. jscpd follows
imports alone, so it calls such a file dead, and every file that only such a file imports; broom gives it to jscpd as
an entry point instead.

The directives and the macros are read from the syntax tree (`go-embed.yml`, `rust-include.yml`), so one in a string
or a comment is never taken for one. A Go pattern is matched the way the go command matches it: from the folder of
the file it is in, one path element at a time. A folder it names embeds the files under it, except names that start
with `.` or `_` (kept under `all:`) and nested modules. A Rust path is read from the folder of its file. A path built
at compile time (`concat!`, `env!`) names no file broom can read, so it is left out.
"""

from __future__ import annotations

import ast
import fnmatch
import os
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Set, Tuple

from .gitutil import git
from .maintained import Maintained
from .reading import TOOL_TIMEOUT
from .rustmeasure import TEST_ITEM, TEST_PATH, spans
from .syntax import Match, Rules, inside, matches

RULES = Rules(only="^(go-embed|rust-include|rust-test-item)$")
# Words a source file holds before its tree is worth reading: a file without them embeds nothing.
MARKS = {".go": "go:embed", ".rs": "include_"}
# The files jscpd looks for dead code in: an entry point in any other language changes nothing.
CODE = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx", ".py")
DIRECTIVE = "//go:embed"
EVERYTHING = "all:"  # a Go pattern's prefix that keeps the names starting with `.` or `_`
HIDDEN = (".", "_")  # how the names start that a folder embeds only under `all:`
VCS_DIRS = {".bzr", ".git", ".hg", ".svn"}  # never embedded, even under `all:`
GLOB_META = "*?[\\"


def embedded(repo: Path, keep: Maintained, skip_dirs: List[str], notes: List[str]) -> List[str]:
    """The files of the repo, relative to it, that code outside tests embeds and jscpd reads: JavaScript, TypeScript
    and Python. Folders named in `skip_dirs` are never walked: jscpd leaves them out anyway."""
    texts = sources(repo, keep)
    found: Dict[str, List[Match]] = {}
    for m in matches(repo, sorted(texts), notes, TOOL_TIMEOUT, RULES):
        found.setdefault(m.file, []).append(m)
    files: Set[Path] = set()
    skip = set(skip_dirs)
    for rel, ms in found.items():
        if rel.endswith(".go"):
            files |= go_embeds(repo / rel, ms, skip)
        else:
            files |= rust_includes(repo / rel, ms)
    root = repo.resolve()
    out = (relative(f, root) for f in files if f.name.endswith(CODE))
    return sorted(rel for rel in out if rel)


def sources(repo: Path, keep: Maintained) -> Dict[str, str]:
    """The Go and Rust files of the repo outside tests whose text holds a mark of an embed, by path relative to it.
    git lists them, so what .gitignore leaves out is left out, as jscpd does."""
    listing = git(["ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.go", "*.rs"], repo)
    out = {}
    for rel in (listing or "").split("\0"):
        mark = MARKS.get(Path(rel).suffix)
        if not mark or not keep(rel) or rel.endswith("_test.go") or (rel.endswith(".rs") and TEST_PATH.search(rel)):
            continue
        try:
            text = (repo / rel).read_text(errors="replace")
        except OSError:
            continue
        if mark in text:
            out[rel] = text
    return out


def relative(path: Path, root: Path) -> Optional[str]:
    """`path` relative to `root` with `/` between its parts, or None outside it."""
    try:
        return Path(os.path.normpath(path)).relative_to(root).as_posix()
    except ValueError:
        return None


# ---------------------------------------------------------------- Go


def go_embeds(source: Path, found: List[Match], skip: Set[str]) -> Set[Path]:
    """The files the `//go:embed` directives among `found` in the Go file `source` embed."""
    pkg = source.resolve().parent
    out: Set[Path] = set()
    for m in found:
        if m.rule == "go-embed":
            for pattern in directive_patterns(m.caught.get("TEXT", "")):
                out |= pattern_files(pkg, pattern, skip)
    return out


def directive_patterns(comment: str) -> List[str]:
    """The patterns of one `//go:embed` comment (a token its tree isolated), as the go command splits them: on white
    space, a pattern in Go's double or back quotes holding spaces of its own. A pattern quoted wrongly fails the
    build, so it and those after it name nothing."""
    rest = comment[len(DIRECTIVE):] if comment.startswith(DIRECTIVE) else ""
    out = []
    while True:
        rest = rest.lstrip()
        if not rest:
            return out
        pattern, rest = next_pattern(rest)
        if pattern is None or (rest and not rest[0].isspace()):
            return out
        out.append(pattern)


def next_pattern(args: str) -> Tuple[Optional[str], str]:
    """The first pattern of a directive's arguments `args` and what follows it; None for a pattern quoted wrongly."""
    if args[0] == "`":
        end = args.find("`", 1)
        return (None, "") if end < 0 else (args[1:end], args[end + 1:])
    if args[0] == '"':
        i = 1
        while i < len(args) and args[i] != '"':
            i += 2 if args[i] == "\\" else 1
        return (unquote(args[:i + 1]), args[i + 1:]) if i < len(args) else (None, "")
    end = next((i for i, c in enumerate(args) if c.isspace()), len(args))
    return args[:end], args[end:]


def unquote(literal: str) -> Optional[str]:
    """The text of a double-quoted string token; None for one Python's escapes can't read (Go's and Rust's escapes
    are Python's for a path's characters)."""
    try:
        value = ast.literal_eval(literal)
    except (ValueError, SyntaxError):
        return None
    return value if isinstance(value, str) else None


def valid_pattern(glob: str) -> bool:
    """Whether the go command takes `glob`: a path of elements that are neither empty, `.` nor `..`."""
    return all(part not in ("", ".", "..") for part in glob.split("/"))


def pattern_files(pkg: Path, pattern: str, skip: Set[str]) -> Set[Path]:
    """The files one pattern of a directive in folder `pkg` embeds: each file it matches, and the files under each
    folder it matches."""
    everything = pattern.startswith(EVERYTHING)
    glob = pattern[len(EVERYTHING):] if everything else pattern
    hidden = () if everything else HIDDEN
    if not valid_pattern(glob):
        return set()
    out: Set[Path] = set()
    for hit in glob_paths(pkg, glob.split("/")):
        if hit.is_symlink():
            continue
        if hit.is_file():
            out.add(hit)
        elif hit.is_dir() and not (hit / "go.mod").exists():
            out |= set(folder_files(hit, hidden, skip))
    return out


def glob_paths(folder: Path, parts: List[str]) -> Iterator[Path]:
    """The paths under `folder` that the glob elements `parts` match, one element per level, as Go's `path.Match`
    does: `*` and `?` stay within an element and match a leading `.` too. A folder holding a go.mod is another
    module, never entered."""
    first, rest = parts[0], parts[1:]
    if any(c in first for c in GLOB_META):
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            return
        pattern = fnmatch_pattern(first)
        hits = [folder / name for name in names if fnmatch.fnmatchcase(name, pattern)]
    else:
        hits = [folder / first] if os.path.lexists(folder / first) else []
    for hit in hits:
        if not rest:
            yield hit
        elif hit.is_dir() and not hit.is_symlink() and not (hit / "go.mod").exists():
            yield from glob_paths(hit, rest)


def fnmatch_pattern(element: str) -> str:
    """One element of a Go glob in fnmatch's syntax: `[^…]` becomes `[!…]`, and `\\c` the character c itself."""
    out = []
    i, in_class = 0, False
    while i < len(element):
        c = element[i]
        if c == "\\" and i + 1 < len(element):
            literal = element[i + 1]
            out.append(literal if in_class or literal not in "*?[" else f"[{literal}]")
            i += 2
            continue
        if c == "[" and not in_class:
            in_class = True
            out.append("[")
            if element[i + 1:i + 2] == "^":
                out.append("!")
                i += 1
        else:
            in_class = in_class and c != "]"
            out.append(c)
        i += 1
    return "".join(out)


def folder_files(folder: Path, hidden: Tuple[str, ...], skip: Set[str]) -> Iterator[Path]:
    """The files a folder named by a Go pattern embeds: those under it at any depth but in a nested module, a
    version control folder, a folder in `skip`, or a name that starts with one of `hidden`."""
    for at, dirs, names in os.walk(folder):
        here = Path(at)
        dirs[:] = [d for d in dirs if embeddable(d, hidden) and d not in skip and not (here / d).is_symlink()
                   and not (here / d / "go.mod").exists()]
        yield from (here / n for n in names if embeddable(n, hidden) and not (here / n).is_symlink())


def embeddable(name: str, hidden: Tuple[str, ...]) -> bool:
    """Whether a file or folder named `name` inside a folder a Go pattern names is embedded."""
    return name not in VCS_DIRS and not name.startswith(hidden)


# ---------------------------------------------------------------- Rust


def rust_includes(source: Path, found: List[Match]) -> Set[Path]:
    """The files the `include_str!` and `include_bytes!` among `found` in the Rust file `source` read, outside its
    test code. A path is read from the file's own folder."""
    tests = spans(found, TEST_ITEM)
    folder = source.resolve().parent
    out = set()
    for m in found:
        path = rust_string(m.caught.get("TEXT", "")) if m.rule == "rust-include" else None
        if path and not inside(m.line, tests) and (folder / path).is_file():
            out.add(folder / path)
    return out


def rust_string(literal: str) -> Optional[str]:
    """The text of a Rust string token: a raw one (`r"…"`, `r#"…"#`) as it stands, a plain one with its escapes
    read."""
    if literal.startswith("r"):
        body = literal[1:].strip("#")
        quoted = body.startswith('"') and body.endswith('"') and body != '"'
        return body[1:-1] if quoted else None
    return unquote(literal)
