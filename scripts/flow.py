"""Local Orca role selector, preflight, single-layer review lock, and round-cap guard (v2). Does not commit, publish or merge."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time

ASTRA = ("codex", "gpt-6.3-astra")
NEON = ("antigravity", "gemini-4-neon")
OPUS = ("antigravity", "claude-opus-5-5")
# Note: Antigravity displays "Extra high" in Orca UI, while its CLI effort value is "xhigh".
ROLES = {
    "lead": (*NEON, "xhigh"),
    "plan": (*OPUS, "high"),
    "fullstack": (*ASTRA, "high"),
    "backend": (*ASTRA, "high"),
    "frontend": (*NEON, "high"),
    "review-backend": (*NEON, "high"),
    "review-frontend": (*ASTRA, "high"),
    "final": (*OPUS, "high"),
}
EXHAUSTED = {
    "plan": (*ASTRA, "xhigh"),
    "final": (*ASTRA, "xhigh"),
}
DEVS = {"fullstack", "backend", "frontend"}
SPECIALISTS = {"review-backend", "review-frontend"}
ESCALATABLE = DEVS | SPECIALISTS
FAST_ALLOWED = DEVS | SPECIALISTS
REVIEW_CAPS = {
    "standard": {"review-backend": 2, "review-frontend": 2},
    "full": {"plan": 2, "final": 2},
}
ROLES_TEXT = {
    "plan": "按需独立挑刺或赛马裁判。只读，聚焦 1 页纸 Spec 架构取舍、隐性边界、反例或双方案可运行成品对比，把建议交给主控裁决，不改文件。",
    "fullstack": (
        "负责中小全栈单 Worker 端到端交付（服务端/核心逻辑 + 前端页面与样式）。只改任务列出范围；"
        "写前先查既有实现、权威组件与样式 Token 避免重复造轮子；迭代与交活只跑 check:changed、"
        "受影响模块的定向红绿自证测试、Lint 与构建（仓库有云端 CI 时严禁本机盲跑全仓测试），"
        "自清本次 diff（deslop）；若任务书已授权发 PR，则直接提交并开 Draft/Ready PR 后立刻回传（不轮询 CI）。"
    ),
    "backend": (
        "负责服务端、核心逻辑、数据结构、持久化、CLI/脚本/CI 或指定共享模块。只改任务列出范围；"
        "写前先查既有实现与权威入口避免重复造轮子；迭代与交活只跑 check:changed、"
        "受影响模块的定向红绿自证测试、Lint 与构建（仓库有云端 CI 时严禁本机盲跑全仓测试），"
        "自清本次 diff（deslop）；若任务书已授权发 PR，则直接提交并开 Draft/Ready PR 后立刻回传（不轮询 CI）。"
    ),
    "frontend": (
        "负责前端页面、组件、交互状态与样式。只改任务列出范围；"
        "写前先查项目 STYLEGUIDE/DESIGN、既有组件与样式 Token 避免重复造轮子；迭代与交活只跑 check:changed、"
        "受影响定向交互/构建与设计检查（仓库有云端 CI 时严禁本机盲跑全仓测试），"
        "自清本次 diff（deslop）；若任务书已授权发 PR，则直接提交并开 Draft/Ready PR 后立刻回传（不轮询 CI）。"
    ),
    "review-backend": (
        "独立只读轻量跨厂商审查后端/全栈（通道 B 单层审，常与 Draft PR 云端 CI 并行）。"
        "锁定 Intent、Diff、边界/并发、回归测试可证伪性、安全/契约风险与重复造轮子；"
        "严禁在本机重复运行与本次改动无关的全仓测试或浏览器/PDF 套件（全仓回归交云端 CI）。"
    ),
    "review-frontend": (
        "独立只读轻量跨厂商审查前端/交互（通道 B 单层审，常与 Draft PR 云端 CI 并行）。"
        "锁定 Intent、Diff、交互状态/降级/持久化边界、契约一致性、样式 Token 复用与回归测试可证伪性；"
        "严禁在本机重复运行与本次改动无关的全仓测试或全量浏览器回归（全仓回归交云端 CI）。"
    ),
    "final": (
        "独立只读高危总审（通道 C 唯一单层审）。对照原始 Intent 针对高危路径做定向对抗实证探针，"
        "检查完整差异、实跑证据、权限/迁移/并发不变量与剩余风险；"
        "严禁在本机机械重跑与本次改动无关的全仓套件（全仓回归交云端 CI）。"
    ),
}
STATE = Path.home() / ".local" / "state" / "orca-flow"
WORKER_RULES_PATH = Path(__file__).resolve().parent.parent / "references" / "worker-rules.md"


def load_worker_rules():
    if not WORKER_RULES_PATH.is_file():
        raise ValueError(f"Missing shared worker rules file: {WORKER_RULES_PATH}")
    text = WORKER_RULES_PATH.read_text(encoding="utf-8-sig").strip()
    if not text:
        raise ValueError(f"Empty shared worker rules file: {WORKER_RULES_PATH}")
    return text


def choose(role, exhausted=False, escalate=False, fast=False):
    if exhausted and role not in EXHAUSTED:
        raise ValueError("Only plan and final may substitute for Opus 5.5.")
    if escalate and fast:
        raise ValueError("Cannot combine --fast and --escalate.")
    if escalate and role not in ESCALATABLE:
        raise ValueError("Only developer and specialist review roles may escalate to xhigh.")
    if fast and role not in FAST_ALLOWED:
        raise ValueError("Only developer and specialist review roles may use --fast (medium).")
    agent, model, effort = (EXHAUSTED if exhausted else ROLES)[role]
    if fast:
        effort = "medium"
    elif escalate:
        effort = "xhigh"
    return agent, model, effort


def report(obj):
    print(json.dumps(obj, ensure_ascii=True, indent=2))


def current_codex_thread():
    # Optional diagnostic when invoked inside Codex. No session text or secrets read.
    thread = os.environ.get("CODEX_THREAD_ID")
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    if not thread:
        return None
    for db_path in sorted(home.glob("state_[0-9]*.sqlite"), key=lambda p: p.stat().st_mtime, reverse=True):
        conn = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
        try:
            if not {"model", "reasoning_effort"} <= {c[1] for c in conn.execute("pragma table_info(threads)")}:
                continue
            row = conn.execute("SELECT model, reasoning_effort FROM threads WHERE id=?", (thread,)).fetchone()
            if row:
                return row
        finally:
            conn.close()
    return None


def cli():
    return os.environ.get("ORCA_CLI_COMMAND") or ("orca-dev" if os.environ.get("ORCA_DEV_REPO_ROOT") else "orca")


def read_orca(*args, with_env=True):
    cmd = [cli(), *args]
    if with_env:
        cmd += ["--environment", "local"]
    cmd += ["--json"]
    p = subprocess.run(cmd, capture_output=True, encoding="utf-8", timeout=75)
    data = json.loads(p.stdout)
    if p.returncode or not data.get("ok"):
        raise ValueError(data.get("error", {}).get("code", "Orca query failed"))
    return data["result"]


def check_ready():
    status = read_orca("status", with_env=False)
    runtime = status.get("runtime") or {}
    caller = status.get("caller") or {}
    codex_row = current_codex_thread()
    host_hint = "codex" if os.environ.get("CODEX_THREAD_ID") else "antigravity-or-orca"
    worker_rules_present = WORKER_RULES_PATH.is_file()
    caller_live = bool(caller.get("live"))
    ready = bool(runtime.get("reachable")) and runtime.get("state") == "ready" and caller_live and worker_rules_present
    report({
        "ready": ready,
        "recommendedLead": list(ROLES["lead"]),
        "recommendedLeadUiEffort": "Extra high",
        "orcaVersion": runtime.get("appVersion"),
        "callerLive": caller_live,
        "orcaSessionId": caller.get("orcaSessionId"),
        "hostHint": host_hint,
        "codexThread": list(codex_row) if codex_row else None,
        "workerRulesPresent": worker_rules_present,
        "workerRulesPath": str(WORKER_RULES_PATH),
    })
    return ready


def doctor():
    catalogs = {}
    for agent in ("codex", "antigravity"):
        result = read_orca("agent", "models", "--agent", agent, "--worktree", "current")
        catalogs[agent] = {m["id"]: {e["value"] for e in m.get("efforts", [])} for m in result["models"]}
    choices = {
        **ROLES,
        **{r + "-fast": choose(r, fast=True) for r in sorted(FAST_ALLOWED)},
        **{r + "-fallback": v for r, v in EXHAUSTED.items()},
        **{r + "-escalated": choose(r, escalate=True) for r in sorted(ESCALATABLE)},
    }
    missing = [name for name, (agent, model, effort) in choices.items()
               if effort not in catalogs[agent].get(model, set())]
    opus_available = "high" in catalogs[OPUS[0]].get(OPUS[1], set())
    fallback_ready = "xhigh" in catalogs[ASTRA[0]].get(ASTRA[1], set())
    report({
        "recommendedLead": list(ROLES["lead"]),
        "recommendedLeadUiEffort": "Extra high",
        "roles": choices,
        "missing": missing,
        "opusAvailable": opus_available,
        "fallbackReady": fallback_ready,
        "quotaChecked": False,
    })
    return not missing


def count_started_dispatches(root, role, scope):
    if not root.exists():
        return 0
    candidates = list(root.glob(f"{role}--{scope}--*.out"))
    if scope == "main":
        candidates += [p for p in root.glob(f"{role}-*.out") if "--" not in p.name]
    count = 0
    for out_path in candidates:
        try:
            data = json.loads(out_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            # Unknown/truncated receipt still counts so coordinator inspects recovery instead of looping.
            count += 1
            continue
        if isinstance(data, dict) and data.get("ok") is False:
            continue
        count += 1
    return count


@contextlib.contextmanager
def scope_lock(root, scope, timeout=10.0, stale_seconds=60.0):
    root.mkdir(parents=True, exist_ok=True)
    lock_path = root / f".dispatch-lock--{scope}"
    deadline = time.monotonic() + timeout
    fd = None
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()}\n".encode("ascii"))
            os.close(fd)
            fd = None
            break
        except FileExistsError:
            try:
                if time.time() - lock_path.stat().st_mtime > stale_seconds:
                    lock_path.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
            if time.monotonic() >= deadline:
                raise ValueError(f"Timed out waiting for dispatch lock on scope '{scope}': {lock_path}")
            time.sleep(0.05)
    try:
        yield
    finally:
        lock_path.unlink(missing_ok=True)


def check_review_guards(root, tier, scope, role):
    # Single-layer mutual exclusion across tiers within the same (run, scope).
    if role == "final":
        if any(count_started_dispatches(root, r, scope) > 0 for r in SPECIALISTS):
            raise ValueError(
                f"Single-layer review guard: specialist review already ran in scope '{scope}'. "
                "Do not stack a second sequential final review."
            )
    elif role in SPECIALISTS:
        if count_started_dispatches(root, "final", scope) > 0:
            raise ValueError(
                f"Single-layer review guard: final review already ran in scope '{scope}'. "
                "Do not stack specialist review."
            )
    cap = REVIEW_CAPS.get(tier, {}).get(role)
    prior_starts = count_started_dispatches(root, role, scope) if cap is not None else 0
    if cap is not None and prior_starts >= cap:
        raise ValueError(
            f"Round cap reached for {role} (tier={tier}, scope={scope}, "
            f"started={prior_starts}/{cap}). Mark BLOCKED and escalate to the user."
        )
    return cap, prior_starts


def worker(args):
    agent, model, effort = choose(args.role, args.opus_exhausted, args.escalate, args.fast)
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,119}", args.run):
        raise ValueError("Invalid run ID.")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,59}", args.scope):
        raise ValueError("Invalid scope name.")
    if args.tier == "standard" and args.role in {"plan", "final"}:
        raise ValueError("Standard tier (Channel B) skips plan and final. Escalate to --tier full for high-risk changes.")
    if args.tier == "full" and args.role in SPECIALISTS:
        raise ValueError("Full tier (Channel C) uses single-layer final review directly; do not stack specialist review-*.")
    if args.worktree == "new-child":
        if args.role not in DEVS or not args.name or not args.base_branch or args.repo:
            raise ValueError("New child requires a developer role, --name and --base-branch (and must not pass --repo).")
    elif args.worktree == "new-top-level":
        if args.role not in DEVS or not args.repo or not args.name or not args.base_branch:
            raise ValueError("New top-level requires a developer role, --repo, --name and --base-branch.")
    elif args.name or args.base_branch or args.repo:
        raise ValueError("Use current or an existing selector. Creation flags require new-child or new-top-level.")
    if args.item is not None and args.item <= 0:
        raise ValueError("--item must be a positive integer.")
    text = args.spec_file.read_text(encoding="utf-8-sig").strip()
    if not text:
        raise ValueError("Empty spec.")
    root = STATE / args.run
    cap, prior_starts = check_review_guards(root, args.tier, args.scope, args.role)
    worker_rules = load_worker_rules()
    header_parts = [
        f"Orca Flow · {args.tier}/{args.scope} · {args.role} · {model} / {effort}",
        ROLES_TEXT[args.role],
        worker_rules,
    ]
    if args.role in SPECIALISTS | {"final"}:
        header_parts.append(
            "【轻量聚焦 · 对抗式实证审查铁律】只报告 PASS、FAIL 或 BLOCKED。"
            "只审 Intent、Diff、边界与红绿自证（通道 C 仅对高危路径写定向探针）；"
            "严禁在本机重复运行与本次改动无关的全仓测试或浏览器/PDF 套件（全仓回归统一交云端并行 CI）。"
            "只有被实际运行证明的故障或确定性故障路径才算 BLOCKER（必附 文件:行号、复现证据/路径、影响与修复建议）；"
            "没跑过的猜测、风格/命名偏好、主观重构或基线原有旧债仅记为 NIT，严禁据此判 FAIL；"
            "默认 1 轮收敛，未发现实证 BLOCKER 须直接报告 PASS。若发现共性真坑，顺手指出可沉淀为仓库 1 秒自动棘轮的检查点。"
        )
    header = "\n\n".join(header_parts)
    spec = header + "\n\n" + text + "\n"
    key_parts = [args.tier, args.scope, args.worktree, args.name, args.base_branch, effort, spec]
    if args.repo is not None:
        key_parts.append(args.repo)
    if args.item is not None:
        key_parts.append(args.item)
    key = hashlib.sha256(json.dumps(key_parts).encode()).hexdigest()[:20]
    target = root / f"{args.role}--{args.scope}--{key}.md"
    cmd = [
        cli(), "orchestration", "worker-start", "--environment", "local", "--run", args.run,
        "--agent", agent, "--model", model, "--effort", effort, "--worktree", args.worktree,
        "--spec-file", str(target), "--json",
    ]
    if args.worktree == "new-child":
        cmd += ["--name", args.name, "--base-branch", args.base_branch]
    elif args.worktree == "new-top-level":
        cmd += ["--repo", args.repo, "--name", args.name, "--base-branch", args.base_branch]
    if args.item is not None:
        cmd += ["--item", str(args.item)]
    if not args.launch:
        report({
            "preview": True,
            "tier": args.tier,
            "scope": args.scope,
            "role": args.role,
            "model": model,
            "effort": effort,
            "priorStarts": prior_starts,
            "roundCap": cap,
            "workerRulesLoaded": True,
            "workerRulesPath": str(WORKER_RULES_PATH),
            "command": cmd,
            "roleBrief": header,
        })
        return True
    if args.verify_catalog:
        if read_orca("orchestration", "run-current").get("runId") != args.run:
            raise ValueError("Wrong coordinator Run. Check run-current, do not start a duplicate.")
        catalog = read_orca("agent", "models", "--agent", agent, "--worktree",
                            "current" if args.worktree in {"new-child", "new-top-level"} else args.worktree)
        if not any(m["id"] == model and any(e["value"] == effort for e in m.get("efforts", []))
                   for m in catalog["models"]):
            if model == OPUS[1] and not args.opus_exhausted:
                raise ValueError(
                    "Requested model claude-opus-5-5 unavailable. If Opus 5.5 is unavailable or out of quota, "
                    "retry with --opus-exhausted to fall back to GPT-6.3-Astra / xhigh."
                )
            raise ValueError("Requested model or effort unavailable. No substitution.")
    # Atomically re-check guards and reserve spec + receipt slots per (run, scope) before launching.
    with scope_lock(root, args.scope):
        check_review_guards(root, args.tier, args.scope, args.role)
        if target.exists() or target.with_suffix(".out").exists():
            raise ValueError(f"Spec already attempted. Inspect receipts and worker-list before recovery: {target}")
        with target.open("x", encoding="utf-8") as f:
            f.write(spec)
        with target.with_suffix(".out").open("xb"):
            pass
        with target.with_suffix(".err").open("xb"):
            pass
    # A lost receipt is an unknown dispatch. Keep the exact brief and never retry blindly.
    with target.with_suffix(".out").open("wb") as out, target.with_suffix(".err").open("wb") as err:
        p = subprocess.run(cmd, stdout=out, stderr=err)
    for ext, stream in [(".out", sys.stdout), (".err", sys.stderr)]:
        data = target.with_suffix(ext).read_bytes()
        if data:
            stream.buffer.write(data)
            stream.flush()
    if p.returncode != 0 and model == OPUS[1] and not args.opus_exhausted:
        print(
            "orca-flow hint: if claude-opus-5-5 is unavailable or out of quota, retry with --opus-exhausted "
            "(falls back to GPT-6.3-Astra / xhigh).",
            file=sys.stderr,
        )
    return p.returncode == 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("check", help="Check local Orca runtime and session readiness.")
    sub.add_parser("doctor", help="Check this workspace's live model catalogs, without sending tasks.")
    w = sub.add_parser("worker", help="Default is preview. --launch starts one supervised worker.")
    w.add_argument("role", choices=tuple(ROLES_TEXT))
    w.add_argument("--run", required=True)
    w.add_argument("--spec-file", type=Path, required=True)
    w.add_argument("--tier", choices=("standard", "full"), default="full")
    w.add_argument("--scope", default="main")
    w.add_argument("--worktree", default="current")
    w.add_argument("--repo")
    w.add_argument("--name")
    w.add_argument("--base-branch")
    w.add_argument("--item", type=int)
    w.add_argument("--opus-exhausted", action="store_true")
    w.add_argument("--fast", action="store_true", help="Use medium effort for fast routine dev or lightweight diff review.")
    w.add_argument("--escalate", action="store_true", help="Escalate effort to xhigh for hard root causes.")
    w.add_argument("--verify-catalog", action="store_true", help="Run extra pre-launch run-current and model catalog checks.")
    w.add_argument("--launch", action="store_true")
    a = p.parse_args()
    if a.action == "check":
        return check_ready()
    if a.action == "doctor":
        return doctor()
    return worker(a)


if __name__ == "__main__":
    try:
        sys.exit(0 if main() else 2)
    except (OSError, ValueError, KeyError, sqlite3.Error, subprocess.SubprocessError) as exc:
        print(f"orca-flow: {exc}", file=sys.stderr)
        sys.exit(2)
