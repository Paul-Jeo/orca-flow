# 本机派工和恢复

## 预检

1. 应用本机 `orca-cli`、`orchestration` 技能，只加载当前二进制对应的指南。使用 Orca 提供的 `ORCA_CLI_COMMAND`，未设置时按指南选定本机 CLI。以下代码适用于本机 Windows PowerShell，所有路径和 Run 按当前任务解析，不能沿用上个工作区的 ID。
2. 运行 `check` 验证本机 Orca 运行时与当前会话就绪，及 `doctor` 核对本工作区的角色目录。推荐主控为 **Antigravity · Gemini 4 Neon（界面选 `Extra high`，通道 A 小活选 `High`；CLI 参数对应 `xhigh` / `high`）**，同时兼容你选用的其他旗舰主控会话。`doctor` 会输出 `opusAvailable` 与 `fallbackReady`（对应 `GPT-6.3-Astra / xhigh` 兜底）；目录表示可选择，不代表有额度。无法读取非必要角色的目录时，仅在当前任务需要该角色前复核。启动后核对回执及实际身份，有偏差就停止依赖该结果的任务。
3. 查看当前 Run。需要派工的新目标使用 `orchestration run-create --environment local --objective "具体目标" --json` 取得 Run ID（通道 A 直做不派 Worker，不建 Run）。中断续做时先查 `run-list`、`run-show`、`task-list`、`worker-list` 与本地记录，所有命令均带 `--environment local`。核实项目、原协调人及活跃任务。已绑定的目标直接继续。`run-use` 只保留选中 Run 的绑定，其他 Run 仍活跃时不要覆盖。仅在确认无人重复协调、不会打断别的任务时按指南恢复，并再次检查 `run-current`。运行中间记录放在 `~/.local/state/orca-flow/实际RunID/`，不把内部材料写入业务项目。
4. 每个 Worker 一份独立的 UTF-8 任务文件，写清目标意图（`Intent`）、基线版本、输入、可改范围、禁区、验收与实测证据格式。审查任务必须给出完整差异所在工作区、可重现基线、机器门禁结果；复审任务必须附上轮主控已接受的 `BLOCKER` 清单并限定仅做增量复核。`flow.py` 会自动把 `references/worker-rules.md`（Worker 公共底线）与角色职责拼到最终任务书头部，主控无需重复手抄公共纪律。读写边界是角色指令，审查前后比对工作区差异。敏感信息、生产凭据和无关历史不传。用户指定本机运行时，按指南在任务书最后另起一行写 `Placement: this machine (local), the user named it.`。跨机、WSL、SSH 不在此本机配置范围。

## 调度

```powershell
$flow = Join-Path $HOME '.agents\skills\orca-flow\scripts\flow.py'
$cli = if ($env:ORCA_CLI_COMMAND) { $env:ORCA_CLI_COMMAND } elseif ($env:ORCA_DEV_REPO_ROOT) { 'orca-dev' } else { 'orca' }
python -X utf8 -B $flow check
python -X utf8 -B $flow doctor
$run = (& $cli orchestration run-current --environment local --json | ConvertFrom-Json).result.runId
if (-not $run) { throw '尚未绑定本次目标的 Run' }
$dir = Join-Path $HOME ".local\state\orca-flow\$run"
New-Item -ItemType Directory -Path $dir -Force | Out-Null
```

写好 `backend.md` / `review-backend.md` / `final.md` 等任务文件后，命令示例为：

```powershell
# 通道 B（标准单层审）预览：不写文件、不创建 Worker，并显示当前剩余审查轮次
python -X utf8 -B $flow worker review-backend --run $run --tier standard --scope main --spec-file "$dir\review-backend-r1.md"

# 正式启动
python -X utf8 -B $flow worker review-backend --run $run --tier standard --scope main --spec-file "$dir\review-backend-r1.md" --launch
```

- 无 `--launch` 仅预览命令与轮次配额，不写文件、不创建 Worker。仅在确认目标、通道和权限后使用 `--launch`。
- **`--tier` 单层审查互斥与封顶**：`--tier` 取 `standard`（通道 B）或 `full`（通道 C，默认 `full`）：
  - `standard`：只允许 `backend / frontend / review-backend / review-frontend`（每个专项审封顶 **2 次启动**），脚本**禁止 `plan` 与 `final`**；
  - `full`：只允许 `plan`（按需，封顶 **2 次**）+ `backend / frontend` + `final`（封顶 **2 次**），脚本**禁止再叠加 `review-backend / review-frontend`**；
  - 同一 `(run, scope)` 下脚本还做跨档互斥检查，彻底杜绝先跑专项审再串行叠加第二层 `final`。明确返回 `ok: false` 的失败启动不扣减轮次；触顶时脚本拒绝派工，主控必须立即标 `BLOCKED` 停下向用户汇报。
- `--scope` 默认为 `main`；同一个 Run 拆出多个独立小 PR、子任务或双方案赛马分支时，可按短名传入 `--scope <短名>` 独立计算审查轮次。
- 只有 `plan`（按需 1 页纸挑刺/赛马裁判）与 `final`（通道 C 唯一总审）可用 `--opus-exhausted`：当 Opus 5.5 不可用或额度耗尽时切换至 **`GPT-6.3-Astra / xhigh`** 兜底，保持与 Neon 主控的跨厂商独立性。开发与专项审查（`backend`、`frontend`、`review-backend`、`review-frontend`）默认均为 `High`，遇到顽固根因、高危疑难、结论冲突或二次返工时可用 `--escalate` 升至 `xhigh`（Antigravity 界面对应 `Extra high`）。每次复审使用包含最新版本与轮次的新任务书。
- 默认在当前工作区。已存在的工作区使用 `--worktree` 精确选择器，不得把尚未提交的差异交给看不到它的新 checkout。涉及新子工作区时先按指南读取 `placement-and-remote` 参考，核实 Git 仓库、基线和授权。仅开发角色可用 `--worktree new-child --name 任务名 --base-branch 核实过的基线`（方案赛马时分别为两个候选开发开两棵 `new-child` 隔离工作树并行实现，选出赢家后清理输家工作树）；当由 **Orca Bot（非 Git 家目录）** 跨仓库并发拉起独立轨道时，支持 `--worktree new-top-level --repo <selector> --name 任务名 --base-branch 核实过的基线`（并可附加 `--item <n>` 绑定 Bot 任务卡，同 `--scope <轨名>` 独立计算审查配额）。**基线选择遵循“独立 PR 优先”**：与当前未合入 PR 无代码依赖且不改同一批重构文件的独立任务（如删除无关功能），基线必须选默认主干（如 `origin/main`）开独立分支/PR，不得默认挂在前序 PR 分支上；仅在强依赖前序 PR 或必然产生合并冲突时才基于前序 PR 分支堆叠。普通文件夹留在 `current`，不能自动创建 Git 仓库。
- 并行任务按本机指南的 `parallel-start` 方式，独立进程启动各自的 Python 命令，保存并检查每个退出状态和回执。不要在此流程里混用其他代理系统。脚本调用原生 `worker-start` 并在 Run 目录保留最终任务书、`.out` 与 `.err`，每份任务书只发一次。启动成功不是审查通过。
- 逐个处理回执中的 `next`、`failedStage`、未确认状态和真实工作区信息。失败或结果不明，先读对应 CLI 的 `recovery-and-cleanup` 指南，核查 `worker-list`、`worker-show`、`worker-read`，保留原任务书和请求 ID，按原生恢复步骤处理。不得重跑相同启动，不能把超时当作退出。确认原任务已安全结束或已按指南解除后再替补。
- **返工策略（Fresh subagents + 局部直验）**：
  - 局部小修复（1～2 个小 Bug、已补红变绿回归测试、修复范围小且不碰高危契约）完成后，由主控亲自重跑测试并核对修复 Diff 直接收口，**免开 `R2` 复审 Worker**；
  - 较大范围返工或重试默认**新开干净开发 Worker**（带上原任务书、上轮报告与工作区/分支），仅在保留未提交现场或运行进程时用 `orchestration send --environment local --to dispatch:实际ID --subject "返工" --body-file 任务文件` 复用原 Worker；大范围返工复审始终另开独立只读审查 Worker。
- 提交或开 PR 前，必须先通过 `worker-list` 确认当前工作树无仍在写入的活跃 Worker，再核对 `git status` 与真实 Diff，且严禁 `git add .` 或 `--no-verify` 跳过仓库钩子。
- 每轮更新 Run 目录下的 `progress.md`，保存项目路径、工作区、所选通道与 `--tier` / `--scope`、基线与版本、需求边界、有效 Git 授权、每个角色的 Task/Dispatch、分支/PR/CI 状态、最近一次构建测试证据、已接受与已驳回（`Dropped`）的审查项、未解决问题和下一动作。推进由总控依据实测与裁决结果决定，不能把审查通过设成只依赖 Task 完成的自动节点。
- 使用原生通知和唤醒，等待期间按 Orca 指南结束当轮，不写轮询器。恢复前核对 `HEAD`、工作区实际差异和现有 PR，不能沿用旧验收。重启或断电后无法保证自动唤醒，显式恢复目标时只补未完成部分。
