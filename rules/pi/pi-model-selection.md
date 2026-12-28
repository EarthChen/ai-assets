# pi Model and Effort Selection

The user controls the main session model and effort. Map each worker's `agent-orchestration` tier to an explicit `model`. Pass effort as `thinking` on `Agent` or `effort` on workflow `agent()`.

| Tier | Model | Effort |
| --- | --- | --- |
| Light | `openai/gpt-6-luna` | Omit |
| Standard | `openai/gpt-6.3-astra` | `low` |
| Deep | `openai/gpt-6.3-astra` | `high` |
