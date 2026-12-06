---
name: conventional-commit
description: Use when creating atomic git commits adhering to Conventional Commits 1.0.0, staging selective hunks, or writing commit messages. Don't use for PR descriptions (use pull-request) or branch cleanup (run git branch -d directly).
allowed-tools: Bash Read Grep Glob
---

# Conventional commit

Commit the working tree as atomic, independently revertable commits adhering to Conventional Commits 1.0.0 with imperative subjects.

<HARD-GATE>
Write-Target Boundary. Declare `CC_RUN_ID` before Step 1 and store message drafts under `$CC_RUN_DIR` (defaulting to `.agents/state/conventional-commit/$CC_RUN_ID`). Manipulate git staging and create new commits only. Never edit working tree files, run `git commit -a`, run `git add .` or `git add -A` without inspecting diffs first, amend or rebase prior-session commits, or run `git reset --hard`, `git rebase -i`, or `git push --force`. Refuse any commit whose staged diff matches `(^|/)\.env(\.|$)|\.pem$|credentials\.json$|(^|/)dist/|(^|/)build/`.
</HARD-GATE>

## Modes

Declare the operating mode before Step 1:
- **Commit mode (default).** Execute Steps 1 through 6 sequentially, writing each commit message to `$CC_RUN_DIR/commit-msg.txt` before committing.
- **Dry-run mode.** Execute Steps 1 through 4 only, writing planned records (`commit_index`, `type`, `scope`, `subject`, `body`, `footer`, `paths`) to `$CC_RUN_DIR/dry-run-plan.md` without running `git commit`.

## Reference quick routing

| Commit concern | Reference module | Load trigger |
|---|---|---|
| Standard commit types | [references/commit-types.md](references/commit-types.md) | Load in Step 4 to verify allowed types and scope conventions |
| Merge and rebase conflicts | [references/resolving-conflicts.md](references/resolving-conflicts.md) | Load whenever working tree contains unmerged conflict markers before staging |

## Invariants and reversibility

- Never add a `Co-authored-by` trailer unless explicitly requested or mandated by repository policy; never fabricate an identity.
- Never commit without reading the exact staged diff.
- Keep every commit reversible via `git revert <sha>` without rewriting shared history; fix commit message typos with a follow-up `docs` commit or explicit user permission before amending.

## Workflow

Bind run-scoped state paths and capture starting `HEAD` once before Step 1:

```zsh
CC_RUN_ID="${CC_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
CC_RUN_DIR="${CC_RUN_DIR:-.agents/state/conventional-commit/$CC_RUN_ID}"
CC_START_SHA=$(git rev-parse HEAD)
mkdir -p "$CC_RUN_DIR"
```

### Step 1. Inspect before staging

Inspect working tree status and diffs before staging any file:

```zsh
git status --short --branch
git diff --stat
git diff --cached --stat
```

Read large diffs file by file (`git diff -- <path>`). If any credential file (`.env`, `*.pem`, `credentials.json`) or build artifact (`dist/`, `build/`) is staged, immediately run `git restore --staged <path>` and alert the user. If conflict markers exist, resolve them via `references/resolving-conflicts.md` first.

Completion criterion. Working tree status and diffs are inspected, and `! git diff --cached --name-only | grep -Eq '(^|/)\.env(\.|$)|\.pem$|credentials\.json$|(^|/)dist/|(^|/)build/'` exits with status `0`.

### Step 2. Plan atomic commit boundaries

Split changes so each commit contains one independently revertable logical unit:

* Split across different commit types (`feat` vs `fix`), unrelated subsystems, mechanical formatting sweeps vs behavioral logic, dependency manifest updates vs consumer code, or unrelated test additions.
* Keep a bug fix together with its regression test in one atomic commit.
* Record planned commit slices in `$CC_RUN_DIR/plan.md`.

Completion criterion. `$CC_RUN_DIR/plan.md` exists on disk mapping every target path to one atomic logical commit.

### Step 3. Stage one logical change

Stage explicit paths (`git add <path1> <path2>`) or split mixed files by hunk (`git add -p <path>` using `s` for smaller hunks), then inspect the exact staged diff and enforce the secret and artifact path guard:

```zsh
git diff --cached --stat
if git diff --cached --name-only | grep -Eq '(^|/)\.env(\.|$)|\.pem$|credentials\.json$|(^|/)dist/|(^|/)build/'; then
  echo 'Blocked: staged secret or build artifact' >&2
  exit 1
fi
```

Completion criterion. `git diff --cached --name-only` lists only paths for the current logical unit and the secret/build-artifact negative grep exits with status `0`.

### Step 4. Compose message

Select a standard type from `references/commit-types.md` (`feat`, `fix`, `refactor`, `perf`, `test`, `build`, `ci`, `docs`, `style`, `chore`, `revert`) and format `<type>[optional kebab-case scope][!]: <imperative lowercase description under 72 chars with no trailing period>`:

* Omit scope on repository-wide changes; pair every `!` breaking marker with a `BREAKING CHANGE:` footer.
* Wrap optional body lines at 72 characters explaining motivation rather than restating diffs; omit `Co-authored-by` unless requested.
* Write the message to `$CC_RUN_DIR/commit-msg.txt` in Commit mode, or emit `$CC_RUN_DIR/dry-run-plan.md` and halt in Dry-run mode.

Completion criterion. In Commit mode, `$CC_RUN_DIR/commit-msg.txt` exists with line 1 matching `^[a-z]+(\([a-z0-9-]+\))?!?: .{1,71}$` and no trailing period. In Dry-run mode, `$CC_RUN_DIR/dry-run-plan.md` exists with all 7 fields per commit and zero new commits created.

### Step 5. Commit (`Commit` mode only)

Create the commit from the drafted file:

```zsh
git commit --file="$CC_RUN_DIR/commit-msg.txt"
```

Completion criterion. `git commit --file="$CC_RUN_DIR/commit-msg.txt"` exits with status `0` and advances `HEAD`.

### Step 6. Repeat and verify (`Commit` mode only)

Repeat Steps 1 through 5 until all scoped changes are committed, then verify every commit created since `CC_START_SHA` mechanically (non-zero exit on any defect):

```zsh
git status --short
if git log --format='%s' "${CC_START_SHA}..HEAD" | grep -vE '^[a-z]+(\([a-z0-9-]+\))?!?: .+$'; then
  echo 'Blocked: invalid Conventional Commits subject' >&2
  exit 1
fi
if git log --format='%B' "${CC_START_SHA}..HEAD" | grep -iE 'co-authored-by|generated with'; then
  echo 'Blocked: unwanted commit trailer detected' >&2
  exit 1
fi
```

Skip the third check only when the user explicitly requested a co-author trailer.

Completion criterion. Every commit in `${CC_START_SHA}..HEAD` passes the Conventional Commits subject regex and unwanted-trailer check with exit status `0`, and scoped working tree changes are clean.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| CC-1 | Blind staging | Runs `git add .` or `git add -A` without reading diffs | Leaks unrelated edits, build output, or secrets into history | Inspect `git status` and `git diff` first; stage explicit paths or `git add -p` |
| CC-2 | Vague subject | Writes generic subjects like `fix: bug fix` | Hides behavioral delta from changelogs and `git bisect` | Name the repaired behavior (`fix(cart): clear discounts on logout`) |
| CC-3 | Misleading scope | Attaches a narrow scope to a repository-wide sweep | Misrepresents blast radius to reviewers | Omit scope on cross-cutting repository changes |
| CC-4 | Unexplained breaking flag | Adds `!` without a `BREAKING CHANGE:` footer | Alerts consumers without migration guidance | Pair every `!` with a `BREAKING CHANGE:` footer |
| CC-5 | Fabricated co-author | Adds unrequested or invented `Co-authored-by` trailers | Writes permanent false attribution into git history | Omit trailers unless explicitly requested with real identity |
| CC-6 | Mixed concerns | Bundles mechanical formatting with behavioral logic | Buries logic changes inside noisy whitespace diffs | Commit formatting (`style`) separately from behavioral changes |
| CC-7 | Unconfirmed pre-existing dirty files | Stages and pushes pre-existing modified files outside the current request, especially in sibling repos | Ships unreviewed or unrelated work-in-progress changes without consent | Leave pre-existing dirty files unstaged and ask the user explicitly before staging or pushing them |

## Boundary isolation

Manipulate git staging and commit creation exclusively. Never edit application source files, rewrite shared history, or stage `.env`, `*.pem`, `credentials.json`, `dist/`, or `build/`.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Staged path guard | Negative grep confirms zero credentials or build outputs in staged diff |
| Atomicity | Each commit covers one independently revertable logical unit |
| Subject syntax | Lowercase imperative under 72 chars matching `references/commit-types.md` |
| Breaking marker | Every `!` paired with a `BREAKING CHANGE:` footer |
| Session verification | `! git log "${CC_START_SHA}..HEAD"` subject and trailer checks exit `0` |
