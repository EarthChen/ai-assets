---
name: oss-verify
description: "Use when given an upstream PR or issue URL to verify — bug-fix PR, feature PR, or issue with no fix attached: reproduce the claim, judge it, draft the review."
---

# Verify an upstream PR or issue

Reproduce the claim before you judge it. Read access to the repo is enough; write access is not assumed.

Three branches share the skeleton below; each carries its own step-5 criteria and step-6 verdict table:

- [bug-pr.md](references/bug-pr.md) — a PR claims a bug and a fix (default).
- [feature-pr.md](references/feature-pr.md) — a PR claims behavior, not a bug.
- [issue-flow.md](references/issue-flow.md) — an issue with no fix attached.

An issue with a linked fix PR is two artifacts: verify the symptom red on the base commit (issue-flow), then judge the PR against that red (bug-pr). Load both branch references plus [seats-and-tone.md](references/seats-and-tone.md) before step 2, and confirm with the user which artifact to verify first.

## Steps

1. Read the claim: `gh pr view <n> --comments`, `gh issue view <n> --comments`; put the diff in a file and read it from there (`gh pr diff <n> > /tmp/pr.diff`) — piping it through `head` hides hunks. Write down the claimed symptom and the claimed cause in one line each.
2. Determine your seat: who is the logged-in `gh` account relative to this issue/PR — maintainer (repo admin/maintain/push), author, or outside contributor? The check, run every time, is three lookups: `gh api user --jq .login`, the repo's `.permissions` block (`gh api repos/<owner>/<repo> --jq '.permissions'` — the only evidence the seat rests on), and the issue/PR's `user.login`. Carry the seat into steps 6-7; the draft's tone and the actions you may offer differ by seat — details, edge cases, and the tone table in [seats-and-tone.md](references/seats-and-tone.md). State the seat in the final report.
3. Isolate: one worktree per PR. Fetch the PR head with `gh pr checkout <n>` inside the worktree; done when `git rev-parse HEAD` matches the PR head.
4. Reproduce before and after. Find the test command in the repo (build files, CI workflow). Run the PR's tests, or the smallest test that shows the symptom, on the base commit (expect red), then on the PR head (expect green). In multi-module builds (Maven/Gradle), run from the repo root with upstream modules built (`-am` for Maven) and a permissive no-match flag (`-Dsurefire.failIfNoSpecifiedTests=false`), or filtered `-Dtest` runs fail on modules without the test. A PR with no test: write the smallest reproduction yourself and keep it out of the PR branch. A blocked reproduction (build fails, no test shows the symptom) takes the `not reproducible` verdict: comment with what you ran. Before writing a new harness, find an existing committed test at the same seam and reuse its bootstrap (server setup, model init, refer/export) — grep the test tree first. Maven surefire captures test stdout in `target/surefire-reports/TEST-*.xml` (system-out), invisible on the console; a `| tail` pipe also hides earlier modules' summaries — read the XML, not the console. Compile first (`test-compile`), then run tests — a compile error found via a full `test` run wastes a build.
5. Judge by the criteria in your branch reference, each answer backed by evidence you ran — a diff can read right and still fail when run. Items the author scopes out are follow-up suggestions, not blockers.
6. Draft the review and show it to the user. Pick the verdict from the branch reference's table.
   Match the seat's tone from [seats-and-tone.md](references/seats-and-tone.md). Phrase each finding as a question or an observation, never a command (outside seat: always; maintainer seat may state dispositions directly). Write the review text in the language the upstream repo already uses (check recent PR reviews and issue comments there), not the chat language. Say which language the draft is in when you show it.
   When your report explains a failure mechanism spanning three or more components, load the `show-me` skill and lead the explanation with one inline mermaid diagram; keep every prose section to three sentences or fewer, numbers in a table, actions in a list. Embed the diagram in the upstream comment too when the platform renders mermaid there (GitHub renders it in issues and PRs); keep the upstream text diagram-free only when it does not.
7. The last round before submission must be an explicit yes on the final text the user has seen; a next-step option selection, an option description, or silence does not count as text confirmation. Each publishable action — issue comment, PR review, pushing to an author's branch — is confirmed independently, never bundled into a routing choice. Top-level body: `gh pr review <n> --approve|--request-changes|--comment -b "<body>"`. Before submitting, strip any tool-attribution footer the local `gh` wrapper appended to the body (e.g. `Made with [Cursor](...)`) — upstream projects reject them. Findings tied to specific lines go inline on one pending review — see [inline-comments.md](references/inline-comments.md). When the maintainer user asks you to rebase, fix, or push on the PR directly, follow [maintainer-actions.md](references/maintainer-actions.md).
8. Clean up the worktree and its branch.

Done when the reply holds the step-5 answers, the commands and their key output (the red and green runs, or the reproduction attempts when there is no red), the verdict, and the review text.

## Several PRs

Dispatch one subagent per PR, each in its own worktree. Brief each with the PR URL, the claim's shape (bug fix or feature), their seat, steps 1 to 5, and "report only; draft the review but do not submit". Collect the reports in one table (PR, seat, step-5 answers, verdict), show it, then submit reviews one by one after the user confirms.
