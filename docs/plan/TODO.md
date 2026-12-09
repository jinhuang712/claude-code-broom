# TODO

---

## ongoing

---

### [P1][DISCUSSION] What it takes for a second user to install broom and stay

- description:
  - Every number in the ledger and every end-to-end run comes from the author's machine. The repo had no star, no fork and no issue on 2026-11-20.
  - The user set the order that day: broom gets lighter first, then it finds a second user.
  - 3 points are open: which systems count while Linux and Windows are unsupported · where broom is announced · what "stay" means and how it is checked.
- created: 2026-11-20
- status: HALT
- found: the user, in the session of 2026-11-20
- blocks: the checkpoint that follows CP13
- next: settle the 3 points with the user once CP8 has its numbers

---

### [P2][DISCUSSION] Whether the limits come down now that a length counts code lines

- description:
  - Since 2026-11-24 a length leaves out comment lines and blank lines, and the limits stayed at 50 and 100 for a function and 400 and 1000 for a file.
  - Every length reads smaller, so the bar is looser by as much as a file holds comments and blank lines. broom's own `lib/` holds 9,227 code lines in 13,950 lines.
  - The user set that day that the limits are a decision of their own.
  - A test file's limits are twice the code's since that day, and since 2026-11-27 a test file past them is a nit, so they only decide when a test's length is told.
- created: 2026-11-24
- status: OPEN
- found: the user's change of 2026-11-24
- related: [039: A length counts code lines](../specs/decisions/039-code-lines.md)
- next: decide with the user, with the ledger's numbers for the length smells

---

### [P2][IDEA] Test helpers in the other languages

- description:
  - Since 2026-11-27 a Go test-helper package, a folder whose name ends in `test`, and pytest's `conftest.py` are test code.
  - Since that day TS/JS's `__mocks__/` and setup files are test code too. The others keep helpers by habit and not by a rule: TS/JS's `test-utils`, Swift's `TestSupport` targets, Rust's helper crates.
  - A Go package of fakes that only tests import, such as `fakeclock`, is code too. Telling it needs the module's import graph.
- created: 2026-11-27
- found: the change to Go's test-helper packages
- related: [045: A Go test-helper package is test code](../specs/decisions/045-test-helper-packages.md)

---

### [P2][IDEA] Rust's `use` and CSS's `@import` read as imports

- description:
  - broom reads the import declarations of Python, TS/JS, Go and Swift from their syntax trees. They count neither for a file's growth nor for a repeated block.
  - Rust's `use` and CSS's `@import` are read as code, so a long `use` block grows a file and lines up as a clone.
  - An ast-grep rule `rust-imports.yml` on `use_declaration` would cover Rust. `tests/test_imports.py` holds Rust's imports as none on purpose, so the change moves that test too.
- created: 2026-12-09
- found: the fix that left import declarations out of a repeated block
- related: [056: An import declaration is no line of a repeated block](../specs/decisions/056-an-import-is-no-repeated-line.md)

---

### [P2][IDEA] INSTALL says what to do when an install fails

- description:
  - INSTALL has no part for a failed install, and nobody has recorded what one shows.
  - Every install so far ran on the author's machine, so the first install by a stranger is where the cases come from.
- created: 2026-11-20
- found: the docs pass of 2026-11-20
- related: [What it takes for a second user to install broom and stay](#p1discussion-what-it-takes-for-a-second-user-to-install-broom-and-stay)

---

### [P2][IDEA] Dependencies that fell far behind

- description:
  - A package many major versions behind is rot the unused-package tools don't see.
  - Finding it asks a registry, so it would run only on request like the vulnerability lookup.
- created: 2026-11-17
- found: the look for missed rot at the end of CP5
- related: [030: Known vulnerabilities are looked up only on request](../specs/decisions/030-vulnerabilities-on-request.md)

---

### [P2][IDEA] Rules turned off in the project's lint config

- description: A lint config loses rules one at a time, and no change is at fault. A counter of the rules a config turns off would tell when it grew. Each linter writes that differently.
- created: 2026-11-17
- found: the look for missed rot at the end of CP5
- related: [F11.1: Counters](../features/F11-checkup.md#f111-counters)

---

### [P2][IDEA] A Python type check in the sweep

- description: Python has no type check at a commit or a turn's end, so a type error reaches Claude only through pyright as it edits. A project that configures mypy or pyright already says which checker it wants. Either would add seconds to each check.
- created: 2026-11-18
- found: a fresh session's commit on a public Python project that configures both, where the commit check ran ruff alone
- related: [F8.4: Python](../features/F8-languages.md#f84-python)

---

### [P2][IDEA] Tests that no runner collects

- description:
  - A test file outside every pattern the project's runner collects, a Rust test behind a feature that no build turns on, or a Swift test outside any test target, passes by never running.
  - broom counts it as a test and pairs code with it, so the code reads as tested.
  - Telling it needs each runner's own config: pytest's `testpaths`, a Jest or Vitest `include`, Cargo's features and SwiftPM's targets.
- created: 2026-11-20
- found: the look for missed rot at the end of CP10
- related: [F4.2.3: Untested file](../features/F4-smells.md#f423-untested-file)

---

### [P2][IDEA] Counts in docs that drift from the code

- description:
  - A doc or an image that says how many things the code has goes stale when one is added, and no change to that doc is at fault.
  - The README's hero lists the 27 smells by name, and the docs say how many checks `broom doctor` runs and how many smells each language measures.
  - A counter could compare such a number with the code's own list, where a project names that list.
- created: 2026-11-20
- found: the look for missed rot at the end of CP9
- related: [F11.1: Counters](../features/F11-checkup.md#f111-counters)

---

### [P2][IDEA] A Go error dropped from a call that does work

- description:
  - 0.30.1 counted every Go error dropped with `_` as a `swallowed_error` nit, and 0.30.2 took it back out: in a real Go repo most of what it flagged was cleanup or an encode, the form errcheck itself asks for.
  - What is left worth a reader is a dropped error of a call that does work, such as a write to a store or a run of a job, above all in a test that drops the error of the call it tests.
  - Telling it apart needs the call's kind from the tree or from types. A list of names such as `Close` would be a guess.
- created: 2026-11-27
- found: a real Go repo's report on 0.30.1
- related: [050: More rot is counted, each from what parses it](../specs/decisions/050-rot-read-from-trees.md)

---

### [P2][IDEA] A rule new in a version is named where it moves a count

- description:
  - A new rule in a release can move a repo's total at once: one new nit rule took a repo near zero to hundreds of smells, and nothing said that the code was the same.
  - The first scan after an upgrade could name each rule that is new in this version of broom beside the count it added.
  - broom's version is in each record since 0.29.0, so the event is the first scan on a new version, not a day.
- created: 2026-11-27
- found: a real Go repo's report on 0.30.1
- related: [F10.1: Whole-repo diagnosis](../features/F10-diagnosis.md#f101-whole-repo-diagnosis)

---

### [P2][IDEA] A known issue whose tool no longer reports it

- description:
  - `broom known` marks an entry whose line is gone, and `--prune` drops it.
  - An entry whose line is still there while its tool no longer reports it, such as a number a rule of a later version ignores, is neither marked nor dropped. It hides nothing and stays in the list.
  - Telling it needs a run of the tool on the entry's file. A check that covers the file and doesn't find the entry's finding could mark it.
- created: 2026-11-27
- found: a real Go repo's report on 0.32.1
- related: [046: A known issue never expires](../specs/decisions/046-known-issues-never-expire.md)

---

### [P2][IDEA] Each hook's wall time from Claude Code's own records

- description:
  - The ledger holds the seconds of each check that ran a tool, and nothing of a hook that ran none.
  - Claude Code's session transcript holds the time of each Stop hook, and of each hook that printed, with its event. A hook that printed nothing leaves no time there.
  - `broom report` could read the transcripts of a repo's sessions and give each hook's time per event: median, worst and total, beside the session's own length.
  - A look on 2026-12-03 needed throwaway scripts for this, to show that broom's hooks were a small part of a slow session's time.
- created: 2026-12-03
- found: the look at a slow session on 2026-12-03
- related: [F9: Record](../features/F9-record.md)
