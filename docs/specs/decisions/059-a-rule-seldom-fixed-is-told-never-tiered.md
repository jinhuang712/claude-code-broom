# 059. A rule seldom fixed is told, never tiered

Decided: 2026-12-10

---

## The problem

F9.4 planned tiers by fix rate: a rule let through far more often than it was fixed would be told to Claude without stopping the turn, and the user told when a rule changed tier. broom would loosen its own bar on its own numbers.

The ledger of 2026-12-10, counted by findings, made 8 rules of one repo read as never fixed. All of them came from one session: one check blocked 171 findings and one question to the user ended them. In another repo, every finding of one of those rules was fixed. Tiers by findings would have loosened a rule that works, on one sign, and nobody would have seen it happen.

---

## The choice

broom tells and never acts. The user said it on 2026-12-10: broom should not hold that much say; it belongs to the model or the user.

- **Counted by blocks**: A rule is counted by the checks it blocked in a repo, not by its findings, since one answer can end many findings. A block is the lines one check wrote: the same hook, in the same second.
- **Seldom fixed**: Of the rule's last 20 blocks in the repo, at least 5 are there and a quarter at most had a finding fixed later. Counts, never time, as [design 10](../../DESIGNS.md#10-no-rule-turns-on-the-clock) holds.
- **Told to Claude**: When such a rule blocks there, the block names its numbers and says that turning the rule off is the user's to say. Claude fixes or accepts the finding as before, and asks the user about the rule.
- **Told to the user**: `broom report` lists the rules seldom fixed in each repo.
- **Never a type error or a severe smell**: A type or build error never reads as seldom fixed, and a smell past its hard limit names no numbers.

Turning a rule off stays where it was: a smell in `.broom.json` `smells_off`, a linter's rule in the project's own config, each with the user's yes.

---

## Not chosen

- **Tiers that change on their own**: A wrong guess loosens the bar where nobody looks, and a rule moved down blocks no more, so no new number could move it back up.
- **Counting by findings**: One check with many findings outweighs a rule's history in every other check.
- **One rate for all repos**: A rule can be noise in one repo and fixed every time in another.

---

## Consequences

On the ledger of 2026-12-10, 3 rules in 3 repos read as seldom fixed, and none of the 8 that one session's question made read so.

A block reads its repo's ledger for the rules it names: 10 ms for 7,361 lines, measured on macOS on 2026-12-10. A check with nothing to block reads nothing.

The report reads the rows of its window, so with `--since` a rule's last 20 blocks start no earlier than that version, while a block reads the whole record. A rule can read as seldom fixed in the one and not in the other.

[M1: Fix rate](../../plan/GOALS.md#m1-fix-rate) is unchanged: it counts what broom blocked, and no rule leaves it.
