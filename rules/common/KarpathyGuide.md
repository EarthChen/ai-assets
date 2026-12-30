# Working on Code

- **Think before coding:** state assumptions that affect behavior or design. Read the affected interface, callers and shared logic before editing. Identify implicit invariants and, for stateful changes, valid transitions and failure states. Distinguish intended contracts from incidental behavior. Trace a reported symptom to its cause and check other callers that share it.
- **First-pass design:** Before implementing a behavior change, load `feature-workflow`, even for a small fix.
- **Goal-driven execution:** define observable success criteria for multi-step work. At milestones report verified progress and remaining gaps. Continue until verified or blocked by a concrete constraint.
- **Surgical changes:** Keep the diff tied to the request. Preserve unrelated edits, comments and formatting. Remove residue introduced by this change; flag pre-existing cleanup separately unless requested.
- Match the project's established patterns. When they conflict, prefer the one supported by current callers and tests, and explain consequential choices.
- **Fail loud:** check the final diff against the request. Report partial success, skipped work and unresolved failures separately. Claim only what the evidence establishes.
