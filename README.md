# orca-flow

> **T0–T4 统一任务路由 × Jinjing（Orca）的并发吞吐 × Poteto 的质量前移** — 一套跨项目、跨工作区通用的本机 Orca 多模型开发 Skill 与调度脚本。

解决多 Agent 开发中最常见的两类效率陷阱：**① 机械一刀切（改个 README 或小需求也新建 Worktree 起第二模型传话，或合入秒删导致验收微调断上下文）；② 串行空等（跨模型串行互审 + 本地反复跑全量测试 + 按编号单线推 PR）**。在不丢跨模型纠偏、不降质量底线的前提下，把不同体量的任务都压到最顺手的节奏。

---

## 整体架构

![orca-flow 整体架构](./assets/architecture.svg)

## 分级路由与质量前移

![orca-flow 分级调度](./assets/tracks.svg)

---

## 核心设计要点

### 1. 按任务类型做 T0–T4 统一路由，拒绝机械一刀切
- **T0 · 纯文档/宣发（0 Worktree · 0 第二模型）**：纯 Markdown 改动且已定稿，由主 Bot 在系统临时目录浅克隆秒改直推/开 PR，推完即删临时目录，消除二传手失真。
- **T1 · 小需求 / 通道 A（常驻 `小需求` 树复用）**：单点小功能、小 Bug、文案/配置微调，不反复新建/删除 Worktree；**固定复用项目常驻 `小需求` Worktree，每次派发经 `flow.py --fast` 起全新 Session**（上下文 100% 干净）并从最新 `origin/main` 切独立 `small/*` 短分支，合入后清短分支、永不删树。
- **T2 · 常规功能与并行 / 通道 B（~80%）**：自动新开顶层 Worktree（严控本机并发 ≤3 轨），单 Worker 端到端写完并自证。小 PR（≤8 文件）主控直接跨模型审 Diff（0 冷启动）；中等 PR 推 **Draft PR 触发云端 CI 的同一秒，并发启动跨模型轻量只读 Diff 审**（严禁审稿人重跑全套测试）。
- **T3 · 高危 / 0→1 / 共享契约 / 通道 C（~20%）**：涉及迁移、权限、并发核心、多人共享碰撞区或重大架构分歧时，先落 1 页 Spec（拿不准就开双模型赛马出成品对比），开发自证后由 Opus 做唯一 1 层高危探针总审（额度耗尽切 Astra `xhigh`）。
- **T4 · 只读/巡检/分诊（0 Worktree）**：早间巡检、每周体检、根因定位与协作单分诊由主 Bot 直接只读完成。

### 2. Worktree 生命周期分层：手动树永久保护，自动树留 24h 冷静期再清
- **手动建的树永久不删**：`main`、常驻 `小需求` 树以及人手动开的探索/专题 Worktree 永远受保护，Bot 绝不自动删除。
- **自动开的树不搞“合入秒删”**：PR 刚合入的当天恰恰是验收微调的最高频窗口，秒删会让原 Worker 热上下文立刻断掉。**Bot 自动新开的 T2/T3 临时树在 PR 合入 `main` 后默认保留 24 小时冷静期**；**满 24 小时后**（或达 3 轨并发上限需腾位时），确认 PR 已 `MERGED`、工作区 100% 干净且无活跃终端，再由早间巡检/收口自动清理。

### 3. 质量前移，靠 1 秒棘轮而不是堆叠 Review
- **先删后加**：写前查唯一权威源与既有组件，先清死代码再加实现，避免重复造轮子。
- **当场交 Proof**：修 Bug 必先复现写红测再变绿，本地只验增量、全仓回归卸载给云端并行 CI。
- **踩坑转棘轮（Ratchet）**：Review 每次抓到共性真坑，优先补成仓库里 1 秒可跑的自动检查/单测，下次写前自动拦死，不再靠大模型重复审。

### 4. 主 Bot 管汇总分发，重议题分 Chat，Worker 专注施工
- **设计 / 前端 Bot**（有状态）：不直接改源码，专门沉淀设计风格、审美偏好与视觉踩坑点，每次出 2–3 套 HTML 方案对比并反哺 `DESIGN.md`。
- **研发 Bot**（有状态）：专职早间巡检、工单汇总、**T0–T4 路由分发**与盯 CI 收口（重讨论按主题开独立 Chat，不污染主会话），内嵌 `orca-flow` 调度前后端 Worker，并与设计 Bot **点对点直连**。
- **不硬加“总体调度 Bot”**：业务优先级由人拍板，工程执行层两点直连最稳，避免多一层纯传话中间层导致上下文失真。

---

## 模型与角色路由

| 派工键 | 默认模型与档位 | 可选档位 | 职责 |
| :--- | :--- | :--- | :--- |
| `lead` | Antigravity · Gemini 4 Neon `high` / `xhigh` | — | 巡检分诊、判 T0–T4 路由、拆小 PR、直审小 Diff、裁决与沉淀棘轮 |
| `fullstack` | Codex · GPT-6.3-Astra `high` | `--fast` / `--escalate` | T1 小需求与中小全栈单 Worker 端到端交付 |
| `backend` | Codex · GPT-6.3-Astra `high` | `--fast` / `--escalate` | 服务端、核心逻辑、迁移、脚本与测试 |
| `frontend` | Antigravity · Gemini 4 Neon `high` | `--fast` / `--escalate` | 前端页面、组件、视觉交互与样式 |
| `review-backend` | Antigravity · Gemini 4 Neon `high` | `--fast` / `--escalate` | 通道 B 跨厂商只读轻量 Diff 审（与云端 CI 并行） |
| `review-frontend` | Codex · GPT-6.3-Astra `high` | `--fast` / `--escalate` | 通道 B 跨厂商只读轻量 Diff 审（与云端 CI 并行） |
| `plan` / `final` | Antigravity · Claude Opus 5.5 `high` | `--opus-exhausted` → Astra `xhigh` | 仅通道 C 的 0→1 挑刺/赛马裁判与唯一高危总审 |

---

## 快速使用

```powershell
# 1. 环境与模型目录自检（首次或排障时运行）
python -X utf8 -B scripts/flow.py check

# 2. T1 小需求：复用常驻「小需求」Worktree 起全新 Session（先验净验空，开工切 small/* 短分支）
python -X utf8 -B scripts/flow.py worker fullstack --run <runId> --tier standard --scope small-fix --fast `
  --worktree "id:<smallWorktreeId>" --spec-file <spec.md> --launch

# 3. T2/T3 大任务或并行轨：自动新开顶层 Worktree（合入 main 满 24h 且干净后自动清理）
python -X utf8 -B scripts/flow.py worker backend --run <runId> --tier standard --scope feat-x `
  --repo name:<repoName> --worktree new-top-level --name feat-x --base-branch origin/main `
  --spec-file <spec.md> --launch

# 4. 中等 PR：推 Draft PR 跑云端 CI 的同时，并发启动跨模型轻量 Diff 审
python -X utf8 -B scripts/flow.py worker review-backend --run <runId> --tier standard --scope feat-x --fast `
  --worktree "id:<worktreeId>" --spec-file <review.md> --launch
```

---

## 目录结构

- `SKILL.md` — T0–T4 统一任务路由、轻装调度层、跨模型映射与 Worktree 清理铁律
- `scripts/flow.py` — 角色模型路由、常驻树复用/跨仓并发启动、单层审互斥与 2 轮硬熔断
- `references/` — 按需加载卡片（`worker-rules.md`、`dispatch.md`、`review-and-ship.md`、`project-bootstrap.md`）
- `assets/` — README 架构与分级调度矢量图（`architecture.svg`、`tracks.svg`）
- `agents/openai.yaml` — 技能元信息与默认提示词

> 版本快照：`v1.0`（初始原版三通道）· `v2.0`（Jinjing 并发吞吐 × Poteto 质量前移重构版）· `v2.1`（T0–T4 统一任务路由 · 常驻小需求 Worktree 复用 · 自动临时树 24h 冷静期清理）
