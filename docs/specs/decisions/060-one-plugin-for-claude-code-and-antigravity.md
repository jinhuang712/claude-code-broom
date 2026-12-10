# 060. One plugin serves Claude Code and Antigravity through a thin host adapter

Decided: 2026-12-10

---

## The problem

broom began as a Claude Code plugin named `claude-code-broom`. Antigravity (AGY) reads a root `plugin.json` and `hooks.json` with camelCase payloads, strict protojson output, and no async `PostToolUse` context injection.

---

## The choice

Rename the project and marketplace to `broom` (`broom@broom`) and serve both hosts from one repository and Python library. Claude Code reads `.claude-plugin/` and `hooks/hooks.json`, while Antigravity reads root `plugin.json`, root `hooks.json` and `hooks/agy/*.sh`.

One thin module (`host.py`) detects the host, normalizes AGY payloads into broom's canonical fields, shapes hook JSON responses, and queues deferred notices into `agy-pending.jsonl` for the next `PreInvocation`. User settings and data directories retain `broom@claude-code-broom` fallbacks, while `~/.config/broom/config.json` (`BROOM_CONFIG_HOME`) stores host-neutral user settings.

---

## Not chosen

Forking a second repository for Antigravity was rejected because every linter runner, smell detector and gate would have drifted in two places. Branching on host fields inside each hook handler was rejected so every check module stays host-agnostic.

---

## Consequences

Each host's validator prints non-fatal warnings about the other host's manifest files, which is expected while both manifests share one tree. Language servers in `.lsp.json` apply to Claude Code only because Antigravity does not load `.lsp.json`. Existing `claude-code-broom` user settings and plugin data continue working without migration.
