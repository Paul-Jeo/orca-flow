# orca-flow

跨项目、跨工作区通用的本机 Orca 多模型开发技能与调度脚本（v2 极速实战版）。融合 **Jinjing（Orca）** 的横向小 PR 并发与单树极轻闭环，以及 **Poteto** 的信任金字塔、当场红绿自证、跨模型轻量实证审与秒级棘轮沉淀。

## v2 核心变化（相对 v1.0）

1. **小 PR 并发 + 单 Worker 端到端**：新增 `fullstack` 角色，常规改动由单 Worker 从编码、红绿自证到获授权直开 PR 一步到位，砍掉专门 `ship` Worker 与中小活前后端串行等待。
2. **跨模型 Review 保留但不拖慢**：简单小 PR 由主控（Neon）直审 Worker（Astra）Diff（0 冷启动）；中等复杂 PR 先推 Draft PR 触发云端并行 CI，同时并发启动 1 次跨模型只读轻量 Diff 审（严禁复跑全套测试），CI 与审查时间重叠。
3. **高危通道 C 保留按需赛马与单层定向探针审**：仅对 DB 迁移、安全权限、核心并发状态机或 0→1 架构分歧启用；赛马在 2 棵隔离 Worktree（Neon vs Astra）并行出可运行成品对比，总审只打高危定向探针，默认 1 轮收敛。
4. **调度提速**：`scripts/flow.py` 新增 `--fast`（`medium` 档位）并去掉每次 `--launch` 前 2 次冗余 CLI 预检（单次启动省 20–30 秒）。
5. **棘轮沉淀飞轮**：跨模型审抓到的共性真坑沉淀为仓库 1 秒自动单测/棘轮，杜绝重复靠大模型审同一个坑。

## 目录结构

- `SKILL.md`：主控轻装三通道调度层（通道 A/B/C）、跨模型路由与交付红线
- `agents/openai.yaml`：技能界面元信息与默认提示词
- `references/worker-rules.md`：自动注入子 Worker 任务书头部的公共底线
- `references/dispatch.md`：本机派工、Draft PR 并发审、双方案赛马、返工与恢复指南
- `references/review-and-ship.md`：复用自清（`deslop`）、轻量跨模型实证审查、棘轮沉淀与发布闭环
- `references/project-bootstrap.md`：新项目 Spec-First 起手、实跑验证、Worktree 钩子与棘轮演化
- `scripts/flow.py`：本地 Orca 角色路由（含 `fullstack` / `--fast` / `--escalate`）、单层审互斥与轮次硬封顶守卫

## 快速自检

```powershell
python -X utf8 -B scripts/flow.py check
python -X utf8 -B scripts/flow.py doctor
```
