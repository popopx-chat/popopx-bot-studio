"""P1 加固自检：Docker 非 root、ReDoS、Cron、路径、命令执行、SSRF、数据库可靠性、
工具隔离、审批安全与访客门户。

分组键名 ``p1_hardening`` 由编排层注册进 :data:`app.selftest.SELF_TEST_GROUPS`，
也可以单独跑。断言全部打在真实实现上：真实 ``safe_regex``/``regex`` 引擎、
真实 ``net_guard`` 对本地回环 HTTP 服务的往返、真实 SQLite 文件（含崩溃子进程）、
真实 ``subprocess`` 执行。唯一的外部依赖是本机回环网络与 ``sqlite3``。

Docker 部分只做静态断言：CI 宿主机没有 Docker 守护进程，镜像构建/启动在
P1-REPORT 中按 BLOCKED 记录，不在此处伪装成已执行。
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import sqlite3
import stat
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from . import database as database_module
from . import tool_loop as tool_loop_module
from .agent_runtime import MAX_SUMMARY_BYTES, summarize_workspace_file
from .bot_supervisor import BotPaths
from .cron_expr import CronError, parse_cron, validate_timezone
from .database import (
    SCHEMA_VERSION,
    Database,
    LedgerError,
    _ledger_schema_version,
    backup_database,
    check_integrity,
    restore_database,
)
from .deliverables import scan_deliverables, safe_relative
from .main import safe_webhook_url
from .net_guard import (
    DEFAULT_PORTS,
    WEBHOOK_PORTS,
    EgressBlocked,
    check_url,
    clear_cache,
    ip_allowed,
    pinned_target,
    request as egress_request,
    resolve_checked,
)
from .open_api import ApiError, _validate_webhook_url
from .resource_policy import (
    PolicyError,
    build_hmac_receipt,
    canonical_command,
    canonical_path,
    path_allowed,
)
from . import main as main_module
from . import runtime_lock as runtime_lock_module
from . import safe_fs
from .runtime_lock import RuntimeLock, RuntimeLockError
from .router_engine import RouterEngine, RouterError
from .rule_engine import InboundMessage
from .safe_regex import (
    MAX_MATCH_TEXT_CHARS,
    SafeRegexError,
    _compiled,
    bound_text,
    compile_pattern,
    validate_pattern,
)
from .selftest import Harness, SelfTest
from .workflows import WorkflowEngine
from .tool_loop import (
    MAX_COMMAND_OUTPUT,
    ToolApprovalBroker,
    ToolError,
    ToolLoopEngine,
    ToolSpec,
)


STUDIO_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = STUDIO_ROOT.parent


# --------------------------------------------------------------------- helpers
def _regex_code(fn: Any, *args: Any) -> str:
    try:
        fn(*args)
        return "ok"
    except SafeRegexError as exc:
        return exc.code


def _cron_code(fn: Any, *args: Any) -> str:
    try:
        fn(*args)
        return "ok"
    except CronError as exc:
        return exc.code


def _policy_code(fn: Any, *args: Any, **kwargs: Any) -> str:
    try:
        fn(*args, **kwargs)
        return "ok"
    except PolicyError as exc:
        return exc.code


def _safe_fs_code(fn: Any, *args: Any, **kwargs: Any) -> str:
    try:
        result = fn(*args, **kwargs)
    except safe_fs.SafeFsError as exc:
        return exc.code
    if isinstance(result, int):  # 直接调 _open_degraded 时别泄漏 fd
        os.close(result)
    return "ok"


def _lock_code(fn: Any, *args: Any, **kwargs: Any) -> str:
    try:
        fn(*args, **kwargs)
        return "ok"
    except RuntimeLockError:
        return "RuntimeLockError"


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _contains(text: str, needle: str) -> bool:
    return needle in text


# ------------------------------------------------------------------- P1-01
def _check_docker(t: SelfTest, h: Harness) -> None:
    t.section("p1:docker")
    dockerfile = REPO_ROOT / "Dockerfile"
    ignore = REPO_ROOT / ".dockerignore"
    compose_path = REPO_ROOT / "docker-compose.yml"
    t.check("生产 Dockerfile 存在", dockerfile.is_file(), str(dockerfile))
    t.check(".dockerignore 存在", ignore.is_file(), str(ignore))
    t.check("docker-compose.yml 存在", compose_path.is_file(), str(compose_path))
    if not (dockerfile.is_file() and ignore.is_file() and compose_path.is_file()):
        return
    dockerfile_text = _read_text(dockerfile)
    t.check("镜像基于固定补丁版本的 python:3.11",
            bool(re.search(r"FROM python:3\.11\.\d+-slim-bookworm", dockerfile_text)),
            "")
    t.contains("专用非 root 用户", dockerfile_text, "USER popopx")
    t.contains("UID/GID 可用构建参数覆盖", dockerfile_text, "ARG POPOPX_UID")
    t.contains("创建专用组", dockerfile_text, "groupadd --system")
    t.contains("创建专用用户", dockerfile_text, "useradd --system")
    t.check("不使用 root 用户", "USER root" not in dockerfile_text, "USER root found")
    t.check("不使用 777 权限", "chmod 777" not in dockerfile_text and "0777" not in dockerfile_text,
            "777 found")
    t.check("USER 指令在依赖安装之后", dockerfile_text.find("USER popopx") > dockerfile_text.find("pip install"),
            "USER before pip install")
    t.contains("数据目录只对专用用户可写", dockerfile_text, "chmod 0750 /var/lib/popopx-studio")
    t.contains("容器内健康检查", dockerfile_text, "HEALTHCHECK")
    t.contains("声明服务端口", dockerfile_text, "EXPOSE 8090")
    t.contains("入口为模块启动", dockerfile_text, 'CMD ["python", "-m", "app.main", "--serve"]')

    ignore_text = _read_text(ignore)
    for entry in (".env", "!.env.example", ".venv", "console/node_modules", "var"):
        t.contains(f".dockerignore 排除 {entry}", ignore_text, entry)

    compose = _read_text(compose_path)
    uncommented = [
        line for line in compose.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    t.contains("镜像由仓库 Dockerfile 构建", compose, "dockerfile: Dockerfile")
    t.contains("构建参数透传 UID", compose, 'POPOPX_UID: "${POPOPX_UID:-10001}"')
    t.contains("默认只发布回环端口", compose, '127.0.0.1:${STUDIO_HOST_PORT:-8090}:8090')
    t.contains("丢弃全部能力", compose, "cap_drop:")
    t.contains("禁止提权", compose, "no-new-privileges:true")
    t.contains("源码只读挂载", compose, ":ro")
    quoted_ports = [line for line in uncommented if re.match(r'^\s*-\s*"', line)]
    t.eq("未注释的发布端口只有回环一条", len(quoted_ports), 1)
    t.check("所有未注释的端口发布都绑定 127.0.0.1",
            all("127.0.0.1" in line for line in quoted_ports), str(quoted_ports))
    t.check("Bot 控制端口未被发布", "5230-5299:" not in "\n".join(uncommented),
            "control port published")
    t.check("容器内 0.0.0.0 仅限 netns 且有显式注释",
            "STUDIO_ALLOW_LAN" in compose and "0.0.0.0" in compose, "missing allow-lan note")


# ------------------------------------------------------------------- P1-02
def _check_redos(t: SelfTest, h: Harness) -> None:
    t.section("p1:redos")
    t.eq("重叠分支量词被静态拒绝", _regex_code(validate_pattern, "(a|aa)+$"), "unsafe_regex")
    t.eq("嵌套量词被静态拒绝", _regex_code(validate_pattern, "(a+)+$"), "unsafe_regex")
    t.eq("反向引用被静态拒绝", _regex_code(validate_pattern, r"(x)\1"), "unsafe_regex")
    t.eq("超大计数量词被静态拒绝", _regex_code(validate_pattern, "a{1001}"), "unsafe_regex")
    t.eq("超长模式被静态拒绝", _regex_code(validate_pattern, "a" * 513), "invalid_regex")
    t.eq("语法错误被静态拒绝", _regex_code(validate_pattern, "[unclosed"), "invalid_regex")
    t.eq("空模式被静态拒绝", _regex_code(validate_pattern, "   "), "invalid_regex")
    t.eq("正常中文正则通过静态校验",
         validate_pattern(r"^退款\d{6}$"), r"^退款\d{6}$")
    compiled = compile_pattern(r"^退款\d{6}$")
    t.check("正常正则仍能命中", compiled.search("退款123456") is not None, "no match")
    t.check("正常正则不误命中", compiled.search("退款abc") is None, "false match")

    # 运行时中断探针：绕过静态分析直接驱动 regex 引擎，证明超时是真打断，
    # 而不是等标准库 re 自己返回。输入 40 个 a + b 对 (a|aa)+$ 是指数回溯。
    started = time.monotonic()
    verdict = "no-timeout"
    try:
        _compiled("(a|aa)+$", False).search("a" * 40 + "b", timeout=0.05)
    except TimeoutError:
        verdict = "timeout"
    elapsed = time.monotonic() - started
    t.eq("regex 引擎在 0.05s 真实中断", verdict, "timeout")
    t.check("中断不是等它自己跑完（<5s）", elapsed < 5.0, f"{elapsed:.3f}s")

    # 超长消息：匹配前截断，正则永远看不到上限之后的尾巴。
    t.eq("超长消息被截断到上限", len(bound_text("a" * 20000)), MAX_MATCH_TEXT_CHARS)
    tail = compile_pattern(r"尾巴$")
    t.check("截断后看不到超长消息尾部",
            tail.search(bound_text("a" * 20000 + "尾巴")) is None, "仍命中未截断尾部")

    # 多 Workflow 并发执行：健康正则与绕过静态闸的历史坏模式同时跑，
    # 坏的一侧必须超时返回，且不得拖住健康的一侧。
    evil = _compiled("(a|aa)+$", False)

    def _healthy_trigger(_index: int) -> Tuple[bool, float]:
        began = time.monotonic()
        matched = WorkflowEngine._message_matches(
            {"match": "regex", "pattern": r"^退款\d{6}$"}, "退款123456")
        return matched, time.monotonic() - began

    def _hostile_trigger(_index: int) -> Tuple[str, float]:
        began = time.monotonic()
        outcome = "no-timeout"
        try:
            evil.search("a" * 4096 + "b", timeout=0.05)
        except TimeoutError:
            outcome = "timeout"
        return outcome, time.monotonic() - began

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(_healthy_trigger, i) for i in range(4)]
        futures += [pool.submit(_hostile_trigger, i) for i in range(4)]
        concurrent = [future.result(timeout=10) for future in futures]
    t.eq("并发 Workflow：健康正则全部命中",
         [row[0] for row in concurrent[:4]], [True] * 4)
    t.eq("并发 Workflow：坏模式全部真实超时",
         [row[0] for row in concurrent[4:]], ["timeout"] * 4)
    slowest = max(row[1] for row in concurrent)
    t.check("并发 Workflow：单条耗时有界（<5s）", slowest < 5.0, f"{slowest:.3f}s")

    # 路由层：库里的坏正则只牺牲自己那一条规则，不能拖垮整个 Bot。
    db = h.database("p1_router")
    bot = db.create_bot("p1routebot", 5450)
    bot_id = str(bot["id"])
    good = db.upsert_routing_rule(
        bot_id, name="正常规则", source_type="direct", keyword_mode="contains",
        keywords=["退款"], target_type="group", target_ref="#77",
    )
    bad = db.upsert_routing_rule(
        bot_id, name="历史坏正则", source_type="direct", keyword_mode="regex",
        keywords=["ok"], target_type="group", target_ref="#77",
    )
    db.conn.execute(
        "UPDATE routing_rules SET keywords = ? WHERE id = ?",
        (json.dumps(["(a|aa)+$"]), bad["id"]),
    )
    engine = RouterEngine(db)
    engine.invalidate_cache()
    message = InboundMessage(
        bot_id=bot_id, text="我要退款", chat_type="direct", chat_ref="@5",
        sender="u5", sender_name="用户", ts=time.time(),
    )
    decision = engine.plan(message)
    dirty_row = [
        row for row in db.list_routing_rules(bot_id, enabled_only=True)
        if int(row["id"]) == int(bad["id"])
    ][0]
    t.eq("坏正则行确实在库", dirty_row["keywords"], ["(a|aa)+$"])
    t.eq("直接匹配坏正则报明确错误", _router_code(engine, dirty_row, message), "raised")
    t.eq("坏正则规则被跳过", decision.status, "forwarded")
    t.eq("健康规则仍然命中", decision.matched_rules, [int(good["id"])])
    t.eq("计划只来自健康规则", [plan.rule_id for plan in decision.plans], [int(good["id"])])
    t.raises("保存坏正则被数据库层拒绝", LedgerError, db.upsert_routing_rule, bot_id,
             name="再存坏正则", source_type="direct", keyword_mode="regex",
             keywords=["(a|aa)+$"], target_type="group", target_ref="#1")


def _router_code(engine: RouterEngine, row: Dict[str, Any], message: InboundMessage) -> str:
    try:
        engine._keyword_matches(row, message)
        return "matched"
    except RouterError:
        return "raised"


# ------------------------------------------------------------------- P1-03
def _check_cron(t: SelfTest) -> None:
    t.section("p1:cron")
    weekday = parse_cron("*/15 9-18 * * 1-5")
    monday = datetime(2026, 3, 2, 8, 0, tzinfo=timezone.utc)
    t.eq("工作日 9 点首发", weekday.next_fire(monday, "UTC"),
         datetime(2026, 3, 2, 9, 0, tzinfo=timezone.utc))
    t.eq("工作日内部按 15 分钟步进",
         weekday.next_fire(datetime(2026, 3, 2, 9, 0, tzinfo=timezone.utc), "UTC"),
         datetime(2026, 3, 2, 9, 15, tzinfo=timezone.utc))
    t.eq("周五 18:45 之后跳到下周一",
         weekday.next_fire(datetime(2026, 3, 6, 18, 45, tzinfo=timezone.utc), "UTC"),
         datetime(2026, 3, 9, 9, 0, tzinfo=timezone.utc))

    union = parse_cron("0 9 15 * 0")
    t.eq("日/周同时受限取并集：先命中周日",
         union.next_fire(datetime(2026, 4, 1, 0, 0, tzinfo=timezone.utc), "UTC"),
         datetime(2026, 4, 5, 9, 0, tzinfo=timezone.utc))
    t.eq("日/周同时受限取并集：随后命中 15 号（周三）",
         union.next_fire(datetime(2026, 4, 12, 10, 0, tzinfo=timezone.utc), "UTC"),
         datetime(2026, 4, 15, 9, 0, tzinfo=timezone.utc))

    spring = parse_cron("30 2 * * *")
    t.eq("春季前跳的 02:30 被跳过",
         spring.next_fire(datetime(2026, 3, 7, 8, 0, tzinfo=timezone.utc), "America/New_York"),
         datetime(2026, 3, 9, 6, 30, tzinfo=timezone.utc))
    fall = parse_cron("30 1 * * *")
    t.eq("秋季回拨的 01:30 只取第一次（fold=0）",
         fall.next_fire(datetime(2026, 10, 31, 12, 0, tzinfo=timezone.utc), "America/New_York"),
         datetime(2026, 11, 1, 5, 30, tzinfo=timezone.utc))
    t.eq("重复的本地时间不会双发",
         fall.next_fire(datetime(2026, 11, 1, 5, 30, 1, tzinfo=timezone.utc), "America/New_York"),
         datetime(2026, 11, 2, 6, 30, tzinfo=timezone.utc))

    shanghai = parse_cron("0 9 * * *")
    t.eq("亚那时区按 IANA 规则换算",
         shanghai.next_fire(datetime(2026, 5, 1, 0, 0, tzinfo=timezone.utc), "Asia/Shanghai"),
         datetime(2026, 5, 1, 1, 0, tzinfo=timezone.utc))
    naive = shanghai.next_fire(datetime(2026, 5, 1, 0, 0), "Asia/Shanghai")
    t.eq("naive 输入按 naive UTC 返回",
         (naive, naive.tzinfo), (datetime(2026, 5, 1, 1, 0), None))
    t.eq("永不点火的日期返回 None",
         parse_cron("0 9 31 2 *").next_fire(datetime(2026, 1, 1, tzinfo=timezone.utc), "UTC"),
         None)

    t.eq("缺段被拒", _cron_code(parse_cron, "0 9 * *"), "bad_field_count")
    t.eq("宏被拒", _cron_code(parse_cron, "@daily"), "unsupported")
    t.eq("分钟越界被拒", _cron_code(parse_cron, "60 * * * *"), "bad_field")
    t.eq("零步长被拒", _cron_code(parse_cron, "*/0 * * * *"), "bad_step")
    t.eq("名字缩写被拒", _cron_code(parse_cron, "0 9 * * MON"), "bad_field")
    t.eq("非法时区被拒", _cron_code(validate_timezone, "CST"), "bad_timezone")
    t.eq("UTC 时区可用", validate_timezone("UTC"), "UTC")
    t.eq("IANA 时区可用", validate_timezone("Asia/Shanghai"), "Asia/Shanghai")
    t.eq("matches 按墙钟判断",
         parse_cron("30 2 * * *").matches(datetime(2026, 3, 9, 2, 30, tzinfo=timezone.utc)),
         True)


# ------------------------------------------------------------------- P1-04
def _check_paths(t: SelfTest, h: Harness) -> None:
    t.section("p1:paths")
    work = h.root / "p1paths"
    inside = work / "inside"
    inside.mkdir(parents=True)
    note = inside / "note.md"
    note.write_text("hello", encoding="utf-8")
    outside = h.root / "p1paths-outside.md"
    outside.write_text("TOP-SECRET", encoding="utf-8")
    sibling = work / "inside_evil"
    sibling.mkdir()
    (sibling / "note.md").write_text("evil", encoding="utf-8")

    t.eq("白名单内相对路径放行", path_allowed([str(inside)], "note.md", base_dir=str(inside)), True)
    t.eq("白名单内绝对路径放行", path_allowed([str(inside)], str(note)), True)
    t.eq("父目录穿越被拒", path_allowed([str(inside)], "../p1paths-outside.md", base_dir=str(inside)), False)
    t.eq("绝对路径越界被拒", path_allowed([str(inside)], str(outside)), False)
    t.eq("前缀相近的兄弟目录不被误放行",
         path_allowed([str(inside)], str(sibling / "note.md")), False)
    link = inside / "escape.md"
    link.symlink_to(outside)
    t.eq("软链接逃逸被 resolve 后拦下", path_allowed([str(inside)], str(link)), False)
    t.raises("NUL 路径被拒", PolicyError, canonical_path, "bad\x00path")
    t.raises("相对路径缺少基准被拒", PolicyError, canonical_path, "note.md")
    encoded = canonical_path("%2e%2e/%2e%2e/etc/passwd", base_dir=str(inside))
    encoded_root = canonical_path(str(inside))
    t.eq("URL 编码的点段不做解码、不逃出基准目录",
         os.path.commonpath([encoded, encoded_root]) == encoded_root, True)

    t.eq("成果相对路径规范化", safe_relative("./a//b.md"), "a/b.md")
    t.raises("绝对成果路径被拒", ValueError, safe_relative, "/etc/passwd")
    t.raises("盘符成果路径被拒", ValueError, safe_relative, "C:/windows/x")
    t.raises("点段成果路径被拒", ValueError, safe_relative, "a/../../b.md")
    t.raises("隐藏段成果路径被拒", ValueError, safe_relative, ".git/config")
    t.raises("过深成果路径被拒", ValueError, safe_relative, "a/b/c/d/e/f/g.md")

    scratch = work / "scratch"
    scratch.mkdir()
    (scratch / "a.md").write_text("hello", encoding="utf-8")
    (scratch / "b.txt").write_text("world", encoding="utf-8")
    (scratch / ".hidden.md").write_text("hidden", encoding="utf-8")
    leak = h.root / "p1paths-leak.md"
    leak.write_text("TOP-SECRET", encoding="utf-8")
    (scratch / "link.md").symlink_to(leak)
    (scratch / "dir").symlink_to(h.root, target_is_directory=True)
    walked, _skipped = scan_deliverables(scratch)
    walked_names = [item["name"] for item in walked]
    t.eq("遍历扫描只收普通成果文件", walked_names, ["a.md", "b.txt"])
    t.eq("成果哈希正确",
         [item["sha256"] for item in walked if item["name"] == "a.md"],
         [hashlib.sha256(b"hello").hexdigest()])
    chosen, skipped = scan_deliverables(
        scratch,
        declared=["a.md", "b.txt", "link.md", "dir/leak.md", "../leak.md", ".hidden.md"],
    )
    t.eq("声明扫描拒绝越界项", [item["name"] for item in chosen], ["a.md", "b.txt"])
    t.eq("越界项计数", skipped, 4)
    t.check("越界文件内容不进入清单",
            "TOP-SECRET" not in json.dumps(chosen), json.dumps(chosen)[:200])
    t.check("越界文件真实路径不出现",
            all(str(leak) != item["source"] for item in chosen), str(chosen[:2]))

    conf = h.settings()
    bot_id = "p1summarybot"
    paths = BotPaths.for_bot(conf, bot_id)
    paths.files_dir.mkdir(parents=True, exist_ok=True)
    (paths.files_dir / "notes.md").write_text(
        "# 项目笔记\n- 行动一\n- 行动二\n正文摘要\n", encoding="utf-8"
    )
    (paths.files_dir / "leak.md").symlink_to(leak)
    summary = summarize_workspace_file(conf, bot_id, "notes.md")
    t.eq("工作区摘要成功", summary.get("ok"), True)
    t.eq("工作区摘要提取行动项", summary.get("actions"), ["行动一", "行动二"])
    t.eq("工作区摘要提取标题正文", summary.get("headline"), "正文摘要")
    t.eq("软链接文件逃逸被摘要器拒绝",
         summarize_workspace_file(conf, bot_id, "leak.md").get("reason"), "escaped")
    t.eq("不存在的文件返回 not_found",
         summarize_workspace_file(conf, bot_id, "missing.md").get("reason"), "not_found")
    (paths.files_dir / "photo.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    t.eq("非文本后缀不进入摘要",
         summarize_workspace_file(conf, bot_id, "photo.png").get("reason"), "binary")
    (paths.files_dir / "huge.md").write_text("x" * (MAX_SUMMARY_BYTES + 1), encoding="utf-8")
    t.eq("超过摘要大小上限被拒",
         summarize_workspace_file(conf, bot_id, "huge.md").get("reason"), "size")
    allowed = summarize_workspace_file(
        conf, bot_id, str(leak), allowed_paths=[str(h.root)]
    )
    t.eq("显式白名单可读白名单内文件", allowed.get("ok"), True)
    t.eq("显式白名单内容不外泄到 available",
         any("TOP-SECRET" in str(item) for item in allowed.get("available") or []), False)


# ------------------------------------------------------------------- P1-05
def _check_shell(t: SelfTest, h: Harness) -> None:
    t.section("p1:shell")
    studio_root = STUDIO_ROOT
    files = sorted(
        path for path in (studio_root / "app").glob("*.py")
        if not path.name.startswith("selftest")
    )
    plugins_dir = studio_root / "plugins"
    if plugins_dir.is_dir():
        files += sorted(plugins_dir.glob("*.py"))
    t.check("源码普查覆盖足够多的模块", len(files) >= 20, str(len(files)))
    sources = {path.name: _read_text(path) for path in files}
    needles = {
        "shell=True": "shell" + "=True",
        "create_subprocess_shell": "create_subprocess_" + "shell",
        "os.system": "os." + "system(",
        "os.popen": "os." + "popen(",
    }
    hits = {
        key: [name for name, text in sources.items() if _contains(text, needle)]
        for key, needle in needles.items()
    }
    dangerous_calls = {
        "eval": re.compile(r"(?<![A-Za-z0-9_])eval\("),
        "exec": re.compile(r"(?<![A-Za-z0-9_])exec\("),
        "Popen": re.compile(r"(?<![A-Za-z0-9_])Popen\("),
    }
    hits.update({
        key: [name for name, text in sources.items() if pattern.search(text)]
        for key, pattern in dangerous_calls.items()
    })
    t.check("内建 exec 普查仪器不误伤 subprocess_exec",
            bool(dangerous_calls["exec"].search("result = exec(code)"))
            and dangerous_calls["exec"].search("asyncio.create_subprocess_exec(") is None,
            "instrument")
    for key, found in hits.items():
        t.eq(f"业务代码没有 {key}", found, [])
    control = [name for name, text in sources.items() if _contains(text, "create_subprocess_" + "exec")]
    t.check("普查仪器能发现真实调用（正控制）", len(control) >= 1, str(control))

    for char in ";&|<>`$\n\r\x00":
        t.raises(f"命令含元字符 {char!r} 被拒", PolicyError,
                 canonical_command, f"echo{char}rm -rf /")
    t.raises("命令替换被拒", PolicyError, canonical_command, "echo $(id)")
    t.raises("引号内元字符同样被拒", PolicyError, canonical_command, "echo 'a;b'")
    t.raises("引号不匹配被拒", PolicyError, canonical_command, 'echo "a')
    t.raises("空命令被拒", PolicyError, canonical_command, "   ")
    t.eq("正常命令切分", canonical_command("echo hello world"), ["echo", "hello", "world"])

    work = h.root / "p1exec"
    work.mkdir()
    engine = object.__new__(ToolLoopEngine)
    engine.base_dir = lambda bot_id: str(work)  # type: ignore[method-assign]

    echoed = h.async_run(engine._exec_command, "p1bot", {"command": "echo hello"})
    t.eq("命令正常执行退出码", echoed["exit_code"], 0)
    t.eq("命令 stdout 正确", echoed["stdout"], "hello\n")

    cwd = h.async_run(engine._exec_command, "p1bot", {"command": "pwd"})
    t.eq("命令在 Bot 工作目录执行", cwd["stdout"].strip(), os.path.realpath(str(work)))

    os.environ["P1_LEAK_SENTINEL"] = "leak-me-123"
    try:
        env_dump = h.async_run(engine._exec_command, "p1bot", {"command": "env"})
    finally:
        os.environ.pop("P1_LEAK_SENTINEL", None)
    t.check("子进程不继承任意环境变量", "P1_LEAK_SENTINEL" not in env_dump["stdout"],
            env_dump["stdout"][:200])
    t.check("白名单环境变量仍传递", "PATH=" in env_dump["stdout"], env_dump["stdout"][:200])

    big = h.async_run(engine._exec_command, "p1bot", {
        "command": f'"{sys.executable}" -c "print(chr(121) * 20000)"',
    })
    t.eq("超长输出被截断", len(big["stdout"]), MAX_COMMAND_OUTPUT)

    original = tool_loop_module.MAX_COMMAND_SECONDS
    tool_loop_module.MAX_COMMAND_SECONDS = 0.2
    started = time.monotonic()
    timeout_code = "no-error"
    try:
        h.async_run(engine._exec_command, "p1bot", {"command": "/bin/sleep 5"})
    except ToolError as exc:
        timeout_code = exc.code
    elapsed = time.monotonic() - started
    tool_loop_module.MAX_COMMAND_SECONDS = original
    t.eq("超时命令被杀死并报错", timeout_code, "command_timeout")
    t.check("超时确实中断而非等 5 秒", elapsed < 3.0, f"{elapsed:.3f}s")


# ------------------------------------------------------------------- P1-06
class _EgressProbeHandler(BaseHTTPRequestHandler):
    def _respond(self, status: int, body: bytes, content_type: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/json")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self.path == "/big":
            self._respond(200, b"x" * 4096, "text/plain")
            return
        self._respond(200, b'{"ok": true}')

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        self._respond(200, b'{"ok": true}')

    def log_message(self, *args: Any) -> None:  # noqa: D401 - silence
        return


async def _egress_roundtrip(base: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    async with httpx.AsyncClient(timeout=5.0, trust_env=False) as client:
        ok = await egress_request(
            client, "POST", base + "/json", json_body={"ping": 1},
            allow_loopback=True, schemes=("http", "https"),
        )
        out["status"] = ok.status_code
        out["body"] = ok.json()
        try:
            await egress_request(client, "GET", base + "/redirect",
                                 allow_loopback=True, schemes=("http", "https"))
            out["redirect"] = "no-block"
        except EgressBlocked as exc:
            out["redirect"] = exc.code
        try:
            await egress_request(client, "GET", base + "/big", max_bytes=512,
                                 allow_loopback=True, schemes=("http", "https"))
            out["big"] = "no-block"
        except EgressBlocked as exc:
            out["big"] = exc.code
        try:
            await egress_request(client, "GET", base + "/json", schemes=("http", "https"))
            out["loopback_off"] = "no-block"
        except EgressBlocked as exc:
            out["loopback_off"] = exc.code
    return out


def _check_ssrf(t: SelfTest, h: Harness) -> None:
    t.section("p1:ssrf")
    t.eq("远端明文 http 被拒", _egress_code(check_url, "http://smp1.example.com/a"), "bad_scheme")
    t.eq("环回明文 http 默认可被策略放行",
         check_url("http://127.0.0.1:8090/x", schemes=("http", "https"),
                   allow_loopback=True).port, 8090)
    t.eq("环回默认拒绝", _egress_code(check_url, "http://localhost:8090/x",
                                      schemes=("http", "https")), "blocked_address")
    t.eq("远端 https 默认端口放行",
         check_url("https://smp1.example.com/a#x").port, 443)
    t.eq("webhook 自定义端口 8443 放行",
         check_url("https://smp1.example.com:8443/hook", ports=WEBHOOK_PORTS).port, 8443)
    t.eq("webhook 端口不在白名单被拒",
         _egress_code(check_url, "https://smp1.example.com:1234/hook", ports=WEBHOOK_PORTS),
         "bad_port")
    t.eq("默认端口表只有 443", DEFAULT_PORTS, (443,))
    t.eq("webhook 端口表含 443/8443", WEBHOOK_PORTS, (443, 8443))
    t.eq("云 metadata 域名被拒",
         _egress_code(check_url, "https://metadata.google.internal/"), "blocked_host")
    t.eq("云 metadata IP 被拒",
         _egress_code(check_url, "https://169.254.169.254/latest/meta-data/"), "blocked_address")
    t.eq("IPv4-mapped metadata 字面量被拒",
         _egress_code(check_url, "https://[::ffff:169.254.169.254]/latest/meta-data/"),
         "blocked_address")
    t.eq("IPv4-mapped 回环字面量被拒",
         _egress_code(check_url, "https://[::ffff:127.0.0.1]/x"), "blocked_address")
    t.eq("IPv6 回环字面量默认被拒",
         _egress_code(check_url, "https://[::1]/x"), "blocked_address")
    t.eq("ip_allowed 解包 IPv4-mapped 后仍判私网",
         ip_allowed(ipaddress.ip_address("::ffff:10.0.0.1"))[1], "私有地址")
    t.eq("内嵌账号密码被拒",
         _egress_code(check_url, "https://smp1.example.com@evil.example/a"), "bad_url")
    t.eq("不允许的协议被拒", _egress_code(check_url, "ftp://smp1.example.com/a"), "bad_scheme")
    t.eq("空白字符被拒",
         _egress_code(check_url, "https://smp1.example.com/a b"), "bad_url")
    t.eq("端口 0 被拒", _egress_code(check_url, "https://smp1.example.com:0/a"), "bad_port")
    t.eq("空 URL 被拒", _egress_code(check_url, ""), "bad_url")

    clear_cache()
    try:
        resolved = resolve_checked("localhost", 80, allow_loopback=True)
        # 解析缓存只缓存地址、不缓存策略：同一 (name,port) 的未授权调用必须被重新拒绝。
        t.eq("缓存命中不放行未授权的回环目标",
             _egress_code(resolve_checked, "localhost", 80), "blocked_address")
        t.eq("显式放行的调用仍可复用缓存",
             resolve_checked("localhost", 80, allow_loopback=True), resolved)
    finally:
        clear_cache()
    t.check("本机名解析出回环地址", len(resolved) >= 1, str(resolved))
    t.check("解析结果全部是回环",
            all(ipaddress.ip_address(item).is_loopback for item in resolved), str(resolved))
    t.eq("未授权时本机名被拒",
         _egress_code(resolve_checked, "localhost", 80), "blocked_address")

    target = check_url("https://example.com/hook/x?y=1")
    pinned, headers, extensions = pinned_target(target, "93.184.216.34")
    t.contains("钉扎 URL 指向校验过的 IP", pinned, "https://93.184.216.34/hook/x?y=1")
    t.eq("钉扎保留原始 Host", headers.get("Host"), "example.com")
    t.eq("HTTPS 钉扎带 SNI 扩展", extensions.get("sni_hostname"), "example.com")

    server = ThreadingHTTPServer(("127.0.0.1", 0), _EgressProbeHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        probe = h.async_run(_egress_roundtrip, base)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    t.eq("受控出网 200 返回", probe["status"], 200)
    t.eq("响应 JSON 可解析", probe["body"], {"ok": True})
    t.eq("3xx 被拒绝跟随", probe["redirect"], "redirect_blocked")
    t.eq("超限响应被中断", probe["big"], "response_too_large")
    t.eq("未授权环回被拒", probe["loopback_off"], "blocked_address")

    t.eq("管理端 webhook 允许远端 https",
         safe_webhook_url("https://hooks.example.com/x"), "https://hooks.example.com/x")
    t.eq("管理端 webhook 允许回环 http",
         safe_webhook_url("http://127.0.0.1:8090/hook"), "http://127.0.0.1:8090/hook")
    t.raises("管理端 webhook 拒绝远端明文 http", ValueError,
             safe_webhook_url, "http://hooks.example.com/x")
    t.raises("管理端 webhook 拒绝未授权端口", ValueError,
             safe_webhook_url, "https://hooks.example.com:1234/x")
    t.raises("管理端 webhook 拒绝 metadata IP", ValueError,
             safe_webhook_url, "https://169.254.169.254/latest")
    t.eq("空 webhook 保持为空", safe_webhook_url(""), "")

    t.eq("Open API webhook 接受合法 https",
         _validate_webhook_url("https://hooks.example.com/x"), "https://hooks.example.com/x")
    t.eq("Open API webhook 接受回环 http",
         _validate_webhook_url("http://127.0.0.1:8090/hook"), "http://127.0.0.1:8090/hook")
    t.raises("Open API webhook 拒绝远端明文 http", ApiError,
             _validate_webhook_url, "http://hooks.example.com/x")
    t.raises("Open API webhook 拒绝未授权端口", ApiError,
             _validate_webhook_url, "https://hooks.example.com:1234/x")
    t.raises("Open API webhook 拒绝 metadata IP", ApiError,
             _validate_webhook_url, "https://169.254.169.254/latest")
    t.raises("Open API webhook 拒绝 fragment", ApiError,
             _validate_webhook_url, "https://hooks.example.com/x#frag")
    t.raises("Open API webhook 拒绝内嵌凭证", ApiError,
             _validate_webhook_url, "https://user:pass@hooks.example.com/x")


def _egress_code(fn: Any, *args: Any, **kwargs: Any) -> str:
    try:
        fn(*args, **kwargs)
        return "ok"
    except EgressBlocked as exc:
        return exc.code


# ------------------------------------------------------------------- P1-07
def _check_database(t: SelfTest, h: Harness) -> None:
    t.section("p1:database")
    db = h.database("p1_pragmas")
    t.eq("账本使用 WAL", db.journal_mode(), "wal")
    t.eq("外键约束开启", db.foreign_keys_enabled(), True)
    t.eq("busy_timeout 已设置",
         int(db.conn.execute("PRAGMA busy_timeout").fetchone()[0]), 5000)
    t.eq("synchronous 为 NORMAL",
         int(db.conn.execute("PRAGMA synchronous").fetchone()[0]), 1)
    t.eq("重复迁移是幂等的", db.migrate(), [])
    t.eq("账本 schema 版本", SCHEMA_VERSION, 17)

    # 注入一条必然失败的迁移：前一条 CREATE TABLE 必须随之回滚。
    probe_path = h.root / "p1_migration_probe.db"
    probe = Database(probe_path)
    original = database_module._MIGRATIONS
    database_module._MIGRATIONS = list(original) + [
        (SCHEMA_VERSION + 1, "p1-probe", ("CREATE TABLE p1_probe (x INTEGER)", "THIS IS NOT SQL"))
    ]
    try:
        t.raises("失败迁移会整段回滚", sqlite3.OperationalError,
                 probe.migrate, target_version=SCHEMA_VERSION + 1)
    finally:
        database_module._MIGRATIONS = original
    t.check("回滚后探针表未残留", "p1_probe" not in probe.table_names(),
            str(probe.table_names()[-5:]))
    version_row = probe.conn.execute("SELECT MAX(version) FROM schema_migrations").fetchone()
    t.eq("回滚后版本停在 SCHEMA_VERSION", int(version_row[0]), SCHEMA_VERSION)
    t.eq("回滚后仍可继续迁移", probe.migrate(), [])
    probe.close()

    # 并发写：同一 Database 由多线程共享（check_same_thread=False + RLock）。
    threaded = h.database("p1_threads")

    def _worker(index: int) -> int:
        for slot in range(8):
            threaded.create_bot(f"p1thr{index}{slot}", 5610 + index * 10 + slot)
        return 8

    with ThreadPoolExecutor(max_workers=4) as pool:
        written = sum(pool.map(_worker, range(4)))
    t.eq("并发写入全部落库", written, 32)
    t.eq("并发写入条数正确", len(threaded.list_bots()), 32)

    # 锁：写事务持有期间读不阻塞；第二个写者按 busy_timeout 报错后恢复。
    db_a = h.database("p1_locks")
    db_a.create_bot("lock-holder", 5570)
    db_b = Database(db_a.path, busy_timeout_ms=100)
    try:
        db_a.conn.execute("BEGIN IMMEDIATE")
        db_a.create_bot("lock-inside", 5571)
        visible = db_b.conn.execute(
            "SELECT COUNT(*) FROM bots WHERE name = 'lock-holder'"
        ).fetchone()[0]
        t.eq("WAL 下写事务不阻塞读", int(visible), 1)
        started = time.monotonic()
        t.raises("第二个写者被锁拦截", sqlite3.OperationalError,
                 db_b.create_bot, "lock-blocked", 5572)
        waited = time.monotonic() - started
        t.check("busy_timeout 生效（不是立即失败）", waited >= 0.05, f"{waited:.3f}s")
        db_a.conn.execute("ROLLBACK")
        recovered = db_b.create_bot("lock-recovered", 5572)
        t.eq("回滚后写者恢复", recovered["name"], "lock-recovered")
        names = {row["name"] for row in db_a.list_bots()}
        t.check("被回滚的写入没有落库", "lock-inside" not in names, str(names))
        t.check("恢复后的写入对所有连接可见", "lock-recovered" in names, str(names))
    finally:
        if db_a.conn.in_transaction:
            db_a.conn.execute("ROLLBACK")
        db_b.close()

    # 在线备份：WAL 快照、0600、拒绝覆盖、完整性自检。
    source = h.database("p1_backup_src")
    source.create_bot("backup-original", 5560)
    first = backup_database(source, h.root / "p1-backup-1.db")
    t.eq("备份完整性自检", first["integrity"], "ok")
    t.eq("备份记录 schema 版本", first["schema_version"], SCHEMA_VERSION)
    t.check("备份 SHA-256 形状", re.fullmatch(r"[0-9a-f]{64}", first["sha256"]) is not None,
            first["sha256"][:16])
    t.eq("备份文件权限 0600",
         oct(os.stat(first["path"]).st_mode & 0o777), oct(0o600))
    t.raises("备份拒绝覆盖已存在目标", LedgerError,
             backup_database, source, first["path"])
    source.create_bot("backup-late", 5561)
    second = backup_database(source, h.root / "p1-backup-2.db")
    t.check("第二次备份独立落盘", second["sha256"] != first["sha256"], "same digest")

    dest = h.database("p1_restore_dest")
    dest.create_bot("restore-victim", 5562)
    dest.close()
    restored = restore_database(first["path"], dest.path)
    t.eq("恢复后完整性自检", restored["integrity"], "ok")
    t.check("恢复前快照保留", Path(restored["previous"]).is_file(), str(restored["previous"]))
    t.eq("恢复文件权限 0600",
         oct(os.stat(dest.path).st_mode & 0o777), oct(0o600))
    reopened = Database(dest.path)
    try:
        names = [row["name"] for row in reopened.list_bots()]
    finally:
        reopened.close()
    t.eq("恢复为备份时刻的快照", names, ["backup-original"])

    garbage = h.root / "p1-garbage.db"
    garbage.write_bytes(b"this is not a sqlite database at all")
    t.check("垃圾文件完整性不是 ok", check_integrity(garbage) != "ok",
            check_integrity(garbage)[:80])
    guard = h.database("p1_restore_guard")
    guard.create_bot("guard-bot", 5563)
    guard.close()
    t.raises("垃圾备份被拒且不触碰目标", LedgerError,
             restore_database, garbage, guard.path)
    guard_check = Database(guard.path)
    try:
        t.eq("被拒恢复不改动目标账本",
             [row["name"] for row in guard_check.list_bots()], ["guard-bot"])
    finally:
        guard_check.close()

    future = h.root / "p1-future.db"
    future.write_bytes(Path(first["path"]).read_bytes())
    future_conn = sqlite3.connect(str(future))
    try:
        future_conn.execute(
            "INSERT INTO schema_migrations (version, applied_at, description) VALUES (?, ?, ?)",
            (SCHEMA_VERSION + 1, 0.0, "future"),
        )
        future_conn.commit()
    finally:
        future_conn.close()
    t.eq("伪造高版本备份的版本号", _ledger_schema_version(future), SCHEMA_VERSION + 1)
    t.raises("高版本备份拒绝降级恢复", LedgerError,
             restore_database, future, guard.path)

    # 崩溃恢复：子进程在 WAL 写事务中途 os._exit(3)，重开后未提交事务回滚。
    crash_path = h.root / "p1_crash.db"
    script = (
        "import os, sys\n"
        f"sys.path.insert(0, {json.dumps(str(STUDIO_ROOT))})\n"
        "from app.database import Database\n"
        f"db = Database({json.dumps(str(crash_path))})\n"
        "db.migrate()\n"
        "db.create_bot('crashcommitted', 5590)\n"
        "db.conn.execute('BEGIN')\n"
        "db.create_bot('crashdirty', 5591)\n"
        "os._exit(3)\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, timeout=120,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    t.eq("崩溃子进程按预期非零退出", completed.returncode, 3)
    crash_db = Database(crash_path)
    try:
        crash_db.migrate()
        crash_names = [row["name"] for row in crash_db.list_bots()]
        integrity = crash_db.conn.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        crash_db.close()
    t.eq("WAL 崩溃后已提交数据保留", crash_names, ["crashcommitted"])
    t.eq("崩溃恢复后完整性 ok", integrity, "ok")


# ------------------------------------------------------------- P1-08 / P1-09
def _check_tool_isolation(t: SelfTest, h: Harness) -> None:
    t.section("p1:tool-isolation")
    engine = object.__new__(ToolLoopEngine)
    engine._tools = {}
    ToolLoopEngine._register_builtin_tools(engine)
    specs = {spec.name: spec for spec in engine.tools()}
    t.eq("内置工具集合", sorted(specs), ["read_file", "run_command", "send_message", "write_file"])
    t.eq("read_file 只读自动执行", specs["read_file"].mode, "auto")
    t.eq("read_file 能力码", specs["read_file"].capability, "file.read")
    for name in ("write_file", "run_command", "send_message"):
        t.eq(f"{name} 走审批模式", specs[name].mode, "approval")
    t.eq("write_file 资源声明", specs["write_file"].resource, ("file", "write"))
    t.eq("run_command 资源声明", specs["run_command"].resource, ("command", "execute"))
    t.eq("send_message 无本地资源声明", specs["send_message"].resource, None)
    t.eq("run_command 目标参数是命令", specs["run_command"].target_arg, "command")
    t.eq("write_file 目标参数是路径", specs["write_file"].target_arg, "path")
    t.eq("send_message 目标参数是会话", specs["send_message"].target_arg, "chat_ref")
    t.raises("非法工具名被注册层拒绝", ToolError, engine.register,
             ToolSpec(name="Bad Name", capability="x", description="", parameters={}))
    t.raises("过短工具名被注册层拒绝", ToolError, engine.register,
             ToolSpec(name="ab", capability="x", description="", parameters={}))

    # 工具返回数据大小受限：读文件执行器在 256 KiB 处拒绝，且小文件有正控制。
    # 执行器现在只接受分发层规范化后的绝对路径（含 realpath），这里显式走同一步。
    work = h.root / "p1toolread"
    work.mkdir()
    work_real = Path(os.path.realpath(str(work)))
    reader = object.__new__(ToolLoopEngine)
    (work / "small.txt").write_text("hello", encoding="utf-8")
    small = h.async_run(reader._exec_read_file, "p1bot",
                        {"path": str(work_real / "small.txt")})
    t.eq("小文件正常读回", (small.get("bytes"), small.get("content")), (5, "hello"))
    (work / "big.txt").write_text(
        "x" * (tool_loop_module.MAX_TOOL_CONTENT_BYTES + 1), encoding="utf-8")
    try:
        h.async_run(reader._exec_read_file, "p1bot",
                    {"path": str(work_real / "big.txt")})
        oversized = "read-ok"
    except ToolError as exc:
        oversized = exc.code
    t.eq("工具返回数据大小受限", oversized, "too_large")
    try:
        h.async_run(reader._exec_read_file, "p1bot", {"path": "small.txt"})
        relative = "read-ok"
    except ToolError as exc:
        relative = exc.code
    t.eq("执行器只接受已规范化的绝对路径", relative, "bad_path")


def _check_approvals(t: SelfTest) -> None:
    t.section("p1:approval")
    clock = {"now": 1000.0}
    secret = "p1-broker-secret"
    broker = ToolApprovalBroker(
        clock=lambda: clock["now"],
        ttl_seconds=30.0,
        max_pending_per_bot=2,
        secret_of=lambda: secret.encode("utf-8"),
    )
    first = broker.request("bot_a", "run_1", "write_file", "file.write",
                           target="/tmp/a.txt", digest="a" * 64)
    t.check("请求号形状正确", re.fullmatch(r"rq_[0-9a-f]{12}", first.id) is not None, first.id)
    t.eq("初始状态待签", first.status, "awaiting_user")
    second = broker.request("bot_a", "run_1", "run_command", "command.exec",
                            target="echo hi", digest="b" * 64)
    t.eq("单 Bot 待签上限生效",
         _policy_code(broker.request, "bot_a", "run_1", "write_file", "file.write"),
         "too_many_pending")
    t.eq("别的 Bot 不受这个上限影响",
         broker.request("bot_b", "run_2", "write_file", "file.write").bot_id, "bot_b")

    receipt = build_hmac_receipt(first.id, "approve", secret, at="2026-12-07T00:00:00Z")
    t.eq("跨 Bot 审批被拒",
         _policy_code(broker.verify_and_resolve, first.id, receipt, bot_id="bot_b"),
         "forbidden")
    t.eq("跨 Bot 被拒后仍是待签", broker.get(first.id).status, "awaiting_user")
    approved = broker.verify_and_resolve(first.id, receipt, bot_id="bot_a")
    t.eq("HMAC 审批通过", approved.status, "approved")
    t.eq("记录签名方式", approved.method, "hmac")
    t.eq("跨 Bot 不能消费", _policy_code(broker.consume, first.id, bot_id="bot_b"), "forbidden")
    t.eq("原 Bot 消费成功", broker.consume(first.id, bot_id="bot_a").status, "consumed")
    t.eq("同一审批不能消费第二次",
         _policy_code(broker.consume, first.id, bot_id="bot_a"), "not_approved")
    t.eq("回执请求号不匹配被拒",
         _policy_code(broker.verify_and_resolve, second.id,
                      build_hmac_receipt(first.id, "approve", secret), bot_id="bot_a"),
         "bad_receipt")
    t.eq("错误签名被拒",
         _policy_code(broker.verify_and_resolve, second.id,
                      build_hmac_receipt(second.id, "approve", "not-the-secret"), bot_id="bot_a"),
         "bad_signature")
    denied = broker.verify_and_resolve(
        second.id, build_hmac_receipt(second.id, "deny", secret), bot_id="bot_a"
    )
    t.eq("拒绝决策落为 denied", denied.status, "denied")
    t.eq("被拒审批不能消费", _policy_code(broker.consume, second.id), "not_approved")

    expiring = broker.request("bot_c", "run_3", "write_file", "file.write")
    clock["now"] += 31.0
    t.eq("超时后状态为 expired", broker.get(expiring.id).status, "expired")
    t.eq("超时审批不能放行",
         _policy_code(broker.verify_and_resolve, expiring.id,
                      build_hmac_receipt(expiring.id, "approve", secret)),
         "expired")
    t.eq("超时审批不能消费", _policy_code(broker.consume, expiring.id), "expired")
    t.check("超时统计可见", broker.status()["expired"] >= 1, str(broker.status()))


# ------------------------------------------------------------------- P1-10
def _check_guest(t: SelfTest) -> None:
    t.section("p1:guest")
    source = _read_text(STUDIO_ROOT / "app" / "guest_portal.py")
    t.check("访客门户存在且已加载", len(source) > 10_000, str(len(source)))
    control = "x Upload" + "File y"
    t.check("缺席断言仪器可用（正控制）",
            _contains(control, "Upload" + "File") and "Upload" + "File" in control, "control")
    for needle, label in (
        ("Upload" + "File", "上传文件接收"),
        ("mul" + "tipart", "multipart 解析"),
        ("request." + "files", "请求文件集合"),
        ("File" + "Response", "文件下载响应"),
    ):
        t.check(f"访客门户没有{label}", _contains(source, needle) is False, needle)


# ------------------------------------------------------------------ P3-TOCTOU
def _check_toctou(t: SelfTest, h: Harness) -> None:
    t.section("p1:toctou")
    work = h.root / "p1toctou"
    work.mkdir()
    outside = h.root / "p1outside"
    outside.mkdir()
    victim = outside / "secret.txt"
    victim.write_text("TOP_SECRET", encoding="utf-8")
    # 执行器只接受规范化路径；macOS 的 /var→/private/var 也要先展开。
    work_c = Path(os.path.realpath(str(work)))
    note = work_c / "note.txt"
    note.write_text("SAFE", encoding="utf-8")

    t.eq("当前平台走完整目录 fd 防护", safe_fs.SAFE_WALK, os.name == "posix")
    t.eq("安全读回普通文件", safe_fs.read_text_secure(str(note), max_bytes=4096), ("SAFE", 4))
    big = work_c / "big.txt"
    big.write_text("x" * 32, encoding="utf-8")
    t.eq("安全读保持字节上限",
         _safe_fs_code(safe_fs.read_text_secure, str(big), max_bytes=10), "too_large")

    # 授权后把最终分量换成指向白名单外的符号链接：必须拒绝而不是跟随。
    link = work_c / "link.txt"
    os.symlink(victim, link)
    t.eq("最终分量符号链接被拒",
         _safe_fs_code(safe_fs.read_text_secure, str(link), max_bytes=4096),
         "symlink_refused")
    t.eq("普通 POSIX 读仍看得到对照文件（仪器正控制）",
         victim.read_text(encoding="utf-8"), "TOP_SECRET")

    # 授权后把中间目录换成符号链接：逐段 O_NOFOLLOW 必须拦住。
    sub = work_c / "sub"
    sub.mkdir()
    (sub / "inside.txt").write_text("INSIDE", encoding="utf-8")
    sub.rename(work_c / "sub-real")
    os.symlink(outside, sub)
    t.eq("中间目录被换成符号链接被拒",
         _safe_fs_code(safe_fs.read_text_secure, str(work_c / "sub" / "inside.txt"),
                       max_bytes=4096),
         "symlink_refused")

    # 写入目标被换成符号链接：不许触碰白名单外文件。
    write_link = work_c / "write-link.txt"
    os.symlink(victim, write_link)
    t.eq("写入不跟随符号链接",
         _safe_fs_code(safe_fs.write_bytes_secure, str(write_link), b"PWNED"),
         "symlink_refused")
    t.eq("白名单外文件未被改写", victim.read_text(encoding="utf-8"), "TOP_SECRET")

    # 正控制 + 权限：嵌套目录与文件按最小权限创建。
    target = work_c / "nested" / "deep" / "out.txt"
    safe_fs.write_bytes_secure(str(target), b"payload")
    t.eq("安全写入内容正确", target.read_text(encoding="utf-8"), "payload")
    t.eq("新文件权限 0600", stat.S_IMODE(target.stat().st_mode), 0o600)
    t.eq("新建目录权限 0700", stat.S_IMODE((work_c / "nested").stat().st_mode), 0o700)

    # 真实竞态：另一线程反复在「普通文件 / 符号链接」之间切换，读侧只能
    # 读到 SAFE 或安全拒绝，绝不允许读到白名单外内容。
    flip = work_c / "flip.txt"
    flip.write_text("SAFE", encoding="utf-8")
    stop = threading.Event()

    def flipper() -> None:
        # 原子发布：先把内容/链接完整写到临时名，再 rename 覆盖 flip。
        # 读侧因此只会看到「完整 SAFE 文件」或「符号链接（拒绝）」，不会
        # 撞上 unlink→write 之间「已创建、内容为空」的瞬时窗口。
        link_tmp = work_c / "flip.link.tmp"
        file_tmp = work_c / "flip.file.tmp"
        while not stop.is_set():
            try:
                try:
                    os.unlink(link_tmp)
                except OSError:
                    pass
                os.symlink(victim, link_tmp)
                os.replace(link_tmp, flip)
            except OSError:
                pass
            try:
                file_tmp.write_text("SAFE", encoding="utf-8")
                os.replace(file_tmp, flip)
            except OSError:
                pass

    thread = threading.Thread(target=flipper, daemon=True)
    thread.start()
    leaked = 0
    handled = 0
    good = 0
    unexpected = 0
    try:
        for _ in range(150):
            try:
                text, _size = safe_fs.read_text_secure(str(flip), max_bytes=4096)
                if text == "TOP_SECRET":
                    leaked += 1
                elif text == "SAFE":
                    good += 1
                else:
                    unexpected += 1
            except safe_fs.SafeFsError:
                handled += 1
    finally:
        stop.set()
        thread.join(timeout=5.0)
    t.eq("竞态读从未读到白名单外内容", leaked, 0)
    t.eq("竞态探测每次都有确定结果（正控制）", (good + handled, unexpected), (150, 0))

    # 平台降级路径也必须拒绝符号链接，且打开后同一性校验可识破换包。
    t.eq("降级读回普通文件",
         safe_fs._read_degraded(str(note), 4096), ("SAFE", 4))
    t.eq("降级读拒绝符号链接",
         _safe_fs_code(safe_fs._read_degraded, str(link), 4096), "symlink_refused")
    t.eq("降级写拒绝符号链接",
         _safe_fs_code(safe_fs._write_degraded, str(write_link), b"X"), "symlink_refused")
    t.eq("降级下白名单外文件仍未被改写", victim.read_text(encoding="utf-8"), "TOP_SECRET")
    other_stat = os.stat(work_c / "big.txt", follow_symlinks=False)
    t.eq("open 后同一性校验能识破换包",
         _safe_fs_code(safe_fs._open_degraded, str(note), os.O_RDONLY, other_stat),
         "race_detected")

    # 静态闸门：执行器不得在授权之后二次 resolve；分发层必须先规范化。
    source = _read_text(STUDIO_ROOT / "app" / "tool_loop.py")
    read_block = source[source.index("async def _exec_read_file"):
                        source.index("async def _exec_write_file")]
    write_block = source[source.index("async def _exec_write_file"):
                         source.index("async def _exec_command")]
    t.eq("读执行器块内不再二次 resolve", "canonical_path(" in read_block, False)
    t.eq("写执行器块内不再二次 resolve", "canonical_path(" in write_block, False)
    dispatch = source[source.index("async def _handle_call"):
                      source.index("async def _process_queue")]
    t.eq("分发层在授权前规范化文件目标", "canonical_path(" in dispatch, True)


# ------------------------------------------------------------ P3-runtime-lock
def _check_runtime_lock(t: SelfTest, h: Harness) -> None:
    t.section("p1:runtime-lock")
    data_dir = h.root / "p1lock"
    first = RuntimeLock(data_dir, purpose="serve").acquire()
    try:
        t.eq("锁文件名固定", first.path.name, "studio-runtime.lock")
        t.eq("锁文件记录了持有者 pid", str(os.getpid()) in first.path.read_text(encoding="utf-8"), True)
        t.eq("同进程第二把锁被拒",
             _lock_code(RuntimeLock(data_dir, purpose="probe").acquire),
             "RuntimeLockError")
        script = (
            "import sys\n"
            "from app.runtime_lock import RuntimeLock, RuntimeLockError\n"
            "try:\n"
            "    RuntimeLock(sys.argv[1], purpose='probe').acquire()\n"
            "except RuntimeLockError:\n"
            "    sys.exit(7)\n"
            "sys.exit(0)\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", script, str(data_dir)],
            cwd=str(STUDIO_ROOT), capture_output=True, text=True, timeout=60,
        )
        t.eq("另一进程拿不到同一数据目录的锁", proc.returncode, 7)
    finally:
        first.release()
    again = RuntimeLock(data_dir, purpose="serve").acquire()
    try:
        t.eq("释放后可以重新获取", again.held, True)
    finally:
        again.release()
    t.eq("释放后锁文件被清空", again.path.read_text(encoding="utf-8"), "")

    original_fcntl = runtime_lock_module.fcntl
    warned: List[str] = []
    try:
        runtime_lock_module.fcntl = None  # 模拟没有 fcntl 的平台
        degraded = RuntimeLock(h.root / "p1lock-degraded", warn=warned.append).acquire()
        try:
            t.eq("无 fcntl 平台显式降级并告警",
                 (degraded.degraded, bool(warned)), (True, True))
        finally:
            degraded.release()
    finally:
        runtime_lock_module.fcntl = original_fcntl

    # cmd_serve 必须全生命周期持锁；cmd_restore 在服务运行时必须被拒绝。
    conf = h.settings(STUDIO_DATA_DIR=str(h.root / "p1serve"))
    calls: Dict[str, Any] = {}

    def fake_run(app: Any, **kwargs: Any) -> None:
        calls["restore_rc"] = main_module.cmd_restore(conf, str(h.root / "missing.db"))
        calls["second"] = _lock_code(RuntimeLock(conf.data_dir, purpose="probe").acquire)
        calls["kwargs"] = dict(kwargs)
        calls["app"] = app

    import uvicorn

    original_run = uvicorn.run
    original_app = main_module.create_app
    original_logging = main_module.configure_logging
    try:
        uvicorn.run = fake_run  # type: ignore[assignment]
        main_module.create_app = lambda settings: "fake-app"  # type: ignore[assignment]
        main_module.configure_logging = lambda **kwargs: None  # type: ignore[assignment]
        rc = main_module.cmd_serve(conf)
    finally:
        uvicorn.run = original_run  # type: ignore[assignment]
        main_module.create_app = original_app  # type: ignore[assignment]
        main_module.configure_logging = original_logging  # type: ignore[assignment]
    t.eq("cmd_serve 正常退出", rc, 0)
    t.eq("cmd_serve 运行期间持有单实例锁", calls.get("second"), "RuntimeLockError")
    t.eq("服务运行期间拒绝 restore", calls.get("restore_rc"), 1)
    t.check("uvicorn 未开启多 worker", "workers" not in (calls.get("kwargs") or {}),
            str(calls.get("kwargs")))
    probe = RuntimeLock(conf.data_dir, purpose="probe").acquire()
    try:
        t.eq("cmd_serve 退出后释放锁", probe.held, True)
    finally:
        probe.release()

    held = RuntimeLock(conf.data_dir, purpose="serve").acquire()
    try:
        t.eq("已有实例时第二个 cmd_serve 被拒", main_module.cmd_serve(conf), 75)
    finally:
        held.release()


# ---------------------------------------------------------------- P3-upgrade
def _check_upgrade_path(t: SelfTest, h: Harness) -> None:
    t.section("p1:migrations")
    legacy_path = h.root / "p1_legacy_v12.db"
    legacy = Database(legacy_path)
    seeded = legacy.migrate(target_version=12)
    t.eq("基线库按需迁到 schema 12",
         (len(seeded), seeded[-1] if seeded else 0), (12, 12))
    legacy.conn.execute(
        "INSERT INTO bots (id, name, display_name, port, status, contact_address,"
        " permanent_link, bot_token, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ("bot_legacy", "legacy", "Legacy", 5590, "draft", "", "", "legacy-token", 1.0, 1.0),
    )
    legacy.conn.commit()
    t.eq("基线库自己报告版本 12", legacy.schema_version(), 12)
    legacy.close()

    upgraded = Database(legacy_path)
    try:
        applied = upgraded.migrate()
        t.eq("12→17 迁移链全部应用", (len(applied), applied[-1] if applied else 0), (5, 17))
        t.eq("升级后版本为 17", upgraded.schema_version(), 17)
        row = upgraded.conn.execute(
            "SELECT name, bot_token, bot_token_hash FROM bots WHERE id = ?",
            ("bot_legacy",),
        ).fetchone()
        t.eq("旧版本数据原样保留", (row["name"], row["bot_token"]), ("legacy", "legacy-token"))
        t.eq("升级新增列取默认值", row["bot_token_hash"], "")
        t.eq("升级后重复迁移是幂等的", upgraded.migrate(), [])
        t.eq("升级后账本仍可正常读写",
             [item["name"] for item in upgraded.list_bots()], ["legacy"])
    finally:
        upgraded.close()

    # 迁移中途被强杀：SQLite 事务必须整体回滚，版本停在 12，重启后可续迁。
    kill_path = h.root / "p1_kill_migration.db"
    seed = Database(kill_path)
    seed.migrate(target_version=12)
    seed.close()
    script = (
        "import os, sys\n"
        f"sys.path.insert(0, {json.dumps(str(STUDIO_ROOT))})\n"
        "from app import database as database_module\n"
        "from app.database import Database\n"
        f"db = Database({json.dumps(str(kill_path))})\n"
        "db.conn.create_function('p1_kill', 0, lambda: os._exit(9))\n"
        "never = database_module._MIGRATIONS\n"
        "database_module._MIGRATIONS = [m for m in never if m[0] <= 12] + [\n"
        "    (13, 'kill-probe', ('CREATE TABLE p1_kill_probe (x INTEGER)', 'SELECT p1_kill()'))\n"
        "]\n"
        "db.migrate(target_version=13)\n"
        "sys.exit(0)\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(STUDIO_ROOT), capture_output=True, text=True, timeout=60,
    )
    t.eq("迁移执行中途进程被强杀", proc.returncode, 9)
    recovered = Database(kill_path)
    try:
        t.eq("中断迁移整体回滚：版本停在 12", recovered.schema_version(), 12)
        t.eq("中断迁移的建表没有残留", "p1_kill_probe" in recovered.table_names(), False)
        follow = recovered.migrate()
        t.eq("中断后可继续迁移到 17", (len(follow), follow[-1] if follow else 0), (5, 17))
    finally:
        recovered.close()


def group_p1_hardening(test: SelfTest, h: Harness) -> None:
    """P1 十项加固的回归闸门；全部打在真实实现上（Docker 仅静态）。"""
    _check_docker(test, h)
    _check_redos(test, h)
    _check_cron(test)
    _check_paths(test, h)
    _check_shell(test, h)
    _check_ssrf(test, h)
    _check_database(test, h)
    _check_upgrade_path(test, h)
    _check_tool_isolation(test, h)
    _check_approvals(test)
    _check_guest(test)
    _check_toctou(test, h)
    _check_runtime_lock(test, h)


GROUPS = {"p1_hardening": group_p1_hardening}
