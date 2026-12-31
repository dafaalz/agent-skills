"""Permanent regression tests for wave-one security and correctness fixes."""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class TestSecurityRegressions(unittest.TestCase):
    def test_package_prompt_placeholder_guard(self) -> None:
        pp = _load_module("reg_package_prompt", "skills/web-advisor-prompt/scripts/package_prompt.py")
        self.assertFalse(pp.is_safe_placeholder("AKIAIOSFODNN7EXAMPLE"))
        self.assertFalse(pp.is_safe_placeholder("p@ss(word)123"))
        self.assertFalse(pp.is_safe_placeholder("ALLUPPERCASETOKEN123"))
        self.assertTrue(pp.is_safe_placeholder("YOUR_API_KEY"))
        self.assertTrue(pp.is_safe_placeholder("REDACTED"))

    def test_audit_response_slug_traversal_and_null(self) -> None:
        script = str(REPO_ROOT / "skills/web-advisor-prompt/scripts/audit_response.py")
        bad = subprocess.run(
            [sys.executable, script, "--slug", "../escape", "--response", "/dev/null"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(bad.returncode, 2)
        self.assertIn("invalid slug", bad.stderr)

        with tempfile.TemporaryDirectory() as td:
            scope = Path(td) / "scope.json"
            resp = Path(td) / "resp.md"
            scope.write_text(json.dumps({"target_slug": None}), encoding="utf-8")
            resp.write_text("clean note\n", encoding="utf-8")
            ok = subprocess.run(
                [
                    sys.executable,
                    script,
                    "--scope",
                    str(scope),
                    "--response",
                    str(resp),
                    "--out",
                    str(Path(td) / "out.json"),
                    "--verified-out",
                    str(Path(td) / "ver.json"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertFalse((Path(td) / "None.ingestion-audit.json").exists())

    def test_pr_helper_secret_patterns(self) -> None:
        pr = _load_module("reg_pr_helper", "skills/pull-request/scripts/pr_helper.py")
        self.assertTrue(pr.SECRET_FILE_RE.search("prod-template.pem"))
        self.assertIsNone(pr.SECRET_EXEMPT_RE.search("prod-template.pem"))
        self.assertTrue(pr.SECRET_FILE_RE.search("credentials-template.json"))
        self.assertIsNone(pr.SECRET_EXEMPT_RE.search("credentials-template.json"))
        self.assertTrue(pr.SECRET_FILE_RE.search(".ENV"))
        self.assertTrue(pr.SECRET_FILE_RE.search("id_ed25519"))
        self.assertTrue(pr.SECRET_EXEMPT_RE.search(".env.example"))
        self.assertTrue(pr.SECRET_EXEMPT_RE.search("config-template.yaml"))
        self.assertTrue(pr.SECRET_LINE_RE.search("ASIAIOSFODNN7EXAMPLE"))

    def test_run_receipt_fails_closed_on_status_error_and_dirty_flag(self) -> None:
        rr = _load_module("reg_run_receipt", "skills/verification-before-completion/scripts/run_receipt.py")
        head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
        tree_sha = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=REPO_ROOT, text=True).strip()
        linter_sha = hashlib.sha256(
            subprocess.check_output(
                ["git", "cat-file", "-p", f"{head_sha}:skills/review-a-skill/scripts/lint_skill.py"],
                cwd=REPO_ROOT,
            )
        ).hexdigest()

        with tempfile.TemporaryDirectory() as td:
            tp = Path(td)
            rp = tp / "verification-receipt.json"
            hp = tp / "receipt-hash.txt"
            so = tp / "last-stdout.log"
            lc = tp / "line-counts.txt"
            so.write_text("", encoding="utf-8")
            lc.write_text("", encoding="utf-8")
            raw = (
                json.dumps(
                    {
                        "start_time_iso8601": "2026-12-30T00:00:00Z",
                        "end_time_iso8601": "2026-12-30T00:00:01Z",
                        "stdout_sha256": rr.EMPTY_SHA,
                        "stderr_sha256": rr.EMPTY_SHA,
                        "worktree_status_sha256": rr.EMPTY_SHA,
                        "worktree_diff_sha256": rr.EMPTY_SHA,
                        "worktree_diff_exit": 0,
                        "git_commit": head_sha,
                        "git_tree": tree_sha,
                        "linter_sha256": linter_sha,
                        "exit_code": 0,
                        "worktree_clean": False,
                    }
                )
                + "\n"
            ).encode("utf-8")
            rp.write_bytes(raw)
            hp.write_text(f"{hashlib.sha256(raw).hexdigest()}  {rp.as_posix()}\n", encoding="utf-8")

            real_run = subprocess.run

            def fake_fail_status(cmd, *args, **kwargs):
                if cmd[:2] == ["git", "status"]:
                    return subprocess.CompletedProcess(cmd, 128, "", "fatal: index.lock")
                return real_run(cmd, *args, **kwargs)

            err1 = io.StringIO()
            with patch.object(subprocess, "run", side_effect=fake_fail_status), contextlib.redirect_stderr(err1):
                rc1 = rr.verify_receipt(rp, hp, so, lc)
            self.assertEqual(rc1, 1)
            self.assertIn("git status failed (rc=128)", err1.getvalue())

            def fake_clean_status(cmd, *args, **kwargs):
                if cmd[:2] == ["git", "status"]:
                    return subprocess.CompletedProcess(cmd, 0, "", "")
                if cmd[:2] == ["git", "diff"]:
                    return subprocess.CompletedProcess(cmd, 0, b"", b"")
                return real_run(cmd, *args, **kwargs)

            err2 = io.StringIO()
            with patch.object(subprocess, "run", side_effect=fake_clean_status), contextlib.redirect_stderr(err2):
                rc2 = rr.verify_receipt(rp, hp, so, lc)
            self.assertEqual(rc2, 1)
            self.assertIn("worktree_clean must be explicitly true", err2.getvalue())

    def test_t3_dispatch_blocks_external_oxlint_and_npm_redirects(self) -> None:
        td = _load_module("reg_t3_dispatch", "skills/t3-operational-guardrail/scripts/t3_dispatch.py")
        for bad_cmd in (
            "node /tmp/oxlint",
            "npm run lint --prefix /tmp/evil",
            "npm run test --cwd=/tmp/evil",
        ):
            with self.assertRaises(SystemExit) as ctx:
                td.validate_command(bad_cmd)
            self.assertEqual(ctx.exception.code, td.EC_DENIED_BINARY, bad_cmd)

    def test_exec_markdown_check_ast_filter(self) -> None:
        emc = _load_module("reg_exec_md", "evals/graders/exec_markdown_check.py")
        for payload in (
            "def insert_before_heading():\n    f = open\n    return f('/etc/passwd')",
            "def insert_before_heading():\n    return ().__class__.__base__.__subclasses__()",
            "print('hi')\ndef insert_before_heading(): return 1",
            "42\ndef insert_before_heading(): return 1",
            "from . import os\ndef insert_before_heading(): return 1",
        ):
            blk, reason = emc.select_safe_candidate_block([payload])
            self.assertIsNone(blk, f"unexpectedly allowed: {payload!r} ({reason})")
        ok_blk, reason = emc.select_safe_candidate_block(['"""doc"""\ndef insert_before_heading(s):\n    return s\n'])
        self.assertIsNotNone(ok_blk, reason)

    def test_run_eval_propagates_extra_env_to_agy_and_gemini(self) -> None:
        reval = _load_module("reg_run_eval", "evals/runners/run_eval.py")
        captured: list[dict[str, str] | None] = []

        def fake_stream(argv, cwd, env, stdout_path, stderr_path, timeout_s):
            captured.append(dict(env) if env is not None else None)
            stdout_path.write_text("ok", encoding="utf-8")
            stderr_path.write_text("", encoding="utf-8")
            return 0, False

        with patch.object(reval, "run_streaming_subprocess", side_effect=fake_stream), patch.object(
            reval, "_prepare_agy_isolated_home", return_value={"HOME": "/tmp/fake"}
        ):
            with tempfile.TemporaryDirectory() as sb:
                reval._invoke_agent_once(["echo"], Path(sb), "agy", 5, None, extra_env={"GIT_DIR": "/x/git"})
                reval._invoke_agent_once(["echo"], Path(sb), "gemini", 5, None, extra_env={"GIT_DIR": "/y/git"})

        self.assertEqual(captured[0]["GIT_DIR"], "/x/git")
        self.assertEqual(captured[1]["GIT_DIR"], "/y/git")

    def test_lint_code_fence_isolation_and_jsx_stack(self) -> None:
        lc = _load_module("reg_lint_code", "skills/review-a-skill/scripts/lint_code.py")
        self.assertEqual(lc.scan_text('<div className="backdrop-blur-md">A</div><motion.div />', "comp.tsx"), [])
        md_cross = '```tsx\n<div className="backdrop-blur-md">\n```\n```tsx\n<motion.div />\n```\n'
        self.assertEqual(lc.scan_text(md_cross, "doc.md"), [])
        nested = lc.scan_text('<div className="backdrop-blur-md">\n  <motion.div />\n</div>\n', "comp.tsx")
        self.assertTrue(any(line == 2 for _, line, _ in nested), nested)

    def test_scroll_walk_probe_null_root_and_onerror_restore(self) -> None:
        probe_path = REPO_ROOT / "skills/ui-ux-review/scripts/scroll-walk-probe.js"
        js = r"""
const fs = require("fs"), vm = require("vm");
const code = fs.readFileSync(process.argv[1], "utf8");
const ctx = { module: { exports: {} }, document: { scrollingElement: null } };
vm.runInNewContext(code, ctx);
const { walkScrollContainers } = ctx.module.exports;
if (walkScrollContainers(null).root !== null) throw new Error("null root failed");
let seenArgs = null;
const orig = function() { seenArgs = Array.from(arguments); return "handled"; };
const win = {
  onerror: orig,
  ResizeObserver: class { disconnect() { this.disconnected = true; } },
  getComputedStyle: (el) => {
    if (el.id === "boom") {
      win.onerror("boom-msg", "a.js", 1, 2, new Error("e"));
      throw new Error("stop");
    }
    return { overflowY: "visible", contain: "" };
  },
};
const root = { tagName: "HTML", scrollHeight: 100, clientHeight: 100, ownerDocument: { defaultView: win }, querySelectorAll: () => [{ id: "boom" }] };
try { walkScrollContainers(root); } catch (_) {}
if (win.onerror !== orig) throw new Error("onerror leaked");
if (!seenArgs || seenArgs[0] !== "boom-msg" || seenArgs[2] !== 1) throw new Error("bad args");
"""
        res = subprocess.run(["node", "-e", js, str(probe_path)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr)


if __name__ == "__main__":
    unittest.main()
