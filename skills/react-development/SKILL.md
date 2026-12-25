---
name: react-development
description: "Use when writing or reviewing React/TSX components or hooks."
---

# React

React/TSX conventions. Load only the reference matching the current task branch.

## Routing

| Task branch | Reference to read |
| --- | --- |
| Naming, file extensions/layout, component shape, JSX, imports | `references/coding-style.md` |
| Component architecture: container/presentational, state location, RSC boundary, Suspense, forms, data fetching, composition, hooks | `references/patterns.md` |
| User input, `dangerouslySetInnerHTML`, links and `target=_blank`, Server Actions, secrets, CSP | `references/security.md` |
| Writing or reviewing tests: RTL queries, userEvent, async assertions, MSW, accessibility | `references/testing.md` |

## Always

- In projects using Server Components, keep client boundaries around interactive code.
- With React Testing Library, prefer `getByRole` queries.
- Validate all Server Action input; sanitize everything reaching `dangerouslySetInnerHTML`.
- Function components and hooks; leave legacy class components unless the change is non-trivial.

## Completion criterion

Every file touched by the task was checked against the matching branch reference, and all "Always" rules hold.
