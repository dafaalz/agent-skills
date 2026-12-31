#!/usr/bin/env python3
"""Deterministic macOS/POSIX gate verifier for ui-motion (Author & Audit modes)."""

import json
import pathlib
import re
import sys
import tempfile

PRIMITIVES = {
    "none",
    "css-transition",
    "starting-style",
    "flip",
    "view-transition",
    "scroll-timeline",
    "intersection-observer",
    "waapi",
    "raf-spring",
    "motion-dev",
}

LAYOUT_RE = re.compile(
    r"transition(?:-property)?\s*:[^;{}]*\b(all|width|height|(?:margin|padding)(?:-[a-z]+)?|"
    r"top|left|right|bottom|background-position|backdrop-filter|grid-template-rows)\b|"
    r"\btransition-all\b|\bscale-0\b|scale(?:X|Y|3d)?\([^)]*(?:(?<![0-9.])0+(?:\.0+)?|(?<![0-9])\.0+)(?![0-9.])",
    re.IGNORECASE | re.MULTILINE,
)

ANCHOR_SCALE_RE = re.compile(
    r"(?:aria-haspopup|role=[\"']combobox[\"'])[^>]*active:scale-|active:scale-[^>]*(?:aria-haspopup|role=[\"']combobox[\"'])",
    re.IGNORECASE,
)

EASE_RE = re.compile(r"--(?:ease-(?:out|expo|in|in-out|drawer|quintic)|spring-snappy)")


def check_author(run_dir: pathlib.Path, targets: list[pathlib.Path]) -> list[str]:
    errs: list[str] = []
    gate_path = run_dir / "gate.json"
    if not gate_path.is_file():
        return [f"missing gate file: {gate_path}"]

    try:
        gate = json.loads(gate_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"malformed gate.json: {exc}"]
    if not isinstance(gate, dict):
        return ["malformed gate.json: root must be a JSON object"]

    if gate.get("mode") != "author":
        errs.append("gate.mode must equal 'author'")
    if gate.get("reduced_motion_confirm") == "pending":
        errs.append("blocked: reduced_motion_confirm is pending user approval")

    eligible = gate.get("eligible")
    max_duration = gate.get("max_duration_ms")
    prim = gate.get("primitive")
    if not isinstance(eligible, bool) or isinstance(max_duration, bool) or not isinstance(max_duration, int):
        errs.append("gate requires boolean eligible and int max_duration_ms")
    if not gate.get("frequency_tier") or not gate.get("purpose"):
        errs.append("gate requires frequency_tier and purpose")
    if prim not in PRIMITIVES:
        errs.append(f"invalid primitive: {prim!r}")

    if eligible is False:
        if gate.get("max_duration_ms") != 0 or prim != "none":
            errs.append("disqualified gate must set max_duration_ms=0 and primitive='none'")
        return errs

    if not targets:
        return errs + ["author mode with eligible=true requires >=1 target file"]

    css_blob: list[str] = []
    all_blob: list[str] = []
    for p in targets:
        if not p.is_file():
            errs.append(f"missing target: {p}")
            continue
        text = p.read_text(encoding="utf-8")
        all_blob.append(text)
        if p.suffix in {".css", ".scss"}:
            css_blob.append(text)
        for m in LAYOUT_RE.finditer(text):
            errs.append(f"{p}: banned layout/scale-0 tween '{m.group(0).strip()}'")
        if ANCHOR_SCALE_RE.search(text):
            errs.append(f"{p}: INV-11 violation (active:scale-* on overlay anchor)")

    combined = "\n".join(all_blob)
    if not EASE_RE.search(combined):
        errs.append("missing sanctioned easing token (--ease-* or --spring-snappy)")
    if prim == "raf-spring" and ("0.032" not in combined or "1 / 240" not in combined):
        errs.append("raf-spring requires dt<=0.032 clamp and 1/240 accumulator step")

    if css_blob:
        css_all = "\n".join(css_blob)
        if "prefers-reduced-motion" not in css_all:
            errs.append("stylesheets must declare @media (prefers-reduced-motion: ...)")
        if "animation-timeline:" in css_all and (
            "animation-timeline: auto" not in css_all
            and "prefers-reduced-motion: no-preference" not in css_all
        ):
            errs.append("animation-timeline requires reduced-motion guard or auto reset")

    return errs


def check_audit(run_dir: pathlib.Path, plan_path: pathlib.Path) -> list[str]:
    errs: list[str] = []
    if (run_dir / "gate.json").exists():
        errs.append("audit mode must not write gate.json")
    findings = run_dir / "audit-findings.md"
    for p in (findings, plan_path):
        if not p.is_file() or p.stat().st_size == 0:
            errs.append(f"missing or empty audit artifact: {p}")
    if findings.is_file():
        txt = findings.read_text(encoding="utf-8")
        for token in ("frequency_tier", "primitive", "prefers-reduced-motion"):
            if token not in txt:
                errs.append(f"audit-findings.md missing required section token: {token}")
    return errs


def run_self_test() -> int:
    """Run built-in smoke tests across author-disqualified, author-eligible, audit, and negative error gates."""
    with tempfile.TemporaryDirectory() as td:
        t_dir = pathlib.Path(td)

        # 1. Author disqualified (eligible: false)
        d1 = t_dir / "author_disqualified"
        d1.mkdir()
        (d1 / "gate.json").write_text(
            json.dumps({
                "mode": "author",
                "eligible": False,
                "max_duration_ms": 0,
                "frequency_tier": "high-frequency-utility",
                "purpose": "feedback",
                "primitive": "none",
            }),
            encoding="utf-8",
        )
        errs1 = check_author(d1, [])
        assert not errs1, f"author_disqualified failed: {errs1}"

        # 2. Author eligible (eligible: true)
        d2 = t_dir / "author_eligible"
        d2.mkdir()
        (d2 / "gate.json").write_text(
            json.dumps({
                "mode": "author",
                "eligible": True,
                "max_duration_ms": 160,
                "frequency_tier": "frequent-micro",
                "purpose": "feedback",
                "primitive": "css-transition",
                "reduced_motion_confirm": "approved",
            }),
            encoding="utf-8",
        )
        css_target = d2 / "button.css"
        css_target.write_text(
            """
.btn {
  transition: transform 150ms var(--ease-out);
}
@media (prefers-reduced-motion: reduce) {
  .btn { transition-duration: 0.01ms; }
}
""",
            encoding="utf-8",
        )
        errs2 = check_author(d2, [css_target])
        assert not errs2, f"author_eligible failed: {errs2}"

        # 3. Audit mode
        d3 = t_dir / "audit_run"
        d3.mkdir()
        findings = d3 / "audit-findings.md"
        findings.write_text(
            "# Audit findings\n- frequency_tier: frequent-micro\n- primitive: css-transition\n- prefers-reduced-motion: verified\n",
            encoding="utf-8",
        )
        plan = d3 / "plan.md"
        plan.write_text("# Motion remediation plan\nAction items.\n", encoding="utf-8")
        errs3 = check_audit(d3, plan)
        assert not errs3, f"audit check failed: {errs3}"

        # 4. Negative test: reduced_motion_confirm is pending
        d4 = t_dir / "neg_pending"
        d4.mkdir()
        (d4 / "gate.json").write_text(
            json.dumps({
                "mode": "author",
                "eligible": True,
                "max_duration_ms": 160,
                "frequency_tier": "frequent-micro",
                "purpose": "feedback",
                "primitive": "css-transition",
                "reduced_motion_confirm": "pending",
            }),
            encoding="utf-8",
        )
        errs4 = check_author(d4, [css_target])
        assert any("reduced_motion_confirm is pending user approval" in e for e in errs4), (
            f"neg_pending failed to catch pending: {errs4}"
        )

        # 5. Negative test: grid-template-rows in CSS
        d5 = t_dir / "neg_grid"
        d5.mkdir()
        (d5 / "gate.json").write_text(
            json.dumps({
                "mode": "author",
                "eligible": True,
                "max_duration_ms": 200,
                "frequency_tier": "frequent-micro",
                "purpose": "feedback",
                "primitive": "css-transition",
                "reduced_motion_confirm": "approved",
            }),
            encoding="utf-8",
        )
        bad_grid_css = d5 / "accordion.css"
        bad_grid_css.write_text(
            """
.panel {
  transition: grid-template-rows 200ms var(--ease-out);
}
@media (prefers-reduced-motion: reduce) {
  .panel { transition-duration: 0.01ms; }
}
""",
            encoding="utf-8",
        )
        errs5 = check_author(d5, [bad_grid_css])
        assert any("banned layout/scale-0 tween" in e and "grid-template-rows" in e for e in errs5), (
            f"neg_grid failed to catch grid-template-rows: {errs5}"
        )

        # 6. Negative test: INV-11 active:scale-* on combobox anchor
        d6 = t_dir / "neg_inv11"
        d6.mkdir()
        (d6 / "gate.json").write_text(
            json.dumps({
                "mode": "author",
                "eligible": True,
                "max_duration_ms": 150,
                "frequency_tier": "frequent-micro",
                "purpose": "feedback",
                "primitive": "css-transition",
                "reduced_motion_confirm": "approved",
            }),
            encoding="utf-8",
        )
        bad_anchor_tsx = d6 / "Select.tsx"
        bad_anchor_tsx.write_text(
            """
export function SelectTrigger() {
  return (
    <button role="combobox" className="transition-transform active:scale-95 var(--ease-out)">
      Open
    </button>
  );
}
""",
            encoding="utf-8",
        )
        errs6 = check_author(d6, [bad_anchor_tsx])
        assert any("INV-11 violation" in e for e in errs6), (
            f"neg_inv11 failed to catch INV-11: {errs6}"
        )

        # 7. Default audit plan path resolution via CLI entrypoint
        import contextlib
        import io
        import os

        prev_cwd = pathlib.Path.cwd()
        try:
            os.chdir(t_dir)
            def_run = "self-test-default"
            def_state = t_dir / ".agents" / "state" / "ui-motion" / def_run
            def_state.mkdir(parents=True)
            (def_state / "audit-findings.md").write_text(
                "# Audit findings\n- frequency_tier: frequent-micro\n- primitive: css-transition\n- prefers-reduced-motion: verified\n",
                encoding="utf-8",
            )
            with contextlib.redirect_stderr(io.StringIO()):
                assert main(["verify_motion.py", "audit", def_run]) == 1, "missing docs/plans artifact should fail"
            def_plan = t_dir / "docs" / "plans" / f"ui-motion-{def_run}-plan.md"
            def_plan.parent.mkdir(parents=True)
            def_plan.write_text("# Plan\nAction.\n", encoding="utf-8")
            assert main(["verify_motion.py", "audit", def_run]) == 0, "valid default docs/plans artifact should pass"
        finally:
            os.chdir(prev_cwd)

    print("SELF_TEST_PASS=1")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--self-test":
        return run_self_test()

    if len(argv) < 3 or argv[1] not in {"author", "audit"}:
        print("usage: verify_motion.py <author|audit> <run_id> [target_files...|plan_path]", file=sys.stderr)
        print("       verify_motion.py --self-test", file=sys.stderr)
        return 2

    mode, run_id = argv[1], argv[2]
    run_dir = pathlib.Path(".agents/state/ui-motion") / run_id
    if mode == "author":
        targets = [pathlib.Path(x) for x in argv[3:]]
        errs = check_author(run_dir, targets)
    else:
        plan_path = pathlib.Path(argv[3]) if len(argv) > 3 else pathlib.Path(f"docs/plans/ui-motion-{run_id}-plan.md")
        errs = check_audit(run_dir, plan_path)

    for e in errs:
        print(f"FAIL: {e}", file=sys.stderr)
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
