---
name: feature-workflow
description: "Before implementing a feature, bug fix, strategy or schema change: plan, verify behavior, simplify and review."
---

# Development Workflow

For behavior changes follow these steps. Mechanical edits and pure removals use the global testing rule and `code-quality-gate` §4 for any affected risk boundary. Prose-only changes need only the applicable document checks.

1. **Match planning to the decision**
   - Unexplained bug or regression: use `diagnosing-bugs` to reproduce the failure or test a falsifiable hypothesis. Establish the cause before implementing a fix.
   - Clear, localized change with a known cause: skip the written plan. Otherwise state a short plan and verification criteria. Surface only trade-offs that change the user's outcome.
   - Base decisions on project evidence. If a missing entry point prevents inspection, give a conditional plan and ask only for what you need to proceed.
   - For unresolved decisions, use `grilling` when the plan needs stress-testing and `domain-modeling` when terms need agreement.
   - For coordinated delivery or an explicit spec workflow, offer `/grill-with-docs` → `/to-spec` → `/to-tickets` → `/implement-spec`. Only the user invokes these commands. After that workflow implements the tickets, continue at step 4 on the integration branch.

   **Before the first edit**, compare the proposal with the smallest change using existing project patterns. For a local fix this can be a quick check against the current caller and regression test. For each design choice that applies:
   - **Reuse:** Check existing bindings, defaults and fallback paths before adding parsing, validation or a new mode.
   - **Ownership:** Trace where the decision belongs and how long its inputs must live. Keep simulations at the dependency boundary. Carry state across layers only when the existing contract cannot preserve required behavior.
   - **Frequency:** Move repeated work to the less frequent boundary when semantics allow. For example, index exact matches on reload but preserve priority and first-match semantics.
   - **Decision:** Keep an addition only if you can name the required behavior or failure case the simpler option misses. Resolve routine choices yourself; this check needs no separate approval.

2. **Implement and verify**
   - Define the expected result at the affected boundary. Apply the global testing rule and implement the smallest change that satisfies the request. Proceed when before/after evidence verifies the change and surviving behavior; otherwise report the blocker.

3. **Code Simplification**
   - Review the actual diff in reverse: what would break if each new field, mode, dependency or abstraction were removed? Remove unsupported additions, including any made obsolete by later edits. Rerun affected checks. For a substantial pass, follow `agent-orchestration`; give the simplifier the `code-simplify` directory, delta, `apply` and `pipeline mode`. Finish when only the intended delta and its residue changed and surviving tests pass unchanged.

4. **Code Review**
   - Apply `code-quality-gate` to the accumulated delta after verification. Resolve blockers before handoff.

5. **Commit & Push**
   - For requested Git operations, load `git-workflow` and stop at the requested step.
