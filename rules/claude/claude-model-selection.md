# Model and Effort Selection

## Subagent and workflow models

Choose the worker model by task. Omit `model` for the session model; otherwise set it explicitly.

- `haiku`: work where a mistake is cheap to spot. Find files, read logs, run tests, summarize, classify, extract.
- `sonnet`: well-scoped work against a clear spec. Repeated investigation, review, or drafting tasks. Research legwork: read docs and source, extract facts with citations. Bulk workers under a lead model.
- Session model (omit `model`): code edits, judgment calls, architecture, research synthesis, review verdicts.
- `fable`: major refactors or migrations, architecture planning, a lead that coordinates 10 or more agents.

Apply the same task mapping to built-in agents such as Explore.

A migration or a performance optimization stays on the session model or higher, even against a clear spec.

## When the result falls short

Take these steps in order. Stop at the first one that works.

1. Give the work a self-check: a test, a build, a script that calls the endpoint, or for research, a spot-check of cited claims against their sources.
2. Raise effort one level, up to `high`.
3. Move to the next model up, at a lower effort than the smaller model used. After `high`, that is `medium`.

When outcomes are checkable automatically, run everything at `low` effort and re-run only the failures at `high`.

## Session model switch

When the task does not fit the session model, recommend a switch to the user in one line. The user makes the switch.

- Up to `fable`: the `fable` work above, scientific or quantitative analysis, long unattended runs, or `opus` at `high` still falls short.
- Down to `sonnet`: well-scoped bug fix, feature against a spec, everyday documents, interactive chat.

Recommend the switch at a natural break, with `/compact` first. The prompt cache belongs to the model that wrote it: a move down a tier, or any move away from `fable`, drops the earlier reasoning.

## Delegation

When to use a subagent at all, and how many: the `agent-orchestration` skill. This rule only picks the model.
