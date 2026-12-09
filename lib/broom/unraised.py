"""Known issues that no check raises any more (decision 057). A known issue's key holds the text of its line, so one
whose code changed hides nothing (gate.changed_code). One whose code stands can hide nothing too: a rule a later broom
dropped, or a type error a change in another file ended. `broom known --prune` runs the checks again on the files of
the known issues left, and drops those that a check judged and didn't raise.

Only a check that ran without a note judges: a tool that is missing, failed or ran out of time raises nothing and so
tells nothing. A smell's message holds what it was compared with (new, or was N), so the smells are measured as a
commit check measures them (since HEAD) and as `broom smells` does (the files whole, each line of its own). A
repeated block is raised on one side only, and which one hangs on the files measured, so a known one stays while a
clone of the same two files is raised."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, Optional, Set, Tuple

from .checks import plan, where_of
from .gate import checkout_path, issue_key, key_of, line_texts
from .gitutil import git_root
from .hotspots import lines_of, standing_issue
from .smells import find_smells

SMELLS = "smells"  # the tool a known smell is recorded under
CHECK_TOOLS = {"go": {"golangci-lint", "go vet"}, "swiftlint-default": {"swiftlint"}, "swift-build": {"swift build"}}
CLONE = re.compile(r"^\d+ lines repeat (.+):\d+ \(")  # a duplicate_lines message (smell.DESCRIBE), up to its bar
Pair = FrozenSet[str]  # the two files of a clone, relative to their repo
Judged = Tuple[Set[str], List[str]]  # the keys judged and not raised, and the notes of the checks that couldn't judge


def file_of(e: dict) -> Path:
    """The file of the known issue `e`, as the main checkout names it."""
    return checkout_path(Path(str(e.get("file") or "")))


def in_checkout(key: str, e: dict) -> bool:
    """Whether a line of its file in the main checkout gives the known issue `e` (`key`): the checks run again there,
    so one whose line only a linked worktree holds waits for its work to land."""
    f = file_of(e)
    texts = line_texts([f]) | (set() if e.get("line") else {""})  # a finding of the whole file has no line
    parts = (f, str(e.get("tool", "")), str(e.get("rule", "")), str(e.get("msg", "")))
    return key in {key_of(*parts, t) for t in texts}


def unraised(entries: Dict[str, dict]) -> Judged:
    """Of `entries` (known issues whose code stands), the keys a check judged and didn't raise, and the notes of the
    checks that couldn't judge. An entry from before broom stored a file is left alone."""
    judged = {k: e for k, e in entries.items() if e.get("file") and in_checkout(k, e)}
    lint = {k: e for k, e in judged.items() if e.get("tool") != SMELLS}
    gone, notes = lint_unraised(lint)
    more, said = smell_unraised({k: e for k, e in judged.items() if k not in lint})
    return gone | more, notes + said


def lint_unraised(entries: Dict[str, dict]) -> Judged:
    """Of `entries` (known issues of linters and type checkers), those that a check of their tool covering their
    file ran without a note and didn't raise."""
    files = sorted({file_of(e) for e in entries.values()})
    every = plan(files) if files else []
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda check: check[1](), every))
    clean: List[Tuple[Path, Set[str]]] = []  # the folder and tools of each check that ran without a note
    raised: Set[str] = set()
    notes: List[str] = []
    for (key, _), (found, msgs) in zip(every, results):
        raised |= {issue_key(i) for i in found}
        notes += msgs
        if not msgs:
            where = where_of(key)
            tool = key.partition(":")[0]
            clean.append((where if where.is_dir() else where.parent, CHECK_TOOLS.get(tool, {tool})))
    return {k for k, e in entries.items() if k not in raised and covered(file_of(e), str(e.get("tool")), clean)}, notes


def covered(f: Path, tool: str, clean: Iterable[Tuple[Path, Set[str]]]) -> bool:
    """Whether a check of `tool` that ran without a note (`clean`) covers the file `f`."""
    return any(tool in tools and (folder == f or folder in f.parents) for folder, tools in clean)


def smell_unraised(entries: Dict[str, dict]) -> Judged:
    """Of `entries` (known smells), those their repo's smells, measured since HEAD and whole without a note, don't
    raise."""
    by_repo: Dict[Path, Dict[str, dict]] = {}
    for k, e in entries.items():
        root = git_root(file_of(e).parent)
        if root is not None:
            by_repo.setdefault(root, {})[k] = e
    gone: Set[str] = set()
    notes: List[str] = []
    for root, mine in by_repo.items():
        raised, pairs, said = smells_raised(root, sorted({file_of(e) for e in mine.values()}))
        notes += said
        if not said:
            gone |= {k for k, e in mine.items() if k not in raised and clone_pair(root, e) not in pairs}
    return gone, notes


def smells_raised(root: Path, files: List[Path]) -> Tuple[Set[str], Set[Pair], List[str]]:
    """The keys of the smells in `files` of the repo `root`, as a commit check raises them (since HEAD) and as the
    store keys a standing one (each of its lines); the pairs of files their clones join; and the notes of the two
    measures."""
    keys: Set[str] = set()
    pairs: Set[Pair] = set()
    notes: List[str] = []
    for base in ("HEAD", None):
        found, said = find_smells(root, files, base)
        notes += said
        keys |= {issue_key(s.issue()) for s in found}
        keys |= {issue_key(standing_issue(s, n)) for s in found for n in lines_of(s)}
        pairs |= {frozenset({s.file.relative_to(root).as_posix(), s.key.rpartition(":")[0]})
                  for s in found if s.metric == "duplicate_lines"}
    return keys, pairs, notes


def clone_pair(root: Path, e: dict) -> Optional[Pair]:
    """The two files the known clone `e` joins, read from its message; None for a known issue of another kind."""
    m = CLONE.match(str(e.get("msg", ""))) if e.get("rule") == "duplicate_lines" else None
    return frozenset({file_of(e).relative_to(root).as_posix(), m.group(1)}) if m else None
