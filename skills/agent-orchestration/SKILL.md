---
name: agent-orchestration
description: "Check before delegating: keep small changes inline. Route architecture decisions, security-sensitive code, Java build failures, and parallel exploration or review."
---

# Agent Orchestration

Apply **Delegate only when it pays** before direct calls, nested delegation, parallel workflows, or skills that launch workers. If a skill would delegate without justification, perform the applicable checks inline instead.

## Pick the workflow skill

Load model-invoked skills per the global "加载 Skill" rule, one skill per load: a step that needs two skills loads both.

| Need | Load the skill |
| --- | --- |
| Stress-test a plan or decision | `grilling` |
| Sharpen domain terms, glossary, ADRs | `domain-modeling` (with `grilling`: load both) |
| Build or fix test-first | `tdd` |

Only the user invokes planning commands. Use `feature-workflow` step 1 to decide when to offer them.

## Pick the agent

| Trigger | Agent |
| --- | --- |
| System-level architecture: design, scalability, trade-offs, ADR | `architect` |
| Feature-level "how this lands in existing code" blueprint | `code-architect` |
| Mandatory independent review (`code-quality-gate` §4) | One `code-reviewer` in focused mode. For a large feature, cover the entire implementation against its acceptance criteria; include any required risk checks. |
| Java/Maven/Gradle build failure | `java-build-resolver` |

Architect agents: `architect` for system-level depth, `code-architect` for feature-level speed.

## Pick the reviewer / simplifier

| Need | Use |
| --- | --- |
| Routine review, including PR/MR review | Main agent checks correctness, standards, and the request inline |
| Explicitly requested independent Standards + Spec review | `code-review` skill (Claude Code: `mattpocock-skills:code-review`) |
| Explicit deep audit | `code-reviewer` with `mode: full` |
| Simplify changed code (Claude Code only) | built-in `/simplify` |
| Simplify changed code in one git scope | `code-simplifier` agent |

For `code-reviewer`, include the absolute path to the `code-audit` skill directory. For context-heavy tasks, use `references/iterative-retrieval.md` only if the first result needs refinement.

## Delegate only when it pays

For code review, use `code-quality-gate` §4 as the sole delegation decision. The tables above select a tool only after that decision. The parallelism rules below cannot override it. For other work, pick the first matching row. Claude Code model choice follows `claude-model-selection`.

1. **Work inline by default.** Keep localized, low-risk changes in the main session through exploration, edits, verification, simplification, and self-review. Multiple files, independent checks, or a large existing branch do not by themselves justify delegation.
2. **Architecture decisions.** Evaluate local, reversible choices inline. Use one specialist when an independent analysis would change the decision. Reserve a panel for an explicit request or a decision that is both hard to reverse and consequential across systems. Choose only roles that answer distinct questions.
3. **Inline**: a single lookup or a step whose result the next step needs and whose input fits in context.
4. **One sub-agent that returns a summary**: verbose reading (logs, search sweeps, large files). Keep the main context for decisions.
5. **One sub-agent per task, dispatched in the same turn**: 2+ independent exploration or analysis tasks, each needing 3 or more tool calls.
6. **A lead with parallel workers**: only when the work is larger than one context window. A chain of dependent steps stays in one agent loop.

## Full agent catalogue

The complete list lives in `agents/*.md` — read it to discover `code-explorer`, `e2e-runner`, `performance-optimizer`, and the rest.
