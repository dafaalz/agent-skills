# Blinded evaluation, adversarial advisor judge, and rule grafting

Protocol for slot-blinded comparison, position-swapped LLM-as-a-Judge scoring, differential rule extraction, and regression-safe patching.

## 1. Cryptographic slot blinding

Before displaying artifacts or invoking an LLM judge, randomize which candidate occupies `slot_x` and `slot_y` per scenario and store the mapping in `.agents/state/skill-testing/runs/<run_id>/blind-key.json`:

```zsh
python3 - ".agents/state/skill-testing/runs/${RUN_ID}/blind-key.json" <<'PY'
import json, pathlib, secrets, sys

key_path = pathlib.Path(sys.argv[1])
mapping = {}
for s in ("s1", "s2", "s3"):
    flip = secrets.randbelow(2) == 0
    mapping[s] = {
        "slot_x": "candidate_a" if flip else "candidate_b",
        "slot_y": "candidate_b" if flip else "candidate_a",
    }
key_path.write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8")
PY

```

Never reveal `blind-key.json` contents to the human evaluator or LLM judge until all three scenario verdicts are recorded.

## 2. Blinded comparison presentation table

Present completed artifacts using anonymized slot labels and clickable `file://` links:

```markdown
| Scenario | Slot X | Slot Y | Advisor Verdict | Human Verdict |
|---|---|---|---|---|
| S1. Utility and Integrity | [s1_slot_x.html](file:///abs/path/s1_slot_x.html) | [s1_slot_y.html](file:///abs/path/s1_slot_y.html) | Pending | [ ] |
| S2. Dynamic State and Physics | [s2_slot_x.html](file:///abs/path/s2_slot_x.html) | [s2_slot_y.html](file:///abs/path/s2_slot_y.html) | Pending | [ ] |
| S3. Narrative and Edge Cases | [s3_slot_x.html](file:///abs/path/s3_slot_x.html) | [s3_slot_y.html](file:///abs/path/s3_slot_y.html) | Pending | [ ] |

```

## 3. Closed-loop Web Advisor integration

When operating in `advisor-assisted` mode, invoke an external frontier reasoning model (distinct from the generator model family when available to avoid self-preference bias) in two isolated stages:

1. **Pre-arena hypothesis audit (Step 1B).** Pass Candidate A, Candidate B's proposed diff, and the deconstructed golden reference mechanics to the Web Advisor prompt. Require the advisor to identify rules that overfit Scenario 3 while degrading Scenario 1 latency or simplicity before launching arena subagents.
2. **Position-swapped pairwise judge (Step 4).** For each scenario passing pre-flight checks, run two independent grading passes with swapped presentation order:
* Pass 1 presents `Slot X` as `Artifact First` and `Slot Y` as `Artifact Second`.
* Pass 2 presents `Slot Y` as `Artifact First` and `Slot X` as `Artifact Second`.
* Score strictly against the scenario's binary invariants and golden reference mechanics.
* If Pass 1 selects `Slot X` and Pass 2 selects `Slot X` (reported as `Artifact Second`), record a confirmed `Slot X` win.
* If Pass 1 and Pass 2 disagree, record `POSITION_TIE` and escalate the scenario to human tie-break evaluation.



## 4. Unblinding and win-pattern classification

After verdicts are locked, read `blind-key.json` to map `slot_x` and `slot_y` wins back to `candidate_a` and `candidate_b`:

1. **Candidate B sweep (3-0 or 2-0 with 1 quorum skip).** Candidate B outperformed Baseline without regressions. Proceed to differential rule extraction.
2. **Split decision (e.g., Candidate B wins S2 and S3, Candidate A wins S1).** Isolate the exact rule in Candidate B that caused S1 regression (such as global animation durations or verbose prose) and scope it with an explicit contextual boundary.
3. **Candidate A sweep or majority tie.** Reject Candidate B's diff, log the failure mode in `evaluation-result.json`, and solicit a revised hypothesis.

## 5. Differential rule extraction and surgical patching

Extract only the operative clauses responsible for observed wins:

* **Grounding verification.** Confirm each new rule maps to at least one citation in `scope.json` (verified external `search_web` URL or concrete `file:line` benchmark trace).
* **Punctuation hygiene.** Reject any candidate clause containing em dashes (`U+2014`), en dashes (`U+2013`), or colons placed outside explicit list or code-block introductions.
* **Backup snapshot.** Copy the target `SKILL.md` to `.agents/state/skill-testing/runs/<run_id>/SKILL.md.bak` before applying edits.
* **Surgical diff presentation.** Emit a unified diff block for explicit human approval:

```diff
--- a/SKILL.md
+++ b/SKILL.md
@@ -95,3 +95,3 @@
-Animate transform and opacity exclusively.
+Animate transform and opacity exclusively. Allow clip-path inset() on hero curtain reveals.

```

## 6. Post-patch verification and golden regression suite

Immediately after applying an approved diff to the target skill:

1. Verify target `SKILL.md` line count is at most 250 lines (`wc -l < target/SKILL.md | tr -d ' '`) and YAML frontmatter parses cleanly. If lines exceed 250, restore `SKILL.md.bak` and extract overflow sections into `references/`.
2. Append the winning scenario master prompts and passing invariants to `.agents/state/skill-testing/golden-regressions/<skill-name>.json`.
3. On subsequent rounds for the same skill, include the top failing historical scenario from `golden-regressions/<skill-name>.json` as Scenario 1 to prevent regression drift.
