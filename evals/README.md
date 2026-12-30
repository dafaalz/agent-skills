# Fleet failure eval harness

Reproducible test environment built from recurring failure modes mined across 1,515 local conversation databases (July to December 2026), 285 CLI history prompts, 4 Codex rollouts, 238 top-level T3 Code threads, and the prior May to September 2026 audit.

## Directory layout

- `config.json` sets default runner backend (`agy`, `gemini`, `codex`, or `manual`), model, effort, timeout, and paths.
- `env/` holds editable copies of `system_prompt.md`, `GEMINI.md`, and `AGENTS.md`.
- `cases/<case-id>/case.json` defines one eval case (layer, tags, target skills, command or prompt, deterministic graders, provenance).
- `cases/<case-id>/prompt.md` holds the exact editable prompt for `agent` layer cases.
- `cases/<case-id>/fixture/` holds minimal isolated repo files copied into a temp sandbox per run.
- `graders/checks.py` implements deterministic assertions shared across both layers.
- `runners/run_eval.py` executes `tool` layer cases, `agent` layer cases, and run comparisons.
- `results/` stores run outputs (`*.json`, ignored by git).

## Quick start

```bash
python3 evals/runners/run_eval.py list
python3 evals/runners/run_eval.py run --layer tool --out evals/results/tool-baseline.json
python3 evals/runners/run_eval.py run --layer agent --backend agy --out evals/results/agent-baseline.json
python3 evals/runners/run_eval.py compare evals/results/tool-baseline.json evals/results/tool-candidate.json
```

## Testing candidate edits without touching live configs

Override any layer on the CLI to A/B test prompts, global rules, repo rules, or skills before grafting winners back to the live repository.

```bash
python3 evals/runners/run_eval.py run \
  --layer agent \
  --env-dir evals/candidates/env-v2 \
  --skills-dir evals/candidates/skills-v2 \
  --out evals/results/agent-v2.json
```

## Adding or editing a case

1. Create `evals/cases/<new-id>/case.json` (and `prompt.md` plus `fixture/` for `agent` cases).
2. Keep fixtures minimal, self-contained, and free of credentials or `/Users/` paths.
3. Run `python3 evals/runners/run_eval.py run --case <new-id>` and verify the case reproduces the failure before editing prompts, skills, or tools.
