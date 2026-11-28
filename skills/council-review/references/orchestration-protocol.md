# Orchestration protocol

Mechanics for discovering the caller environment and launching council threads via `t3-code` MCP tools.

## Environment discovery

Before creating reviewer threads, call `orchestrator_capabilities` with empty arguments (`{}`).

Extract three fields from the response:
1. `inheritedProviderInstanceId` (for example, `antigravity_panca_edanzz`)
2. `inheritedModel` (for example, `gemini-4-hydrogen`)
3. `inheritedOptions` (active model options list or map)

Record these values to `$CNL_RUN_DIR/discovery.json` (under `.agents/state/council-review/$CNL_RUN_ID/`).

## Batch thread creation

Create the three independent reviewer threads in a single `create_threads` call.
Set `target` on each thread to the extracted `providerInstanceId`, `model`, and `options` so all reviewers run on the exact provider configuration of the active conversation:

```json
{
  "threads": [
    {
      "title": "Adversarial Visual & Design System Audit",
      "prompt": "<seat-1-visual-audit-prompt>",
      "runtimeMode": "full-access",
      "interactionMode": "default",
      "target": {
        "providerInstanceId": "<inheritedProviderInstanceId>",
        "model": "<inheritedModel>",
        "options": "<inheritedOptions>"
      }
    },
    {
      "title": "Adversarial Interaction & Motion Physics Audit",
      "prompt": "<seat-2-interaction-audit-prompt>",
      "runtimeMode": "full-access",
      "interactionMode": "default",
      "target": {
        "providerInstanceId": "<inheritedProviderInstanceId>",
        "model": "<inheritedModel>",
        "options": "<inheritedOptions>"
      }
    },
    {
      "title": "Adversarial Accessibility & WCAG Audit",
      "prompt": "<seat-3-accessibility-audit-prompt>",
      "runtimeMode": "full-access",
      "interactionMode": "default",
      "target": {
        "providerInstanceId": "<inheritedProviderInstanceId>",
        "model": "<inheritedModel>",
        "options": "<inheritedOptions>"
      }
    }
  ]
}
```

Save returned thread identifiers and thread links into `$CNL_RUN_DIR/council-session.json`.

## Result collection and re-evaluation

Wait for each reviewer thread run to finish using `t3_thread_wait`, then read its messages using `t3_thread_read`:

```json
{
  "threadId": "<reviewer-thread-id>"
}
```

```json
{
  "threadId": "<reviewer-thread-id>",
  "view": "messages"
}
```

When scores fall at or below 9.00, apply code patches and dispatch the re-evaluation task to the failing thread using `t3_thread_send` (`mode: "auto"`), then wait via `t3_thread_wait` and read via `t3_thread_read`:

```json
{
  "threadId": "<reviewer-thread-id>",
  "mode": "auto",
  "message": "<re-evaluation-round-prompt>"
}
```
