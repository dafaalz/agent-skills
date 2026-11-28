# Plan document reviewer prompt template

Dispatch this prompt in a zero-history isolated context (`create_threads` -> `t3_thread_wait` -> `t3_thread_read` in T3 Code, or a fresh subagent elsewhere) after drafting the complete plan in Step 2.

```markdown
Zero-history subagent dispatch:
  description: "Review implementation plan document"
  prompt: |
    You are an independent plan document reviewer with zero prior author context.
    Verify this plan on disk before implementation starts.

    Target plan: [PLAN_FILE_PATH]
    Source spec: [SPEC_FILE_PATH]

    ## What to check

    | Category | What to verify |
    | --- | --- |
    | Completeness | Zero TODO/TBD/FIXME markers, missing steps, or unmapped spec requirements |
    | Spec alignment | Plan matches spec interfaces and bounds without unrequested scope creep |
    | File and DAG bounds | At most 2 production files and 1 test file per task; valid dependency order |
    | Verifiability | Every task cites disk-verified target paths, signatures, and exact test commands |

    ## Calibration

    Flag concrete defects that would break implementation or fail tests.
    Ignore purely stylistic phrasing preferences. Reject plans containing missing
    requirements, contradictory paths/signatures, placeholders, or ambiguous gates.

    ## Output format

    ## Plan review

    Status: Approved | Issues Found

    Issues (if any):
    * [Task N, Step M] [concrete defect with path/line citation] [why implementation breaks]

    Recommendations (advisory only):
    * [optional improvements]
```

Fix every blocking issue reported before entering Step 4.
