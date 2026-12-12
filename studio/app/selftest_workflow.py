"""``selftest_workflow``：可视化工作流画布与双人日程协商的离线自检。

两个分组注册进 :data:`app.selftest.SELF_TEST_GROUPS`（键名 ``workflow``、
``schedule_negotiate``）。分组只依赖临时账本、注入的假 Mac Node 与录包 sender，
不打开 socket、不访问真实节点。

覆盖面：

* **workflow**：默认示例的策略拒绝、DAG 环/自环/触发器入边检测、画布 API 的
  保存/加载/导出/导入、审批节点挂起与恢复、越权资源的默认拒绝；
* **schedule_negotiate**：``popopx.schedule.negotiate.v1`` 的提议 → 还价 → 冲突
  重算 → 共识 → 双签确认闭环，帧与卡片零正文外泄，篡改/重放/过期拒绝，以及
  运行时（配对会话、主人卡片、双签回调）的接线。
"""

from __future__ import annotations

import base64
import json
from typing import Any, Dict, List

from .agent_runtime import AgentRuntime, build_sender
from .database import Database
from .mac_node_bridge import ACTION_AVAILABILITY
from .schedule_negotiator import (
    BODY_KEYS,
    FORBIDDEN_KEYS,
    SCHEDULE_MARKER,
    SLOT_KEYS,
    ScheduleError,
    ScheduleNegotiator,
    parse_frame,
    project_slots,
)
from .selftest import Harness, SelfTest
from .selftest_node import FakeNode
from .workflows import (
    WORKFLOW_SCHEMA,
    WorkflowEngine,
    WorkflowError,
    default_template,
    list_workflow_templates,
    load_workflow_template,
    normalize_graph,
    validate_workflow,
)

DAY = 86400
#: 固定时钟避免帧时效抖动；所有时段都锚在它之后。
NOW = 1795600000.0
D1 = (int(NOW) // DAY) * DAY + DAY + 9 * 3600
D2 = D1 + DAY
D3 = D2 + DAY

ALPHA_SECRET = "alpha-negotiate-secret"
BETA_SECRET = "beta-negotiate-secret"
ALPHA = "alpha@example.test"
BETA = "beta@example.test"

#: 敏感正文只存在于主人侧空闲表；任何一帧/一张卡片都不许带出去。
SECRET_TITLE = "董事会密谈"
SECRET_NOTE = "绝密日程：并购条款"
SECRET_EMAIL = "ceo@corp.example"
SECRET_PLACE = "私密地址"


def _rich_slot(start: int, end: int, *, extra: Dict[str, Any]) -> Dict[str, Any]:
    return {"start": float(start), "end": float(end), "tz": "UTC", **extra}


def _chain_graph(domain: str = "api.example.com", *, cycle: bool = False) -> Dict[str, Any]:
    nodes = [
        {"id": "start", "kind": "trigger_message", "title": "收到消息",
         "config": {"match": "prefix", "pattern": "/meet"}, "position": {"x": 40, "y": 80}},
        {"id": "expert", "kind": "ai_expert", "title": "AI 专家",
         "config": {"prompt": "整理会议纪要", "expert": "assistant", "output_key": "expert_text"},
         "position": {"x": 240, "y": 80}},
        {"id": "tool", "kind": "tool", "title": "白名单工具",
         "config": {"tool": "web.fetch", "resource_kind": "domain", "resource": domain,
                    "operation": "connect", "output_key": "tool_text"},
         "position": {"x": 440, "y": 80}},
        {"id": "approve", "kind": "approval", "title": "主人审批",
         "config": {"prompt": "确认纪要并交付", "approver": "owner"},
         "position": {"x": 640, "y": 80}},
        {"id": "deliver", "kind": "output", "title": "交付纪要",
         "config": {"format": "markdown", "title": "会议纪要", "channel": "chat"},
         "position": {"x": 840, "y": 80}},
    ]
    edges = [
        {"source": "start", "target": "expert"},
        {"source": "expert", "target": "tool"},
        {"source": "tool", "target": "approve"},
        {"source": "approve", "target": "deliver"},
        {"source": "expert", "target": "deliver"},
        {"source": "tool", "target": "deliver"},
    ]
    if cycle:
        edges.append({"source": "approve", "target": "expert"})
    return {"nodes": nodes, "edges": edges}


def _allowed_profile(domain: str = "api.example.com") -> Dict[str, Any]:
    return {"permissions": {"allowed_domains": [domain]}}


def _error_code(exc_type: Any, fn: Any, *args: Any, **kwargs: Any) -> str:
    try:
        fn(*args, **kwargs)
    except exc_type as exc:
        return str(getattr(exc, "code", ""))
    return ""


def _assert_frame_privacy(t: SelfTest, frame: str, *, now: float = NOW) -> None:
    parsed = parse_frame(frame, now=now)
    t.check(f"{parsed['kind']} body 只有白名单键",
            set(parsed["body"]) <= BODY_KEYS[parsed["kind"]], str(sorted(parsed["body"])))
    slots = []
    if "slots" in parsed["body"]:
        slots = parsed["body"]["slots"]
    elif "slot" in parsed["body"]:
        slots = [parsed["body"]["slot"]]
    t.check(f"{parsed['kind']} 时段只有 start/end/tz",
            all(set(slot) == SLOT_KEYS for slot in slots), str(slots))
    raw = frame
    for secret in (SECRET_TITLE, SECRET_NOTE, SECRET_EMAIL, SECRET_PLACE):
        t.check(f"{parsed['kind']} 帧不含 {secret}", secret not in raw, raw[:120])


def _walk_keys(value: Any) -> List[str]:
    keys: List[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            keys.append(str(key))
            keys.extend(_walk_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.extend(_walk_keys(child))
    return keys


def _payload_of(frame: str) -> Dict[str, Any]:
    token = frame.strip()[len(SCHEDULE_MARKER) + 4:]
    payload = token.split(".")[0]
    raw = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
    return json.loads(raw.decode("utf-8"))


def _resign_like(frame: str, mutate: Any) -> str:
    """只改负载不重签：用来证明解析器在验签之前就拒绝夹带字段。"""
    token = frame.strip()[len(SCHEDULE_MARKER) + 4:]
    body, sig = token.split(".")
    envelope = _payload_of(frame)
    mutate(envelope)
    raw = json.dumps(envelope, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    payload = base64.urlsafe_b64encode(raw.encode("utf-8")).decode("ascii").rstrip("=")
    return f"{SCHEDULE_MARKER}v1::{payload}.{sig}"


# ------------------------------------------------------------------ workflow
def group_workflow(test: SelfTest, h: Harness) -> None:
    t = test

    template = default_template()
    report = validate_workflow(template["graph"], template["profile"])
    t.eq("示例模板结构合法", report["valid"], True)
    t.eq("示例模板默认不放行工具资源", report["runnable"], False)
    t.eq("拒绝原因挂在工具节点", [w["code"] for w in report["warnings"]], ["policy_denied"])
    t.eq("校验给出拓扑序", report["order"], ["start", "expert", "tool", "approve", "deliver"])
    t.eq("统计节点/连线/触发器/输出", report["stats"],
         {"nodes": 5, "edges": 4, "triggers": 1, "outputs": 1})

    cycle_graph = _chain_graph(cycle=True)
    t.eq("有环图谱抛 cycle_detected",
         _error_code(WorkflowError, normalize_graph, cycle_graph), "cycle_detected")
    cycle_report = validate_workflow(cycle_graph, _allowed_profile())
    t.eq("校验报告把环标成不可执行", [e["code"] for e in cycle_report["errors"]], ["cycle_detected"])
    t.check("环路证据列出了重复节点", len(cycle_report["errors"][0]["detail"]["cycle"]) >= 3,
            str(cycle_report["errors"][0]["detail"]))
    self_loop = {"nodes": _chain_graph()["nodes"],
                 "edges": [{"source": "expert", "target": "expert"}]}
    t.eq("自环单独报 self_loop", _error_code(WorkflowError, normalize_graph, self_loop), "self_loop")
    trigger_input = {"nodes": _chain_graph()["nodes"],
                     "edges": [{"source": "expert", "target": "start"},
                               {"source": "start", "target": "deliver"},
                               {"source": "deliver", "target": "expert"}]}
    t.eq("触发器入边被拦下", _error_code(WorkflowError, normalize_graph, trigger_input),
         "trigger_has_input")

    t.eq("没有触发器被拒", _error_code(WorkflowError, normalize_graph,
         {"nodes": [n for n in _chain_graph()["nodes"] if n["kind"] != "trigger_message"],
          "edges": [{"source": "expert", "target": "tool"},
                    {"source": "tool", "target": "approve"},
                    {"source": "approve", "target": "deliver"}]}), "no_trigger")

    db = h.database("workflow")
    bot = db.create_bot("wfbot", 5601)
    stack = h.stack("workflow", db=db)
    client, _ = h.client(stack=stack)
    auth = h.auth()

    t.eq("工作流 API 需要管理令牌", client.get("/api/admin/workflows").status_code, 401)
    listing = client.get("/api/admin/workflows", headers=auth)
    t.eq("工作流列表返回模板", listing.status_code, 200)
    t.eq("初始没有工作流", listing.json()["count"], 0)
    t.eq("模板接口给出同源示例",
         client.get("/api/admin/workflows/template", headers=auth).json()["template"]["schema"],
         WORKFLOW_SCHEMA)

    catalog = list_workflow_templates()
    t.eq("行业模板目录恰为两个模板", [item["id"] for item in catalog],
         ["ecommerce_order_exception", "manufacturing_quality_alert"])
    t.eq("行业模板行业标注", [item["industry"] for item in catalog], ["ecommerce", "manufacturing"])
    implemented_kinds = {"trigger_message", "trigger_schedule", "ai_expert", "tool", "approval", "output"}
    t.check("行业模板只用已实现节点", all(set(item["kinds"]) <= implemented_kinds for item in catalog),
            str([item["kinds"] for item in catalog]))
    t.eq("行业模板默认放行示例域名", [item["runnable"] for item in catalog], [True, True])
    t.eq("模板加载拒绝非法 id",
         _error_code(WorkflowError, load_workflow_template, "../evil"), "template_invalid")
    t.eq("模板加载未知 id 报 missing",
         _error_code(WorkflowError, load_workflow_template, "no_such_template"), "template_missing")

    catalog_api = client.get("/api/admin/workflows/templates", headers=auth)
    t.eq("行业模板目录 API 可读", catalog_api.status_code, 200)
    t.eq("目录 API 与函数同源", [item["id"] for item in catalog_api.json()["templates"]],
         [item["id"] for item in catalog])
    t.eq("目录 API 计数一致", catalog_api.json()["count"], len(catalog))
    t.eq("目录 API 需要管理令牌", client.get("/api/admin/workflows/templates").status_code, 401)
    ecommerce = client.get("/api/admin/workflows/templates/ecommerce_order_exception", headers=auth)
    t.eq("行业模板详情可读", ecommerce.status_code, 200)
    t.eq("行业模板详情带校验", ecommerce.json()["validation"]["runnable"], True)
    t.eq("行业模板详情名称", ecommerce.json()["template"]["name"], "电商订单异常处理")
    t.eq("未知模板返回 404",
         client.get("/api/admin/workflows/templates/no_such_template", headers=auth).status_code, 404)
    t.eq("非法模板 id 返回 400",
         client.get("/api/admin/workflows/templates/BAD", headers=auth).status_code, 400)
    industry_import = client.post("/api/admin/workflows/import", headers=auth, json={
        "bot_id": bot["id"], "template": ecommerce.json()["template"]})
    t.eq("行业模板可经导入接口落库", industry_import.status_code, 200)
    t.eq("导入的行业模板可执行", industry_import.json()["validation"]["runnable"], True)

    created = client.post("/api/admin/workflows", headers=auth, json={
        "bot_id": bot["id"], "name": "纪要助手", "graph": _chain_graph(),
        "profile": _allowed_profile(), "description": "自检链路"})
    t.eq("保存工作流成功", created.status_code, 200)
    made = created.json()["workflow"]
    t.eq("保存后的校验可执行", created.json()["validation"]["runnable"], True)
    workflow_id = made["workflow_id"]
    t.contains("工作流 id 带前缀", workflow_id, "wf_")

    detail = client.get(f"/api/admin/workflows/{workflow_id}", headers=auth).json()
    t.eq("加载工作流回显节点数", len(detail["workflow"]["graph"]["nodes"]), 5)
    t.eq("加载时校验与保存同源", detail["validation"]["digest"], created.json()["validation"]["digest"])

    updated = client.post(f"/api/admin/workflows/{workflow_id}", headers=auth, json={
        "name": "纪要助手·改", "graph": _chain_graph(), "profile": _allowed_profile("docs.example.org")})
    t.eq("更新工作流（含图谱与画像）成功", updated.status_code, 200)
    t.eq("更新后画像落库",
         updated.json()["workflow"]["profile"]["permissions"]["allowed_domains"], ["docs.example.org"])
    t.eq("更新后名称落库", updated.json()["workflow"]["name"], "纪要助手·改")
    restored = client.post(f"/api/admin/workflows/{workflow_id}", headers=auth, json={
        "graph": _chain_graph(), "profile": _allowed_profile()})
    t.eq("再次更新恢复默认白名单",
         restored.json()["workflow"]["profile"]["permissions"]["allowed_domains"], ["api.example.com"])

    bad = client.post("/api/admin/workflows", headers=auth, json={
        "bot_id": bot["id"], "name": "有环", "graph": _chain_graph(cycle=True),
        "profile": _allowed_profile()})
    t.eq("有环工作流保存被拒", bad.status_code, 400)
    t.eq("拒绝原因可回显", bad.json()["reason"], "cycle_detected")

    denied = client.post("/api/admin/workflows", headers=auth, json={
        "bot_id": bot["id"], "name": "越权", "graph": _chain_graph("evil.example.net"),
        "profile": _allowed_profile()})
    denied_id = denied.json()["workflow"]["workflow_id"]
    denied_run = client.post(f"/api/admin/workflows/{denied_id}/run", headers=auth, json={})
    t.eq("越权工具执行前被策略拒绝", denied_run.status_code, 403)
    t.eq("拒绝码是 policy_denied", denied_run.json()["reason"], "policy_denied")

    inputs = {"message": "/meet 明天十点", "expert_outputs": {"expert": "要点：预算与排期"},
              "tool_outputs": {"tool": "资料：上一版纪要"}}
    run = client.post(f"/api/admin/workflows/{workflow_id}/run", headers=auth, json=inputs)
    t.eq("运行在审批节点挂起", run.status_code, 200)
    pending = run.json()
    t.eq("挂起状态 awaiting_user", pending["status"], "awaiting_user")
    t.eq("挂起节点是审批节点", pending["awaiting_node"], "approve")
    run_id = pending["run"]["run_id"]
    t.eq("挂起时还没有交付物", pending["deliverable"].get("text", ""), "")

    resumed = client.post(
        f"/api/admin/workflows/{workflow_id}/runs/{run_id}/decision",
        headers=auth, json={"approve": True})
    t.eq("审批恢复后成功", resumed.status_code, 200)
    done = resumed.json()
    t.eq("恢复运行状态 succeeded", done["status"], "succeeded")
    t.contains("交付物包含专家输出", done["deliverable"]["text"], "要点：预算与排期")
    t.contains("交付物包含工具输出", done["deliverable"]["text"], "资料：上一版纪要")
    trace = client.get(f"/api/admin/workflows/{workflow_id}/runs", headers=auth).json()["runs"]
    t.eq("运行记录只有一行（恢复是更新不是新建）", len(trace), 1)
    t.eq("运行轨迹按拓扑序落库", [item["node_id"] for item in trace[0]["trace"]],
         ["start", "expert", "tool", "approve", "deliver"])

    export = client.get(f"/api/admin/workflows/{workflow_id}/export", headers=auth).json()["template"]
    t.eq("导出模板保留 schema", export["schema"], WORKFLOW_SCHEMA)
    t.eq("导出模板保留画布坐标", export["graph"]["nodes"][0]["position"], {"x": 40.0, "y": 80.0})
    imported = client.post("/api/admin/workflows/import", headers=auth, json={
        "bot_id": bot["id"], "template": export})
    t.eq("导入模板成功", imported.status_code, 200)
    t.eq("导入后校验摘要一致", imported.json()["validation"]["digest"],
         created.json()["validation"]["digest"])
    t.ne("导入生成新工作流 id", imported.json()["workflow"]["workflow_id"], workflow_id)
    t.eq("导入非法 schema 被拒",
         client.post("/api/admin/workflows/import", headers=auth, json={
             "bot_id": bot["id"], "template": {"schema": "popopx.workflow.v9", "graph": _chain_graph()}}
         ).json()["reason"], "bad_schema")

    engine = WorkflowEngine()
    policy_error = h.async_run(
        lambda: _engine_policy_error(engine, denied_id, db))
    t.eq("引擎对越权资源 fail closed", policy_error, "policy_denied")


async def _engine_policy_error(engine: WorkflowEngine, workflow_id: str, db: Database) -> str:
    record = db.get_workflow(workflow_id)
    try:
        result = await engine.execute(record["graph"], profile=record["profile"], inputs={
            "message": "/meet 任意", "expert_outputs": {"expert": "x"},
            "tool_outputs": {"tool": "偷跑内容"}})
    except WorkflowError as exc:
        return exc.code
    if result.get("status") != "failed":
        return ""
    return (result.get("error") or {}).get("code", "")


# --------------------------------------------------------- schedule negotiate
def group_schedule_negotiate(test: SelfTest, h: Harness) -> None:
    t = test
    db = h.database("schedule")
    db.create_bot("alpha", 5611)
    db.create_bot("beta", 5612)

    alpha_free: List[Dict[str, Any]] = [
        _rich_slot(D1 + 9 * 3600, D1 + 12 * 3600,
                   extra={"title": SECRET_TITLE, "attendees": [SECRET_EMAIL], "location": SECRET_PLACE})
    ]
    beta_free: List[Dict[str, Any]] = [
        _rich_slot(D2 + 9 * 3600, D2 + 12 * 3600,
                   extra={"summary": SECRET_NOTE, "organizer": SECRET_EMAIL, "notes": SECRET_PLACE})
    ]
    clock = [NOW]

    def alpha_endpoint(free: Any = None) -> ScheduleNegotiator:
        return ScheduleNegotiator(
            db, "alpha", ALPHA_SECRET, identity=ALPHA, base_timezone="UTC",
            free_slots=alpha_free if free is None else free, clock=lambda: clock[0])

    def beta_endpoint(free: Any = None) -> ScheduleNegotiator:
        return ScheduleNegotiator(
            db, "beta", BETA_SECRET, identity=BETA, base_timezone="UTC",
            free_slots=beta_free if free is None else free, clock=lambda: clock[0])

    t.check("投影只产出 start/end/tz",
            all(set(slot) == SLOT_KEYS for slot in project_slots(alpha_free, timezone="UTC")),
            str(project_slots(alpha_free, timezone="UTC")))

    alpha = alpha_endpoint()
    beta = beta_endpoint()
    opened = alpha.start(BETA, alpha_free, timezone="UTC", duration_minutes=60,
                         window={"start": D1, "end": D3}, peer_label="Beta")
    neg = opened["negotiation"]["negotiation_id"]
    t.eq("发起方落 propose_slots", opened["negotiation"]["status"], "propose_slots")
    t.check("协商号带 sn_ 前缀", neg.startswith("sn_"), neg)

    counter = beta.handle_frame(opened["frame"])
    t.eq("候选不重叠时还价而非硬接受", counter["status"], "counter_slots")
    t.eq("还价帧类型正确", parse_frame(counter["reply_frame"], now=NOW)["kind"], "counter_slots")
    t.eq("还价原因 no_overlap",
         parse_frame(counter["reply_frame"], now=NOW)["body"]["reason"], "no_overlap")
    t.eq("还价阶段没有确认卡片", counter["card"], None)

    # 主人临时放开 D2 一段：还价方必须按最新空闲表重算，而不是沿用上一帧缓存。
    alpha_free.append(_rich_slot(D2 + 10 * 3600, D2 + 11 * 3600,
                                 extra={"title": SECRET_TITLE, "attendees": [SECRET_EMAIL]}))
    counter2 = alpha.handle_frame(counter["reply_frame"])
    t.eq("收到还价后基于新空闲再次还价", counter2["status"], "counter_slots")
    body2 = parse_frame(counter2["reply_frame"], now=NOW)["body"]
    t.check("第二次还价带上了刚放开的时段",
            any(int(slot["start"]) == D2 + 10 * 3600 for slot in body2["slots"]), str(body2["slots"]))

    consensus = beta.handle_frame(counter2["reply_frame"])
    t.eq("冲突重算后达成共识", consensus["status"], "consensus_reached")
    agreed = consensus["negotiation"]["agreed_slot"]
    t.eq("共识时段落在双方交集", (int(agreed["start"]), int(agreed["end"])),
         (D2 + 10 * 3600, D2 + 11 * 3600))
    t.check("共识卡片等待双方确认", consensus["card"] is not None, str(consensus["card"]))
    callbacks = [action["payload"] for action in consensus["card"]["actions"]]
    t.check("确认卡片回调带协商号", any(neg in item and "ppxok_" in item for item in callbacks),
            str(callbacks))
    t.contains("卡片文本是生态卡片帧", consensus["card_text"], "::POPOPX_ECO::")

    mirror = alpha.handle_frame(consensus["reply_frame"])
    t.eq("发起方也进入共识", mirror["status"], "consensus_reached")
    t.eq("双方共识摘要一致",
         mirror["negotiation"]["consensus_digest"], consensus["negotiation"]["consensus_digest"])

    outbound = [opened["frame"], counter["reply_frame"], counter2["reply_frame"],
                consensus["reply_frame"]]
    for frame in outbound:
        _assert_frame_privacy(t, frame)
    blob = json.dumps([consensus.get("card"), consensus.get("card_text")], ensure_ascii=False)
    for secret in (SECRET_TITLE, SECRET_NOTE, SECRET_EMAIL, SECRET_PLACE):
        t.check(f"确认卡片不含 {secret}", secret not in blob, blob[:120])
    keys = set(_walk_keys(json.loads(json.dumps(consensus["card"], ensure_ascii=False))))
    calendar_keys = {"attendees", "summary", "location", "notes", "organizer", "description", "uid", "rrule"}
    t.eq("卡片没有日历正文字段", sorted(key for key in keys if key.lower() in calendar_keys), [])

    leaky = _resign_like(opened["frame"], lambda env: env["body"].update({"title": SECRET_TITLE}))
    t.eq("夹带 title 的帧在验签前就被拒", _error_code(ScheduleError, beta.handle_frame, leaky),
         "leaky_field")
    head, sig_part = consensus["reply_frame"].rsplit(".", 1)
    first = "A" if sig_part[0] != "A" else "B"
    tampered = f"{head}.{first}{sig_part[1:]}"
    t.eq("改动签名的帧被拒", _error_code(ScheduleError, alpha.handle_frame, tampered), "bad_signature")
    t.eq("重放同一帧被拒", _error_code(ScheduleError, beta.handle_frame, opened["frame"]), "replay")

    signed = alpha.approve(neg)
    t.eq("单侧签名仍停在共识态", signed["status"], "consensus_reached")
    t.eq("确认帧类型 confirmed", parse_frame(signed["frame"], now=NOW)["kind"], "confirmed")
    duplicate = alpha.approve(neg)
    t.eq("重复审批不重复出帧", duplicate["frame"], "")
    t.eq("重复审批不改状态", duplicate["status"], "consensus_reached")

    peer_seen = beta.handle_frame(signed["frame"])
    t.eq("对端收到签名后只记 peer_sig", peer_seen["status"], "consensus_reached")
    t.check("对端行 peer_sig 已落", bool(peer_seen["negotiation"]["peer_sig"]),
            str(peer_seen["negotiation"].get("peer_sig")))
    closed = beta.approve(neg)
    t.eq("双方签名齐备后本侧 confirmed", closed["status"], "confirmed")
    final = alpha.handle_frame(closed["frame"])
    t.eq("发起方收到对方签名后 confirmed", final["status"], "confirmed")
    row = db.get_schedule_negotiation("alpha", neg)
    t.eq("最终行双侧签名齐备", (row["status"], bool(row["owner_sig"]), bool(row["peer_sig"])),
         ("confirmed", True, True))
    events = [item["event"] for item in db.list_schedule_events(neg, bot_id="alpha")]
    t.check("审计记录覆盖提议/共识/确认", {"propose_created", "consensus_reached", "confirmed"} <= set(events),
            str(events))
    t.eq("已确认的协商不能再审批", _error_code(ScheduleError, alpha.approve, neg), "bad_state")

    # 拒绝分支：直接共识后由主人拒绝，两端都必须落 declined。
    reject_open = alpha.start(BETA, [{"start": float(D2 + 9 * 3600), "end": float(D2 + 12 * 3600)}],
                              timezone="UTC", duration_minutes=60)
    reject_neg = reject_open["negotiation"]["negotiation_id"]
    reject_seen = beta.handle_frame(reject_open["frame"])
    t.eq("重叠候选直接进入共识", reject_seen["status"], "consensus_reached")
    declined = beta.decline(reject_neg, reason="owner_declined")
    t.eq("主人拒绝后本侧 declined", declined["status"], "declined")
    declined_peer = alpha.handle_frame(declined["frame"])
    t.eq("对端收到 declined 帧", declined_peer["status"], "declined")
    t.eq("拒绝后不能审批", _error_code(ScheduleError, alpha.approve, reject_neg), "bad_state")

    # TTL：过期行必须被 tick 收尾，且过期后不接受确认。
    exp_clock = [NOW]
    expiring = ScheduleNegotiator(
        db, "alpha", ALPHA_SECRET, identity=ALPHA, base_timezone="UTC",
        free_slots=[{"start": float(D3), "end": float(D3 + 7200)}],
        clock=lambda: exp_clock[0], ttl_seconds=300.0)
    exp_open = expiring.start("gamma@example.test", [{"start": float(D3), "end": float(D3 + 7200)}],
                              timezone="UTC", expires_at=NOW + 10)
    exp_neg = exp_open["negotiation"]["negotiation_id"]
    exp_clock[0] = NOW + 20
    ticked = expiring.tick()
    t.eq("过期协商被 tick 收尾", ticked["ids"], [exp_neg])
    t.eq("过期行状态 expired",
         db.get_schedule_negotiation("alpha", exp_neg)["status"], "expired")
    t.eq("过期后审批被拒", _error_code(ScheduleError, expiring.approve, exp_neg), "bad_state")

    _runtime_schedule(t, h)


class _Recorder:
    def __init__(self) -> None:
        self.sends: List[Dict[str, str]] = []

    async def send_text(self, bot_id: str, chat_type: str, chat_id: str, text: str, **kw: Any) -> Dict[str, Any]:
        self.sends.append({"bot": bot_id, "chat": f"{chat_type}#{chat_id}",
                           "text": str(text), "content": ""})
        return {"delivered": 1}

    async def send_content(self, bot_id: str, chat_type: str, chat_id: str,
                           content: Any, **kw: Any) -> Dict[str, Any]:
        self.sends.append({"bot": bot_id, "chat": f"{chat_type}#{chat_id}", "text": "",
                           "content": json.dumps(content, ensure_ascii=False)})
        return {"delivered": 1}

    def log_message(self, *args: Any, **kw: Any) -> int:
        return 1

    def clients(self) -> List[Any]:
        return []

    def texts(self) -> List[str]:
        return [item["text"] or item["content"] for item in self.sends]

    def frames(self) -> List[str]:
        return [text for text in self.texts() if text.startswith(SCHEDULE_MARKER)]

    def cards(self) -> List[Dict[str, str]]:
        return [item for item in self.sends if "::POPOPX_ECO::" in (item["text"] or item["content"])]


def _runtime_schedule(t: SelfTest, h: Harness) -> None:
    settings = h.settings(MAC_NODE_ENABLED="1", MAC_NODE_TOKEN="self-test-node")
    settings.ensure_directories()
    db = h.database("schedule_runtime")
    alpha = db.create_bot("alpha", 5621)
    beta = db.create_bot("beta", 5622)
    rid_a, rid_b = alpha["id"], beta["id"]

    node = FakeNode().on(ACTION_AVAILABILITY, lambda method, url, headers, payload, timeout: (
        200, {"ok": True, "freeSlots": [
            {"start": payload["startIso"], "end": payload["endIso"]}]}))

    def runtime(recorder: _Recorder) -> AgentRuntime:
        return AgentRuntime(db=db, settings=settings, sender=build_sender(recorder), node_transport=node)

    rec_a, rec_b = _Recorder(), _Recorder()
    run_a, run_b = runtime(rec_a), runtime(rec_b)
    run_a.pair_peer(rid_a, rid_b, chat="#200", label="Beta")
    run_b.pair_peer(rid_b, rid_a, chat="#201", label="Alpha")
    db.set_plugin_config("personal_agent", {"owner_chat": "#100"}, bot_id=rid_a, enabled=True)
    db.set_plugin_config("personal_agent", {"owner_chat": "#101"}, bot_id=rid_b, enabled=True)

    async def flow() -> Dict[str, Any]:
        for rb_ in (run_a, run_b):
            rb_.preferences.save(rid_b if rb_ is run_b else rid_a, {
                "timezone": "UTC", "working_hours": {"respect_working_hours": False}})
        prefs = await run_b.free_slots(rid_b, {"timezone": "UTC", "window_days": 7})
        assert prefs.slots, "beta 应该有可协商空档"
        first = prefs.slots[0]
        slot = {"start": first["start"], "end": min(float(first["end"]), float(first["start"]) + 3600)}
        opened = run_a.schedule_endpoint(rid_a, free_slots=[slot]).start(
            rid_b, [slot], timezone="UTC", duration_minutes=30, peer_label="Beta")
        neg = opened["negotiation"]["negotiation_id"]
        beta_seen = await run_b.handle_message(rid_b, {
            "text": opened["frame"], "chat_ref": "#201", "chat_type": "direct"})
        alpha_seen = await run_a.handle_message(rid_a, {
            "text": rec_b.frames()[-1], "chat_ref": "#200", "chat_type": "direct"})
        await run_a.handle_message(rid_a, {"text": f"::CB::ppxok_{neg}",
                                           "chat_ref": "#100", "chat_type": "direct"})
        await run_b.handle_message(rid_b, {"text": rec_a.frames()[-1],
                                           "chat_ref": "#201", "chat_type": "direct"})
        await run_b.handle_message(rid_b, {"text": f"::CB::ppxok_{neg}",
                                           "chat_ref": "#101", "chat_type": "direct"})
        final = await run_a.handle_message(rid_a, {"text": rec_b.frames()[-1],
                                                   "chat_ref": "#200", "chat_type": "direct"})
        return {"neg": neg, "slot": slot, "beta_seen": beta_seen,
                "alpha_seen": alpha_seen, "final": final,
                "alpha_row": db.get_schedule_negotiation(rid_a, neg),
                "beta_row": db.get_schedule_negotiation(rid_b, neg)}

    result = h.async_run(flow)
    t.eq("运行时：对端处理出共识", result["beta_seen"]["status"], "consensus_reached")
    t.eq("运行时：发起方处理出共识", result["alpha_seen"]["status"], "consensus_reached")
    t.eq("运行时：双签闭环 confirmed", result["alpha_row"]["status"], "confirmed")
    t.eq("运行时：对端也 confirmed", result["beta_row"]["status"], "confirmed")
    t.check("运行时：双侧签名都落库",
            bool(result["alpha_row"]["owner_sig"]) and bool(result["alpha_row"]["peer_sig"]),
            str({k: bool(result["alpha_row"][k]) for k in ("owner_sig", "peer_sig")}))

    owner_cards = [card for card in rec_b.cards() if card["chat"].endswith("#101")]
    t.check("运行时：确认卡片只送对端主人", owner_cards and len(owner_cards) == len(rec_b.cards()),
            str([card["chat"] for card in rec_b.cards()]))
    t.check("运行时：发起方卡片只送自己的主人",
            rec_a.cards() and all(card["chat"].endswith("#100") for card in rec_a.cards()),
            str([card["chat"] for card in rec_a.cards()]))
    t.check("运行时：帧走配对会话不走主人",
            rec_a.frames() and all(
                send["chat"].endswith("#200") for send in rec_a.sends
                if (send["text"] or "").startswith(SCHEDULE_MARKER)),
            str([send["chat"] for send in rec_a.sends]))

    async def unpaired() -> Dict[str, Any]:
        gamma = db.create_bot("gamma", 5623)
        rec = _Recorder()
        run_g = AgentRuntime(db=db, settings=settings, sender=build_sender(rec),
                             node_transport=node)
        decision = await run_g.handle_message(gamma["id"], {
            "text": rec_a.frames()[0], "chat_ref": "#999", "chat_type": "direct"})
        return {"decision": decision, "gamma": gamma["id"]}

    stranger = h.async_run(unpaired)
    t.eq("运行时：未配对帧被忽略", stranger["decision"]["metadata"].get("reason"), "unpaired")
    t.eq("运行时：未配对不写协商",
         db.list_schedule_negotiations(stranger["gamma"]), [])

    audit = db.recent_negotiations(stage="schedule", limit=200)
    t.check("运行时审计有日程条目", len(audit) > 0, str(len(audit)))
    dumped = json.dumps(audit, ensure_ascii=False)
    t.check("审计里没有帧原文", SCHEDULE_MARKER not in dumped, dumped[:120])
    for secret in (SECRET_TITLE, SECRET_NOTE, SECRET_EMAIL, SECRET_PLACE):
        t.check(f"运行时审计不含 {secret}", secret not in dumped, dumped[:120])


GROUPS: Dict[str, Any] = {
    "workflow": group_workflow,
    "schedule_negotiate": group_schedule_negotiate,
}
