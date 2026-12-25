---
name: ship-to-test
description: "Preview selected feature branches, then ship approved changes to a test branch and publish approved test-SNAPSHOT artifacts."
disable-model-invocation: true
argument-hint: "[branch] [projects...]  e.g. test service-a service-b; default branch argument: test"
---

# Ship to Test

A target push triggers test CI/CD. Report push, pipeline and artifact status separately. A successful push proves submission, not that CI passed.

## Preflight before any mutation

1. Discover the current repository or, from a workspace, its first-level Git repositories. With arguments, the first token is always the target branch; specify `test` explicitly before project names. Select only named projects or the current single repository. If selection is unclear, list candidates and ask. Order selected producers before consumers. Independent read-only preflights may run in parallel; execute approved projects sequentially.
2. For each project verify the remote, default branch, protection policy, source and target. Require a named, unprotected feature branch and an existing remote test-environment branch (`test` by default; alternatives require project evidence and explicit selection). Reject identical branches, a default branch on either side, detached HEAD, unfinished Git operations and a target checked out elsewhere. Unknown branch safety blocks that project.
3. Inspect outgoing commits, staged, unstaged and untracked changes, and any local target divergence. Block unexpected target-only commits and projects with unrelated edits in the shipping checkout. Preserve the original index and tree on a blocked preflight.
4. For each producer that may need publication, inspect the deploy command, required configuration, target repository, version mechanism and available permission evidence without writing or exposing secrets. List all coordinates the command can publish, including parent POMs and siblings. Before any commit or push, block the producer and its dependent consumers if the scope is unknown, a prerequisite is missing or the required version cannot be published. Report unverified permissions separately; a preflight is not proof of deployment.
5. Show one plan: projects, branches, outgoing changes, dependency rewrites, pushes and all possible publications. Obtain approval before writes. Reconfirm only if scope expands. Apply `git-workflow` and `code-quality-gate` §4 before publication. Reuse checks for unchanged work, including prior independent reviews; cover previously unreviewed risks. Block consumers of a blocked producer.

## Service dependencies

An inter-service dependency is an artifact one workspace project publishes and another declares in its build manifest; it integrates through the remote artifact repository, never through git. Artifacts consumed only by services outside the workspace are out of scope — their versions belong to their owners.

- **Version** — publish and consume `test-SNAPSHOT` only for approved dependencies between selected projects. Include each required manifest edit in the plan, even on a clean branch. If a required rewrite is not approved, block the affected project.

## Per-Project Pipeline

The project's current branch is its feature branch; the **target branch** is the one named in the invocation argument (`test` when none is given). Every step ends on its stated criterion.

1. **Commit approved changes** — apply only planned manifest edits. Skip if there is nothing to commit.
   - Follow `git-workflow` for atomic commits. If unrelated edits would enter the commit or follow the branch switch, stop before mutation.
   - Before each commit scan the staged delta with a redacting secret scanner (e.g. `gitleaks git --staged --redact`) or inspect added lines locally without printing values. On a hit or incomplete scan, undo only staging introduced by this run, preserve user edits and report the affected paths.
   - Done when the tree is clean.
2. **Push the feature branch** — verify the reviewed outgoing delta still matches the approved plan. Add `-u` when upstream is missing. Rejected because the remote branch moved → **Feature-branch catch-up**. Done when the intended commit is on the remote.
3. **Switch to the target branch** — fetch and recheck branch safety. Create a local tracking branch if missing, otherwise fast-forward only to `origin/<target>`. Stop on divergence.
4. **Merge the feature branch** — default merge commit, keeping full history on the shared branch. `Already up to date` → record "nothing to merge" and continue at step 5. Conflicts → **Conflict resolution**. Done when the merge commit exists.
5. **Push the target branch** — verify the outgoing commits and conflict resolutions against the plan and §4 review; stop on unapproved changes. Skip if unchanged. Verify the resulting remote SHA.
6. **Verify producer artifacts** — before continuing to any selected consumer, record the producer's final remote target SHA. For each required coordinate, check whether the published `test-SNAPSHOT` corresponds to that SHA (build metadata or a successful publication record identifying the commit and artifact). A version string or a skipped push alone proves nothing.
   - Skip deployment only for verified current artifacts. Otherwise deploy from the verified target commit with the project's command and required checks, even if step 3 fast-forwarded and step 5 skipped the push.
   - Recheck the actual publication set against the plan. A parent build is allowed only if every artifact it publishes was approved. If scope is unknown, expanded or deployment is not authorized, stop before publishing and block dependent consumers.
   - Retry once only for a confirmed transient failure with no publication. If status is uncertain, verify it before retrying.
   - Done when each required coordinate is verified current or a successful deployment from the recorded SHA is confirmed in the artifact repository. Block consumers on missing evidence or a changed target.
7. **Restore** — back on the feature branch, then the next project. Done when sitting on the feature branch with a clean working tree.

## Feature-branch catch-up

A feature push rejected as non-fast-forward means the remote feature branch moved — typically another worktree or a teammate pushed to it. A branch others push to moves by merge only, same as the target:

1. **Integrate** — fetch, then merge `origin/<feature>` into the local feature branch. Conflicts → **Conflict resolution**. Done when the merge commit exists.
2. **Retry the push** — recheck scope and review as in step 2 before retrying once. A second rejection goes to **Failure & isolation**.

## Conflict resolution

Every merge conflict (step 4, Feature-branch catch-up, a manifest conflict): read [references/conflict-resolution.md](references/conflict-resolution.md) before touching a hunk. Resolve deterministic hunks yourself; hand ambiguous hunks to the human.

### Conflict override

Human rejection ends the project: `git merge --abort`, fail the project. Abort is allowed here; the default is to finish the merge.

## Failure & isolation

- A remote rejection is a hand-off to the human: fail the project as-is — rebase, force-push, and retry stay the human's call. One exception recovers in-workflow: a feature push rejected because the remote branch moved goes through **Feature-branch catch-up** first.
- If publication fails or cannot be verified, preserve completed pushes and report the affected coordinates. Skip all dependent consumers, including transitive ones; name the blocked dependency in each result.
- On failure, abort only a merge this run started. Return to the original branch if safe. Preserve user edits and the index; report remaining state and any completed remote operations. Continue only with independent projects.

## Final report

Per-project table: project, feature branch, commits created, merge result (merged / nothing to merge / failed with reason), target push and CI status (including pending or unknown), target SHA, artifact coordinates and evidence (current / deployed / failed / unknown), and any blocked consumers.
