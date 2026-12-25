---
name: agent-orchestration
description: "Before delegating: decide whether independent context helps, then select workers. For reviews, use code-quality-gate §4 first."
---

# Agent Orchestration

## Delegate only when it pays

Apply this decision to direct, nested and skill-initiated delegation. For reviews, use `code-quality-gate` §4 once. If independence has already been decided, go directly to **Select the worker**. For other tasks:

- Keep localized work, single lookups and sequential steps inline. File count alone does not justify a worker.
- Use one worker to condense a large search or for a separate judgment that could change a consequential decision. If initial exploration leaves specific context gaps, follow [Iterative Retrieval](references/iterative-retrieval.md).
- Parallelize independent, substantial investigations with distinct questions. Use a panel only on request or for consequential, hard-to-reverse cross-system choices. Give each worker a scope, constraints and checkable result.

## Select the worker

Carry the original mode, scope and permissions through dispatch, resume and fallback. Select an executor here without reopening the delegation decision.

| Need | Worker or process |
| --- | --- |
| Independent review | `code-reviewer` in focused mode; include the `code-audit` directory, baseline, scope, acceptance criteria and invariants. Use a fresh context without the author’s verdict |
| Explicit deep audit | `code-reviewer` in full mode; direct `/code-audit` uses that command's axis routing |
| Explicit independent Standards + Spec only | `code-review` skill |
| System trade-offs / feature implementation design | `architect` / `code-architect` |
| Quick lookup / end-to-end code tracing | `Explore` / `code-explorer` |
| Complex or persistent Maven/Gradle failure | `java-build-resolver`; fix obvious local errors inline |
| Simplify one diff / requested repository-wide cleanup | `code-simplifier` / `refactor-cleaner` |

If a named worker is absent, brief a fresh general worker with the same constraints and relevant rules (review: `code-audit/rules.md`). Without workers, do optional work inline and report any unmet independence requirement. Verify returned evidence before relying on it.
