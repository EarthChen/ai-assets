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

Review is mandatory. The main agent reviews inline by default. Git operations and diff size do not trigger delegation. Use the event to choose the review scope:

| Event | Scope | Review |
| --- | --- | --- |
| Local edit or follow-up | Current request's delta, including new files | Check affected callers and tests inline. |
| Feature ready for handoff (feature-workflow step 4) | Related changes across all iterations | Apply the independent review rules below before declaring the feature complete. |
| PR/MR creation, review, or merge | Full diff against the merge base of the target branch | Check for missing feature or risk reviews. Review other uncovered changes inline. |
| Push to a shared branch (default, release/*, staging, test) | All changes being pushed | Check the outgoing delta for missing feature or risk reviews before pushing. The user-invoked `ship-to-test` exemption still applies. |

A personal feature-branch push is not a new review milestone. For an explicit review request, honor the requested scope and depth. Reuse this session's review evidence for unchanged work. Verify fixes inline; re-review only new behavior or risks not covered by the prior review. At handoff, record the scope, checks, and remaining concerns.

### When to delegate

**Large feature — mandatory independent code review.** After implementation and tests, before handoff or merge, have one independent `code-reviewer` review the complete feature delta, including new files and tests. Classify by business impact and design complexity: a new workflow coordinating multiple modules, a core state-machine change, or a cross-service contract migration qualifies. A bulk rename, documentation sync, or routine change spanning many files does not.

Give the reviewer the baseline, acceptance criteria, and invariants. Check the implementation against the request, interactions across modules, failure paths, compatibility, and test coverage. Include any risks below in that same review. Wait for the verdict and resolve blockers before delivery. Reuse it at PR and merge time; a plan review or self-review cannot substitute for it.

**Other changes.** Outside mandatory risk cases, delegate only for an explicit independent review request, a user-selected review workflow, or a concrete verification gap that inline review cannot close. State the reason and scope before dispatch. A routine request to review or merge is not a request for independent review.

**High risk — mandatory at any size.** At feature handoff, shared push, or PR/MR creation, review or merge, include these checks in the independent review. If none is planned, dispatch one focused `code-reviewer` for unreviewed changes that:

- Change authentication, authorization, tenant isolation, or a critical validation decision.
- Change cryptographic protections, credential handling, or access to sensitive data.
- Change financial invariants such as who pays, the amount, settlement, or refund eligibility.
- Let untrusted input control execution, SQL structure, privileged operations, or access outside an allowed resource scope.
- Change locking, retries, or idempotency where a failure can cause an irreversible effect such as double charging or data loss.

Inspect unclear cases inline first. Routine DTO fields, JSON mapping, parameter validation, and parameterized queries stay inline unless they change one of those boundaries. Removing an ownership check triggers review even in a one-line diff. A suspected incident follows §1 immediately.

### Inline checks

- **Authored changes**, including agent instructions: compare the diff with the request and repo standards. Answer the four questions in `feature-workflow` step 4. Record evidence and unresolved issues regardless of diff size.
- **Mechanical only** (dependency pins, version bumps, regenerated output): run full project checks and verify the affected integration.
- **Human-readable prose only**: verify facts, examples, and links.
- **Removal only**: check for stale references, read the cleanup diff, and run full verification. Removing a critical control still triggers risk review.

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
