---
name: code-audit
disable-model-invocation: true
description: "Audit a diff or code scope across applicable Standards, Spec and language/security checks. Apply only selected findings."
---

# Code Audit

Keep findings separate by eligible axis. Read `rules.md` to resolve scope and eligibility before dispatch.

## Choose The Mode

- "audit" / "deep review" → inspect only; return ranked findings per axis. Do not edit.
- "apply" / "fix" → audit first, then apply only the findings the user selects, one at a time, verifying each (`rules.md`: Apply).

## Routing

The main session checks `code-quality-gate` §4 before choosing an execution strategy. Mandatory independence overrides file count, diff size and live discussion. Cover the required risks in an independent review; reuse it for matching scope. If unavailable, report the gap and withhold sign-off.

Run small remaining scopes inline. For context-heavy audits, dispatch read-only children in parallel for uncovered eligible axes. Use fresh contexts and collect findings before sharing conclusions. A delegated reviewer runs its assigned checks locally.

In Apply mode, present findings first. Resume the same workers with the user's selections or apply in the main session if resume is unavailable. Re-prove each selection under **Apply** in `rules.md`.

## Execute

Follow the selected path in [rules.md](rules.md). Include the absolute skill directory in each dispatch prompt.
