---
name: feature-workflow
description: "Before implementing a feature, bug fix, strategy or schema change: plan, verify behavior, simplify and review."
---

# Development Workflow

For behavior changes follow these steps. Mechanical edits and pure removals use the global testing rule and `code-quality-gate` §4 for any affected risk boundary. Prose-only changes need only the applicable document checks.

1. **Match planning to the decision**
   - Unexplained bug or regression: use `diagnosing-bugs` to reproduce the failure or test a falsifiable hypothesis. Establish the cause before implementing a fix.
   - Clear, localized change with a known cause: go directly to step 2.
   - Well-defined feature: state a short implementation plan and verification criteria.
   - For unresolved decisions, use `grilling` when the plan needs stress-testing and `domain-modeling` when terms need agreement.
   - For coordinated delivery or an explicit spec workflow, offer `/grill-with-docs` → `/to-spec` → `/to-tickets` → `/implement-spec`. Only the user invokes these commands. After that workflow implements the tickets, continue at step 4 on the integration branch.

2. **Implement and verify**
   - Define the expected result at the affected boundary. Apply the global testing rule and implement the smallest change that satisfies the request. Proceed when before/after evidence verifies the change and surviving behavior; otherwise report the blocker.

3. **Code Simplification**
   - Simplify the feature delta inline and rerun affected checks. For a substantial pass, follow `agent-orchestration`; give the simplifier the `code-simplify` directory, delta, `apply` and `pipeline mode`. Finish when only the intended delta and its residue changed and surviving tests pass unchanged.

4. **Code Review**
   - Apply `code-quality-gate` to the accumulated delta after verification. Resolve blockers before handoff.

5. **Commit & Push**
   - For requested Git operations, load `git-workflow` and stop at the requested step.
