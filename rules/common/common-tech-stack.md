# 工具链

- 已有项目按项目声明、lockfile、README、Makefile 或 CI 确认命令。未经授权不迁移包管理器、不增删 lockfile；正常依赖变更按项目约定更新现有锁文件。
- 新项目、一次性脚本和临时环境：Python 仅用 uv，Node.js 仅用 pnpm。只在这些场景将 npm 命令转为 pnpm 等价命令。自动化脚本首选 Python。
- 使用 uv 的 Python 项目依赖用 `uv add` 写入 pyproject.toml，运行用 `uv run`。一次性依赖用 `uv run --with`，`uv pip install` 仅用于临时环境。
