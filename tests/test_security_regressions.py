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
            root = Path(td)
            state_dir = root / ".agents" / "state" / "web-advisor-prompt"
            scope = root / "scope.json"
            resp = root / "resp.md"
            scope.write_text(json.dumps({"target_slug": None}), encoding="utf-8")
            resp.write_text("clean note\n", encoding="utf-8")
            ok = subprocess.run(
                [
                    sys.executable,
                    script,
                    "--repo-root",
                    str(root),
                    "--scope",
                    str(scope),
                    "--response",
                    str(resp),
                    "--out",
                    str(state_dir / "out.json"),
                    "--verified-out",
                    str(state_dir / "ver.json"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertFalse((state_dir / "None.ingestion-audit.json").exists())

            escape = subprocess.run(
                [
                    sys.executable,
                    script,
                    "--repo-root",
                    str(root),
                    "--response",
                    str(resp),
                    "--out",
                    str(root / "escape.json"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(escape.returncode, 2)
            self.assertFalse((root / "escape.json").exists())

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
        with patch.object(td, "verify_runtime_attestation", return_value=True):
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

    def test_t3_worktree_queue_locks_and_corruption(self) -> None:
        wq = _load_module("reg_t3_wq", "skills/t3-operational-guardrail/scripts/t3_worktree_queue.py")
        with tempfile.TemporaryDirectory() as td:
            wq.QUEUE_DIR = Path(td)
            wq.LOCK_FILE = wq.QUEUE_DIR / "locked_units.json"
            wq.LOCK_MUTEX = wq.QUEUE_DIR / "locked_units.lock"
            wq.register_semantic_unit("s1", "u1", ["./README.md"])
            with self.assertRaises(SystemExit) as overlap:
                wq.register_semantic_unit("s2", "u2", ["README.md"])
            self.assertEqual(overlap.exception.code, 81)
            with self.assertRaises(SystemExit) as hijack:
                wq.register_semantic_unit("s2", "u1", ["LICENSE"])
            self.assertEqual(hijack.exception.code, 81)
            wq.LOCK_FILE.write_text("{corrupt", encoding="utf-8")
            with self.assertRaises(SystemExit) as corrupt:
                wq.load_locks()
            self.assertEqual(corrupt.exception.code, 81)

    def test_t3_acp_gateway_per_session_pin_and_manifest_fail_closed(self) -> None:
        gw = _load_module("reg_t3_gw", "skills/t3-operational-guardrail/scripts/t3_acp_gateway.py")
        with tempfile.TemporaryDirectory() as td:
            gw.LEDGER_DIR = Path(td)
            gw.append_ledger("sess_a", {"event": 1})
            gw.append_ledger("sess_b", {"event": 1})
            pa = gw._safe_session_path("pinned-", "sess_a", ".sha256")
            pb = gw._safe_session_path("pinned-", "sess_b", ".sha256")
            self.assertNotEqual(pa, pb)
            la = gw._safe_session_path("enforcement-", "sess_a", ".jsonl")
            pa.write_text("0" * 64 + "\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                gw.get_last_line_hash(la, pa)
            with self.assertRaises(ValueError):
                gw._safe_session_path("enforcement-", "../evil", ".jsonl")
            bad_m = Path(td) / "bad.json"
            bad_m.write_text("{bad", encoding="utf-8")
            with patch.object(gw, "verify_runtime_attestation", return_value=True):
                res = gw.handle_tool_call("sess_a", "edit_file", {"path": "x"}, manifest_path=bad_m)
            self.assertEqual(res["status"], "denied")
            self.assertEqual(res["exit_code"], 80)

    def test_t3_approval_digest_quoting_and_traversal(self) -> None:
        ta = _load_module("reg_t3_ta", "skills/t3-operational-guardrail/scripts/t3_approval.py")
        self.assertNotEqual(ta.compute_cmd_digest('rm "a b"'), ta.compute_cmd_digest("rm a b"))
        self.assertFalse(ta.verify_token("../../escape", "git status"))

    def test_t3_dispatch_oxlint_workspace_walk_and_corrupt_budget(self) -> None:
        td_mod = _load_module("reg_t3_td2", "skills/t3-operational-guardrail/scripts/t3_dispatch.py")
        with tempfile.TemporaryDirectory() as root_s:
            root = Path(root_s).resolve()
            (root / ".git").mkdir()
            pnpm_bin = root / "node_modules" / ".pnpm" / "oxlint@1.0.0" / "node_modules" / "oxlint" / "bin" / "oxlint"
            pnpm_bin.parent.mkdir(parents=True)
            pnpm_bin.write_text("#!/usr/bin/env node\n", encoding="utf-8")
            dot_bin = root / "node_modules" / ".bin"
            dot_bin.mkdir(parents=True)
            (dot_bin / "oxlint").symlink_to(pnpm_bin)
            subdir = root / "packages" / "app"
            subdir.mkdir(parents=True)
            evil_dir = root / "outside"
            evil_dir.mkdir()
            evil_target = evil_dir / "oxlint"
            evil_target.write_text("evil", encoding="utf-8")

            import os

            old_cwd = Path.cwd()
            try:
                with patch.object(td_mod, "verify_runtime_attestation", return_value=True):
                    os.chdir(root)
                    td_mod.validate_command("node node_modules/.bin/oxlint")
                    os.chdir(subdir)
                    td_mod.validate_command("node ../../node_modules/.bin/oxlint")
                    with self.assertRaises(SystemExit) as ctx:
                        td_mod.validate_command(f"node {evil_target}")
                    self.assertEqual(ctx.exception.code, td_mod.EC_DENIED_BINARY)
            finally:
                os.chdir(old_cwd)

        with tempfile.TemporaryDirectory() as fake_t3:
            old_root = td_mod.T3_ROOT
            td_mod.T3_ROOT = Path(fake_t3)
            try:
                bdir = Path(fake_t3) / "sessions" / "sess1"
                bdir.mkdir(parents=True)
                (bdir / "iteration_counter.json").write_text("{corrupt", encoding="utf-8")
                with self.assertRaises(SystemExit) as corrupt:
                    td_mod.check_iteration_budget("sess1")
                self.assertEqual(corrupt.exception.code, td_mod.EC_LOOP_BUDGET_EXCEEDED)
                with self.assertRaises(SystemExit) as trav:
                    td_mod.check_iteration_budget("../escape")
                self.assertEqual(trav.exception.code, td_mod.EC_LOOP_BUDGET_EXCEEDED)
            finally:
                td_mod.T3_ROOT = old_root

    def test_verify_motion_scale_regex_and_unslop_line_numbers(self) -> None:
        vm = _load_module("reg_vm", "skills/ui-motion/scripts/verify_motion.py")
        self.assertIsNone(vm.LAYOUT_RE.search("transform: scale(0.5);"))
        self.assertIsNone(vm.LAYOUT_RE.search("transform: scale(1.0);"))
        self.assertIsNotNone(vm.LAYOUT_RE.search("transform: scale(0);"))
        self.assertIsNotNone(vm.LAYOUT_RE.search("transform: scale(0.0);"))

        ur = _load_module("reg_ur", "skills/unslop/scripts/unslop_rules.py")
        sample = "baris 1\n```txt\na\nb\nc\n```\nbaris tujuh \u2014 salah\n"
        errs = ur.check_hygiene(sample, "technical-prose", "doc.md")
        self.assertTrue(any(e.startswith("doc.md:7 ") for e in errs), errs)

    def test_verify_unslop_sh_dynamic_fences_and_find_polluter_globstar(self) -> None:
        import os

        with tempfile.TemporaryDirectory() as td:
            tp = Path(td)
            doc = tp / "doc.md"
            before = tp / "before.md"
            content = "Price $5 and $10.\n\n````md\n```js\nconst x = 1;\n```\n````\n\n~~~sh\necho hi\n~~~\n"
            before.write_text(content, encoding="utf-8")
            doc.write_text(content, encoding="utf-8")
            sh_script = str(REPO_ROOT / "skills/unslop/scripts/verify_unslop.sh")
            ok = subprocess.run(["bash", sh_script, "--check-boundaries", str(doc), "--before", str(before)], capture_output=True, text=True, check=False)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            doc.write_text(content.replace("const x = 1;", "const x = 2;"), encoding="utf-8")
            bad = subprocess.run(["bash", sh_script, "--check-boundaries", str(doc), "--before", str(before)], capture_output=True, text=True, check=False)
            self.assertNotEqual(bad.returncode, 0)

            (tp / "src" / "a").mkdir(parents=True)
            (tp / "src" / "a" / "foo.test.ts").write_text("// t\n", encoding="utf-8")
            bin_dir = tp / "bin"
            bin_dir.mkdir()
            fake_npm = bin_dir / "npm"
            fake_npm.write_text("#!/bin/sh\ntouch .polluted\n", encoding="utf-8")
            fake_npm.chmod(0o755)
            env = dict(os.environ, PATH=f"{bin_dir}:{os.environ['PATH']}")
            fp_script = str(REPO_ROOT / "skills/systematic-debugging/scripts/find-polluter.sh")
            r1 = subprocess.run(["bash", fp_script, ".polluted", "src/**/*.test.ts"], cwd=tp, env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r1.returncode, 1)
            self.assertIn("FOUND POLLUTER!", r1.stdout)
            r2 = subprocess.run(["bash", fp_script, ".polluted", "src/**/*.test.ts"], cwd=tp, env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r2.returncode, 2)

    def test_spring_budget_strips_all_non_compositor_keys(self) -> None:
        mod_url = (REPO_ROOT / "skills/ui-motion/fixtures/spring-budget.ts").as_uri()
        js = (
            f'import {{ compositorTarget }} from "{mod_url}";'
            'process.env.NODE_ENV = "production";'
            'const out = compositorTarget({ width: 10, height: 20, transform: "scale(1)" });'
            'if ("width" in out || "height" in out || out.transform !== "scale(1)") process.exit(1);'
        )
        res = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_wave4_dispatch_router_and_brief_lint(self) -> None:
        td = _load_module("reg_t3_td_w4", "skills/t3-operational-guardrail/scripts/t3_dispatch.py")
        self.assertTrue(td.is_secret_path(".env:backup"))
        self.assertTrue(td.is_secret_path("HEAD:.env"))
        self.assertTrue(td.is_secret_path("id_rsa:copy"))
        with patch.object(td, "verify_runtime_attestation", return_value=True):
            for bad_url in ("https://allowed.com@evil.com/x", "https://evil.com#https://allowed.com", "https://evil.com"):
                with self.assertRaises(SystemExit) as ctx:
                    td.validate_network_tool("read_url_content", bad_url, allowed_hosts=["allowed.com"])
                self.assertEqual(ctx.exception.code, 76)
            td.validate_network_tool("read_url_content", "https://allowed.com?x=1", allowed_hosts=["allowed.com"])

        tr = _load_module("reg_t3_tr_w4", "skills/t3-operational-guardrail/scripts/t3_router.py")
        with tempfile.TemporaryDirectory() as d:
            tr.STATE_FILE = Path(d) / "state.json"
            tr.STATE_FILE.write_text("{corrupt", encoding="utf-8")
            self.assertEqual(tr.load_state()["circuits"][tr.PRIMARY_MODEL]["state"], "OPEN")

        tbl = _load_module("reg_t3_bl_w4", "skills/t3-operational-guardrail/scripts/t3-brief-lint.py")
        with tempfile.TemporaryDirectory() as d:
            bp = Path(d) / "b.json"
            bp.write_text(json.dumps({"mode": "implement", "targets": [123], "allowed_tools": ["view_file"]}), encoding="utf-8")
            self.assertEqual(tbl.lint_brief(bp), 85)
            bp.write_text(json.dumps({"mode": "implement", "targets": ["a/../b.txt"], "allowed_tools": ["view_file"]}), encoding="utf-8")
            self.assertEqual(tbl.lint_brief(bp), 85)

    def test_wave4_evals_lint_audit_and_motion(self) -> None:
        cab = _load_module("reg_cab_w4", "evals/runners/compare_ab.py")
        self.assertEqual(cab.compare_matrices({"a": [True, True, True]}, {"b": [True, True, True]}, min_k=3)["verdict"], "UNBALANCED_OR_INCOMPLETE_RUNS")
        self.assertEqual(cab.main(["compare_ab.py", "a.json"]), 2)

        jg = _load_module("reg_jg_w4", "evals/graders/judge.py")
        crit = jg.Criterion(id="c1", question="q", require_quote_when_true=True)
        ok, rows = jg.verify_judge_output(json.dumps({"results": [{"id": "c1", "pass": True, "quote": None, "reason": "r"}]}), "The value is none.", [crit])
        self.assertFalse(ok)
        self.assertFalse(rows[0]["grounded"])

        ar = _load_module("reg_ar_w4", "skills/web-advisor-prompt/scripts/audit_response.py")
        self.assertFalse(any(p.search('sed "s/a/b/" f && rm -r d') for p, _ in ar.GNU_PATTERNS))
        self.assertTrue(any(p.search("grep -r -P foo file.txt") for p, _ in ar.GNU_PATTERNS))

        ls = _load_module("reg_ls_w4", "skills/review-a-skill/scripts/lint_skill.py")
        with tempfile.TemporaryDirectory() as d:
            sd = Path(d) / "myskill"
            (sd / "references").mkdir(parents=True)
            fnd = ls.check_references(sd, "See references/../../outside.md for info.")
            self.assertTrue(any("escapes references directory" in x.message for x in fnd), fnd)

        vm = _load_module("reg_vm_w4", "skills/ui-motion/scripts/verify_motion.py")
        with tempfile.TemporaryDirectory() as d:
            rd = Path(d)
            (rd / "gate.json").write_text("[]", encoding="utf-8")
            self.assertTrue(any("JSON object" in e for e in vm.check_author(rd, [])))
        self.assertIsNotNone(vm.ANCHOR_SCALE_RE.search('<button active:scale-95 role="combobox" />'))

        with tempfile.TemporaryDirectory() as d:
            sub = Path(d) / 'dir"quote'
            (sub / "backend").mkdir(parents=True)
            (sub / "backend" / "package.json").write_text("{}", encoding="utf-8")
            out = subprocess.check_output(
                ["bash", str(REPO_ROOT / "skills/upsert-codebase-docs/scripts/scan-topology.sh")],
                cwd=sub,
                text=True,
            )
            parsed = json.loads(out)
            self.assertTrue(parsed["directory"].endswith('dir"quote'))
            self.assertIn("backend/package.json", parsed["manifests"])

    def test_scan_topology_bash32_precedence_and_runtime_versions(self) -> None:
        script = str(REPO_ROOT / "skills/upsert-codebase-docs/scripts/scan-topology.sh")
        shell = "/bin/bash" if Path("/bin/bash").is_file() else "bash"
        with tempfile.TemporaryDirectory() as td:
            empty_dir = Path(td) / "empty"
            empty_dir.mkdir()
            d_empty = json.loads(subprocess.check_output([shell, script, str(empty_dir)], text=True))
            self.assertEqual(d_empty["topology"], "single-root")
            self.assertEqual(d_empty["manifests"], [])
            self.assertEqual(d_empty["runtime_versions"], {})
            self.assertEqual(d_empty["recommended_targets"], ["AGENTS.md", "CODEBASE.md"])

            mono_tauri = Path(td) / "mono_tauri"
            (mono_tauri / "src-tauri").mkdir(parents=True)
            (mono_tauri / "src-tauri" / "Cargo.toml").write_text('[package]\nname="app"\n', encoding="utf-8")
            (mono_tauri / "package.json").write_text(
                json.dumps({"workspaces": ["packages/*"], "engines": {"node": ">=22"}}),
                encoding="utf-8",
            )
            d_mt = json.loads(subprocess.check_output([shell, script, str(mono_tauri)], text=True))
            self.assertEqual(d_mt["topology"], "monorepo-workspace")
            self.assertEqual(d_mt["runtime_versions"]["node"], ">=22")
            self.assertTrue(all(" " not in t for t in d_mt["recommended_targets"]))

    def test_review_a_skill_validators_hardened(self) -> None:
        ls = _load_module("reg_ls_b3", "skills/review-a-skill/scripts/lint_skill.py")
        _, unclosed = ls.compute_outside_fence_mask(["```zsh", "echo hi"])
        self.assertEqual(unclosed, 1)
        self.assertEqual(ls.REF_LINK_RE.findall("See .agents/references/auth.md"), [])
        self.assertTrue(
            ls.check_r13(
                ["## Anti-patterns", "", "| ID | Title | Pattern description | Why it fails | Concrete fix |", "|---|---|---|---|---|"],
                [True] * 5,
                require_section=True,
            )
        )
        self.assertEqual(len(ls.scan_fuzzy_criterion_line("Completion criterion. Verify `ensure` runs.", 5)), 1)
        f_r9, _ = ls.check_steps_and_r9(["### Step 1. Check", "Completion criterion.", "- Ensure it works."], [True] * 3, True)
        self.assertTrue(any(x.category == "r9" for x in f_r9))

        lc = _load_module("reg_lc_b3", "skills/review-a-skill/scripts/lint_code.py")
        md = "```python\nx = 1\n```\nprose\n```tsx\n<motion.div animate={{ width: 200 }} />\n```\n"
        self.assertEqual(len(lc.scan_text(md, "doc.md")), 1)
        self.assertEqual(len(lc.scan_text('<div onClick={() => fn()} className="backdrop-blur-md"><motion.div /></div>', "c.tsx")), 1)
        self.assertEqual(len(lc.scan_text(".a { container-type: inline-size; grid-template-columns: subgrid; }", "a.css")), 1)
        self.assertEqual(len(lc.scan_text('<motion.div className="backdrop-blur-md" transition={{ type: "spring" }} />', "b.tsx")), 1)

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            subprocess.run(["git", "init"], cwd=repo, capture_output=True, check=True)
            (repo / "scripts").mkdir(parents=True)
            (repo / "scripts" / "check_validator_independence.py").write_text(
                (REPO_ROOT / "scripts/check_validator_independence.py").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            (repo / "skills" / "unslop" / "scripts").mkdir(parents=True)
            (repo / "skills" / "unslop" / "SKILL.md").write_text("# s\n", encoding="utf-8")
            (repo / "skills" / "unslop" / "scripts" / "unslop_rules.py").write_text("x = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "skills/unslop/SKILL.md", "skills/unslop/scripts/unslop_rules.py"], cwd=repo, check=True)
            hook = subprocess.run(
                ["sh", str(REPO_ROOT / "skills/review-a-skill/scripts/pre-commit-check.sh")],
                cwd=repo,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(hook.returncode, 1)
            self.assertIn("Validator Independence violation", hook.stderr)

            subprocess.run(["git", "reset"], cwd=repo, check=True)
            (repo / "evals" / "graders").mkdir(parents=True)
            (repo / "evals" / "graders" / "checks.py").write_text("y = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "skills/unslop/SKILL.md", "evals/graders/checks.py"], cwd=repo, check=True)
            hook2 = subprocess.run(
                ["sh", str(REPO_ROOT / "skills/review-a-skill/scripts/pre-commit-check.sh")],
                cwd=repo,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(hook2.returncode, 1)

    def test_batch4_redaction_fence_and_validate_prompt(self) -> None:
        pp = _load_module("reg_pp_b4", "skills/web-advisor-prompt/scripts/package_prompt.py")
        lines, _ = pp.redact_lines(
            ["DB_PASSWORD=$2b$12$realhashsecret", "OPENAI_API_KEY=rawsecret12345", "password = match.group(2)"]
        )
        self.assertNotIn("realhashsecret", lines[0])
        self.assertNotIn("rawsecret12345", lines[1])
        self.assertEqual(lines[2], "password = match.group(2)")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "k.pem").write_text(
                "-----BEGIN RSA PRIVATE KEY-----\nSECRETBODYLINE1\nSECRETBODYLINE2\n-----END RSA PRIVATE KEY-----\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                pp.build_context_blocks(["k.pem:2-3"], root)
            (root / "k.txt").write_text(
                "-----BEGIN RSA PRIVATE KEY-----\nSECRETBODYLINE1\nSECRETBODYLINE2\n-----END RSA PRIVATE KEY-----\n",
                encoding="utf-8",
            )
            xml, cnt = pp.build_context_blocks(["k.txt:2-3"], root, allow_untracked=True)
            self.assertNotIn("SECRETBODYLINE1", xml)
            self.assertEqual(cnt, 2)

        ar = _load_module("reg_ar_b4", "skills/web-advisor-prompt/scripts/audit_response.py")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            md = root / "r.md"
            sed_gnu = "se" + "d --in-place s/a/b/ f"
            md.write_text(
                'Contrast 4.5:1 stays valid.\n```python title="a.py"\nx = 1\n```\n```bash\n' + sed_gnu + "\n```\n",
                encoding="utf-8",
            )
            rep, _ = ar.audit_response(md, root)
            sc = rep["status_counts"]
            self.assertEqual(sc.get("HALLUCINATED_LINE", 0), 0)
            self.assertEqual(sc.get("PLATFORM_INVALID", 0), 1)

        vp = _load_module("reg_vp_b4", "skills/product-research-advisor/scripts/validate_prompt.py")
        p = vp._valid_prompt("en")
        self.assertTrue(vp.validate_prompt_text(p.replace("\nSTOP\n", "\nNever STOP asking.\n"), "en"))
        self.assertTrue(vp.validate_prompt_text(p.replace("</user_brief>", "(summarize the user goal)\n</user_brief>"), "en"))
        self.assertTrue(
            vp.validate_prompt_text(
                p.replace(
                    "Run live web search to verify current regional pricing and stock. Never fabricate SKUs; flag unverified specs and pushback on impossible constraints.",
                    "verify",
                ),
                "en",
            )
        )
        self.assertTrue(vp.validate_prompt_text(p.replace("</final_verdict_contract>", "- #5 extra\n</final_verdict_contract>"), "en"))

    def test_check_validator_independence_modes(self) -> None:
        cvi = str(REPO_ROOT / "scripts/check_validator_independence.py")
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            env = {
                "PATH": subprocess.os.environ["PATH"],
                "GIT_AUTHOR_NAME": "Test",
                "GIT_AUTHOR_EMAIL": "t@example.com",
                "GIT_COMMITTER_NAME": "Test",
                "GIT_COMMITTER_EMAIL": "t@example.com",
            }
            subprocess.run(["git", "init"], cwd=repo, capture_output=True, check=True, env=env)
            (repo / "skills" / "demo").mkdir(parents=True)
            (repo / "scripts").mkdir(parents=True)
            (repo / "skills" / "demo" / "SKILL.md").write_text("# v1\n", encoding="utf-8")
            subprocess.run(["git", "add", "skills/demo/SKILL.md"], cwd=repo, check=True, env=env)
            subprocess.run(["git", "commit", "-m", "init"], cwd=repo, capture_output=True, check=True, env=env)
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()

            # Valid skill-only commit
            (repo / "skills" / "demo" / "SKILL.md").write_text("# v2\n", encoding="utf-8")
            subprocess.run(["git", "add", "skills/demo/SKILL.md"], cwd=repo, check=True, env=env)
            subprocess.run(["git", "commit", "-m", "docs"], cwd=repo, capture_output=True, check=True, env=env)
            c2 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()

            # Self-edit violation (SKILL.md + scripts/check_validator_independence.py)
            (repo / "skills" / "demo" / "SKILL.md").write_text("# v3\n", encoding="utf-8")
            (repo / "scripts" / "check_validator_independence.py").write_text("# x\n", encoding="utf-8")
            subprocess.run(["git", "add", "skills/demo/SKILL.md", "scripts/check_validator_independence.py"], cwd=repo, check=True, env=env)
            self.assertEqual(subprocess.run([sys.executable, cvi, "--staged", "--repo-root", str(repo)], capture_output=True, text=True).returncode, 1)
            subprocess.run(["git", "commit", "-m", "bad"], cwd=repo, capture_output=True, check=True, env=env)
            c3 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()

            # PR range catches c3
            ev_pr = repo / "ev_pr.json"
            ev_pr.write_text(json.dumps({"pull_request": {"base": {"sha": c1}, "head": {"sha": c3}}}), encoding="utf-8")
            self.assertEqual(
                subprocess.run([sys.executable, cvi, "--github-event", "--repo-root", str(repo)], env=dict(env, GITHUB_EVENT_NAME="pull_request", GITHUB_EVENT_PATH=str(ev_pr)), capture_output=True, text=True).returncode,
                1,
            )

            # Normal push passes c1..c2
            ev_push_ok = repo / "ev_push_ok.json"
            ev_push_ok.write_text(json.dumps({"before": c1, "after": c2, "commits": [{"id": c2}]}), encoding="utf-8")
            self.assertEqual(
                subprocess.run([sys.executable, cvi, "--github-event", "--repo-root", str(repo)], env=dict(env, GITHUB_EVENT_NAME="push", GITHUB_EVENT_PATH=str(ev_push_ok)), capture_output=True, text=True).returncode,
                0,
            )

            # Zero-SHA push falls back to commits[].id and catches c3
            ev_zero = repo / "ev_zero.json"
            ev_zero.write_text(json.dumps({"before": "0" * 40, "after": c3, "commits": [{"id": c3}]}), encoding="utf-8")
            self.assertEqual(
                subprocess.run([sys.executable, cvi, "--github-event", "--repo-root", str(repo)], env=dict(env, GITHUB_EVENT_NAME="push", GITHUB_EVENT_PATH=str(ev_zero)), capture_output=True, text=True).returncode,
                1,
            )

            # Force-push (non-ancestor before SHA) with empty commits still checks non-zero after (c3)
            ev_force = repo / "ev_force.json"
            ev_force.write_text(json.dumps({"before": "a" * 40, "after": c3, "commits": []}), encoding="utf-8")
            force_res = subprocess.run([sys.executable, cvi, "--github-event", "--repo-root", str(repo)], env=dict(env, GITHUB_EVENT_NAME="push", GITHUB_EVENT_PATH=str(ev_force)), capture_output=True, text=True)
            self.assertEqual(force_res.returncode, 1)
            self.assertIn(c3, force_res.stderr)

            # Empty commits with zero after fails closed
            ev_empty = repo / "ev_empty.json"
            ev_empty.write_text(json.dumps({"before": "a" * 40, "after": "0" * 40, "commits": []}), encoding="utf-8")
            self.assertEqual(
                subprocess.run([sys.executable, cvi, "--github-event", "--repo-root", str(repo)], env=dict(env, GITHUB_EVENT_NAME="push", GITHUB_EVENT_PATH=str(ev_empty)), capture_output=True, text=True).returncode,
                1,
            )

            # Malformed pull_request base/head non-dict fails cleanly without AttributeError
            ev_bad_pr = repo / "ev_bad_pr.json"
            ev_bad_pr.write_text(json.dumps({"pull_request": {"base": "not-a-dict", "head": {"sha": c2}}}), encoding="utf-8")
            bad_pr_res = subprocess.run([sys.executable, cvi, "--github-event", "--repo-root", str(repo)], env=dict(env, GITHUB_EVENT_NAME="pull_request", GITHUB_EVENT_PATH=str(ev_bad_pr)), capture_output=True, text=True)
            self.assertEqual(bad_pr_res.returncode, 1)
            self.assertNotIn("AttributeError", bad_pr_res.stderr)
            self.assertIn("Invalid base/head object", bad_pr_res.stderr)

    def test_package_prompt_and_audit_response_tier1(self) -> None:
        pp = _load_module("reg_pp_t1", "skills/web-advisor-prompt/scripts/package_prompt.py")
        ar = _load_module("reg_ar_t1", "skills/web-advisor-prompt/scripts/audit_response.py")

        # Denylist vs allowed markdown/template
        for blocked in (".env", ".env.local", ".npmrc", "prod.pem", "id_ed25519", "credentials-template.json", "service_account.yaml"):
            self.assertIsNotNone(pp.is_denied_sensitive_path(blocked), blocked)
        for allowed in (".env.example", "docs/credentials-hygiene.md", "src/secret_scanner.py"):
            self.assertIsNone(pp.is_denied_sensitive_path(allowed), allowed)

        # Entropy catches mixed high-entropy token, skips SHA-256 hex digest
        hex_digest = "a3f5c91e0b2d478961c4e8f0a2b4c6d8e0f1a3b5c7d9e1f3a5b7c9d1e3f5a7b9"
        self.assertFalse(pp.is_high_entropy_secret(hex_digest))
        self.assertTrue(pp.is_high_entropy_secret("K9#mP2!xQ7@zL4$vR8&nW1"))

        # Redacted JSON secret remains valid JSON with balanced quotes
        red_json_lines, red_json_count = pp.redact_lines(['{"token": "K9#mP2!xQ7@zL4$vR8&nW1"}'])
        self.assertEqual(red_json_count, 1)
        self.assertEqual(json.loads(red_json_lines[0]), {"token": "[REDACTED]"})

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run(["git", "init"], cwd=root, capture_output=True, check=True)
            (root / ".gitignore").write_text("ignored.txt\n", encoding="utf-8")
            (root / "tracked.txt").write_text("ok line\n", encoding="utf-8")
            (root / "untracked.txt").write_text("new draft\n", encoding="utf-8")
            (root / "ignored.txt").write_text("nope\n", encoding="utf-8")
            subprocess.run(["git", "add", ".gitignore", "tracked.txt"], cwd=root, check=True)

            out_dir = root / "scratch" / "advisor_prompts"
            state_dir = root / ".agents" / "state" / "web-advisor-prompt"

            with self.assertRaises(ValueError):
                pp.build_context_blocks(["untracked.txt"], root, allow_untracked=False)
            self.assertIn("new draft", pp.build_context_blocks(["untracked.txt"], root, allow_untracked=True)[0])
            with self.assertRaises(ValueError):
                pp.build_context_blocks(["ignored.txt"], root, allow_untracked=True)

            # Without --write-latest, singleton files are not written
            pp.assemble_payload(
                slug="slug_one", profile="adversarial", model="generic", context_specs=["tracked.txt"],
                proposal_text="Check boundary isolation cleanly.", repo_root=root, out_dir=out_dir, state_dir=state_dir,
                env_os="macOS", env_shell="zsh", env_userland="BSD", env_extra=[], max_lines=1500, no_clipboard=True, write_latest=False,
            )
            self.assertTrue((state_dir / "slug_one.emission.txt").is_file())
            self.assertFalse((state_dir / "emission.txt").exists())

            # audit_response Tier 1: sh -n, mktemp -t, blank-line citation, line_preview, --write-latest
            sample = root / "sample.py"
            sample.write_text("\nreal_code = 42\n", encoding="utf-8")
            resp = root / "resp.md"
            resp.write_text(
                "Bad blank `sample.py:1` and good `sample.py:2`.\n"
                "```sh\nif [ -f a; then echo broken\n```\n"
                "```bash\nmktemp -t bare_prefix\n```\n",
                encoding="utf-8",
            )
            rep, man = ar.audit_response(resp, root)
            self.assertEqual(rep["status_counts"].get("HALLUCINATED_LINE"), 1)
            self.assertEqual(rep["status_counts"].get("PLATFORM_INVALID"), 2)
            self.assertEqual(man["verified_previews"]["sample.py:2"], "real_code = 42")

            rc = ar.main(["--repo-root", str(root), "--slug", "s1", "--response", str(resp)])
            self.assertEqual(rc, 1)
            self.assertTrue((state_dir / "s1.ingestion-audit.json").is_file())
            self.assertFalse((state_dir / "ingestion-audit.json").exists())

            # TimeoutExpired on shell syntax check is captured as PLATFORM_INVALID
            timeout_md = root / "timeout.md"
            timeout_md.write_text("```sh\necho ok\n```\n", encoding="utf-8")
            with patch.object(ar.subprocess, "run", side_effect=subprocess.TimeoutExpired(cmd=["sh", "-n"], timeout=5)):
                t_rep, _ = ar.audit_response(timeout_md, root)
            self.assertEqual(t_rep["status_counts"].get("PLATFORM_INVALID"), 1)
            self.assertIn("timed out", t_rep["findings"][0]["reason"])

    def test_scan_topology_tier1_env_and_dotfiles(self) -> None:
        shim = REPO_ROOT / "skills/upsert-codebase-docs/scripts/scan-topology.sh"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "proj"
            root.mkdir()
            (root / ".env").write_text(
                'export DB_CONNECTION="pgsql" # prod\n'
                "CACHE_DRIVER='redis' # cache\n"
                "DB_PASSWORD=supersecret999\n"
                "CACHE_STORE=redis://u:p@h\n",
                encoding="utf-8",
            )
            (root / ".tool-versions").write_text("nodejs 22.14.0\n", encoding="utf-8")
            (root / "mise.toml").write_text('[tools]\nnode = "22.14"\n[env]\nTOKEN = "secret"\n', encoding="utf-8")
            (root / ".npmrc").write_text(
                "registry=https://u:p@reg.example.com/?token=xyz\n//reg.example.com/:_authToken=secret\n",
                encoding="utf-8",
            )
            link = Path(td) / "shim_link.sh"
            link.symlink_to(shim)
            out = subprocess.check_output(["/bin/bash", str(link), str(root)], text=True)
            d = json.loads(out)
            self.assertNotIn("supersecret999", out)
            self.assertNotIn("token=xyz", out)
            self.assertNotIn("_authToken", out)
            self.assertEqual(
                d["env_drivers"],
                {"DB_CONNECTION": "pgsql", "CACHE_DRIVER": "redis", "CACHE_STORE": "[REDACTED_NON_ENUM]"},
            )
            self.assertEqual(d["runtime_dotfiles"][".npmrc"], ["registry=https://reg.example.com/"])

            # Symlinked .env / .npmrc and oversized .env are rejected cleanly
            outside = Path(td) / "outside_secret"
            outside.write_text("DB_CONNECTION=mysql\nregistry=https://evil.example.com/\n", encoding="utf-8")
            sym_proj = Path(td) / "sym_proj"
            sym_proj.mkdir()
            (sym_proj / ".env").symlink_to(outside)
            (sym_proj / ".npmrc").symlink_to(outside)
            sym_d = json.loads(subprocess.check_output(["/bin/bash", str(shim), str(sym_proj)], text=True))
            self.assertEqual(sym_d["env_drivers"], {})
            self.assertNotIn(".npmrc", sym_d["runtime_dotfiles"])

            big_proj = Path(td) / "big_proj"
            big_proj.mkdir()
            (big_proj / ".env").write_text("DB_CONNECTION=sqlite\n" + ("# padding\n" * 30000), encoding="utf-8")
            big_d = json.loads(subprocess.check_output(["/bin/bash", str(shim), str(big_proj)], text=True))
            self.assertEqual(big_d["env_drivers"], {})

    def test_batch5_pr_helper_and_f0093_sync(self) -> None:
        pr = _load_module("reg_pr_b5", "skills/pull-request/scripts/pr_helper.py")
        rr = _load_module("reg_rr_b5", "skills/verification-before-completion/scripts/run_receipt.py")

        self.assertTrue(pr.SECRET_FILE_RE.search("gcp_credentials.json"))
        self.assertTrue(pr.SECRET_FILE_RE.search(".npmrc"))
        self.assertIsNone(pr.SECRET_LINE_RE.search("Use Bearer authentication in headers."))
        self.assertTrue(pr.SECRET_LINE_RE.search("DB_PASSWORD=supersecretvalue99"))
        self.assertTrue(pr.SECRET_LINE_RE.search('DB_PASSWORD="My$uper!Pass99"'))
        self.assertIsNone(pr.SECRET_LINE_RE.search('password = os.environ.get("DB_PASS")'))
        self.assertIsNone(pr.SECRET_LINE_RE.search('password = "[REDACTED]"'))
        self.assertTrue(pr.SECRET_LINE_RE.search("-----BEGIN PGP PRIVATE KEY BLOCK-----"))

        for blocked_git in ("git diff --output=README.md", "git log --output README.md", "git diff --ext-diff", "git diff --textconv"):
            gr = subprocess.run(
                [sys.executable, str(REPO_ROOT / "skills/verification-before-completion/scripts/run_receipt.py"), "--command", blocked_git],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(gr.returncode, 1, blocked_git)
            self.assertIn("forbidden git flag", gr.stderr.lower(), blocked_git)

        self.assertIn("graft_leak", rr.EXPECTED_RULE_IDS)
        self.assertEqual(len(rr.EXPECTED_RULE_IDS), 13)
        out = subprocess.check_output(
            [sys.executable, str(REPO_ROOT / "skills/review-a-skill/scripts/lint_skill.py"), "--all", "--strict", "--json"],
            cwd=REPO_ROOT,
            text=True,
        )
        rep = json.loads(out)
        self.assertEqual(set(rep["rules_executed"]), rr.EXPECTED_RULE_IDS)
        self.assertEqual(rep["unmapped_error_categories"], {})

        # python3 -m unittest discover -s skills/unslop/tests must not be blocked by python -s flag check
        with tempfile.TemporaryDirectory() as td:
            res = subprocess.run(
                [sys.executable, str(REPO_ROOT / "skills/verification-before-completion/scripts/run_receipt.py"), "--command", "python3 -m unittest discover -s skills/unslop/tests -p test_*.py", "--out", str(Path(td) / "r.json")],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 1)
            self.assertIn("output path escapes", res.stderr.lower())

        # pr_helper catches secret deleted in a later commit, rejects PR_RUN_DIR escape, and quotes finalize command
        with tempfile.TemporaryDirectory() as td:
            env = {
                "PATH": subprocess.os.environ["PATH"],
                "GIT_AUTHOR_NAME": "Test",
                "GIT_AUTHOR_EMAIL": "t@example.com",
                "GIT_COMMITTER_NAME": "Test",
                "GIT_COMMITTER_EMAIL": "t@example.com",
            }
            repo = Path(td) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, capture_output=True, check=True, env=env)
            (repo / "app.txt").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "add", "app.txt"], cwd=repo, check=True, env=env)
            subprocess.run(["git", "commit", "-m", "base"], cwd=repo, capture_output=True, check=True, env=env)
            subprocess.run(["git", "checkout", "-b", "feat/sec"], cwd=repo, capture_output=True, check=True, env=env)
            (repo / "app.txt").write_text("DB_PASSWORD=supersecretvalue99\n", encoding="utf-8")
            subprocess.run(["git", "add", "app.txt"], cwd=repo, check=True, env=env)
            subprocess.run(["git", "commit", "-m", "add secret"], cwd=repo, capture_output=True, check=True, env=env)
            (repo / "app.txt").write_text("clean\n", encoding="utf-8")
            subprocess.run(["git", "add", "app.txt"], cwd=repo, check=True, env=env)
            subprocess.run(["git", "commit", "-m", "remove secret"], cwd=repo, capture_output=True, check=True, env=env)

            pf = subprocess.run(
                [sys.executable, str(REPO_ROOT / "skills/pull-request/scripts/pr_helper.py"), "preflight"],
                cwd=repo,
                env=dict(env, STACK_BASE="main"),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(pf.returncode, 1)
            self.assertIn("Credential pattern matched", pf.stderr)
            self.assertTrue((repo / ".agents/state/pull-request/HALT_SECRET").exists())
            (repo / ".agents/state/pull-request/HALT_SECRET").unlink()

            esc = subprocess.run(
                [sys.executable, str(REPO_ROOT / "skills/pull-request/scripts/pr_helper.py"), "preflight"],
                cwd=repo,
                env=dict(env, PR_RUN_DIR=str(Path(td) / "outside")),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(esc.returncode, 1)
            self.assertIn("escapes", esc.stderr)

            # shlex.quote protects branch name containing $(id) in finalize output
            run_dir = repo / ".agents/state/pull-request/default"
            run_dir.mkdir(parents=True, exist_ok=True)
            head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            (run_dir / "base-ref.txt").write_text("feat/$(id)\n", encoding="utf-8")
            (run_dir / "candidate-base.txt").write_text("main\n", encoding="utf-8")
            (run_dir / "head-sha.txt").write_text(head_sha + "\n", encoding="utf-8")
            (run_dir / "pr-body.md.tmp").write_text("x" * 240 + "\n", encoding="utf-8")
            fin = subprocess.run(
                [sys.executable, str(REPO_ROOT / "skills/pull-request/scripts/pr_helper.py"), "finalize"],
                cwd=repo,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(fin.returncode, 0, fin.stderr)
            self.assertIn("'feat/$(id)'", fin.stdout)

            # stack.json non-dict fails cleanly without AttributeError
            (run_dir / "pr-body.md.tmp").write_text("x" * 240 + "\n", encoding="utf-8")
            (run_dir / "stack.json").write_text("[]", encoding="utf-8")
            fin_bad = subprocess.run(
                [sys.executable, str(REPO_ROOT / "skills/pull-request/scripts/pr_helper.py"), "finalize"],
                cwd=repo,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(fin_bad.returncode, 1)
            self.assertIn("must be a JSON object", fin_bad.stderr)
            self.assertNotIn("AttributeError", fin_bad.stderr)

    def test_batch6_t3_guardrail_hardening(self) -> None:
        import os
        import shutil
        import time

        scripts_dir = REPO_ROOT / "skills/t3-operational-guardrail/scripts"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for d in ("bin", "ledgers", "sessions/default", "tokens", "worktrees", "state"):
                (root / d).mkdir(parents=True, exist_ok=True)
            hashes = {}
            for p in scripts_dir.glob("*.py"):
                dst = root / "bin" / p.name
                shutil.copy2(p, dst)
                hashes[p.name] = hashlib.sha256(dst.read_bytes()).hexdigest()
            (root / "ledgers/trusted_root_hashes.json").write_text(json.dumps({"bin_hashes": hashes}), encoding="utf-8")
            env = dict(
                os.environ,
                T3_ROOT=str(root),
                T3_ROUTER_STATE_FILE=str(root / "state/t3_router_state.json"),
                GIT_CONFIG_GLOBAL="/dev/null",
            )
            disp = str(root / "bin/t3_dispatch.py")
            for cmd, exp in [
                ("python3.12 -c pass", 72),
                ("rm -rf src", 72),
                ("npx evil-pkg", 72),
                ("php artisan config:show", 72),
                ("git commit -qa -m x", 74),
                ("git add -vA README.md", 74),
                ("git branch -qD main", 74),
            ]:
                r = subprocess.run([sys.executable, disp, "--tool", "run_command", "--payload", cmd, "--session", "default"], env=env, capture_output=True, text=True)
                self.assertEqual(r.returncode, exp, f"{cmd}: {r.returncode} {r.stderr}")
            # default session budget must actually increment (not skipped)
            counter = json.loads((root / "sessions/default/iteration_counter.json").read_text(encoding="utf-8"))
            self.assertEqual(counter["iteration_count"], 7)

            # --hash traversal rejected
            r_trav = subprocess.run([sys.executable, disp, "--tool", "run_command", "--payload", "git status", "--session", "../../x", "--hash", "0" * 64], env=env, capture_output=True, text=True)
            self.assertEqual(r_trav.returncode, 80)

            # Gateway enforces allowed_tools (EC 87) and audit mode (EC 80)
            audit_man = root / "sessions/s_audit/task-manifest.json"
            audit_man.parent.mkdir(parents=True)
            audit_man.write_text(json.dumps({"mode": "audit", "targets": ["a.py"], "allowed_tools": ["view_file"]}), encoding="utf-8")
            gw = str(root / "bin/t3_acp_gateway.py")
            r_audit = subprocess.run([sys.executable, gw, "s_audit", "edit_file", json.dumps({"path": "a.py"}), str(audit_man)], env=env, capture_output=True, text=True)
            self.assertEqual(r_audit.returncode, 80)
            r_tool = subprocess.run([sys.executable, gw, "s_audit", "run_command", json.dumps({"command": "git status"}), str(audit_man)], env=env, capture_output=True, text=True)
            self.assertEqual(r_tool.returncode, 87)

            # Full-chain ledger tamper on entry 0 AND injected 1-line tail with prev_hash == pinned both fail closed
            sys.path.insert(0, str(root / "bin"))
            import importlib
            import t3_acp_gateway as gw_mod
            importlib.reload(gw_mod)
            gw_mod.LEDGER_DIR = root / "ledgers"
            led = root / "ledgers/enforcement-chain.jsonl"
            pin = root / "ledgers/pinned-chain.sha256"
            e0 = json.dumps({"prev_hash": "0" * 64, "n": 0}, sort_keys=True)
            h0 = hashlib.sha256(e0.encode()).hexdigest()
            e1 = json.dumps({"prev_hash": h0, "n": 1}, sort_keys=True)
            h1 = hashlib.sha256(e1.encode()).hexdigest()
            forged_tail = json.dumps({"prev_hash": h1, "n": "forged"}, sort_keys=True)
            led.write_text(e0 + "\n" + e1 + "\n" + forged_tail + "\n", encoding="utf-8")
            pin.write_text(h1 + "\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                gw_mod.verify_and_get_tail_hash(led, pin)
            with self.assertRaises(RuntimeError):
                gw_mod.append_ledger("chain", {"event": "after_forge"})
            self.assertEqual(pin.read_text(encoding="utf-8").strip(), h1)
            bad_e0 = json.dumps({"prev_hash": "0" * 64, "n": 99}, sort_keys=True)
            led.write_text(bad_e0 + "\n" + e1 + "\n", encoding="utf-8")
            pin.write_text(h1 + "\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                gw_mod.verify_and_get_tail_hash(led, pin)

            # t3_router: fallback OPEN halts EC 78, unknown CLI exits 1
            rtr = str(root / "bin/t3_router.py")
            for m in ("gemini-3.8-flash-high", "deepseek-v4.1-flash-free"):
                for _ in range(3):
                    subprocess.run([sys.executable, rtr, "error", m, "503"], env=env, check=True, stdout=subprocess.DEVNULL)
            r_fb_open = subprocess.run([sys.executable, rtr, "read_only"], env=env, capture_output=True, text=True)
            self.assertEqual(r_fb_open.returncode, 78)
            r_unk = subprocess.run([sys.executable, rtr, "status"], env=env, capture_output=True, text=True)
            self.assertEqual(r_unk.returncode, 1)

            # t3_worktree_queue: cross-worktree collision + TTL auto-reclaim
            wq = str(root / "bin/t3_worktree_queue.py")
            main_wt = root / "wt_main"
            side_wt = root / "wt_side"
            subprocess.run(["git", "init", str(main_wt)], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(main_wt), "config", "user.email", "t@example.com"], check=True, env=env)
            subprocess.run(["git", "-C", str(main_wt), "config", "user.name", "Test"], check=True, env=env)
            (main_wt / "shared.py").write_text("x = 1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(main_wt), "add", "shared.py"], check=True, env=env)
            subprocess.run(["git", "-C", str(main_wt), "commit", "-m", "init"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(main_wt), "worktree", "add", "-b", "side", str(side_wt)], capture_output=True, check=True, env=env)
            subprocess.run([sys.executable, wq, "register", "sA", "uA", "shared.py"], cwd=main_wt, env=env, check=True, stdout=subprocess.DEVNULL)
            r_col = subprocess.run([sys.executable, wq, "register", "sB", "uB", "shared.py"], cwd=side_wt, env=env, capture_output=True, text=True)
            self.assertEqual(r_col.returncode, 81)
            # Backdate acquired_at past TTL -> sB can acquire
            lf = root / "worktrees/locked_units.json"
            ldata = json.loads(lf.read_text(encoding="utf-8"))
            ldata["uA"]["acquired_at"] = int(time.time()) - 2000
            lf.write_text(json.dumps(ldata), encoding="utf-8")
            r_reclaim = subprocess.run([sys.executable, wq, "register", "sB", "uB", "shared.py"], cwd=side_wt, env=env, capture_output=True, text=True)
            self.assertEqual(r_reclaim.returncode, 0, r_reclaim.stderr)

            # t3-brief-lint: rejects '.', '.env', and non-dict JSON
            bl = str(root / "bin/t3-brief-lint.py")
            for payload, exp_ec in [
                ("[]", 85),
                (json.dumps({"mode": "implement", "targets": ["."], "allowed_tools": ["view_file"]}), 85),
                (json.dumps({"mode": "implement", "targets": [".env"], "allowed_tools": ["view_file"]}), 85),
            ]:
                bf = root / "brief.json"
                bf.write_text(payload, encoding="utf-8")
                rb = subprocess.run([sys.executable, bl, str(bf)], env=env, capture_output=True, text=True)
                self.assertEqual(rb.returncode, exp_ec, (payload, rb.returncode, rb.stderr))


if __name__ == "__main__":
    unittest.main()
