# Credentials and secret handling hygiene

Protocols for verifying, handling, and auditing credentials without leaking plaintext values into agent context, command logs, or working trees.

## Authoritative standards

| Standard | Publishing body | Reference URL | Focus |
|---|---|---|---|
| OWASP Secrets Management Cheat Sheet | OWASP Foundation | https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html | Secret lifecycle, storage, and zero-exposure handling |
| CWE-798 Hardcoded Credentials | MITRE Corporation | https://cwe.mitre.org/data/definitions/798.html | Embedded secret and token detection |

## Core discipline

Include these rules in every agent prompt for this domain:

```text
- Never emit plaintext secrets to terminal stdout, stderr, logs, artifacts, or agent conversation history.
- Verify credential presence by exit code or key name only; never dump .env files or full environment tables.
- Distinguish public identifiers (Stripe pk_*, Supabase anon key, Firebase public web config) from privileged credentials before classifying a finding.
- Return confirmed only when a real privileged secret is exposed across a trust boundary; use needs_validation when secret scope or rotation state is outside the repository.
```

## 1. Zero exposure inspection rules

1. **Verify non-empty presence without values.** Check exit status against a non-empty value match rather than printing file contents:
   ```zsh
   if grep -sqE '^(export[[:space:]]+)?DATABASE_PASSWORD=[^[:space:]#]+' .env; then
     echo "DATABASE_PASSWORD is set"
   else
     echo "DATABASE_PASSWORD is missing"
   fi
   ```
2. **Prohibited dump commands.** Never execute `cat .env`, `head .env`, `tail .env`, bare `env`, bare `printenv`, `set`, `echo "$SECRET_NAME"`, or `curl -v` / `--trace` on authenticated requests (those print `Authorization` headers to stderr). Check existence with `printenv KEY_NAME >/dev/null`.
3. **Redact tokens from traces.** Replace credential headers with `-H "Authorization: Bearer <REDACTED>"` in saved examples and logs.

## 2. Interactive credential collection protocol

Prompt the user with a single shell-portable silent input command (works in `zsh` and `bash`) that enforces `0600` permissions and clears shell memory:

```zsh
(
  umask 077
  printf "Enter API token: " >&2
  IFS= read -rs TOKEN
  printf "\n" >&2
  printf "API_TOKEN=%s\n" "$TOKEN" >> .env
  unset TOKEN
)
```

## 3. Pre-commit secret leak audit

1. Verify `.env`, `.env.local`, and key files match `.gitignore` via `git check-ignore -v .env`.
2. Scan staged additions printing **file paths only**, never raw secret values:
   ```zsh
   git diff --staged --unified=0 -- . | awk '/^\+\+\+ b\//{f=substr($0,7)} /^\+[^+]/{ if (tolower($0) ~ /(api[_-]?key|secret|password|bearer|private[_-]?key)/) print f ": potential secret match (value redacted)" }'
   ```
3. Revoke and rotate any credential that ever entered git history. Rewriting commits alone does not neutralize an exposed secret.

## 4. Client-side build and bundle prefix hygiene

| Framework | Public prefix | Exposure mode |
|---|---|---|
| Next.js | `NEXT_PUBLIC_` | Inlined into client JavaScript bundles |
| Vite | `VITE_` | Inlined into static frontend output |
| Nuxt | `NUXT_PUBLIC_` | Serialized into public client runtime config |
| Astro and SvelteKit | `PUBLIC_` | Exposed to client bundles |
| Expo and React Native | `EXPO_PUBLIC_` | Baked into packaged mobile application binaries |
| Create React App (legacy) | `REACT_APP_` | Inlined into client build artifacts |

### Credential placement boundaries

- Safe client values include public analytics identifiers, Stripe publishable keys (`pk_live_*`, `pk_test_*`), Firebase client configurations (`apiKey`, `projectId`), and Supabase anonymous keys (`anon`).
- Forbidden client values include Supabase `service_role` keys, Stripe secret keys (`sk_live_*`), database connection strings, third-party API private keys, JWT signing keys, and OAuth client secrets.

Scan repository source (excluding `.git`, `node_modules`, and build outputs) printing filenames and variable names only:

```zsh
grep -rEon --exclude-dir=.git --exclude-dir=node_modules --exclude-dir=dist --exclude-dir=.next \
  '(NEXT_PUBLIC_|VITE_|NUXT_PUBLIC_|PUBLIC_|EXPO_PUBLIC_|REACT_APP_)[A-Z0-9_]*(SECRET|KEY|TOKEN|PASSWORD|PRIVATE)' .
```

## Universal moves

- Separate public client identifiers from privileged server credentials (`service_role`, `sk_live_*`, signing keys, database URIs) before raising a finding.
- Trace every secret from storage (`.env`, vault, CI) through build bundling, error logs, and client serialization.

## Validation rules

1. Confirm the exposed token grants non-public authority and name the lower-trust reader that can obtain it.
2. Never copy real secret values into `findings.json`, `REPORT.md`, or scratch artifacts. Record file path, line number, and key name only.
