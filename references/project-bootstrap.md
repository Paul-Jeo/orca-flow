# 新项目 Spec-First 起手、实跑验证与 Orca 式演化标准

新开软件仓库、从零搭建模块、整顿混乱仓库、补建项目专属实跑验证，或推进项目规范与棘轮演化时按需读取本文件。所有模板保持极简高密度，只保留 AI 真正会遵守的硬约束，随项目真实踩坑动态演化。

## 1. Day-1 第一笔 Commit 五件套（轻装起步，绝不堆长文档）

### 1.1 `SPEC.md`（一页纸产品与架构边界）

写第一行正式业务代码前先落盘，严格控制在一页纸内，未决问题全部拍板后再动代码：

```markdown
# <项目名> · Spec

## Problem
谁在什么场景下遇到什么痛点、代价是什么（2-3 句）。

## Scope
- **In（本期必做）**：...
- **Out（明确不做）**：...

## Core Data Shape & State Owners
- 核心数据结构 / 接口契约：...
- 状态归属与单向依赖：每份状态仅有一个写入主人，同类逻辑只保留一套实现。

## Non-negotiable Invariants
1. ...
2. ...
3. ...

## Open Decisions
- [ ] 待拍板问题（注明拍板人）
```

维护铁律：经用户确认的需求或设计变更须同步更新 `SPEC.md`；**绝不为了迁就写歪的实现去反向改 Spec**。

### 1.2 根目录 `AGENTS.md`（永远控制在 ≤ 1 页 / 4KB）

只放全员每次必读的 5 块硬信息，**不写背景流水账或空泛说教**：

1. **目录地图与唯一权威源指针（治重复造轮子）**：明确写出核心模块、共享契约、状态读写入口、样式 Token 文件与基础组件目录路径（5–8 行），注明“禁止自造平行实现”。
2. **精确命令**：本地启动、构建/类型检查、**局部快测（`check:changed`）**、全量门禁命令。
3. **3–5 条硬红线**：绝不能破坏的兼容、安全、数据或部署边界（详细规格指向 `SPEC.md`）。
4. **前端风格锚点（如有 UI）**：指向项目自己的 `DESIGN.md` 或 `docs/STYLEGUIDE.md`（Day-1 配合 `impeccable` 一次定好色盘、排版、主次按钮层级与组件选型表，直指唯一 CSS Token 与基础组件源码，并写明“文档未覆盖时的 4 步决策树”：看邻近兄弟页 → 看基础组件库 → 看 Token 文件 → 仍未覆盖则问人）。
5. **仓库卫生与测试自洁**：
   - 临时草稿、截图、录屏、抓包、测试日志统一放 `.local/`、`tmp/` 或系统临时目录并在 `finally` 中自清，禁止向源码/测试目录吐文件；
   - **严禁 `git add .` / `git add -A`**，按路径显式 `git add` 并核对 `git status`；
   - **严禁提交截图、日志、凭据与本地配置**（PR 截图贴 PR 描述）。

### 1.3 `.gitignore`（第一天堵死 AI 中间产物）

```gitignore
# 依赖与构建产物
node_modules/
dist/
build/
out/
*.tsbuildinfo
__pycache__/
.venv/

# 凭据与本地环境
.env
.env.*
!.env.example
*.key
*.pem

# AI 与测试中间产物（统一收口）
.local/
tmp/
.tmp/
notes/
*.log
*.log.*
*.dump
*.bak
coverage/
test-results/
playwright-report/
validation-screenshots/
pr-evidence/

# 系统与 Agent 本地配置
.DS_Store
Thumbs.db
desktop.ini
**/.claude/settings.local.json
```

若项目存在大量临时规划草稿，可将草稿目录整目录忽略，仅对正式沉淀的 `docs/` 或 `specs/` 放行。注意：若项目决定把生成的专属验证技能提交进 `.agents/skills/verify-<app>/`，则不要在 `.gitignore` 里整目录屏蔽 `/.agents/skills/`。

### 1.4 `.github/workflows/ci.yml`（最小云端门禁）

- 触发：`pull_request`、`push`（主分支）、`workflow_dispatch`；
- 权限最小化：`permissions: { contents: read }`；
- 并发取消：PR 推送新提交自动取消旧跑（`cancel-in-progress: ${{ github.event_name == 'pull_request' }}`）；
- 内容：干净环境下的 **构建/类型检查 + 自动化测试**；若项目存在容器或独立打包忽略规则（如 `.dockerignore`），补一条等价打包构建 Job；若使用 `.github/pull_request_template.md`，建议补 10 行轻量 PR 节标题检查（耗时 < 1 秒），防止 CLI `gh pr create --body` 绕过模板导致说明走样。

### 1.5 `check:changed`（第一天配好的 `git diff` 局部快测脚本）

建仓或写出第一条单测时就配好 `check:changed`（如 `npm run check:changed` / `scripts/check-changed.*`），写进项目 `AGENTS.md` 顶部：

- 读取 `git diff --name-only` 与未跟踪改动文件，只跑本次变更关联的格式化/Lint、类型检查与受影响单测；
- 改动命中共享契约或核心配置时提示升级跑全量门禁；
- 迭代过程全程用 `check:changed`（几秒反馈），交审收口前再跑一次完整门禁与 CI。

---

## 2. 项目成型后的实跑验证生成法（提纯自 Poteto `create-verification-skill`）

当项目具备稳定的 UI、API 或 CLI 核心链路时，在**项目仓库内**生成一份面向“冷启动、从未见过本项目的下个 Agent”的可执行实跑指南或项目专属技能（如 `.agents/skills/verify-<app>/SKILL.md` 或 `docs/verify.md`）。

### 第一步：先采访代码库 5 问（只问代码库看不到的问题）

1. **Surface（入口面）**：用户真正触达什么（Web UI / CLI / 桌面端 / API）？标明主入口和次入口。
2. **Run（启动方式）**：优先用仓库自带 dev/start 命令，写清端口、环境变量、空库初始化、迁移与种子数据。
3. **Drive（驱动手段）**：优先用现有测试夹具（Playwright/Cypress/HTTP/PTY）；选稳定句柄（ARIA、data 属性、路由、提示词），不用坐标或 Tab 顺序。
4. **Observe（观测证据）**：能抓哪些真实证据（截图、响应体、终端输出、日志、退出码、DB/文件副作用）。
5. **Isolate（并发隔离）**：能否双实例隔离端口与数据目录并跑？若不能，明确写“禁止双驱动共享实例”。

*前提*：如果当前代码本身起不来，先修好或精准报错，绝不对坏基线写假步骤。

### 第二步：生成的验证文件必须包含 6 个无占位符板块

- **Launch**：精确启动命令 + **真正可用**的就绪判据（进程监听 ≠ 迁移和初始化完成）+ 空库起步步骤。
- **Doctor**：1 条只读健康检查（进程存活、构建版本最新、端口归属本轮、鉴权有效）。
- **Drive**：基于真实选择器/命令的驱动配方（走真实用户路径，不调内部 setter 或仅测试专用后门；如用 dry-run 须实测确认没偷偷联网或写脏状态）。
- **Evidence**：抓“操作动作 + 结果状态 + 真实副作用（写库/落盘/发消息）”，并指定**清理步骤删不掉的证据目录**。
- **Cleanup**：只按本轮启动记录的 PID 杀进程、清临时数据目录；**严禁按进程名误杀**，**严禁删除证明产物**。
- **Feature Map**：先映射 3–5 条核心用户路径（每条写清入口、驱动步骤、预期终态与 `Gotchas`）；种子数据缺前置条件就报失败并记入 `Gotchas`，绝不削弱校验凑通过。

### 第三步：交付前端到端自证 1 次

按自己刚写的文档完整跑一遍：**Launch → Doctor → 驱动 1 条核心路径 → 核对证据 → Cleanup → 确认证据仍在且 `git status` 干净**。没真跑通的验证指南只是草稿，不得交付。

---

## 3. Orca 式分层演化与代码棘轮（成长期 → 成熟期）

项目变大后，严禁把所有新规矩不断往根 `AGENTS.md` 塞。按 Orca 的渐进展开 + 棘轮机制演进：

1. **永远守住根 `AGENTS.md` < 4KB**：
   - 某个跨模块主题坑多（如跨平台、测试反模式、Git 流程、UI 验收打分卡 `ux-review-rubric.md`），拆成 2–4KB 专题文档放到 `docs/agents-md-refs/` 或 `docs/styleguide/`，根文件只加 1 行链接并注明**“触及该主题时才读”**；
   - 某个核心代码目录老被 AI 改坏（如 `store/`、`daemon/`、`tests/`），就在该目录下就近放 1 页**局部 `AGENTS.md`**，直接贴标准代码范例。
2. **首踩记 1 行，二踩转代码棘轮并删文字**：
   - 同类坑第 1 次出现 → 在根/局部 `AGENTS.md` 补 1 行短规则；
   - 同类坑第 2 次出现 → 升级为自动化 **棘轮（Ratchet：旧债记基线，只许减绝不许增）** 放进 `check:changed` 和 CI，**随后把 `AGENTS.md` 里对应的口头提醒删掉**。
3. **高频防腐化/防冗余棘轮清单（按需引入，不 Day-1 全上）**：
   - `knip`：自动抓死文件、未使用导出与僵尸依赖；
   - `jscpd`：自动抓跨文件复制粘贴块，根治重复造轮子；
   - `oxlint` / `eslint` / `ast-grep`：限制单文件行数、禁止新建模糊垃圾桶模块名（如 `utils.ts` / `helpers.ts`）、锁死跨层导入边界；
   - 反向失败单测与性能操作数契约（数 I/O、查询或渲染次数，而非比脆弱耗时）。
4. **定期清理过期草稿**：已合入上线的临时计划与调查记录及时删除，确保仓库文档始终短小锋利。
