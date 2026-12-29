<h1 align="center">orca-flow</h1>

<p align="center">
  <a href="https://github.com/Paul-Jeo/orca-flow"><img src="https://img.shields.io/github/stars/Paul-Jeo/orca-flow?style=flat&amp;label=%E2%98%85&amp;color=0f172a" alt="GitHub stars" /></a>
  <img src="https://img.shields.io/badge/version-v2.2-2563eb?style=flat" alt="Version v2.2" />
  <img src="https://img.shields.io/badge/Git-GitHub%20%7C%20Gitea%20%7C%20GitLab%20%7C%20Local-0284c7?style=flat" alt="Supported Git hosts" />
  <img src="https://img.shields.io/badge/macOS%20%7C%20Windows%20%7C%20Linux-334155?style=flat" alt="Platforms" />
</p>

<h2 align="center">把你的 Orca 变成按轻重自动分工的 AI 研发工作流</h2>

<p align="center">
  自带你的模型与 Git 平台（GitHub / Gitea / GitLab / 本地），按任务轻重自动分配 Worktree、并行开发与跨模型审查——把链接丢给你的 Agent，一次对话就能配好。
</p>

<h3 align="center">
  <a href="#快速使用"><ins>30 秒快速开始</ins></a>
  &nbsp;·&nbsp;
  <a href="#如果你是-ai-agent"><ins>Agent 自动引导 →</ins></a>
  &nbsp;·&nbsp;
  <a href="#核心能力"><ins>查看工作流</ins></a>
</h3>

<p align="center">
  <img src="./assets/architecture.svg" alt="orca-flow 整体架构：常驻 Bot 路由分发 × Worktree 分层执行" width="960" />
</p>

---

## 快速使用

### 1. 安装 Skill

**macOS / Linux：**
```bash
git clone https://github.com/Paul-Jeo/orca-flow.git ~/.agents/skills/orca-flow
```

**Windows (PowerShell)：**
```powershell
git clone https://github.com/Paul-Jeo/orca-flow.git "$HOME\.agents\skills\orca-flow"
```

*(也可以直接把本仓库链接发给 Orca 里的 Agent，让它帮你克隆并走完下面的引导配置。)*

### 2. 完成本机配置（二选一）

- **方式 A · 让你的 Agent 自动引导（推荐）**：直接对 Orca 里的 Agent 说 `“读一下 orca-flow 的 README，帮我完成初始化配置”`——它会先静默探测你的模型和 Git 平台，再发 1 屏带默认值的确认单，**不填即默认**。
- **方式 B · 手配 `.env`**：把 [config.env.example](./config.env.example) 复制到 `~/.config/orca-flow/config.env`（内置单模型 / 双模型 / 全旗舰 3 组预设，支持 `github` / `gitea` / `gitlab` / `local`），改好后自检即可：
  ```bash
  python -X utf8 -B ~/.agents/skills/orca-flow/scripts/flow.py check
  ```

### 3. 日常怎么用（直接说人话）

配好后**不需要手敲脚本命令**，在 Orca 对话里正常提需求即可：

- **改小 Bug / 单点微调**：`“按 orca-flow 帮我修一下登录页报错”` → 自动走轻量小需求通道（复用常驻树或快速单修，0 冗余审查）
- **同时推进多个功能**：`“按 orca-flow 并行把 A 接口和 B 页面做了”` → 自动拆互不冲突的独立 Worktree 并行推进 + Draft PR 与跨模型 Diff 审同步跑
- **高危改动 / 架构取舍**：`“这个涉及数据库迁移，按 orca-flow 走高危通道先出 1 页方案”` → 先锁 Spec（按需双模型成品赛马），再由高危模型做唯一 1 层探针总审
- **纯文档 / README 更新**：`“按 orca-flow 更新一下项目 README”` → 主会话直接秒办，不开多余 Worktree

---

## 核心能力

<table>
<tr>
<td width="50%" valign="top">

### 按任务轻重自动分流（T0–T4）

拒绝机械一刀切：纯文档主会话直办（0 Worktree）；小修复用常驻 `小需求` 树起新 Session；常规功能自动并行 ≤3 轨；涉及迁移/权限/核心不变量才升格高危通道。

</td>
<td width="50%" valign="top">

### 不锁模型，也不锁 GitHub

模型映射与 Git/CI 平台全部外置到 `~/.config/orca-flow/config.env`。无论手头只有 1 个 Claude/Codex 还是多厂旗舰，无论用 GitHub、自建 Gitea、GitLab 还是纯本地，升级 Skill 永不覆盖你的配置。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 质量前移 & 并行轻量审

修 Bug 必先红后绿当场交 Proof；本机只跑秒级增量快检，全仓回归交云端 CI；中等 PR 推 Draft 跑 CI 的同一秒并发起跨模型只读 Diff 审，不再串行干等。

</td>
<td width="50%" valign="top">

### Worktree 零污染（24h 冷静期自动收）

你手动建的 Worktree 永久受保护、绝不自动删；Bot 自动开的临时树在 PR 合入 `main` 后默认留 24 小时方便验收微调，满 24 小时且干净无终端自动回收。

</td>
</tr>
</table>

<p align="center">
  <img src="./assets/tracks.svg" alt="orca-flow T0-T4 统一任务路由与质量前移" width="960" />
</p>

---

## 如果你是 AI Agent

> [!NOTE]
> **给人类用户**：你不需要手动研究配置——把本仓库链接丢给 Orca 里的任意 Agent 说「帮我安装并配置 orca-flow」，下面这段说明直接由你的 Agent 阅读执行。

如果你是正在阅读这份 README 的 AI Agent，请先阅读 [references/setup-guide.md](./references/setup-guide.md) 与 [config.env.example](./config.env.example)，再用**简洁、对话式、不啰嗦**的方式引导用户完成本机适配：

1. **先静默探测，不问废话**：自动检查本机 Orca 可用 Agent/模型目录、当前仓库 `git remote`（识别 `github` / 自建 `gitea` / `gitlab` / 纯 `local`）以及是否已有 CI 配置与快检脚本；凡是你能查出来的信息不要反问用户。
2. **只发 1 屏带默认值的确认卡（不填即默认）**：按探测结果预填推荐默认值，告诉用户直接回「默认 / OK」即可一键生效，或只改其中某一项：
   - **模型分配**：按本机已探测模型自动分配（支持单模型 / 双模型 / 多模型；单模型时审查走新会话隔离；不填走默认）
   - **Git 平台与 CI 模式**：`github` / `gitea` / `gitlab` / `local` 与 `cloud` / `local`
   - **最小 CI 模板**：若当前仓库未检测到 CI，询问是否按本仓技术栈现场生成对应平台的最小 CI（默认跳过，用户说「生成」再写）
   - **常驻「小需求」Worktree**：询问是否顺手在当前仓库建一棵（默认跳过）
3. **写配置不改源码，自检后交钥匙**：收到用户确认后，将配置写入 `~/.config/orca-flow/config.env`（不要修改 Skill 目录源码，避免升级冲突），按需生成最小 CI，运行 `python -X utf8 -B ~/.agents/skills/orca-flow/scripts/flow.py check` 验证绿灯，最后给用户 3 句最适合其当前配置的日常触发口令。
