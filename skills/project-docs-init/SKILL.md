---
name: project-docs-init
description: Initialize and maintain a project's AGENTS.md and README.md from verified project facts.
disable-model-invocation: true
---

Initialize and maintain a project's AGENTS.md (≤190 lines) and README.md so they faithfully express the **current state** of the codebase. Two situations, one process picked by file existence: files missing → **init**; files present → **maintain** against **drift** (what the docs claim vs what the code now is).

The root discipline: read facts from code, never invent them; ask the user only for intent the code cannot yield; surface every contradiction.

Report tags (used in the final report to the user): `[推论]` inferred, `[缺]` missing, `[待填]` README gap. `[推论]` and `[缺]` never appear in a file body; `[待填]` appears only in README.md.

## Probe

Before writing anything, read the codebase for the structural facts the docs stand on. Look each up in code. Fixed checklist, every run:

- Top-level tree (monorepo, single app, or library; which packages), package manager + lockfile, build / test / lint commands, language + runtime, git remote / default branch / submodules, CI, framework tells (config files, `Dockerfile`, `compose.yml`)
- **Dominant language** — read existing docs, code comments, recent commit messages; the generated AGENTS.md/README.md body follows this language (English-only project → English; Chinese → Chinese), not a fixed tongue
- Existing README/AGENTS content — intent reference, not a fact source
- Any project-specific manifest the tree reveals (e.g. `marketplace.json`, `third-party.json`) — read it; a missing manifest is how **drift** starts

**Completion criterion:** each probe has evidence, a reported gap or a material intent question for Grill.

## Cross-check

Compare documented claims with the working tree. Correct verifiably stale commands and paths directly. Where a contradiction may reflect an intended policy rather than an obsolete fact, surface both sources and resolve it through Grill before replacing policy.

Preserve existing team policy, gotchas and rationale that code cannot reconstruct. If an edit would remove or change them, include them in the destructive-change approval below.

**Completion criterion:** each material contradiction has a resolution or is reported as unresolved. Existing undocumented intent remains intact unless a change is approved.

## Destructive-change gate

Show a diff and wait for confirmation **only** when a change deletes or heavily rewrites existing content. Pure additions, dedup, and correcting obviously stale facts execute directly — the gate protects content the code can't rebuild. Treat a doubtful change as destructive and show the diff. In maintain mode, regenerating a file whole is destructive whenever the new body drops or rewrites existing statements: show the diff first.

## Generate

Match the dominant language from the probe. For existing files, edit only affected sections. Before generating AGENTS.md, load the `writing-for-agents` skill. README.md is human-facing.

### AGENTS.md — six sections, ≤190 lines hard

Aim well under 190.

| Section | Source |
| --- | --- |
| `## Project` — one-line description | verified purpose or observable project structure |
| `## Stack` — language, framework, DB, test runner | factual (manifests) |
| `## Commands` — build/test/lint, in code blocks | factual (scripts/Makefile/justfile) |
| `## Architecture` — what each key dir is for, no full tree | factual (tree) |
| `## Conventions` — observable practice | cite representative examples; distinguish practice from required policy |
| `## Rules` — don'ts / boundaries / security gotchas / PR & commit conventions | ask intent (team "never do X" is not in the code) |

Write only verified facts and confirmed intent into AGENTS.md. Keep unconfirmed preferences in the report as `[推论]`; ask only about decisions that affect the requested result.

After generating, run `wc -l AGENTS.md`. Over 190: tighten with no semantic loss, using the pruning levers from `writing-for-agents`. Still over: leave a `<!-- TODO: over 190 lines, trim X -->` marker and tell the user which section resists compression and what you'd cut, keeping every statement the code can't rebuild.

### README.md — six sections, no line cap, human-facing

| Section | Source |
| --- | --- |
| `# Title` + one-line summary | factual + `[待填]` (summary phrase if you can't pin it) |
| `## Features` / `## Purpose` | ask intent (selling points / philosophy aren't in code) |
| `## Installation` | factual (package manager + install command) |
| `## Quick Start` — minimal runnable example | factual + `[待填]` (the "smallest runnable scenario" may need confirming) |
| `## Usage` / API overview | factual (entry points, exports) |
| `## Documentation` / `## License` | `[待填]` for external doc links; license from `LICENSE` file |

`[待填]` placeholders are allowed here — gaps are visible and the reader expects to fill them. Collect all `[待填]` items in the final report for one-pass filling. Add `## Contributing` only when the user asks.

**Completion criterion (Generate):** `wc -l AGENTS.md` ≤ 190; README contains only `[待填]` gaps the code can't fill; both bodies match the dominant language; every `[推论]` / `[缺]` / `[待填]` item is listed in the report.

## Grill

Use `grilling` for material unresolved intent only. Group related questions. For destructive edits, use the diff approval gate above; do not infer approval from an intent answer.

**Completion criterion:** every grill point either resolved by the user's answer, or left as a README `[待填]` or a `[推论]` report item, with the unresolved point named in the report.

## Verify

Re-run every Completion criterion above against the files as written, and confirm each destructive change was a diff the user confirmed. Report done only when all pass; name each failure in the report. "Done" means verified, not merely written.
