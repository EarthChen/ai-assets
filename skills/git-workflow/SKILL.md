---
name: git-workflow
description: "Use for Git commits, pushes, PRs/MRs, merges, branch cleanup and worktrees."
---

# Git Workflow

GitHub Flow: every change lands on the default branch through a PR from a feature branch.

## Commit

```
<type>(<scope>)?: <description>

<optional body>
```

Types: feat, fix, refactor, docs, test, chore, perf, ci. Scope is optional. The repository's own convention (`git log`) wins when it differs.

One commit, one concern. Inspect staged, unstaged and untracked changes first. If unrelated hunks are already staged in a target file, stop before staging and ask how to isolate them. Otherwise stage only authorized paths or hunks and verify the exact commit diff. Preserve unrelated staged and unstaged edits; use a separate checkout or stop if isolation is uncertain.

## Land a Branch

Run only the authorized part of commit → push → PR/MR → merge → cleanup. "Commit" ends locally; "push" publishes the specified commits; "open a PR" includes publishing its branch, not merging it. "Commit and merge", "land" or "ship to main" authorizes the full sequence for the named change. When intent is unclear, stop at the last authorized step and ask before the next side effect. Before a shared push, PR/MR or merge, apply `code-quality-gate` §4.

1. Detect the default branch: `git symbolic-ref --short refs/remotes/origin/HEAD` (strip `origin/`; it may be `main` or `master`). Name it to the user before the first push or merge.
2. Detect the host from `git remote get-url origin`. GitHub: `gh`. GitLab: `glab`, see [references/gitlab-mr.md](references/gitlab-mr.md), which also covers several projects at once and a branch that conflicts with the default branch.
3. First push of a repository: list tracked files over 5 MB and files named `.env*`, `*.pem`, `*.key`, or `id_*`. Each hit needs the user's explicit yes before the push. (A user may commit `.env` to a private repo on purpose; that call is theirs.)
4. Commit on a feature branch cut from the default branch (see Worktrees for where to cut it). Read every commit and `git diff <default>...HEAD`, not the last commit alone. Push with `-u`. Before writing the PR body, load the mattpocock `pr` skill (Claude Code name: `mattpocock-skills:pr`) and fill its template, plus two parts it lacks:
   - The first line of **Summary** says in one sentence why the change exists: the problem it solves, or what it makes possible.
   - When the change carries a migration, a compatibility constraint, a deliberate omission or a surprising decision, add `## Special things to note` after Summary, with 1–3 bullets.
   - When creating or editing a PR or issue body with `gh`, strip tool-attribution footers the local `gh` wrapper appends (e.g. `Made with [Cursor](https://cursor.com)`) — upstream projects reject them; verify the tail of the body after every create/edit.
5. Before an authorized merge, record the reviewed source SHA and verify project checks, approvals and CI for that SHA (`gh pr checks --watch` on GitHub). A clean merge state alone is insufficient. If checks are absent, verify project policy; stop on unresolved requirements. Bind the merge to that SHA (`gh pr merge <id> --squash --match-head-commit <reviewed-sha>` or the GitLab reference). Adapt squash to repository policy. A changed head requires review and verification of the new delta. If the host cannot enforce the expected head, stop before merging and report the gap.
6. Cleanup only within scope. Verify the host reports the reviewed source SHA as merged, including for squash merges, and the source branch has not advanced. Preserve unrelated work, pre-existing branches and worktrees unless their removal was approved. Return to the starting checkout, remove clean task-owned worktrees before their branches, and use normal branch deletion. If deletion is refused, report what remains.

For a partial request, verify the last authorized operation. For a full landing, verify the merge result on the remote default branch, restore the intended checkout and fast-forward the local default branch when safe. Account for each task-owned branch and worktree, including any retained resources. Report the commit or URL and unresolved steps; distinguish a successful merge from incomplete cleanup.

Push the default branch only through a merged PR; force-push never targets it.

## Worktrees

Cut the feature branch in the lightest place that keeps the tree safe:

1. **`git switch -c <branch>`** when `HEAD` is at the default branch tip and switching preserves unrelated work and staging.
2. **A worktree** when `switch` would conflict (the default branch moved), when the current branch must stay as it is, or for parallel agents, a hotfix beside work in progress, or a risky experiment.

Worktree mechanics (placement, dependencies, removal): [references/worktrees.md](references/worktrees.md).
