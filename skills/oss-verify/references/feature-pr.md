# Feature PR flow

A feature PR claims behavior, not a bug. Follow the skeleton in `SKILL.md`; these are its step-1/3 substitutions, step-4 lenses, and step-5 verdict table.

1. Step 1: write down the promised behavior and the motivation in one line each, instead of symptom and cause.
2. Step 3: expect the new behavior absent on base and working on the PR head; a PR with no test takes the same smallest-exercise rule as the skeleton's step 3.
3. Correctness: judge the delivered behavior against the description and the relevant spec or reference implementation, and flag promises the diff does not deliver and diff behavior the promise does not cover. Name the observable behavior at the public interface (API, wire, config), not an exception at a receiving call site.
4. Necessity: judge project fit — maintainer stance, prior discussion, roadmap, and whether it belongs in core — not bug impact. An existing mechanism that already delivers the promise (built-in feature, config, plugin) counts against it.
5. Best fix: is this the simplest implementation that delivers the promise? Name the rejected alternatives — including building on an existing mechanism — and why this one wins on maintenance cost, not just capability.
6. Existing behavior: run the module's existing tests on the PR head, and name what changes for current users — new defaults, new validation on previously-accepted input, changed semantics, cost added to paths that never use the feature. A default change ships with an escape hatch (config that restores the old behavior).
7. Side effects weigh heavier: new public API (an undocumented one is a gap, not a nit), new defaults, new dependencies.
8. Step 5 picks the verdict from this table:

   | Answers | Verdict |
   |---|---|
   | promised behavior works on the PR head, delivery matches the promise, no side effect | approve |
   | works and matches, but side effects present | judge each side effect: named and tolerable → approve, otherwise request changes |
   | works, but delivery is wrong, falls short of the promise, or a clearly simpler implementation exists | request changes, with the failing case and the proposed change |
   | works and correct, but redundant — an existing mechanism already delivers it | comment, citing the existing mechanism |
   | works and correct, but unwanted by the project | comment, citing maintainer stance and prior discussion |
   | not delivered, or the behavior is absent on the PR head | comment, with what you ran |
