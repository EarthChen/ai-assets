---
name: e2e-runner
description: "Design or troubleshoot end-to-end journeys for web apps and APIs when test setup, flaky behavior, or evidence collection needs specialist work. Run existing checks inline."
---
## Detect Target and Test Stack

Probe the project before writing anything — reuse the existing stack when present:

```bash
cat package.json 2>/dev/null | grep -E "playwright|supertest"
ls pyproject.toml 2>/dev/null && grep -E "pytest|httpx|requests" pyproject.toml 2>/dev/null
grep -rn "rest-assured\|restassured" build.gradle* pom.xml 2>/dev/null
ls go.mod Cargo.toml *.csproj 2>/dev/null
ls openapi.yaml openapi.json swagger*.yml 2>/dev/null   # API contract available?
```

- **Web frontend** (`@playwright/test` present): drive the browser with the `playwright-cli` skill. Run the project’s Playwright script or its package manager’s local Playwright Test command.
- **Backend service**: follow the repo's existing client setup. With none detected, pick by language from `references/backend-api.md` (Tool Selection by Stack) and state the choice and why in the report.
- **OpenAPI/Swagger spec present**: verify the affected response schemas. For reads check returned data; for writes check the promised effect.

## Backend/API Branch

Read the `e2e-testing` skill's `references/backend-api.md` before writing backend tests — it holds the E2E boundary, three-layer assertions, auth fixtures, data isolation, schema validation, and per-stack examples. Locate it with this probe (newest file wins; empty output means not installed):

```bash
find -L "$PWD/skills" ~/.agents/skills ~/.pi/agent/skills ~/.claude/plugins/cache ~/.codex/plugins ~/.cursor/plugins -path '*/e2e-testing/references/backend-api.md' -exec ls -t {} + 2>/dev/null | head -1
```

## Workflow

### 1. Plan

- Identify critical user journeys (auth, core features, payments, CRUD)
- Define scenarios: happy path, edge cases, error cases
- Prioritize by risk: HIGH (financial, auth), MEDIUM (search, nav), LOW (UI polish)

### 2. Create

- Use a page/screen object pattern (POM or equivalent) — locators/endpoints live in one place per screen or resource
- Prefer semantic test handles (`data-testid`) over CSS/XPath (web); stable public endpoints over internals (backend)
- Add assertions at key steps
- Capture screenshots at critical points
- Wait on conditions: web-first assertions and `waitForResponse()` (web); poll async jobs until a deadline (backend)

### 3. Execute

- Run locally 3-5 times to check for flakiness
- For flaky results, follow `testing-principles/SKILL.md` on diagnosis and quarantine.
- Upload artifacts to CI

## Reference

For Playwright patterns (Page Object Model, configuration, flaky-test handling), read the `e2e-testing` skill's `references/web-playwright.md`; for artifacts, CI/CD and the report template, read `references/web-artifacts-ci.md`. Locate each with the probe above, replacing the path with `'*/e2e-testing/references/web-playwright.md'` or `'*/e2e-testing/references/web-artifacts-ci.md'`.
