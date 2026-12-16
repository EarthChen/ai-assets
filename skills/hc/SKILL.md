---
name: hc
description: "Use when running inside an hc terminal (`$HC_TERMINAL_ID` is set, e.g. under hc-tui), or when the user asks to run, delegate to, watch, steer, or wait on programs and coding agents in persistent terminals with the `hc` CLI (herdr-core)."
---

`hc` (herdr-core) runs programs and agents in terminals that stay alive. It is not `herdr`: the `herdr` CLI cannot reach an hc terminal.

Before any `hc` command, run `hc --skill` and read the whole manual. The installed binary is the authority for commands and flags; this file holds no copy.

Gate: `test -n "${HC_TERMINAL_ID:-}"`. When it fails, you are not in an hc terminal: say so and stop, unless the user asked you to drive `hc` from outside.

Window layout (workspaces, tabs, splits) is outside `hc`: get that manual with `herdr-app --skill`.
