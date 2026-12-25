# pi Model and Effort Selection

The user controls the main session model and effort.

Use `agent-orchestration` to decide when and how many workers to dispatch. For each worker, set `model` explicitly. Pass the reasoning level as `thinking` on `Agent` and `effort` on workflow `agent()`. Pick the first matching row:

| Work | Model | Level |
| --- | --- | --- |
| Complex: weigh architecture trade-offs, diagnose ambiguous failures, plan migrations, or reconcile conflicting evidence | `openai/gpt-6.3-astra` | `high` |
| Simple, easy to verify: locate definitions or callers with `Explore`, extract log entries, run tests, or summarize facts | `openai/gpt-6-luna` | Omit |
| All other workers, including scoped edits, writing tests, and reviews | `openai/gpt-6.3-astra` | `low` |

Verify worker output against a test, build or cited source. For inadequate reasoning or incomplete work, retry only the affected part with evidence: Luna → Astra low → Astra high. Report unresolved gaps after high. Diagnose real check failures and missing dependencies or permissions directly; changing models does not resolve them.
