"""``capp_t`` 能力范围与离线发行包自检。

两组分开钉死两条链路：

* ``capability_scope``：词法/规范化、Dispatcher 交集语义（画像白名单与
  ``resource_gate`` 都不能复活范围外调用）、工具循环的硬阻断与会话级范围、
  审计只落能力名与 ``domain:action`` 而不落路径。
* ``release_packaging``：``VERSION`` 与 ``/api/health``、``/api/admin/status``
  一致；``scripts/build-release.sh`` 只收 git 跟踪文件、排除未跟踪哨兵，
  清单计数与归档实际文件数一致，``SHA256SUMS.txt`` 能被第二种仪器（hashlib）复核。

所有断言离线执行；打包组会在 Harness 临时目录生成归档，不触碰仓库 ``dist/``。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import tarfile
from pathlib import Path
from typing import Any, Dict, List

from .capability_dispatcher import RESOURCE_PROOF, CapabilityDispatcher
from .capability_scope import (
    MAX_GRANTS,
    CapabilityScopeEnforcer,
    ScopeError,
    grants_of,
)
from .database import Database, LedgerError
from .selftest import Harness, SelfTest
from .selftest_tooling import _bind, _engine, _profile, _reply, _replies, _workspace
from .tool_loop import ToolError
from .version import FALLBACK_VERSION, VERSION_FILE, VERSION_RE, read_version

GROUP_SCOPE = "capability_scope"
GROUP_RELEASE = "release_packaging"


def _scope_code(expression: Any) -> str:
    try:
        CapabilityScopeEnforcer.parse(expression)
    except ScopeError as exc:
        return exc.code
    return ""


def _grammar(test: SelfTest) -> None:
    t = test
    t.eq("示例文件范围可解析", _scope_code("file:read:/workspace/*"), "")
    t.eq("示例网络范围可解析", _scope_code("net:https:api.telegram.org"), "")
    t.eq("示例 IM 范围可解析", _scope_code("im:send:telegram"), "")
    t.eq("空声明等于不设范围", len(CapabilityScopeEnforcer.parse("")), 0)
    t.eq("None 等于不设范围", bool(CapabilityScopeEnforcer.parse(None)), False)
    t.eq("列表声明按逗号合并",
         CapabilityScopeEnforcer.parse(["file:read:/a/*", "im:send:telegram"]).canonical(),
         "file:read:/a/*,im:send:telegram")
    t.eq("规范化去空白与大小写",
         CapabilityScopeEnforcer.parse(" FILE : READ : /tmp/x ,NET:https:API.Telegram.ORG ").canonical(),
         "file:read:/tmp/x,net:https:api.telegram.org")
    t.eq("通配声明保留原样", CapabilityScopeEnforcer.parse("*:*:*").canonical(), "*:*:*")

    for expression, code in (
        ("file:read", "bad_shape"),
        ("file:read:relative/*", "bad_pattern"),
        ("file:read:/a/../b", "bad_pattern"),
        ("file:read:/a/*;rm -rf /", "bad_pattern"),
        ("shell:run:*", "unknown_domain"),
        ("file:delete:/a/*", "unknown_action"),
        ("command:exec:git;rm -rf /", "bad_pattern"),
        ("net:https:evil.example/path", "bad_pattern"),
        ("file:read:/a/*,", "empty_grant"),
    ):
        t.eq(f"非法声明 {expression!r} 报 {code}", _scope_code(expression), code)
    t.eq("非字符串声明被拒绝", _scope_code(5), "bad_type")
    t.eq("超过 32 条被拒绝", _scope_code(",".join(["file:read:/a/*"] * (MAX_GRANTS + 1))), "too_many")
    t.eq("超过 2048 字符被拒绝",
         _scope_code(",".join([f"file:read:/{'a' * 190}/*"] * MAX_GRANTS)), "too_long")

    enforcer = CapabilityScopeEnforcer.parse(
        "file:read:/workspace/*,net:https:*.telegram.org,im:send:telegram,"
        "command:exec:git *,calendar:write:*"
    )
    t.eq("授权条数", len(enforcer), 5)
    t.eq("文件范围内放行",
         enforcer.check("file.read", target="/workspace/a/b.txt").allowed, True)
    t.eq("文件范围外拒绝",
         enforcer.check("file.read", target="/etc/passwd").allowed, False)
    t.eq("文件写入不在只读范围",
         enforcer.check("file.write", target="/workspace/a.txt").allowed, False)
    t.eq("网络子域通配命中",
         enforcer.check("network.request", target="https://smp1.telegram.org/x").allowed, True)
    t.eq("网络 scheme 不符拒绝",
         enforcer.check("network.request", target="http://smp1.telegram.org/x").allowed, False)
    t.eq("IM 平台命中", enforcer.check("message.reply", target="telegram:42").allowed, True)
    t.eq("IM 其它平台拒绝",
         enforcer.check("message.reply", target="whatsapp:42").allowed, False)
    t.eq("命令前缀命中", enforcer.check("command.exec", target="git status").allowed, True)
    t.eq("命令越界拒绝",
         enforcer.check("command.exec", target="rm -rf /").allowed, False)
    t.eq("粗粒度动作命中", enforcer.check("calendar.propose").allowed, True)
    t.eq("未登记能力 fail closed", enforcer.check("quantum.teleport").allowed, False)
    t.eq("无目标只匹配 *",
         CapabilityScopeEnforcer.parse("calendar:write:*").check("calendar.cancel").allowed, True)
    t.eq("无目标不匹配具体模式",
         CapabilityScopeEnforcer.parse("calendar:write:2026-12-01").check("calendar.cancel").allowed,
         False)
    t.eq("授权清单可导出", [g["domain"] for g in grants_of("file:read:/a/*")], ["file"])


def _dispatcher(test: SelfTest, h: Harness) -> None:
    t = test
    conf = h.settings()
    db = h.database("release_scope")
    bot = db.create_bot("scopebot", 5630)
    bot_id = str(bot["id"])
    workspace = _workspace(conf, bot_id)
    inside = workspace / "notes.txt"
    inside.write_text("in scope\n", encoding="utf-8")
    outside = h.root / "release-scope-outside.txt"
    outside.write_text("out of scope\n", encoding="utf-8")
    profile = {"permissions": {
        "allowed_capabilities": ["file.read", "file.write", "command.exec"],
        "allowed_paths": [str(h.root)],
        "allowed_commands": ["git status"],
    }}
    gate = CapabilityDispatcher(db)

    def read(target: Path, **kwargs: Any):
        return gate.authorize(
            "file.read", bot_id=bot_id, target=str(target), profile=profile, **kwargs
        )

    base_in = read(inside)
    base_out = read(outside)
    t.eq("无范围时画像白名单放行工作区", base_in.allowed, True)
    t.eq("无范围时画像白名单放行外部路径", base_out.allowed, True)
    t.eq("无范围时不写范围审计",
         db.admin_audit_count(bot_id=bot_id, action="capability.scope_violation"), 0)

    set_result = db.set_bot_capability_scope(bot_id, f"file:read:{workspace}/*")
    t.eq("写入范围返回 scoped", set_result["scoped"], True)
    t.eq("Bot 令牌状态带范围",
         db.bot_token_status(bot_id)["capability_scope"], set_result["capability_scope"])

    t.eq("范围内调用仍放行", read(inside).allowed, True)
    blocked = read(outside)
    t.eq("范围外调用被硬阻断", blocked.allowed, False)
    t.eq("阻断原因为 scope_violation", blocked.reason, "scope_violation")
    t.eq("阻断详情只记 domain:action", blocked.detail, "file:read")
    t.eq("阻断不保留一次性凭证", blocked.proof, "")

    write = gate.authorize(
        "file.write", bot_id=bot_id, target=str(workspace / "result.txt"),
        profile=profile, proof=(RESOURCE_PROOF,),
    )
    t.eq("resource_gate 不能复活范围外写入", write.allowed, False)
    t.eq("放行签名后的原因仍是 scope_violation", write.reason, "scope_violation")
    command = gate.authorize(
        "command.exec", bot_id=bot_id, target="git status", profile=profile,
    )
    t.eq("画像允许的命令仍被范围阻断", command.allowed, False)
    t.eq("命令阻断详情为 command:exec", command.detail, "command:exec")

    base_denied = gate.authorize(
        "file.write", bot_id=bot_id, target=str(outside),
        profile={"permissions": {}},
    )
    t.eq("画像先拒绝时保持原原因", base_denied.reason, "resource_not_allowed")
    t.eq("画像拒绝不冒充范围审计",
         db.admin_audit_count(bot_id=bot_id, action="capability.scope_violation"), 3)

    rows = db.list_admin_audit(bot_id=bot_id, action="capability.scope_violation")
    t.eq("每次范围阻断写一条审计", len(rows), 3)
    t.eq("审计只覆盖被阻断的能力",
         sorted(row["target"] for row in rows), ["command.exec", "file.read", "file.write"])
    t.eq("审计字段只有能力名", sorted(rows[0]["fields"]), ["capability"])
    t.eq("审计详情不含路径", str(workspace) in json.dumps(rows, ensure_ascii=False), False)

    rich = (
        f"file:read:{workspace}/*,net:https:api.telegram.org,im:send:telegram,"
        "command:exec:git *,calendar:write:*"
    )
    db.set_bot_capability_scope(bot_id, rich)
    net_profile = {"permissions": {"allowed_domains": ["api.telegram.org", "evil.example"]}}
    t.eq("网络范围命中放行",
         gate.authorize("network.request", bot_id=bot_id,
                        target="https://api.telegram.org/bot1", profile=net_profile).allowed, True)
    net_bad = gate.authorize("network.request", bot_id=bot_id,
                             target="https://evil.example/x", profile=net_profile)
    t.eq("网络范围外拒绝", net_bad.allowed, False)
    t.eq("网络阻断详情带 scheme", net_bad.detail, "net:https")
    net_scheme = gate.authorize("network.request", bot_id=bot_id,
                                target="http://api.telegram.org/x", profile=net_profile)
    t.eq("scheme 不符同样拒绝", net_scheme.detail, "net:http")
    t.eq("IM 平台范围放行",
         gate.authorize("message.reply", bot_id=bot_id, target="telegram:42").allowed, True)
    t.eq("IM 其它平台拒绝",
         gate.authorize("message.reply", bot_id=bot_id, target="whatsapp:42").allowed, False)
    t.eq("命令范围放行",
         gate.authorize("command.exec", bot_id=bot_id, target="git status",
                        profile=profile).allowed, True)

    explicit = read(outside, capp_t=f"file:read:{workspace}/*")
    t.eq("显式会话范围与库内范围都生效", explicit.allowed, False)
    invalid = read(inside, capp_t="bogus")
    t.eq("非法显式范围 fail closed", invalid.detail, "invalid:bad_shape")
    t.eq("非法显式范围不放行", invalid.allowed, False)
    star = read(outside, capp_t="*:*:*")
    t.eq("显式全权不覆盖库内范围", star.allowed, False)
    t.eq("显式全权详情为库内约束", star.detail, "file:read")

    other = db.create_bot("scopebot2", 5631)
    other_id = str(other["id"])
    t.eq("未设范围的 Bot 不受影响",
         gate.authorize("message.reply", bot_id=other_id, target="telegram:42").allowed, True)
    t.eq("显式范围可单独收窄",
         gate.authorize("message.reply", bot_id=other_id, target="telegram:42",
                        capp_t="file:read:/tmp/*").allowed, False)
    t.eq("显式范围放行列举平台",
         gate.authorize("message.reply", bot_id=other_id, target="telegram:42",
                        capp_t="im:send:telegram").allowed, True)

    try:
        db.set_bot_capability_scope(bot_id, "file:read:relative/*")
        t.check("账本拒绝非法范围", False, "非法声明写入成功")
    except LedgerError as exc:
        t.contains("账本拒绝非法范围并报原因码", str(exc), "bad_pattern")
    try:
        db.set_bot_capability_scope("bot_absent", "file:read:/tmp/*")
        t.check("未知 Bot 写入被拒绝", False, "未知 Bot 写入成功")
    except LedgerError:
        t.check("未知 Bot 写入被拒绝", True)

    t.eq("清空范围恢复画像行为",
         db.set_bot_capability_scope(bot_id, "")["capability_scope"], "")
    t.eq("清空后外部路径放行", read(outside).allowed, True)
    t.eq("清空后令牌状态范围为空", db.bot_token_status(bot_id)["capability_scope"], "")
    t.eq("越界审计累计九条",
         db.admin_audit_count(bot_id=bot_id, action="capability.scope_violation"), 9)


def _tool_loop_scope(test: SelfTest, h: Harness) -> None:
    t = test
    conf = h.settings()
    db = h.database("release_loop")
    db.attach_field_cipher(_cipher(conf))
    outside = h.root / "release-loop-outside.txt"
    outside.write_text("outside\n", encoding="utf-8")

    bot = db.create_bot("scopeloop", 5632)
    bot_id = str(bot["id"])
    workspace = _workspace(conf, bot_id)
    (workspace / "notes.txt").write_text("inside\n", encoding="utf-8")
    _profile(db, bot_id, {
        "allowed_capabilities": ["file.read"],
        "allowed_paths": [str(h.root)],
    })
    db.set_bot_capability_scope(bot_id, f"file:read:{workspace}/*")
    pushes: List[Dict[str, Any]] = []

    async def record_push(_bot_id: str, approval: Dict[str, Any]) -> bool:
        pushes.append(dict(approval))
        return True

    transport = _replies(
        _reply(calls=[("read_file", {"path": str(outside)})]),
        _reply("不应到达"),
    )
    engine, registry = _engine(db, conf, transport, push=record_push)
    _bind(registry, bot_id, "scope-provider")
    denied = h.async_run(engine.run, bot_id, "读取外部文件", correlation_id="corr-scope-deny")
    t.eq("越界工具调用终止循环", denied["status"], "denied")
    t.eq("越界错误码 capability_denied", denied["error"], "capability_denied")
    t.contains("终止提示说明 scope_violation", denied["notice"], "scope_violation")
    t.eq("越界不推审批卡", pushes, [])
    t.eq("越界不登记审批", engine.broker.status()["total"], 0)
    t.eq("越界没有工具执行事件",
         any(event["kind"] == "tool_call" for event in denied["events"]), False)
    decision = [event for event in denied["events"] if event["kind"] == "decision"][0]
    t.eq("决策事件原因是 scope_violation", decision["reason"], "scope_violation")
    t.eq("越界后模型只收到一次调用", len(transport.calls), 1)
    run = db.get_tool_loop_run(denied["run_id"])
    t.eq("库内范围不写入会话状态", run["state"].get("capp_t"), "")
    t.eq("工具循环越界写入审计",
         db.admin_audit_count(bot_id=bot_id, action="capability.scope_violation"), 1)

    inside_transport = _replies(
        _reply(calls=[("read_file", {"path": "notes.txt"})]),
        _reply("读取完成"),
    )
    engine2, registry2 = _engine(db, conf, inside_transport)
    _bind(registry2, bot_id, "scope-provider-2")
    allowed = h.async_run(engine2.run, bot_id, "读取工作区文件", correlation_id="corr-scope-in")
    t.eq("范围内调用走完循环", allowed["status"], "completed")
    t.eq("范围内结论返回", allowed["content"], "读取完成")
    tool_messages = [
        message for message in db.get_tool_loop_run(allowed["run_id"])["state"]["messages"]
        if message["role"] == "tool"
    ]
    t.contains("范围内工具结果回喂", tool_messages[0]["content"], "inside")

    session_bot = db.create_bot("scopeloop2", 5633)
    session_id = str(session_bot["id"])
    session_ws = _workspace(conf, session_id)
    (session_ws / "notes.txt").write_text("session\n", encoding="utf-8")
    _profile(db, session_id, {
        "allowed_capabilities": ["file.read"],
        "allowed_paths": [str(h.root)],
    })
    session_transport = _replies(
        _reply(calls=[("read_file", {"path": str(outside)})]),
        _reply("不应到达"),
    )
    session_engine, session_registry = _engine(db, conf, session_transport)
    _bind(session_registry, session_id, "session-provider")
    session_denied = h.async_run(
        session_engine.run, session_id, "读取外部文件",
        correlation_id="corr-session-deny", capp_t=f"file:read:{session_ws}/*",
    )
    t.eq("会话级范围同样硬阻断", session_denied["status"], "denied")
    t.eq("会话级范围写入运行状态",
         db.get_tool_loop_run(session_denied["run_id"])["state"].get("capp_t"),
         f"file:read:{session_ws}/*")
    t.eq("会话范围不放行未列举域",
         session_engine.dispatcher.authorize(
             "message.reply", bot_id=session_id, target="telegram:42",
             capp_t=f"file:read:{session_ws}/*",
         ).allowed, False)
    try:
        h.async_run(session_engine.run, session_id, "非法范围", capp_t="bogus")
        t.check("工具循环拒绝非法 capp_t", False, "非法 capp_t 被接受")
    except ToolError as exc:
        t.eq("非法 capp_t 错误码", exc.code, "bad_capp_t")

    write_bot = db.create_bot("scopewrite", 5634)
    write_id = str(write_bot["id"])
    write_ws = _workspace(conf, write_id)
    _profile(db, write_id, {
        "allowed_capabilities": ["file.write"],
        "allowed_paths": [str(write_ws)],
    })
    db.set_bot_capability_scope(write_id, f"file:read:{write_ws}/*")
    write_pushes: List[Dict[str, Any]] = []

    async def record_write_push(_bot_id: str, approval: Dict[str, Any]) -> bool:
        write_pushes.append(dict(approval))
        return True

    write_transport = _replies(
        _reply(calls=[("write_file", {"path": "result.txt", "content": "x"})]),
        _reply("不应到达"),
    )
    write_engine, write_registry = _engine(db, conf, write_transport, push=record_write_push)
    _bind(write_registry, write_id, "write-scope-provider")
    write_denied = h.async_run(write_engine.run, write_id, "写入文件",
                               correlation_id="corr-write-scope")
    t.eq("范围外写操作直接拒绝而非挂起", write_denied["status"], "denied")
    t.eq("范围外写操作不推审批卡", write_pushes, [])
    t.eq("范围外写操作不落盘", (write_ws / "result.txt").exists(), False)

    resume_bot = db.create_bot("scoperesume", 5635)
    resume_id = str(resume_bot["id"])
    resume_ws = _workspace(conf, resume_id)
    _profile(db, resume_id, {
        "allowed_capabilities": ["file.write"],
        "allowed_paths": [str(resume_ws)],
    })
    db.set_bot_capability_scope(resume_id, f"file:write:{resume_ws}/*")
    resume_pushes: List[Dict[str, Any]] = []

    async def record_resume_push(_bot_id: str, approval: Dict[str, Any]) -> bool:
        resume_pushes.append(dict(approval))
        return True

    resume_transport = _replies(
        _reply(calls=[("write_file", {"path": "result.txt", "content": "approved"})]),
        _reply("不应到达"),
    )
    resume_engine, resume_registry = _engine(
        db, conf, resume_transport, push=record_resume_push
    )
    _bind(resume_registry, resume_id, "resume-provider")
    pending = h.async_run(resume_engine.run, resume_id, "写入结果",
                          correlation_id="corr-resume-scope")
    t.eq("范围内写操作先挂起", pending["status"], "awaiting_user")
    t.eq("挂起时推一张审批卡", len(resume_pushes), 1)
    request_id = str(pending.get("request_id") or "")
    db.set_bot_capability_scope(resume_id, f"file:write:{resume_ws}/allowed/*")
    from .resource_policy import build_hmac_receipt

    receipt = build_hmac_receipt(
        request_id, "approve", conf.ensure_a2a_secret(), at="2026-11-30T00:00:00Z"
    )
    resumed = h.async_run(resume_engine.resume, resume_id, request_id, receipt)
    t.eq("审批期间收窄范围后放行被拒", resumed["status"], "denied")
    t.eq("恢复时范围复核失败错误码", resumed["error"], "capability_denied")
    t.contains("恢复提示说明范围原因", resumed["notice"], "scope_violation")
    t.eq("范围复核失败不落盘", (resume_ws / "result.txt").exists(), False)


def _cipher(conf: Any) -> Any:
    from .field_crypto import cipher_from_settings

    return cipher_from_settings(conf)


def _version(test: SelfTest, h: Harness) -> None:
    t = test
    root = Path(__file__).resolve().parents[2]
    raw_version = (root / "VERSION").read_text(encoding="utf-8").strip()
    t.eq("VERSION 文件存在且为语义版本", bool(VERSION_RE.match(raw_version)), True)
    t.eq("VERSION 文件路径指向仓库根", VERSION_FILE.name, "VERSION")
    t.eq("运行时版本取 VERSION", read_version(), raw_version)
    t.eq("缺失文件回退内置版本", read_version(root / "VERSION.absent"), FALLBACK_VERSION)
    invalid = h.root / "VERSION.invalid"
    invalid.write_text("v1\n", encoding="utf-8")
    t.eq("非法版本回退内置版本", read_version(invalid), FALLBACK_VERSION)
    t.eq("合法预发布版本被接受", bool(VERSION_RE.match("1.2.3-rc.1")), True)

    stack = h.stack("release_routes")
    client, _built = h.client(stack)
    health = client.get("/api/health")
    t.eq("健康检查可匿名访问", health.status_code, 200)
    t.eq("健康检查带版本", health.json().get("version"), raw_version)
    t.eq("健康检查标记回环", health.json().get("loopback_only"), True)
    t.eq("healthz 与 api/health 版本一致",
         client.get("/healthz").json().get("version"), health.json().get("version"))
    t.eq("管理状态要求令牌", client.get("/api/admin/status").status_code, 401)
    status = client.get("/api/admin/status", headers=h.auth())
    t.eq("管理状态可读", status.status_code, 200)
    body = status.json()
    t.eq("管理状态版本一致", body.get("version"), raw_version)
    t.eq("管理状态 schema 版本", body.get("schema_version"), 15)
    t.eq("管理状态附能力闸健康", isinstance(body.get("capabilities"), dict), True)

    bot = stack.db.create_bot("scoperoute", 5637)
    bot_id = str(bot["id"])
    t.eq("范围接口要求令牌",
         client.get(f"/api/admin/bots/{bot_id}/scope").status_code, 401)
    missing = client.get("/api/admin/bots/bot_absent/scope", headers=h.auth())
    t.eq("未知 Bot 范围 404", missing.status_code, 404)
    empty = client.get(f"/api/admin/bots/{bot_id}/scope", headers=h.auth())
    t.eq("初始范围为空", empty.json().get("scoped"), False)
    bad = client.put(f"/api/admin/bots/{bot_id}/scope",
                     headers=h.auth(), json={"capp_t": "file:read:relative/*"})
    t.eq("非法范围 PUT 400", bad.status_code, 400)
    t.contains("非法范围说明原因", str(bad.json().get("description")), "bad_pattern")
    no_field = client.put(f"/api/admin/bots/{bot_id}/scope",
                          headers=h.auth(), json={"other": 1})
    t.eq("缺少 capp_t 字段 400", no_field.status_code, 400)
    put = client.put(f"/api/admin/bots/{bot_id}/scope",
                     headers=h.auth(), json={"capp_t": "file:read:/tmp/*,im:send:telegram"})
    t.eq("范围 PUT 成功", put.status_code, 200)
    t.eq("范围 PUT 返回规范化声明",
         put.json().get("capability_scope"), "file:read:/tmp/*,im:send:telegram")
    t.check("范围 PUT 返回审计号", int(put.json().get("audit_id") or 0) > 0, "")
    fetched = client.get(f"/api/admin/bots/{bot_id}/scope", headers=h.auth()).json()
    t.eq("范围 GET 标记 scoped", fetched.get("scoped"), True)
    t.eq("范围 GET 展开两条授权", len(fetched.get("grants") or []), 2)
    t.eq("范围 GET 无解析错误", fetched.get("error"), "")
    cleared = client.put(f"/api/admin/bots/{bot_id}/scope",
                         headers=h.auth(), json={"capp_t": ""})
    t.eq("清空范围成功", cleared.json().get("capability_scope"), "")
    t.eq("清空范围标记 false", cleared.json().get("scoped"), False)
    update_rows = stack.db.list_admin_audit(bot_id=bot_id, action="token.scope.update")
    t.eq("范围更新写审计", len(update_rows), 2)
    t.eq("范围审计只记字段名", update_rows[0]["fields"], ["capability_scope"])


def _packaging(test: SelfTest, h: Harness) -> None:
    t = test
    root = Path(__file__).resolve().parents[2]
    script = root / "scripts" / "build-release.sh"
    t.eq("发行脚本存在", script.is_file(), True)
    t.eq("发行脚本可执行位", bool(script.stat().st_mode & 0o111), True)
    syntax = subprocess.run(
        ["bash", "-n", str(script)], capture_output=True, text=True, timeout=60
    )
    t.eq("发行脚本语法检查通过", syntax.returncode, 0)
    inside = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
        capture_output=True, text=True, timeout=30,
    )
    sentinel = root / ".selftest-untracked-release.txt"
    out = h.root / "release-dist"
    sentinel.write_text("untracked sentinel\n", encoding="utf-8")
    try:
        built = subprocess.run(
            ["bash", str(script), "--out", str(out)],
            cwd=str(root), capture_output=True, text=True, timeout=600,
        )
        if inside.returncode != 0 or inside.stdout.strip() != "true":
            refused = subprocess.run(
                ["bash", str(script), "--out", str(out)],
                cwd=str(root), capture_output=True, text=True, timeout=60,
            )
            t.eq("非 git 工作区拒绝打包", refused.returncode != 0, True)
            t.contains("拒绝原因提到 git", refused.stderr, "git")
            return
    finally:
        sentinel.unlink(missing_ok=True)
    t.eq("发行脚本退出码 0", built.returncode, 0)
    if built.returncode != 0:
        t.check("发行脚本失败原因可见", False, (built.stderr or built.stdout)[-500:])
        return

    raw_version = (root / "VERSION").read_text(encoding="utf-8").strip()
    name = f"popopx-bot-studio-{raw_version}"
    archive = out / f"{name}.tar.gz"
    manifest_path = out / "BUILD-MANIFEST.json"
    sums_path = out / "SHA256SUMS.txt"
    t.eq("归档产物存在", archive.is_file(), True)
    t.eq("清单产物存在", manifest_path.is_file(), True)
    t.eq("校验文件存在", sums_path.is_file(), True)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    t.eq("清单 schema", manifest.get("schema"), "popopx.release.manifest.v1")
    t.eq("清单版本与 VERSION 一致", manifest.get("version"), raw_version)
    t.eq("清单名称", manifest.get("name"), name)
    head = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        capture_output=True, text=True, timeout=30,
    ).stdout.strip()
    t.eq("清单提交号与 HEAD 一致", manifest.get("commit"), head)
    t.eq("清单 dirty 是布尔", isinstance(manifest.get("dirty"), bool), True)
    t.eq("清单声明排除未跟踪文件", "untracked files" in (manifest.get("excludes") or []), True)
    t.check("清单文件数为正", int(manifest.get("file_count") or 0) > 50, "")
    t.check("清单字节数为正", int(manifest.get("total_bytes") or 0) > 1_000_000, "")

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    manifest_digest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    sums = {}
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 2:
            sums[parts[1]] = parts[0]
    t.eq("SHA256SUMS 覆盖归档", sums.get(f"{name}.tar.gz"), digest)
    t.eq("SHA256SUMS 覆盖清单", sums.get("BUILD-MANIFEST.json"), manifest_digest)

    with tarfile.open(archive, "r:gz") as handle:
        members = [member.name for member in handle.getmembers() if member.isfile()]
        archived_version = handle.extractfile(f"{name}/VERSION").read().decode("utf-8").strip()
    inner = {member[len(name) + 1:] for member in members if member.startswith(name + "/")}
    t.eq("归档内 VERSION 与根一致", archived_version, raw_version)
    t.eq("清单计数等于归档文件数减清单",
         len(inner), int(manifest["file_count"]) + 1)
    tracked = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        capture_output=True, text=True, timeout=60,
    ).stdout.split("\0")
    tracked_set = {item for item in tracked if item}
    t.check("归档只含 git 跟踪文件（+清单）",
            inner - {"BUILD-MANIFEST.json"} <= tracked_set,
            str(sorted(inner - tracked_set - {"BUILD-MANIFEST.json"})[:5]))
    for required in (
        "VERSION", "LICENSE", "README.md", "README.zh-CN.md", "BUILD-MANIFEST.json",
        "studio/app/main.py", "studio/app/capability_scope.py",
        "studio/app/selftest_release.py", "scripts/build-release.sh",
        ".github/workflows/ci.yml",
    ):
        t.eq(f"归档包含 {required}", required in inner, True)
    for forbidden in (
        ".git/", "prompt.md", ".selftest-untracked-release.txt", "var/", "dist/",
        ".env", ".venv/", "node_modules/",
    ):
        t.eq(f"归档排除 {forbidden}",
             {item for item in inner if item == forbidden or item.startswith(forbidden + "/")},
             set())
    t.eq("归档排除 Python 缓存", [item for item in inner if "__pycache__" in item or item.endswith(".pyc")], [])
    t.eq("归档排除密钥文件", [item for item in inner if item.endswith((".key", ".pem", ".p12", ".pfx"))], [])
    t.eq("归档排除数据库文件", [item for item in inner if item.endswith((".db", ".db-wal", ".db-shm"))], [])


def group_capability_scope(test: SelfTest, h: Harness) -> None:
    _grammar(test)
    _dispatcher(test, h)
    _tool_loop_scope(test, h)


def group_release_packaging(test: SelfTest, h: Harness) -> None:
    _version(test, h)
    _packaging(test, h)


GROUPS: Dict[str, Any] = {
    GROUP_SCOPE: group_capability_scope,
    GROUP_RELEASE: group_release_packaging,
}
