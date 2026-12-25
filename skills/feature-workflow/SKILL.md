---
name: feature-workflow
description: "Use before changing code that adds or alters behavior (feature, fix, strategy or schema change): plan → TDD → simplify → review → commit pipeline, with the user-run vs model-run split."
---

# Development Workflow

For mechanical changes or human-readable prose only, use the inline checks in `code-quality-gate` §4. For behavior changes, follow the steps below. Planning depth does not change testing requirements.

1. **Match planning to the decision**
   - Clear, localized change: go directly to step 2.
   - Well-defined feature: state a short implementation plan and verification criteria.
   - Unresolved decision: inspect available evidence first. Ask only questions whose answers would change behavior, design, or scope. Use `grilling` for a decision that needs stress-testing and `domain-modeling` when domain terms need agreement.
   - For coordinated delivery or an explicit spec workflow, offer `/grill-with-docs` → `/to-spec` → `/to-tickets` → `/implement-spec`. Only the user invokes these commands. After that workflow implements the tickets, continue at step 4 on the integration branch.

2. **TDD Approach**
   - Load the `tdd` skill for the red-green-refactor loop; the gate is the global testing rule (every agreed seam has a test; 80% coverage is a reference); cross-stack testing principles (boundaries, isolation, flaky prevention, verification): Read `../testing-principles/SKILL.md`

3. **Code Simplification**
   - Simplify localized changes inline. For a larger pass, apply `agent-orchestration` before dispatching. If delegation pays, run the `code-simplifier` agent on the feature delta with the `code-simplify` directory path, `apply`, and `pipeline mode` in the brief.
   - Pipeline mode edits only lines this change added or modified, plus residue this change made unused. Pre-existing dead code or duplication in the touched files is reported, not removed (global rule: remove pre-existing dead code only when asked)
   - Preserves exact behavior — tests of surviving behavior pass without modification
   - For whole-repo dead-code removal and structural refactoring across files, use the `refactor-cleaner` agent instead
   - The user can invoke `code-simplify` or `refactor-clean` directly.

4. **Code Review**
   - Self-review edits inline as you work. Before handoff, apply `code-quality-gate` §4 to the accumulated feature delta. For a large feature, obtain the independent code review after implementation and tests, not during planning or after each edit.
   - Address every Spec finding; fix or explicitly justify each Standards finding
   - Check the following before handoff:
     - Data access: does a new or changed query scan a whole table, run once per item in a loop, or add a call that a cheaper existing one covers?
     - Leftovers: does the change obsolete a field, branch, or config key? Remove it in the same change.
     - Stability: does a value that crosses a boundary (database, RPC, config) travel as an explicit code, not an enum name or ordinal?
     - Reuse: does existing logic already produce this result or display?

5. **Commit & Push**
   - For requested Git operations, load `git-workflow` and stop at the requested step.
