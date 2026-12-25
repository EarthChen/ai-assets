# Coding Style

- **KISS / YAGNI:** implement the simplest design that meets today's requirement.
- **DRY:** keep each business rule in one authoritative place. Incidental similarity alone does not justify an abstraction.
- **SOLID:** keep responsibilities cohesive and dependencies explicit. Preserve the contracts callers rely on when substituting implementations.
- **Immutability:** in new code return updated copies instead of mutating caller inputs. Preserve established in-place conventions in existing code. Explain exceptions required by framework contracts or measured constraints.
- Keep logic with its owning feature. Review cohesion and complexity above ~800 lines per file, ~50 per function or four nesting levels. These are signals, not limits.
- Isolate volatile external dependencies from business logic. For module design use `codebase-design`. Validate external inputs at system boundaries with schemas where available.
- Handle failures where recovery is possible; otherwise propagate them. Never silently turn a failure into a successful result. Give users actionable messages and log diagnostic context without secrets.
- Explain non-obvious constraints in comments. For a deliberate scalability limit, document the ceiling and upgrade path with `ceiling:`.
- **Handoff:** document non-obvious decisions and verification steps so the next maintainer can work without this conversation. Update affected docs; record significant architecture decisions using `domain-modeling`.
