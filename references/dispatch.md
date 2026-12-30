# 本机派工、常驻树复用与恢复（v2.1）

## 预检（按需，不做无谓仪式）

1. 应用本机 `orca-cli`、`orchestration` 技能，使用 `ORCA_CLI_COMMAND`（未设置时按指南选定本机 CLI）。以下代码适用于本机 Windows PowerShell，所有路径和 Run 按当前任务解析。
2. **仅首次会话、切换环境或排障时**运行 `flow.py check` / `doctor`；**常规派单直接发车，不再每轮重复跑 `check / doctor / preview`**。推荐主控为本机 **Antigravity · Gemini 4 Neon（常规 `High`，复杂重构 `Extra high` / `xhigh`）**。
3. 查看或新建当前 Run：需要派工的新目标（T1–T3）用 `orchestration run-create --environment local --objective "具体目标" --json` 取得 Run ID（T0 纯文档直办与 T4 只读分诊不建 Run）。中断续做时查 `run-list` / `worker-list` 与本地 `progress.md`。运行中间记录放 `~/.local/state/orca-flow/实际RunID/`，绝不写进业务仓库。
4. **短而准的任务书**：每个 Worker 一份独立 UTF-8 任务文件，简单/配置/脚本任务压在 **20–40 行内**，只写清 `Intent`、基线、精确可改范围、禁区、**本机快测命令（明示禁跑全仓 `npm test`）** 与是否授权直接提交开 Draft/Ready PR。`flow.py` 自动注入 `worker-rules.md` 与角色职责，主控绝不重复手抄。用户指定本机运行时末行加 `Placement: this machine (local), the user named it.`。

## 极速调度与 Worktree 选择（T1 常驻树 vs T2/T3 自动新树）

```powershell
$flow = Join-Path $HOME '.agents\skills\orca-flow\scripts\flow.py'
$dir = Join-Path $HOME ".local\state\orca-flow\$run"
New-Item -ItemType Directory -Path $dir -Force | Out-Null

# T1 小需求：复用常驻「小需求」Worktree 起全新 Session（--fast medium 档位，不开新树、不删树）
python -X utf8 -B $flow worker fullstack --run $run --tier standard --scope small-fix --fast --worktree "id:<smallWtId>" --spec-file "$dir\small.md" --launch

# T2/T3 大任务或并行轨：自动新开顶层 Worktree（合入 main 满 24h 且干净后自动清理）
python -X utf8 -B $flow worker fullstack --run $run --tier standard --scope feat-x --worktree new-top-level --repo id:<repoId> --name feat-x --base-branch origin/main --spec-file "$dir\fullstack.md" --launch

# 中等复杂 PR：Draft PR 推完触发云端 CI 的同一秒，并发起 1 次跨模型轻量 Diff 审（只看 Diff/边界，不复跑全套）
python -X utf8 -B $flow worker review-backend --run $run --tier standard --scope feat-x --fast --worktree "id:<wtId>" --spec-file "$dir\review-r1.md" --launch
```

### T1 常驻 `小需求` Worktree 4 条防呆与提速护栏

固定复用一棵常驻 `小需求` Worktree 省去了反复建删树与依赖初始化，但派工时必须严守 4 条护栏防撞车、防脏状态、防 PR 空转：

1. **派前自动检忙与验净**：派发前先查 `orca worktree ps` 与 `git -C "<小需求路径>" status --porcelain`，确认**无活跃 Worker 且工作区 100% 干净**才派进去；若正忙或有人工未提交改动，绝不硬塞（改为排队或升格 T2 另开临时树）。
2. **每单全新 Session + 独立短分支**：`flow.py --worktree <小需求选择器>` 会启动全新的独立 Session（上下文零污染）；任务书首条强制要求 Worker 开工先执行 `git fetch origin && git checkout -B small/<短名> origin/main`，绝不在旧分支上反复堆叠多次 PR。PR 合入 `main` 后切回基线并删除已合入的 `small/*` 短分支。
3. **一次写齐模板直开 Ready PR（禁绕 Draft 空转）**：T1 小需求与明确止血 Bug 获授权开 PR 时，直接要求 Worker 按仓库 PR 模板一次写齐 4 节正文并开 **Ready PR**，禁止先开 Draft 再二次改正文/重跑 CI 拖慢交付。
4. **永久不删常驻树**：常驻 `小需求` 树属于人工维护的固定工作树，**绝不对其执行 `orca worktree rm`**。

### T2 / T3 自动临时 Worktree 生命周期（24h 冷静期 + 手动树红线）

- **止血单与 UI 预览解耦 + 独立小 Bug 优先并行**：混合需求清单里，零争议止血 Bug（如 415/崩溃）第一时间单独发车，绝不捆在等待 UI 预览/大方案确认的审批卡里干等；互不撞文件的独立 Bug 在 ≤3 轨并发上限内直接拆轨并行，避免人为捆大包串行。
- **单 Worker 端到端（砍掉专门 `ship` 与中小活串行）**：
  - 中小全栈改动优先派单 `fullstack`（或 `backend`/`frontend`）一次写完、跑通定向红绿自证与快检、获授权直接提交开 Draft/Ready PR 后立刻回传（由主控挂 `watch-pr` 盯云端 CI）；**不再为提交/开 PR 另起专门 `ship` Worker**。
  - 大需求按不撞文件原则**拆成 2–3 个小 PR（单 PR 尽量 ≤10–15 文件）**，用 `--worktree new-top-level` 并行推进；PR 挂上 CI 即可立即起下一棵树，绝不干等合并。
- **24 小时冷静期自动清理（绝不误删手动树）**：
  - **所有人工手动创建的 Worktree（`main`、常驻 `小需求`、专题探索树等）永久受保护，绝不自动清理或删除**；
  - 仅限主控/Bot 自动新开并登记过的 T2/T3 临时树：PR 合入 `main` 后**保留 24 小时冷静期**（方便当天验收直接在原树原 Worker 热续聊微调）；
  - **合入满 24 小时后**（或本机并发临时树达到 3 棵上限需腾位时，优先清最老且满 24h 的树），执行三重校验：① 关联 PR 已 `MERGED` 且 `mergedAt` 距今 ≥ 24h；② `git status --porcelain` 完全为空；③ 无活跃终端/Worker；全部通过后执行 `orca worktree rm --worktree "<精确选择器>" --delete-branch --run-hooks` 自动回收。

## 档位、互斥、赛马与恢复

- **档位选择**：
  - `--fast`（`medium`）：T1 小需求、配置、脚本、CI、文案、明确小改，以及常规轻量 Diff 审（`fullstack` / `backend` / `frontend` / `review-*` 可用）；
  - 默认 `high`：常规功能开发、常规跨文件改动；
  - `--escalate`（`xhigh`）：仅用于顽固根因、复杂并发或高危疑难（与 `--fast` 互斥）；
  - `--opus-exhausted`：仅 `plan` 与 `final` 可用，Opus 5.5 额度耗尽时切 `GPT-6.3-Astra / xhigh` 保持跨厂商独立。
- **单层审查互斥与硬封顶（`--tier`）**：
  - `standard`（通道 A/B）：允许 `fullstack / backend / frontend / review-backend / review-frontend`，禁用 `plan` 与 `final`；
  - `full`（通道 C）：允许按需 `plan` + `fullstack / backend / frontend` + `final`，禁用 `review-*`；
  - **策略默认 1 轮收敛**（代码级硬封顶 2 次防死循环）：1–2 个明确小问题由原 Worker 补修后，**主控直接核验 Diff 与红绿自证收口，免开 R2 复审**；触顶未收敛立即标 `BLOCKED` 交用户拍板。
- **按需双方案赛马（通道 C 保留）**：
  - 仅在用户明确点名，或 0→1 核心架构 / 重大路线分歧拿不准时启用；
  - 开 2 棵 `new-child` 隔离 Worktree（`--scope race-a` 与 `--scope race-b`），分别由跨厂商开发（`Neon` vs `Astra`）并行跑出**可运行成品 + 实跑证据**（不做纸面辩论）；主控（或按需 `plan` 裁判）对比成品选出赢家，立即清理输家 Worktree，赢家树合入后同样留 24h 冷静期再清理。
- **启动提速**：`flow.py worker --launch` 默认直调 `orca orchestration worker-start`（跳过冗余的 `run-current` + `agent models` 两次串行 CLI 查询，单次启动省 20–30 秒）；确需核对模型目录时可加 `--verify-catalog` 或运行 `flow.py doctor`。
- **基线与 Worktree**：独立任务一律从 `origin/main` 开独立分支/PR，严禁无故堆叠在前序未合 PR 上；优先配合仓库根目录 `orca.yaml` 秒级复用依赖。
- **恢复与返工**：
  - 局部小返工（1–2 个明确单点问题，或 24h 冷静期内的验收微调）直接复用原 Worker（`orchestration send --environment local --to dispatch:实际ID --subject "补修" --body-file 任务文件`），保留热现场省冷启动；
  - 仅在大范围推倒重来或原 Worker 异常失效时才新开干净 Worker；异常先读 `recovery-and-cleanup` 与 `worker-show`/`worker-read`，严禁盲目重复发车。
- **原生唤醒、不轮询**：等待 Worker 或 CI 时交还控制权；每轮简要更新 `progress.md` 记录 Run、路由级别（T1–T3）、Scope、Worktree、Dispatch、PR/CI 与 Accept/Drop 裁决。
