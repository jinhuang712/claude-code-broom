# broom 🧹

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img alt="broom: the languages it reads, its 27 smell detectors and what else it does" src="assets/hero-light.svg">
</picture>

> A ruler for code quality in coding agents, and a tool for refactoring.

[![release](https://img.shields.io/github/v/release/jinhuang712/broom?label=release&color=8b5cf6)](https://github.com/jinhuang712/broom/releases) [![Claude Code · Antigravity](https://img.shields.io/badge/hosts-Claude%20Code%20%C2%B7%20Antigravity-d97757)](https://docs.claude.com/en/docs/claude-code/plugins) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab) ![macOS](https://img.shields.io/badge/macOS-supported-0ea5e9) [![MIT](https://img.shields.io/badge/license-MIT-22c55e)](LICENSE)

broom is a plugin for coding agents (Claude Code and Antigravity), with no model of its own. It holds the agent's changes to the project's own formatter, linter and type checker before they leave the session, and it measures a whole repo one way when the agent is asked how the code is doing. At a change it judges that change and the code it touches, so a legacy repo's old warnings don't land on a small fix. Type errors are the one exception, since a changed signature breaks callers anywhere.

[中文](docs/README.zh-CN.md)

---

## What it does

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/flow-dark.svg">
  <img alt="Six moments start broom: who causes each, what broom does at it, and what broom rests on" src="assets/flow-light.svg">
</picture>

Six moments start broom: at three it tells the agent or takes a note, and at the other three it is a gate that holds the work back.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/gate-dark.svg">
  <img alt="What becomes of a finding at a gate: clean work lands, and a finding is blocked until it is fixed or accepted with a reason" src="assets/gate-light.svg">
</picture>

A gate lets clean work land, and a finding stays blocked until it is fixed or accepted with a reason you see.

<details>
<summary>The same in words</summary>

- 🧰 **Sets up**: When a session opens in a repo, broom notices what's missing and the agent offers to install and configure it.
- 🧹 **Sweeps**: After an edit it formats the file and tells the agent what a fast linter finds. At a commit and at a turn's end it formats, lints and type-checks the agent's changes and holds them back until they're clean.
- 🧪 **Tests ran**: A turn that changed code ends once the project's tests ran on it, or with a reason the user sees.
- 👃 **Smells**: A change that makes code too long, nests too deep or repeats itself is held back until it is cleaned or accepted with a reason.
- 👀 **Sees**: Language servers for six languages give Claude Code diagnostics as the agent edits.
- 📊 **Diagnoses**: `broom diagnose`, `broom stats` and `broom compare` give a whole repo's numbers before a refactor and after it.
- 🩺 **Checks up**: At session start it counts a repo's rot and tells the agent once when a number grew.

</details>

> [!IMPORTANT]
> Nothing is installed without the user's yes. A finding passes fixed, or accepted with a reason on record.

---

## Install

```sh
claude plugin marketplace add jinhuang712/broom && claude plugin install broom@broom
```

It needs macOS, Claude Code 2.1.271 or later or Antigravity (AGY), Python 3.9+ as `python3`, and git. [INSTALL.md](docs/INSTALL.md) has the rest: Antigravity install, installing from inside Claude Code, the tools per language, updating and removing.

> [!WARNING]
> Linux is untested, and Windows is not supported.

---

## How to use

Start a session in a repo. When a tool or a config is missing, the agent offers `/broom:setup`, which asks at most two questions.

Then let the agent work. When it commits a change that breaks a rule, the commit is held back with a report:

```text
[broom] Commit blocked: 2 issue(s) in the files being committed. Fix them and commit again.

oxlint (~/code/app):
  src/api/client.ts:42:5  typescript(no-floating-promises)  Promises must be awaited
tsc (~/code/app):
  src/pages/home.tsx:17:9  TS2345  Argument of type 'string' is not assignable to 'number'  [not in the changed files]

Trying again passes nothing: only a fix does, or accepting with a reason. If one predates this change or is a false positive, run `broom known --accept "<why>"`, then commit again.
```

The agent fixes the findings and commits again. broom has three commands, and you need none of them for that:

| Command | What it does |
|---|---|
| `/broom:setup` | installs the missing tools and adds configs, after asking |
| `/broom:status` | says which checks run, and what broom stopped, fixed and let through lately |
| `/broom:scan` | runs the tools on a scope and lists what it finds, fixing nothing |

A scan takes its scope in your own words:

```text
/broom:scan
/broom:scan src/api
/broom:scan the last 3 commits
```

> [!TIP]
> To have the findings fixed, say which. The agent cleans up worst first, in small, tested batches.

---

## Configuration

Four settings in Claude Code `/config` or `~/.config/broom/config.json` start at defaults and are never asked. A `.broom.json` at the repo root overrides them for one repo, excludes paths and moves the smell limits. [F7: Settings](docs/features/F7-settings.md) lists them.

What broom finds in a repo, such as the findings accepted with a reason and its record, lives in `.broom/` at the repo's root. The folder ignores itself in git, so it is never committed.

---

## Architecture

Claude Code and Antigravity start one of broom's hooks at a session start, a prompt or invocation, a command call, a command that failed, an edit and a turn's end. The hook normalizes the host payload, runs the project's tools on what changed, and replies in the host's format with a block, a note or nothing.

```mermaid
flowchart LR
  CC["Claude Code<br/>hooks/hooks.json"]:::host
  AGY["Antigravity (AGY)<br/>hooks.json · hooks/agy/"]:::host
  GIT["git's pre-commit hook"]:::host
  SK["skills<br/>setup · status · scan · clean"]:::host
  H["hooks/"]:::broom
  B["bin/broom"]:::broom
  L["lib/broom/"]:::broom
  T["the project's tools<br/>formatters · linters · type checkers"]:::tool
  D["defaults/<br/>configs where a project has none"]:::tool
  R[("&lt;repo&gt;/.broom/<br/>what broom found in that repo")]:::data
  S[("data directory<br/>caches shared by every repo")]:::data
  LSP[".lsp.json<br/>language servers"]:::tool
  CC --> H --> B --> L
  AGY --> H
  GIT --> B
  SK --> B
  L --> T
  L --> D
  L --> R
  L --> S
  CC --> LSP
  classDef host fill:#ede9fe,stroke:#7c3aed,color:#2e1065
  classDef broom fill:#fef3c7,stroke:#d97706,color:#451a03
  classDef tool fill:#dcfce7,stroke:#16a34a,color:#052e16
  classDef data fill:#e0f2fe,stroke:#0284c7,color:#082f49
```

---

## Docs

- [PROPOSAL.md](docs/PROPOSAL.md) says why broom exists.
- [PHILOSOPHY.md](docs/PHILOSOPHY.md) holds its stances.
- [DESIGNS.md](docs/DESIGNS.md) holds the commitments every design must meet.
- [FEATURES.md](docs/FEATURES.md) lists what it does.
- [CLI.md](docs/CLI.md) describes the `broom` command.
- [INSTALL.md](docs/INSTALL.md) covers installing, updating and removing.
- [GLOSSARY.md](docs/GLOSSARY.md) fixes the terms.
- [ARCHITECTURE.md](docs/specs/ARCHITECTURE.md) maps the parts.
- [GOALS.md](docs/plan/GOALS.md) holds what is checked.
- [ROADMAP.md](docs/plan/ROADMAP.md) says what comes next.
- [ISSUES.md](docs/plan/ISSUES.md) and [TODO.md](docs/plan/TODO.md) hold the open work and the open questions.
- [CONTRIBUTING.md](docs/CONTRIBUTING.md) says how to change broom.
- [AGENTS.md](AGENTS.md) holds the rules for agents that work on it.
- [CHANGELOG.md](CHANGELOG.md) lists each release.

---

## License

[MIT](LICENSE)
