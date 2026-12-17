---
name: code-quality-gate
description: "Use before marking work done or when a security issue is discovered: security incident response, quality checklist, test-type selection, review severity."
---

# Quality Gate

The pre-completion gate. Apply all four sections to the current change; section 1 preempts everything else when triggered.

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

**MANDATORY review triggers** (each is a concrete event). The review is the mattpocock `code-review` skill (Claude Code name: `mattpocock-skills:code-review`); a diff that hits the security list below also gets the `code-reviewer` agent. A diff already reviewed in this session (the same diff, or that diff plus fixes for its findings) needs no second review.

- Before a push to a shared branch: the default branch, or a release or environment branch (`release/*`, `staging`, `test`). Your own feature branch is not shared. The `ship-to-test` skill is exempt: the user invokes it, and its target is a test environment.
- Before merging a PR / MR
- Step 4 of the `feature-workflow` skill

**Which diff gets which review** (at every trigger above; each lane below defines its row):

| Diff | Review |
| --- | --- |
| Touches a security trigger (list below) | `code-reviewer` agent, plus its own lane |
| Small diff | inline read |
| Mechanical diff | inline integration verification |
| Prose-only diff | inline fact check |
| Removal diff | inline reference check |
| Any other authored diff | two-axis `code-review` skill |

**Mechanical diff fast lane:** a diff made only of submodule pin bumps, dependency/lockfile updates, version bumps, and regenerated build output is a **mechanical diff**. At every trigger above, its review is inline integration verification instead of the two-axis skill or sub-agents: run the project's full verification command, plus the integration check the bump needs (a vendor skill bump: run the install, then check links and wrapper overrides against the new upstream content). Record the checks and their results as the review evidence. A diff that also edits authored source is not mechanical: review the authored part as usual.

**Small diff inline lane:** an authored diff of ≤ 50 changed lines across ≤ 3 files is a **small diff**; measure the full diff being landed (`git diff <default>...HEAD`), excluding test files, lockfiles, and generated output from the count. The main agent reviews it inline instead of dispatching the two-axis sub-agents: read the full diff against the repo's documented standards and the originating request, answer the four diff questions in `feature-workflow` step 4, and record the verdict as the review evidence. The security triggers below apply at any size. A diff over the bound gets the two-axis review.

**Prose doc fast lane:** a diff that only changes prose — text humans read and no agent or program loads or executes (README, contributing guides, design docs, code comments) — is verified inline instead of the two-axis review: every cited fact (command, path, version, described behavior) matches the environment or the source it describes, and links resolve. Record the checks as the review evidence. Instruction text an agent loads (skills, agents, rules, global instruction files) is behavior-bearing source, not prose: the small-diff lane routes it by size.

**Removal diff lane:** a diff that deletes files, submodules, or config entries and edits only the references to them, with ≤ 50 added lines of authored text, is a **removal diff**, whatever its file count. Verify inline: `grep` every removed name and path (none dangling), run the project's full verification command, read the added lines; record the results as the review evidence. A deleted security guard (authentication, authorization, validation) makes it a security-trigger diff with the full review.

**Security review triggers — STOP and use the `code-reviewer` agent when the diff touches any of:** authentication or authorization, cryptography, payment or financial logic, secrets or credentials handling, handling of user-supplied input (request parameters, uploads, URLs, file paths, shell arguments), SQL built from strings. Other diffs need no security dispatch.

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

**Reviewer routing:** the `agent-orchestration` skill's "Pick the reviewer / simplifier" table is the single route.

**Approval** (`code-reviewer` output; the single source for approval rules): Approve = no CRITICAL or HIGH; Warning = MEDIUM issues only (merge with caution); Block = CRITICAL or HIGH issues found. The code-audit language checklists use the same rule.

> The coding-style and testing rules carry further checklists.

## 5. Misses become checks

When human review catches something the gate missed, turn it into a diff-triggered checklist item: phrase the trigger so it reads from a diff, add it only after the same gap appears twice, and try to disprove it before enrolling. Prune stale items on each pass — a checklist that only grows trains ignoring.

## Completion criterion

Checklist passes for the change, required test types exist, review routing decided — and the incident protocol ran if anything security-related surfaced. A completion claim carries its evidence: the checks that ran with their results (E2E: screenshot or trace; a reported failure: the original output).
