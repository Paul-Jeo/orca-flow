# orca-flow

> **Jinjing（Orca）的并发吞吐 × Poteto 的质量前移** — 一套跨项目、跨工作区通用的本机 Orca 多模型开发 Skill 与调度脚本。

解决多 Agent 开发中最常见的性能陷阱：**跨模型串行互审 + 本地反复跑全量测试 + 按编号单线推 PR**。在不丢跨模型纠偏、不降质量底线的前提下，把单 PR 交付压缩回分钟级。

---

## 整体架构

![orca-flow 整体架构](./assets/architecture.svg)

## 三通道调度与质量前移

![orca-flow 三通道调度](./assets/tracks.svg)

---

## 核心设计要点

### 1. 按风险分三通道，跨模型 Review 变轻、变并行
- **通道 A · 简单活**（0 独立审 · 0 Opus）：轻档位（`--fast`）直做 → 本地只跑改动模块的红绿自证与 3 秒快检 → 主控审 Diff → 全仓回归交给云端异步 CI。
- **通道 B · 常规活（~80%）**：单 Worker 端到端写完并自证。小 PR（≤8 文件）由主控直接跨模型审 Diff（0 冷启动）；中等 PR 推 **Draft PR 触发云端 CI 的同一秒，并发启动跨模型轻量只读 Diff 审**（严禁审稿人重跑全套测试）。
- **通道 C · 高危 / 0→1（~20%）**：涉及迁移、权限、并发核心或重大架构分歧时，先落 1 页 Spec（拿不准就开双模型赛马出成品对比），开发自证后由 Opus 做唯一 1 层高危探针总审（额度耗尽切 Astra `xhigh`）。

### 2. 质量前移，靠 1 秒棘轮而不是堆叠 Review
- **先删后加**：写前查唯一权威源与既有组件，先清死代码再加实现，避免重复造轮子。
- **当场交 Proof**：修 Bug 必先复现写红测再变绿，本地只验增量、全仓回归卸载给云端并行 CI。
- **踩坑转棘轮（Ratchet）**：Review 每次抓到共性真坑，优先补成仓库里 1 秒可跑的自动检查/单测，下次写前自动拦死，不再靠大模型重复审。

### 3. 按依赖拆小 PR 多轨并发，拒绝单线排队
- 如果只是让 Bot 顺着编号一个接一个推 PR，根本吃不到 Worktree 的并发红利。
- 开工前先按**触及目录与共享文件**理清依赖（DAG），把互不撞文件的独立域拆成 2–3 条并行 Worktree 轨道同时推进；公共尾部文件（如迁移脚本、路由注册表）在合入出口统一 `rebase` 守门，合完即清 Worktree。

### 4. Bot 管长期沉淀，Worker 用完即焚，不加中间传话层
- **设计 / 前端 Bot**（有状态）：不直接改源码，专门沉淀设计风格、审美偏好与视觉踩坑点，每次出 2–3 套 HTML 方案对比并反哺 `DESIGN.md`。
- **研发 Bot**（有状态）：管工程规范与仓库卫生，直接内嵌 `orca-flow` 调度前后端 Worker，并与设计 Bot **点对点直连**。
- **不硬加“总体调度 Bot”**：业务优先级由人拍板，工程执行层两点直连最稳，避免多一层纯传话中间层导致上下文失真。

---

## 模型与角色路由

| 派工键 | 默认模型与档位 | 可选档位 | 职责 |
| :--- | :--- | :--- | :--- |
| `lead` | Antigravity · Gemini 4 Neon `xhigh` | — | 拆小 PR 并行轨、直审小 Diff、裁决与沉淀棘轮 |
| `fullstack` | Codex · GPT-6.3-Astra `high` | `--fast` / `--escalate` | 中小全栈单 Worker 端到端交付 |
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

# 2. 跨仓拉起独立顶层 Worktree 并发轨道（支持绑定 Bot --item）
python -X utf8 -B scripts/flow.py worker backend --run <runId> --tier standard --scope feat-x `
  --repo name:<repoName> --worktree new-top-level --name feat-x --base-branch origin/main `
  --spec-file <spec.md> --launch

# 3. 中等 PR：推 Draft PR 跑云端 CI 的同时，并发启动跨模型轻量 Diff 审
python -X utf8 -B scripts/flow.py worker review-backend --run <runId> --tier standard --scope feat-x --fast `
  --worktree id:<worktreeId> --spec-file <review.md> --launch
```

---

## 目录结构

- `SKILL.md` — 主控三通道轻装调度层、跨模型路由与红线
- `scripts/flow.py` — 角色模型路由、跨仓并发启动、单层审互斥与 2 轮硬熔断
- `references/` — 按需加载卡片（`worker-rules.md`、`dispatch.md`、`review-and-ship.md`、`project-bootstrap.md`）
- `assets/` — README 架构与三通道矢量图（`architecture.svg`、`tracks.svg`）
- `agents/openai.yaml` — 技能元信息与默认提示词

> 版本快照：`v1.0`（初始原版三通道）· `v2.0`（Jinjing 并发吞吐 × Poteto 质量前移重构版）
