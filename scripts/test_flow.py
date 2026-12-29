"""Unit tests for orca-flow config.env loading, platform adaptation, and dispatch guards."""
import argparse
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout

import flow


class FlowConfigTests(unittest.TestCase):
    def test_defaults_when_no_config_files_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            cfg = flow.load_config(environ={}, user_config_path=p / "missing-u.env", local_config_path=p / "missing-l.env")
            self.assertEqual(cfg["roles"]["backend"], ("codex", "gpt-6.3-astra", "high"))
            self.assertEqual(cfg["roles"]["frontend"], ("antigravity", "gemini-4-neon", "high"))
            self.assertEqual(cfg["roles"]["final"], ("antigravity", "claude-opus-5-5", "high"))
            self.assertEqual(cfg["fallback"], ("codex", "gpt-6.3-astra", "xhigh"))
            self.assertEqual(cfg["gitHost"], "github")
            self.assertEqual(cfg["ciMode"], "cloud")
            self.assertEqual(cfg["prCli"], "gh")
            self.assertEqual(cfg["configFilesLoaded"], [])
            self.assertIsNone(flow.platform_note(cfg))

    def test_precedence_env_over_user_over_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            local_env = p / "local.env"
            user_env = p / "user.env"
            local_env.write_text(
                "ORCA_FLOW_BACKEND=claude:claude-sonnet-4-6:medium\n"
                "ORCA_FLOW_FRONTEND=claude:claude-sonnet-4-6:high\n"
                "ORCA_FLOW_GIT_HOST=gitlab\n",
                encoding="utf-8",
            )
            user_env.write_text(
                "# user override\n"
                "export ORCA_FLOW_BACKEND='codex:gpt-5.4:high' # inline comment\n"
                "ORCA_FLOW_GIT_HOST=gitea\n"
                "ORCA_FLOW_CI_MODE=local\n"
                "ORCA_FLOW_FALLBACK=claude:claude-opus-4-6:high\n",
                encoding="utf-8",
            )
            cfg = flow.load_config(
                environ={"ORCA_FLOW_FRONTEND": "codex:gpt-5.4:medium"},
                user_config_path=user_env,
                local_config_path=local_env,
            )
            self.assertEqual(cfg["roles"]["backend"], ("codex", "gpt-5.4", "high"))
            self.assertEqual(cfg["roles"]["frontend"], ("codex", "gpt-5.4", "medium"))
            self.assertEqual(cfg["fallback"], ("claude", "claude-opus-4-6", "high"))
            self.assertEqual(cfg["gitHost"], "gitea")
            self.assertEqual(cfg["ciMode"], "local")
            self.assertEqual(cfg["prCli"], "tea")
            self.assertEqual(len(cfg["configFilesLoaded"]), 2)
            self.assertEqual(flow.choose("final", exhausted=True, cfg=cfg), ("claude", "claude-opus-4-6", "high"))
            self.assertEqual(flow.choose("backend", fast=True, cfg=cfg), ("codex", "gpt-5.4", "medium"))

    def test_invalid_role_spec_raises_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            bad = p / "bad.env"
            bad.write_text("ORCA_FLOW_BACKEND=only-one-part\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "ORCA_FLOW_BACKEND"):
                flow.load_config(environ={}, user_config_path=bad, local_config_path=p / "none.env")

    def test_worker_preview_injects_gitea_and_custom_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            spec = p / "spec.md"
            spec.write_text("# Task\nDo a tiny fix.", encoding="utf-8")
            user_env = p / "config.env"
            user_env.write_text(
                "ORCA_FLOW_FULLSTACK=claude:claude-sonnet-4-6:high\n"
                "ORCA_FLOW_GIT_HOST=gitea\n"
                "ORCA_FLOW_CI_MODE=local\n",
                encoding="utf-8",
            )
            cfg = flow.load_config(environ={}, user_config_path=user_env, local_config_path=p / "none.env")
            args = argparse.Namespace(
                role="fullstack",
                run="test-run-1",
                spec_file=spec,
                tier="standard",
                scope="demo",
                worktree="current",
                repo=None,
                name=None,
                base_branch=None,
                item=None,
                opus_exhausted=False,
                fast=True,
                escalate=False,
                verify_catalog=False,
                launch=False,
            )
            buf = io.StringIO()
            with redirect_stdout(buf):
                ok = flow.worker(args, cfg=cfg)
            self.assertTrue(ok)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["agent"], "claude")
            self.assertEqual(payload["model"], "claude-sonnet-4-6")
            self.assertEqual(payload["effort"], "medium")
            self.assertEqual(payload["gitHost"], "gitea")
            self.assertEqual(payload["prCli"], "tea")
            self.assertIn("gitea", payload["roleBrief"])
            self.assertIn("不要硬依赖 GitHub", payload["roleBrief"])


if __name__ == "__main__":
    unittest.main()
