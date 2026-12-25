---
name: code-quality-gate
description: "Use before marking work done or when a security issue is discovered: security incident response, quality checklist, test-type selection, review severity."
---

# Quality Gate

Apply all four checks (§§1–4) before handoff. A security incident takes priority (§1).

## 1. Security incident response (immediate)

If a security vulnerability or sensitive-data exposure is found in code, dependencies, or configuration — stop all other work:

1. STOP immediately
2. Use the **`code-reviewer`** agent (its security lens)
3. Fix CRITICAL issues before continuing
4. Rotate any exposed secrets
5. Review the entire codebase for similar issues

## 2. Code quality checklist (before marking done)

- [ ] Code is readable and well-named
- [ ] Size signals reviewed: a function past ~50 lines or nesting past 4 levels got a responsibility/cohesion check — signals, not automatic violations
- [ ] No hardcoded values (use constants or config)

## 3. Test types

Required where the project has the corresponding test surface:

1. **Unit Tests** — individual functions, utilities, components
2. **Integration Tests** — API endpoints, database operations
3. **E2E Tests** — critical user flows (framework chosen per language)

Troubleshooting failures: diagnose by loading the `diagnosing-bugs` skill → check test isolation → verify mocks are correct → fix the implementation, not the tests (unless the tests are wrong).

## 4. Review standards

### Review timing and scope

Default to inline review. Choose the scope before judging size or risk:

| Event | Scope | Review |
| --- | --- | --- |
| Local edit or follow-up | Current request's delta, including new files | Check affected callers and tests inline. |
| Feature ready for handoff (feature-workflow step 4) | Related changes across all iterations | Review once against the request and repo standards. Apply the risk gate below. |
| PR/MR review or merge | Full diff against the merge base of the target branch | Apply the delivery lanes below. |
| Push to a shared branch (default, release/*, staging, test) | All changes being pushed | Apply the delivery lanes before pushing. The user-invoked `ship-to-test` exemption still applies. |

A personal feature-branch push is not a new review milestone. For an explicit review request, honor the requested scope and depth. Reuse this session's review evidence for unchanged work. Verify fixes inline; re-review only new behavior or risks not covered by the prior review. At handoff, record the scope, checks, and remaining concerns.

### Independent risk review

Judge the behavior changed, not the filename or line count. At feature handoff, shared push, or PR/MR review or merge, dispatch one focused `code-reviewer` for unreviewed changes that:

- Change authentication, authorization, tenant isolation, or a critical validation decision.
- Change cryptographic protections, credential handling, or access to sensitive data.
- Change financial invariants such as who pays, the amount, settlement, or refund eligibility.
- Let untrusted input control execution, SQL structure, privileged operations, or access outside an allowed resource scope.
- Change locking, retries, or idempotency where a failure can cause an irreversible effect such as double charging or data loss.

Inspect unclear cases inline first. Routine DTO fields, JSON mapping, parameter validation, and parameterized queries stay inline unless they change one of those boundaries. Removing an ownership check triggers review even in a one-line diff. A suspected incident follows §1 immediately.

### Delivery lanes

Use the mechanical and prose checks during local work too. The size-based review lanes apply only to shared pushes and PR/MR review or merge. Apply the risk gate independently. For a requested deep audit, use `code-reviewer` once and include any required risk checks in its brief.

- **Mechanical only** (dependency pins, version bumps, regenerated output): run the full project checks and verify the affected integration inline.
- **Human-readable prose only**: verify facts, examples, and links inline. Agent instructions count as authored changes.
- **Removal only** (deletions and reference cleanup, ≤ 50 authored lines added): check for stale references, read additions, and run full verification inline. Removing a critical control still triggers risk review.
- **Small authored diff** (≤ 50 changed lines across ≤ 3 files, excluding tests, lockfiles, and generated output): review inline against the request and repo standards, including the four questions in `feature-workflow` step 4.
- **Other authored delivery diffs**: load the mattpocock `code-review` skill for Standards + Spec. Branch size alone never triggers a review agent during local edits.

When the diff handles requests, user input, or data access (even without a dispatch trigger), check the items that apply:

- [ ] All user inputs validated
- [ ] SQL injection prevention (parameterized queries)
- [ ] XSS prevention (sanitized HTML)
- [ ] CSRF protection enabled
- [ ] Authentication/authorization verified
- [ ] Rate limiting on public endpoints
- [ ] Error messages don't leak sensitive data

**Severity** (applies to `code-reviewer` agent / code-audit output only; the mattpocock `code-review` skill reports Standards and Spec findings without severity — address every Spec finding, fix or explicitly justify each Standards finding):

| Level | Meaning | Action |
| ------- | --------- | -------- |
| CRITICAL | Security vulnerability or data loss risk | **BLOCK** - Must fix before merge |
| HIGH | Bug or significant quality issue | **BLOCK** - Must fix before merge |
| MEDIUM | Maintainability concern | **WARN** - Consider fixing |
| LOW | Style or minor suggestion | **NOTE** - Optional |

**Approval** (`code-reviewer` output; the single source for approval rules): Approve = no CRITICAL or HIGH; Warning = MEDIUM issues only (merge with caution); Block = CRITICAL or HIGH issues found. The code-audit language checklists use the same rule.

> The coding-style and testing rules carry further checklists.

## 5. Misses become checks

When human review catches something the gate missed, turn it into a diff-triggered checklist item: phrase the trigger so it reads from a diff, add it only after the same gap appears twice, and try to disprove it before enrolling. Prune stale items on each pass — a checklist that only grows trains ignoring.

## Completion criterion

Checklist passes for the change, required test types exist, review routing decided — and the incident protocol ran if anything security-related surfaced. A completion claim carries its evidence: the checks that ran with their results (E2E: screenshot or trace; a reported failure: the original output).
