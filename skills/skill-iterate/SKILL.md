---
name: skill-iterate
description: "Improve a misfiring skill and verify it with a blind task. Publish only on request."
disable-model-invocation: true
argument-hint: "[skill]  the skill that misfired (default: the one used in this session)"
---

# Iterate on a skill

A skill misfired: wrong tool, repeated exploration, or a correction from the user. Fix the skill, then prove the fix works on the task that failed.

## Steps

1. Find the miss. Read the session (current, or the one the user names) for the user's corrections, the wrong first command, and exploration that a stable fact would have saved. Ask the user to run `/retro` when the miss spans more than the skill. Write each miss as: task in the user's words → what the agent did → what it should have done.
2. Rewrite the narrowest layer. Load the `writing-for-agents` skill. A routing miss changes a Route row or the description; a missing stable fact goes into the reference file of its tool; a missing order of work becomes a short reference with a "Done when" line. Derived data (field lists, current values) stays out.
3. Test the miss in a fresh, read-only context. Keep expected answers hidden. Stop before external writes or mutations.
   - **Routing:** for automatic discovery, supply only the normal skill index and an unhinted request. Use separate contexts for a matching request and a near miss. Pass only if the intended skill is selected for the match and not for the near miss. Giving its path or name invalidates this test.
   - **Execution:** for manual commands or body changes, give the entry path and original task, not the solution. Collect references, proposed commands, flags, stopping point and result. Check against the task's acceptance criteria.
   - For a routing fix also verify execution separately. On a miss, revise the skill and rerun. Test any changed implementation with its own suite.

Done when each miss has a passing blind run and any changed implementation has passed its own checks. If no independent worker is available, report the missing blind run. Stop here by default.

## Publish only on request

Use `git-workflow` up to the authorized step. Treat updating a consuming repository as a separate operation. For an authorized pin update, verify the upstream merge SHA and a clean submodule, fetch and check out that exact commit, then verify the parent diff contains only the intended pointer change. Report the verified SHA and any remaining publication steps. Ask before installing new or renamed skills under `~`.
