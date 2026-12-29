---
name: code-quality-gate
description: "Review or hand off code, behavior-changing configuration or agent instructions; check a shared push, PR or merge; respond to a security incident. For prose-only edits use the global document checks."
---

# Quality Gate

Apply the checks relevant to the requested scope. Review is read-only unless the user authorized edits.

## 1. Security incident response (immediate)

**Embedded secrets.** Environment variable references are not secrets. For a suspected or confirmed embedded credential, pause the affected action and warn about its location, who can access it and persistence in Git history. Offer external configuration. Omit values and prefixes even in diagnostics. Intentional inclusion is waivable only for the accepted credential, repository and extent of exposure. An accepted finding does not block §4. Workers without confirmation report to the parent.

**Incidents.** For exposure outside the accepted scope or another critical security issue, pause affected operations. Report the location, impact and evidence without sensitive values. A worker alerts its parent and stops; the main session handles escalation. Keep the original permissions: fix only within authorized scope, and obtain separate authorization for credential rotation, external actions or broader investigation. Report containment and remaining risk separately. Block affected delivery while critical issues remain.

## 2. Check the changed artifact

Compare the delta with the request and project standards, including new files.

- **Code:** check affected callers, failure paths, reuse and obsolete artifacts. For changed queries check scans and per-item calls; for persisted or wire values verify stable encodings. Check unexplained business thresholds, retry limits and environment-specific literals.
- **Configuration:** check defaults, compatibility and the resulting runtime behavior.
- **Agent instructions:** trace triggers and exclusions, precedence, reachable dependencies and fallback, authority to act and observable completion. Check both intended and unintended routes.

## 3. Verification

For implementation apply the global testing rule. For review only, use available evidence and perform only permitted checks. Report missing evidence without requiring a test run to finish the report.

## 4. Review standards

### Review timing and scope

Review is mandatory. The main agent reviews inline by default.

**Instruction-only changes.** Review Skill and rule text and their generated copies inline under §2, even when they describe high-risk operations. Dispatch `code-reviewer` for these changes only on explicit user request. For mixed changes, apply the triggers below to the actual code or runtime configuration, including scripts bundled with a Skill.

Git operations and diff size do not trigger delegation. Use the event to choose the review scope:

| Event | Scope | Review |
| --- | --- | --- |
| Local edit or follow-up | Current request's delta, including new files | Check affected callers and tests inline. |
| Feature ready for handoff | Related changes across all iterations | Apply the independent review rules below. |
| PR/MR creation, review, or merge | Full diff against the merge base of the target branch | Check for missing feature or risk reviews. Review other uncovered changes inline. |
| Shared push (including test and release branches) | Entire outgoing delta | Check for missing feature or risk reviews before pushing. |

A personal feature-branch push is not a new review milestone. For an explicit review request, honor the requested scope and depth. Reuse this session's review evidence for unchanged work. Verify fixes inline; re-review only new behavior or risks not covered by the prior review. At handoff, record the scope, checks, and remaining concerns.

### When to delegate

**Large feature — mandatory independent review.** Review the complete feature delta after implementation and verification, before handoff or merge. A new multi-module workflow, core state-machine change or cross-service contract migration qualifies. A bulk rename, documentation sync or routine change across many files does not.

Give the reviewer the baseline, acceptance criteria, and invariants. Check the implementation against the request, interactions across modules, failure paths, compatibility, and test coverage. Include any risks below in that same review. Wait for the verdict and resolve blockers before delivery. Reuse it at PR and merge time; a plan review or self-review cannot substitute for it.

**Other changes.** A routine review or merge request stays inline. Use the applicable checks here and language references; load a separate review workflow only when the user selects it. Outside mandatory cases, delegate only on explicit request or for a concrete verification gap that inline work cannot close. State the reason and scope first.

**High risk — mandatory at any size.** At handoff, shared push, PR/MR creation, review or merge, include all uncovered risks in one independent review. If none is planned, initiate a focused review even for a one-line change that does any of the following:

- Change authentication, authorization, tenant isolation, or a critical validation decision.
- Change cryptographic protections, credential handling, or access to sensitive data.
- Change financial invariants such as who pays, the amount, settlement, or refund eligibility.
- Let untrusted input control execution, SQL structure, privileged operations, or access outside an allowed resource scope.
- Change locking, retries, or idempotency where a failure can cause an irreversible effect such as double charging or data loss.

Inspect unclear cases inline first. Routine DTO fields, JSON mapping, parameter validation, and parameterized queries stay inline unless they change one of those boundaries. Removing an ownership check triggers review even in a one-line diff. A suspected incident follows §1 immediately.

### Execution

After deciding independence here, use `agent-orchestration` → **Select the worker**. Default to one focused reviewer for the entire named scope. If independence is required but unavailable, mark sign-off Incomplete and pause delivery. A worker reports to its parent instead of delegating.

### Request and data boundaries

When the diff handles requests, user input, or data access (even without a dispatch trigger), check the items that apply:

- [ ] All user inputs validated
- [ ] SQL injection prevention (parameterized queries)
- [ ] XSS prevention (sanitized HTML)
- [ ] CSRF protection enabled
- [ ] Authentication/authorization verified
- [ ] Rate limiting on public endpoints
- [ ] Error messages don't leak sensitive data

**Severity** for reviewer and audit findings. For Standards + Spec reports without severity, address every Spec finding and fix or justify each Standards finding before delivery.

| Level | Meaning | Action |
| ------- | --------- | -------- |
| CRITICAL | Security vulnerability or data loss risk | **BLOCK** - Must fix before merge |
| HIGH | Bug or significant quality issue | **BLOCK** - Must fix before merge |
| MEDIUM | Maintainability concern | **WARN** - Consider fixing |
| LOW | Style or minor suggestion | **NOTE** - Optional |

**Verdict:** Block if any CRITICAL or HIGH; otherwise Warning if any MEDIUM; otherwise Approve. Report missing required evidence separately as Incomplete; it prevents sign-off regardless of verdict.

## 5. Misses become checks

When human review catches something the gate missed, turn it into a diff-triggered checklist item: phrase the trigger so it reads from a diff, add it only after the same gap appears twice, and try to disprove it before enrolling. Prune stale items on each pass — a checklist that only grows trains ignoring.

## Completion criterion

- **Review:** finish when the requested scope, findings and evidence gaps are reported. Respect read-only and no-test requests. A completed report may still block delivery.
- **Delivery:** require the global testing gate and all mandatory independent reviews to pass without blockers. Report check commands and results, API assertions or relevant UI screenshots/traces as applicable. Redact sensitive failure evidence.
