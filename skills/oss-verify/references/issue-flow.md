# Issue flow (no fix attached)

An issue may claim a bug with no fix attached. Follow the skeleton in `SKILL.md` with these substitutions:

1. Step 2: no worktree and no `gh pr checkout`; work from the commit the issue reports. First check the other release branches (`git grep` the touched file across `origin/*`) — if a fix already landed elsewhere, the verdict becomes comment citing that branch.
2. Step 3: only the red run exists — reproduce on the base commit and keep the reproduction test out of any branch; it is the natural red baseline when the follow-up turn asks for a fix PR.
3. Step 4 — analyze before judging; answer each question in the report, backed by evidence you ran or code you read, not by reading a diff (there is none):
   - **Real** — does the reported behavior exist at all? Reproduce it, or show the code path exists and state plainly why reproduction was not feasible (environment, load, timing) and exactly what you ran. For intermittent reports, design an amplifying reproduction (concurrency, constrained buffers, forced slow consumers) instead of hoping for luck.
   - **Root cause** — name the code location and the broken invariant, not just the symptom; trace the failure call chain end to end.
   - **Scope** — which versions, configs, and code paths are affected; regression or long-standing (bisect when cheap, cite the introducing commit). This sets priority and which branches need the eventual fix.
   - **Ownership** — where the defect lives: this repo, or a dependency it misuses (container contract, library API). Misuse on our side is our fix; a dependency bug belongs in its tracker, and the comment says so with the evidence.
   - **Workaround** — does a current alternative exist? A workaround reachable at a documented extension point counts against necessity; document how to reach it and what it costs.
   - **Impact** — who hits it: default path or opt-in config; silent corruption, wrong data, crash, or hang. A silent default-path failure outranks a noisy opt-in one.
   - **Bug or not** — bug, intended behavior, or documented disclaimer (check the repo's threat model, spec, and maintainer dispositions for this class of report). A misdiagnosed or out-of-scope report still deserves a comment citing the source. If the report violates a claimed security property, route it to the security address instead of commenting publicly.
   - **Fix directions** — when it is a bug, enumerate the candidate directions (which layer to fix so all callers inherit it, responsibility pushed to callers, semantics change vs retry loop...), each with pros and cons: blast radius, callers affected, spec conformance, idempotency, maintenance cost. State which direction you would pick and why.
4. Step 5: the verdict table has no row for this. A confirmed reproduction with no fix maps to **comment** — name the failure mechanism and the recommended fix direction; do not fabricate an "after" run. Draft the comment with the `show-me` skill: include the failure call chain as one inline mermaid diagram (GitHub renders mermaid in issue comments) with short prose around it, so maintainers can see the mechanism at a glance. If it is not a bug, the comment states what you ran and cites the disclaimer or intended behavior.
5. Step 6: submit with `gh issue comment <n> --body`, not `gh pr review`.
