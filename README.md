# orca-flow

> **用梁津晶（Jinjing / Orca）的思路跑吞吐，用 Poteto（Lauren Tan）的思路守质量。**
>
> 一套跨项目、跨工作区通用的本机 Orca 多模型开发技能与调度脚本（`SKILL.md` + 按需参考卡片 + `scripts/flow.py`）。

---

## 为什么做 `orca-flow v2`

多 Agent 开发最容易掉进一个坑：**把多模型编排做成“五六段串行审批链”**（需求拆完 → 后端写 → 跑全仓测试 → 串行等前端 → 开 30 分钟大模型审查 R1 → 返工 → 再开 R2 → 再另起专门发布 Worker → 等串行 CI）。结果 70% 的时间都花在冷启动、重复跑测试和来回交接上。

`orca-flow v2` 通过把 **梁津晶（Jinjing / Orca）** 与 **Poteto（Lauren Tan）** 两位工程师的核心思想做**互补融合**，在**不丢跨模型 Review、不丢按需双方案赛马、不降质量底线**的前提下，把单 PR 交付压缩回分钟级。

---

## 思想来源：我们融合了 Jinjing 和 Poteto 的哪些核心思想

| 思想来源 | 解决的核心问题 | 我们吸收并落地的核心机制 |
| :--- | :--- | :--- |
| **梁津晶（Jinjing / Orca）**<br>ADE / Worktree / 异步 Bot | **人盯着单窗口干等，吞吐被人类带宽卡死** | 1. **小 PR 横向并发**：大需求拆成互不撞文件的独立小 PR（尽量 ≤10–15 文件），在多棵独立 Worktree 同时推进；PR 推出去挂 CI 后不等合并就开下一个。<br>2. **单树纵向压薄**：常规改动由 1 个 Worker（`fullstack` / `backend` / `frontend`）端到端完成编码、自证与开 PR，砍掉专门 `ship` Worker 和中小活前后端串行。<br>3. **异构搭档 + 并行审**：保留跨厂商模型互补，但让跨模型轻量 Diff 审与云端并行 CI 同步跑，消除串行干等。<br>4. **异步 Bot 与环境沉淀**：用 `orca.yaml` 秒级复用 Worktree 依赖，Bot 后台盯 PR/CI 与巡检，只在 `Needs you` 关键卡点叫人。 |
| **Poteto（Lauren Tan）**<br>Trust Pyramid / `pstack` / `Noodle` | **AI 产能越高，越不能靠慢且贵的 Review 兜底** | 1. **信任金字塔（质量前移）**：按 ROI 从高到低投入——架构与边界封死 → 秒级静态 Lint/棘轮 → 写代码当场自证 → 极薄文字规则 → **Review 放最底层**。<br>2. **先删后加（Subtract Before You Add）**：写前查唯一权威源、先清死代码再加新实现，杜绝重复造轮子。<br>3. **当场交 Proof（红绿自证）**：修 Bug 必先复现写红测再变绿，把验证责任留在写代码那一轮，不甩锅给审查员。<br>4. **踩坑转 1 秒棘轮**：同类坑第 1 次记 1 行规则，第 2 次直接升格为仓库 1 秒自动校验/单测并删掉啰嗦文字，永不再靠大模型审第二次。 |

---

## 核心逻辑图

### 1. 思想融合与四层防线（各司其职，绝不重复干活）

```mermaid
flowchart TB
    subgraph JJ["梁津晶（Jinjing / Orca）· 管吞吐与速度"]
        J1["小 PR 拆解 · 多 Worktree 横向并发"]
        J2["单树压薄 · 1 个 Worker 端到端直开 PR"]
        J3["异步 Bot 盯单 + orca.yaml 秒级复用依赖"]
    end

    subgraph PT["Poteto（Lauren Tan）· 管前置质量"]
        P1["先删后加 · 唯一权威源与强边界"]
        P2["当场交 Proof · 红绿复现自证"]
        P3["信任金字塔 · 踩坑沉成 1 秒代码棘轮"]
    end

    JJ --> CORE["orca-flow v2 · 四层防线与沉淀闭环"]
    PT --> CORE

    CORE --> L1["L1 秒级静态与棘轮 (~3s)｜类型 / Lint / 边界与设计棘轮"]
    L1 --> L2["L2 当场红绿自证 (~10–30s)｜check:changed + 改动模块红绿单测"]
    L2 --> L3["L3 云端并行 CI (全仓唯一兜底)｜全仓 / 冻结 / 浏览器 / 跨平台"]
    L2 --> L4["L4 分级跨模型 Review (与 CI 并行)｜只审 Diff 与边界，禁复跑全套"]

    L3 --> MERGE["全绿自动合入 main"]
    L4 --> MERGE
    L4 -. "抓到共性真坑" .-> FLYWHEEL["Bot 沉淀飞轮｜补 1 条 1 秒自动棘轮进仓库"]
    FLYWHEEL -. "下次 0 秒拦死" .-> L1
```

### 2. 三通道调度、跨模型并行审与按需赛马流转

```mermaid
flowchart LR
    REQ["新需求 / Bug"] --> TRIAGE["主控快读边界 · 拆小 PR · 亮 3 行调度卡"]

    TRIAGE -->|"简单小改 / 单点 Bug"| A["通道 A 直做快车道｜开树直聊或主控原地直做"]
    A --> A2["3s 快检 + deslop + 扫 Diff"] --> PR_READY["Ready PR → 云端并行 CI 自动合入"]

    TRIAGE -->|"常规功能 / 中小全栈 (~80%)"| B["通道 B 轻装跨模型｜单 Worker 端到端 (简单活 --fast)"]
    B --> B_SPLIT{"改动复杂度"}
    B_SPLIT -->|"小 PR (<=8 文件且清晰)"| B1["Neon 主控直审 Astra Diff｜天然跨模型 · 0 冷启动"] --> PR_READY
    B_SPLIT -->|"中等复杂 / 状态机"| B2["先推 Draft PR 触发云端并行 CI"]
    B2 --> B_CI["云端并行 CI 跑全仓"]
    B2 --> B_REV["同秒并发：跨模型只读轻量 Diff 审 (Astra ↔ Neon · 禁复跑全套)"]
    B_CI --> B_JOIN["双线过线 → gh pr ready"]
    B_REV --> B_JOIN
    B_JOIN --> PR_READY

    TRIAGE -->|"DB 迁移 / 安全权限 / 并发 / 0→1 (~20%)"| C["通道 C 高危重装｜1 页 SPEC + 2 套结构草图"]
    C --> C_RACE{"重大分歧或点名赛马"}
    C_RACE -->|"是"| RACE["按需双方案赛马｜2 棵 Worktree：Neon vs Astra 出成品选赢家"] --> C_DEV
    C_RACE -->|"否"| C_DEV["开发实现 + 红绿自证 + deslop"]
    C_DEV --> C_FINAL["唯一 1 层 final 跨厂商定向探针审 (Opus / Astra xhigh · 默认 1 轮)"]
    C_FINAL -->|"小修由主控直验 Diff"| PR_READY
```

---

## 角色与跨模型路由速查

| 派工键 | 默认模型与强度 | 可选档位 | 定位 |
| :--- | :--- | :--- | :--- |
| `lead`（主控） | Antigravity · Gemini 4 Neon `High` / `Extra high` | — | 快读边界、拆小 PR、亮调度卡、直审小 Diff、裁决与沉淀棘轮 |
| `fullstack` | Codex · GPT-6.3-Astra `High` | `--fast` (`medium`) / `--escalate` (`xhigh`) | 中小全栈单 Worker 端到端交付（写完自证并获授权直开 PR） |
| `backend` | Codex · GPT-6.3-Astra `High` | `--fast` (`medium`) / `--escalate` (`xhigh`) | 服务端、核心逻辑、迁移、脚本/CI 与测试 |
| `frontend` | Antigravity · Gemini 4 Neon `High` | `--fast` (`medium`) / `--escalate` (`xhigh`) | 前端页面、组件、交互与样式 |
| `review-backend` | Antigravity · Gemini 4 Neon `High` | `--fast` (`medium`) / `--escalate` (`xhigh`) | 通道 B 跨厂商只读轻量 Diff 审后端/全栈（禁复跑全套） |
| `review-frontend` | Codex · GPT-6.3-Astra `High` | `--fast` (`medium`) / `--escalate` (`xhigh`) | 通道 B 跨厂商只读轻量 Diff 审前端（禁复跑全套） |
| `plan`（按需） | Antigravity · Claude Opus 5.5 `High` | `--opus-exhausted` → Astra `xhigh` | 仅通道 C 的 0→1 一页纸挑刺或赛马裁判 |
| `final`（高危） | Antigravity · Claude Opus 5.5 `High` | `--opus-exhausted` → Astra `xhigh` | 通道 C 唯一单层高危定向探针总审（与 Neon 主控跨厂商） |

---

## 目录结构

- `SKILL.md`：主控轻装三通道调度层、跨模型路由与交付红线
- `agents/openai.yaml`：技能界面元信息与默认提示词
- `references/worker-rules.md`：自动注入每个子 Worker 任务书头部的公共底线
- `references/dispatch.md`：本机极速派工、Draft PR 并发审、双方案赛马、返工与恢复指南
- `references/review-and-ship.md`：写前复用、`deslop`、分级跨模型审查、棘轮沉淀与发布闭环
- `references/project-bootstrap.md`：新项目 Spec-First 起手、实跑验证、Worktree 钩子与棘轮演化
- `scripts/flow.py`：本地 Orca 角色路由（含 `fullstack` / `--fast` / `--escalate`）、单层审互斥与轮次硬封顶守卫

---

## 快速使用

```powershell
# 1. 首次会话或排障时检查环境与模型目录（常规派单无需重复跑）
python -X utf8 -B scripts/flow.py check
python -X utf8 -B scripts/flow.py doctor

# 2. 简单/配置/单点活：--fast（medium）单 Worker 端到端直接启动
python -X utf8 -B scripts/flow.py worker fullstack --run <runId> --tier standard --scope feat-x --fast `
  --worktree new-top-level --repo id:<repoId> --name feat-x --base-branch origin/main `
  --spec-file <spec.md> --launch

# 3. 中等 PR：Draft PR 触发云端 CI 的同时，并发启动跨模型轻量 Diff 审
python -X utf8 -B scripts/flow.py worker review-backend --run <runId> --tier standard --scope feat-x --fast `
  --worktree id:<worktreeId> --spec-file <review.md> --launch
```

## 版本回溯

- `v1.0`：初始三通道原版快照（已打标签，可随时 `git checkout v1.0` 或在 GitHub 对比 `v1.0...v2.0`）
- `v2.0`：融合 Jinjing × Poteto 的小 PR 并发、单 Worker 端到端、`--fast` 轻档位、Draft PR 并行跨模型轻量审与棘轮沉淀版
