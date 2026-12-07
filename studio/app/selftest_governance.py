"""治理自检：统一能力闸门、令牌轮换/吊销即时生效、管理员审计零明文。

这一组只动 :class:`app.selftest.Harness` 的临时目录，不联网、不起真实 CLI：

* 插件声明的敏感能力默认被 :class:`app.capability_dispatcher.CapabilityDispatcher`
  拒绝；即使能力名获准，真正调用时仍要带具体目标再过三级白名单；
* Agent 运行时先由 Needle 识别意图、再由 Dispatcher 验权；画像显式拒绝时审计里
  同时留下"识别到"与"被拒绝"两条记录，且不产生任何外发；
* 管理接口轮换/吊销令牌后旧令牌在下一请求立即 401；审计账本只留动作、Bot ID、
  字段名与时间，任何明文密钥、画像值或聊天正文都不得出现。
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

from . import admin_audit
from .agent_runtime import PLUGIN_ID, AgentRuntime, build_sender
from .capability_dispatcher import CapabilityDispatcher
from .database import ADMIN_AUDIT_ACTIONS
from .plugin_manager import PluginManager, PluginResult, StudioPlugin, load_plugin_module
from .rule_engine import InboundMessage
from .selftest import ROOT, Harness, RecordingServices, SelfTest

GROUP = "governance"


class _SensitiveProbe(StudioPlugin):
    """声明 ``command.exec`` 的探针：总线验权通过后还要自己再验一次具体命令。"""

    plugin_id = "governance_probe"
    name = "治理探针"
    priority = 10
    capabilities = ("command.exec",)
    config_fields = []
    default_config = {}

    async def on_message(self, event: Any, context: Any) -> PluginResult:
        command = "git status" if "safe" in str(getattr(event, "text", "")) else "rm -rf /"
        if not context.authorize("command.exec", target=command):
            return PluginResult(status="pass")
        return PluginResult(handled=True, reply="probe-executed", status="ok")


class _ChatEcho(StudioPlugin):
    """不在总线内碰外部资源的普通插件，用来证明拒绝一个插件不会堵死整条总线。"""

    plugin_id = "governance_echo"
    name = "治理回声"
    priority = 90
    capabilities = ()
    config_fields = []
    default_config = {}

    async def on_message(self, event: Any, context: Any) -> PluginResult:
        return PluginResult(handled=True, reply="echo-ok", status="ok")


def _dispatch(h: Harness, mgr: PluginManager, bot_id: str, text: str) -> List[Any]:
    async def run() -> List[Any]:
        event = InboundMessage(
            bot_id=bot_id, text=text, sender="u7", sender_name="小明",
            chat_ref="@7", chat_type="direct",
        )
        return await mgr.handle_message(event, bot_id=bot_id)

    return h.async_run(run)


def _profile(db: Any, bot_id: str, permissions: Dict[str, Any]) -> None:
    db.set_plugin_config(
        PLUGIN_ID, {"execution": {"permissions": permissions}}, bot_id=bot_id, enabled=False
    )


def _dispatcher_unit(test: SelfTest, h: Harness) -> None:
    t = test
    db = h.database("governance_dispatcher")
    bot = str(db.create_bot("govdispatch", 5460)["id"])
    gate = CapabilityDispatcher(db)
    empty = {"permissions": {}}

    unknown = gate.authorize("shell.exec", bot_id=bot, profile=empty)
    t.eq("未知能力默认拒绝", (unknown.allowed, unknown.reason), (False, "unknown_capability"))
    t.eq("未知能力不登记分层", unknown.tier, "")
    propose = gate.authorize("calendar.propose", bot_id=bot, profile=empty)
    t.eq("写能力默认拒绝", (propose.allowed, propose.reason, propose.tier),
         (False, "capability_not_allowed", "write"))
    bare = gate.authorize("command.exec", bot_id=bot, profile=empty)
    t.eq("敏感能力无目标时先要目标", (bare.allowed, bare.reason), (False, "resource_target_required"))
    read = gate.authorize("calendar.read", bot_id=bot, profile=empty)
    t.eq("只读能力默认放行", (read.allowed, read.reason), (True, "default_tier"))
    dispatch = gate.authorize("agent.dispatch", bot_id=bot, profile=empty)
    t.eq("跨 Bot 派发无授权行拒绝", (dispatch.allowed, dispatch.reason),
         (False, "capability_not_allowed"))
    granted = gate.authorize("agent.dispatch", bot_id=bot, proof=("grant",), profile=empty)
    t.eq("持授权行复核通过", (granted.allowed, granted.reason), (True, "agent_grant"))

    commands = {"permissions": {"allowed_commands": ["git status"]}}
    safe = gate.authorize("command.exec", bot_id=bot, target="git status", profile=commands)
    t.eq("白名单命令放行", (safe.allowed, safe.reason), (True, "allowlisted"))
    danger = gate.authorize("command.exec", bot_id=bot, target="rm -rf /", profile=commands)
    t.eq("白名单外命令拒绝", (danger.allowed, danger.reason), (False, "resource_not_allowed"))
    approved = gate.authorize("command.exec", bot_id=bot, target="rm -rf /",
                              proof=("resource_gate",), profile=empty)
    t.eq("一次性资源签名可放行敏感命令", (approved.allowed, approved.reason),
         (True, "owner_approval"))
    loop = gate.authorize("network.request", bot_id=bot, target="http://127.0.0.1:8090",
                          profile=empty)
    t.eq("回环端点不需要域名白名单", (loop.allowed, loop.reason), (True, "loopback"))
    external = gate.authorize("network.request", bot_id=bot, target="https://example.com",
                              profile=empty)
    t.eq("公网端点仍默认拒绝", (external.allowed, external.reason),
         (False, "resource_not_allowed"))

    both = {"permissions": {"allowed_capabilities": ["command.*"],
                            "denied_capabilities": ["command.exec"]}}
    denied = gate.authorize("command.exec", bot_id=bot, profile=both)
    t.eq("拒绝清单优先于能力通配", (denied.allowed, denied.reason),
         (False, "explicitly_denied"))
    wildcard = gate.authorize("command.exec", bot_id=bot,
                              profile={"permissions": {"allowed_capabilities": ["command.*"]}})
    t.eq("能力通配覆盖声明层", (wildcard.allowed, wildcard.reason),
         (True, "profile_capability"))
    t.check("拒绝只记能力名与原因", all(
        set(item) <= {"ts", "bot_id", "capability", "tier", "reason", "detail", "subject"}
        for item in gate.recent
    ), str(gate.recent[:2]))
    t.check("拒绝记录不含目标", all("rm -rf" not in json.dumps(item) for item in gate.recent),
            str(gate.recent[:2]))


def _plugin_bus(test: SelfTest, h: Harness) -> None:
    t = test
    db = h.database("governance_bus")
    bot = str(db.create_bot("govbus", 5461)["id"])
    services = RecordingServices()
    mgr = PluginManager(db, services)
    mgr.dispatcher = CapabilityDispatcher(db)
    probe = _SensitiveProbe()
    echo = _ChatEcho()
    mgr.plugins = {probe.plugin_id: probe, echo.plugin_id: echo}
    h.async_run(mgr.load_async)
    h.async_run(mgr.set_enabled, probe.plugin_id, True)
    h.async_run(mgr.set_enabled, echo.plugin_id, True)

    first = _dispatch(h, mgr, bot, "safe")
    t.eq("敏感插件在总线前被拦而不执行", [(pid, result.handled) for pid, result in first],
         [(probe.plugin_id, False), (echo.plugin_id, True)])
    t.eq("被拦插件没有执行", probe.processed, 0)
    t.eq("被拦插件计数", (probe.denied, mgr.denied), (1, 1))
    t.eq("拒绝原因落在插件", probe.last_error,
         "capability_denied: command.exec (resource_target_required)")
    logs = db.recent_logs(bot)
    t.eq("拒绝写一条空正文日志", [(row["plugin_id"], row["status"], row["text"]) for row in logs[:1]],
         [(probe.plugin_id, "denied", "")])
    t.contains("日志只留能力与原因", logs[0]["error"], "capability_denied: command.exec")
    t.eq("普通插件仍能接管", first[-1][1].reply, "echo-ok")

    _profile(db, bot, {"allowed_capabilities": ["command.exec"]})
    second = _dispatch(h, mgr, bot, "danger")
    t.eq("能力名获准后总线放行", [pid for pid, _ in second], [probe.plugin_id, echo.plugin_id])
    t.eq("具体目标未获准时不执行", (probe.processed, second[0][1].handled), (0, False))
    t.contains("运行时拒绝仍留原因", mgr.dispatcher.recent[-1]["reason"], "resource_not_allowed")

    _profile(db, bot, {"allowed_capabilities": ["command.exec"],
                       "allowed_commands": ["git status"]})
    third = _dispatch(h, mgr, bot, "safe")
    t.eq("能力与目标都获准才执行", [(pid, result.reply) for pid, result in third],
         [(probe.plugin_id, "probe-executed")])
    t.eq("执行后计数", probe.processed, 1)

    _profile(db, bot, {"allowed_capabilities": ["command.exec"],
                       "allowed_commands": ["git status"],
                       "denied_capabilities": ["command.exec"]})
    fourth = _dispatch(h, mgr, bot, "safe")
    t.eq("显式拒绝压过允许清单", [(pid, result.handled) for pid, result in fourth],
         [(probe.plugin_id, False), (echo.plugin_id, True)])
    t.eq("显式拒绝原因", probe.last_error,
         "capability_denied: command.exec (explicitly_denied)")


def _runtime_intent(test: SelfTest, h: Harness) -> None:
    t = test
    settings = h.settings()
    settings.ensure_directories()
    db = h.database("governance_runtime")
    bot = str(db.create_bot("govagent", 5462, default_locale="zh-Hans")["id"])
    services = RecordingServices()
    runtime = AgentRuntime(db=db, settings=settings, sender=build_sender(services),
                           clock=lambda: 1000.0)
    runtime.dispatcher = CapabilityDispatcher(db)
    db.set_plugin_config(
        PLUGIN_ID,
        {"enabled": True, "owner_chat": "@123",
         "execution": {"permissions": {"denied_capabilities": ["calendar.read"]}}},
        bot_id=bot, enabled=True,
    )

    message = {"text": "明天有空吗", "chat_ref": "@123", "sender": "u7",
               "sender_name": "小明", "chat_type": "direct"}
    denied = h.async_run(runtime.handle_message, bot, message)
    t.check("识别到意图但被闸门拒绝", denied is not None, str(denied))
    t.eq("拒绝结果不产生回复",
         (denied["handled"], denied["reply"], denied["status"]),
         (True, "", "personal_agent:capability_denied"))
    t.eq("拒绝元数据写明原因与能力",
         (denied["metadata"]["capability"], denied["metadata"]["reason"]),
         ("calendar.read", "explicitly_denied"))
    t.eq("拒绝前没有外发", services.sends, [])
    t.eq("运行时拒绝计数", runtime._counts["capability_denied"], 1)
    audits = db.conn.execute(
        "SELECT stage, event, detail FROM negotiation_audit WHERE bot_id = ? ORDER BY id",
        (bot,),
    ).fetchall()
    t.eq("意图识别审计仍在", [(row["stage"], row["event"]) for row in audits],
         [("needle", "extract"), ("orchestrator", "capability_denied")])
    t.eq("拒绝审计只写能力名", audits[1]["detail"], "calendar.read")

    db.set_plugin_config(PLUGIN_ID, {"enabled": True, "owner_chat": "@123",
                                     "execution": {"permissions": {}}}, bot_id=bot, enabled=True)
    allowed = h.async_run(runtime.handle_message, bot, message)
    t.check("撤掉拒绝后不再走拒绝分支",
            allowed is None or allowed["status"] != "personal_agent:capability_denied",
            str(allowed))
    t.check("拒绝计数没有增加", runtime._counts["capability_denied"] == 1,
            str(runtime._counts["capability_denied"]))

    db.set_plugin_config(
        PLUGIN_ID,
        {"enabled": True, "owner_chat": "@123",
         "execution": {"permissions": {"denied_capabilities": ["message.reply"]}}},
        bot_id=bot, enabled=True,
    )
    sent = h.async_run(runtime._send, bot, "@123", "卡片帧")
    t.eq("运行时直发也在发送前验权", (sent, services.sends), (False, []))
    t.eq("直发拒绝单独计数", runtime._counts["capability_denied"], 2)
    last = db.conn.execute(
        "SELECT stage, event, detail FROM negotiation_audit WHERE bot_id = ? ORDER BY id DESC LIMIT 1",
        (bot,),
    ).fetchone()
    t.eq("直发拒绝只审计能力名", (last["stage"], last["event"], last["detail"]),
         ("orchestrator", "capability_denied", "message.reply"))


def _tick_broadcast(test: SelfTest, h: Harness) -> None:
    t = test
    db = h.database("governance_tick")
    bot = str(db.create_bot("govtick", 5463)["id"])
    services = RecordingServices()
    mgr = PluginManager(db, services)
    mgr.dispatcher = CapabilityDispatcher(db)
    plugin = load_plugin_module(ROOT / "plugins" / "auto_reply.py")[0]
    plugin.loaded = True
    plugin.enabled = True
    context = mgr._context(plugin, "")
    h.async_run(plugin.on_load, context)
    cfg = {"announce_targets": [{"chat_ref": "#9", "chat_type": "group"}]}

    _profile(db, bot, {"denied_capabilities": ["message.reply"]})
    blocked = h.async_run(plugin._broadcast, "公告", cfg, bot, context)
    t.eq("定时公告在发送前被闸门拦下", (blocked, services.sends), (0, []))
    t.eq("定时公告拒绝单独计数", plugin.denied, 1)

    _profile(db, bot, {})
    delivered = h.async_run(plugin._broadcast, "公告", cfg, bot, context)
    t.eq("获准后公告正常外发", (delivered, [row["chat_id"] for row in services.sends]),
         (1, ["#9"]))


def _token_lifecycle(test: SelfTest, h: Harness, client: Any, bot_id: str,
                     old_token: str) -> None:
    t = test
    api = "/api/admin"
    bot_header = {"X-Bot-Token": old_token}
    t.eq("轮换前旧令牌可用",
         client.get("/api/v1/getMe", headers=bot_header).status_code, 200)
    status = client.get(f"{api}/tokens/{bot_id}", headers=h.auth()).json()
    t.eq("状态接口只给掩码", status["token_masked"] != old_token, True)
    t.eq("轮换前未吊销", status["revoked"], False)
    t.check("状态响应不含明文", old_token not in json.dumps(status), status["token_masked"])

    rotated = client.post(f"{api}/tokens/{bot_id}/rotate", headers=h.auth()).json()
    new_token = str(rotated.get("bot_token") or "")
    t.check("轮换换发新令牌", bool(new_token) and new_token != old_token, new_token[:8])
    t.check("轮换响应带掩码", rotated.get("token_masked") not in ("", new_token),
            rotated.get("token_masked", ""))
    t.eq("旧令牌在轮换瞬间失效",
         client.get("/api/v1/getMe", headers=bot_header).status_code, 401)
    t.eq("新令牌立即可用",
         client.get("/api/v1/getMe", headers={"X-Bot-Token": new_token}).status_code, 200)

    revoked = client.post(f"{api}/tokens/{bot_id}/revoke", headers=h.auth()).json()
    t.eq("吊销返回状态", revoked.get("status"), "revoked")
    t.eq("吊销后新令牌立即失效",
         client.get("/api/v1/getMe", headers={"X-Bot-Token": new_token}).status_code, 401)
    t.eq("状态接口报告已吊销",
         client.get(f"{api}/tokens/{bot_id}", headers=h.auth()).json()["revoked"], True)


def _admin_audit(test: SelfTest, h: Harness) -> None:
    t = test
    stack = h.stack("governance_admin")
    client, _ = h.client(stack)
    h.async_run(stack.plugins.load_async)
    a = h.auth()
    api = "/api/admin"

    created = client.post(f"{api}/bots", headers=a,
                          json={"name": "govadmin", "display_name": "治理测试",
                                "start": False}).json()
    bot = created["bot"]
    bot_id = str(bot["id"])
    old_token = str(bot["bot_token"])
    create_rows = stack.db.list_admin_audit(action="bot.create")
    t.eq("创建 Bot 写审计", len(create_rows), 1)
    t.eq("创建审计记字段名", sorted(create_rows[0]["fields"]),
         ["display_name", "name", "start"])
    t.eq("创建审计目标就是 Bot", create_rows[0]["bot_id"], bot_id)

    _token_lifecycle(test, h, client, bot_id, old_token)
    rotate_rows = stack.db.list_admin_audit(action="token.rotate")
    revoke_rows = stack.db.list_admin_audit(action="token.revoke")
    t.eq("轮换写一条审计", (len(rotate_rows), rotate_rows[0]["fields"], rotate_rows[0]["detail"]),
         (1, ["bot_token"], "rotated"))
    t.eq("吊销写一条审计", (len(revoke_rows), revoke_rows[0]["fields"], revoke_rows[0]["detail"]),
         (1, ["bot_token"], "revoked"))

    updated = client.patch(f"{api}/bots/{bot_id}", headers=a,
                           json={"display_name": "机密客户张三"})
    t.eq("Bot 更新成功", updated.status_code, 200)
    update_rows = stack.db.list_admin_audit(action="bot.update")
    t.eq("Bot 更新记变更字段", update_rows[0]["fields"], ["display_name"])

    patched = client.patch(
        f"{api}/plugins/{PLUGIN_ID}", headers=a,
        json={"bot_id": bot_id, "enabled": True,
              "config": {"owner_chat": "@777", "api_key": "sk-supersecret-admin-123",
                         "execution": {"permissions": {
                             "allowed_paths": ["/srv/out"],
                             "denied_capabilities": ["command.exec"]}}}},
    )
    t.eq("插件配置更新成功", patched.status_code, 200)
    plugin_rows = stack.db.list_admin_audit(action="plugin.config.update")
    t.eq("插件审计不含 execution 值", sorted(plugin_rows[0]["fields"]),
         ["api_key", "enabled", "owner_chat"])
    profile_rows = stack.db.list_admin_audit(action="execution_profile.update")
    t.eq("画像审计展开到键名", sorted(profile_rows[0]["fields"]),
         ["execution.permissions.allowed_paths",
          "execution.permissions.denied_capabilities"])
    t.check("画像审计不重复旧别名",
            all("execution.permissions.files" != name for name in profile_rows[0]["fields"]),
            str(profile_rows[0]["fields"]))
    plain = client.patch(f"{api}/plugins/{PLUGIN_ID}", headers=a,
                         json={"bot_id": bot_id, "config": {"owner_chat": "@888"}})
    t.eq("未显式开关时仍可更新", plain.status_code, 200)
    latest_plugin = stack.db.list_admin_audit(action="plugin.config.update")[0]
    t.eq("未传 enabled 不虚报开关", latest_plugin["fields"], ["owner_chat"])

    template = client.get("/api/admin/workflows/template", headers=a).json()["template"]
    made = client.post("/api/admin/workflows", headers=a,
                       json={"bot_id": bot_id, "name": "治理审计流",
                             "graph": template["graph"], "profile": template["profile"]})
    t.eq("工作流保存成功", made.status_code, 200)
    workflow = made.json()["workflow"]
    workflow_id = str(workflow["workflow_id"])
    create_flow = stack.db.list_admin_audit(action="workflow.create")
    t.eq("工作流保存写审计", (len(create_flow), create_flow[0]["target"]),
         (1, workflow_id))
    t.eq("工作流审计只记四个字段名", create_flow[0]["fields"],
         ["name", "graph", "profile", "enabled"])
    changed = client.post(f"/api/admin/workflows/{workflow_id}", headers=a,
                          json={"name": "治理审计流改"})
    t.eq("工作流更新成功", changed.status_code, 200)
    update_flow = stack.db.list_admin_audit(action="workflow.update")
    t.eq("工作流更新只记变化字段", update_flow[0]["fields"], ["name"])
    removed = client.delete(f"/api/admin/workflows/{workflow_id}", headers=a)
    t.eq("工作流删除成功", removed.status_code, 200)
    delete_flow = stack.db.list_admin_audit(action="workflow.delete")
    t.eq("工作流删除写审计", (len(delete_flow), delete_flow[0]["detail"]), (1, "api"))

    second = client.post(f"{api}/bots", headers=a,
                         json={"name": "govdelete", "start": False}).json()["bot"]
    removed_bot = client.delete(f"{api}/bots/{second['id']}", headers=a,
                                params={"purge": "0"})
    t.eq("Bot 删除成功", removed_bot.status_code, 200)
    delete_rows = stack.db.list_admin_audit(action="bot.delete")
    t.eq("Bot 删除写审计", (len(delete_rows), delete_rows[0]["detail"]), (1, "soft"))

    stack.db.log_message(bot_id, "in", chat_ref="@1", sender="u1",
                         text="用户聊天正文-私密-不要进审计")
    listed = client.get(f"{api}/audit-logs", headers=a,
                        params={"bot_id": bot_id}).json()
    t.check("审计列表含轮换与更新", {"token.rotate", "bot.update", "execution_profile.update"} <=
            {row["action"] for row in listed["logs"]}, str(listed["total"]))
    t.check("动作清单公开稳定值", "token.revoke" in listed["actions"], str(listed["actions"]))
    filtered = client.get(f"{api}/audit-logs", headers=a,
                          params={"action": "token.rotate"}).json()
    t.eq("按动作过滤", {row["action"] for row in filtered["logs"]}, {"token.rotate"})
    t.eq("未知动作拒绝", client.get(f"{api}/audit-logs", headers=a,
                              params={"action": "hack.all"}).status_code, 400)
    t.eq("未知导出格式拒绝", client.get(f"{api}/audit-logs/export", headers=a,
                                 params={"format": "xml"}).status_code, 400)

    json_export = client.get(f"{api}/audit-logs/export", headers=a,
                             params={"format": "json"}).json()
    csv_response = client.get(f"{api}/audit-logs/export", headers=a)
    csv_text = csv_response.text
    t.contains("CSV 带附件名", csv_response.headers.get("content-disposition", ""),
               "admin-audit.csv")
    t.contains("CSV 表头与账本同构", csv_text.splitlines()[0],
               "id,ts,iso,action,bot_id,target,fields,detail,actor")
    audit_dump = json.dumps(listed, ensure_ascii=False) + json.dumps(
        json_export, ensure_ascii=False) + csv_text
    for secret in ("sk-supersecret-admin-123", "机密客户张三",
                   "用户聊天正文-私密-不要进审计", old_token):
        t.check(f"审计不泄漏 {secret[:12]}", secret not in audit_dump, secret[:12])
    columns = [row["name"] for row in stack.db.conn.execute(
        "PRAGMA table_info(admin_audit_logs)")]
    t.eq("审计表没有正文字段", columns,
         ["id", "action", "bot_id", "target", "fields", "detail", "ts", "actor"])
    t.eq("审计行带操作者指纹", {row.get("actor") for row in listed["logs"]},
         {"admin-sha256:" + hashlib.sha256(b"self-test-token").hexdigest()[:12]})

    t.eq("审计动作目录覆盖任务书五项",
         {"bot.create", "bot.delete", "plugin.config.update", "execution_profile.update",
          "workflow.create", "workflow.update", "workflow.delete",
          "token.rotate", "token.revoke"} <= set(ADMIN_AUDIT_ACTIONS), True)


def group_governance(test: SelfTest, h: Harness) -> None:
    _dispatcher_unit(test, h)
    _plugin_bus(test, h)
    _runtime_intent(test, h)
    _tick_broadcast(test, h)
    _admin_audit(test, h)


GROUPS: Dict[str, Any] = {GROUP: group_governance}
