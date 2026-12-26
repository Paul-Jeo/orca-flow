# orca-flow

跨项目、跨工作区通用的本机 Orca 多模型开发技能与调度脚本（含 `SKILL.md`、按需参考卡片与 `scripts/flow.py`）。

## 目录结构

- `SKILL.md`：主控轻装三通道调度层（通道 A/B/C）、模型路由与交付红线
- `agents/openai.yaml`：技能界面元信息与默认提示词
- `references/worker-rules.md`：自动注入子 Worker 任务书头部的公共底线
- `references/dispatch.md`：本机派工、单层审查互斥、返工与恢复指南
- `references/review-and-ship.md`：复用自清（`deslop`）、单层实证审查与 Commit/PR/CI 闭环
- `references/project-bootstrap.md`：新项目 Spec-First 起手、实跑验证与 Orca 式演化棘轮
- `scripts/flow.py`：本地 Orca 角色路由、就绪自检、单层审互斥与轮次封顶守卫

## 快速自检

```powershell
python -X utf8 -B scripts/flow.py check
python -X utf8 -B scripts/flow.py doctor
```
