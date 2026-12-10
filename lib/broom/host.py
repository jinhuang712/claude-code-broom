"""Host adapter for Claude Code and Antigravity (AGY).

Keeps hook payload normalization, pending-notice queuing and strict protojson
output shaping in one stdlib-only module so idle hooks load nothing heavy.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

from .state import PLUGIN_ROOT, append_line, emit, read_lines

CLAUDE = "claude"
AGY = "agy"
PENDING = "agy-pending.jsonl"
PROMPT_EVENTS = ("SessionStart", "UserPromptSubmit", "PreInvocation")
EDIT_TOOLS = ("edit_file", "write_file", "replace_file_content", "multi_replace_file_content", "write_to_file")
AGY_FIELDS = ("conversationId", "toolCall", "terminationReason", "invocationNum")
PATH_KEYS = ("Path", "TargetFile", "AbsolutePath")

_STATE = {"host": CLAUDE}


def set_host(name: str) -> None:
    """Remember the host detected for this process."""
    _STATE["host"] = AGY if name == AGY else CLAUDE


def is_agy() -> bool:
    """Whether this process runs for Antigravity (AGY)."""
    return (_STATE["host"] == AGY or os.environ.get("BROOM_HOST") == AGY
            or bool(os.environ.get("ANTIGRAVITY_AGENT")))


def detect_host(data: dict) -> str:
    """Detect the host from environment markers or AGY camelCase payload fields."""
    if os.environ.get("BROOM_HOST") == AGY or any(k in data for k in AGY_FIELDS):
        return AGY
    return CLAUDE


def tool_fields(tc: dict) -> Dict[str, object]:
    """Map an AGY `toolCall` object to broom's canonical `tool_name`, `tool_input` and `tool_use_id`."""
    name = tc.get("name") or ""
    args = tc.get("args") if isinstance(tc.get("args"), dict) else {}
    out: Dict[str, object] = {}
    if tc.get("id"):
        out["tool_use_id"] = tc["id"]
    if name == "run_command":
        out["tool_name"] = "Bash"
        out["tool_input"] = {"command": args.get("CommandLine") or ""}
    elif name in EDIT_TOOLS:
        path = next((args.get(k) for k in PATH_KEYS if args.get(k)), "")
        out["tool_name"] = "Edit"
        out["tool_input"] = {"file_path": path}
    elif name:
        out["tool_name"] = name
        out["tool_input"] = args
    return out


def normalize(data: dict) -> dict:
    """Return `data` unchanged for Claude Code, or add canonical keys for AGY payloads."""
    if detect_host(data) != AGY:
        return data
    out = dict(data)
    if not out.get("session_id") and data.get("conversationId"):
        out["session_id"] = data["conversationId"]
    if not out.get("cwd"):
        paths = data.get("workspacePaths")
        if isinstance(paths, list) and paths and isinstance(paths[0], str):
            out["cwd"] = paths[0]
    tc = data.get("toolCall")
    if isinstance(tc, dict):
        for k, v in tool_fields(tc).items():
            out.setdefault(k, v)
    return out


def queue_notice(sd: Path, text: str, *, user_markdown: str = "") -> None:
    """Append a pending AGY notice to `sd / PENDING` for the next PreInvocation."""
    sd.mkdir(parents=True, exist_ok=True)
    append_line(sd / PENDING, json.dumps({"text": text, "user_markdown": user_markdown}))


def drain_notices(sd: Path) -> List[dict]:
    """Read and remove pending AGY notices in `sd`, returning parsed item dicts."""
    path = sd / PENDING
    if not path.is_file():
        return []
    claimed = path.with_name(f".{PENDING}.{os.getpid()}.tmp")
    try:
        path.replace(claimed)
    except OSError:
        return []
    rows = read_lines(claimed)
    try:
        claimed.unlink()
    except OSError:
        pass
    out: List[dict] = []
    for row in rows:
        try:
            item = json.loads(row)
        except ValueError:
            continue
        if isinstance(item, dict):
            out.append(item)
    return out


def step_for(item: dict) -> Optional[dict]:
    """Convert a queued notice dict into one AGY `injectSteps` systemMessage entry."""
    text = str(item.get("text") or "")
    md = str(item.get("user_markdown") or "")
    if md:
        return {"systemMessage": {"systemMessage": text, "metadata": {"user_markdown": md}}}
    if text:
        return {"systemMessage": {"systemMessage": text}}
    return None


def emit_steps(items: List[dict]) -> None:
    """Emit one AGY `injectSteps` payload for non-empty `items`."""
    steps = [s for s in (step_for(item) for item in items) if s is not None]
    if steps:
        emit({"injectSteps": steps})


def emit_context(event_name: str, text: str, sd: Optional[Path] = None) -> None:
    """Emit context immediately for prompt/session events, or queue it for AGY tool hooks."""
    if not text:
        return
    if not is_agy():
        emit({"hookSpecificOutput": {"hookEventName": event_name, "additionalContext": text}})
        return
    if event_name in PROMPT_EVENTS:
        emit_steps([{"text": text}])
    elif sd is not None:
        queue_notice(sd, text)


def emit_pre_tool_deny(reason: str) -> None:
    """Emit a PreToolUse denial in the active host's schema."""
    if is_agy():
        emit({"decision": "deny", "reason": reason})
    else:
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                    "permissionDecisionReason": reason}})


def emit_stop_block(reason: str) -> None:
    """Emit a Stop block/continue decision in the active host's schema."""
    if is_agy():
        emit({"decision": "continue", "reason": reason})
    else:
        emit({"decision": "block", "reason": reason})


def emit_stop_summary(text: str, sd: Path) -> None:
    """Show a turn-end summary directly on Claude Code, or queue inline markdown for AGY."""
    if not text:
        return
    if is_agy():
        queue_notice(sd, "", user_markdown=text)
    else:
        emit({"systemMessage": text})


def spawn_detached(event: str, payload: dict) -> None:
    """Launch a broom hook event detached in the background for synchronous-only hosts."""
    if os.environ.get("BROOM_NO_DETACH") == "1":
        return
    env = {**os.environ, "BROOM_HOST": AGY, "BROOM_HOOK_INPUT": json.dumps(payload)}
    subprocess.Popen([sys.executable, str(PLUGIN_ROOT / "bin" / "broom"), "hook", event],
                     cwd=str(PLUGIN_ROOT), env=env, start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
