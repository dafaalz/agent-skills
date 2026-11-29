---
name: wizard
description: Use when generating self-contained interactive bash scripts or terminal wizards that guide a human through manual setup, credential provisioning, third-party dashboards, or one-off cutovers. Don't use for unattended batch scripts (author shell scripts directly), CI pipelines (author CI configuration directly), or automated test runners (use testing-patterns).
---

# Interactive wizard

Generate self-contained interactive bash scripts that guide human operators through manual steps, credential provisioning, external dashboards, or production cutovers safely.

<HARD-GATE>
Write-Target Boundary. Declare `WIZ_RUN_ID` before Step 1 and store workflow state under `$WIZ_RUN_DIR` (defaulting to `.agents/state/wizard/$WIZ_RUN_ID`). Write generated scripts strictly under `scripts/wizards/` (and executable mode verified). Never edit application source code, database configs, or tracked secret files. Any `.env`, `.env.*`, or `*credentials*` write target inside generated scripts must pass `git check-ignore --quiet <path>` at runtime before writing.
</HARD-GATE>

## Modes

Declare one operating mode before Step 1:
- **Generate mode (default).** Execute Steps 1 through 4 sequentially to author, validate, save, and verify an interactive bash wizard under `scripts/wizards/`.
- **Audit mode.** Execute Step 5 read-only against the target script recorded in `$WIZ_RUN_DIR/audit-target.txt` and emit suggested patches under `$WIZ_RUN_DIR/patches/`.

## Workflow

Bind run-scoped state paths once before Step 1:

```zsh
WIZ_RUN_ID="${WIZ_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
WIZ_RUN_DIR="${WIZ_RUN_DIR:-.agents/state/wizard/$WIZ_RUN_ID}"
mkdir -p "$WIZ_RUN_DIR/patches" scripts/wizards
```

### Step 1. Identify human prerequisites and manual boundaries

Isolate actions requiring external web dashboards, 2FA/hardware tokens, or `sudo`, map variable names and target `.gitignore`d files (such as `.env.local`), and define exact validation checks in `$WIZ_RUN_DIR/manual-steps.md`.

Completion criterion. `$WIZ_RUN_DIR/manual-steps.md` exists on disk listing every manual step, variable name, destination path, and verification command.

### Step 2. Draft script structure and terminal interaction (`Generate` mode only)

Assemble the bash skeleton with `set -euo pipefail`, `SIGINT`/`SIGTERM` cleanup trap, existing-state idempotency checks, step banners, browser confirmation URLs, and masked secret prompts (`read -s -p`):

```bash
#!/usr/bin/env bash
set -euo pipefail

echo "=== [Step 1/3] Provider Setup ==="
echo "Open this URL in your browser: https://console.example.com/api-keys"
read -r -p "Press [Enter] once you have created the key..."
read -s -p "Enter API Secret: " API_SECRET
echo ""
```

Completion criterion. Draft script checks prerequisites idempotently and masks all secret inputs via `read -s -p`.

### Step 3. Implement validation probes and safe persistence (`Generate` mode only)

Validate non-empty format, probe live endpoints separately from `set -e` using `mktemp` so curl network errors report clearly instead of dying silently, verify target `.gitignore` status with `git check-ignore --quiet`, and update the env file atomically with `chmod 600`:

```bash
if [[ -z "${API_SECRET}" ]]; then
  echo "Error: API secret cannot be empty." >&2
  exit 1
fi
HTTP_CODE_FILE="$(mktemp "${TMPDIR:-/tmp}/wizard-http.XXXXXX")"
if ! curl -s -o /dev/null -w "%{http_code}" --max-time 10 \
     -H "Authorization: Bearer ${API_SECRET}" \
     https://api.example.com/v1/auth-check > "${HTTP_CODE_FILE}"; then
  echo "Error: network failure reaching auth endpoint." >&2
  rm -f "${HTTP_CODE_FILE}"
  exit 1
fi
HTTP_CODE="$(cat "${HTTP_CODE_FILE}")"
rm -f "${HTTP_CODE_FILE}"
test "${HTTP_CODE}" -eq 200
ENV_FILE="${ENV_FILE:-.env}"
git check-ignore --quiet "${ENV_FILE}"
TMP_FILE="$(mktemp "${TMPDIR:-/tmp}/wizard-env.XXXXXX")"
if [[ -f "${ENV_FILE}" ]]; then
  grep -v "^API_KEY=" "${ENV_FILE}" > "${TMP_FILE}" || true
fi
printf 'API_KEY=%s\n' "${API_SECRET}" >> "${TMP_FILE}"
mv -- "${TMP_FILE}" "${ENV_FILE}"
chmod 600 "${ENV_FILE}"
```

Completion criterion. Script validates live credentials cleanly before persistence, enforces `git check-ignore --quiet`, and writes via `mktemp` plus atomic `mv`.

### Step 4. Deliver script and verify executable permissions (`Generate` mode only)

Write the final script to `scripts/wizards/<wizard-name>.sh`, run `chmod +x scripts/wizards/<wizard-name>.sh && bash -n scripts/wizards/<wizard-name>.sh`, verify mode bits via `ls -l`, and output the exact launch command `./scripts/wizards/<wizard-name>.sh`.

Completion criterion. `bash -n scripts/wizards/<wizard-name>.sh` exits `0` and executable bits confirm via `ls -l`.

### Step 5. Audit existing wizard scripts (`Audit` mode only)

Inspect the script path listed in `$WIZ_RUN_DIR/audit-target.txt` against all six audit checks without editing it, record results in `$WIZ_RUN_DIR/audit-report.md` (with columns `Invariant`, `Status`, `Evidence line`), and emit candidate fixes under `$WIZ_RUN_DIR/patches/`.

Completion criterion. `$WIZ_RUN_DIR/audit-report.md` exists on disk auditing all six invariants with line-number citations while `git diff --name-only` shows zero edits to the target script.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| WIZ-1 | Missing strict bash header | Omits `set -euo pipefail` or `SIGINT`/`SIGTERM` cleanup trap | Leaves temp secret files behind and ignores errors | Require strict header and cleanup trap on line 2 |
| WIZ-2 | Plaintext secret prompt | Reads tokens with unmasked `read` or echoes values to stdout | Leaks credentials in terminal scrollback and shell history | Capture secrets strictly with `read -s -p` |
| WIZ-3 | Unignored env write | Appends credentials to `.env` without checking `.gitignore` | Risks committing live secrets to version control | Gate env writes behind `git check-ignore --quiet` and `chmod 600` |
| WIZ-4 | Swallowed curl diagnostics | Lets `set -e` abort mid-pipeline without network error handling | Hides DNS or TLS failures from the operator | Capture HTTP status via `mktemp` inside an `if ! curl` guard |
| WIZ-5 | Non-idempotent re-runs | Overwrites configured keys without checking existing state | Breaks repeatable recovery on multi-step cutovers | Probe existing prerequisites before prompting |

## Boundary isolation

Write generated wizards exclusively under `scripts/wizards/` and state/audit patches under `$WIZ_RUN_DIR/`. Never write secrets into tracked repository files or execute unprompted destructive production mutations.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Fail-fast header | Starts with `set -euo pipefail` and cleans temp files via trap |
| Masked secrets | Captures tokens via `read -s -p` and checks `git check-ignore --quiet` |
| Live validation | Probes endpoints before saving and separates network failure from HTTP code |
| Safe persistence | Writes via `mktemp` plus atomic `mv` with `chmod 600` |
| Executable syntax | Passes `bash -n` and `ls -l` shows executable permission bit |
