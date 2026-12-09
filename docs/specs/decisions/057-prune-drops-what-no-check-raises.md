# 057. Prune drops a known issue that no check raises any more

Decided: 2026-12-09

---

## The problem

`broom known --prune` dropped a known issue only when no line of its file gave it any more. One whose line stood while nothing raised it stayed. A rule a later broom changed left such entries: on 0.32.4, a clone of import lines that the new count no longer raised. A fix elsewhere left them too: a type error that a change in another file ended. A TypeScript repo met both on 2026-12-09, after a Go repo had met the first on 0.32.1. Each such entry hides nothing and stays in the list for good.

---

## The choice

`broom known --prune` runs the checks again on the files of the known issues whose code stands, and drops those that a check judged and didn't raise.

- **Only a clean run judges**: A check that left a note, such as a missing tool, a failure or a timeout, raised nothing because it couldn't look, so the known issues it covers stay, and prune prints its notes. A linter's or a type checker's issue is judged by a check of its own tool that covers its file.
- **Smells measured twice**: A smell's message holds what it was compared with: `new` or `was N` since HEAD in a commit check, its size alone in `broom smells`. Both measures run, and a known smell stays when either raises it.
- **A clone by its two files**: A clone is raised on one side only, and which side hangs on the files measured. A known clone stays while a clone of the same two files is raised.
- **Only the main checkout**: The checks run there, so a known issue whose line only a linked worktree holds waits for its work to land.

---

## Not chosen

- **Marking during the commit check**: A commit check covers the changed files under a time budget, and the judging would add to every commit what prune spends on request.
- **Matching by rule and line, not by the whole key**: A key holds the message, so a finding of the same rule on the same line with another message is another finding, and the entry still hides nothing.
- **Dropping what a missing tool can't raise**: The tool may come back, and its finding with it.

---

## Consequences

Prune takes as long as the checks of the files it judges: a type checker, the linters and two smell scans with jscpd. It runs on request only, as [046: A known issue never expires](046-known-issues-never-expire.md) holds.

A smell accepted at a commit hides nothing once that commit lands, since the code is no longer new, so prune drops it. The same smell standing in `broom smells` was never hidden by it, since that scan words it by its size alone.

Prune measures since the current HEAD, and a turn's end since HEAD as the turn's prompt found it. After a commit inside a turn, prune may drop a smell accepted at that turn's end, and the same turn's end then asks for one more accept.
