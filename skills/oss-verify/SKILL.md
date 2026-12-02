---
name: oss-verify
description: "Use when given an upstream PR or issue URL to verify — bug-fix PR, feature PR, or issue with no fix attached: reproduce the claim, judge it, draft the review."
---

# Verify an upstream PR or issue

Reproduce the claim before you judge it. Read access to the repo is enough; write access is not assumed.

Three branches share the skeleton below; each carries its own step-4 criteria and step-5 verdict table:

- [bug-pr.md](references/bug-pr.md) — a PR claims a bug and a fix (default).
- [feature-pr.md](references/feature-pr.md) — a PR claims behavior, not a bug.
- [issue-flow.md](references/issue-flow.md) — an issue with no fix attached.

## Steps

1. Read the claim: `gh pr view <n> --comments`, `gh pr diff <n>`; for an issue, `gh issue view <n> --comments`. Write down the claimed symptom and the claimed cause in one line each.
2. Isolate: one worktree per PR, following Worktrees in the `git-workflow` skill. Fetch the PR head with `gh pr checkout <n>` inside the worktree; done when `git rev-parse HEAD` matches the PR head.
3. Reproduce before and after. Find the test command in the repo (build files, CI workflow). Run the PR's tests, or the smallest test that shows the symptom, on the base commit (expect red), then on the PR head (expect green). In multi-module builds (Maven/Gradle), run from the repo root with upstream modules built (`-am` for Maven) and a permissive no-match flag (`-Dsurefire.failIfNoSpecifiedTests=false`), or filtered `-Dtest` runs fail on modules without the test. A PR with no test: write the smallest reproduction yourself and keep it out of the PR branch. A blocked reproduction (build fails, no test shows the symptom) takes the `not reproducible` verdict: comment with what you ran.
4. Judge by the criteria in your branch reference, each answer backed by evidence you ran — a diff can read right and still fail when run. Items the author scopes out are follow-up suggestions, not blockers.
5. Draft the review and show it to the user. Pick the verdict from the branch reference's table.
   Phrase each finding as a question or an observation, never a command. Write the review text in the language the upstream repo already uses (check recent PR reviews and issue comments there), not the chat language. Say which language the draft is in when you show it.
   When your report explains a failure mechanism spanning three or more components, load the `show-me` skill and draw that call chain as one inline diagram for the user; keep the upstream PR review text plain unless the user asks to embed the diagram.
6. Submit only after the user confirms the exact text, every inline comment, and the verdict. Top-level body: `gh pr review <n> --approve|--request-changes|--comment -b "<body>"`. Before submitting, strip any tool-attribution footer the local `gh` wrapper appended to the body (e.g. `Made with [Cursor](...)`) — upstream projects reject them. Findings tied to specific lines go inline on one pending review — see [inline-comments.md](references/inline-comments.md). Pushing a fix to the author's branch needs a separate yes.
7. Clean up the worktree and its branch.

Done when the reply holds the step-4 answers, the commands and their key output (the red and green runs, or the reproduction attempts when there is no red), the verdict, and the review text.

## Several PRs

Dispatch one subagent per PR, each in its own worktree. Brief each with the PR URL, the claim's shape (bug fix or feature), steps 1 to 4, and "report only; draft the review but do not submit". Collect the reports in one table (PR, step-4 answers, verdict), show it, then submit reviews one by one after the user confirms.
