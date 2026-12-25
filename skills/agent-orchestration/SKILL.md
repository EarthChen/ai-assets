---
name: agent-orchestration
description: "Check before delegating: keep small changes inline. Route architecture decisions, security-sensitive code, Java build failures, and parallel exploration or review."
---

# Agent Orchestration

Apply **Delegate only when it pays** before selecting an agent or running a skill that dispatches workers.

## Pick the workflow skill

Load model-invoked skills per the global "加载 Skill" rule, one skill per load: a step that needs two skills loads both.

| Need | Load the skill |
| --- | --- |
| Stress-test a plan or decision | `grilling` |
| Sharpen domain terms, glossary, ADRs | `domain-modeling` (with `grilling`: load both) |
| Build or fix test-first | `tdd` |
| Standards + Spec review of a diff | `code-review` (Claude Code name: `mattpocock-skills:code-review`, because the bare name also names a built-in) |

Only the user invokes planning commands. Use `feature-workflow` step 1 to decide when to offer them.

## Pick the agent

| Trigger | Agent |
| --- | --- |
| System-level architecture: design, scalability, trade-offs, ADR | `architect` |
| Feature-level "how this lands in existing code" blueprint | `code-architect` |
| Independent risk review required by `code-quality-gate` §4 | One `code-reviewer` with `mode: focused`, exact scope, and the invariant to verify |
| Java/Maven/Gradle build failure | `java-build-resolver` |

Architect agents: `architect` for system-level depth, `code-architect` for feature-level speed.

## Pick the reviewer / simplifier

| Need | Use |
| --- | --- |
| Correctness bugs in a diff (Claude Code only) | built-in `/code-review` |
| Standards + Spec two-axis review of a diff | Load the mattpocock `code-review` skill (Claude Code name above) |
| Explicit deep audit | `code-reviewer` with `mode: full` |
| Simplify changed code (Claude Code only) | built-in `/simplify` |
| Simplify changed code in one git scope | `code-simplifier` agent |

For delegated reviews, include the absolute path to the `code-audit` skill directory. For context-heavy tasks, use `references/iterative-retrieval.md` only if the first result needs refinement.

## Delegate only when it pays

For code review, decide whether to delegate using `code-quality-gate` §4 first. The tables above select a tool, not a trigger. For other work, pick the first matching row below. Claude Code model choice follows `claude-model-selection`.

1. **Work inline by default.** Keep localized, low-risk changes in the main session through exploration, edits, verification, simplification, and self-review. Multiple files, independent checks, or a large existing branch do not by themselves justify delegation.
2. **Architecture decisions.** Evaluate local, reversible choices inline. Use one specialist when an independent analysis would change the decision. Reserve a panel for an explicit request or a decision that is both hard to reverse and consequential across systems. Choose only roles that answer distinct questions.
3. **Inline**: a single lookup or a step whose result the next step needs and whose input fits in context.
4. **One sub-agent that returns a summary**: verbose reading (logs, search sweeps, large files). Keep the main context for decisions.
5. **One sub-agent per task, dispatched in the same turn**: 2+ independent explore / review / analysis tasks, each needing 3 or more tool calls.
6. **A lead with parallel workers**: only when the work is larger than one context window. A chain of dependent steps stays in one agent loop.

## Full agent catalogue

The complete list lives in `agents/*.md` — read it to discover `code-explorer`, `e2e-runner`, `performance-optimizer`, and the rest.
