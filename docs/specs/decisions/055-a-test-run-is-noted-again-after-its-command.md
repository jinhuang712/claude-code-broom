# 055. A test run is noted again after its command

Decided: 2026-12-03

---

## The problem

A Bash command that rewrites code and then runs the tests, such as a script that edits a test followed by `go test`, blocked the turn's end with `tests_not_run`. broom noted the run before the command ran, so its note held the code from before the rewrite, and the tests had passed on code broom never saw. Claude had to run the same tests again to end the turn. [034: A test run is known by the hook events of its command](034-test-run-by-hook-events.md) had left this out: it named no hook after every Bash call, for the cost of one more process.

---

## The choice

A hook on the event Claude Code fires after a Bash command that exited 0 notes a test run again, with the code as the command left it. A file counts as tested when a run that didn't fail tested its content before or after its command. The hook is a shell script with the prefilter of the hook before the command, so a call that can't be a test run leaves before Python starts: about 5 ms, against 4.5 ms for a bare shell, measured on macOS on 2026-12-03.

---

## Not chosen

- **Reading the command for an edit before the test**: An edit can come from `sed -i`, a script, a formatter or a tool of the project's own, and each one missing from a list would block again.
- **The note after the command alone**: A failure note belongs to the run that started before it, and a command killed before it ends fires no event after it.

---

## Consequences

A command that runs the tests and then rewrites code counts the rewrite as tested, since its note after the command holds it. That errs toward letting a turn end, as a check that can't tell does.

Every Bash call pays one more shell start.
