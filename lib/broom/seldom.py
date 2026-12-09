"""Rules seldom fixed in a repo (F9.4, decision 059). broom tells and never acts: a rule whose blocks in a repo were
seldom fixed is named to Claude when it blocks there, and to the user in `broom report`. Whether it is noise in that
repo, and whether to turn it off, is the user's to say.

A rule is counted by its blocks, the checks it stopped, not by its findings: one answer of the user ends many findings
at once. Of a rule's last WINDOW blocks in a repo, at least LEAST must be there, and at most a SHARE of them may have
had a finding fixed later. A type or build error never reads as seldom fixed, and neither does a severe smell's block
in a message: no setting makes a broken build or a smell past its hard limit noise."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, Iterable, List, Set, Tuple

from . import ledger
from .findings import Issue

WINDOW = 20  # the last blocks of a rule in a repo it is judged by: a count, never a time (design 10)
LEAST = 5  # blocks before a rule can read as seldom fixed
SHARE = 0.25  # at most this share of them had a finding fixed later
HARD_TOOLS = {"tsc", "go vet", "swift build"}  # their findings are type and build errors
HARD_RULES = {"typecheck"}  # golangci-lint's type errors
SHOWN = 3  # the rules one block message names at most

Rule = Tuple[str, str]  # (rule, tool)


def hard(row: dict) -> bool:
    """Whether a block line is of a type or build error."""
    return row.get("tool") in HARD_TOOLS or row.get("rule") in HARD_RULES


def seldom_fixed(rows: Iterable[dict]) -> Dict[Rule, Tuple[int, int]]:
    """Of the ledger `rows` of one repo, the rules seldom fixed there, each with its blocks and those of them that had
    a finding fixed later, over its last WINDOW blocks. A block is the lines one check wrote: the same hook, in the
    same second."""
    blocks: Dict[Rule, Dict[Tuple[str, int], Set[str]]] = defaultdict(dict)
    fixed: Set[str] = set()
    for r in sorted((r for r in rows if isinstance(r.get("t"), (int, float)) and r.get("key")), key=lambda r: r["t"]):
        if r.get("event") == "fix":
            fixed.add(str(r["key"]))
        elif r.get("event") == "block" and not hard(r):
            rule = (str(r.get("rule")), str(r.get("tool")))
            blocks[rule].setdefault((str(r.get("where")), int(r["t"])), set()).add(str(r["key"]))
    out: Dict[Rule, Tuple[int, int]] = {}
    for rule, by_block in blocks.items():
        last = list(by_block.values())[-WINDOW:]
        good = sum(1 for keys in last if keys & fixed)
        if len(last) >= LEAST and good <= SHARE * len(last):
            out[rule] = (len(last), good)
    return out


def seldom_by_repo(rows: Iterable[dict]) -> List[dict]:
    """The rules seldom fixed in each repo of the ledger `rows`, for `broom report`."""
    by_repo: Dict[str, List[dict]] = defaultdict(list)
    for r in rows:
        by_repo[str(r.get("repo"))].append(r)
    return [{"repo": repo, "rule": rule, "tool": tool, "blocks": n, "fixed_blocks": good}
            for repo, mine in sorted(by_repo.items()) for (rule, tool), (n, good) in sorted(seldom_fixed(mine).items())]


def seldom_lines(blocking: List[Issue]) -> List[str]:
    """What a block tells Claude of its rules that are seldom fixed in their repo: the numbers, and that turning one
    off is the user's to say. The ledger is read only for the repos of the block's hints."""
    wanted: Dict[str, Set[Rule]] = defaultdict(set)
    for i in blocking:
        if not (i.hard or i.severe):
            wanted[ledger.locate(i.file)[0]].add((i.rule, i.tool))
    out: List[str] = []
    for repo, rules in sorted(wanted.items()):
        found = seldom_fixed(ledger.rows_of(repo))
        out += [f"{rule} ({tool}) had a fix in {good} of its last {n} blocks in this repo. If it is noise here, fix or "
                "accept this one, and ask the user whether to turn the rule off: that is theirs to say."
                for (rule, tool), (n, good) in sorted(found.items()) if (rule, tool) in rules]
    return out[:SHOWN]
