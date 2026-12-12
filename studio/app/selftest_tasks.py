"""统一任务生命周期与生态适配器的自检分组（E1–E3）。

两层证据刻意分开：

* ``task_lifecycle``：状态机、审批密码学绑定、幂等、事务 Outbox、审计零明文；
* ``eco_adapters``：Mac Node 注册表/回调校验、Service Suite 数据最小化与密钥
  轮换、任务卡片与审批回执桥。

本模块不建 socket、不连接真实 Mac Node / Service Suite hub：适配器一律注入
假 transport / 假客户端。真实联调结论只出现在 ``docs/engineering`` 的报告里，
并且必须标注 BLOCKED。
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional

from . import pap_crypto, pap_node, pap_suite
from .chat_task_cards import TaskCardError, TaskChatBridge
from .database import Database
from .mac_node_registry import (
    CallbackVerifier,
    MacNodeRegistry,
    NodeRegistryError,
    PAPNodeAdapter,
)
from .suite_registry import (
    PAPSuiteAdapter,
    ServiceRegistry,
    ServiceRegistryError,
    SUITE_PAYLOAD_KEYS,
    sanitize_suite_payload,
)
from .task_lifecycle import (
    ApprovalService,
    AuditService,
    EventOutbox,
    TaskError,
    TaskOrchestrator,
    derive_approval_seed,
    new_task_id,
)


class _Clock:
    def __init__(self, start: float = 1_000_000.0) -> None:
        self.now = float(start)

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> float:
        self.now += float(seconds)
        return self.now


def _seed() -> str:
    return pap_crypto.b64url_encode(os.urandom(32))


def _public(seed: str) -> str:
    return pap_crypto.public_key_b64_from_seed(seed)


def _expect(t: Any, label: str, code: str, fn: Callable[[], Any]) -> None:
    try:
        fn()
    except (TaskError, NodeRegistryError, ServiceRegistryError, TaskCardError) as exc:
        t.eq(label, getattr(exc, "code", "?"), code)
        return
    except Exception as exc:  # noqa: BLE001 - 错误类型本身就是断言对象
        t.check(label, False, f"期望 {code}，收到 {type(exc).__name__}: {exc}")
        return
    t.check(label, False, f"期望 {code}，实际未拒绝")


class _Bus:
    """一套共享同一 DB/时钟的编排器组件。"""

    def __init__(self, db: Database, clock: _Clock, seed: str) -> None:
        self.db = db
        self.clock = clock
        self.seed = seed
        approvals = ApprovalService(db, seed_provider=lambda: seed, clock=clock)
        audit = AuditService(db, clock=clock)
        outbox = EventOutbox(db, clock=clock)
        self.orch = TaskOrchestrator(db, outbox=outbox, audit=audit, approvals=approvals, clock=clock)
        self.outbox = outbox


def _make_task(
    bus: _Bus,
    key: str,
    *,
    channel: str = "node",
    capability: str = "llm.inference",
    owner: str = "owner@chat",
    target: str = "node-1",
    approval: bool = True,
    expires_in: float = 0.0,
    request: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    outcome = bus.orch.create(
        idempotency_key=key,
        channel=channel,
        capability=capability,
        request=request if request is not None else {"prompt": "hello"},
        owner_identity=owner,
        target=target,
        approval_required=approval,
        expires_in=expires_in,
    )
    return outcome["task"]


def _drive_to_accepted(bus: _Bus, task: Dict[str, Any], targets: Iterable[str] = ("node-1",)) -> Dict[str, Any]:
    tid = task["task_id"]
    bus.orch.transition(tid, "VALIDATING")
    if task["approval_required"]:
        bus.orch.transition(tid, "PENDING_APPROVAL")
        bus.orch.approve(tid, approver_identity=str(task["owner_identity"]), targets=list(targets))
        bus.orch.transition(tid, "QUEUED")
    else:
        bus.orch.transition(tid, "QUEUED")
    bus.orch.transition(tid, "DISPATCHING", targets=list(targets))
    bus.orch.transition(tid, "ACCEPTED")
    return bus.orch.get(tid)


# ------------------------------------------------------------------ lifecycle
def group_task_lifecycle(t: Any, harness: Any) -> None:
    root = Path(tempfile.mkdtemp(dir=str(harness.root), prefix="tasks-"))
    clock = _Clock()
    seed = derive_approval_seed(_seed())

    # ---- 迁移幂等 + 表齐全
    db = Database(root / "lifecycle.db")
    db.migrate()
    versions = [int(row[0]) for row in db.conn.execute("SELECT version FROM schema_migrations ORDER BY version")]
    t.eq("迁移版本序列", versions, list(range(1, len(versions) + 1)))
    t.eq("schema 版本 17", versions[-1], 17)
    db.migrate()
    again = [int(row[0]) for row in db.conn.execute("SELECT version FROM schema_migrations ORDER BY version")]
    t.eq("migrate 幂等", again, versions)
    tables = {
        str(row[0]) for row in db.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'task_%' OR name LIKE 'pap_%' OR name='lifecycle_tasks'"
        )
    }
    for name in ("lifecycle_tasks", "task_approvals", "task_outbox", "task_audit",
                 "task_callback_seen", "task_nonces", "pap_nodes", "pap_services", "pap_service_keys"):
        t.check(f"表存在 {name}", name in tables)

    bus = _Bus(db, clock, seed)
    orch = bus.orch

    # ---- 形状与幂等键
    _expect(t, "task_id 路径穿越被拒", "task_id_invalid", lambda: orch.get("../../etc/passwd"))
    _expect(t, "幂等键过短被拒", "idempotency_key_invalid",
            lambda: _make_task(bus, "short"))
    _expect(t, "未知通道被拒", "channel_invalid",
            lambda: _make_task(bus, "selftest-chan-01", channel="smtp"))
    _expect(t, "需要审批必须有 Chat 所有者", "owner_identity_required",
            lambda: _make_task(bus, "selftest-owner-01", owner=""))

    first = _make_task(bus, "selftest-idem-01")
    dup = orch.create(
        idempotency_key="selftest-idem-01", channel="node", capability="llm.inference",
        request={"prompt": "hello"}, owner_identity="owner@chat", target="node-1",
    )
    t.check("同键同请求幂等", dup["duplicate"] and dup["task"]["task_id"] == first["task_id"])
    _expect(t, "同键异请求冲突", "idempotency_conflict",
            lambda: orch.create(
                idempotency_key="selftest-idem-01", channel="node", capability="llm.inference",
                request={"prompt": "different"}, owner_identity="owner@chat", target="node-1",
            ))

    # ---- 状态机：非法跃迁与审批阻断
    _expect(t, "CREATED 不能直接排队", "invalid_transition",
            lambda: orch.transition(first["task_id"], "QUEUED"))
    _expect(t, "CREATED 不能直接批准", "unexpected_status",
            lambda: orch.approve(first["task_id"], approver_identity="owner@chat", targets=["node-1"]))
    orch.transition(first["task_id"], "VALIDATING")
    _expect(t, "需要审批不能跳过审批", "approval_bypassed",
            lambda: orch.transition(first["task_id"], "QUEUED"))
    orch.transition(first["task_id"], "PENDING_APPROVAL")
    _expect(t, "错误身份不能批准", "approval_owner_mismatch",
            lambda: orch.approve(first["task_id"], approver_identity="intruder@chat", targets=["node-1"]))
    approved = orch.approve(first["task_id"], approver_identity="owner@chat", targets=["node-1"])
    t.eq("批准后进入 APPROVED", approved["task"]["status"], "APPROVED")
    t.check("批准回执重复幂等", orch.approve(
        first["task_id"], approver_identity="owner@chat", targets=["node-1"])["duplicate"])
    _expect(t, "已批准也拒绝错误身份", "approval_owner_mismatch",
            lambda: orch.approve(first["task_id"], approver_identity="intruder@chat", targets=["node-1"]))

    # ---- 审批绑定：伪造签名 / 篡改 / 范围 / 过期 / 撤销 / 一次性
    forged_bus = _Bus(db, clock, derive_approval_seed(_seed()))
    task_now = orch.get(first["task_id"])
    _expect(t, "异种子审批验签失败", "approval_signature_invalid",
            lambda: forged_bus.orch.approvals.authorize(task_now, targets=["node-1"]))

    tampered = dict(task_now["scope"])
    tampered.update({"files": True, "network": True, "write": True})
    with db._lock:
        db.conn.execute(
            "UPDATE task_approvals SET scope_json = ? WHERE task_id = ?",
            (json.dumps(tampered), first["task_id"]),
        )
        db.conn.commit()
    _expect(t, "篡改审批范围被绑定摘要识破", "approval_signature_invalid",
            lambda: orch.approvals.authorize(orch.get(first["task_id"]), targets=["node-1"]))
    with db._lock:
        db.conn.execute(
            "UPDATE task_approvals SET scope_json = ? WHERE task_id = ?",
            (json.dumps(dict(task_now["scope"])), first["task_id"]),
        )
        db.conn.commit()

    _expect(t, "派发目标超出审批范围被拒", "approval_scope_mismatch",
            lambda: orch.approvals.authorize(orch.get(first["task_id"]), targets=["node-other"]))
    granted = orch.approvals.authorize(orch.get(first["task_id"]), targets=["node-1"], consume=True)
    _expect(t, "一次性审批消费后不可复用", "approval_consumed",
            lambda: orch.approvals.authorize(orch.get(first["task_id"]), targets=["node-1"]))

    ttl_task = _make_task(bus, "selftest-ttl-01")
    orch.transition(ttl_task["task_id"], "VALIDATING")
    orch.transition(ttl_task["task_id"], "PENDING_APPROVAL")
    orch.approve(ttl_task["task_id"], approver_identity="owner@chat", targets=["node-1"], ttl_seconds=5)
    clock.advance(6)
    _expect(t, "过期审批不可用", "approval_expired",
            lambda: orch.approvals.authorize(orch.get(ttl_task["task_id"]), targets=["node-1"]))
    clock.advance(-6)

    rvk_task = _make_task(bus, "selftest-rvk-01")
    orch.transition(rvk_task["task_id"], "VALIDATING")
    orch.transition(rvk_task["task_id"], "PENDING_APPROVAL")
    orch.approve(rvk_task["task_id"], approver_identity="owner@chat", targets=["node-1"])
    t.eq("撤销审批返回行数", orch.approvals.revoke(rvk_task["task_id"]), 1)
    _expect(t, "撤销后的审批不可用", "approval_revoked",
            lambda: orch.approvals.authorize(orch.get(rvk_task["task_id"]), targets=["node-1"]))
    t.check("valid_for 对撤销审批为假", not orch.approvals.valid_for(orch.get(rvk_task["task_id"])))

    # ---- 正常闭环 + 回调幂等 + 终态锁
    happy = _make_task(bus, "selftest-happy-01")
    accepted = _drive_to_accepted(bus, happy)
    t.eq("派发受理进入 ACCEPTED", accepted["status"], "ACCEPTED")
    outcome = orch.record_callback(
        happy["task_id"], channel="node", dedupe_id="pap-msg-happy-01",
        outcome="succeeded", result={"output_sha256": "a" * 64},
    )
    t.eq("回调成功进入 SUCCEEDED", outcome["task"]["status"], "SUCCEEDED")
    replay = orch.record_callback(
        happy["task_id"], channel="node", dedupe_id="pap-msg-happy-01",
        outcome="succeeded", result={"output_sha256": "a" * 64},
    )
    t.check("重复回调幂等", replay["duplicate"])
    _expect(t, "终态拒绝新回调", "task_state_conflict",
            lambda: orch.record_callback(
                happy["task_id"], channel="node", dedupe_id="pap-msg-happy-02",
                outcome="failed", error_code="late"))
    _expect(t, "终态锁定", "terminal_locked",
            lambda: orch.transition(happy["task_id"], "QUEUED"))

    fail_task = _drive_to_accepted(bus, _make_task(bus, "selftest-fail-01"))
    failed = orch.record_callback(
        fail_task["task_id"], channel="node", dedupe_id="pap-msg-fail-01",
        outcome="failed", error_code="node_unavailable",
    )
    t.check("失败回调进入 FAILED 并带原因码",
            failed["task"]["status"] == "FAILED" and failed["task"]["error_code"] == "node_unavailable")
    _expect(t, "失败终态不可重新执行", "terminal_locked",
            lambda: orch.transition(fail_task["task_id"], "QUEUED"))

    # ---- 拒绝 / 吊销 / 过期 / 取消
    rej = _make_task(bus, "selftest-rej-01")
    orch.transition(rej["task_id"], "VALIDATING")
    orch.transition(rej["task_id"], "PENDING_APPROVAL")
    orch.reject(rej["task_id"], approver_identity="owner@chat", reason="owner_declined")
    t.eq("拒绝进入 REJECTED", orch.get(rej["task_id"])["status"], "REJECTED")
    _expect(t, "已拒绝不能批准", "unexpected_status",
            lambda: orch.approve(rej["task_id"], approver_identity="owner@chat", targets=["node-1"]))
    _expect(t, "已拒绝不能复活", "terminal_locked",
            lambda: orch.transition(rej["task_id"], "QUEUED"))

    rev = _make_task(bus, "selftest-rev-01")
    orch.transition(rev["task_id"], "VALIDATING")
    orch.transition(rev["task_id"], "PENDING_APPROVAL")
    orch.revoke(rev["task_id"], reason="operator_revoked")
    t.eq("吊销进入 REVOKED", orch.get(rev["task_id"])["status"], "REVOKED")
    t.check("吊销幂等", orch.revoke(rev["task_id"])["duplicate"])
    _expect(t, "已吊销不能批准", "unexpected_status",
            lambda: orch.approve(rev["task_id"], approver_identity="owner@chat", targets=["node-1"]))

    expired = _make_task(bus, "selftest-exp-01", expires_in=10)
    orch.transition(expired["task_id"], "VALIDATING")
    orch.transition(expired["task_id"], "PENDING_APPROVAL")
    clock.advance(11)
    swept = orch.sweep()
    t.check("巡检过期任务", swept["expired_tasks"] >= 1)
    t.eq("过期进入 EXPIRED", orch.get(expired["task_id"])["status"], "EXPIRED")
    _expect(t, "过期任务不能执行回调", "task_state_conflict",
            lambda: orch.record_callback(
                expired["task_id"], channel="node", dedupe_id="pap-msg-exp-01",
                outcome="succeeded", result={"output_sha256": "b" * 64}))
    clock.advance(-11)

    cancel = _make_task(bus, "selftest-cancel-01", approval=False)
    orch.transition(cancel["task_id"], "VALIDATING")
    orch.transition(cancel["task_id"], "QUEUED")
    requested = orch.cancel(cancel["task_id"], reason="owner_cancel")
    t.eq("取消先进入 CANCEL_REQUESTED", requested["task"]["status"], "CANCEL_REQUESTED")
    done = orch.confirm_cancel(cancel["task_id"])
    t.eq("确认取消进入 CANCELLED", done["task"]["status"], "CANCELLED")
    t.check("取消幂等", orch.cancel(cancel["task_id"])["duplicate"])

    # ---- Outbox：同事务、离线补发、退避、白名单
    created_events = bus.outbox.pending(limit=200)
    created_ids = {row["dedupe_key"] for row in created_events}
    t.check("创建事件与事务同写", f"{first['task_id']}:task.created" in created_ids)
    payload = next(row["event"] for row in created_events if row["task_id"] == first["task_id"])
    t.check("事件载荷键在白名单内", set(payload) <= set(
        ("task_id", "channel", "capability", "status", "target", "owner",
         "approval_required", "scope", "expires_at", "error_code")))
    t.check("事件载荷不含请求正文", "prompt" not in payload and "hello" not in json.dumps(payload))

    def boom(_event: Mapping[str, Any]) -> None:
        raise RuntimeError("chat offline")

    outcome = bus.outbox.drain(boom, limit=200)
    t.check("离线投递失败按退避保留", outcome["failed"] >= 1 and outcome["backlog"]["pending"] >= 1)
    t.eq("退避窗口内不重投", len(bus.outbox.pending(limit=200)), 0)
    clock.advance(3)
    delivered = []
    outcome = bus.outbox.drain(lambda event: delivered.append(event), limit=200)
    t.check("恢复后补发成功", outcome["delivered"] >= 1 and not outcome["backlog"]["pending"])

    # ---- 审计零明文：请求正文与审批种子不得出现在任何审计/事件/审批列
    canary = "CHATBODY-CANARY-7f3a"
    secret_canary = "SK-SECRET-CANARY-91"
    leak_task = _make_task(
        bus, "selftest-leak-01",
        request={"prompt": canary, "text": "private text", "api_token": secret_canary},
    )
    orch.transition(leak_task["task_id"], "VALIDATING")
    orch.transition(leak_task["task_id"], "PENDING_APPROVAL")
    orch.approve(leak_task["task_id"], approver_identity="owner@chat", targets=["node-1"])
    leaks: List[str] = []
    tables = [str(row[0]) for row in db.conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    for table in tables:
        cols = [str(row[1]) for row in db.conn.execute(f"PRAGMA table_info({table})")]
        cols = [c for c in cols if not (table == "lifecycle_tasks" and c == "request_json")]
        if not cols:
            continue
        rows = db.conn.execute(f"SELECT {', '.join(cols)} FROM {table}").fetchall()
        for row in rows:
            for col, value in zip(cols, row):
                if isinstance(value, str) and (canary in value or secret_canary in value or seed in value):
                    leaks.append(f"{table}.{col}")
    t.eq("审计/事件/审批零明文", leaks, [])

    # ---- 持久化 nonce：重启后仍拒绝重放
    orch.guard_nonce("node-callback:node-1", "nonce-abc", clock.now + 600)
    restarted = _Bus(db, clock, seed)
    _expect(t, "nonce 重启后仍一次性", "replayed_nonce",
            lambda: restarted.orch.guard_nonce("node-callback:node-1", "nonce-abc", clock.now + 600))
    stats = orch.stats()
    t.check("统计含 16 态计数", set(stats["tasks"]) >= {"SUCCEEDED", "FAILED", "REJECTED", "EXPIRED", "REVOKED"})
    t.check("统计总数一致", stats["total"] >= 9)
    t.check("列表过滤通道", all(row["channel"] == "node" for row in orch.list(channel="node", limit=200)))
    db.close()


# ------------------------------------------------------------------ adapters
def _node_callback(seed: str, task_id: str, *, message_id: str = "pap-msg-cb-01",
                   status: str = "succeeded", issued_at: str = "", capability: str = "llm.inference") -> Dict[str, Any]:
    issued = issued_at or pap_node.iso_timestamp(time.time())
    envelope: Dict[str, Any] = {
        "pap_version": pap_node.NODE_PAP_VERSION,
        "message_id": message_id,
        "task_id": task_id,
        "capability": capability,
        "status": status,
        "sender_node": "node-1",
        "sender_key": _public(seed),
        "result": {
            "output_sha256": "c" * 64,
            "output_bytes": 3,
            "output_characters": 3,
            "fields": {"model": "popopx-small", "input_characters": 3},
        } if status == "succeeded" else None,
        "error_code": None if status == "succeeded" else "unavailable",
        "issued_at": issued,
        "metrics": {
            "received_at": issued, "started_at": issued, "finished_at": issued,
            "queue_ms": 0, "execution_ms": 5, "total_ms": 5,
        },
    }
    envelope["signature"] = pap_crypto.sign_message(seed, pap_node.callback_signing_body(envelope).encode("utf-8"))
    return envelope


def group_eco_adapters(t: Any, harness: Any) -> None:
    root = Path(tempfile.mkdtemp(dir=str(harness.root), prefix="eco-"))
    clock = _Clock()
    db = Database(root / "eco.db")
    db.migrate()

    # ---- Mac Node 注册表：发现只是候选
    nodes = MacNodeRegistry(db, clock=clock)
    ingested = nodes.ingest_discovery([{"node_id": "node-mdns-1", "host": "192.168.1.20", "port": 8766}])
    t.eq("mDNS 候选落 DISCOVERED", ingested[0]["status"], "DISCOVERED")
    t.check("发现不自动信任", nodes.get("node-mdns-1")["status"] == "DISCOVERED"
            and nodes.get("node-mdns-1")["public_key"] == "")
    _expect(t, "无公钥不能信任", "node_key_missing",
            lambda: nodes.trust("node-mdns-1", expected_fingerprint="x"))
    _expect(t, "坏 port 候选被拒", "candidate_invalid",
            lambda: nodes.ingest_discovery([{"node_id": "node-mdns-2", "host": "10.0.0.2", "port": "abc"}]))

    node_seed = _seed()
    node_pub = _public(node_seed)
    nodes.register_candidate("node-1", base_url="http://127.0.0.1:18766", public_key=node_pub)
    _expect(t, "指纹不符拒绝信任", "fingerprint_mismatch",
            lambda: nodes.trust("node-1", expected_fingerprint="0" * 16, capabilities=[{"name": "llm.inference"}]))
    _expect(t, "未注册能力在信任期拒收", "capability_unknown",
            lambda: nodes.trust("node-1", expected_fingerprint=pap_crypto.fingerprint(node_pub),
                                capabilities=[{"name": "media.transcode"}]))
    _expect(t, "shell 类能力名拒收", "capability_shell_refused",
            lambda: nodes.trust("node-1", expected_fingerprint=pap_crypto.fingerprint(node_pub),
                                capabilities=[{"name": "shell.exec"}]))
    trusted = nodes.trust(
        "node-1", expected_fingerprint=pap_crypto.fingerprint(node_pub),
        capabilities=[{"name": "llm.inference", "permission": "read", "timeout_seconds": 30},
                      {"name": "text.summarize", "permission": "read", "timeout_seconds": 15}],
    )
    t.eq("显式信任后 TRUSTED", trusted["status"], "TRUSTED")
    _expect(t, "非 READY 不能派发", "node_not_ready", lambda: nodes.check_dispatch("node-1", "llm.inference"))
    _expect(t, "未心跳节点不可派发的发现态", "node_untrusted",
            lambda: nodes.heartbeat("node-mdns-1"))
    _expect(t, "未登记能力派发被拒", "capability_not_registered",
            lambda: (nodes.heartbeat("node-1"), nodes.check_dispatch("node-1", "media.process")))
    nodes.heartbeat("node-1")
    decision = nodes.check_dispatch("node-1", "llm.inference")
    t.eq("派发闸给出权限级", decision["permission"], "read")
    t.eq("派发闸给出超时", decision["timeout_seconds"], 30)
    nodes.heartbeat("node-1", busy=True)
    _expect(t, "BUSY 不能派发", "node_not_ready", lambda: nodes.check_dispatch("node-1", "llm.inference"))
    nodes.heartbeat("node-1")

    # ---- SSRF：私网节点必须显式放行且已钉扎
    private_seed = _seed()
    nodes.register_candidate("node-private", base_url="http://10.9.8.7:8766", public_key=_public(private_seed))
    _expect(t, "私网节点未放行时拒绝信任", "bad_url",
            lambda: nodes.trust("node-private", expected_fingerprint=pap_crypto.fingerprint(_public(private_seed)),
                                capabilities=[{"name": "llm.inference"}], allow_private=False))
    nodes.trust("node-private", expected_fingerprint=pap_crypto.fingerprint(_public(private_seed)),
                capabilities=[{"name": "llm.inference"}], allow_private=True)
    t.eq("允许私网后可信任", nodes.get("node-private")["status"], "TRUSTED")
    nodes.register_candidate("node-host", base_url="https://node.example.com:8443", public_key=_public(_seed()))
    _expect(t, "域名节点被拒", "bad_url",
            lambda: nodes.trust("node-host", expected_fingerprint=pap_crypto.fingerprint(nodes.get("node-host")["public_key"]),
                                capabilities=[{"name": "llm.inference"}], allow_private=True))

    # ---- 适配器：信封只走 pap_node 十二键格式
    captured: Dict[str, Any] = {}

    async def fake_transport(method: str, url: str, headers: Dict[str, str],
                             body: Optional[bytes], timeout: float) -> Any:
        envelope = json.loads((body or b"{}").decode("utf-8"))
        captured["url"] = url
        captured["headers"] = dict(headers)
        captured["envelope"] = envelope
        return 200, json.dumps(
            {"pap_version": pap_node.NODE_PAP_VERSION, "task_id": envelope["task_id"], "status": "succeeded"}
        ).encode("utf-8")

    adapter = PAPNodeAdapter(
        nodes, sender="bot-studio", seed_provider=lambda: _seed(), token_provider=lambda: "node-token",
        callback_url="http://127.0.0.1:8090/api/pap/v1/tasks/node-callback",
        allow_private=True, transport=fake_transport, clock=clock,
    )

    payload = {"prompt": "hi", "text": "", "model": "", "media_base64": ""}
    receipt = asyncio.run(adapter.dispatch(node_id="node-1", capability="llm.inference",
                                           payload=payload, task_id=new_task_id()))
    t.eq("节点派发回执状态", receipt["status"], "succeeded")
    envelope = captured["envelope"]
    t.check("信封字段为 pap_node 闭集", set(envelope) == {
        "pap_version", "message_id", "task_id", "sender", "sender_key", "target_node",
        "capability", "issued_at", "callback_url", "payload", "payload_sha256", "signature"})
    t.check("信封 payload 只含四字段", set(envelope["payload"]) == set(pap_node.PAYLOAD_FIELDS))
    t.eq("回调地址钉在 8090", envelope["callback_url"],
         "http://127.0.0.1:8090/api/pap/v1/tasks/node-callback")
    t.eq("令牌只进请求头", captured["headers"].get("X-PPX-Token"), "node-token")

    with db._lock:
        db.conn.execute("UPDATE pap_nodes SET base_url = 'http://8.8.8.8:80' WHERE node_id = 'node-1'")
        db.conn.commit()
    _expect(t, "派发前 URL 重验（SSRF）", "bad_url",
            lambda: asyncio.run(adapter.dispatch(node_id="node-1", capability="llm.inference",
                                                 payload=payload, task_id=new_task_id())))
    with db._lock:
        db.conn.execute("UPDATE pap_nodes SET base_url = 'http://127.0.0.1:18766' WHERE node_id = 'node-1'")
        db.conn.commit()

    # ---- 回调校验器：验签 + 时间窗 + 重放（持久化 nonce）+ 吊销
    clock.now = time.time()
    bus = _Bus(db, clock, derive_approval_seed(_seed()))
    verifier = CallbackVerifier(nodes, nonce_guard=bus.orch.guard_nonce, clock=clock)
    cb_task = new_task_id()
    good = _node_callback(node_seed, cb_task)
    checked = verifier.verify(good, expected_task_id=cb_task, expected_capability="llm.inference", node_id="node-1")
    t.eq("合法回调验签通过", checked["status"], "succeeded")
    _expect(t, "回调 message_id 重放被拒", "callback_replayed",
            lambda: verifier.verify(good, expected_task_id=cb_task, expected_capability="llm.inference", node_id="node-1"))
    forged = _node_callback(_seed(), cb_task, message_id="pap-msg-cb-forged")
    _expect(t, "异钥回调被拒", "callback_key_mismatch",
            lambda: verifier.verify(forged, expected_task_id=cb_task, expected_capability="llm.inference", node_id="node-1"))
    stale = _node_callback(node_seed, cb_task, message_id="pap-msg-cb-stale",
                           issued_at=pap_node.iso_timestamp(clock.now - 400))
    _expect(t, "超时间窗回调被拒", "callback_outside_window",
            lambda: verifier.verify(stale, expected_task_id=cb_task, expected_capability="llm.inference", node_id="node-1"))
    nodes.revoke("node-1", reason="selftest")
    _expect(t, "吊销节点回调被拒", "node_revoked",
            lambda: verifier.verify(_node_callback(node_seed, cb_task, message_id="pap-msg-cb-rev"),
                                    expected_task_id=cb_task, expected_capability="llm.inference", node_id="node-1"))

    # ---- Service Suite：数据最小化
    payload = sanitize_suite_payload(
        task_id=new_task_id(), capability="text.summarize",
        object_refs=["doc-1", "doc-2"],
        params={"note": "hi", "api_token": "sk-live-123", "retries": 2, "flag": True},
    )
    t.check("suite payload 四类字段", set(payload) == set(SUITE_PAYLOAD_KEYS))
    t.eq("敏感参数掩码", payload["params_masked"]["api_token"], "***")
    t.eq("整数参数保留", payload["params_masked"]["retries"], 2)
    _expect(t, "正文参数键拒收", "suite_payload_refused",
            lambda: sanitize_suite_payload(task_id=new_task_id(), capability="text.summarize",
                                           params={"message": "chat body"}))
    _expect(t, "对象引用路径穿越拒收", "object_ref_invalid",
            lambda: sanitize_suite_payload(task_id=new_task_id(), capability="text.summarize",
                                           object_refs=["../etc/passwd"]))
    _expect(t, "参数键形状校验", "suite_param_invalid",
            lambda: sanitize_suite_payload(task_id=new_task_id(), capability="text.summarize",
                                           params={"BadKey": "x"}))
    _expect(t, "非标量参数拒收", "suite_payload_refused",
            lambda: sanitize_suite_payload(task_id=new_task_id(), capability="text.summarize",
                                           params={"blob": 3.14}))

    # ---- Service Suite：信任 / 轮换 / 吊销 / 验签
    services = ServiceRegistry(db, clock=clock)
    hub_seed = _seed()
    hub_pub = _public(hub_seed)
    services.trust("suite-1", public_key=hub_pub)
    t.eq("服务信任", services.get("suite-1")["status"], "trusted")
    _expect(t, "保留能力不可派发", "capability_invalid",
            lambda: services.check_dispatch("suite-1", pap_suite.CALLBACK_CAPABILITY))
    _expect(t, "入站能力不可外派", "capability_invalid",
            lambda: services.check_dispatch("suite-1", pap_suite.INBOUND_CAPABILITY))
    t.eq("派发闸可用键", services.check_dispatch("suite-1", "text.summarize")["public_keys"], [hub_pub])

    hub_seed2 = _seed()
    rotated = services.rotate("suite-1", new_public_key=_public(hub_seed2))
    t.eq("轮换状态", rotated["status"], "rotated")
    keys = services.keys("suite-1")
    t.eq("轮换后键数", len(keys), 2)
    t.eq("旧钥退休", [row["status"] for row in keys], ["retired", "active"])
    t.eq("在途信封仍可验（active+retired）", services.verification_keys("suite-1"), [hub_pub, _public(hub_seed2)])
    t.eq("派发只用 active 键", services.active_keys("suite-1"), [_public(hub_seed2)])
    _expect(t, "重复登记旧钥冲突", "service_key_conflict",
            lambda: services.rotate("suite-1", new_public_key=hub_pub))
    services.revoke("suite-1", reason="selftest")
    t.eq("吊销服务", services.get("suite-1")["status"], "revoked")
    _expect(t, "吊销服务禁止派发", "service_revoked",
            lambda: services.check_dispatch("suite-1", "text.summarize"))

    clock_ms = lambda: int(clock.now * 1000)
    suite_adapter = PAPSuiteAdapter(services, client_factory=lambda: None,
                                    nonce_guard=bus.orch.guard_nonce, clock_ms=clock_ms)
    pending_nonce: Dict[str, Any] = {}

    async def _roundtrip() -> Dict[str, Any]:
        inbound = pap_suite.build_envelope(
            source_product="service-suite", target_capability=pap_suite.INBOUND_CAPABILITY,
            payload={}, seed_b64url=hub_seed, task_id=new_task_id(), now_ms_value=clock_ms(),
        )
        verified = suite_adapter.verify_inbound(inbound, service_id="suite-2")
        replay_error = ""
        try:
            suite_adapter.verify_inbound(inbound, service_id="suite-2")
        except ServiceRegistryError as exc:
            replay_error = exc.code
        return {"envelope": verified, "replay_error": replay_error, "raw": inbound}

    # 服务已吊销，先换一个新服务做入站验签
    services.trust("suite-2", public_key=hub_pub)
    suite_adapter.registry = services
    rt = asyncio.run(_roundtrip())
    t.eq("入站信封验签通过", str(rt["envelope"]["target_capability"]), pap_suite.INBOUND_CAPABILITY)
    t.eq("入站 nonce 重放被拒", rt["replay_error"], "replayed_nonce")

    wrong_target = pap_suite.build_envelope(
        source_product="service-suite", target_capability="text.summarize",
        payload={}, seed_b64url=hub_seed, task_id=new_task_id(), now_ms_value=clock_ms(),
    )
    _expect(t, "入站能力不符被拒", "target_capability_invalid",
            lambda: suite_adapter.verify_inbound(wrong_target, service_id="suite-2"))
    dirty = pap_suite.build_envelope(
        source_product="service-suite", target_capability=pap_suite.INBOUND_CAPABILITY,
        payload={"text": "chat body"}, seed_b64url=hub_seed, task_id=new_task_id(), now_ms_value=clock_ms(),
    )
    _expect(t, "入站要求空 payload", "payload_not_empty",
            lambda: suite_adapter.verify_inbound(dirty, service_id="suite-2"))
    stray = pap_suite.build_envelope(
        source_product="client", target_capability=pap_suite.INBOUND_CAPABILITY,
        payload={}, seed_b64url=_seed(), task_id=new_task_id(), now_ms_value=clock_ms(),
    )
    _expect(t, "未登记公钥的入站被拒", "signature_invalid",
            lambda: suite_adapter.verify_inbound(stray, service_id="suite-2"))

    callback_env = pap_suite.build_envelope(
        source_product="service-suite", target_capability=pap_suite.CALLBACK_CAPABILITY,
        payload={"status": "succeeded", "result": {"status": "ok"}},
        seed_b64url=hub_seed, task_id=new_task_id(), now_ms_value=clock_ms(),
    )
    verified_cb = suite_adapter.verify_callback(callback_env, service_id="suite-2")
    t.eq("pap.callback 验签并归一", verified_cb["callback"]["status"], "succeeded")
    _expect(t, "回调 nonce 重放被拒", "replayed_nonce",
            lambda: suite_adapter.verify_callback(callback_env, service_id="suite-2"))
    forged_cb = pap_suite.build_envelope(
        source_product="service-suite", target_capability=pap_suite.CALLBACK_CAPABILITY,
        payload={"status": "failed", "error": {"code": "boom"}},
        seed_b64url=_seed(), task_id=new_task_id(), now_ms_value=clock_ms(),
    )
    _expect(t, "伪造回调签名被拒", "signature_invalid",
            lambda: suite_adapter.verify_callback(forged_cb, service_id="suite-2"))

    suite_payloads: List[Dict[str, Any]] = []

    class FakeSuiteClient:
        async def dispatch(self, capability: str, payload: Dict[str, Any], *, task_id: str = "",
                           ttl_ms: int = 60000) -> Dict[str, Any]:
            suite_payloads.append({"capability": capability, "payload": dict(payload)})
            return {"task_id": task_id, "status": "dispatched"}

    dispatching = PAPSuiteAdapter(services, client_factory=lambda: FakeSuiteClient(), clock_ms=clock_ms)
    result = asyncio.run(dispatching.dispatch(
        service_id="suite-2", capability="text.summarize", task_id=new_task_id(),
        object_refs=["doc-9"], params={"api_token": "sk-live-9", "retries": 1},
    ))
    t.eq("suite 派发回执", result["status"], "dispatched")
    t.check("派发 payload 仍是最小化字段", set(suite_payloads[0]["payload"]) <= set(SUITE_PAYLOAD_KEYS))
    t.eq("派发时 token 已掩码", suite_payloads[0]["payload"]["params_masked"]["api_token"], "***")

    # ---- 任务卡片与审批回执桥
    clock.now = time.time()
    bridge = TaskChatBridge(bus.orch, locale="en")
    card_task = _make_task(bus, "selftest-card-01", request={"prompt": "chat body canary"})
    bus.orch.transition(card_task["task_id"], "VALIDATING")
    bus.orch.transition(card_task["task_id"], "PENDING_APPROVAL")
    confirmation = bridge.confirmation_for(card_task["task_id"])
    card = confirmation["card"]
    t.check("卡片 id 带版本前缀", str(card["id"]).startswith("ppxtk1_"))
    t.eq("卡片 7 个字段", len(card["fields"]), 7)
    t.eq("卡片 2 个动作", len(card["actions"]), 2)
    t.check("批准按钮回执绑定 task_id",
            card["actions"][0]["payload"] == "ppxok_" + card_task["task_id"])
    t.check("卡片帧复用 ECO 线格式", "::POPOPX_ECO::" in confirmation["message"])
    t.check("卡片不含聊天正文", "chat body canary" not in confirmation["message"])

    ok = bridge.handle_approval_callback("::CB::ppxok_" + card_task["task_id"], approver_identity="owner@chat")
    t.check("卡片批准进入 APPROVED", ok["handled"] and ok["status"] == "APPROVED")
    again = bridge.handle_approval_callback("::CB::ppxok_" + card_task["task_id"], approver_identity="owner@chat")
    t.check("重复点击幂等", again["ok"] and again["duplicate"])
    wrong = bridge.handle_approval_callback("::CB::ppxok_" + card_task["task_id"], approver_identity="intruder@chat")
    t.check("错误 Chat 身份回执拒绝", not wrong["ok"] and wrong["error"] == "approval_owner_mismatch")

    decline_task = _make_task(bus, "selftest-card-02")
    bus.orch.transition(decline_task["task_id"], "VALIDATING")
    bus.orch.transition(decline_task["task_id"], "PENDING_APPROVAL")
    declined = bridge.handle_approval_callback("::CB::ppxno_" + decline_task["task_id"], approver_identity="owner@chat")
    t.check("卡片拒绝进入 REJECTED", declined["handled"] and declined["status"] == "REJECTED")
    other = bridge.handle_approval_callback("::CB::ppxok_other-ref", approver_identity="owner@chat")
    t.check("非任务回执交还上层", other == {"handled": False, "kind": "ppxok", "ref": "other-ref"})
    status = bridge.status_frame(card_task["task_id"])
    t.check("状态帧原位更新同一卡片", status["card_id"] == card["id"] and status["status"] == "APPROVED")
    t.check("状态帧不含正文", "chat body canary" not in status["message"])

    db.close()


GROUPS = {
    "task_lifecycle": group_task_lifecycle,
    "eco_adapters": group_eco_adapters,
}
