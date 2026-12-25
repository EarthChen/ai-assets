---
name: refactor-clean
disable-model-invocation: true
description: Repo-wide entropy reclamation — prove and safely remove dead code, duplicate representations, speculative generality, and over-engineering.
---

# Reclaim Code Entropy

Treat code entropy as maintenance surface with no current load-bearing reason: extra representations, states, APIs, branches, packages, policies, or tests that the product must keep coherent.

This skill is repo-wide by design — cross-module dead code, duplicated truths, and structural over-engineering. For simplifying one git scope (uncommitted changes, recent commits, a PR/MR diff), use `code-simplify` instead.

## Choose The Mode

- For "audit", "find", "review", or "report", inspect only and return ranked candidates. Do not edit.
- For "apply", "remove", "clean up", "simplify", or "refactor", implement the safest requested cuts and verify them.
- Treat removal of a reachable user capability, supported public API, persisted format, or compatibility path as a product decision. Surface the visible tradeoff before changing it unless the user already made that decision explicitly.

## Routing

Resolve the mode and scope before choosing an executor. Read [rules.md](rules.md) and follow its mode-specific path. Keep small or interactive tasks inline. For a large scan, give the worker this directory’s absolute path, mode and scope.

- **Audit:** report findings and stop, including when every candidate is safe.
- **Apply:** scan first. For CAREFUL or RISKY candidates, obtain the user’s selection before applying. Otherwise proceed within the authorized scope. Resume the original worker if available; otherwise recheck and apply inline. Re-prove each finding before editing.
