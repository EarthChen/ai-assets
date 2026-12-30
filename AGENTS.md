# AI Assets

## Project

Maintain self-owned instructions, rules, skills, agents and MCP here. This file (also linked as `CLAUDE.md`) governs this repository; `global-instructions.md` governs user sessions.

## Stack

Python 3.10+ with uv and pytest for the installer; pnpm and VitePress for the documentation site.

## Commands

```sh
uv run install.py --help  # inspect the CLI without deploying
uv run install.py build   # regenerate platform outputs
uv run pytest             # includes the golden build comparison
pnpm docs:build           # after installing site dependencies
```

## Architecture

`install.py` dispatches to `installer/cli.py`. Build transforms live in `installer/build.py`; platform installers live in `installer/deploy_*.py`. Tests live in `tests/`; `site/docs` links to `docs/`.

- For build transforms, deploy, vendor maintenance, platform refresh, instruction budgets, agent availability, MCP delivery or plugin-loading failures, read [CONTRIBUTING.md](CONTRIBUTING.md) first. For end-user setup see [README.md](README.md).

## Rules

- Edit sources, not `_dist/`. After changing `global-instructions.md`, `rules/` or `mcp.json`, rebuild, inspect generated changes and run pytest. The golden test compares a fresh build with the working tree. Include new source files alongside generated changes.
- **Before changing self-owned agent behavior** (including this file, global instructions, rules, skills, agents and references), follow [paired instruction checks](docs/instruction-checks.md). Use `uv run eval_instructions.py plan` to select the smallest set covering the target and affected safeguards. Group compatible answers; isolate routing, context and authorization checks. Expand only for wider impact or uncertain results. Freeze that selection with `snapshot <dir>` before editing; run `compare <dir>` afterwards. Require an observed target gain and no protected regression; a successful exit alone is not evidence of improvement.
- Skills and agents bypass build. Reload in the consuming platform and distinguish installed behavior from isolated source checks.
- Obtain approval before writing under `~`. Both `install` and running `install.py` without a subcommand deploy assets. Rebuilding alone does not refresh deployed copies.

## Conventions

- Put common rules in `rules/common/`, platform rules in `rules/<platform>/` and language conventions in `skills/<lang>-development/references/`. Directory names route rules; the retired `platforms` field fails the build.
- Keep shared skills and agents as real files in `skills/` and `agents/`. Use `pi/skills/` and `pi/agents/` for pi-only assets. Keep MCP definitions in `mcp.json`.
- Claude links sources directly; avoid a repo plugin or marketplace that would load them twice. Codex and pi consume generated AGENTS.md copies. Claude discovers self-owned skills in `~/.claude/skills/`; the others use `~/.agents/skills/`.
- Only Cursor uses a repo plugin. Its local copy must be a real directory without `skills/`. Keep recursive third-party config discovery off to prevent duplicate loading.
