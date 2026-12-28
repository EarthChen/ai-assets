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

If a named worker is absent, brief a fresh general worker with the same constraints and relevant rules (review: `code-audit/rules.md`). Without workers, do optional work inline and report any unmet independence requirement. Verify worker output against tests, builds or cited sources before relying on it.

## Select the capability tier

Use these tiers and retries only when the platform maps them to models. Otherwise follow the platform's model and retry rules. Classify each worker by the most demanding deliverable in its brief. A source-backed trace stays Light regardless of worker type, call depth or parent task. If the same brief also asks for a verdict or recommendation, use at least Standard.

| Tier | Work |
| --- | --- |
| Light | Report verifiable facts: search sources, trace end-to-end behavior with `code-explorer`, map stored fields, cite callers, summarize logs or run tests |
| Standard | Implement an agreed design (including concurrency or persistence), refactor, write tests, review or recommend changes |
| Deep | Resolve an open architecture or migration trade-off, diagnose competing failure hypotheses, reconcile conflicting evidence or address a demonstrated Standard reasoning gap |

Before dispatching a Deep worker, tell the user which specific decision, conflict or failed reasoning step requires it. If you cannot name one, use Standard.

For delegated research, ask the retrieval worker for facts linked to primary sources, conflicts and gaps. If the worker writes a note, use it as the draft for the final report. Check decisive claims, then synthesize in the main session if it already uses the model for that tier. Otherwise delegate synthesis at the required tier.

For incomplete work or inadequate reasoning, retry only the affected part with evidence: Light → Standard → Deep. Report unresolved gaps after Deep. Diagnose failing checks, missing dependencies and permission errors directly instead of escalating models.
