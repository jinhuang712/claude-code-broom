# 058. The fix rate counts only what broom blocked

Decided: 2026-12-10

---

## The problem

The fix rate is there to tell which rule is noise: of what broom stopped and showed Claude, how much Claude fixed. The report counted every finding the ledger held an outcome for, blocked or not, so two kinds of finding broom never showed Claude came into the rate:

- **Fixed with no block**: A finding an older broom blocked, whose block line the ledger doesn't hold with its key: its lines hold a question to the user and then the fix a session's scan or a commit check wrote on 0.31 and 0.32. Since 0.29.0 the ledger held 260 of them, and they raised the rate with findings blocked before the window.
- **Let through with no block**: What a turn's end gave up on after its third block, though only its fourth check found it, as when a fixed build error let a linter run at last. Before 0.32.6 a give-up recorded it as `gave-up`. Since 0.29.0 the ledger held 46 of them, and they lowered the rate of a rule Claude was never shown.

The two pulled the rate apart in opposite directions, so the total read 65% while no rule could be judged by it.

---

## The choice

A finding counts in the report from its first block line on. A fix or a pass before any block of the same finding, in the report's window, makes it no blocked finding.

The findings that ended with no block are counted apart, by how they ended last, on one line outside the rate: `ended with no block, outside the fix rate: fixed N, let through M`, and as `unblocked` in the JSON. A rule broom never blocked gets no row in the rule table.

---

## Not chosen

- **Subtract the bad lines after counting**: Each reader of the ledger would need the same subtraction, and one that misses it counts them again.
- **Delete the give-up lines from the ledger**: The ledger is the record of what broom did. It did write those lines, and a fixed count reads them right.
- **Count a fix with no block as a fixed block**: The window can't show the block it answers, so it may belong to a block of an older broom, under rules that have changed since.

---

## Consequences

The fix rate since 0.29.0 reads 57% where it read 65%, on 2026-12-10: 451 fixed, 167 let through and 171 still open after a question, of 799 blocked.

With `--since`, a finding blocked before that version and ended after it falls outside the window as no blocked finding, and its outcome counts apart. The window then holds what a rule did from that version on.

The ledger is unchanged, and so is every hook: the report reads the same lines another way.
