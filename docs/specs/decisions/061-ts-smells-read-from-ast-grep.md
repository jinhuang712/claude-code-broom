# 061. TS/JS's six own smell rules run on ast-grep instead of an oxlint JS plugin

Decided: 2026-12-10

---

## The problem

Six TS/JS smells (`type_lines`, `bool_params`, `globals`, `commented_code`, `missing_docs` and `broad_catch`) ran inside `defaults/oxlint-rules.mjs` through oxlint's alpha JS plugin API. That added a second oxlint pass, required Node on PATH, and compiled commented-out code only as plain JS.

---

## The choice

Move all six smells onto `ast-grep` structural rules (`js-smells.yml`, `ts-smells.yml` and `js-probe.yml`) read in Python by `jstree.py`, and remove `defaults/oxlint-rules.mjs` and the `node` requirement from the toolchain checks.

---

## Not chosen

Keeping oxlint's alpha plugin pass was rejected because an upstream plugin API change or a missing Node disabled all six smells. Dropping the six smells was rejected because Python and Go already measure them. Parsing TS and JS in Python was rejected because the standard library has no parser for them.

---

## Consequences

TS/JS smells no longer depend on Node or oxlint's alpha plugin interface, and commented-out TypeScript and JSX syntax now parses cleanly. `ast-grep` — already needed for code lines and Go, Rust and CSS — becomes the single parser for TS/JS's own smell rules, and the repository's `.broom.json` exclusion for `defaults/oxlint-rules.mjs` is gone.
