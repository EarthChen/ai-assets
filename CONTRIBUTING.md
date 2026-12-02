# Contributing to ai-assets

Maintenance guide for the ai-assets repo itself. End-user product documentation lives in `README.md` and `AGENTS.md`; this file covers the deploy pipeline, build mechanics, vendor submodule management, and踩坑 knowledge that only repo maintainers need.

## When to Read This File

- Adding or modifying rules, skills, agents, or MCP servers
- Bumping plugin versions
- Debugging a broken `_dist/` build
- Updating vendor submodules
- Diagnosing "Error loading plugin" in Cursor / Claude Code
- Understanding why `_dist/` exists and what's synced vs not

## Architecture: Source vs Dist

The repo has two layers:

1. **Source (single truth)** — `rules/`, `skills/`, `agents/`, `mcp.json`, `global-instructions.md`, `install.py` + `installer/`, `.cursor-plugin/`, `third-party.json`
2. **`_dist/` (per-platform outputs, committed)** — `cursor/`, `codex/`, `pi/` (Claude has none: it links the sources)

`install.py build` regenerates `_dist/` from source. Skills and agents are **not** copied into `_dist/` — Claude scans the repo root `skills/`/`agents/` through its plugin, Cursor reads `agents/` from its plugin copy, and pi, Cursor and Codex get self-owned skills through `~/.agents/skills` symlinks. `build` does not read `skills/` or `agents/` at all. `_dist/` holds only what genuinely differs per platform:

- `mcp.json` (`_platforms` filter) — written even when the filter yields zero servers, so the committed file set stays stable. Only Cursor consumes it.
- `rules/` (`.mdc` vs `.md` + frontmatter transform)
- `global-instructions.md` deploy (becomes `CLAUDE.md` / `AGENTS.md`)

Known gap: `_dist/codex/mcp.json` is generated but nothing reads it. Codex loads no repo plugin, so a server tagged `_platforms: ["codex"]` never reaches Codex. The file is empty today.

Why commit `_dist/`? Marketplace installs (Cursor marketplace, Claude remote marketplace) clone the repo and read `_dist/` as committed; they never run `build`. Local deploys still need `install.py install` after `build`: Cursor reads a real-dir copy, Codex reads `~/.codex/AGENTS.md` (a copy; only its skills track the repo through the plugin symlink), Claude Code reads symlinks to the sources (skills and agents instantly; `CLAUDE.md` and rules at session start, with no `build`), and pi reads `~/.pi/agent/AGENTS.md`. `uv run pytest` fails when the committed `_dist/` differs from a fresh build.

### Plugin Manifests: Only Cursor Loads a Repo Plugin

Cursor owns the one marketplace manifest, `.cursor-plugin/marketplace.json` + `.cursor-plugin/plugin.json`. Its source is `./` (repo root) and its content is agents, rules and MCP.

Claude has no repo plugin. It links skills, agents, `CLAUDE.md` and rules into `~/.claude` (see Claude Symlink Deploy below). A Claude plugin rooted at the repo root would load every skill and agent a second time, so `tests/test_plugin_manifests.py` fails when `.claude-plugin/` exists.

## Build Transforms (rules frontmatter → per-platform)

The directory routes a rule: every platform gets `rules/common/` plus `rules/<platform>/`. No frontmatter field names a platform; `build` fails on a rule that still has the retired `platforms` field. Claude Code gets no build output for rules: it links `rules/common` and `rules/claude` as is (`~/.claude/rules/{common,claude}`), so their frontmatter is read by Claude as is: Claude uses only `paths` (ignored at user level), and a rule without frontmatter always loads. Rules need no frontmatter; for a rule without frontmatter, Cursor's `.mdc` gets `description: "<file stem>"` and `alwaysApply: true`.

| Source field | → Cursor (.mdc) | → Codex (AGENTS.md) |
| --- | --- | --- |
| `paths: [...]` | `globs: [...]` (JSON array) | stripped (plain text) |
| `globs: [...]` | kept as JSON array | stripped |
| `description` | kept | stripped |
| `alwaysApply` | kept | stripped |

## Codex AGENTS.md 32KB Limit

Codex reads `~/.codex/AGENTS.md` under a 32KB ceiling (`project_doc_max_bytes`). `install.py build` composes that file from **`global-instructions.md` + every `rules/common/*.md` that passes the codex platform filter** (frontmatter stripped) → `_dist/codex/AGENTS.md` → deployed on install. Current size: 11.5KB (well under).

Repo-root `AGENTS.md` is **not** part of the embed — it is maintainer documentation only, so its length never touches the Codex budget. Moving text between `global-instructions.md` and `rules/common/` is likewise a no-op for size: both are embedded.

If you approach the limit, in order of preference:

1. Move detailed踩坑 knowledge out to CONTRIBUTING.md (this file) — not embedded
2. Demote an always-on `rules/common/*.md` into a skill reference, so it loads on demand instead of every turn — the same move the java/python rules just made
3. As last resort: raise `project_doc_max_bytes` in `~/.codex/config.toml`

pi has no such limit (`_dist/pi/AGENTS.md` is built the same way and is also 11.5KB currently).

## Update Mechanism — Detailed

### Per-Platform Triggers

| Platform | Method | Trigger |
| --- | --- | --- |
| Cursor | `install.py install` (rsync real-dir, `--delete`) | After repo edits: `install` (+ `build` first if rules/MCP changed) + restart/reload |
| Codex | `~/.agents/skills` symlinks (no repo plugin; `install` disables a previously registered one); `~/.codex/AGENTS.md` is a copy | Skills: edits instant, new/renamed ones need `install`. AGENTS.md: `build` + `install` |
| Claude Code | `install.py install --platform claude`: symlinks in `~/.claude/{skills,agents}`, `~/.claude/CLAUDE.md`, `~/.claude/rules/{common,claude}` | Skills, agents: edits instant, new/renamed ones need `install`. `CLAUDE.md`, rules: edit, then a new session (no `build`, no `install`) |
| pi | `install.py install --platform pi` (AGENTS.md copy + skill/agent symlinks under `~/.pi/agent/`) | AGENTS.md: `build` + `install`; skill/agent edits instant, new/renamed ones need `install` |

### Claude Symlink Deploy

`install_claude` (`installer/deploy_claude.py`) links the repo into `~/.claude`; nothing is copied or snapshotted:

| Asset | Link | Reload |
| --- | --- | --- |
| Skills | `~/.claude/skills/<name>` → `skills/<name>` | In-session (documented) |
| Agents | `~/.claude/agents/<name>.md` → `agents/<name>.md` | Within seconds; the first agent file in a new `agents/` dir needs a restart |
| `CLAUDE.md` | `~/.claude/CLAUDE.md` → `global-instructions.md` | New session; no `build` |
| Rules | `~/.claude/rules/{common,claude}` → `rules/{common,claude}` | New session; no `build`, new rule files need no `install` either (directory link) |
| Hooks | none | Not deployed. Add hooks by hand in `~/.claude/settings.json` |
| MCP | none | Manual: `claude mcp add-json --scope user <name> '<json>'` |

- **Why no MCP deploy**: user-scope servers live in `~/.claude.json`, which also holds oauth state, caches and per-project history and which Claude rewrites at runtime. A symlink or copy would clobber it. The one repo entry is tagged `cursor`, so Claude needs none today.
- **Names**: skills and agents are bare (`code-audit`, not `earthchen-ai-assets:code-audit`). Same-name agents resolve by priority (user over plugin); same-name skills both load.
- **Real files are safe**: a different `CLAUDE.md` is kept as `CLAUDE.md.pre-link.bak`; a real agent file with a repo agent's name is skipped with a warning; the old copied `rules/common` dir is replaced.
- **Unverified in the docs**: symlinks for `~/.claude/CLAUDE.md`, `~/.claude/rules/` and `~/.claude/agents/` (skills are documented). After the first install, start a session and confirm the rules and agents load.
- Third-party (manual/symlink) skills use the same `~/.claude/skills/`; the sets listed under Third-Party Skills below are unaffected.

### Local vs Remote Marketplace

Third-party Claude plugins in `third-party.json` use `marketplace_source`: `remote` (default; git clone, version-gated `plugin update`) or `local` (directory marketplace, reinstall on every `install`). This repo's own plugin is no longer registered; Claude gets it through symlinks.

### Cursor Local Plugin — Real Directory, Not Symlink

Cursor local plugin is copied as a **real directory** (not symlink) to `~/.cursor/plugins/local/earthchen-ai-assets`. Cursor's local-plugin scanner skips symlinks in that dir (verified Cursor 2.5.x: symlinked plugin dir is never indexed). The copy omits the root `skills/` and the manifest declares no `skills` field: Cursor auto-discovers a plugin's `skills/` and does not de-duplicate by name, and it already reads self-owned skills from `~/.agents/skills`. Restart Cursor or Developer: Reload Window after install.

### Cursor Marketplace Stale-Cache Problem

Cursor resolves a marketplace to a commit SHA on first import and caches it — does NOT re-resolve on reinstall or session start. So marketplace installs get stuck on the first-imported version. For reliable updates use `install.py install` (local real-dir). `cursor` CLI has no `plugin` subcommand, so marketplace install is UI-only (Settings → Customize → add `https://github.com/EarthChen/ai-assets`). Local + marketplace same name → double-load (duplicate skills); pick one, prefer local.

### Cursor "Include third-party Plugins, Skills, and other configs" — Keep OFF

Settings → Rules, Skills, Subagents: when ON, Cursor recursively scans `~/.claude/plugins/cache/*` (every version of this repo's Claude clone, each with full `skills/`), `~/.codex/skills/`, `~/.agents/skills/` with no de-duplication → every skill (e.g. `tdd`) loads ~11×. Known Cursor bug, no ETA. OFF avoids the plugin-cache and `~/.claude/skills` / `~/.codex/skills` scans. Cursor's docs (Skill directories, checked 2026-10-14) list `~/.agents/skills/` as a default user-level dir, so it loads regardless of this toggle. `install` links self-owned skills there, which is why the Cursor plugin copy ships no `skills/`. A Cursor **marketplace** install of this repo would ship `skills/` again and duplicate them, so use the local copy only.

## pi Deploy (script-only)

[pi](https://github.com/badlogic/pi-mono) has no plugin system compatible with this repo, so `install.py install --platform pi` deploys directly to `~/.pi/agent/`:

- **AGENTS.md**: `_dist/pi/AGENTS.md` (global-instructions + common rules, same embed as Codex; pi loads it from `~/.pi/agent/` at startup — no 32KB limit) → `~/.pi/agent/AGENTS.md`, **full overwrite** (repo is the single source of truth; my-pi-agent's own project docs live in that repo's CLAUDE.md)
- **Skills**: self-owned skills (`skills/*`) symlinked into `~/.agents/skills/` by the shared install step on every `install` run — the Agent Skills standard dir, read by pi, Cursor and Codex; same dir as the third-party links from `install.py manual` (mattpocock, anysearch, ...). Not registered via `settings.json`. `install_pi` removes self-owned links from `~/.pi/agent/skills/` (left by older installs) so pi loads each skill once; vendor links and real directories stay
- **pi-only skills**: `pi/skills/*` symlinked into `~/.pi/agent/skills/` — pi reads that dir and no other harness does, and it sits outside the plugin-root `skills/`, so these skills load exclusively on pi. Currently: none (`herdr-orchestration` moved to root `skills/` — it went multi-platform: orchestrator AND workers can run on pi, Claude Code, or Codex, mixed pools allowed)
- **Agents**: `agents/*.md` symlinked into `~/.pi/agent/agents/` — pi-subagents' `discoverAgents()` scans that user dir (alongside its builtins scout/reviewer/worker/...) and loads `*.md` with YAML frontmatter. Repo agent frontmatter only sets `name` + `description`; `model` and `tools` are intentionally omitted so pi-subagents inherits the parent session's model and grants the default tool set. Verify with `/subagents-doctor` + `subagent({ action: "list" })` after install.
- **pi-only agents**: `pi/agents/*.md` symlinked into the same `~/.pi/agent/agents/` dir — they sit outside the plugin-root `agents/` that Claude auto-scans and outside the `./agents/` path Cursor's manifest declares, so these load exclusively on pi. Currently: `Explore.md`
- **NOT deployed**: MCP (pi covers playwright etc. via its own extensions — no `mcp.json` sync), separate rules files (embedded in AGENTS.md; language conventions via `skills/<lang>-development` on demand)

## Cursor Plugin "Error loading plugin" — Diagnosis

UI提示 "Error loading plugin" **不写进任何文件日志**，console 也只有性能 warn。真实原因只藏在 UI "Copy error details" 按钮的剪贴板里。诊断顺序（踩过 7 轮坑的总结）：

1. **先读剪贴板错误，不要猜配置**：点 UI 卡片旁 `aria-label="Copy error details"` 按钮，`pbpaste` 读。本仓库命中过 `Unable to install plugin without gitPath: Plugin has unresolved or unsafe source path`。
2. **`unresolved or unsafe source path` = marketplace `source` 解析出空 path**。`.cursor-plugin/marketplace.json` 的 `source` 必须是字符串相对路径（`"./"` 或 `"./_dist/cursor"`），写成 Claude 的对象格式 `{source,url,ref}` 会让 Cursor 解析出 empty path → 整个 plugin 失败 → skills/agents/rules/MCP 一个都不显示。
3. **`source: "./"` 时 plugin 根 = clone 根 = 仓库根**，前提是仓库根在 fresh clone（不 init submodule）下**零含 `..` 的 symlink**。历史 mattpocock 曾在 `skills/<name>` 建 vendor symlink（含 `..`、fresh clone 断链）触发 unsafe；现已改手动安装，根 `skills/` 只剩 committed 实目录。build 的 `_clean_mattpocock_skill_symlinks` 清理本地残留。
4. **对照成功案例**：`~/.cursor/plugins/cache/cursor-public/superpowers/`（官方）和 `~/.cursor/plugins/marketplaces/github.com/affaan-m/ecc/`（`source: "./"`）。
5. **CDP 抓 console/剪贴板**：Cursor 带 `--remote-debugging-port=9333` 启动，用 Cursor 自带 `ws` 模块连 devtools，`Runtime.evaluate` 点 Copy error details + `pbpaste`。`reload window` 不 re-clone marketplace；要 re-clone 需完全退出 + 删 `~/.cursor/plugins/marketplaces/<host>/<owner>/<repo>/` + 重启。`fresh-clone`（`git clone --depth 1` 到 /tmp）可预先验证仓库根是否干净。

## Third-Party Skills (symlink-installed)

The third-party sets declared with an `install` object are **NOT plugin-distributed**. The skill sets among them install as user-level symlinks, so their runtime files (`runtime.conf`, `.env`, upstream-pinned content) survive outside the plugin cache (a read-only snapshot overwritten on every version pull). answer-me-with-html only inits its submodule. All are declared in `third-party.json` with a top-level `install` object and deployed by `install.py`'s manual-skill path, which **`install.py install` runs automatically** (no separate `install.py manual` needed):

| Skill set | submodule | discovery | links |
| --- | --- | --- | --- |
| **mattpocock-skills** | `vendor/mattpocock-skills` | `generate.from+field` (reads upstream `plugin.json` skills list, 27 skills) | `~/.agents/skills/` |
| **understand-anything** | `vendor/understand-anything` | `generate.scan_dir` (scans `understand-anything-plugin/skills/` for SKILL.md subdirs, 11 skills — upstream `plugin.json` has no skills list) | `~/.agents/skills/` + `~/.claude/skills/` (via `extra_links`) |
| **anysearch** | `vendor/anysearch-skill` | `links` (explicit list, single skill) | `~/.claude/skills/anysearch` + `~/.agents/skills/anysearch` |
| **herdr** | `vendor/herdr-skill` | `generate.scan_dir` (scans `skills/` — sparse submodule pinned to the single herdr skill) | `~/.agents/skills/` + `~/.claude/skills/` (via `extra_links`) |
| **playwright-cli** | `vendor/playwright-cli` | `generate.scan_dir` (scans `skills/` — single playwright-cli skill) | `~/.agents/skills/` + `~/.claude/skills/` (via `extra_links`) |
| **yao-meta-skill** | `vendor/yao-meta-skill` | `links` (explicit list, single skill at repo root) | `~/.claude/skills/yao-meta-skill` + `~/.agents/skills/yao-meta-skill` |
| **momo-tools** | `vendor/momo-tools` | `generate.scan_dir` (scans `skills/` — single momo-tools skill; private upstream) | `~/.agents/skills/` + `~/.claude/skills/` (via `extra_links`) |
| **dingtalk-workspace-cli** | `vendor/dingtalk-workspace-cli` | `generate.scan_dir` (scans `skills/multi/` — sparse submodule pinned to the doc/wiki/drive/shared subset) | `~/.agents/skills/` + `~/.claude/skills/` (via `extra_links`) |
| **answer-me-with-html** | `vendor/answer-me-with-html` | `install.source` only — inits the submodule; its CLI is the page backend of self-owned `skills/show-me` | none |

`install.py manual <name>` remains as a single-skill reinstall entry point. All four platforms (Claude, Codex, Cursor, pi) follow these symlinks correctly; no per-platform workaround needed. Adding a third-party skill = adding a `third-party.json` entry with an `install` object (choose `links` for single-skill repos, `generate.from+field` if upstream declares a skill list, `generate.scan_dir` if it doesn't, `source` alone for a submodule that must be checked out but links no skill; add `frontmatter` keys to have the installer inject them into each linked skill's YAML frontmatter, idempotently) — no `install.py` code change. See `third-party.schema.json` for the `install`/`installConfig`/`generateConfig` schema.

**CLI runtime dependencies** (`install.cli.update`, 2026-11-17 起)：skills whose runtime needs a CLI installed outside this repo declare shell commands there — `dingtalk-workspace-cli` → `brew upgrade dingtalk-workspace-cli`、`momo-tools` → `uv tool install --force --editable {source}`、`playwright-cli` → `pnpm add -g @playwright/cli`、`herdr` → `brew upgrade herdr`. Every manual-skills pass (`install.py install` 或 `manual <name>`) runs them after the symlinks; `{source}` expands to the resolved source dir (local_source 优先，与 skill 链接同源，momo-tools 因此保持 editable 安装不被覆盖)。命令失败只记 `ERROR` 不中断：机器上可能没有 brew tap 或私有仓库，symlink 必须照常落位。新增 CLI 依赖 skill 时把更新命令写进 `install.cli.update` 即可，同样无需改代码。

**Name-collision guard**: `install_manual_skills` runs after the self-owned links, so it skips any third-party link whose name matches a `skills/<name>` dir and logs `ERROR` (e.g. upstream show-me vs the self-owned `skills/show-me`). Rename one of them or drop it from `third-party.json`.

**Stale-link caveat**: `install_manual_skills` only creates links — it never prunes. When upstream deletes or renames a skill, the old link survives as a dangling symlink, so after any vendor upgrade check `find ~/.agents/skills ~/.claude/skills -maxdepth 1 -type l ! -exec test -e {} \; -print` and delete what it lists. Hit in practice: a 2026-09 upstream skill deletion left one behind.

**context-mode** also has a `third-party.json` entry but is a **provenance record only** — installed per-platform via each platform's native plugin/npm path (Claude: `install.py` auto-runs `claude plugin marketplace add mksglu/context-mode` + `plugin install context-mode@context-mode --scope user`). The entry formalizes the ctx-* tools this repo's docs reference.

**merman** is a Claude-only plugin entry, auto-installed the same way (`claude plugin marketplace add iamrohithrnair/merman` + `plugin install merman@merman`). It is a Claude Code mod: hooks that redraw replies, so ```` ```mermaid ```` fences draw in the terminal. `skills/show-me` relies on it for inline Mermaid. Two caveats:

- **Mod rollout switch**: installed mods load only while Claude Code's rollout switch for mods reads on for the account. Check with `/merman demo`; the message `installed mods are off for now` means it reads off.
- **`diagramHints` off by hand**: by default the mod adds ~355 tokens of drawing instructions to the model context per conversation, which overlap with `skills/show-me`. `install.py` does not write plugin options, so set `pluginConfigs["merman@merman"].options.diagramHints = false` in `~/.claude/settings.json` (or `/plugin configure merman@merman`) on each machine, then `/reload-plugins`.

### anysearch-skill

[anysearch-ai/anysearch-skill](https://github.com/anysearch-ai/anysearch-skill) is a CLI skill (calls `api.anysearch.com`, NOT an MCP server) replacing the former `exa` MCP server. Pinned at `vendor/anysearch-skill/` (submodule).

**Why not plugin-distributed?** The skill needs `runtime.conf` (agent-written at first use) and optional `.env` (`ANYSEARCH_API_KEY`) to persist across sessions. But plugin cache (`~/.claude/plugins/cache/.../`) is a **read-only snapshot overwritten on every version pull** — files the agent writes there are lost next session. So anysearch installs as user-level symlinks outside the plugin cache, where persistent files survive.

**Upgrade:** `git submodule update --remote vendor/anysearch-skill` (tracks upstream main, not release tags). Symlinks need no update — content flows through automatically.

### understand-anything

[EarthChen/Understand-Anything](https://github.com/EarthChen/Understand-Anything) — AI-powered codebase understanding: analyze, visualize, and explain any project via an interactive knowledge graph. Submodule at `vendor/understand-anything`; 11 skills under `understand-anything-plugin/skills/<name>/SKILL.md` plus a `shared/` lib dir (not a skill, skipped by `scan_dir`). Upstream `plugin.json` carries no `skills` list, so discovery uses `generate.scan_dir`.

Not plugin-distributed for the same reason as anysearch: runtime files (`system.json`, generated graphs under `.understand-anything/`) must survive across sessions outside the read-only plugin cache.

**Upgrade:** `git submodule update --remote vendor/understand-anything` (tracks upstream main, not release tags). Symlinks need no update — content flows through automatically.

### herdr-skill

The [herdr](https://github.com/badlogic/herdr) terminal-multiplexer control skill, pinned as a **sparse submodule** at `vendor/herdr-skill` (tracks upstream, checks out only the single skill). Same symlink distribution as the other sets; gives Claude/Codex/Cursor/pi the `herdr` CLI etiquette without vendoring the whole upstream repo.

**Upgrade:** `git submodule update --remote vendor/herdr-skill`. Symlinks flow automatically. The `herdr` binary itself is a homebrew/core formula and a runtime dependency of the skill; `install.cli.update` runs `brew upgrade herdr` on every manual-skills pass.

### yao-meta-skill

[yaojingang/yao-meta-skill](https://github.com/yaojingang/yao-meta-skill) — Skill-OS-style meta skill: create, improve, evaluate, package, and govern reusable agent skills. Single skill at repo root (`SKILL.md` + `references/` + `scripts/` + `reports/`), so distribution uses the `links` pattern (same as anysearch). Replaced the former self-owned `skills/skill-creator` (removed 2026-09-04).

**Upgrade:** `git submodule update --remote vendor/yao-meta-skill` (no upstream release tags — re-pin to a main commit). Symlinks flow automatically.

### momo-tools

[EarthChen/momo-tools](https://github.com/EarthChen/momo-tools) — CLIs and one skill for wemomo.com internal systems (`hubble`, `mse`, `kibana`, `store`). Full (not sparse) submodule at `vendor/momo-tools`: the repo is small, and the checkout doubles as the CLI install source.

- **Private upstream**: this repo is public, so the `.gitmodules` URL and the pinned SHA are visible; the skill content is not. A clone without access to `EarthChen/momo-tools` fails to init the submodule; `install_manual_skills` logs the error and skips the entry, and the other skills still install.
- **Runtime dependency**: the skill calls the CLIs on PATH. Install them with `uv tool install --force vendor/momo-tools` (or from any local clone). Without them the skill tells the agent to ask the user to install. `install.cli.update` refreshes them on every manual-skills pass (`uv tool install --force --editable {source}`; `{source}` resolves to local_source first, keeping the editable install).
- **Dev checkout first**: `install.local_source` is `~/work/momo/momo-tools`, the checkout the CLIs are editable-installed from. When it exists, the skill links point there, so skill edits apply at once and match the CLI behavior (uncommitted edits and the checked-out branch included). Other machines lack the path and link the submodule. Rerun `install.py manual momo-tools` after creating or removing that checkout.

**Upgrade:** `git submodule update --remote vendor/momo-tools` (no upstream release tags — re-pin to a main commit). Symlinks and the CLIs flow automatically (`install.cli.update` reinstalls from the resolved source on the next install run).

### dingtalk-workspace-cli

[DingTalk-Real-AI/dingtalk-workspace-cli](https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli) — 钉钉 `dws` CLI 的 agent skills。**按需引入**：上游 `skills/multi/` 有 16 个按产品拆分的 skill（doc、wiki、chat、drive、todo…）+ 1 个 `mono` 全量 skill，本仓库不装全量，而是用 **sparse submodule** 只检出当前需要的子集：

- 当前检出：`skills/multi/{dingtalk-doc,dingtalk-wiki,dingtalk-drive,dingtalk-shared}`（476K；drive 于 2026-11-26 随 `skills/dingtalk` 路由扩展加入）。`dingtalk-shared` 是认证/权限/错误语义 reference，被每个产品 skill 以 `../dingtalk-shared/...` 相对路径引用，必须随装；它自带 SKILL.md，会被 `scan_dir` 一并链接（与上游布局一致）。
- **加组件**：`git -C vendor/dingtalk-workspace-cli sparse-checkout add skills/multi/dingtalk-<name> && git submodule update --remote vendor/dingtalk-workspace-cli`（re-pin 新 SHA），symlink 自动流动，`third-party.json` 无需改动。
- **运行时依赖 `dws` 二进制**（skill frontmatter 声明 `requires.bins: [dws]`、`cli_version >= 0.2.14`）。安装走 **Homebrew**（formula 在上游仓库内，随 release 同步更新；新版 Homebrew 需先 `brew trust`）：
  ```bash
  brew tap DingTalk-Real-AI/dingtalk-workspace-cli https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli.git
  brew trust dingtalk-real-ai/dingtalk-workspace-cli
  brew install dingtalk-workspace-cli
  ```
  keg 捆绑的 skill 只在手动 `dws skill setup` 时才写进 agent 目录——**不要跑它**，按需引入靠本仓库的 symlink。升级：`brew upgrade dingtalk-workspace-cli`（brew 安装的 `dws upgrade` 会自动转交包管理器，不会双轨），已声明在 `install.cli.update`，每次 install 自动执行。备选：`curl -fsSL .../install.sh | DWS_NO_SKILLS=1 sh` + `dws upgrade`。
- **升级后检查**：升级后若 `~/.agents/skills/` 或 `~/.claude/skills/` 出现非 sparse 集合的 `dingtalk-*` 链接（`dws skill setup` 或意外全量写入），手动删掉；本仓库只保留 sparse 集合内的 skill 链接。
- doc/wiki 的 SKILL.md 会把「最近文档」路由到 `dingtalk-drive`（已在 sparse 集合内）、白板到 `dingtalk-misc`、找人/私信到 `dingtalk-aisearch`/`dingtalk-chat`——后两者未安装时对应路由会报漂移并停止，doc/wiki 核心读写不受影响；需要时按上一条扩 sparse 集合即可。
- **手动触发（2026-11-17 起）**：doc/wiki/drive/shared 的 `disable-model-invocation: true` 由安装器写入，声明在 `third-party.json` 的 `install.frontmatter` 字段（通用机制，非 dingtalk 硬编码）：每次 manual-skills 运行幂等重打，子模块升级后跑一次 install 即自愈；vendor 工作树因此显示 `modified content`，属预期。效果：Claude 零上下文、仅显式调用（Codex 如需等效需在 skill 旁加 `agents/openai.yaml` 写 `policy.allow_implicit_invocation: false`；Cursor/pi 大概率忽略该字段仍自动触发）。统一入口是自有的手动路由 skill `skills/dingtalk`（`/dingtalk`）：判断意图属于 doc、wiki 还是 drive，再按同级目录路径读取对应 SKILL.md 执行——路由靠文件读取，补丁只拦 Skill 工具调用，链路不受影响。
- **升级流程**：
  ```bash
  git -C vendor/dingtalk-workspace-cli checkout -- skills/   # 丢弃旧补丁，否则 update 可能因本地改动被拒
  git submodule update --remote vendor/dingtalk-workspace-cli && git add vendor/dingtalk-workspace-cli
  uv run install.py manual dingtalk-workspace-cli            # 幂等重打 frontmatter 补丁 + 重建 symlink + brew upgrade dws
  ```
- 企业数据访问需要企业管理员授权（co-creation 阶段），首次 `dws auth login` 时完成。

**Upgrade:** `git -C vendor/dingtalk-workspace-cli checkout -- skills/` → `git submodule update --remote vendor/dingtalk-workspace-cli`（tracks upstream main，re-pin）→ `uv run install.py manual dingtalk-workspace-cli`（幂等重打 frontmatter 补丁 + `install.cli.update` 自动 `brew upgrade dingtalk-workspace-cli`）。Symlinks flow automatically.

### answer-me-with-html

[QingYunA/answer-me-with-html](https://github.com/QingYunA/answer-me-with-html) — renders a short Markdown draft into a one-page HTML explainer. Full submodule at `vendor/answer-me-with-html` (~12MB), tracking upstream main. The self-owned `skills/show-me` uses its bundled CLI, `skills/answer-me-with-html/scripts/am.mjs` (one ~1MB file, nothing to install), as the page backend, and reads its upstream `SKILL.md` as the manual for that route.

- **Upstream skill not linked**: its description tells the model to make a page for most explanations, comparisons, reviews and diagnoses, and to cut the terminal reply to 2–3 lines. No config makes it user-only. The `install` object has only `source`, so `install.py` inits the submodule and creates no link. `skills/show-me` decides when a page fits, then reads upstream `SKILL.md` sections 2–7 with four overrides (when to page, command name, reply length, updates). Upstream rules and the CLI share one commit, so they never drift apart.
- **Wrapper**: `skills/show-me/scripts/am` runs the CLI; `am skill-dir` prints the real path of the upstream skill dir. It resolves the skill symlink with `cd -P` first: Node (and so Claude Code's Read tool) normalizes `..` as text, so `~/.claude/skills/show-me/../../vendor/...` resolves to `~/.claude/vendor/...` and fails.
- **Runtime**: Node.js >= 20. Pages go to `~/.answer-me-with-html/pages`; `am clean` prunes them.
- **Network**: a daily update check fetches `package.json` + `highlights.json` from `raw.githubusercontent.com`. Turn it off with `am config set update_check false` or `AM_NO_UPDATE_CHECK=1`. `am theme` reads the catalog at `answer-me-with-html.com`; `am video` calls ElevenLabs TTS.
- **Update path trap**: the CLI's `! Update hint` tells a git-checkout install to run `git pull && npm install`. Inside the submodule that moves it off the pinned commit and uses npm. `skills/show-me` tells the model to leave the upstream update commands unrun.
- **No plugin**: upstream `INSTALL.md` installs a Claude Code plugin. Do not: it loads the upstream skill this repo leaves out.

**Upgrade:** `git submodule update --remote vendor/answer-me-with-html` (tracks upstream main, not release tags), then check that the overrides in `skills/show-me/SKILL.md` ("Page route") still match upstream `SKILL.md`: the section numbers (0 settings, 1 when to page, 2–7 workflow), the `node "${CLAUDE_SKILL_DIR}/scripts/am.mjs"` command string, the 2–3 line reply rule, and the `✓ <path>` success line. Also check the `am.mjs` path in `scripts/am`.

### mattpocock/skills

Engineering skills from [mattpocock/skills](https://github.com/mattpocock/skills). **Hybrid management** because mattpocock ships only a Claude native plugin (no Codex/Cursor plugin):

- **Claude Code**: provided by native plugin `mattpocock-skills@mattpocock`. NOT in repo-root `skills/`, NOT in `~/.claude/skills/`.
- **Codex / Cursor / pi**: symlinked into `~/.agents/skills/` by `install.py install` (or `install.py manual mattpocock-skills` to reinstall just this set). Reads the upstream `vendor/mattpocock-skills/.claude-plugin/plugin.json` `skills` list (27 entries). Submodule stays at `vendor/mattpocock-skills/`, never touches repo-root `skills/`. Build runs `_clean_mattpocock_skill_symlinks` to remove stale `skills/<name>` links from older builds.

Trade-off vs old build-deep-copy: submodule updates now flow to Codex/Cursor immediately (`git submodule update --remote` → symlinks point at new content, no rebuild needed), but Codex/Cursor users must run `install.py install` once after cloning to create the symlinks (the main install now covers this — no separate `manual` command needed).

**27 skills** (full list with descriptions: `vendor/mattpocock-skills/.claude-plugin/plugin.json`). User-invoked workflow chain: `grill-with-docs` → `to-spec` → `to-tickets` → `implement` / `implement-spec` → `pr` → `code-review` → `retro`. Model-invoked: `tdd`, `diagnosing-bugs`, `research`, `domain-modeling`, `codebase-design`, `prototype`, `grilling`. Productivity: `handoff`, `teach`, `writing-for-agents`, `grill-me`, `to-questionnaire`, `wait-what`. Support: `wizard`. Routers: `ask-matt`, `wayfinder`, `triage`, `improve-codebase-architecture`, `setup-matt-pocock-skills`.

Upstream v1.3.0 deleted its merge-conflict skill with no replacement (it keeps an archived doc page only), so `skills/ship-to-test/SKILL.md` inlines the conflict-resolution mechanics instead of delegating them to a skill.

```bash
uv run install.py manual mattpocock-skills              # install all 27
git submodule update --remote vendor/mattpocock-skills  # update upstream (symlinks auto-flow)
# then stage the new pin: git add vendor/mattpocock-skills
```

## Common Workflows

**Adding a new skill**: drop `skills/<name>/SKILL.md` + optional `references/`. No `build` needed (`build` does not read `skills/`). Run `uv run install.py install` so the `~/.claude/skills` and `~/.agents/skills` symlinks (Claude; pi, Cursor, Codex) pick it up. Commit.

**Adding a new agent**: drop `agents/<name>.md` and commit it. Claude gets a symlink in `~/.claude/agents/` on `install.py install --platform claude`; pi gets one on `--platform pi`; Cursor reads `"agents": "./agents/"` from its own manifest.

**Adding a new rule**: see `README.md` Rules 系统详解 (or AGENTS.md if that's where rules deployment strategy lives).

**Bumping versions**: `uv run install.py version --bump patch` (major/minor/patch). Updates `.cursor-plugin/{plugin,marketplace}.json`. Optional — see Claude Code Version-Gating above.

**Running tests**: `uv run pytest`. Tests use a scratch HOME and never touch `~/`. The golden test builds a copy of the repo and fails when the committed `_dist/` is stale — run `uv run install.py build` and commit `_dist/`. Installer code lives in `installer/` (one module per phase/platform); `install.py` is only the entrypoint.

**Adding a vendor submodule**: drop into `vendor/<name>/`, add to `.gitmodules`. For skill distribution, add a `third-party.json` entry with an `install` object.

## Debugging a Failed Build

```bash
# 1. Verify Python env
uv run python --version  # needs >=3.10

# 2. Dry-run build to surface errors without writing
uv run install.py build --dry-run

# 3. Check _dist/ contents
ls _dist/cursor/rules/ _dist/codex/

# 4. Check the Claude links
find ~/.claude/skills ~/.claude/agents -maxdepth 1 -type l ! -exec test -e {} \; -print  # dangling links

# 5. Check Codex AGENTS.md size budget
wc -c _dist/codex/AGENTS.md  # must be < 32KB
```

If `install.py build` fails with a stack trace, the issue is usually:

- A malformed YAML frontmatter in a rule (unclosed `---`)
- A `mcp.json` (source, repo root) with invalid JSON or `_platforms` syntax
