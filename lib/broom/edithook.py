"""The edit hook (PostToolUse on Edit, Write and Serena's edit tools): format per edit when format_on=edit, tell Claude
what a fast linter finds on the lines it changed unless check_on=off, and record the file for the turn's end when
check_on=stop, a subagent's edit for that subagent's own end.

It runs after every edit, and most edits leave it nothing but a line to append. So what only some edits need (the
formatter, the linter) is loaded where it is used, not when the module is."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Optional

from . import host
from .config import REPO_FILE, excluded, setting
from .gitutil import git_root
from .state import append_line, read_lines
from .toolchain import lang_of
from .turns import note_config, turn_dir

CARD_TOLD = "card-told.txt"

SERENA_ONE_FILE = re.compile(
    r"^mcp__.*serena.*__(replace_symbol_body|insert_after_symbol|insert_before_symbol|replace_content|create_text_file)$"
)
SERENA_MANY_FILES = re.compile(r"^mcp__.*serena.*__(rename_symbol|replace_in_files|safe_delete_symbol)$")


def serena_path(rel: str, data: dict) -> Optional[Path]:
    """The path a Serena call names: as given if absolute, else found under its cwd or project; None if not."""
    p = Path(rel)
    if p.is_absolute():
        return p
    for base in (data.get("cwd"), os.environ.get("CLAUDE_PROJECT_DIR")):
        if base and (Path(base) / p).exists():
            return Path(base) / p
    return None


def edited_path(data: dict, sd: Path) -> Optional[Path]:
    """The one file the tool call in `data` changed, or None when it names none. A many-file edit through Serena
    names none: its repo is noted in `sd`, and the turn's end takes that repo's changed files instead."""
    tool = data.get("tool_name") or ""
    args = data.get("tool_input") or {}
    if tool in ("Edit", "Write", "MultiEdit"):
        return Path(args["file_path"]) if args.get("file_path") else None
    if SERENA_ONE_FILE.match(tool) and args.get("relative_path"):
        return serena_path(args["relative_path"], data)
    if SERENA_MANY_FILES.match(tool):
        cwd = Path(data.get("cwd") or os.getcwd()).resolve()
        root = git_root(cwd)
        if root and setting("check_on", cwd) == "stop":
            append_line(sd / "scan.txt", str(root))
    return None


def first_edit_card(root: Path, sd: Path) -> Optional[str]:
    """Return the repo's limits card once per session or subagent on its first code edit, else None."""
    if str(root) in read_lines(sd / CARD_TOLD):
        return None
    from .card import limits_card

    card = limits_card(root)
    if not card:
        return None
    append_line(sd / CARD_TOLD, str(root))
    return card


def hook_edit(data: dict) -> None:
    """The edit hook: list the file a tool call changed for the stop check, send the limits card once on the first
    code edit in a repo, format it if format_on is edit, and tell Claude what the fast linter finds on its changed
    lines unless check_on is off (see editcheck)."""
    sd = turn_dir(data)
    path = edited_path(data, sd)
    if path is None or not path.is_file():
        return
    path = path.resolve()
    root = git_root(path.parent)
    if root is None or excluded(path):
        # Outside any repo is a scratch file, a draft script in a temp directory: no project's code. Ten style
        # findings in one subagent's draft once stopped its session's turn.
        return
    if path.name == REPO_FILE:
        note_config(path, sd)
    format_on, check_on = setting("format_on", path), setting("check_on", path)
    is_code = bool(lang_of(path))
    if check_on == "stop" and is_code:
        append_line(sd / "edits.txt", str(path))
    card = first_edit_card(root, sd) if check_on != "off" and is_code else None
    lint_msg = None
    if format_on == "edit" or check_on != "off":
        from .editcheck import after_edit

        # Claude Code shows Claude the diff of a file changed on disk since its last read, so a format says nothing.
        lint_msg = after_edit(path, sd, format_it=format_on == "edit", check_it=check_on != "off")
    parts = [p for p in (card, lint_msg) if p]
    if parts:
        host.emit_context("PostToolUse", "\n\n".join(parts), sd)
