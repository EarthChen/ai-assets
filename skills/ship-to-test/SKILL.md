---
name: ship-to-test
description: "Preview selected feature branches, then ship approved changes to a test branch and publish approved test-SNAPSHOT artifacts."
disable-model-invocation: true
argument-hint: "[branch] [projects...]  e.g. test service-a service-b; default branch argument: test"
---

# Ship to Test

Ship only approved changes to an existing test branch. By default, finish when the remote target SHA matches the intended commit, even for an unchanged target. Skip monitoring prompts, watchers, CI, repository and runtime queries unless needed for a mandatory check, an approved dependency check or an explicit follow-up.

Only monitor what the user explicitly requests, tied to the verified SHA. Monitoring never authorizes retries, uploads or deployment. An explicit artifact delivery request requires the artifact gate below; a plain request to ship a service does not.

## Test failures

Run the planned checks. Classify failures in this order:

1. **Mandatory gate:** Block the affected project regardless of baseline results. Never skip tests or weaken assertions.
2. **Confirmed unrelated, non-mandatory:** Continue without asking for a waiver or reopening approval. Report only in the final summary, grouped by cause with baseline SHA, affected tests and actual check status. Never describe a failed run as passing.
3. **New, worse or uncertain:** Pause the affected project and investigate.

To establish an unrelated failure, reproduce the same test and cause under equivalent conditions on a clean baseline without the change (feature before the patch, target before the merge). Refresh evidence when the base changes. Equal counts or names alone are insufficient. This exception never waives build, publication or deployment failures.

## Read-only preflight

1. **Select.** The first argument is the target (default `test`); specify `test` before project names. Inspect the current repo or first-level workspace repos. Group linked worktrees by canonical `git rev-parse --path-format=absolute --git-common-dir`, not directory name. Select named projects or the single unambiguous repo. Otherwise ask; a target worktree is not another project.
2. **Check live refs.** Use the remote HEAD and branch SHAs (`git ls-remote --symref`), hosting protection and push permissions. Do not trust cached tracking refs. Use read-only host comparisons for missing commits, not a pre-approval fetch. Require a named, unprotected feature and an existing test-environment target; alternatives to `test` need explicit selection and project evidence. Block detached HEAD, identical branches, default on either side, unknown safety or unfinished Git operations.
3. **Choose paths.** Inspect `git worktree list --porcelain`, staged, unstaged and untracked changes, outgoing commits and target divergence. Block unrelated edits. Never force checkout, reset a dirty tree, or create or remove worktrees during shipping.
   - **Free target:** Switch in the current checkout.
   - **Occupied target:** Propose only its existing same-repo worktree and name its path for approval. If dirty, busy or locked, stop and ask without touching it.
   - **Unexpected local target commits:** Block integration. For divergence offer a backup and fresh tracking branch. Discarding commits requires branch-specific approval and rechecking both tips and occupancy.
4. **Check compatibility before patching.** Compare each feature with the remote default branch. If behind, propose merging the missing upstream changes first, particularly existing API migrations. Check affected consumers **and test mocks** against the planned dependency versions. Do not import default-branch changes without approval or merge test into feature.
5. **Map dependencies and side effects.** Order selected producers before consumers by manifest dependencies. Include any required artifact verification in the approval plan. Only approved inter-project dependencies use `test-SNAPSHOT`; leave unrelated versions alone. List exact rewrites, including shared version properties. Inspect manifests and CI rules for automatic side effects. Only for requested artifact delivery, check deploy commands, repository, settings and permissions without revealing secrets; prefer local Maven publication where supported. Include every coordinate either local deploy or automatic CI could publish, including parents and siblings, excluding verified skips. Show large lists as a grouped manifest with an accessible full list. Block unknown scope, missing prerequisites or unavailable required versions; distinguish unproven permissions from confirmed denial.
6. **One approval.** Present projects in order, paths, branches, outgoing changes, default sync, manifest edits, checks, pushes and any automatic or requested publication scope. Batch open decisions. Before approval no mutations, including fetch, stash or staging. Follow `git-workflow` and `code-quality-gate` §4. Reuse applicable reviews and explicit waivers only within their scope. Reconfirm expanded scope, new risks or destructive actions, not unchanged decisions.

Preflight independent projects in parallel. Execute sequentially. A blocked producer blocks all dependent consumers, not independent projects.

## Execute each approved project

Before starting a selected consumer that needs a new upstream artifact, recheck the producer's remote target SHA and verify each required coordinate against it using **Artifact evidence** below, even without a delivery request. If the target changed, evidence is missing or verification is outside the approved scope, block the consumer and report the prerequisite. This check does not authorize monitoring or publication.

1. **Refresh.** Fetch and recheck remote tips, policy, paths and worktree state. Review changes since approval before integrating. Fast-forward a behind feature; merge divergent shared feature history, never rebase or force-push. Apply approved default sync before dependency rewrites. If edits overlap, preserve them and the index; do not silently stash, discard or stage unrelated work.
2. **Verify and commit.** Apply only planned edits. Run required checks, including affected test compilation. Commit atomically; skip empty commits. Before **every** commit, including merges, inspect the staged delta and scan added lines with a redacting scanner or locally without printing values. Use `--no-commit` for merge commits. On an unresolved hit or incomplete scan, undo only staging introduced by this run and stop. Require a clean feature tree.
3. **Push feature.** Verify the reviewed delta; set upstream if missing. A non-fast-forward rejection permits one fetch, reviewed merge and retry. Verify remote SHA even if no push was needed. Recheck before target merge and push: if a formatter advanced feature, verify formatting-only changes and fast-forward the feature, then include them in the target. Re-review other changes; stop on unapproved scope or repeated movement.
4. **Integrate target.** Recheck occupancy. If free, use `git switch <target>` in the current checkout (if missing locally, `git switch --track origin/<target>`). If occupied, use only the approved existing target worktree and leave the feature checkout in place. Stop if the approved path changed. Fast-forward only to the current remote target. Stop on unexpected divergence. Merge the feature with a merge commit, retaining history. Inspect the complete result and run affected checks before push. For **any conflict**, read [conflict resolution](references/conflict-resolution.md) before editing. Resolve mechanical differences, including indentation, without changing semantics. Ask on ambiguous intent. Abort this run's merge if the user rejects the resolution.
5. **Push target.** Confirm approved scope, checks, reviews and unchanged remote base. Push only if changed. Compare the live remote target SHA with the intended local commit, even for “already up to date”. Stop on mismatch or missing evidence. A rejected target push is a hand-off, not permission to retry.
6. **Optional follow-up.** Skip by default. For explicit monitoring, follow only the requested stage and report its actual outcome. For explicit artifact delivery, apply the artifact gate even on a skipped push.
7. **Restore.** Return switched checkouts to the original feature branch. Leave reused target worktrees on target. Verify clean status and record remote SHAs before moving on.

## Artifact evidence

Verify each required coordinate against the target SHA: match build provenance or a successful upload record to the repository's **current** resolved artifact. For mutable Maven snapshots compare timestamped versions in deploy logs and repository metadata; compare downloaded JARs with local outputs for local deploys. A version label, HTTP 200 alone, local cache or green pipeline is insufficient.

## Artifact gate (explicit delivery only)

- Build only from a clean checkout matching the verified remote target SHA. Require **Artifact evidence** for every requested coordinate before reporting delivery. Recheck the actual publication set before deploying. Use the approved project command and checks. For Maven use the project's JDK, settings and version mechanism; `-U` refreshes cached missing releases and snapshots. Do not bypass mandatory tests or CI gates.
- Coordinate with automatic publishers. Do not race another upload, blindly retry CI or republish verified current artifacts. If the user requires local publication, use the local build, not a pipeline result. Identify possible duplicate uploads in the plan. If CI is also publishing, establish its outcome before overlapping writes; obtain approval for any unplanned republication.
- On failure distinguish **none, partial, unknown** from logs and repository evidence. Retry once only for a confirmed transient failure with no upload. For cached Maven misses check the exact POM and JAR with authorized access before suggesting local refresh. After partial publication list uploaded and missing coordinates; stop dependent projects until recovery is approved and verified. Do not repeat an unchanged cached failure. A verified recovery does not turn failed CI green.

## Stop and report

Preserve completed pushes, user edits and original index. Abort only merges started here when abandoning a project; restore branches when safe. Report remaining local state and continue independent projects. On resume revalidate completed steps instead of repeating them.

Per project, report feature and target SHAs, merge and push outcome, checks and blockers. A verified push completes default shipping; do not claim CI, artifact or runtime success from it. For requested follow-up only, include the relevant CI link/status, verified coordinates or running version and any remaining gaps.
