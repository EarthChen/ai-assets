# Worktree mechanics

Read when `SKILL.md`, Worktrees, picks a worktree. Prefer a worktree over stash + branch-switching: a stash is easy to lose, and a switch reinstalls dependencies.

Use `git worktree`.

## Create and remove

- Create: `git worktree add -b <branch> <path> <base>`.
- Place worktrees outside the repo directory, as a sibling `../<repo>-<branch>`: a nested worktree pollutes file search and tooling scans.
- After authorized cleanup checks in `git-workflow`, remove only the clean task-owned worktree with `git worktree remove <path>`.

## Rules

- One branch, one worktree: a branch checks out in one place only.
- Set up dependencies using the project workflow. Keep secrets in their authorized environment.
- Transfer only the requested delta, then compare the resulting diff with the intended changes. Preserve the original working tree and index. Report any remaining local changes or retained worktrees.
