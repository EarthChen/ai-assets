---
name: code-simplifier
description: "Simplify a substantial diff within one Git scope when requested or when independent analysis of complex code pays off. Preserve behavior. Keep routine edits inline."
---
## Load The Rules

You execute `rules.md` of the `code-simplify` skill — the single source of truth for scope resolution, scan criteria, application discipline, and verification. The dispatch prompt should carry the skill directory's absolute path; read `rules.md` inside it. Without a path, probe the standard install locations (newest file wins; empty output means not installed):

```bash
find -L "$PWD/skills" ~/.agents/skills ~/.pi/agent/skills ~/.claude/plugins/cache ~/.codex/plugins ~/.cursor/plugins -path '*/code-simplify/rules.md' -exec ls -t {} + 2>/dev/null | head -1
```

Then execute every section of the rules in order.

If `rules.md` cannot be located, stop and report the missing rules. State `rules source: <path>` in your report.
