# Maintainer actions on the PR

The verification flow ends in comment, approve, or request-changes. A maintainer seat may also be asked to act on the PR directly: rebase it, fix it, push to its branch. These actions follow their own posture, on top of the confirmation gate in SKILL.md step 7.

## Rebase

- The PR branch often carries stale merge commits of the base branch; a plain `git rebase` replays the pollution. Instead, branch off the current base and cherry-pick the author's own commits (`git log --no-merges --format='%h %an %s' <base>..<pr-head>`), which preserves authorship and commit messages. Never squash or reword their commits.
- Resolve conflicts by keeping the base's newer equivalent where one exists, and say so in the review ("the base already CASes via X — this hunk dropped"). Delete hunks the base has already absorbed rather than re-applying them.

## Test before pushing

- Run the affected tests on the rebased branch with step 4's command, and re-run the reproduction: red on the base commit, green on the rebased head. A pushed branch that fails its own CI is a broken promise to the author.

## Push

- Push with a lease, never a bare force: `git push <fork-url> +<local-branch>:<pr-branch> --force-with-lease=<pr-branch>:<expected-head-sha>`. The expected head comes from the PR's `headRefOid` before the work starts.
- The push rewrites the author's branch and triggers a CI re-run: announce what was pushed and why in the review or a comment, and get the user's explicit yes first (SKILL.md step 7 — the push is its own confirmation, separate from any review text).
- Pushing requires the fork to allow maintainer edits: check `gh pr view <n> --json maintainerCanModify` before promising the push.

## Cleanup

- Run `git worktree remove` from the main repo's directory — removing the worktree the shell is currently cd'd into kills the shell's working directory ("Unable to read current working directory") and the cleanup command itself fails.
- Delete the local branches created for the work; the PR branch lives on the author's fork and was pushed directly.
