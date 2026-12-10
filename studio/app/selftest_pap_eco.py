"""``python3 -m app.selftest_pap_eco``：PAP v1 双通道的离线自检（分组键 ``pap_eco``）。

两条线协议都在这里钉住，且都不建 socket：

* **Service Suite hub**：复现规范 §4.1 的公开向量（canonical JSON、签名前缀、
  Ed25519 签名、公钥），再逐条打规范 §3–§9 的拒绝码；HTTP 面走注入的
  ``transport`` 替身，断言路径、``X-Admin-Token`` 与信封自证。
* **Mac Node worker**：载荷摘要与 ``field=value`` 签名体对齐 ``PAPProtocol.swift``
  的字节（空载荷摘要 ``1e4a3c56…7e64`` 是对 Swift 实现的实测值），12 键任务信封、
  闭集回调、±120 秒时间窗、``message_id`` 重放、正文零出现。
* **发现**：mDNS 报文用罐头字节测试，压缩指针/越界/成环分别报错；mac-node 当前
  版本不广播 Bonjour，所以真实发现保持 BLOCKED，``discover()`` 只给候选。
* **门面**：``EcoDispatcher`` 的 nonce 单次消费、pending/result 0600 落盘、审计只写
  字段名与 task_id；管理/机器路由的鉴权、限流与拒绝码。

在线互通（真实 hub、真实 Mac Node、真实 mDNS 广播）不在这里声称：全部是替身。
"""

from __future__ import annotations

import asyncio
import hashlib
import ipaddress
import json
import struct
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from . import mdns, pap_crypto, pap_node, pap_suite
from .eco_dispatcher import NODE_CALLBACK_PATH, EcoDispatcher, EcoError
from .selftest import Harness, SelfTest

NOW_MS = 1_800_000_000_000  # 2027-01-15T08:00:00Z
NOW_S = NOW_MS / 1000.0
SEED = pap_suite.TEST_VECTOR_SEED
PUB = pap_suite.TEST_VECTOR_PUBLIC_KEY
OTHER_SEED = pap_crypto.b64url_encode(bytes(range(32, 64)))
OTHER_PUB = pap_crypto.public_key_b64_from_seed(OTHER_SEED)

#: 空 payload 的摘要由 Mac Node 的 Swift 实现实测得到；任何编码漂移都会红。
NODE_EMPTY_DIGEST = "1e4a3c56f61ee21c734d7ad0e02e7915df8babf8e33d2ff642638dde6f7b7e64"
NODE_SAMPLE_DIGEST = "37e385ef42282aaf6da57a4d4df1a27ceacd2a01fa84414e9365f039b9b091af"
NODE_SAMPLE = {"prompt": "a/b\"c\nd\u2028\U0001F600", "text": "x", "model": "m/n", "media_base64": "QUJD"}


def _code(
    t: SelfTest,
    label: str,
    want: str,
    fn: Callable[..., Any],
    *args: Any,
    **kwargs: Any,
) -> bool:
    try:
        result = fn(*args, **kwargs)
    except (pap_suite.PapSuiteError, pap_node.PapNodeError, EcoError) as exc:
        return t.check(label, exc.code == want, f"got={exc.code!r} want={want!r}")
    except Exception as exc:  # noqa: BLE001 - 错误类型也是被测对象
        return t.check(label, False, f"意外异常 {type(exc).__name__}: {exc}")
    return t.check(label, False, f"期望 {want!r}，实际未抛错（返回 {result!r}）")


class _Transport:
    """记录每一次 HTTP 调用并回放预置响应；完全不建 socket。"""

    def __init__(self, *responses: Tuple[int, Any]) -> None:
        self.responses = list(responses)
        self.calls: List[Dict[str, Any]] = []

    async def __call__(
        self,
        method: str,
        url: str,
        headers: Dict[str, str],
        body: Optional[bytes],
        timeout: float,
    ) -> Tuple[int, bytes]:
        self.calls.append({"method": method, "url": url, "headers": dict(headers), "body": body})
        if not self.responses:
            return 200, b'{"ok":true}'
        status, payload = self.responses.pop(0)
        if isinstance(payload, (bytes, bytearray)):
            return status, bytes(payload)
        return status, json.dumps(payload).encode("utf-8")


def _suite(transport: _Transport, *, trusted: Optional[Dict[str, str]] = None) -> pap_suite.PapSuiteClient:
    client = pap_suite.PapSuiteClient(
        base_url="https://pap.example.invalid",
        admin_token="suite-token",
        agent_id="bot-studio",
        seed_b64url=SEED,
        callback_base_url="http://127.0.0.1:8090",
        trusted_sources=trusted or {},
        transport=transport,
    )
    client._clock_ms = lambda: NOW_MS
    return client


def _inbound(
    *,
    seed: str = SEED,
    source: str = "service-suite",
    payload: Optional[Dict[str, Any]] = None,
    now: int = NOW_MS,
    nonce: str = "vector_nonce_00000001",
    ttl: int = 60_000,
) -> Dict[str, Any]:
    return pap_suite.build_envelope(
        source_product=source,
        target_capability=pap_suite.INBOUND_CAPABILITY,
        payload=payload if payload is not None else {},
        seed_b64url=seed,
        task_id="pap-inbound-0001",
        ttl_ms=ttl,
        now_ms_value=now,
        nonce=nonce,
    )


def _node_callback(**overrides: Any) -> Dict[str, Any]:
    issued = pap_node.iso_timestamp(NOW_S)
    envelope: Dict[str, Any] = {
        "pap_version": pap_node.NODE_PAP_VERSION,
        "message_id": "pap-msg-cb-0001",
        "task_id": "pap-task-node-01",
        "capability": "llm.inference",
        "status": "succeeded",
        "sender_node": "node-a",
        "sender_key": PUB,
        "result": {
            "output_sha256": "b" * 64,
            "output_bytes": 3,
            "output_characters": 3,
            "fields": {"model": "popopx-small", "input_characters": 3},
        },
        "error_code": None,
        "issued_at": issued,
        "metrics": {
            "received_at": issued,
            "started_at": issued,
            "finished_at": issued,
            "queue_ms": 0,
            "execution_ms": 5,
            "total_ms": 5,
        },
    }
    envelope.update(overrides)
    envelope["signature"] = pap_crypto.sign_message(
        SEED, pap_node.callback_signing_body(envelope).encode("utf-8")
    )
    return envelope


# --------------------------------------------------------------------- hub
def _hub_vector(t: SelfTest) -> None:
    fields = dict(pap_suite.TEST_VECTOR_FIELDS)
    preimage = pap_suite.signing_preimage(fields)
    t.eq("规范向量签名前缀", preimage[: len(b"popopx.pap.v1\n")], b"popopx.pap.v1\n")
    t.eq(
        "规范向量 preimage SHA-256",
        hashlib.sha256(preimage).hexdigest(),
        pap_suite.TEST_VECTOR_PREIMAGE_SHA256,
    )
    t.eq(
        "种子导出的公钥等于规范公钥",
        pap_crypto.public_key_b64_from_seed(SEED),
        pap_suite.TEST_VECTOR_PUBLIC_KEY,
    )
    signed = pap_suite.sign_envelope(fields, SEED)
    t.eq("Ed25519 签名逐字节等于规范", signed["signature"], pap_suite.TEST_VECTOR_SIGNATURE)
    t.eq("规范签名验签通过", pap_suite.verify_signature(signed, PUB), True)
    t.eq("换公钥验签失败", pap_suite.verify_signature(signed, OTHER_PUB), False)

    tampered = dict(signed)
    tampered["payload"] = {"max_tokens": 64, "model": "popopx-small", "prompt": "hello!"}
    t.eq("载荷改动后验签失败", pap_suite.verify_signature(tampered, PUB), False)
    short_sig = dict(signed)
    short_sig["signature"] = signed["signature"][:-4]
    t.eq("截断签名验签失败", pap_suite.verify_signature(short_sig, PUB), False)
    bad_chars = dict(signed)
    bad_chars["signature"] = "!" * 86
    t.eq("非法字符签名验签失败", pap_suite.verify_signature(bad_chars, PUB), False)

    t.eq(
        "envelope_sha256 覆盖 signature 槽",
        pap_suite.envelope_sha256(signed) != pap_suite.envelope_sha256(fields),
        True,
    )
    t.eq(
        "request_sha256 只覆盖来源/能力/载荷",
        pap_suite.request_sha256({**signed, "issued_at": 1}) == pap_suite.request_sha256(signed),
        True,
    )

    now_ok = int(fields["issued_at"]) + 1000
    t.eq("规范向量通过完整校验", pap_suite.validate_envelope(signed, now_ms_value=now_ok)["task_id"], "pap_vector_0001")

    variants = {
        "缺少字段": ({k: v for k, v in signed.items() if k != "nonce"}, "envelope_field_missing"),
        "多出字段": ({**signed, "extra": 1}, "envelope_field_unknown"),
        "版本不支持": ({**signed, "pap_version": "2.0"}, "pap_version_unsupported"),
        "task_id 非法": ({**signed, "task_id": "short"}, "task_id_invalid"),
        "来源不在闭集": ({**signed, "source_product": "unknown"}, "source_product_unknown"),
        "能力形状非法": ({**signed, "target_capability": "MacNode"}, "target_capability_invalid"),
        "payload 不是对象": ({**signed, "payload": []}, "payload_not_object"),
        "payload 含浮点": ({**signed, "payload": {"x": 1.5}}, "payload_float_refused"),
    }
    for label, (raw, code) in variants.items():
        _code(t, f"信封拒绝：{label}", code, pap_suite.validate_envelope, raw, now_ms_value=now_ok)

    deep: Dict[str, Any] = {"leaf": 1}
    for _ in range(14):
        deep = {"nest": deep}
    _code(t, "信封拒绝：payload 嵌套过深", "payload_too_deep",
          pap_suite.validate_envelope, {**signed, "payload": deep}, now_ms_value=now_ok)
    _code(t, "信封拒绝：payload 超 64 KiB", "payload_too_large",
          pap_suite.validate_envelope, {**signed, "payload": {"blob": "x" * 70_000}}, now_ms_value=now_ok)
    _code(t, "信封拒绝：有效期为 0", "envelope_lifetime_invalid",
          pap_suite.validate_envelope, {**signed, "expires_at": signed["issued_at"]}, now_ms_value=now_ok)
    _code(t, "信封拒绝：有效期超 15 分钟", "envelope_lifetime_invalid",
          pap_suite.validate_envelope,
          {**signed, "expires_at": signed["issued_at"] + pap_suite.MAX_ENVELOPE_LIFETIME_MS + 1},
          now_ms_value=now_ok)
    _code(t, "信封拒绝：签发时间超前超过 5 分钟", "envelope_issued_in_future",
          pap_suite.validate_envelope, signed, now_ms_value=signed["issued_at"] - 6 * 60 * 1000)
    _code(t, "信封拒绝：已过期", "envelope_expired",
          pap_suite.validate_envelope, signed, now_ms_value=signed["expires_at"])
    _code(t, "信封拒绝：nonce 过短", "nonce_invalid",
          pap_suite.validate_envelope, {**signed, "nonce": "short"}, now_ms_value=now_ok)
    _code(t, "信封拒绝：签名长度不对", "signature_invalid",
          pap_suite.validate_envelope, {**signed, "signature": "A" * 16}, now_ms_value=now_ok)

    built = pap_suite.build_envelope(
        source_product="bot-studio",
        target_capability="mac-node.llm.inference",
        payload={"prompt": "hi"},
        seed_b64url=SEED,
        now_ms_value=NOW_MS,
        ttl_ms=10**9,
        nonce="built_nonce_0000001",
    )
    t.eq("构造信封的 TTL 被夹到 15 分钟", built["expires_at"] - built["issued_at"], 15 * 60 * 1000)
    t.eq("构造信封自带有效签名", pap_suite.verify_signature(built, PUB), True)
    _code(t, "构造信封拒绝劣形能力", "target_capability_invalid", pap_suite.build_envelope,
          source_product="bot-studio", target_capability="mac-node", payload={},
          seed_b64url=SEED, now_ms_value=NOW_MS)


def _hub_callback_payload(t: SelfTest) -> None:
    good = pap_suite.normalize_callback_payload({"status": "succeeded", "result": {"agent_id": "bot-studio"}})
    t.eq("成功回调规范化", good, {"status": "succeeded", "result": {"agent_id": "bot-studio"}})
    failed = pap_suite.normalize_callback_payload(
        {"status": "failed", "error": {"code": "boom", "detail": "d"}}
    )
    t.eq("失败回调保留 error", failed, {"status": "failed", "error": {"code": "boom", "detail": "d"}})
    for label, payload, code in (
        ("未知字段", {"status": "succeeded", "extra": 1}, "callback_payload_invalid"),
        ("状态非法", {"status": "queued"}, "callback_status_invalid"),
        ("失败缺 error", {"status": "failed"}, "callback_payload_invalid"),
        ("result 不是对象", {"status": "succeeded", "result": []}, "callback_payload_invalid"),
        ("error 含多余键", {"status": "failed", "error": {"code": "x", "extra": 1}}, "callback_payload_invalid"),
        ("error.code 为空", {"status": "failed", "error": {"code": ""}}, "callback_payload_invalid"),
        ("error.detail 非字符串", {"status": "failed", "error": {"code": "x", "detail": 1}}, "callback_payload_invalid"),
        ("回调含浮点", {"status": "succeeded", "result": {"x": 1.5}}, "payload_float_refused"),
    ):
        _code(t, f"回调拒绝：{label}", code, pap_suite.normalize_callback_payload, payload)


def _hub_url_policy(t: SelfTest) -> None:
    t.eq("远端 https 接受", pap_suite.validate_suite_url("https://pap.example.invalid/"),
         "https://pap.example.invalid")
    t.eq("回环 http 接受", pap_suite.validate_suite_url("http://127.0.0.1:8080"), "http://127.0.0.1:8080")
    for label, url, code in (
        ("远端 http 拒绝", "http://pap.example.invalid", "bad_scheme"),
        ("远端非 443 拒绝", "https://pap.example.invalid:8443", "bad_port"),
        ("userinfo 拒绝", "https://user:pass@pap.example.invalid", "bad_url"),
        ("fragment 拒绝", "https://pap.example.invalid/#x", "bad_url"),
        ("控制字符拒绝", "https://pap.example.invalid/\nx", "bad_url"),
        ("空地址拒绝", "", "bad_url"),
        ("非 http 协议拒绝", "ftp://pap.example.invalid", "bad_scheme"),
    ):
        _code(t, f"hub 地址拒绝：{label}", code, pap_suite.validate_suite_url, url)

    t.eq("回环回调基址接受", pap_suite.validate_callback_base("http://127.0.0.1:8090"),
         "http://127.0.0.1:8090")
    t.eq("私网回调基址接受", pap_suite.validate_callback_base("http://10.0.0.5:8090"),
         "http://10.0.0.5:8090")
    t.eq("https 回调基址接受", pap_suite.validate_callback_base("https://studio.example.invalid"),
         "https://studio.example.invalid")
    _code(t, "hub 基址仍拒绝私网明文", "bad_scheme", pap_suite.validate_suite_url,
          "http://10.0.0.5:8090")
    _code(t, "公网明文回调拒绝", "bad_url", pap_suite.validate_callback_base, "http://8.8.8.8:8090")
    _code(t, "link-local 明文回调拒绝", "bad_url", pap_suite.validate_callback_base,
          "http://169.254.169.254:8090")


def _hub_transport(t: SelfTest) -> None:
    transport = _Transport(
        (200, {"ok": True, "agent": {"agent_id": "bot-studio"}, "heartbeat_at_ms": NOW_MS}),
        (200, {"ok": True, "idempotent": False, "task": {"task_id": "pap-out-0001"}}),
        (200, {"ok": True, "task": {"task_id": "pap-out-0001", "status": "succeeded"}}),
        (200, {"ok": True, "idempotent": False, "duplicate": False}),
    )
    client = _suite(transport)

    registered = asyncio.run(client.register())
    t.eq("注册返回 agent", registered["agent"]["agent_id"], "bot-studio")
    call = transport.calls[0]
    t.eq("注册方法", call["method"], "POST")
    t.eq("注册路径", call["url"], "https://pap.example.invalid/api/v1/pap/register")
    t.eq("注册带管理令牌", call["headers"].get("X-Admin-Token"), "suite-token")
    body = json.loads(call["body"])
    t.eq("注册能力", body["capabilities"], [pap_suite.INBOUND_CAPABILITY])
    t.eq("注册回调端点", body["endpoint"], "http://127.0.0.1:8090" + pap_suite.INBOUND_PATH)
    t.eq("注册上报公钥", body["public_key"], PUB)

    dispatched = asyncio.run(client.dispatch("mac-node.llm.inference", {"prompt": "hi"}))
    t.eq("派发返回 task_id", dispatched["task"]["task_id"], "pap-out-0001")
    call = transport.calls[1]
    t.eq("派发路径", call["url"], "https://pap.example.invalid/api/v1/pap/dispatch")
    envelope = json.loads(call["body"])
    t.eq("派发信封字段集", sorted(envelope), sorted(pap_suite.ENVELOPE_FIELDS))
    t.eq("派发信封自证签名", pap_suite.verify_signature(envelope, PUB), True)
    t.eq("派发来源", envelope["source_product"], "bot-studio")
    t.eq("派发能力", envelope["target_capability"], "mac-node.llm.inference")
    t.eq("派发载荷", envelope["payload"], {"prompt": "hi"})

    asyncio.run(client.task("pap-out-0001"))
    t.eq("轮询方法", transport.calls[2]["method"], "GET")
    t.eq("轮询路径", transport.calls[2]["url"], "https://pap.example.invalid/api/v1/pap/tasks/pap-out-0001")

    asyncio.run(client.send_callback(
        "pap-inbound-0001",
        {"status": "succeeded", "result": {"agent_id": "bot-studio", "status": "ok", "pap_version": "1.0"}},
    ))
    call = transport.calls[3]
    t.eq("回执路径", call["url"], "https://pap.example.invalid/api/v1/pap/callback")
    envelope = json.loads(call["body"])
    t.eq("回执 task_id 沿用入站任务", envelope["task_id"], "pap-inbound-0001")
    t.eq("回执能力固定 pap.callback", envelope["target_capability"], pap_suite.CALLBACK_CAPABILITY)
    t.eq("回执 payload 已规范化", envelope["payload"]["status"], "succeeded")
    t.eq("回执自证签名", pap_suite.verify_signature(envelope, PUB), True)

    errors = _Transport(
        (400, {"ok": False, "error": "task_id_invalid", "detail": "bad"}),
        (200, b"not-json"),
        (302, {"ok": True}),
        (200, {"ok": False, "error": "duplicate", "detail": "seen"}),
    )
    client = _suite(errors)
    _code(t, "HTTP 错误码沿用 hub 的 error", "task_id_invalid",
          lambda: asyncio.run(client.task("pap-out-0001")))
    _code(t, "非 JSON 响应被拒", "bad_response",
          lambda: asyncio.run(client.task("pap-out-0001")))
    _code(t, "3xx 响应不当作成功", "http_302",
          lambda: asyncio.run(client.task("pap-out-0001")))
    _code(t, "200+ok=false 视为失败", "duplicate",
          lambda: asyncio.run(client.task("pap-out-0001")))
    _code(t, "未配置地址拒绝", "not_configured",
          lambda: asyncio.run(pap_suite.PapSuiteClient(
              base_url="http://127.0.0.1:1", admin_token="", agent_id="bot-studio",
              seed_b64url=SEED, callback_base_url="", transport=_Transport()).register()))


def _hub_inbound(t: SelfTest) -> None:
    client = _suite(_Transport(), trusted={"service-suite": PUB})
    envelope = _inbound()
    t.eq("可信来源入站通过", client.validate_inbound(envelope)["task_id"], "pap-inbound-0001")
    _code(t, "来源未钉扎拒绝", "source_not_trusted", client.validate_inbound,
          _inbound(source="client"))
    _code(t, "签名与钉扎钥不符拒绝", "signature_invalid", client.validate_inbound,
          _inbound(seed=OTHER_SEED))
    _code(t, "目标能力不符拒绝", "target_capability_invalid", client.validate_inbound,
          pap_suite.build_envelope(
              source_product="service-suite", target_capability="mac-node.llm.inference",
              payload={}, seed_b64url=SEED, now_ms_value=NOW_MS, nonce="vector_nonce_00000002"))
    _code(t, "非空 payload 拒绝", "payload_not_empty", client.validate_inbound,
          _inbound(payload={"prompt": "x"}))
    tampered = dict(envelope)
    tampered["payload"] = {}
    tampered["nonce"] = "vector_nonce_00000003"
    _code(t, "改 nonce 后签名失效", "signature_invalid", client.validate_inbound, tampered)


# -------------------------------------------------------------------- node
def _node_vectors(t: SelfTest) -> None:
    empty = {"prompt": "", "text": "", "model": "", "media_base64": ""}
    t.eq("空载荷摘要对齐 Swift 实测", pap_node.payload_digest(empty), NODE_EMPTY_DIGEST)
    t.eq("混合转义载荷摘要", pap_node.payload_digest(NODE_SAMPLE), NODE_SAMPLE_DIGEST)
    rendered = pap_node.canonical_payload(NODE_SAMPLE)
    t.eq("canonical 键排序", rendered.startswith(b'{"media_base64":'), True)
    t.eq("斜杠转义为 \\/", b"m\\/n" in rendered, True)
    t.eq("U+2028 原样输出（不被 \\u 转义）", b"\xe2\x80\xa8" in rendered, True)
    t.eq("紧凑分隔符无空格", b'", "' in rendered, False)
    t.eq("重新排序输入不改变摘要",
         pap_node.payload_digest({k: NODE_SAMPLE[k] for k in ("text", "model", "prompt", "media_base64")}),
         NODE_SAMPLE_DIGEST)

    escaping = pap_node.signing_body([("key", "a\\b\nc\rd")])
    t.eq("签名体转义反斜杠/换行/回车", escaping, "key=a\\\\b\\nc\\rd")
    task_body = pap_node.task_signing_body({
        "message_id": "m", "pap_version": "1.0", "task_id": "t", "sender": "s",
        "sender_key": "k", "target_node": "", "capability": "llm.inference",
        "issued_at": "2027-01-15T08:00:00Z", "callback_url": None, "payload_sha256": "h",
    })
    lines = task_body.split("\n")
    t.eq("任务签名体行数", len(lines), 10)
    t.eq("任务签名体首行", lines[0], "pap-task.v1=m")
    t.eq("任务签名体末行", lines[-1], "payloadSHA256=h")
    t.eq("缺省 target 渲染为空值", "target=\n" in task_body, True)
    t.eq("callback None 渲染为空值", "callback=\n" in task_body, True)

    callback_body = pap_node.callback_signing_body(_node_callback())
    t.eq("回调签名体行数", len(callback_body.split("\n")), 13)
    t.eq("回调签名体含 queueMs", "queueMs=0" in callback_body, True)
    t.eq("回调签名体含 resultSHA256", ("resultSHA256=" + "b" * 64) in callback_body, True)

    stamp = pap_node.iso_timestamp(NOW_S)
    t.eq("ISO 时间戳整秒 UTC", stamp, "2027-01-15T08:00:00Z")
    t.eq("时间戳往返", pap_node.parse_timestamp(stamp), NOW_S)
    for bad in ("2027-01-15T08:00:00+00:00", "2027-01-15T08:00:00.500Z", "2027-01-15 08:00:00Z", ""):
        t.eq(f"非法时间戳 {bad!r} 返回 None", pap_node.parse_timestamp(bad), None)


def _node_task(t: SelfTest) -> None:
    payload = {"prompt": "say hi", "text": "", "model": "popopx-small", "media_base64": ""}
    envelope = pap_node.build_task_envelope(
        sender="bot-studio", seed_b64url=SEED, capability="llm.inference", payload=payload,
        target_node="node-a", callback_url="http://127.0.0.1:8090/api/pap/v1/node/callback",
        task_id="pap-task-node-01", message_id="pap-msg-node-01", now=NOW_S,
    )
    t.eq("任务信封字段集", sorted(envelope), sorted(pap_node.TASK_FIELDS))
    t.eq("任务信封发送者公钥", envelope["sender_key"], PUB)
    t.eq("任务信封载荷摘要", envelope["payload_sha256"], pap_node.payload_digest(payload))
    t.eq("任务信封签名自证", pap_node.verify_task_signature(envelope), True)
    t.eq("任务回环回调被接受", envelope["callback_url"], "http://127.0.0.1:8090/api/pap/v1/node/callback")

    tampered = {**envelope, "capability": "media.process"}
    t.eq("改能力后任务签名失效", pap_node.verify_task_signature(tampered), False)
    tampered = {**envelope, "payload": {**payload, "prompt": "other"}}
    t.eq("只改载荷时签名仍覆盖原摘要", pap_node.verify_task_signature(tampered), True)
    tampered["payload_sha256"] = pap_node.payload_digest(tampered["payload"])
    t.eq("同时改写载荷摘要后签名失效", pap_node.verify_task_signature(tampered), False)

    for label, overrides, code in (
        ("未知能力", {"capability": "llm.chat"}, "unknown_capability"),
        ("payload 缺键", {"payload": {"prompt": "x"}}, "invalid_payload"),
        ("payload 多键", {"payload": {**payload, "extra": ""}}, "invalid_payload"),
        ("payload 值非字符串", {"payload": {**payload, "prompt": 1}}, "invalid_payload"),
        ("prompt 超 65536 字符", {"payload": {**payload, "prompt": "x" * (pap_node.MAX_TEXT_CHARACTERS + 1)}},
         "payload_too_large"),
        ("sender 为空", {"sender": " "}, "malformed_field"),
        ("sender 超 80 字符", {"sender": "s" * 81}, "malformed_field"),
        ("公网明文回调", {"callback_url": "http://node.example.invalid/cb"}, "callback_refused"),
    ):
        kwargs = {
            "sender": "bot-studio", "seed_b64url": SEED, "capability": "llm.inference",
            "payload": payload, **overrides,
        }
        _code(t, f"任务构造拒绝：{label}", code, pap_node.build_task_envelope, **kwargs)

    t.eq("https 回调被接受", pap_node.validate_callback_url("https://studio.example.invalid/cb"),
         "https://studio.example.invalid/cb")
    _code(t, "空回调拒绝", "callback_refused", pap_node.validate_callback_url, "")

    for label, url, kwargs, code in (
        ("回环接受", "http://127.0.0.1:18920", {}, None),
        ("缺 allow_private 拒绝", "http://192.168.1.5:18920", {}, "bad_url"),
        ("有开关但未钉扎拒绝", "http://192.168.1.5:18920", {"allow_private": True}, "bad_url"),
        ("开关+钉扎接受", "http://192.168.1.5:18920",
         {"allow_private": True, "pinned_key": PUB}, None),
        ("公网 IP 拒绝", "http://8.8.8.8:18920",
         {"allow_private": True, "pinned_key": PUB}, "bad_url"),
        ("link-local 拒绝", "http://169.254.169.254:18920",
         {"allow_private": True, "pinned_key": PUB}, "bad_url"),
        ("multicast 拒绝", "http://224.0.0.1:18920",
         {"allow_private": True, "pinned_key": PUB}, "bad_url"),
        ("unspecified 拒绝", "http://0.0.0.0:18920",
         {"allow_private": True, "pinned_key": PUB}, "bad_url"),
        ("非 IP 主机名拒绝", "http://nodea.local:18920", {}, "bad_url"),
        ("query 拒绝", "http://127.0.0.1:18920/?x=1", {}, "bad_url"),
    ):
        if code is None:
            t.eq(f"节点地址：{label}", pap_node.validate_node_url(url, **kwargs).startswith("http://"), True)
        else:
            _code(t, f"节点地址拒绝：{label}", code, pap_node.validate_node_url, url, **kwargs)


def _node_callback_checks(t: SelfTest) -> None:
    raw = _node_callback()
    checked = pap_node.validate_callback(
        raw, expected_task_id="pap-task-node-01", expected_capability="llm.inference",
        pinned_key=PUB, now=NOW_S,
    )
    t.eq("合法回调通过", checked["status"], "succeeded")
    t.eq("回调 result 原样保留", checked["result"]["fields"]["input_characters"], 3)

    failed = _node_callback(
        message_id="pap-msg-cb-0002", status="failed", error_code="unavailable", result=None,
    )
    t.eq("失败回调通过", pap_node.validate_callback(
        failed, expected_task_id="pap-task-node-01", expected_capability="llm.inference",
        pinned_key=PUB, now=NOW_S)["error_code"], "unavailable")

    seen: Set[str] = {"pap-msg-cb-0001"}
    cases = [
        ("message_id 重放", raw, {"seen_message_ids": seen}, "callback_replayed"),
        ("钉扎键不符", {**raw, "sender_key": OTHER_PUB}, {}, "callback_key_mismatch"),
        ("超出时间窗", raw, {"now": NOW_S + pap_node.REPLAY_WINDOW_SECONDS + 1}, "callback_outside_window"),
        ("任务不匹配", raw, {"expected_task_id": "pap-task-other"}, "callback_task_mismatch"),
        ("能力不匹配", raw, {"expected_capability": "media.process"}, "callback_capability_mismatch"),
        ("顶层多字段", {**raw, "extra": 1}, {}, "callback_field_unknown"),
        ("缺字段", {k: v for k, v in raw.items() if k != "metrics"}, {}, "callback_field_missing"),
        ("非法时间戳", {**raw, "issued_at": "2027-01-15T08:00:00.5Z"}, {}, "callback_field_invalid"),
        ("成功却带 error_code", {**raw, "error_code": "boom"}, {}, "callback_field_invalid"),
    ]
    for label, envelope, overrides, code in cases:
        kwargs = {
            "expected_task_id": "pap-task-node-01", "expected_capability": "llm.inference",
            "pinned_key": PUB, "now": NOW_S, **overrides,
        }
        _code(t, f"回调拒绝：{label}", code, pap_node.validate_callback, envelope, **kwargs)

    result_variants = [
        ("result 缺键", {"output_sha256": "b" * 64, "output_bytes": 1, "output_characters": 1},
         "callback_field_invalid"),
        ("output_sha256 非十六进制", {"output_sha256": "z" * 64, "output_bytes": 1,
                                  "output_characters": 1, "fields": {}}, "callback_field_invalid"),
        ("output_bytes 为负", {"output_sha256": "b" * 64, "output_bytes": -1,
                            "output_characters": 1, "fields": {}}, "callback_field_invalid"),
        ("fields 非对象", {"output_sha256": "b" * 64, "output_bytes": 1,
                        "output_characters": 1, "fields": []}, "callback_field_invalid"),
        ("fields 未知键（正文外泄）", {"output_sha256": "b" * 64, "output_bytes": 1,
                                   "output_characters": 1, "fields": {"prompt": "secret"}},
         "callback_field_unknown"),
    ]
    for label, result, code in result_variants:
        _code(t, f"回调 result 拒绝：{label}", code, pap_node.validate_callback, _node_callback(result=result),
              expected_task_id="pap-task-node-01", expected_capability="llm.inference",
              pinned_key=PUB, now=NOW_S)

    for label, metrics in (
        ("metrics 缺键", {"received_at": pap_node.iso_timestamp(NOW_S)}),
        ("metrics 时间非 ISO", {"received_at": "yesterday", "started_at": pap_node.iso_timestamp(NOW_S),
                            "finished_at": pap_node.iso_timestamp(NOW_S),
                            "queue_ms": 0, "execution_ms": 1, "total_ms": 1}),
        ("metrics 毫秒为布尔", {"received_at": pap_node.iso_timestamp(NOW_S),
                            "started_at": pap_node.iso_timestamp(NOW_S),
                            "finished_at": pap_node.iso_timestamp(NOW_S),
                            "queue_ms": True, "execution_ms": 1, "total_ms": 1}),
    ):
        _code(t, f"回调拒绝：{label}", "callback_field_invalid", pap_node.validate_callback,
              _node_callback(metrics=metrics), expected_task_id="pap-task-node-01",
              expected_capability="llm.inference", pinned_key=PUB, now=NOW_S)

    zero_sig = {**raw, "signature": pap_crypto.b64url_encode(bytes(64))}
    _code(t, "回调签名无效拒绝", "callback_signature_invalid", pap_node.validate_callback, zero_sig,
          expected_task_id="pap-task-node-01", expected_capability="llm.inference",
          pinned_key=PUB, now=NOW_S)


# -------------------------------------------------------------------- mdns
def _rr(name: str, rtype: int, rdata: bytes, ttl: int = 120) -> bytes:
    return mdns.encode_name(name) + struct.pack(">HHIH", rtype, 1, ttl, len(rdata)) + rdata


def _srv(port: int, target: str) -> bytes:
    return struct.pack(">HHH", 0, 0, port) + mdns.encode_name(target)


def _txt(entries: Dict[str, str]) -> bytes:
    out = bytearray()
    for key, value in entries.items():
        chunk = f"{key}={value}".encode("utf-8")
        out.append(len(chunk))
        out += chunk
    return bytes(out)


def _mdns(t: SelfTest) -> None:
    instance = "NodeA._popopx._tcp.local"
    message = struct.pack(">HHHHHH", 0, 0x8400, 0, 6, 0, 0)
    message += _rr(mdns.PAP_SERVICE, 12, mdns.encode_name(instance))
    message += _rr(instance, 33, _srv(18920, "nodea.local"))
    message += _rr(instance, 16, _txt({"node_id": "node-a", "pubkey": PUB}))
    message += _rr("nodea.local", 1, bytes([192, 168, 1, 20]))
    message += _rr("nodea.local", 28, ipaddress.IPv6Address("fe80::1").packed)
    message += _rr(mdns.PAP_SERVICE, 12, mdns.encode_name("Orphan._popopx._tcp.local"))

    records = mdns.parse_message(message)
    t.eq("解析出六条记录", len(records), 6)
    candidates = mdns.aggregate(records)
    t.eq("无 SRV 的孤儿实例被过滤", len(candidates), 1)
    candidate = candidates[0]
    t.eq("候选实例名", candidate.instance, instance)
    t.eq("TXT 提供 node_id", candidate.node_id, "node-a")
    t.eq("TXT 提供钉扎公钥", candidate.public_key, PUB)
    t.eq("SRV 提供端口", candidate.port, 18920)
    t.eq("link-local IPv6 被丢弃", candidate.addresses, ["192.168.1.20"])
    t.eq("base_url 用私网字面量而不是 .local", candidate.base_url(), "http://192.168.1.20:18920")

    query = mdns.build_query()
    t.eq("查询报文 qdcount=1", struct.unpack(">H", query[4:6])[0], 1)
    t.eq("查询报文尾部是 PTR/IN", query[-4:], struct.pack(">HH", 12, 1))
    names = b""
    for label in mdns.PAP_SERVICE.split("."):
        names += bytes([len(label)]) + label.encode()
    t.eq("问题段编码与 encode_name 一致", query[12:], mdns.encode_name(mdns.PAP_SERVICE) + struct.pack(">HH", 12, 1))

    compressed = struct.pack(">HHHHHH", 0, 0x8400, 1, 1, 0, 0)
    compressed += mdns.encode_name(mdns.PAP_SERVICE) + struct.pack(">HH", 12, 1)
    compressed += b"\xc0\x0c" + struct.pack(">HHIH", 12, 1, 120, len(mdns.encode_name(instance)))
    compressed += mdns.encode_name(instance)
    parsed = mdns.parse_message(compressed)
    t.eq("压缩指针解析", parsed[0].value, instance)

    for label, data, needle in (
        ("压缩指针成环", struct.pack(">HHHHHH", 0, 0x8400, 0, 1, 0, 0) + b"\xc0\x0c", "压缩指针成环"),
        ("报文短于 DNS 头", b"\x00" * 5, "报文短于 DNS 头"),
        ("标签越界", struct.pack(">HHHHHH", 0, 0x8400, 0, 1, 0, 0) + b"\x05ab", "标签越界"),
    ):
        try:
            mdns.parse_message(data)
        except mdns.DnsError as exc:
            t.check(f"报文拒绝：{label}", needle in str(exc), f"got={exc}")
        else:
            t.check(f"报文拒绝：{label}", False, "未抛 DnsError")
    for label, bad_name in (("空标签", "a..b"), ("标签超 63 字节", "x" * 64 + ".local")):
        try:
            mdns.encode_name(bad_name)
        except mdns.DnsError:
            t.check(f"名称编码拒绝：{label}", True)
        else:
            t.check(f"名称编码拒绝：{label}", False, "未抛 DnsError")

    manual = mdns.PapNodeCandidate(instance="X._popopx._tcp.local", host="nodex.local")
    manual.port = 19000
    manual.addresses = ["169.254.1.2"]
    t.eq("候选无可用字面量时不给 URL", manual.base_url(), "")
    manual.addresses = ["10.1.2.3"]
    t.eq("候选回退到私网地址", manual.base_url(), "http://10.1.2.3:19000")


async def _acode(
    t: SelfTest,
    label: str,
    want: str,
    fn: Callable[..., Any],
    *args: Any,
    **kwargs: Any,
) -> bool:
    try:
        result = await fn(*args, **kwargs)
    except (pap_suite.PapSuiteError, pap_node.PapNodeError, EcoError) as exc:
        return t.check(label, exc.code == want, f"got={exc.code!r} want={want!r}")
    except Exception as exc:  # noqa: BLE001 - 错误类型也是被测对象
        return t.check(label, False, f"意外异常 {type(exc).__name__}: {exc}")
    return t.check(label, False, f"期望 {want!r}，实际未抛错（返回 {result!r}）")


def _dispatcher_settings(h: Harness) -> Any:
    return h.settings(
        ECO_ENABLED="1",
        ECO_AGENT_ID="bot-studio",
        ECO_SUITE_URL="https://pap.example.invalid",
        ECO_SUITE_TOKEN="suite-token",
        ECO_CALLBACK_BASE_URL="http://127.0.0.1:8090",
        ECO_TRUSTED_SOURCES=json.dumps({"service-suite": PUB}),
        ECO_NODE_URL="http://127.0.0.1:18920",
        ECO_NODE_TOKEN="node-token",
        ECO_NODE_PUBKEY=PUB,
        ECO_NODE_MDNS="1",
    )


def _node_receipt(task_id: str = "pap-task-node-01") -> Dict[str, Any]:
    issued = pap_node.iso_timestamp(NOW_S)
    return {
        "ok": True,
        "pap_version": "1.0",
        "message_id": "pap-msg-node-01",
        "task_id": task_id,
        "capability": "llm.inference",
        "status": "succeeded",
        "result": {
            "output_sha256": "b" * 64,
            "output_bytes": 3,
            "output_characters": 3,
            "fields": {"model": "popopx-small"},
        },
        "error_code": None,
        "detail": "",
        "metrics": {
            "received_at": issued,
            "started_at": issued,
            "finished_at": issued,
            "queue_ms": 0,
            "execution_ms": 5,
            "total_ms": 5,
        },
        "callback": {"attempted": True, "delivered": True, "status_code": 200, "detail": ""},
    }


def _dispatcher(t: SelfTest, h: Harness) -> None:
    settings = _dispatcher_settings(h)
    db = h.database("pap")
    suite_transport = _Transport(
        (200, {"ok": True, "agent": {"agent_id": "bot-studio"}, "heartbeat_at_ms": NOW_MS}),
        (200, {"ok": True, "idempotent": False, "task": {"task_id": "pap-out-0001"}}),
        (200, {"ok": True, "task": {"task_id": "pap-out-0001", "status": "succeeded"}}),
        (200, {"ok": True, "idempotent": False, "duplicate": False}),
    )
    suite = _suite(suite_transport, trusted={"service-suite": PUB})
    node_transport = _Transport((200, _node_receipt()))
    node = pap_node.PapNodeClient(
        base_url="http://127.0.0.1:18920",
        token="node-token",
        sender="bot-studio",
        seed_b64url=SEED,
        pinned_key=PUB,
        transport=node_transport,
    )
    dispatcher = EcoDispatcher(settings, db, suite=suite, node=node, clock=lambda: NOW_MS)

    status = dispatcher.status()
    rendered = json.dumps(status)
    t.eq("状态显示 suite 已配置", status["suite"]["configured"], True)
    t.eq("状态显示节点已钉扎", status["node"]["pinned_key"], True)
    t.eq("状态列出可信来源", status["suite"]["trusted_sources"], ["service-suite"])
    t.eq("状态不含管理令牌", "suite-token" in rendered, False)
    t.eq("状态不含节点令牌", "node-token" in rendered, False)
    t.eq("状态不含公钥原文", PUB in rendered, False)

    async def scenario() -> None:
        registered = await dispatcher.register_suite()
        t.eq("门面注册返回 agent", registered["agent"]["agent_id"], "bot-studio")
        dispatched = await dispatcher.dispatch_suite("mac-node.llm.inference", {"prompt": "hi"})
        t.eq("门面派发返回 task", dispatched["task"]["task_id"], "pap-out-0001")
        polled = await dispatcher.suite_task("pap-out-0001")
        t.eq("门面轮询返回 status", polled["task"]["status"], "succeeded")
        inbound = _inbound()
        handled = await dispatcher.handle_suite_task(inbound)
        t.eq("入站任务处理成功", handled["task_id"], "pap-inbound-0001")
        await _acode(t, "同一（来源, nonce）二次投递被拒", "replayed_nonce",
                     dispatcher.handle_suite_task, inbound)

        receipt = await dispatcher.dispatch_node(
            capability="llm.inference",
            prompt="say hi",
            model="popopx-small",
            task_id="pap-task-node-01",
        )
        t.eq("节点派发回执 task_id", receipt["task_id"], "pap-task-node-01")
        pending = dispatcher.pending_dir / "pap-task-node-01.json"
        t.eq("pending 记录落盘", pending.exists(), True)
        t.eq("pending 文件权限 0600", pending.stat().st_mode & 0o777, 0o600)

        callback = _node_callback()
        recorded = dispatcher.record_node_callback(callback)
        t.eq("回调落盘", recorded["task_id"], "pap-task-node-01")
        t.eq("结果列表含回调", len(dispatcher.results()), 1)
        t.eq("结果状态", dispatcher.results()[0]["status"], "succeeded")
        _code(t, "同 message_id 重放被拒", "callback_replayed",
              dispatcher.record_node_callback, callback)
        second = _node_callback(message_id="pap-msg-cb-0002")
        _code(t, "终态后再来不同回调被拒", "task_state_conflict",
              dispatcher.record_node_callback, second)

        await _acode(t, "门面 task_id 路径穿越被拒", "task_id_invalid",
                     dispatcher.suite_task, "../etc/passwd")
        await _acode(t, "节点任务 id 路径穿越被拒", "task_id_invalid",
                     dispatcher.dispatch_node, capability="llm.inference", task_id="..")

    asyncio.run(scenario())

    t.eq("注册审计条数", db.admin_audit_count(action="pap.register"), 1)
    t.eq("派发审计条数", db.admin_audit_count(action="pap.dispatch"), 1)
    t.eq("节点派发审计条数", db.admin_audit_count(action="pap.node_dispatch"), 1)
    rows = db.list_admin_audit(action="pap.dispatch")
    t.eq("派发审计只记字段名", rows[0]["fields"], ["prompt"])
    t.eq("派发审计 detail 是 task_id", rows[0]["detail"], "pap-out-0001")

    no_callback = EcoDispatcher(h.settings(
        ECO_ENABLED="1", ECO_AGENT_ID="bot-studio",
        ECO_NODE_URL="http://127.0.0.1:18920", ECO_NODE_TOKEN="node-token", ECO_NODE_PUBKEY=PUB,
    ), db, node=node, clock=lambda: NOW_MS)
    _code(t, "缺回调基址拒绝节点派发", "not_configured",
          lambda: asyncio.run(no_callback.dispatch_node(capability="llm.inference")))
    no_mdns = EcoDispatcher(h.settings(
        ECO_ENABLED="1", ECO_AGENT_ID="bot-studio", ECO_NODE_MDNS="0",
    ), db, clock=lambda: NOW_MS)
    _code(t, "关闭 mDNS 时发现被拒", "mdns_disabled",
          lambda: asyncio.run(no_mdns.discover_nodes()))


def _routes(t: SelfTest, h: Harness) -> None:
    client, _stack = h.client(
        ECO_ENABLED="1",
        ECO_AGENT_ID="bot-studio",
        ECO_SUITE_URL="http://127.0.0.1:18999",
        ECO_SUITE_TOKEN="suite-token",
        ECO_CALLBACK_BASE_URL="http://127.0.0.1:8090",
        ECO_TRUSTED_SOURCES=json.dumps({"service-suite": PUB}),
        ECO_NODE_URL="http://127.0.0.1:18998",
        ECO_NODE_TOKEN="node-token",
        ECO_NODE_PUBKEY=PUB,
    )
    t.eq("PAP 状态需要管理令牌", client.get("/api/admin/pap/status").status_code, 401)
    response = client.get("/api/admin/pap/status", headers=h.auth())
    t.eq("PAP 状态返回 200", response.status_code, 200)
    body = response.json()
    t.eq("PAP 状态不泄露 suite 令牌", "suite-token" in response.text, False)
    t.eq("PAP 状态不泄露节点令牌", "node-token" in response.text, False)
    t.eq("PAP 状态来源列表", body["suite"]["trusted_sources"], ["service-suite"])

    response = client.get("/api/admin/self-update/status", headers=h.auth())
    t.eq("自更新状态需要装配", response.status_code, 200)
    t.eq("自更新默认关闭", response.json()["enabled"], False)
    response = client.post("/api/admin/self-update/apply", headers=h.auth(),
                           json={"confirm": "not-the-current-version"})
    t.eq("应用更新需要版本确认", response.status_code, 409)
    t.eq("确认不符的错误码", response.json()["error"], "confirm_mismatch")

    response = client.post("/api/pap/v1/bot/tasks", content=b"{}",
                           headers={"Content-Type": "text/plain"})
    t.eq("机器路由拒绝非 JSON Content-Type", response.status_code, 415)
    response = client.post("/api/pap/v1/bot/tasks", json={})
    t.eq("空信封被拒", response.status_code, 400)
    t.eq("空信封错误码", response.json()["error"], "envelope_field_missing")
    bad_sig = _inbound(seed=OTHER_SEED, now=int(time.time() * 1000),
                       nonce="route_nonce_000001")
    response = client.post("/api/pap/v1/bot/tasks", json=bad_sig)
    t.eq("签名不匹配被拒", response.status_code, 401)
    t.eq("签名不匹配错误码", response.json()["error"], "signature_invalid")

    response = client.post("/api/pap/v1/node/callback", json={"task_id": "pap-task-unknown"})
    t.eq("未知任务回调 404", response.status_code, 404)
    t.eq("未知任务错误码", response.json()["error"], "task_not_found")
    response = client.post("/api/pap/v1/node/callback", content=b"{}",
                           headers={"Content-Type": "text/plain"})
    t.eq("节点回调拒绝非 JSON Content-Type", response.status_code, 415)


def group_pap_eco(test: SelfTest, harness: Harness) -> None:
    _hub_vector(test)
    _hub_callback_payload(test)
    _hub_url_policy(test)
    _hub_transport(test)
    _hub_inbound(test)
    _node_vectors(test)
    _node_task(test)
    _node_callback_checks(test)
    _mdns(test)
    _dispatcher(test, harness)
    _routes(test, harness)


GROUPS: Dict[str, Callable[[SelfTest, Harness], None]] = {
    "pap_eco": group_pap_eco,
}


def main() -> int:
    """单独跑本组：``python3 -m app.selftest_pap_eco``。"""
    import sys

    only = [arg for arg in sys.argv[1:] if arg in GROUPS] or list(GROUPS)
    test = SelfTest(only=only)
    harness = Harness(test)
    started = time.time()
    try:
        for name in only:
            before_a, before_f = test.assertions, test.failures
            test.section(name)
            print(f"[group] {name}", flush=True)
            try:
                GROUPS[name](test, harness)
            except Exception as exc:  # noqa: BLE001 - 分组异常必须显式失败，不能吞
                test.failures += 1
                test.problems.append(f"FAIL [{name}] 分组异常 {type(exc).__name__}: {exc}")
                print(f"  FAIL [{name}] 分组异常 {type(exc).__name__}: {exc}", flush=True)
            test.per_group[name] = (test.assertions - before_a, test.failures - before_f)
            print(f"[group] {name}: 断言 {test.per_group[name][0]} 条，失败 {test.per_group[name][1]} 条", flush=True)
    finally:
        harness.close()
    print()
    for name, (count, failed) in test.per_group.items():
        print(f"  {name:22} {count:4} 条  {failed:3} 失败  {'ok' if failed == 0 else 'FAIL'}")
    print(f"合计 {test.assertions} 条断言，{len(only)}/{len(GROUPS)} 组，{test.failures} 条失败，"
          f"用时 {time.time() - started:.1f}s")
    if test.problems:
        print("\n".join(test.problems[:80]))
    return 0 if test.failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
