#!/usr/bin/env python3
"""
Static Code & AST Linter for UI Motion and Frontend Design Contracts (lint_code.py)
Validates engineering contracts across code snippets, references, and fixtures:
1. Compositor property restrictions (flags springs animating width/height/top/left/margin/padding).
2. Spring duration zero fallback trap (flags { duration: 0 } without explicit type: "tween").
3. Subgrid layout containment isolation (flags container-type directly on subgrid).
4. Token namespacing in Tailwind v4 (flags un-namespaced --ds-semantic-* and --color-*: initial).
5. Deterministic skeleton line-height (flags unitless --agentfx-line-height).
6. Filter / backdrop-filter promotion guard in spring-animated subtrees.
"""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import List, Tuple

UNITLESS_LINE_HEIGHT_RE = re.compile(r'--agentfx-line-height:\s*(\d+(?:\.\d+)?)\s*(?:!important\s*)?(?:;|}|$)', re.IGNORECASE)
SPRING_DURATION_ZERO_RE = re.compile(r'transition\s*=\s*\{\{[^}]*\bduration:\s*0(?:\.0+)?\b[^}]*\}\}', re.IGNORECASE | re.DOTALL)
ANIMATE_LAYOUT_RE = re.compile(
    r'\banimate\s*=\s*\{\{[^}]*\b(?:width|height|top|left|right|bottom|margin(?:Top|Right|Bottom|Left|Inline|Block)?|padding(?:Top|Right|Bottom|Left|Inline|Block)?|gridTemplateRows)\s*:',
    re.IGNORECASE | re.DOTALL,
)
TAILWIND_INITIAL_RE = re.compile(r'--color-[a-z0-9_-]+:\s*initial\s*(?:;|}|$)', re.IGNORECASE)
GENERIC_DS_SEM_RE = re.compile(r'--(?:ds-semantic|ds-sem)-[a-z0-9_-]+', re.IGNORECASE)
JANKY_18_RE = re.compile(r'\b(?:nominal|frame)\s*\*\s*1\.8\b', re.IGNORECASE)
CSS_RULE_RE = re.compile(r'\{([^{}]+)\}')
BACKDROP_SPRING_RE = re.compile(
    r'backdrop-filter\s*:[^;]+;[^}]*?type:\s*["\']spring["\']',
    re.IGNORECASE | re.DOTALL,
)
TAG_TOKEN_RE = re.compile(
    r"<(/?)([A-Za-z][A-Za-z0-9._-]*)((?:[^<>\"'{]|\"[^\"]*\"|'[^']*'|\{(?:[^{}]|\{[^{}]*\})*\})*?)(/?)>"
)
VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img",
    "input", "link", "meta", "param", "source", "track", "wbr",
})
CODE_FENCE_LANGS = frozenset({"", "css", "ts", "tsx", "js", "jsx", "html"})

DISTILLED_REF_MAX = {
    "style-presets-and-surfaces.md": 200,
    "technical-ui-audit.md": 200,
}


def extract_md_code_blocks(content: str) -> List[Tuple[int, str]]:
    blocks: List[Tuple[int, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    keep_block = False
    start_line = 0
    buf: List[str] = []
    for lineno, line in enumerate(content.splitlines(), start=1):
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        if not in_fence:
            if indent <= 3 and (stripped.startswith("```") or stripped.startswith("~~~")):
                ch = stripped[0]
                run = len(stripped) - len(stripped.lstrip(ch))
                info = stripped[run:].strip()
                if ch == "`" and "`" in info:
                    continue
                lang = info.split()[0].lower() if info else ""
                in_fence, fence_char, fence_len = True, ch, run
                keep_block = lang in CODE_FENCE_LANGS
                start_line = lineno + 1
                buf = []
        else:
            if indent <= 3 and stripped.startswith(fence_char * fence_len) and stripped.strip(fence_char).strip(" \t") == "":
                if keep_block:
                    blocks.append((start_line, "\n".join(buf)))
                in_fence, keep_block, buf = False, False, []
            elif keep_block:
                buf.append(line)
    return blocks


def scan_text(content: str, filename: str) -> List[Tuple[str, int, str]]:
    findings: List[Tuple[str, int, str]] = []
    lines = content.splitlines()

    base = os.path.basename(filename)
    if base in DISTILLED_REF_MAX and len(lines) > DISTILLED_REF_MAX[base]:
        findings.append((filename, len(lines), f"Distilled reference file exceeds strict {DISTILLED_REF_MAX[base]}-line budget (found {len(lines)} lines)."))

    block_slices = extract_md_code_blocks(content) if filename.endswith(".md") else [(1, content)]

    for base_line, block in block_slices:
        for m in ANIMATE_LAYOUT_RE.finditer(block):
            findings.append((filename, base_line + block.count("\n", 0, m.start()), "Non-compositor property in animate block. Restrict springs to transform and opacity."))
        for m in SPRING_DURATION_ZERO_RE.finditer(block):
            if not re.search(r'type:\s*["\']tween["\']', m.group(0), re.IGNORECASE):
                findings.append((filename, base_line + block.count("\n", 0, m.start()), "Spring duration: 0 trap detected. Must specify explicit { type: 'tween', duration: 0 }."))
        for offset, line in enumerate(block.splitlines()):
            ln = base_line + offset
            if TAILWIND_INITIAL_RE.search(line):
                findings.append((filename, ln, "Destructive --color-*: initial detected. Prohibited in token presets."))
            if GENERIC_DS_SEM_RE.search(line):
                findings.append((filename, ln, "Generic --ds-semantic-* token detected. Must use scoped prefix (e.g. --agentfx-sem-*)."))
            m = UNITLESS_LINE_HEIGHT_RE.search(line)
            if m:
                findings.append((filename, ln, f"Unitless --agentfx-line-height ({m.group(1)}) detected. Use a length unit (px, rem, em, ch)."))
            if JANKY_18_RE.search(line):
                findings.append((filename, ln, "Contradictory janky multiplier 1.8 detected. Must use unified JANKY_MULTIPLIER = 2.5."))
        for rm in CSS_RULE_RE.finditer(block):
            body = rm.group(1)
            if re.search(r'grid-template-(?:columns|rows)\s*:\s*subgrid', body, re.IGNORECASE) and re.search(r'container-type\s*:', body, re.IGNORECASE):
                findings.append((filename, base_line + block.count("\n", 0, rm.start()), "Direct container-type declared on subgrid container. Move containment to nested cell."))
        for m_bg in BACKDROP_SPRING_RE.finditer(block):
            findings.append((filename, base_line + block.count("\n", 0, m_bg.start()), "backdrop-filter combined with spring animation on same element. Promotes layer thrashing."))
        ancestor_stack: List[Tuple[str, bool]] = []
        for tok in TAG_TOKEN_RE.finditer(block):
            is_close, raw_name, attrs, self_close = tok.groups()
            name = raw_name.lower()
            if is_close:
                for idx in range(len(ancestor_stack) - 1, -1, -1):
                    if ancestor_stack[idx][0] == name:
                        del ancestor_stack[idx:]
                        break
                continue
            if name.startswith("motion."):
                attrs_lower = attrs.lower()
                self_blur = ("backdrop-blur" in attrs_lower) or ("backdrop-filter" in attrs_lower) or ("backdropfilter" in attrs_lower)
                if self_blur and re.search(r'type\s*:\s*["\']spring["\']', attrs, re.IGNORECASE):
                    findings.append((filename, base_line + block.count("\n", 0, tok.start()), "backdrop-filter combined with spring animation on same element. Promotes layer thrashing."))
                elif any(has_blur for _, has_blur in ancestor_stack):
                    findings.append((filename, base_line + block.count("\n", 0, tok.start()), "Ancestor with backdrop-filter/blur wrapping spring-animated motion component. Causes compositor re-rasterization."))
            if not self_close and name not in VOID_TAGS:
                attrs_lower = attrs.lower()
                ancestor_stack.append((name, ("backdrop-blur" in attrs_lower) or ("backdrop-filter" in attrs_lower) or ("backdropfilter" in attrs_lower)))

    return findings

def run_self_test() -> bool:
    bad_code = """
    <motion.div animate={{ width: 200 }} transition={{ duration: 0 }} />
    .preset { --color-accent: initial; --ds-semantic-bg: #fff; --agentfx-line-height: 1.5; }
    .bad-subgrid { display: grid; grid-template-columns: subgrid; container-type: inline-size; }
    const janky = nominal * 1.8;
    """
    good_code = """
    <motion.div animate={compositorTarget({ transform: "scale(1.05)" })} transition={{ type: "tween", duration: 0 }} />
    @theme inline { --color-accent: var(--agentfx-sem-accent); }
    .preset { --agentfx-sem-bg: oklch(0.18 0.01 260); --agentfx-line-height: 1.5rem; --line-height-body: 1.55; line-height: 1.55; border-radius: 1.8rem; padding: 1.8em; }
    .subgrid { display: grid; grid-template-columns: subgrid; }
    .subgrid > .cell { contain: layout style; }
    .subgrid > .cell > .cq { container-type: inline-size; inline-size: 100%; }
    const janky = nominal * JANKY_MULTIPLIER;
    """
    bad_html = "<style>:root { --agentfx-line-height: 1.55; }</style>"
    good_html = "<style>:root { --agentfx-line-height: 1.5rem; --line-height-body: 1.55; } body { line-height: 1.55; }</style>"
    bad_backdrop = '<div className="backdrop-blur-md"><motion.div /></div>'
    good_backdrop = '<div className="backdrop-blur-md">static</div><motion.div />'
    bad_backdrop_spring = '.card { backdrop-filter: blur(8px); type: "spring"; }'
    bad_findings = scan_text(bad_code, "fixture_bad.tsx")
    good_findings = scan_text(good_code, "fixture_good.tsx")
    bad_html_findings = scan_text(bad_html, "fixture_bad.html")
    good_html_findings = scan_text(good_html, "fixture_good.html")
    bad_backdrop_findings = scan_text(bad_backdrop, "fixture_bad_backdrop.tsx")
    good_backdrop_findings = scan_text(good_backdrop, "fixture_good_backdrop.tsx")
    bad_backdrop_spring_findings = scan_text(bad_backdrop_spring, "fixture_bad_spring.tsx")

    if len(bad_findings) != 7:
        print(f"FAIL self-test: expected 7 errors in bad fixture, got {len(bad_findings)}: {bad_findings}")
        return False
    if len(good_findings) > 0:
        print(f"FAIL self-test: expected 0 errors in good fixture, got {len(good_findings)}: {good_findings}")
        return False
    if len(bad_html_findings) != 1:
        print(f"FAIL self-test: expected 1 error in bad html fixture, got {len(bad_html_findings)}: {bad_html_findings}")
        return False
    if len(good_html_findings) > 0:
        print(f"FAIL self-test: expected 0 errors in good html fixture, got {len(good_html_findings)}: {good_html_findings}")
        return False
    if len(bad_backdrop_findings) != 1:
        print(f"FAIL self-test: expected 1 error in bad backdrop fixture, got {len(bad_backdrop_findings)}: {bad_backdrop_findings}")
        return False
    if len(good_backdrop_findings) > 0:
        print(f"FAIL self-test: expected 0 errors in closed-sibling backdrop fixture, got {len(good_backdrop_findings)}: {good_backdrop_findings}")
        return False
    if len(bad_backdrop_spring_findings) != 1:
        print(f"FAIL self-test: expected 1 error in backdrop+spring fixture, got {len(bad_backdrop_spring_findings)}: {bad_backdrop_spring_findings}")
        return False

    # Check actual code fixtures in owner skill directories (fail-closed if missing)
    repo_root = Path(__file__).resolve().parents[3]
    fixture_dirs = [
        repo_root / "skills" / "ui-motion" / "fixtures",
        repo_root / "skills" / "frontend-design" / "fixtures",
    ]
    fixture_findings = []
    for fdir in fixture_dirs:
        if not fdir.is_dir():
            print(f"FAIL self-test: required fixture directory missing: {fdir}")
            return False
        for f in sorted(os.listdir(fdir)):
            if f.endswith((".tsx", ".ts", ".css")):
                fpath = fdir / f
                with open(fpath, "r", encoding="utf-8") as fp:
                    fixture_findings.extend(scan_text(fp.read(), str(fpath)))
    if fixture_findings:
        print(f"FAIL self-test on production fixtures: {fixture_findings}")
        return False

    # Execute runtime tests via node --test (fail-closed if any expected test file is missing)
    test_files = [
        repo_root / "skills" / "ui-motion" / "fixtures" / "motion-behavior.test.ts",
        repo_root / "skills" / "frontend-design" / "fixtures" / "theme-behavior.test.ts",
    ]
    for tpath in test_files:
        if not tpath.is_file():
            print(f"FAIL self-test: required runtime test file missing: {tpath}")
            return False
    cmd = ["node", "--test"] + [str(t) for t in test_files]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"FAIL node --test execution failed:\n{res.stdout}\n{res.stderr}")
        return False

    # Verify fail-closed CLI behavior on unknown flags and nonexistent targets
    cli_negative_cases = [
        ["--bogus"],
        ["--self-test", "--bogus"],
        ["nonexistent-target-xyz"],
    ]
    for neg_args in cli_negative_cases:
        neg_res = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), *neg_args],
            capture_output=True,
            text=True,
        )
        if neg_res.returncode == 0:
            print(f"FAIL self-test: expected non-zero exit for CLI args {neg_args}, got 0")
            return False

    print("PASS lint_code self-test (all rules enforced, fixtures verified)")
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Static Code & AST Linter for UI Motion and Frontend Design Contracts."
    )
    parser.add_argument(
        "targets",
        nargs="*",
        help="File or directory paths to scan (direct files scan any existing file; directories scan .ts/.tsx/.js/.jsx/.md/.css/.html).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Scan all skills under the repository skills/ directory.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in rule, fixture, runtime test, and CLI fail-closed self-tests.",
    )
    args = parser.parse_args()

    if args.self_test:
        if args.all or args.targets:
            parser.error("--self-test cannot be combined with --all or positional targets")
        success = run_self_test()
        sys.exit(0 if success else 1)

    repo_root = Path(__file__).resolve().parents[3]
    targets = list(args.targets)
    if args.all:
        targets.append(str(repo_root / "skills"))

    if not targets:
        parser.print_usage(sys.stderr)
        sys.exit(1)

    total_findings = []
    scanned_files = 0
    for target in targets:
        if os.path.isfile(target):
            with open(target, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            scanned_files += 1
            total_findings.extend(scan_text(content, target))
        elif os.path.isdir(target):
            skip_dirs = {".git", "node_modules", "dist", "build", "__pycache__"}
            for root, dirs, files in os.walk(target):
                dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith("."))
                for file in sorted(files):
                    if file.endswith((".ts", ".tsx", ".js", ".jsx", ".md", ".css", ".html")):
                        path = os.path.join(root, file)
                        with open(path, "r", encoding="utf-8", errors="replace") as f:
                            content = f.read()
                        scanned_files += 1
                        total_findings.extend(scan_text(content, path))
        else:
            print(f"Error: Target not found: {target}", file=sys.stderr)
            sys.exit(1)

    if scanned_files == 0:
        print("Error: Zero eligible files scanned across targets.", file=sys.stderr)
        sys.exit(1)

    if total_findings:
        print(f"FAIL: {len(total_findings)} code contract violations detected:")
        for fname, line, msg in total_findings:
            print(f"  {fname}:{line} - {msg}")
        sys.exit(1)
    else:
        print(f"PASS lint_code ({scanned_files} files scanned, 0 code contract violations)")
        sys.exit(0)

if __name__ == "__main__":
    main()
