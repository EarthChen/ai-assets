# Bug-fix PR flow

The default branch: a PR claims a bug and a fix. Follow the skeleton in `SKILL.md`; these are its step-5 lenses and step-6 verdict table.

## Step 5 — four lenses

- **Correctness** — is it a real bug, fixed rightly? The symptom reproduces on the base commit; name the failure mechanism (the exception or wrong value at the receiving call site), not just a red test. The PR's test must be a real witness: it drives the actual failure path (real codecs, parsers, and wire formats, not mocks of the component under test), and you state the layer it leaves uncovered (unit vs integration vs deployment). Check the fix against the authoritative spec or reference implementation it claims to satisfy — a round-trip through the repo's own decoder proves self-consistency, not spec conformance (watch for spec-pinned details a self-test cannot see, e.g. an encoding alphabet). Search for sibling call sites handling the same field or protocol that the PR left broken.
- **Necessity** — must it be fixed? Who hits it, and is the broken path default or opt-in config; what breaks; is the workaround real (reachable at a documented extension point); check the tracker for prior maintainer stance, reverted fixes, or a standing disposition for this class of report.
- **Best fix** — is this the optimal way? Name the rejected alternatives (e.g. pushing the fix to a lower layer so all callers inherit it, or shifting responsibility to callers) and why this one wins on blast radius and idempotency; match the reference implementation's choice where one exists.
- **Side effects** — does anything change beyond the bug? Callers, defaults, public API, other tests, and external consumers who may have adapted to the old broken output.

## Step 6 — verdict table

| Answers | Verdict |
|---|---|
| real, fix correct, no side effect | approve |
| real, fix correct, but side effects present | judge each side effect: named and tolerable → approve, otherwise request changes |
| real, fix wrong or too wide | request changes, with the failing case and a proposed change |
| real, fix correct, but unnecessary (opt-in path, real workaround) | comment, citing the workaround and the impact that argues for or against fixing |
| not reproducible, or intended behavior | comment, with what you ran |
