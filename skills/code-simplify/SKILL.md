---
name: code-simplify
disable-model-invocation: true
description: Simplify code inside one git scope (uncommitted changes, recent commits, or a full PR/MR diff) while preserving exact behavior.
---

# Simplify Changed Code

Simplify the code inside one git scope without changing what it does. For repo-wide dead-code removal and cross-module structural refactoring, use `refactor-clean` instead.

## Choose The Mode

- "audit" / "review" / "report" → inspect only; return ranked findings. Do not edit.
- "apply" / "simplify" / "clean up" → implement the safest findings and verify them.

## Routing

Resolve the mode and scope before choosing an executor. Read [rules.md](rules.md) and follow its mode-specific path. Keep small or interactive tasks inline. For a large scan, give the worker this directory’s absolute path, mode and scope (`pipeline` unless the user explicitly requested simplification; only then pass `user-requested`).

- **Audit:** report findings and stop, including when every candidate is safe.
- **Apply:** scan first. If any change is ambiguous or affects a public API, persisted format or compatibility path, obtain the user’s selection before applying. Otherwise proceed within the authorized scope. Resume the original worker if available; otherwise recheck and apply inline. Re-prove each finding before editing.
