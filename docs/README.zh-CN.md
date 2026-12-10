# broom 🧹

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/hero-dark.svg">
  <img alt="broom：支持的语言、27 种坏味道检测和其他功能" src="../assets/hero-light.svg">
</picture>

> Coding Agent 里的代码质量标尺，也是重构时的工具。

[![release](https://img.shields.io/github/v/release/jinhuang712/broom?label=release&color=8b5cf6)](https://github.com/jinhuang712/broom/releases) [![Claude Code · Antigravity](https://img.shields.io/badge/hosts-Claude%20Code%20%C2%B7%20Antigravity-d97757)](https://docs.claude.com/en/docs/claude-code/plugins) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab) ![macOS](https://img.shields.io/badge/macOS-supported-0ea5e9) [![MIT](https://img.shields.io/badge/license-MIT-22c55e)](../LICENSE)

broom 是给 Coding Agent（Claude Code 和 Antigravity）用的插件，自己不带任何模型。它让 agent 的改动在离开会话之前，先过一遍项目自己的格式化工具、lint 工具和类型检查；有人问起代码状况时，它用同一种量法量整个仓库。检查一次改动时，它评判这次改动和它碰到的代码，所以老仓库里的旧警告不会压到一个小修复上。类型错误是唯一的例外，因为改了签名会弄坏任何地方的调用方。

[English](../README.md)

---

## 它做什么

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/flow-dark.svg">
  <img alt="六个时机会启动 broom：谁引起的、broom 做什么、broom 底下靠什么" src="../assets/flow-light.svg">
</picture>

六个时机会启动 broom：其中三个它只告知 agent 或记一笔，另外三个是拦截点，问题解决前不放行。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/gate-dark.svg">
  <img alt="拦截点发现问题后怎么收场：干净的改动放行，有问题的拦住，直到修好或带理由放行" src="../assets/gate-light.svg">
</picture>

拦截点放行干净的改动；有问题的会一直拦着，直到修好，或带着你看得到的理由放行。

<details>
<summary>文字版</summary>

- 🧰 **配置**：在仓库里开会话时，broom 发现缺什么，agent 就提议帮你安装和配置。
- 🧹 **清扫**：每次编辑后，它格式化文件，并把快速 lint 发现的问题告诉 agent。提交时和每轮对话结束时，它对 agent 的改动做格式化、lint 和类型检查，问题解决前不放行。
- 🧪 **测过才算完**：改了代码的一轮对话，要等项目的测试在这些代码上跑过才能结束，否则要留下你看得到的理由。
- 👃 **闻味道**：改动让代码过长、嵌套过深或出现重复时会被拦住，直到清理干净，或带理由放行。
- 👀 **看见**：六种语言的语言服务器让 Claude Code 在编辑时看到诊断。
- 📊 **诊断**：`broom diagnose`、`broom stats` 和 `broom compare` 给出整个仓库在重构前后的数字。
- 🩺 **体检**：会话开始时它数一遍仓库里的腐化，某个数字变大了就告诉 agent 一次。

</details>

> [!IMPORTANT]
> 没有你的同意，什么都不装。被拦下的问题要么修好，要么带着记录在案的理由放行。

---

## 安装

```sh
claude plugin marketplace add jinhuang712/broom && claude plugin install broom@broom
```

需要 macOS、Claude Code 2.1.271 或更高版本或 Antigravity (AGY)、Python 3.9+（命令名 `python3`）和 git。其余内容在 [INSTALL.md](INSTALL.md)（英文）：Antigravity 装法、在 Claude Code 里的装法、每种语言的工具、更新和卸载。

> [!WARNING]
> Linux 没有测试过，Windows 不支持。

---

## 怎么用

在某个仓库里开一个会话。缺工具或缺配置时，agent 会提议运行 `/broom:setup`，它最多问两个问题。

然后让 agent 干活。它提交的改动违反规则时，提交会被拦下，并附上一份报告：

```text
[broom] Commit blocked: 2 issue(s) in the files being committed. Fix them and commit again.

oxlint (~/code/app):
  src/api/client.ts:42:5  typescript(no-floating-promises)  Promises must be awaited
tsc (~/code/app):
  src/pages/home.tsx:17:9  TS2345  Argument of type 'string' is not assignable to 'number'  [not in the changed files]

Trying again passes nothing: only a fix does, or accepting with a reason. If one predates this change or is a false positive, run `broom known --accept "<why>"`, then commit again.
```

agent 修好问题后再次提交。broom 有三个命令，上面这些都不需要你运行它们：

| 命令 | 做什么 |
|---|---|
| `/broom:setup` | 先问你，再安装缺少的工具、添加配置 |
| `/broom:status` | 说明哪些检查在运行，以及 broom 最近拦了、修了、放行了什么 |
| `/broom:scan` | 在一个范围内运行工具，列出发现的问题，不做任何修改 |

扫描的范围用你自己的话说：

```text
/broom:scan
/broom:scan src/api
/broom:scan 最近 3 个提交
```

> [!TIP]
> 想修掉发现的问题，说出要修哪些即可。agent 会从最严重的开始，小步、带测试地清理。

---

## 配置

Claude Code `/config` 或 `~/.config/broom/config.json` 里的四个设置都从默认值开始，从不询问。仓库根目录的 `.broom.json` 可以为单个仓库覆盖它们，还能排除路径、调整坏味道的上限。[F7: Settings](features/F7-settings.md)（英文）列出了全部设置。

broom 在一个仓库里发现的东西，比如带理由接受的问题和它的记录，都放在仓库根目录的 `.broom/` 里。这个文件夹自己让 git 忽略自己，所以永远不会被提交。

---

## 架构

Claude Code 和 Antigravity 会在会话开始、收到提示或调用、运行命令、命令失败、编辑文件和一轮对话结束时启动 broom 的钩子。钩子统一宿主输入后对改动部分运行项目自己的工具，再按宿主格式返回拦截、说明或无输出。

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

## 文档（英文）

- [PROPOSAL.md](PROPOSAL.md) 说明 broom 为什么存在。
- [PHILOSOPHY.md](PHILOSOPHY.md) 记录它的立场。
- [DESIGNS.md](DESIGNS.md) 记录每个设计都必须满足的承诺。
- [FEATURES.md](FEATURES.md) 列出它做什么。
- [CLI.md](CLI.md) 描述 `broom` 命令。
- [INSTALL.md](INSTALL.md) 讲安装、更新和卸载。
- [GLOSSARY.md](GLOSSARY.md) 固定术语。
- [ARCHITECTURE.md](specs/ARCHITECTURE.md) 画出各个部分。
- [GOALS.md](plan/GOALS.md) 记录检查什么。
- [ROADMAP.md](plan/ROADMAP.md) 说明接下来做什么。
- [ISSUES.md](plan/ISSUES.md) 和 [TODO.md](plan/TODO.md) 记录未完成的工作和未回答的问题。
- [CONTRIBUTING.md](CONTRIBUTING.md) 说明怎么修改 broom。
- [AGENTS.md](../AGENTS.md) 记录在这个项目上工作的 agent 要守的规则。
- [CHANGELOG.md](../CHANGELOG.md) 列出每个版本。

---

## 许可证

[MIT](../LICENSE)
