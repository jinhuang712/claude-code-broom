"""Antigravity (AGY) host adapter, shell prefilters, and end-to-end hook contracts."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

from support import BROOM, CARD, HAS_PY, ROOT, BroomCase


class AgyTest(BroomCase):
    def setUp(self) -> None:
        super().setUp()
        self.agy_env = {**self.env, "BROOM_HOST": "agy", "BROOM_DATA_DIR": str(self.tmp / "data"),
                        "BROOM_NO_DETACH": "1"}

    def agy_hook(self, event: str, payload: dict, env: dict = None) -> dict:
        r = subprocess.run([str(BROOM), "hook", event], input=json.dumps(payload), capture_output=True, text=True,
                           env=env or self.agy_env, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr.strip(), "", "hook raised")
        return json.loads(r.stdout) if r.stdout.strip() else {}

    def shell(self, rel_script: str, payload: dict, env: dict = None) -> subprocess.CompletedProcess:
        return subprocess.run([str(ROOT / "hooks" / "agy" / rel_script)], input=json.dumps(payload),
                              capture_output=True, text=True, env=env or self.agy_env, cwd=ROOT)

    def nopython_env(self) -> dict:
        bins = self.tmp / "nopython"
        bins.mkdir(exist_ok=True)
        if not (bins / "cat").exists():
            (bins / "cat").symlink_to(shutil.which("cat"))
        return {**self.agy_env, "PATH": str(bins)}

    def common(self, repo: Path, cid: str = "conv-1") -> dict:
        return {"conversationId": cid, "workspacePaths": [str(repo)], "cwd": str(repo)}

    @unittest.skipUnless(HAS_PY, "ruff missing")
    def test_pre_tool_use_commit_denies_dirty_and_is_silent_when_clean(self) -> None:
        r = self.repo({"a.py": "x = 1\n"})
        (r / "a.py").write_text("import os\nx = 1\n")
        self.sh(r, "git", "add", "a.py")
        bad = self.agy_hook("commit", {**self.common(r), "hookEventName": "PreToolUse",
                                       "toolCall": {"id": "tc-1", "name": "run_command",
                                                    "args": {"CommandLine": "git commit -m bad"}}})
        self.assertEqual(set(bad), {"decision", "reason"})
        self.assertEqual(bad["decision"], "deny")
        self.assertIn("Commit blocked", bad["reason"])

        (r / "a.py").write_text("x = 2\n")
        self.sh(r, "git", "add", "a.py")
        clean = self.agy_hook("commit", {**self.common(r), "hookEventName": "PreToolUse",
                                         "toolCall": {"id": "tc-2", "name": "run_command",
                                                      "args": {"CommandLine": "git commit -m clean"}}})
        self.assertEqual(clean, {}, "clean PreToolUse must never emit allow")

    @unittest.skipUnless(HAS_PY, "ruff missing")
    def test_post_edit_queues_fast_lint_and_pre_invocation_injects_it(self) -> None:
        r = self.repo({"a.py": "x = 1\n"})
        (r / "a.py").write_text("import os\nx = 1\n")
        out = self.agy_hook("edit", {**self.common(r, "conv-edit"), "hookEventName": "PostToolUse",
                                     "toolCall": {"id": "tc-e1", "name": "edit_file",
                                                  "args": {"Path": str(r / "a.py")}}})
        self.assertEqual(out, {}, "AGY PostToolUse must not emit overwriteResult or unknown keys")

        injected = self.agy_hook("pre-invocation", {**self.common(r, "conv-edit"), "invocationNum": 1})
        steps = injected.get("injectSteps", [])
        self.assertEqual(len(steps), 1)
        msg = steps[0]["systemMessage"]["systemMessage"]
        self.assertIn(CARD, msg)
        self.assertIn("F401", msg)

        again = self.agy_hook("pre-invocation", {**self.common(r, "conv-edit"), "invocationNum": 1})
        self.assertEqual(again, {}, "drained notice is not repeated")

    def test_pre_invocation_shell_prefilter_skips_python_when_idle(self) -> None:
        r = self.repo({"a.py": "x = 1\n"})
        nopy = self.nopython_env()
        idle = self.shell("pre_invocation.sh", {**self.common(r, "conv-idle"), "invocationNum": 1}, env=nopy)
        self.assertEqual((idle.returncode, idle.stdout), (0, ""))

        zero = self.shell("pre_invocation.sh", {**self.common(r, "conv-idle"), "invocationNum": 0}, env=nopy)
        self.assertEqual(zero.returncode, 127, "invocationNum 0 reaches Python")

        omitted = self.shell("pre_invocation.sh", self.common(r, "conv-idle"), env=nopy)
        self.assertEqual(omitted.returncode, 127, "protojson-omitted invocationNum 0 reaches Python")

        pending = self.tmp / "data" / "sessions" / "conv-idle" / "agy-pending.jsonl"
        pending.parent.mkdir(parents=True, exist_ok=True)
        pending.write_text('{"text": "hi", "user_markdown": ""}\n')
        queued = self.shell("pre_invocation.sh", {**self.common(r, "conv-idle"), "invocationNum": 2}, env=nopy)
        self.assertEqual(queued.returncode, 127, "pending file wakes pre_invocation.sh")

    def test_command_shell_prefilters_read_command_line(self) -> None:
        r = self.repo({"a.py": "x = 1\n"})
        nopy = self.nopython_env()
        for script in ("pre_command.sh", "post_command.sh"):
            idle = self.shell(script, {**self.common(r), "toolCall": {"id": "1", "name": "run_command",
                                                                      "args": {"CommandLine": "ls -la"}}}, env=nopy)
            self.assertEqual((idle.returncode, idle.stdout), (0, ""), script)
            test_cmd = self.shell(script, {**self.common(r), "toolCall": {"id": "2", "name": "run_command",
                                                                          "args": {"CommandLine": "pytest -q"}}},
                                  env=nopy)
            self.assertEqual(test_cmd.returncode, 127, script)

    def test_session_start_and_detached_scan_emit_inject_steps(self) -> None:
        r = self.repo({"a.py": "x = 1\n"})
        started = self.agy_hook("session", {**self.common(r, "conv-sess"), "hookEventName": "SessionStart"})
        steps = started.get("injectSteps", [])
        self.assertTrue(steps)
        msg = steps[0]["systemMessage"]["systemMessage"]
        self.assertIn("/broom:setup", msg)
        self.assertNotIn(CARD, msg)
        self.assertEqual(self.cli(r, "setup", "--dismiss", env=self.agy_env).returncode, 0)
        self.assertEqual(self.agy_hook("session", {**self.common(r, "conv-sess-quiet"), "hookEventName": "SessionStart"}), {})

        (r / "test_a.py").write_text("import unittest\nclass T(unittest.TestCase):\n    @unittest.skip('later')\n"
                                    "    def test_x(self): pass\n")
        self.sh(r, "git", "add", "test_a.py")
        self.sh(r, "git", "commit", "-qm", "skip")
        scan = self.agy_hook("session-scan", {**self.common(r, "conv-sess2")})
        self.assertEqual(scan, {}, "session-scan queues output in AGY detached mode")

    @unittest.skipUnless(HAS_PY, "ruff missing")
    def test_stop_blocks_dirty_respects_termination_reason_and_fully_idle(self) -> None:
        r = self.repo({"a.py": "x = 1\n", "test_a.py": "def test_ok(): assert True\n"})
        self.agy_hook("pre-invocation", {**self.common(r, "conv-stop"), "invocationNum": 0})
        (r / "a.py").write_text("import os\nx = 1\n")
        self.agy_hook("edit", {**self.common(r, "conv-stop"), "toolCall": {"id": "e1", "name": "write_file",
                                                                           "args": {"Path": str(r / "a.py")}}})

        canceled = self.agy_hook("stop", {**self.common(r, "conv-stop"), "terminationReason": "USER_CANCELED"})
        self.assertEqual(canceled, {})

        paused = self.agy_hook("stop", {**self.common(r, "conv-stop"), "terminationReason": "NO_TOOL_CALL",
                                        "fullyIdle": False})
        self.assertEqual(paused, {}, "first stop pauses while background tasks run")

        blocked = self.agy_hook("stop", {**self.common(r, "conv-stop"), "terminationReason": "NO_TOOL_CALL",
                                         "fullyIdle": False})
        self.assertEqual(set(blocked), {"decision", "reason"})
        self.assertEqual(blocked["decision"], "continue")

    @unittest.skipUnless(HAS_PY, "ruff missing")
    def test_test_run_tracking_and_stop_summary_via_pre_invocation(self) -> None:
        r = self.repo({"a.py": "x = 1\n", "test_a.py": "def test_ok(): assert True\n"})
        cid = "conv-tests"
        self.agy_hook("pre-invocation", {**self.common(r, cid), "invocationNum": 0})
        (r / "a.py").write_text("x = 2\n")
        self.agy_hook("edit", {**self.common(r, cid), "toolCall": {"id": "e1", "name": "edit_file",
                                                                     "args": {"Path": str(r / "a.py")}}})
        run_args = {"CommandLine": "pytest -q"}
        self.agy_hook("commit", {**self.common(r, cid), "toolCall": {"id": "t1", "name": "run_command",
                                                                     "args": run_args}})
        self.agy_hook("post-command", {**self.common(r, cid), "toolCall": {"id": "t1", "name": "run_command",
                                                                           "args": run_args}, "error": "Exit code 1"})
        failed = self.agy_hook("stop", {**self.common(r, cid), "terminationReason": "NO_TOOL_CALL"})
        self.assertEqual(failed["decision"], "continue")
        self.assertIn("tests_failed", failed["reason"])

        self.agy_hook("commit", {**self.common(r, cid), "toolCall": {"id": "t2", "name": "run_command",
                                                                     "args": run_args}})
        self.agy_hook("post-command", {**self.common(r, cid), "toolCall": {"id": "t2", "name": "run_command",
                                                                           "args": run_args}})
        self.assertEqual(self.agy_hook("stop", {**self.common(r, cid), "terminationReason": "NO_TOOL_CALL"}), {})

        # Stop summary on a turn that let something through reaches user_markdown on the next PreInvocation.
        (r / "a.py").write_text("x = 3\n")
        self.agy_hook("pre-invocation", {**self.common(r, cid), "invocationNum": 0})
        self.agy_hook("edit", {**self.common(r, cid), "toolCall": {"id": "e2", "name": "edit_file",
                                                                     "args": {"Path": str(r / "a.py")}}})
        self.agy_hook("stop", {**self.common(r, cid), "terminationReason": "NO_TOOL_CALL"})
        self.cli(r, "known", "--accept", "tested in CI", env=self.agy_env)
        done = self.agy_hook("stop", {**self.common(r, cid), "terminationReason": "NO_TOOL_CALL"})
        self.assertEqual(done, {})
        summary = self.agy_hook("pre-invocation", {**self.common(r, cid), "invocationNum": 0})
        msg = summary["injectSteps"][0]["systemMessage"]
        self.assertIn("user_markdown", msg["metadata"])
        self.assertIn("let 1 through", msg["metadata"]["user_markdown"])

    def test_ask_answer_flow_across_pre_invocation_and_recheck(self) -> None:
        r = self.repo({"a.py": "x = 1\n"})
        cid = "conv-ask"
        self.agy_hook("pre-invocation", {**self.common(r, cid), "invocationNum": 0})
        (r / "a.py").write_text("def stock(a, b, c, d, e, f):\n    return a + b + c + d + e + f\n")
        self.agy_hook("edit", {**self.common(r, cid), "toolCall": {"id": "e1", "name": "edit_file",
                                                                     "args": {"Path": str(r / "a.py")}}})
        blocked = self.agy_hook("stop", {**self.common(r, cid), "terminationReason": "NO_TOOL_CALL"})
        self.assertEqual(blocked["decision"], "continue")
        asked = self.cli(r, "known", "--ask", "May stock keep 6 params?", env=self.agy_env)
        self.assertEqual(asked.returncode, 0, asked.stderr)
        self.agy_hook("stop", {**self.common(r, cid), "terminationReason": "NO_TOOL_CALL"})

        nxt = self.agy_hook("pre-invocation", {**self.common(r, cid), "invocationNum": 0})
        joined = " ".join(s["systemMessage"]["systemMessage"] for s in nxt["injectSteps"])
        self.assertIn("May stock keep 6 params?", joined)

        (r / "a.py").write_text("def stock(a, b):\n    return a + b\n")
        self.agy_hook("recheck-answered", self.common(r, cid))
        resolved = self.agy_hook("pre-invocation", {**self.common(r, cid), "invocationNum": 1})
        self.assertIn("gone now", resolved["injectSteps"][0]["systemMessage"]["systemMessage"])

    def test_doctor_skips_claude_lsp_conflicts_under_antigravity_and_reads_xdg_config(self) -> None:
        r = self.ts_repo()
        cfg_dir = self.config_dir({"enabledPlugins": {"typescript-lsp@claude-plugins-official": True}})
        claude_env = {**self.env, "CLAUDE_CONFIG_DIR": str(cfg_dir)}
        self.assertTrue(any(i["status"] == "conflict" for i in self.doctor(r, claude_env)["items"]))

        agy_doctor_env = {**claude_env, "ANTIGRAVITY_AGENT": "1"}
        self.assertFalse(any(i["status"] == "conflict" for i in self.doctor(r, agy_doctor_env)["items"]))

        xdg = Path(self.env["BROOM_CONFIG_HOME"]) / "broom"
        xdg.mkdir(parents=True)
        (xdg / "config.json").write_text(json.dumps({"format_scope": "file"}))
        out = self.cli(r, "doctor", "--json", env=self.env)
        self.assertEqual(json.loads(out.stdout)["settings"]["format_scope"], {"value": "file", "source": "user"})

    def test_legacy_claude_code_broom_config_and_githook_candidates_remain_supported(self) -> None:
        from broom import githook

        r = self.ts_repo()
        legacy_cfg = self.config_dir({"pluginConfigs": {"broom@claude-code-broom": {"options": {"format_scope": "file"}}}})
        out = json.loads(self.cli(r, "doctor", "--json", env={**self.env, "CLAUDE_CONFIG_DIR": str(legacy_cfg)}).stdout)
        self.assertEqual(out["settings"]["format_scope"], {"value": "file", "source": "user"})

        both_cfg = self.config_dir({"pluginConfigs": {
            "broom@broom": {"options": {"format_scope": "function"}},
            "broom@claude-code-broom": {"options": {"format_scope": "file"}},
        }})
        out_both = json.loads(self.cli(r, "doctor", "--json", env={**self.env, "CLAUDE_CONFIG_DIR": str(both_cfg)}).stdout)
        self.assertEqual(out_both["settings"]["format_scope"], {"value": "function", "source": "user"})

        self.assertIn("marketplaces/broom/bin/broom", githook.CANDIDATES)
        self.assertIn("marketplaces/claude-code-broom/bin/broom", githook.CANDIDATES)
        self.assertIn("${GEMINI_CONFIG_DIR:-$HOME/.gemini/config}/plugins/broom/bin/broom", githook.CANDIDATES)


if __name__ == "__main__":
    unittest.main()
