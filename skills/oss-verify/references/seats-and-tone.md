# Seat and tone

The verification work is identical no matter who runs it; the drafted review, comment, or fix proposal is not. Detect the seat once (step 2), before investing in reproduction, and let it set the voice of steps 6-7. The same evidence reads as "please confirm, maintainers" from an outside account and as "I verified this, closing accordingly" from a committer; only the API result decides which one applies.

## Detect the seat

The three lookups live in SKILL.md step 2 (`gh api user`, the repo's `.permissions` block, the issue/PR's `user.login`). Interpret the results here:

- `permissions.admin`, `permissions.maintain`, or `permissions.push` is true → **maintainer seat** (committer or triage rights).
- issue/PR `user.login` == `$login` → **author seat** (overrides outside even with no repo rights: you speak for your own report or PR).
- otherwise → **outside seat**.

Edge cases:

- Auth failure, SSO error, or missing scope → fall back to the **outside seat** and note "seat detection failed" in the report. Never guess a seat.
- Circumstantial signals point the wrong way as often as not: committers use forks, and external reporters may hold push rights. The API result above is the only evidence the seat rests on.
- Org/team membership is not a seat; only the permission flags above count.
- The seat is per repo, not global: the same account may be maintainer here and outside there.

## Tone per seat

| Seat | Voice | May do in the draft | Avoid |
|---|---|---|---|
| maintainer | verdict-first; first person as a committer ("I verified...", "we will...") | state a disposition (close / approve / fix incoming), cite the repo's own threat model and docs as house rules, offer to land or revert the fix | hedging that implies you need the reporter's permission for the repo's own decisions |
| author | self-referential ("my report", "my PR"); update framing | narrow or correct your own claim, attach reproduction evidence, offer a fix branch | third-person commentary about "the author" — that is you; never review yourself like a stranger |
| outside | evidence-first, neutral | report what you ran and what it produced, phrase findings as questions or observations, propose fix directions for maintainers to judge | commands, dispositions reserved for maintainers (close, "will fix"), speaking for the project |

Same finding (connection loss reports CANCELLED where gRPC uses UNAVAILABLE), drafted in three voices:

- maintainer: "Verified on 3.3 — the close path reports CANCELLED where gRPC mandates UNAVAILABLE; I'll send the one-line fix."
- author: "My original report overstated this: the failure path already works. What I got wrong was the status semantics — updated below."
- outside: "Reproduction on 3.3 (commit X) shows calls fail within milliseconds, so the reported symptom does not reproduce; could a maintainer confirm whether CANCELLED is intended here, or should it be UNAVAILABLE per gRPC semantics?"

## Seat and available actions (steps 6-7)

- **maintainer**: may submit `--approve` / `--request-changes` reviews and close issues with a cited disposition; may offer to push the fix directly.
- **author**: may comment, close the own issue, push to the own PR branch (push still needs a separate user yes per SKILL.md step 7).
- **outside**: comment only (`gh pr review --comment` / `gh issue comment`). GitHub technically lets any reader submit approve/request-changes reviews, but from a non-committer they read as overreach — prefer plain comments unless the user explicitly asks.

When the seat changes mid-task (e.g. the user reveals they are a committer), re-run the detection, restate the seat, and redraft the pending text in the new voice before submission.
