# 这套 AI Agent 资产体系：能力、设计依据与工作流

> 受众：团队成员与开源读者。仓库源码完全公开，故本文不复述源码内容，仅阐述源码无法直接读出的层面——各类资源所解决的问题、分层设计的依据、以及它们在工作流中的协作方式。涉及具体配置处，文中标注路径，供读者自行查阅。

## 总述

该仓库（`ai-assets`）并非 AI 工具箱合集，而是一套**跨平台、单一真相源**的 Agent 资产治理中枢——一处维护 `rules + skills + agents + mcp`，通过 `install.py` 一键分发至 Claude Code / Cursor / Codex / pi 四个平台。

所有资源按**职责**分为三层（mcp 内容较少，本篇不展开）：

| 层 | 定位 | 解决的问题 |
| ---- | ------ | ----------- |
| **rules** | 规范与约束 | 在 agent 动手之前，确立"该怎么做"与"不能怎么做" |
| **skills** | 工作流与领域知识 | 在特定场景下，提供"正确的做事步骤"与"应遵循的模式" |
| **agents** | 专家角色 | 将需要判断力的子任务，委派给职责边界明确的子 agent |

三层并非平行：rules 为底座（永远生效），skills 为场景脚本（按需触发），agents 为委派目标（按需调用）。下文逐层阐述。

---

## 一、Rules：在动手之前确立规范

全局指令统一沟通和授权边界，通用规则按工程职责拆分，平台规则只处理平台差异。

### 1.1 `global-instructions.md`：agent 的角色与认知底座

该文件部署为各平台的 `CLAUDE.md` / `AGENTS.md`，定义 agent 的身份与思考方式。它解决的核心问题是：**LLM 默认的讨好型人格与模糊表达，在工程场景中会放大风险**。一个不敢说"我不确定"、只会顺着用户说话的 agent，在架构决策或排障时会把模糊假设伪装成确定性结论，导致错误被层层传递才暴露。该文件的四个小节即针对这一失败模式逐项设防。

**通用认知原则**——为什么需要单独规定"诚实"与"表达"：

- 绝对诚实与主动暴露，针对的是 LLM 的幻觉倾向——不确定时若不强制声明，模型会用流畅的编造填补空白，且不告知用户哪些是编造。要求"不确定直接声明"是把知识边界显性化，让用户能区分"确凿事实"与"模型推测"。
- 反谄媚（Anti-Sycophancy），针对的是 LLM 的顺从偏好——模型天然倾向于肯定用户、避免反驳。但在架构判断中，用户假设若有漏洞而 agent 不驳，错误就会在实现阶段才暴露，返工成本远高于初期一句反驳。要求"先给反例再表态同意"，本质是强迫 agent 在附和前先做证伪尝试，证伪失败才同意。
- 无废话原则，针对的是输出信噪比——客套与免责声明不承载信息，却占用上下文窗口与读者注意力。工程场景要求高信噪比，故直接禁止情绪化填料。
- 金字塔表达与 MECE，针对的是 LLM 常见的"先堆细节再给结论"叙事——读者在拿到结论前需读完所有细节，一旦结论不符需回头重读。要求"先结论后论据"让读者能在第一句决定是否继续深入，降低决策成本。
- 沟通默认使用简体中文。代码、提交和技术文档沿用项目语言与术语。

**分析与决策准则**——为什么需要单独约束"思考环节"：

- 认知标记用于区分事实、推论和假设。是否显示标签取决于分析复杂度。
- 逆向思维优先，针对的是确认偏误——评估方案时模型会顺着"为什么可行"思考，而非"什么条件下失效"。要求先找失效条件，是因为一个无法被证伪的方案往往意味着没想清楚，而非真的无懈可击。
- 框架与现实剥离，针对的是"理论最优≠现实可行"的混淆——模型易用理论模型的推演直接套用现实，忽略部署约束、团队成熟度、历史债务。要求显性区分两者，是为防止"理论上完美但落地即崩"的方案。

**冲突裁决**——为什么需要明确规则优先级：当用户临时指令与全局规则冲突（如要求伪造信息、编写高风险代码）时，若无明确优先级，agent 会因顺从偏好而执行危险指令。该节规定优先遵循规则并告知冲突点，是为给 agent 一个"拒绝"的合法依据，而非靠模型自行权衡。

**搜索与信息检索策略**——为什么要把检索工具选择写进 rules：agent 默认会用内置的 `WebSearch`/`WebFetch`，但 `anysearch` 在垂直域查询与多意图并行上结果更优（详见 2.3 节）。将该选择固化为规则而非让 agent 每次自行判断，是为避免模型因图省事而退回内置工具、牺牲检索质量。回退路径明示"不可用时"才用内置工具，是为给降级留出口而非硬绑。

### 1.2 `rules/common/`：按正交关注点拆分的常驻规则

通用规则按职责拆分。跨任务约束常驻，分支细节通过 Skill 和参考文件按需加载。

#### 认知与行为底座

- `KarpathyGuide.md` 约束工作方式：阅读接口与调用方，限定改动范围，按可观察的验收条件报告结果。
- `common-coding-style.md` 约束代码组织、不可变更新、系统边界和错误处理。文件或函数大小用来提示职责检查，不是拆分指标。

#### 工程规范

- `feature-workflow` 按行为变更触发。简单修改直接验证行为，需要协调交付时才提供完整规划流程。
- `git-workflow` 只执行到用户授权的步骤。提交、推送、创建 PR 和合并是不同操作。
- `common-testing.md` 按受影响的行为选择验证边界。覆盖率参考值不替代项目门禁。

- `common-security.md` 规定提交前的检查。发现事件时按 `code-quality-gate` §1 处理，不因发现风险获得额外操作权限。

#### 协作与治理

- `code-quality-gate` §4 决定审查范围、独立性和判定标准；`agent-orchestration` 选择执行者。审查完成与获准交付是两个结果。
- `common-tech-stack.md` 区分项目已有工具与新项目默认工具，避免无意迁移包管理器。

### 1.3 规则部署

`rules/common/` 跨平台共享，`rules/<platform>/` 只影响对应平台。语言约定在 `skills/<lang>-development/references/` 按需读取。各平台加载路径、条件规则限制及 Codex 预算见 [维护指南](../CONTRIBUTING.md)。

---

## 一·五、Context Mode：上下文窗口的基础设施层

前三层（rules / skills / agents）解决的是"让 agent 在合适的时机用合适的资源"，但都没直接解决一个更底层的问题——**agent 的工作产物本身会淹没上下文窗口**。一次 Playwright 快照 56 KB，二十个 GitHub issue 59 KB，一份访问日志 45 KB，30 分钟后 40% 的上下文即被原始数据占满；当 agent 压缩对话以释放空间时，又会丢失"正在编辑哪些文件、哪些任务进行中、用户刚问了什么"。Context Mode（`mksglu/context-mode`）正是补这一层的外部基础设施——它不在仓库的 rules/skills/agents 三层内，而是作为 MCP 服务器横跨三平台（Claude Code / Codex / pi；v2 起不再支持 Cursor），为三层资产提供一个"上下文不被淹没"的运行时底座。

### 1.5.1 解决问题的四个面

Context Mode 把"上下文问题"拆为四个正交的面，逐项设防：

| 面 | 解决的问题 | 机制 |
| ---- | ----------- | ------ |
| **Context Saving** | 原始工具输出淹没上下文 | 沙箱工具（`ctx_execute` / `ctx_batch`）在子进程跑代码，只回传 `console.log` 的结果。315 KB 变 5.4 KB，98% 压缩。 |
| **Session Continuity** | 压缩后丢失任务进度 | 每次文件编辑、git 操作、任务、错误、用户决策均记入 SQLite；压缩时不回灌全量，而是用 FTS5 + BM25 检索仅与当前相关的片段，模型"拾起断点继续"。 |
| **Think in Code** | agent 把自己当数据处理器去读原始数据 | 范式强制：LLM 写脚本做分析、只 `console.log` 答案，而非把 50 个文件读进上下文再心算。1 个脚本替代 10 次工具调用，省 100 倍上下文。 |
| **No prose enforcement** | 强制简洁文案反而损推理质量 | 只管"数据去哪"，不管"模型怎么说话"。简洁度/完整度/格式留给模型自己的 `CLAUDE.md`/`AGENTS.md`——激进简洁 prompt 已被证明会退化编码/推理基准。 |

### 1.5.2 与三层资产的关系：正交互补，不重叠

Context Mode 不属于 rules/skills/agents 任何一层，而是与三者正交的**运行时基础设施**：

- 与 **rules** 正交：rules 管"该怎么做/不能怎么做"（约束），Context Mode 管"工作产物去哪"（数据路由）。两者均常驻，但一个作用于 agent 的判断，一个作用于 agent 的 I/O 产物。
- 与 **skills** 正交：skills 是场景脚本（按需触发），Context Mode 是始终在场的 MCP 服务器（无需加载）。skills 产生的中间数据（如 `research` skill 的调研产物）恰好可被 Context Mode 的 FTS5 知识库收纳，但两者职责不同。
- 与 **agents** 正交：agents 隔离的是**推理上下文**（子 agent 内独立判断），Context Mode 隔离的是**原始数据上下文**（子进程内跑代码）。两者互补：子 agent 的探查结果可经 `ctx_index` 入库供后续检索，但 Context Mode 不替代子 agent 的判断力。

### 1.5.3 与"项目文档管理"节的关系：两种长期记忆的分工

2.5 节阐明了为何拒绝 agent 记忆系统、改用仓库内可见文档。Context Mode 的 Session Continuity 看似也是一种"记忆"，但两者职责边界清晰，不冲突：

- **仓库内文档**（`CONTEXT.md` / ADR / spec / 票）承担**长期、显式、可审查**的项目记忆——术语、决策、需求、任务，跨 session 持久、人类可 review、git 可追溯。
- **Context Mode 的 FTS5 索引**承担**会话内、隐式、自动捕获**的运行时记忆——文件编辑、git 操作、错误、用户决策，随 session 生灭（`--continue` 才延续，否则即删），不需人类审查。

两者解决不同失败模式：仓库文档防"决策被错误记录"（需显式落盘、可审查），Context Mode 防"压缩后丢失任务进度"（需自动捕获、可检索）。前者是项目资产，后者是会话状态——正如 2.5 节的结论"会话偏好随 session 生灭，需跨 session 持久的才落文档"，Context Mode 的索引恰属"会话层"，不越界承担项目层职责。

---

## 二、Skills：场景触发的工作流与领域知识

skills 是数量最多的一层，共 38 个。按主题分组阐述如下。

### 2.1 工程工作流链

该组定义从需求到交付的完整链路，是仓库中最重要的一组：

- `grill-with-docs` → `to-spec` → `to-tickets` → `implement` → `code-review`

每个环节为独立 skill：`grill-with-docs` 持续追问以对齐需求、建立领域模型；`to-spec` 将对话沉淀为 spec；`to-tickets` 拆分为 tracer-bullet 票；`implement` 按票实现；`code-review` 双轴评审（Standards + Spec，并行子 agent）。该链路的设计价值在于：将"需求对齐—规格化—任务拆分—实现—评审"完整闭环显式化为可执行步骤序列，避免跳步导致的返工。

该链路有两个常用配套 skill 位于链路前端，处理"需求尚未成型"的阶段：

- `wayfinder`：规划超大块工作（超过单个 agent session 容量）的工具。当目标模糊且路径不可见时，不直接冲向终点，而是把目标画成 issue tracker 上的"决策票地图"——每张票解决一个决策而非切片构建，逐个解决直到路径清晰。其设计核心是**规划而非执行**：地图是索引不是存储，决策只活在它自己的票里；有 fog of war 机制（刻意不画看不清的部分，随推进逐渐清晰）。调用分两模式——chart the map（建图）与 work through the map（推进）。每 session 至多解决一张票（research 票除外）。其定位是对 `to-spec`/`to-tickets` 的前置补充：后者处理"需求清晰、可拆票"的场景，wayfinder 处理"需求太大太糊、连怎么走都不确定"的场景。
- `research`：后台调研子代理，对**一手信源**（官方文档、源码、spec、一方 API）做调查，写成 markdown 存入仓库，每条结论标信源。其设计核心是**后台运行、主 agent 继续干活**——调研是耗时 I/O，阻塞主 agent 不值得，故委托给后台子代理。在 wayfinder 中，`research` 类决策票（AFK 类型）明确由 `/research` 子代理解决；在工作流中，任何需要查文档/API 事实的环节均可触发。

其余配套 skill 包括 `tdd`（红绿重构循环）、`diagnosing-bugs`（硬 bug 诊断循环）、`prototype`（验证设计感的抛弃式原型）。

#### grilling：工作流的根节点

在上述所有 skill 中，`grilling` 是最底层的一个，也是整个 mattpocock 工作流的根节点——`grill-me`、`grill-with-docs` 均为它的上层包装（分别触发纯对话 session 与带文档 session）。其定位不是"提供步骤"，而是**在动手之前通过 relentless 追问达成共识**。核心设计如下：

**单问单答、逐枝推进**。要求一次只问一个问题、等用户反馈后再继续，禁一次抛多个问题（"Asking multiple questions at once is bewildering"）。沿决策树的每个分支逐个推进，依赖按序解决——这针对的是 LLM 趋于一次性产出多步方案的倾向，多问齐发会让用户难以逐条审视，且决策间的依赖关系会被掩盖（后一个问题可能依赖前一个的答案）。

**事实查环境、决策问用户**。明确区分两类信息：**事实**（filesystem、工具可查的）由 agent 主动探查环境获取，不问用户；**决策**（取舍、偏好、选择）必须逐个抛给用户并等答案。这条约束针对的是 LLM 的两种失败模式：一是把可查的事实当决策问用户（浪费用户注意力、降低信任），二是把本属用户的决策自行假设默认值（错误伪装成确定结论）。

**为每个问题提供推荐答案**。追问不是纯开放式提问，而是每问必附 agent 的推荐答案，用户可采纳可推翻。这针对的是"开放式提问但无方向"的低效——纯开放问题让用户从零思考，附推荐答案则把对话从"从头想"变为"判断对错"，判断成本远低于创造成本。

**未达共识不动手**。在用户确认达成共识前，agent 不执行任何实际改动。这针对的是 LLM "边问边做"的倾向——模型会在追问中途开始实现，而未达共识的实现建立在未对齐的假设上，返工成本高。

**grilling 在工作流中的位置**。它是 `grill-with-docs`、`wayfinder`、`to-spec`、`grill-me` 等多个 skill 的起点环节，凡需"先对齐再动手"的场景均由 grilling 起步。其与 `domain-modeling` 的组合（即 `grill-with-docs`）会同步产出 ADR 与 glossary——domain-modeling 负责把追问中达成共识的术语与决策实时落盘（`CONTEXT.md` 记术语、`docs/adr/` 记难逆转的权衡决策），grilling 负责"追问到共识"的过程，两者分工为"过程"与"产物"。

**为何说它是根节点**。工作流链的后续环节（to-spec、to-tickets、implement、code-review）均建立在"需求已对齐"的前提下；而"需求对齐"这个前提，正是由 grilling 达成。跳过 grilling 直接进 to-spec，会把未澄清的假设带入 spec，返工成本随环节推进指数增长。故 grilling 是整条链的地基，其设计质量直接决定后续环节的有效性。

#### 与同类 skill 集合（superpowers / gsd）的差异

本地另一套 skill 集合 superpowers 与开源项目 gsd（Get Shit Done）也含 TDD 与 code-review，但设计哲学与 mattpocock 版本差异显著。三套 skill 对同一环节给出了不同的解决路径，揭示三种取舍：

**TDD 差异**——

| 维度 | mattpocock `tdd` | superpowers `test-driven-development` | gsd `tdd` |
| ------ | ------------------- | -------------------------------------- | ------------ |
| 基调 | 方法论约束，定义循环纪律 | 铁律执行，反驳合理化借口 | 流水线化执行，gate 强制 |
| 核心机制 | seam（先确认公共边界再写测试）+ vertical slice 禁 horizontal slicing + 反模式清单 | "NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST"，重点在"先看测试失败"证明测试有效 | TDD plan 结构化，gate 强制 RED/GREEN/REFACTOR commit 模式，fail-fast 规则 |
| Refactor 归属 | 不在循环内，归 `code-review` | 在循环内 | 在循环内（作为可选 gate） |
| 执行产物 | 无固定 commit 模式 | 无固定 commit 模式 | 固定 commit pattern `test/feat/refactor({phase}-{plan}): ...`，每 plan 产 2-3 个原子 commit |
| 质量保障 | 反模式清单可诊断失败模式 | "红旗清单"指向"删除代码重来" | gate validation 检查 RED/GREEN commit 是否存在，phase 末 review checkpoint |

mattpocock `tdd` 的核心机制 seam 值得单独展开。seam 的本质是**只测公共边界、不测实现细节**——测试在公共接口上观察行为，而非深入内部或 mock 内部协作者。该原则的依据是：代码可整体重构而行为不变，测试不应随实现变动而断。mattpocock 以三个机制落实该原则：其一，seam 作为"观察行为而不深入内部"的公共边界，测试只在 seam 上写、不在 internals 上写；其二，要求先与用户确认 seam 再写测试，把"测什么"从 agent 自行判断提升为显式契约，避免 agent 在未确认的边界写测试导致覆盖偏离关键路径；其三，将 implementation-coupled（mock 内部协作者、测私有方法、通过旁路验证如查数据库而非用接口）列为反模式，诊断特征是"重构时测试会断但行为没变"——这正是违反"测边界不测细节"的典型症状。该原则与 superpowers、gsd 的差异在于：后者两套均强调"先写测试"与"测试质量"，但未将"测边界不测细节"作为可诊断的失败模式与契约机制显式约束。

三者的根本差异在**设计哲学**：mattpocock 版假设"agent 会走捷径"，用机制设计（seam 确认、vertical slice）防偏，产出可审查的测试设计；superpowers 版假设"agent 会找借口跳过 TDD"，用铁律与反驳预设借口防偏，产出"先看失败"的证明；gsd 版假设"agent 会跳步或伪造 TDD"，用 gate 强制 commit 模式与 fail-fast 规则防偏，产出可机读的 gate 合规报告。Refactor 归属是关键权衡：mattpocock 将其分离至 review 阶段，使实现与重构职责正交、反馈闭环显式；superpowers 与 gsd 均留在循环内，保持单环节内完整闭环，但模糊实现与重构边界。

**code-review 差异**——

| 维度 | mattpocock `code-review` | superpowers `requesting-code-review` + `receiving-code-review` | gsd `gsd-code-reviewer` |
| ------ | -------------------------- | -------------------------------------------------------------- | ------------------------- |
| 结构 | 单 skill，双轴并行 | 两 skill 拆分：请求评审 + 接收反馈 | 独立 agent，由 `/gsd:code-review` 命令 spawn |
| 评审轴 | 双轴（Standards + Spec）独立子 agent 并行，不合并发现 | 单轴 checklist（代码质量/架构/测试/需求/生产就绪） | 单轴对抗式（bugs/security/质量），假设每份实现都有缺陷 |
| 严重程度 | 依赖仓库分级（CRITICAL/HIGH/MEDIUM/LOW） | 三级（Critical/Important/Minor） | 两级（BLOCKER/WARNING） |
| 深度 | 不分深度 | 不分深度 | 三深度（quick grep 模式 / standard 逐文件 / deep 跨文件追调用链） |
| 产物 | 两轴分离发现列表 | 按严重程度分级的发现 + 合并判定 | 结构化 REVIEW.md（带 status/findings 计数），可选 `--fix` 自动修复 |
| 反馈接收 | 未单独规定 | 单独 skill：禁表演式同意、先验证再实现、YAGNI 检查、遇冲突上报 | 不负责接收，专注对抗式找问题 |

三者的根本差异同样在**设计哲学**：mattpocock 版关注"评审本身怎么不漏"——双轴并行防一轴掩盖另一轴，产出两个分离发现列表；superpowers 版关注"反馈怎么被正确接收与执行"——拆分请求与接收，接收端规定禁表演式同意、YAGNI 检查、遇冲突上报；gsd 版关注"怎么系统化找出缺陷"——对抗式假设（代码必有缺陷）、三深度按需扩展（quick 到 deep）、语言感知检查、结构化产物。三者覆盖不同失败模式：mattpocock 防"评审遗漏或轴间污染"，superpowers 防"反馈被表演式接受或盲目实现"，gsd 防"评审流于表面或漏掉跨文件问题"。

三者并存的价值在于：不同项目场景适合不同风格——个人/小团队可用 mattpocock 的轻量纪律，团队协作可用 superpowers 的请求/接收拆分，大型项目可用 gsd 的流水线化 gate 强制。本仓库默认采用 mattpocock 版，但了解差异有助于在场景变化时判断是否需要切换或混用。

### 2.2 语言编码模式

该组针对具体技术栈提供"该怎么写"的领域知识，采用"一族一 skill + references/ 渐进披露"结构：`python-development`（Pythonic 习惯、类型标注、pytest）、`java-development`（Spring Boot / Quarkus 编码规范、架构模式、TDD、发布前验证闭环）、`react-development`（编码风格、组件架构、安全、RTL 测试）。三者均为自动触发，SKILL.md 正文是薄路由，按任务分支加载 `references/` 下的参考文件。另有 `e2e-testing`（Playwright）为手动加载 skill（`/skill:name` 显式调用，零常驻上下文）。路径在 `skills/`。

### 2.3 生产力与治理

该组覆盖搜索、写作、调研、知识管理等辅助场景：

- `anysearch`：实时搜索引擎，采用 JSON-RPC 2.0 单端点、跨平台 CLI 调用，无需 MCP server 安装。提供四类调用——`search` 通用搜索、垂直域搜索（finance/academic/code/security 等 16 域）、`batch_search` 多意图并行、`extract` 页面全文提取（含 SPA/JS 渲染页）。将其设为 skills 层而非 MCP 层的设计原因是：MCP server 需进程常驻与连接管理，而检索是"调用即返回"的无状态操作，用 CLI skill 更轻、跨平台分发更简。垂直域查询要求"先 `get_sub_domains` 发现 `sub_domain` 与必填参数再带参搜索"，是因为通用搜索在专业领域（如金融、学术）的召回质量远不如带细分参数的垂直查询——通用搜索返回的是网页提及，垂直搜索返回的是结构化领域数据。该 skill 为 `global-instructions.md` 检索策略节的默认首选（详见 1.1 节），仅在其不可用时回退至 `WebSearch` / `WebFetch`——回退路径的存在是为防单点故障硬阻断工作流。

  **anysearch 与内置 `web_search` / `fetch_content` 的差异**——二者并非替代关系，而是能力分层互补，差异源于定位不同：

  | 维度 | anysearch | 内置 `web_search` / `fetch_content` |
  | ------ | ----------- | ------------------------------------- |
  | 架构形态 | 外部 CLI skill，调用第三方 `api.anysearch.com` | 平台原生工具，走平台自身后端 |
  | 触发方式 | skill，按场景描述匹配后加载 | 始终可用，无需加载 |
  | 搜索能力 | 通用搜索 + 16 个垂直域（带 `sub_domain` 结构化参数） | 仅通用搜索 |
  | 并行能力 | `batch_search` 多意图并行 | 单次单查询 |
  | 内容提取 | `extract` 返回 Markdown，覆盖 SPA/JS 渲染页 | `fetch_content` 支持 YouTube/视频帧/GitHub，对 SPA 页有 Gemini 回退 |
  | 隐私边界 | 查询发往第三方，明确标注"不得用于含敏感信息的查询" | 查询走平台自身，无第三方泄露面 |

  如此分工的设计依据是：内置工具的优势在于**零依赖、零配置、始终可用**，适合快速事实查询与富媒体内容提取（YouTube 视频、GitHub 仓库）；anysearch 的优势在于**专业领域的召回质量与多意图并行**——其垂直域能返回结构化数据（如股票代码、CVE 编号、DOI 的精确记录），通用搜索做不到。`global-instructions.md` 规定"anysearch 首选、内置回退"而非二选一，原因正是两者能力正交：垂直域与批量并行用 anysearch，富媒体提取与零配置场景用内置工具，按查询性质分流而非按偏好绑定。
- `research`：对高信源做调研并沉淀为 markdown。
- `yao-meta-skill`（三方 vendor，yaojingang/yao-meta-skill）：创建、优化、评估、打包与治理 skill（Skill OS：Skill IR、目标编译器、评测、发布门禁）。vendor submodule + symlink 分发，替代原自有 `skill-creator`（2026-09-04 移除）。
- `project-docs-init`：初始化和维护项目的 AGENTS.md 与 README.md。

### 2.4 skills 与 rules 分离的原因

全局规则决定跨技术栈的验收标准。语言 Skill 选择具体框架的实践，按当前任务读取对应参考文件。这样既能复用项目已有工具，也能避免在一次小改动中加载整套语言手册。

### 2.5 项目文档管理与不使用记忆系统的原因

前述 grilling、domain-modeling、to-spec、to-tickets 四个 skill 共同产出一套**仓库内可见的文档体系**。这不是惯例偏好，而是针对 agent 记忆系统失败模式的设计选择。

**文档体系的组成**。该体系由四类仓库内文件构成，均纳入 git 追溯：

- **`CONTEXT.md`（领域术语表）**：由 `domain-modeling` 维护。只记项目专属术语的定义与同义反义（`_Avoid_:` 列出应避免的同义词），不记实现细节、不是 spec、不是草稿。其价值在于固定领域语言：当用户说"账号"时，文档明确它指 Customer 还是 User，避免 agent 自行假设导致概念错位。
- **`docs/adr/`（架构决策记录）**：由 `domain-modeling` 在三个条件同时满足时才创建——难逆转（日后改主意成本显著）、无背景会困惑（未来读者会问"为何这么做"）、真实权衡的结果（有过备选并选了一个）。不满足任一条件则跳过。这避免了 ADR 泄洪——不是所有决策都值得记录，只记会困扰未来读者的非显然决策。
- **`.scratch/<feature>/`（本地 issue tracker 与产物）**：由 `to-spec` 与 `to-tickets` 产出。`to-spec` 产出 `spec.md`（PRD）；`to-tickets` 产出 `issues/NN-<slug>.md`（tracer-bullet 票，每票一个文件，含 "Blocked by" 依赖声明）。这是本地文件的 issue tracker 模式（区别于 GitHub/GitLab 模式），适用于单人项目或无远程仓库。
- **`docs/agents/`（skill 运行时配置）**：由 `setup-matt-pocock-skills` 一次性创建，记录 issue tracker 选型、triage label 词表、domain doc 布局（单 context 还是多 context）。其他 engineering skill 运行时读这些配置文件而非读 CLAUDE.md/AGENTS.md 全文。

四类文件、其产出者与职责的关系如下：

```mermaid
flowchart LR
    subgraph 产出["产出 skill"]
        DM["domain-modeling"]
        TS["to-spec"]
        TT["to-tickets"]
        SETUP["setup-matt-pocock-skills"]
    end

    DM -->|维护术语| CTX["CONTEXT.md<br/>领域术语表<br/>记定义与同义反义, 不记实现"]
    DM -->|难逆转决策才记| ADR["docs/adr/<br/>架构决策记录<br/>三条件满足才创建"]
    TS -->|产出 PRD| SPEC["scratch/&lt;feature&gt;/spec.md<br/>PRD 规格文档"]
    TT -->|拆 tracer-bullet 票| ISSUES["scratch/&lt;feature&gt;/issues/NN-&lt;slug&gt;.md<br/>每票一文件, 含 Blocked by"]
    SETUP -->|一次性创建| AGENTS["docs/agents/<br/>skill 运行时配置<br/>issue tracker / triage 词表 / doc 布局"]

    subgraph 消费["消费方"]
        SPEC_READ["to-spec 写 spec 用术语"]
        IMPL["implement 遵守 ADR"]
        SKILL_RUN["其他 engineering skill 读配置"]
    end
    CTX -.-> SPEC_READ
    ADR -.-> IMPL
    AGENTS -.-> SKILL_RUN
```

**单 context 与多 context**。多数仓库单 context——根目录一个 `CONTEXT.md` + 一个 `docs/adr/`。多 context（monorepo）才在根目录放 `CONTEXT-MAP.md` 指向各 context 的 `CONTEXT.md`，按 bounded context 划分。该判断由 `setup-matt-pocock-skills` 探测 monorepo 信号（`pnpm-workspace.yaml`、`packages/*`）后确认，默认单 context。

**为何不使用记忆系统**。agent 记忆系统（memory MCP、session memory、CLAUDE.md 的 rules 区）把信息存入不可见的"记忆库"，agent 按相关性检索后注入上下文。本仓库拒绝该路径，改用仓库内可见文档，原因在三个失败模式：

1. **记忆不可 review**。记忆库的内容对人类不可见，人类无法审查 agent 记了什么、记对没有。仓库内文档可读、可 review、可 git diff——决策被错误记录时，人类能在 review 中发现。决策与术语是项目资产，其正确性需人类担保，不能交给不可见机制。
2. **记忆检索是概率性的，决策调用需要确定性**。记忆系统按相关性检索，可能漏检索或检索到过时条目。但 `CONTEXT.md` 的术语定义、ADR 的决策记录是"调用即需准确"的——`to-spec` 写 spec 时必须用正确术语，`implement` 实现时必须遵守相关 ADR。用文件而非记忆，是"读文件"（确定性）取代"问记忆"（概率性）。
3. **记忆跨 session 不稳定，文档跨 session 稳定**。记忆系统常按 session 隔离或随清理丢失；跨 session 的决策（如"为何用 event sourcing"）需稳定可复现。仓库内文档随 git 持久化，任何 session、任何 agent、任何人类读同一个文件得到同一信息。

**文档与记忆的职责边界**。不使用记忆系统不等于没有任何跨 session 信息——文档承担了"长期记忆"职责，但它是**显式、可见、可审查**的长期记忆：术语、决策、spec、票是文档的四个层面，分别对应"词汇""权衡""需求""任务"。agent 记忆系统擅长的"会话偏好"（如用户偏好的回答风格）不在文档职责内——那些是会话层的，随 session 生灭；需跨 session 持久的才落文档。这条边界使文档体系既不缺失长期信息（决策不会因 session 结束而丢），也不越界承担会话状态（不把临时偏好写入仓库文件）。

**与 grilling/domain-modeling 的衔接**。`grilling` 达成的共识不会停留在对话里：`domain-modeling` 在追问中实时把已确认的术语写入 `CONTEXT.md`、把符合条件的决策写成 ADR。追问过程是"过程"，文档是"产物"——过程结束产物已在仓库内，下个 session 的 agent 读文件即可继承，无需重走追问。这是该体系的设计闭环：grilling 产出共识、domain-modeling 落盘成文档、to-spec/to-tickets 基于文档产出现格与票、implement/code-review 基于文档执行。整条链的"记忆"都是仓库内文件，没有任何环节依赖不可见记忆库。

---

## 三、Agents：将判断力委派给专家角色

以下按职责列举自研子代理。

### 3.1 架构层：两层分工

- `architect`——**系统级**：整体设计、可扩展性、技术决策、ADR。输出高层架构图 + 组件职责 + 数据模型 + API 契约。
- `code-architect` ——**特性级**：分析现有代码的模式与约定，给出具体文件路径 + 接口 + 数据流 + 构建顺序。

系统决策与局部功能设计需要不同范围的证据。是否值得单独委派由 `agent-orchestration` 判断。

### 3.2 评审层

`code-reviewer` 按范围执行聚焦或完整审查。语言差异由 `code-audit` 的参考清单承载，而非每种语言再维护一个审查代理。

### 3.3 修复层

简单构建错误就地解决。复杂或持续的 Java 构建问题可交给 `java-build-resolver`；可测量的性能回归由 `performance-optimizer` 对照基线验证。

### 3.4 实现层：即时简化与系统重构

局部简化默认就地执行；需要隔离上下文时才委派 `code-simplifier`。仓库级清理须有明确请求，可交给 `refactor-cleaner`。两者都沿用原请求的读写权限和范围。

### 3.5 探索层

- `code-explorer`——追踪执行路径、映射架构层、记录依赖，为新开发提供上下文。

该层的共同特征为**理解现有系统**：面向架构与依赖，为新开发或存量治理提供上下文回收。

### 3.6 运维层

- `loop-operator` 监控自治循环并处理停滞。
- `e2e-runner` 处理复杂的端到端测试设计、隔离与取证。

### 3.7 设计原理：为何用 agent 而非 skill、为何子 agent 而非主 agent

agent 与 skill 的核心差异在**触发模型与上下文归属**：skill 是场景触发的脚本，被主 agent 加载到上下文、由主 agent 自己执行；agent 是委派判断力的角色，在上下文干净的子 agent 内独立完成、结果回流。skill 不隔离上下文（主 agent 加载后仍在同一上下文继续执行），agent 隔离上下文（主 agent 委派后不深入细节，只收结果）。

```mermaid
flowchart LR
    subgraph Skill路径["skill：加载到主上下文"]
        MA1["主 agent"]
        MA1 -->|加载 skill 到上下文| SK["skill 脚本"]
        SK -->|主 agent 自己执行| MA1
        NOTE1["上下文不隔离<br/>执行后仍在同一上下文继续"] -.-> MA1
    end

    subgraph Agent路径["agent：委派给独立子 agent"]
        MA2["主 agent"]
        MA2 -->|委派子任务| SUB["子 agent<br/>上下文干净"]
        SUB -->|独立完成探查与判断| SUB
        SUB -->|只回流结果| MA2
        NOTE2["上下文隔离<br/>主 agent 不深入细节, 只收结果"] -.-> MA2
    end
```

**何时委派**：仓库级扫描可能返回大量候选信息，独立执行者可以先核对调用、历史和验证证据，再把发现交回主会话。局部简化通常就地完成。是否可以修改由用户授权决定，而不是由执行者或 SAFE 分类决定。

**为何子 agent 而非全塞入主 agent**。子 agent 的价值不在于"多实例并行"，而在于**上下文隔离与职责边界**。主 agent 保留全局视角与决策权，将需要深度专注的子任务（逐行 review、追依赖链、查安全漏洞）委派至上下文干净的子 agent，结果回流。主 agent 不被某个深任务的细节淹没，子 agent 也不被全局上下文干扰。

### 3.8 并发执行：worktree 的实际使用

并行修改或分支切换可能干扰当前工作时，按 `git-workflow` 使用独立 worktree。

按 `git-workflow` 的 Worktrees 规则隔离并行任务。清理前核实归属、状态和授权，保留无关资源。

以多层嵌套项目为例说明 worktree 的实际使用。该项目是多层嵌套结构：`main-repo`（主仓库）含 `backend`（git submodule），`backend` 下又含多个 nested submodule（如 `service-a`、`service-b`、`service-c`）。当一个特性跨多个服务时，以分支名为目录名建统一工作区，工作区内为每个涉及的服务各建一个 worktree：

```text
~/work/<org>/
├── main-repo/                  # 主仓库
│   └── backend/                # submodule, .git -> ../.git/modules/backend
│       ├── service-a/          # nested submodule, 在 master 分支 (主工作树)
│       ├── service-b/          # nested submodule, 在 master 分支 (主工作树)
│       └── service-c/          # nested submodule, 在 master 分支 (主工作树)
└── worktree/                   # worktree 目录, 置于主仓库外
    └── feature-X/              # 以分支名命名, 特性的统一工作区
        ├── service-a/         # service-a 的 worktree, 在 feature-X 分支
        └── service-b/         # service-b 的 worktree, 在 feature-X 分支
```

从 `service-a` worktree 内 `git worktree list` 的输出可见主仓库与 worktree 的关系：

```text
~/work/<org>/main-repo/.git/modules/backend/modules/service-a  <sha> [master]
~/work/<org>/worktree/feature-X/service-a                    <sha> [feature-X]
```

第一行是 nested submodule `service-a` 的主工作树（留在 `master` 分支），第二行是为其创建的 worktree（在 `feature-X` 分支独立开发）。worktree 的 `.git` 是个指针文件，指向 `main-repo/.git/modules/backend/modules/service-a/worktrees/service-a`——worktree 不复制仓库历史，而是共享 submodule 的 git 目录，仅在独立目录检出分支文件。

这种布局的设计动机：

- **worktree 目录与主仓库同级（`<org>/worktree/` vs `<org>/main-repo/`）**，遵守"置于仓库外"约定。若嵌套在 `main-repo/` 内，会污染文件搜索与 IDE 的目录扫描。
- **worktree 子目录以分支名命名（`feature-X/`）**，而非用 worktree 内部的模块名命名——原因是**同一特性（分支）常涉及多个服务**：一个 `feature-X` 特性可能同时改 `service-a`、`service-b`、`service-c` 等多个 nested submodule。以分支名为顶层目录，把该特性涉及的所有服务的 worktree 都放在同一目录下，形成一个统一工作区。这样 agent 操作该特性时只需进入一个目录即可访问全部相关服务，无需在多个分散位置间跳转——这对 agent 的文件搜索、跨服务重构、一致性检查都是必要的，否则 agent 需在多个仓库目录间拼接上下文，易遗漏或错位。
- **worktree 内只检出特性涉及的服务（如 `service-a`）而非整个 `main-repo`**，是因为并发任务只涉及特性相关的子模块，检出整个主仓库会拉入无关子模块、浪费空间与初始化时间。当特性涉及多个服务时，在该分支目录下为每个涉及的服务各建一个 worktree（如 `feature-X/service-a/`、`feature-X/service-b/`），它们同属一个工作区但各自独立检出。
- **主工作树留在 `master`，worktree 用特性分支**，两者分支不同，符合"一分支一 worktree"约束。主工作树可随时拉取最新主干，worktree 独立推进特性，互不干扰。
- **依赖不共享**：worktree 的 `service-a/` 有自己的 `pom.xml`/`node_modules`/`.venv`，与主工作树隔离。这带来成本（需在 worktree 重装依赖），但换来的是环境隔离的可靠性——特性分支的依赖变更不会污染主工作树。

多个并行任务使用不同的 worktree 时，分别记录分支、路径和清理结果。

---

## 四、工作流：资源的协作方式

前三层分别阐述，但并非孤立存在。开发工作流的总览见下图，随后以两条真实走线展开。

### 4.0 开发工作流总览

```mermaid
flowchart LR
    A[明确目标和范围] --> B{根因明确或新增行为?}
    B -- 否 --> C[诊断并验证假设]
    C --> D[实施并验证]
    B -- 是 --> D
    D --> E[简化并复验]
    E --> F{需要独立审查?}
    F -- 是 --> G[独立审查]
    F -- 否 --> H[就地审查]
    G --> I[报告证据与交付状态]
    H --> I
    I -->|门禁通过且用户授权| J[执行指定 Git 操作]
```

图示针对行为变更。只读审查以报告结束，不自动进入修复或发布。

### 4.1 走线一：规划 → 实现 → 评审链

以 `feature-workflow` 为入口：

1. 先查现有约定，仅对影响结果的未决事项提问。需要协调交付时可由用户启动规划流程。
2. 按 `common-testing.md` 验证受影响的行为，按需加载语言 Skill。
3. 简化当前改动并复验。是否委派取决于独立上下文能否改善结果。
4. `code-quality-gate` 决定审查范围与独立性；`agent-orchestration` 选择执行者。
5. 仅在授权后使用 `git-workflow` 提交或发布。

### 4.2 走线二：TDD + 修复循环

先确认测试能复现失败，再实现、复验，最后检查项目门禁。简单 Java 编译错误就地修复，复杂或持续失败的构建可交给 `java-build-resolver`。缺少环境或达到修复上限时停止并报告证据。

### 4.3 简化与清理的边界

自动简化只处理当前变更和由此产生的残留。历史问题单独报告。安全分类决定已授权修改是否需要补充确认，不会把审查升级为修改。

---

## 小结：四个设计判断

综上所述，该资源体系有四个值得指出的设计判断：

1. **职责分层而非能力堆砌**。rules（约束）/ skills（工作流）/ agents（判断力委派）三层正交，各层触发模型不同（常驻/场景/委派）。不将其合并为单一"能力池"，目的是让每类资源仅在合适的时机占用上下文。
2. **单一来源与平台适配**。Claude 软链源文件，其余平台按各自的加载方式消费构建产物和共享资产。
3. **验收以证据为准**。实现、审查和发布分别核对结果，缺失的必要证据阻断交付。
4. **上下文窗口的基础设施层**。三层资产均未直接解决"工作产物淹没上下文"——Context Mode 作为外部 MCP 服务器补这一层：沙箱化工具输出（98% 压缩）、FTS5 跨压缩会话恢复、Think in Code 范式。它与三层正交而非重叠——rules 管"怎么做"、skills 管"做什么"、agents 管"谁来做"、Context Mode 管"产物去哪"，四者共同构成 agent 的完整运行时底座。

各类资源的具体配置，路径均已在文中标注。该体系本身是活的——`install.py` 负责部署至各平台，`skills/` 与 `agents/` 为实际内容，`rules/` 为约束底座，`mksglu/context-mode`（见 1.5 节）为上下文窗口的基础设施层。
