# orca-flow 对话式引导配置手册（供 Agent 执行）

当用户请你按 `orca-flow` 完成本机初始化、模型重配、自建 Gitea / GitLab 适配或补齐最小 CI 模板时，遵循本手册执行。

## 核心交互原则（权衡新手友好与老手效率）

- **探测先行，不问机器能查出来的废话**：严禁拆成 4–5 轮机械问卷。先静默探测环境，再只发 **1 屏带推荐默认值的确认卡**。
- **不填即默认**：用户回复「默认」「OK」「直接按这个来」即立刻按默认值落盘；用户只提要改的某一项（如「模型全用 claude，平台是自建 gitea」）时，其余项直接采用默认值。
- **改配置，不魔改 Skill 源码**：所有用户个性化设置一律写入 `~/.config/orca-flow/config.env`（不直接修改 Skill 目录里的 `scripts/flow.py`），确保用户未来 `git pull` 升级 Skill 时配置不丢失。

---

## Step 1 · 静默探测（不向用户提问）

并行执行以下只读探测：
1. **探测 Orca 与可用模型**：
   - 运行 `orca status --json` 确认 Orca 就绪；
   - 探测本机已登录/可用的 Agent 模型目录（如 `orca agent models --agent codex --json`、`orca agent models --agent antigravity --json`、`orca agent models --agent claude --json`，哪个报错/未登录就静默跳过）。
2. **探测当前项目 Git 托管与 CI 状态**（仅当处于某个 Git 仓库时）：
   - `git remote -v`：识别 `github.com` → `github`、`gitlab` → `gitlab`、私有域名或含 `gitea` → 候选 `gitea`、无 remote → `local`；
   - 检查是否存在 `.github/workflows/`、`.gitea/workflows/`、`.gitlab-ci.yml`；
   - 检查项目技术栈（`package.json` / `pyproject.toml` / `go.mod` / `Cargo.toml`）与已有 lint/test/build 脚本。

---

## Step 2 · 发给用户 1 屏极简确认卡

按探测结果填入推荐默认值，发给用户（控制在 15 行内）：

```text
已扫描你的本机环境，准备写入 ~/.config/orca-flow/config.env（直接回「默认」即可一键生效，或只说明想改的编号）：

1. 模型分配（不填则按本机已探测到的模型自动配置）：
   - 主力开发（后端/全栈）：<自动探测到的主力模型 1>
   - 前端与轻量审查：<自动探测到的模型 2，若仅有 1 个模型则复用主力模型新会话>
   - 高危总审 / 兜底：<自动探测到的最强推理模型 / 兜底模型>
2. Git 托管与 CI 模式（已从 remote 探测）：<github|gitea|gitlab|local> / <cloud|local>
3. 最小 CI 模板：<已有 CI（跳过） | 当前仓库未检测到 CI，默认跳过；若需顺手按你的技术栈生成，回「生成 CI」>
4. 常驻「小需求」Worktree：默认跳过（需要时回「建小需求树」）
```

模型自动推荐优先级：
- **有 ≥2 家模型**（如 Codex + Antigravity 或 Codex + Claude）：开发与审查自动跨厂商交叉（后端/前端分别匹配擅长模型，审查选另一家）；
- **只有 1 家/1 个模型**：全部角色填入该模型，并在确认卡明确告知「单模型同样可用，审查会通过新会话隔离上下文执行」；
- **未探测到自定义偏好**：保留 `config.env.example` 内置默认。

---

## Step 3 · 落盘配置与按需生成最小 CI

收到用户确认后，一次完成以下动作：

### 3.1 写入 `~/.config/orca-flow/config.env`
- 创建 `~/.config/orca-flow/` 目录并写入完整的 `config.env`（仅写入确认后的值，附简短中文注释）。

### 3.2 按 Git 平台适配工作流与最小 CI 模板（仅当用户同意生成 CI 时）
按 `ORCA_FLOW_GIT_HOST` 遵循对应最小设计思路（绝不往仓库塞臃肿脚本）：

| 平台 | PR / 合并方式 | 最小 CI 路径与核心思路 |
| :--- | :--- | :--- |
| **`github`** | `gh pr create` / `gh pr checks` | `.github/workflows/ci.yml`：触发 `pull_request` + `push: [main]`，拆 `fast-check`（lint + typecheck + 变更单测，1 分钟内出结果）与重测试并行 Job |
| **`gitea`**（自建） | `tea pr create` 或 Web / API（不依赖 `gh`） | `.gitea/workflows/ci.yml`（语法兼容 GitHub Actions，注意只用标准 `actions/checkout@v4` 或本机 Runner 已缓存环境，避免强依赖 GitHub 专属 marketplace Action）；若自建 Gitea 未开 Actions Runner，则设 `ORCA_FLOW_CI_MODE=local` |
| **`gitlab`** | `glab mr create` | `.gitlab-ci.yml`：最小两阶段 `fast_check`（lint/typecheck）+ `test` |
| **`local`**（纯本地） | 本地分支合并，不推远端 PR | 设 `ORCA_FLOW_CI_MODE=local`，仅在本地跑项目最小快检与定向单测 |

CI 模板生成原则（按用户仓库实际技术栈生成）：
- Node/TS：优先复用已有 `package.json` 的 `lint` / `typecheck` / `build` / `test` 脚本；
- Python：复用 `ruff` / `pytest`；Go：`go vet ./... && go test ./...`；Rust：`cargo check && cargo test`；
- 生成后只写进当前工作区（绝不未经授权直接 push）。

### 3.3 自检与交付速查卡
1. 运行 `python -X utf8 -B ~/.agents/skills/orca-flow/scripts/flow.py check` 与 `doctor`（确认加载到了 `~/.config/orca-flow/config.env` 且所选模型全部在目录内可用）；
2. 向用户回报：配置文件路径、生效的模型映射与平台模式，并给出 **3 句日常直接说话就能触发的口令**，引导流程结束。
