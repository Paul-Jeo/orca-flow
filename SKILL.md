---
name: orca-flow
description: 在本机 Orca 中执行跨项目通用的全旗舰多模型开发流程。用户说“按 Orca 流程”“多模型开发”“主规划模式”，或在 Orca 主控会话（推荐 Antigravity · Gemini 4 Neon Extra high/High）中提出新项目搭建、功能开发、Bug 排障、架构重构或双方案赛马时使用。融合 Poteto 的轻装默认调度层、先删后加与实证审查，以及梁津晶的 Orca 原生编排与分层按需展开。普通技术咨询、单纯查看设置、独立 Worker 任务不触发派工。
---

# Orca 多模型开发

跨项目、跨工作区通用的全旗舰多模型开发流程，仅在当前工作区和本次需求范围内生效。严格保留用户指定的范围、只读限制和 Git 授权边界。工作语言默认中文。

## 先核对角色与就绪

- 收到 Orca Task/Dispatch、已有 Worker 身份或被派来阅读审查材料时，只执行原任务并向原总控回报。**禁止递归启动主控或任何新 Worker**。
- 从快捷命令进入或只问是否就绪时，仅运行下面 `check`，回答当前工作区、Orca 就绪状态、推荐主控与是否可执行；无明确开发目标就等需求，不动代码、Git、Run 或派工。
- 推荐主控为本机 **Antigravity · Gemini 4 Neon（界面选 `Extra high`，通道 A 小活选 `High`；CLI 参数对应 `xhigh` / `high`）**，兼容其他旗舰主控，全程保持单一总控。用户只要方案时仅产出方案，不动代码和 Git。

```powershell
$flow = Join-Path $HOME '.agents\skills\orca-flow\scripts\flow.py'
python -X utf8 -B $flow check
```

## 轻装调度层（默认最轻 · 反向举证 · 永远最多 1 层审）

开工先读当前项目的规则文件（根 `AGENTS.md` / `CLAUDE.md` / `STYLEGUIDE.md` 及触及目录的局部 `AGENTS.md`）、目录结构、当前分支与构建/测试命令；若 `references/` 存在与当前仓库同名的补充文件，按需读取。跨独立需求直接在 Orca 左侧开多棵顶层 Worktree 平行推进；单 Worktree 内严守**默认最轻、触红线再升档**，动手前先亮 **3 行调度卡片**：

```text
- 通道：通道 A（直做）/ 通道 B（标准单层）/ 通道 C（高危单层）
- 理由：一句话说明是否命中跨文件/高危红线
- 拟启动角色：列出真正会启动的角色（默认最少）
```

全流程思考强度封顶 `Extra high` / `xhigh`，绝不默认使用超慢的 `ultra/persistent`：

| 通道 | 适用范围 | 核心路径（均须先查复用、先删后加；Bug 必先复现写红测） |
| --- | --- | --- |
| **通道 A · 直做快车道**<br>（~60%，0 Worker · 0 独立审 · 0 Opus） | 单模块明确小改、小功能、单点 Bug、删孤立代码；无高危红线且无需联调 | 主控原地直做 → `check:changed` + 构建 + `deslop` → 主控核验 Diff 与实跑证据直接交付 |
| **通道 B · 标准单层**<br>（~30%，`--tier standard`，最多 1 层跨阵营审 · 0 Opus） | 常规跨多文件功能、前后端联调、改动较大（`200+ 行`）或追根因常规 Bug；无高危红线 | 主控摸清调用链锁 `Intent`/数据结构/状态归属（不搞双规划辩论）→ 按需派单/双端开发 → 完整门禁 + `deslop` → 按需开 1 层跨阵营审（中小清晰改动主控验 Diff 即可） |
| **通道 C · 高危单层重装**<br>（~10%，`--tier full`，唯一 1 层 `Opus 5.5` 总审） | 命中任一硬红线：① 数据库/存储迁移；② 认证/权限/加密等安全边界；③ 并发/事务/核心数据不变量；④ 0→1 建仓、大规模重构或方案重大分歧 | 主控落 **1 页 `SPEC.md` + 2 套结构草图**；仅 0→1 或重大取舍时喂 1 次只读 `plan`（Opus）挑刺，拿不准则开 2 棵 `new-child` Worktree 赛马（`Neon` vs `Astra`）比成品 → 小 PR 过完整门禁 + 实跑 + `deslop` → 直派新会话 `final`（Opus）做唯一一层总审（禁叠加 `review-*`） |

## 模型、强度与跨阵营兜底

| 派工键 | 主选模型与强度 | Opus 耗尽兜底 | 职责说明 |
| --- | --- | --- | --- |
| `lead`（主控） | Antigravity · Gemini 4 Neon `Extra high`（通道 A `High`） | — | 直接对话窗口：快读全库、判通道、亮调度卡、验实跑与收口 |
| `backend` | Codex · GPT-6.3-Astra `High` | 不变 | 服务端、核心逻辑、迁移与测试（难症 `--escalate` 升 `xhigh`） |
| `frontend` | Antigravity · Gemini 4 Neon `High` | 不变 | 前端页面、组件与交互（复杂 `--escalate` 升 `Extra high` / `xhigh`） |
| `review-backend` | Antigravity · Gemini 4 Neon `High` | 不变 | 通道 B 按需跨阵营只读审后端（0 Opus，难症升 `Extra high`） |
| `review-frontend` | Codex · GPT-6.3-Astra `High` | 不变 | 通道 B 按需跨阵营只读审前端（0 Opus，难症升 `xhigh`） |
| `plan`（按需） | Antigravity · Claude Opus 5.5 `High` | Codex · GPT-6.3-Astra `xhigh` | 仅通道 C 的 0→1 架构 1 页纸挑刺或赛马裁判，非必走 |
| `final`（高危） | Antigravity · Claude Opus 5.5 `High`（新会话） | Codex · GPT-6.3-Astra `xhigh`（新会话） | 通道 C 唯一单层总审；兜底切 Astra 保持与 Neon 主控跨厂商独立 |

- **Opus 5.5 精准刀刃与破例**：仅在通道 C 高危红线、用户点名，或主力 `xhigh` 连败 2 次未解时启用。确认额度耗尽或目录不可用时用 `--opus-exhausted` 切 **`GPT-6.3-Astra / xhigh`**（登录失效、网络异常与目录错误须分别诊断）；恢复后新任务回到首选。

## 按需读取卡片（触及对应阶段时才读）

- **子 Worker 公共底线**：[Worker 公共底线](references/worker-rules.md) — `flow.py` 自动注入每个 Worker 任务书头部（不扩栏、禁递归、先查复用、基线旧债不卡任务、可逆决策自决），主控无需手抄。
- **派工、赛马、返工与恢复**：[本机派工和恢复](references/dispatch.md) — 进入通道 B/C 派工、双 Worktree 赛马、返工策略或中断恢复时读取。
- **复用自清、审查与发布闭环**：[代码洁净、单层实证审查与发布闭环](references/review-and-ship.md) — 进入 `deslop` 自清、单层实证审查（`Interrogate`）、`Accept/Drop` 裁决、Commit、PR、CI 或 Auto-merge 时读取。
- **建仓、实跑验证与项目演化**：[新项目 Spec-First 起手、实跑验证与 Orca 式演化标准](references/project-bootstrap.md) — 新开仓库、整顿卫生、生成项目专属实跑验证指南，或为成熟项目引入分层 `AGENTS.md` / `STYLEGUIDE.md` / `knip` & `jscpd` 棘轮时读取。

## 推进与交付红线

- **原生回传、不轮询、不盲推**：等待 Worker 时交还控制权，收到 `worker_done` 不等于验收通过；默认仅改本地，严禁 `git add .`、`--no-verify` 或越权推送/合并/上线。
- **硬熔断**：`flow.py` 代码级锁死单层审互斥与轮次封顶（各审最多 2 次）；触顶未收敛、遇权限/服务阻塞或架构被推翻时立即标 `BLOCKED` 停下交用户拍板。
- **中文交付清单**：所选通道、改动摘要、验证版本、实跑与跳过项、审查裁决（含已接受/已驳回）、PR/CI 状态或未发布原因、剩余风险；未启动角色与未运行检查如实标注。
