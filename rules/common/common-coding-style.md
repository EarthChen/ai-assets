# Coding Style

## Design Principles

- Follow DRY, KISS, SOLID, and YAGNI when coding
- One business rule has one authoritative definition. DRY binds business knowledge: accidental similarity serving different business meanings may stay duplicated
- A bug report names one symptom; trace every caller of the code you touch, find the shared cause, fix it once
- Mark deliberate simplifications with a known ceiling (global lock, O(n²) scan, naive heuristic) using a `ceiling:` comment naming the ceiling and the upgrade path

## Immutability (CRITICAL)

In NEW code, create new objects instead of mutating existing ones. In existing codebases that mutate in place, follow the codebase's convention:

```
// Pseudocode
WRONG:  modify(original, field, value) → changes original in-place
CORRECT: update(original, field, value) → returns new copy with change
```

## File Organization

- High cohesion, low coupling; organize by feature/domain, not by type
- Place new code where the existing organization predicts it; keep related logic close together
- Code with no clear owner stays out of utils/common/shared — place it in the feature it serves
- Extract utilities from large modules
- Size is a smell signal, not a quality target: a file past ~800 lines or a function past ~50 lines triggers a cohesion/responsibility check, not an automatic violation

## Boundaries

- Isolate volatile external dependencies and vendor-specific logic behind a seam; keep them out of unrelated business modules (module/interface design vocabulary: `codebase-design` skill)
- A new abstraction names the concrete problem it solves

## Error Handling

ALWAYS handle every error that can actually occur:

- Handle each error explicitly at the level that can act on it; add no handlers for impossible states
- Provide user-friendly error messages in UI-facing code
- Log detailed error context on the server side
- Never silently swallow errors

## Input Validation

ALWAYS validate at system boundaries:

- Use schema-based validation where available
- Fail fast with clear error messages
- Never trust external data (API responses, user input, file content)

## Handoff

Assume the next maintainer has none of this conversation's context:

- Comments explain why and special constraints, not what the code plainly does
- Record significant architecture decisions in the repo (ADR workflow: `domain-modeling` skill)
- Keep docs affected by the change in sync
- The next developer or agent can locate, understand, modify, and verify the feature alone
