# Arena orchestration and wave-throttled execution

Execution protocol for running domain-adapted, slot-blinded subagent benchmarks on macOS Darwin (`zsh` and BSD userland) without rate-limit cascades or write deadlocks.

## 1. Run-scoped workspace and anonymized file naming

Create isolated directories per run using `<run_id>` formatted as `YYYYMMDD-HHMMSS-<4hex>`:

```zsh
RUN_ID="$(date -u +%Y%m%d-%H%M%S)-$(openssl rand -hex 2)"
mkdir -p "scratch/arena-${RUN_ID}" ".agents/state/skill-testing/runs/${RUN_ID}"

```

Store artifacts using anonymized slot filenames (`slot_x` and `slot_y`) mapped inside `.agents/state/skill-testing/runs/<run_id>/blind-key.json`:

```text
scratch/arena-20261114-100000-a1b2/
├── s1_slot_x.html
├── s1_slot_y.html
├── s2_slot_x.html
├── s2_slot_y.html
├── s3_slot_x.html
├── s3_slot_y.html
└── verification.json

```

Use the extension matching the active domain adapter in `scope.json`:

* `ui` adapter uses `.html`
* `backend` adapter uses `.ts` or `.py`
* `writing` adapter uses `.md`

## 2. Wave-throttled concurrency and rate-limit schedule

To prevent HTTP 429 bursts on Tier 1 and Tier 2 reasoning model quotas, never dispatch all six subagents simultaneously. Cap `thinking_budget` at `8192` tokens per subagent and execute in two waves of three (`WAVE_SIZE=3`), or three waves of two (`WAVE_SIZE=2`) when running on Tier 1 API keys:

| Wave | Subagents | Target Slots | Stagger Delay |
| --- | --- | --- | --- |
| Wave 1 | `S1-X`, `S1-Y`, `S2-X` | Scenario 1 pair and Scenario 2 Slot X | `0ms` |
| Inter-wave pause | Orchestrator sleep | Drain in-flight output token window | `1500ms` |
| Wave 2 | `S2-Y`, `S3-X`, `S3-Y` | Scenario 2 Slot Y and Scenario 3 pair | `1500ms` |

Model configuration rules:

* Set `Model: "inherit"` by default and pass `thinking_budget: 8192`.
* Allow explicit user override to `"flash"` when running rapid smoke checks.

## 3. Failure recovery and partial-quorum protocol

Handle subagent failures deterministically without infinite retry loops:

1. **Disk-write fallback.** If a subagent returns `COMPLETED` with fenced code in its response text but omitted writing `[targetFilePath]`, extract the fenced block and write it to `[targetFilePath]` before retrying.
2. **Bounded exponential backoff.** If a subagent fails with HTTP 429, network timeout, or empty output, retry that specific subagent up to `MAX_RETRIES=2` using `2s` delay on attempt 1 and `4s` plus `0-500ms` jitter on attempt 2.
3. **Partial-quorum continuation.** If one scenario pair (`X` or `Y`) still fails after `MAX_RETRIES=2`, mark that scenario `SKIPPED_QUORUM` in `verification.json` and proceed to Step 4 using the remaining two valid scenario pairs. Abort the run only if fewer than two complete scenario pairs pass pre-flight verification.

## 4. Pinned CDN allowlist for `ui` domain artifacts

Mutable `@latest` tags break longitudinal reproducibility. Frontend artifacts in `ui` mode must link only exact pinned versions from this allowlist:

* Tailwind CSS v3.4.17 Play CDN: `<script src="https://cdn.tailwindcss.com/3.4.17"></script>`
* Motion v11.15.0: `<script src="https://cdn.jsdelivr.net/npm/motion@11.15.0/dist/motion.js"></script>`
* Lenis v1.1.18: `<script src="https://unpkg.com/lenis@1.1.18/dist/lenis.min.js"></script>`
* Lucide icons v0.468.0: `<script src="https://unpkg.com/lucide@0.468.0/dist/umd/lucide.min.js"></script>`
* GSAP v3.12.5: `<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>`

Subagents must never emit relative local imports (`./`, `../`) or unpinned `@latest` URLs.

## 5. Write-capable subagent prompt contract

Never assign `TypeName: research` to arena builders. Dispatch using a write-capable worker role (such as `self` or an implementation subagent) with this exact prompt structure:

```markdown
Role: Arena Builder [Scenario {{SCENARIO_ID}} - {{SLOT_LABEL}}]
TypeName: <write-capable-worker>  # such as self or implementation subagent

Instructions:
1. Read the target skill instructions provided below completely.
2. Build a single, self-contained artifact satisfying the Master Scenario Prompt.
3. Write the completed artifact directly to `{{TARGET_FILE_PATH}}`.
4. Also echo the complete artifact inside a single fenced code block in your final message as a fallback verification copy.
5. Do not read or modify any files outside `{{TARGET_FILE_PATH}}`.

Target Skill Instructions:
{{CANDIDATE_SKILL_TEXT}}

Master Scenario Prompt:
{{MASTER_SCENARIO_PROMPT}}

```

## 6. Deterministic cross-domain pre-flight verifier

Execute this standalone Python 3 validator from `zsh` before exposing artifacts to judges or human evaluators. It checks non-empty bytes, line/word budgets, HTML tag balance and pinned CDNs (`ui`), Node/Python syntax and inline assertions (`backend`), and structural/punctuation hygiene (`writing`):

```zsh
python3 - "scratch/arena-${RUN_ID}" "${DOMAIN_ADAPTER}" <<'PY'
import json, pathlib, re, subprocess, sys
from html.parser import HTMLParser

arena_dir = pathlib.Path(sys.argv[1])
adapter = sys.argv[2]

class TagBalanceParser(HTMLParser):
    VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
    def __init__(self):
        super().__init__()
        self.stack = []
        self.scripts = []
    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID:
            self.stack.append(tag)
        if tag == "script":
            attr_dict = dict(attrs)
            if "src" in attr_dict:
                self.scripts.append(attr_dict["src"])
    def handle_endtag(self, tag):
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()

results = {}
for path in sorted(arena_dir.glob("s[1-3]_slot_[xy].*")):
    errors = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    if len(text.strip()) == 0:
        errors.append("empty_file")
    if adapter == "ui":
        if len(lines) > 165:
            errors.append(f"line_budget_exceeded:{len(lines)}")
        parser = TagBalanceParser()
        parser.feed(text)
        if parser.stack:
            errors.append(f"unclosed_tags:{','.join(parser.stack)}")
        for src in parser.scripts:
            if "@latest" in src or src.startswith("./") or src.startswith("../"):
                errors.append(f"invalid_script_src:{src}")
    elif adapter == "backend":
        if len(lines) > 220:
            errors.append(f"line_budget_exceeded:{len(lines)}")
        if path.suffix == ".py":
            proc = subprocess.run(["python3", str(path)], capture_output=True, text=True, timeout=10)
            if proc.returncode != 0:
                errors.append(f"py_exec_failed:{proc.stderr.strip()[:160]}")
        elif path.suffix == ".ts":
            proc = subprocess.run(["node", "--experimental-strip-types", str(path)], capture_output=True, text=True, timeout=10)
            if proc.returncode != 0:
                errors.append(f"ts_exec_failed:{proc.stderr.strip()[:160]}")
    elif adapter == "writing":
        words = len(text.split())
        if words > 950:
            errors.append(f"word_budget_exceeded:{words}")
        if "\u2014" in text or "\u2013" in text:
            errors.append("banned_unicode_dash")
    results[path.name] = {"pass": len(errors) == 0, "errors": errors}

out = arena_dir / "verification.json"
out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
print(json.dumps(results, indent=2))
PY

```
