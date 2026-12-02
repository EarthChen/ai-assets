---
name: oss-pr-verify
description: "Use when given an upstream PR or issue URL to verify: reproduce in a worktree, judge whether it is a real bug (or a working feature) and whether the change is needed, then draft the review."
---

# Verify an upstream PR or issue

A PR or issue claims a bug and a fix. Reproduce both claims before you judge them. Read access to the repo is enough; write access is not assumed. A feature PR claims behavior, not a bug — see Feature PRs below and follow the same skeleton.

## Steps

1. Read the claim: `gh pr view <n> --comments`, `gh pr diff <n>`; for an issue, `gh issue view <n> --comments`. Write down the claimed symptom and the claimed cause in one line each.
2. Isolate: one worktree per PR, following Worktrees in the `git-workflow` skill. Fetch the PR head with `gh pr checkout <n>` inside the worktree; done when `git rev-parse HEAD` matches the PR head.
3. Reproduce before and after. Find the test command in the repo (build files, CI workflow), never assume one. Run the PR's tests, or the smallest test that shows the symptom, on the base commit (expect red), then on the PR head (expect green). In multi-module builds (Maven/Gradle), run from the repo root with upstream modules built (`-am` for Maven) and a permissive no-match flag (`-Dsurefire.failIfNoSpecifiedTests=false`), or filtered `-Dtest` runs fail on modules without the test. A PR with no test: write the smallest reproduction yourself and keep it out of the PR branch.
4. Judge along four lenses, each answer backed by evidence you ran, not by reading the diff — a diff can read right and still fail when run:
   - **Correctness** — is it a real bug, fixed rightly? The symptom reproduces on the base commit; name the failure mechanism (the exception or wrong value at the receiving call site), not just a red test. The PR's test must be a real witness: it drives the actual failure path (real codecs, parsers, and wire formats, not mocks of the component under test), and you state the layer it leaves uncovered (unit vs integration vs deployment). Check the fix against the authoritative spec or reference implementation it claims to satisfy — a round-trip through the repo's own decoder proves self-consistency, not spec conformance (watch for spec-pinned details a self-test cannot see, e.g. an encoding alphabet). Search for sibling call sites handling the same field or protocol that the PR left broken.
   - **Necessity** — must it be fixed? Who hits it, and is the broken path default or opt-in config; what breaks; is the workaround real (reachable at a documented extension point); check the tracker for prior maintainer stance, reverted fixes, or a standing disposition for this class of report.
   - **Best fix** — is this the optimal way? Name the rejected alternatives (e.g. pushing the fix to a lower layer so all callers inherit it, or shifting responsibility to callers) and why this one wins on blast radius and idempotency; match the reference implementation's choice where one exists; items the author scopes out are follow-up suggestions, not blockers.
   - **Side effects** — does anything change beyond the bug? Callers, defaults, public API, other tests, and external consumers who may have adapted to the old broken output.
5. Draft the review and show it to the user. Pick the verdict by the answers:

   | Answers | Verdict |
   |---|---|
   | real, fix correct, no side effect | approve |
   | real, fix correct, but side effects present | judge each side effect: named and tolerable → approve, otherwise request changes |
   | real, fix wrong or too wide | request changes, with the failing case and a proposed change |
   | real, fix correct, but unnecessary (opt-in path, real workaround) | comment, citing the workaround and the impact that argues for or against fixing |
   | not reproducible, or intended behavior | comment, with what you ran |

   Phrase each finding as a question or an observation, never a command. Write the review text in the language the upstream repo already uses (check recent PR reviews and issue comments there), not the chat language. Say which language the draft is in when you show it.
   When your report explains a failure mechanism spanning three or more components, load the `show-me` skill and draw that call chain as one inline diagram for the user; keep the upstream review text plain unless the user asks to embed the diagram.

6. Submit only after the user confirms the exact text, every inline comment, and the verdict. Top-level body: `gh pr review <n> --approve|--request-changes|--comment -b "<body>"`. Findings tied to specific lines go inline on one pending review — see Inline comments below. Pushing a fix to the author's branch needs a separate yes.
7. Clean up the worktree and its branch.

Done when the reply holds the step-4 answers, the commands and their key output (the red and green runs, or the reproduction attempts when there is no red), the verdict, and the review text.

## Stop signals

If you catch yourself thinking one of these, stop and say what blocked you:

- "The build fails locally — I'll judge from the diff."
- "No test reproduces it — the diff looks right anyway."
- "The user is waiting — I'll skip the base-commit run."
- "The draft is done — I'll post it and show it after."

A blocked reproduction is the `not reproducible` verdict: comment, with what you ran.

## Inline comments

Findings tied to specific lines — the failing call site, a sibling call site the PR left broken — go inline; the verdict stays in the top-level body. Batch all comments into one pending review, then submit once:

```bash
gh pr view <n> --json commits --jq '.commits[-1].oid'   # head commit SHA

gh api repos/:owner/:repo/pulls/<n>/reviews -X POST \
  -f commit_id="<sha>" \
  -f 'comments[][path]=<file>' -F 'comments[][line]=<line>' -f 'comments[][side]=RIGHT' \
  -f 'comments[][body]=<finding>' \
  --jq '{id, state}'    # one comments[][path/line/body] triple per finding; state comes back PENDING

gh api repos/:owner/:repo/pulls/<n>/reviews/<id>/events -X POST \
  -f event="<verdict event: COMMENT|APPROVE|REQUEST_CHANGES>" -f body="<top-level body>"
```

A fenced `suggestion` block in a comment body replaces the cited lines — write it complete and compilable. `-f` takes strings, `-F` takes line numbers.

## Feature PRs

A feature PR claims behavior, not a bug. Follow the same skeleton with these substitutions:

1. Step 1: write down the promised behavior and the motivation in one line each, instead of symptom and cause.
2. Step 3: expect the new behavior absent on base and working on the PR head; a PR with no test takes the same smallest-exercise rule as above.
3. Correctness: judge the delivered behavior against the description and the relevant spec or reference implementation, and flag promises the diff does not deliver and diff behavior the promise does not cover. Name the observable behavior at the public interface (API, wire, config), not an exception at a receiving call site.
4. Necessity: judge project fit — maintainer stance, prior discussion, roadmap, and whether it belongs in core — not bug impact. An existing mechanism that already delivers the promise (built-in feature, config, plugin) counts against it.
5. Best fix: is this the simplest implementation that delivers the promise? Name the rejected alternatives — including building on an existing mechanism — and why this one wins on maintenance cost, not just capability.
6. Existing behavior: run the module's existing tests on the PR head, and name what changes for current users — new defaults, new validation on previously-accepted input, changed semantics, cost added to paths that never use the feature. A default change ships with an escape hatch (config that restores the old behavior).
7. Side effects weigh heavier: new public API (an undocumented one is a gap, not a nit), new defaults, new dependencies.
8. Step 5 picks the verdict from this table:

   | Answers | Verdict |
   |---|---|
   | promised behavior works on the PR head, delivery matches the promise, no side effect | approve |
   | works and matches, but side effects present | judge each side effect: named and tolerable → approve, otherwise request changes |
   | works, but delivery is wrong, falls short of the promise, or a clearly simpler implementation exists | request changes, with the failing case and the proposed change |
   | works and correct, but redundant — an existing mechanism already delivers it | comment, citing the existing mechanism |
   | works and correct, but unwanted by the project | comment, citing maintainer stance and prior discussion |
   | not delivered, or the behavior is absent on the PR head | comment, with what you ran |

## Several PRs

Dispatch one subagent per PR, each in its own worktree. Brief each with the PR URL, the claim's shape (bug fix or feature), steps 1 to 4, and "report only; draft the review but do not submit". Collect the reports in one table (PR, step-4 answers, verdict), show it, then submit reviews one by one after the user confirms.
