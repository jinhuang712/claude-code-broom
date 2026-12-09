# F9: Record

```
F9: Record
├── F9.1: Ledger — every block, fix, pass and skip leaves a line
├── F9.2: Turn summary — the user sees what was let through
├── F9.3: Report — what broom stopped, what was fixed and what passed
├── F9.4: Rules seldom fixed — told to Claude and the user, never turned off by broom
└── F9.5: /broom:status — how broom stands in a repo, set up on one yes
```

The record says what broom did with each finding. The user ends up knowing whether broom works: how much it stopped, how much of that was fixed and what went through with which reason.

- **Stance**: [Say what happened](../PHILOSOPHY.md#what-happens-to-what-was-skipped)

---

## F9.1: Ledger

Every block, fix, pass and skip is written as one line: when, which repo, which rule, which file and how it ended. Each repo keeps its record in the `.broom/` of its main checkout, which git ignores, and its linked worktrees write there too. A repo moved to another folder keeps it, and a deleted one takes it along.

A finding counts as fixed when it was blocked and is gone from a later check that covered its file with its tool. A commit of other files fixes nothing, and neither does a run where the tool was skipped.

The ledger also notes how many seconds each check took, and each time a hook failed and let the action through. It keeps at most 2 MB per repo, the newest lines, and each line holds the version of broom that wrote it.

3 gaps:

- A repo whose `.broom/` git tracks, or whose root can't be written, keeps its record in the data directory under a name made from its path, so moving it loses the record.
- A linked worktree outside the main checkout is named by its absolute path in the repo's records.
- The old shared files keep the records of repos that are gone, since only a repo still on disk moves its own out.

- **How it works**: [Record](../specs/record.md)
- **Why**: [053: What broom finds in a repo lives in the repo's `.broom/`](../specs/decisions/053-findings-live-in-the-repo.md)

---

## F9.2: Turn summary

When a turn let something through, the user sees one line at its end, such as `broom let 3 through this turn: 2 bool_params (gave-up), 1 function_lines (accepted: <why>)`. A turn that let nothing through says nothing more than before.

2 gaps:

- With `check_on` at `commit`, no summary is shown.
- What git's own pre-commit hook let through is recorded and not shown.

- **How it works**: [Record](../specs/record.md)

---

## F9.3: Report

`broom report` prints the record of a repo over a period: findings blocked, fixed and let through with the fix rate, then the same per rule, the skips by tool and the seconds a check takes at a commit and at a turn's end. It covers the whole record of this repo unless told otherwise. `--since` starts it at a version of broom, such as the one a rule changed in.

`--all` covers every repo but those in a temporary folder, where only a test or a trial puts one, and says how many it left out.

A finding counts once, however often it was blocked, and only once broom blocked it: the fix rate says what Claude did with what it was shown. A finding that ended with no block in the period, such as one an older broom blocked without a block line, is counted apart on one line, outside the rate. A finding put to the user and not yet fixed or accepted stays among the open ones, marked as asked, and counts against its rule's fix rate, since the code still holds it.

1 gap:

- Nits told without a block are recorded and not shown.

- **Commands**: [broom report](../CLI.md#broom-report)
- **How it works**: [Record](../specs/record.md)
- **Why**:
  - [043: A question that nothing ended counts against its rule](../specs/decisions/043-asked-findings-count-against-the-rate.md)
  - [058: The fix rate counts only what broom blocked](../specs/decisions/058-the-fix-rate-counts-what-broom-blocked.md)

---

## F9.4: Rules seldom fixed

A rule whose blocks in a repo were seldom fixed is told, and broom changes nothing about it. Of the rule's last 20 blocks in the repo, at least 5 are there and a quarter at most had a finding fixed later. A block counts once however many findings it held, since one answer can end them all.

When such a rule blocks there, the block names its numbers to Claude and says that turning the rule off is the user's to say. Claude fixes or accepts the finding as before, and asks the user about the rule. `broom report` lists the rules seldom fixed in each repo.

A type or build error never reads as seldom fixed, and a smell past its hard limit names no numbers.

- **Stance**: [Who loosens a rule?](../PHILOSOPHY.md#who-loosens-a-rule)
- **Design**: [6. A finding ends fixed or with a reason the user sees](../DESIGNS.md#6-a-finding-ends-fixed-or-with-a-reason-the-user-sees)
- **Commands**: [broom report](../CLI.md#broom-report)
- **Why**: [059: A rule seldom fixed is told, never tiered](../specs/decisions/059-a-rule-seldom-fixed-is-told-never-tiered.md)

---

## F9.5: /broom:status

`/broom:status` tells the user how broom stands in a repo and gets it ready, in one command. It is about broom: how the code is doing is `/broom:scan`'s. The user types no `broom` command.

It goes in 4 steps:

1. It looks at what the repo lacks: tools, configs and git's hook.
2. When something is missing, it says what it would install and add, and asks one question: all of it, let me pick, or not now.
3. It reads the record: the checks that run, what broom stopped, fixed and let through, and the findings accepted with their reasons.
4. It sums up what protects the repo and what broom did, with up to three next steps.

It runs no linter and measures no code. It starts no scan and changes no setting: those wait for the user's go-ahead. A repo new to broom has no history yet, and the summary says so. A number of days given after the command replaces the 7.

- **Stance**: [Ask, don't assume](../PHILOSOPHY.md#who-decides-what-is-installed-or-changed)
- **Design**: [7. Nothing is installed or set without a yes](../DESIGNS.md#7-nothing-is-installed-or-set-without-a-yes)
- **Commands**:
  - [broom doctor](../CLI.md#broom-doctor)
  - [broom report](../CLI.md#broom-report)
  - [broom known](../CLI.md#broom-known)
- **Why**: [035: Three commands, and a cleanup that is none](../specs/decisions/035-three-commands.md)

**Stories** (1):

- A user about to work in a complex repo runs it once to get the repo ready, and again after some work to see what broom stopped.
