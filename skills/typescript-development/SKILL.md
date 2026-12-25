---
name: typescript-development
description: "Use when writing or reviewing TypeScript/Node backend code or its tests (vitest/jest, supertest, testcontainers-node)."
---

# TypeScript Backend

For integration tests read [integration-testing.md](references/integration-testing.md) for vitest/jest, supertest and testcontainers-node.

Done when tests verify each changed API contract: returned data for reads, the promised effect for writes, and the error contract for rejected requests. Where persistence matters, verify stored state independently of the response.
