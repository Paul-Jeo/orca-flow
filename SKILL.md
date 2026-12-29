---
name: orca-flow
description: 在本机 Orca 中执行跨项目通用的全旗舰多模型开发流程（v2.1 统一路由实战版）。用户说“按 Orca 流程”“多模型开发”“主规划模式”，或在 Orca 主控/研发 Bot 中提出新项目搭建、功能开发、Bug 排障、架构重构或双方案赛马时使用。以 T0–T4 统一任务路由串联「常驻小需求 Worktree 复用」「多轨自动临时 Worktree 并发 + 24h 冷静期自动清理（手动树永不删）」与 Poteto 的信任金字塔、当场红绿自证、跨模型轻量实证审及秒级棘轮。普通技术咨询、单纯查看设置、独立 Worker 任务不触发派工。
---

# Orca 多模型开发（v2.2）

跨项目、跨工作区通用的全旗舰多模型开发流程，仅在当前工作区和本次需求范围内生效。严格保留用户指定的范围、只读限制和 Git 授权边界。工作语言默认中文。

## 核心原则（T0–T4 分级路由 × Jinjing 吞吐 × Poteto 质量）

- **按任务类型分层落树，绝不搞一刀切**：
  - **主 Bot 定位**：专职巡检、工单汇总、T0–T4 路由分发、盯 CI 与合入收口（具体重议题按主题开独立 Chat，不把主会话聊脏）；
  - **纯文档/宣发（T0）**：主会话直接用临时目录快办，**0 Worktree、0 第二模型**；
  - **单点小需求（T1 · 通道 A）**：复用项目常驻 `小需求` Worktree，每次派发起**全新 Session** + 从最新 `origin/main` 切独立短分支，既免除反复建删树与重装依赖的摩擦，又保证上下文 100% 干净；
  - **常规/并行/高危（T2/T3 · 通道 B/C）**：按依赖图（DAG）拆互不撞文件的小 PR（尽量 ≤10–15 文件），自动新开顶层 Worktree 并行推进（本机严控 ≤3 轨）；**PR 合入 `main` 后保留 24 小时冷静期**（方便当天验收原树热续聊微调），**满 24 小时且工作区干净无终端后自动清理**；**所有人工手动建的 Worktree 永久受保护、绝不自动删**。
- **纵着压薄（单 Worker 端到端）**：常规改动默认 **1 个 Worker 一次写完 + 当场红绿自证 + 3 秒本地快检 + 获授权直接开 Draft/Ready PR**，砍掉专门的 `ship` Worker，中小全栈不硬拆“后端完再干等前端”串行。
- **质量前移 + 跨模型审不串行干等**：全仓回归统一交云端并行 CI（严禁本机或审查员盲跑耗时全仓 `npm test`）；跨模型 Review 保留不丢，但改为**轻量只读 Diff 审（与 Draft PR 云端 CI 并行重叠）**；每次踩坑沉淀成仓库 1 秒自动棘轮，杜绝下次重复靠大模型审。

## 先核对角色与就绪

- 收到 Orca Task/Dispatch、已有 Worker 身份或被派来阅读审查材料时，只执行原任务并向原总控回报。**禁止递归启动主控或任何新 Worker**。
- 从快捷命令进入或只问是否就绪时，仅运行 `flow.py check` 回答就绪状态，不动代码与派工；**常规开发会话内无需每次派单重复跑 `check / doctor / preview`**，异常排障时再跑。
- 推荐主控为本机 **Antigravity · Gemini 4 Neon（常规 `High`，复杂重构 `Extra high` / `xhigh`）**，兼容其他旗舰主控，全程保持单一总控。用户只要方案时仅产出方案，不动代码和 Git。

```powershell
$flow = Join-Path $HOME '.agents\skills\orca-flow\scripts\flow.py'
python -X utf8 -B $flow check
```

## 统一任务路由与轻装调度层（T0–T4 · 永远最多 1 层审）

开工先读项目根 `AGENTS.md` / `SPEC.md` 及触及目录的局部 `AGENTS.md`，动手前先亮 **3 行调度卡片**：

```text
- 路由与通道：T0（直办）/ T1（通道 A · 常驻小需求树）/ T2（通道 B · 自动新树）/ T3（通道 C · 高危新树）/ T4（只读）
- 理由：一句话说明触及范围、是否命中高危红线，以及是否拆小 PR 并行
- 拟启动角色：列出真正会启动的角色与档位（默认最少）
```

全流程思考强度封顶 `Extra high` / `xhigh`，简单配置/脚本/单点改支持 `--fast`（`medium`）：

| 路由 / 通道 | 适用范围 | Worktree 落点与清理 | 核心路径（均须先查复用、先删后加；Bug 必先复现写红测） |
| --- | --- | --- | --- |
| **T0 · 纯文档/宣发直办**<br>（0 Worktree · 0 第二模型） | 纯 Markdown/文档（如 `README.md`、`docs/*.md`），零代码/配置/测试改动且已定稿 | 系统临时目录（`$env:TEMP`）浅克隆；**推完即删临时目录** | 主控/Bot 当场改完并自检相对链接与编码 → 无保护仓直推，受保护仓开 Ready PR 过 CI 合入 |
| **T1 · 小需求 / 通道 A**<br>（0 独立审 · 0 Opus） | 单模块明确小功能、单点 Bug、文案/配置/单测微调、删孤立代码；无高危红线，单模块 ≤5 文件且无需并行 | **固定复用项目常驻 `小需求` Worktree**（若正忙/脏则排队或升格 T2）；**永不删该树，只清用完的 `small/*` 短分支** | 派前检忙验净 → `flow.py --tier standard --fast --worktree <小需求>` 起**全新 Session** → 先 `git fetch origin` 从 `origin/main` 切独立短分支 `small/<短名>` → 写完 + 红绿自证 + 3s 快检 + `deslop` → 主控直审 Diff 后开 Ready PR 交云端 CI（若人在电脑前也可直接进项目 Worktree 主会话直做） |
| **T2 · 常规并行 / 通道 B**<br>（`--tier standard`，默认 1 轮轻量审 · 0 Opus） | 常规功能、前后端中小全栈、跨模块改造或同时推 2–3 条线并发（单 PR 尽量 ≤10–15 文件） | **自动新开顶层 Worktree**（本机严控并发 ≤3 轨）；PR 合入 `main` 后**留 24h 冷静期**，满 24h 且干净无终端自动清理 | 主控锁 `Intent` 与边界 → 派单 Worker（`fullstack` / `backend` / `frontend`，简单活加 `--fast`）端到端写完 + 红绿自证 + 3s 快检 + `deslop` →<br>• **小 PR（≤8 文件且清晰）**：主控（Neon）直接审 Worker（Astra）的 Diff 与自证（天然跨模型，0 冷启动），获授权即开 Ready PR 交云端 CI；<br>• **中等复杂 PR**：先推 **Draft PR** 立刻起云端并行 CI，**同一秒并发启动** 1 次跨模型轻量 Diff 审（Astra ↔ Neon，**严禁复跑全套测试**）→ 两边过线转 Ready 自动合入；小返工原 Worker 补修、主控直验 Diff 收口 |
| **T3 · 高危单层 / 通道 C**<br>（`--tier full`，唯一 1 层 `final` 总审 + 按需赛马） | 命中任一硬红线：① 数据库/存储迁移；② 认证/权限/外发安全边界；③ 并发/事务/核心数据不变量；④ 多人共享碰撞区/冻结红线；⑤ 0→1 架构或重大路线分歧 | **自动新开顶层 Worktree**（重大取舍可开 2 棵 `new-child` 赛马，输家立清）；赢家 PR 合入 `main` 后**留 24h 冷静期**，满 24h 且干净无终端自动清理 | 主控落 **1 页 `SPEC.md` + 2 套结构草图**；仅 0→1 或重大取舍时喂 1 次只读 `plan` 挑刺，拿不准或用户点名时双树赛马（`Neon` vs `Astra` 并行出可运行成品对比）→ 开发端到端过定向自证与 `deslop` → 派 1 次独立 `final`（Opus / 兜底 Astra `xhigh`）**仅对高危路径做定向探针审（禁复跑无关全仓）** → 默认 1 轮收敛，小返工主控直验 Diff 收口后开 Ready PR 交云端 CI |
| **T4 · 只读/巡检/分诊** | 早间巡检、每周体检、纯排障定位、方案探讨、他人协作单只读分诊 | **0 Worktree** | 主控/Bot 直接只读完成，输出简报、提案或调度卡，绝不动代码 |

## 模型、强度与跨厂商映射

| 派工键 | 默认模型与强度 | 可选档位 | 职责说明 |
| --- | --- | --- | --- |
| `lead`（主控） | Antigravity · Gemini 4 Neon `High` / `Extra high` | — | 巡检分诊、判 T0–T4 路由、拆小 PR、直审小 Diff、裁决与沉淀棘轮 |
| `fullstack` | Codex · GPT-6.3-Astra `High` | `--fast` (`medium`) / `--escalate` (`xhigh`) | 中小全栈与 T1 小需求单 Worker 端到端交付（含自证与获授权直开 PR） |
| `backend` | Codex · GPT-6.3-Astra `High` | `--fast` (`medium`) / `--escalate` (`xhigh`) | 服务端、核心逻辑、迁移、脚本/CI 与测试 |
| `frontend` | Antigravity · Gemini 4 Neon `High` | `--fast` (`medium`) / `--escalate` (`xhigh`) | 前端页面、组件、视觉交互与样式 |
| `review-backend` | Antigravity · Gemini 4 Neon `High` | `--fast` (`medium`) / `--escalate` (`xhigh`) | 通道 B 跨厂商只读轻量 Diff 审后端/全栈（禁复跑全套，常与 Draft PR CI 并行） |
| `review-frontend` | Codex · GPT-6.3-Astra `High` | `--fast` (`medium`) / `--escalate` (`xhigh`) | 通道 B 跨厂商只读轻量 Diff 审前端（禁复跑全套，常与 Draft PR CI 并行） |
| `plan`（按需） | Antigravity · Claude Opus 5.5 `High` | `--opus-exhausted` → Astra `xhigh` | 仅通道 C 的 0→1 一页纸挑刺或赛马裁判，非必走 |
| `final`（高危） | Antigravity · Claude Opus 5.5 `High`（新会话） | `--opus-exhausted` → Astra `xhigh` | 通道 C 唯一单层总审；兜底切 Astra 保持与 Neon 主控跨厂商独立 |

- **Opus 5.5 精准刀刃与兜底**：仅在通道 C 高危红线、用户点名或主力 `xhigh` 连败 2 次时启用；额度耗尽加 `--opus-exhausted` 切兜底模型（默认 `GPT-6.3-Astra / xhigh`）。
- **用户自定义模型与 Git 平台（外置 `.env`）**：上述模型映射与 Git/CI 平台均支持在 `~/.config/orca-flow/config.env` 覆盖（模板见 [config.env.example](config.env.example)，优先级：`系统环境变量 > ~/.config/orca-flow/config.env > Skill 目录 config.env > 内置默认`），支持单模型 / 双模型 / 多模型与 `github` / `gitea` / `gitlab` / `local`。

## 按需读取卡片（触及对应阶段时才读）

- **首次初始化、模型重配与 Gitea/CI 适配**：[对话式引导配置手册](references/setup-guide.md) — 用户要求配置模型、适配自建 Gitea/GitLab 或补齐最小 CI 模板时读取。

- **子 Worker 公共底线**：[Worker 公共底线](references/worker-rules.md) — `flow.py` 自动注入任务书头部，主控无需手抄。
- **派工、常驻树复用、赛马与恢复**：[本机派工和恢复](references/dispatch.md) — 进入 T1–T3 派工、常驻 `小需求` 树防呆、24h 冷静期清理、双 Worktree 赛马或返工恢复时读取。
- **复用自清、轻量跨模型审与发布闭环**：[代码洁净、单层实证审查与发布闭环](references/review-and-ship.md) — 进入 `deslop`、Draft PR + 跨模型并发审、`Accept/Drop` 裁决、棘轮沉淀与发布时读取。
- **建仓、实跑验证与项目演化**：[新项目 Spec-First 起手、实跑验证与 Orca 式演化标准](references/project-bootstrap.md) — 新开仓库、整顿卫生、建 `orca.yaml` / `check:changed` 或引入棘轮时读取。

## 推进与交付红线

- **原生回传、不轮询、不盲推**：等待 Worker 或 CI 时交还控制权（挂 `watch-pr` 盯单）；默认仅改本地，严禁 `git add .`、`--no-verify` 或越权推送/合并/上线。
- **Worktree 清理分层铁律**：**用户手动创建的所有 Worktree（含 `main` 与常驻 `小需求` 树）永久受保护、绝不自动删除**；仅限主控/Bot 自动新开的 T2/T3 临时树，在 PR 合入 `main` **满 24 小时**、工作区 100% 干净且无活跃终端后自动清理（达 3 轨并发上限需腾位时优先清理最老的满 24h 干净树）。
- **硬熔断**：`flow.py` 代码级锁死单层审互斥与轮次上限（默认 1 轮收敛，代码硬封顶 2 轮）；触顶未收敛、遇权限/服务阻塞或架构被推翻时立即标 `BLOCKED` 交用户拍板。
- **沉淀飞轮**：跨模型审或线上每次抓到共性真坑，优先补 1 条 1 秒自动棘轮/单测进仓库，不再靠堆叠审批流程防错。
- **中文交付清单**：路由级别（T0–T4）、改动摘要、验证版本、实跑与交云端 CI 项、跨模型审查裁决（Accept/Drop）、PR/CI 状态、Worktree 留存/清理状态与剩余风险。
