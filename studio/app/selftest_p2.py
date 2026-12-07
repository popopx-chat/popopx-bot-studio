"""P2 工程化自检：限流、工具/工作流可靠性、模块 Facade 与 API 契约。

分组键名 ``p2_engineering`` 由编排层注册进 :data:`app.selftest.SELF_TEST_GROUPS`，
也可以单独跑。断言全部打在真实实现上：真实 ``SlidingWindowLimiter``（注入假时钟，
不睡眠）、真实 FastAPI 应用与 TestClient（真实 429 路径与 Retry-After 头）。
"""

from __future__ import annotations

import asyncio
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

from . import rate_limit
from .config import ConfigError
from .field_crypto import cipher_from_settings
from .rate_limit import (
    SlidingWindowLimiter,
    auth_key,
    client_host,
    retry_after_for,
    webhook_key,
)
from .resource_policy import build_hmac_receipt
from .selftest import Harness, SelfTest
from .selftest_tooling import _bind, _engine, _profile, _reply, _replies
from .selftest_workflow import _allowed_profile, _chain_graph
from .tool_loop import MAX_REPLY_CHARS, ToolSpec
from .workflows import MAX_INPUT_TEXT_CHARS, WorkflowEngine, WorkflowError


# ------------------------------------------------------------------ P2-04 限流
def _check_limiter_unit(t: SelfTest) -> None:
    t.section("p2:rate-limit")
    box = {"now": 1000.0}
    clock = lambda: box["now"]  # noqa: E731 - 假时钟，测试不睡眠

    lim = SlidingWindowLimiter(2, 10.0, clock=clock)
    t.eq("限流器：未知键直接放行", lim.check("k"), 0.0)
    t.eq("限流器：首次命中无等待", lim.record("k"), 0.0)
    lim.record("k")
    wait = lim.check("k")
    t.check("限流器：达到上限后被拦截", wait > 0, f"wait={wait}")
    t.eq("限流器：等待时长＝窗口剩余", round(wait, 3), 10.0)
    box["now"] += 4.0
    t.eq("限流器：时间推进后剩余缩短", round(lim.check("k"), 3), 6.0)
    box["now"] += 6.01
    t.eq("限流器：窗口滑过后重新放行", lim.check("k"), 0.0)

    once = SlidingWindowLimiter(3, 60.0, clock=clock)
    once.record("k")
    before = once.snapshot()
    for _ in range(10):
        once.check("k")
    t.eq("限流器：check 只读不写", once.snapshot(), before)
    t.eq("限流器：快照计数", before.get("k"), 1)
    box["now"] += 61.0
    t.eq("限流器：过期命中不再计入快照", once.snapshot().get("k"), 0)

    many = SlidingWindowLimiter(100, 60.0, max_keys=16, clock=clock)
    for i in range(17):
        many.record(f"k{i}")
    snap = many.snapshot(limit=100)
    t.eq("限流器：键空间有上限", len(snap), 16)
    t.check("限流器：最旧键被淘汰", "k0" not in snap and "k16" in snap, str(sorted(snap)[:3]))

    cleared = SlidingWindowLimiter(1, 10.0, clock=clock)
    cleared.record("a")
    t.check("限流器：单键达上限", cleared.check("a") > 0)
    cleared.clear("a")
    t.eq("限流器：clear 后放行", cleared.check("a"), 0.0)
    cleared.record("b")
    cleared.reset()
    t.eq("限流器：reset 清空全部键", cleared.snapshot(), {})

    off_limit = SlidingWindowLimiter(0, 10.0, clock=clock)
    for _ in range(50):
        off_limit.record("x")
    t.eq("限流器：limit=0 关闭", off_limit.check("x"), 0.0)
    off_window = SlidingWindowLimiter(5, 0.0, clock=clock)
    off_window.record("x")
    t.eq("限流器：window=0 关闭", off_window.check("x"), 0.0)

    t.eq("Retry-After：零等待取 1 秒", retry_after_for(0.0), 1)
    t.eq("Retry-After：向上取整", retry_after_for(2.5), 3)
    t.eq("Retry-After：恰好整数", retry_after_for(60.0), 60)

    t.eq("来源主机：空值归一", client_host(None), "unknown")
    t.eq("来源主机：去空白小写", client_host("  10.0.0.1 "), "10.0.0.1")
    t.eq("认证键形状", auth_key("admin", "10.0.0.1"), "auth|admin|10.0.0.1")
    t.eq("Webhook 键形状", webhook_key("Telegram", "bot_x", "10.0.0.1"),
         "hook|telegram|bot_x|10.0.0.1")


def _check_limiter_config(t: SelfTest, h: Harness) -> None:
    t.section("p2:rate-limit")
    defaults = h.settings()
    t.eq("限流配置：认证失败默认上限", defaults.auth_failure_limit, 20)
    t.eq("限流配置：认证失败默认窗口", defaults.auth_failure_window, 300)
    t.eq("限流配置：Webhook 默认上限", defaults.webhook_rate_limit, 300)
    t.eq("限流配置：Webhook 默认窗口", defaults.webhook_rate_window, 60)
    t.raises("限流配置：负上限拒绝",
             ConfigError, h.settings, STUDIO_WEBHOOK_RATE_LIMIT="-5")
    t.raises("限流配置：零窗口拒绝",
             ConfigError, h.settings, STUDIO_AUTH_FAILURE_WINDOW="0")


def _check_admin_limit(t: SelfTest, h: Harness) -> None:
    t.section("p2:rate-limit")
    stack = h.stack(
        tag="p2_admin_limit",
        STUDIO_AUTH_FAILURE_LIMIT="2",
        STUDIO_AUTH_FAILURE_WINDOW="300",
    )
    client, _built = h.client(stack)
    try:
        wrong = {"X-Studio-Token": "wrong-token"}
        first = client.get("/api/admin/bots", headers=wrong)
        second = client.get("/api/admin/bots", headers=wrong)
        t.eq("管理面：上限内失败照常 401", [first.status_code, second.status_code], [401, 401])
        blocked = client.get("/api/admin/bots", headers=wrong)
        t.eq("管理面：超限后 429", blocked.status_code, 429)
        t.check("管理面：429 带 Retry-After",
                int(blocked.headers.get("retry-after", "0")) >= 1,
                blocked.headers.get("retry-after", "<missing>"))
        body = blocked.json()
        t.eq("管理面：429 错误码稳定", body.get("error_code"), 429)
        t.eq("管理面：429 错误串稳定", body.get("error"), "rate_limited")
        t.check("管理面：429 带 request_id", bool(body.get("request_id")), str(body))
        still = client.get("/api/admin/bots", headers=h.auth())
        t.eq("管理面：封禁期内正确令牌同样 429", still.status_code, 429)
        key = auth_key("admin", "testclient")
        rate_limit.auth_limiter().clear(key)
        cleared = client.get("/api/admin/bots", headers=h.auth())
        t.eq("管理面：clear 后正确令牌 200", cleared.status_code, 200)
    finally:
        rate_limit.configure()


def _check_open_api_limit(t: SelfTest, h: Harness) -> None:
    t.section("p2:rate-limit")
    stack = h.stack(
        tag="p2_open_api_limit",
        STUDIO_AUTH_FAILURE_LIMIT="2",
        STUDIO_AUTH_FAILURE_WINDOW="300",
    )
    bot = stack.db.create_bot("p2open", 5498, bot_token="p2-open-token-123456")
    token = str(bot.get("bot_token") or "")
    t.check("Open API：测试 Bot 带令牌", bool(token), str(sorted(bot))[:80])
    client, _built = h.client(stack)
    key = auth_key("open_api", "testclient")
    try:
        bad = {"Authorization": "Bearer not-a-real-token"}
        t.eq("Open API：首次失败 401",
             client.get("/api/v1/getMe", headers=bad).status_code, 401)
        good = client.get("/api/v1/getMe", headers={"Authorization": f"Bearer {token}"})
        t.eq("Open API：成功认证 200", good.status_code, 200)
        t.eq("Open API：成功后计数清零",
             client.get("/api/v1/getMe", headers=bad).status_code, 401)
        t.eq("Open API：清零后仍是 401 而非 429",
             client.get("/api/v1/getMe", headers=bad).status_code, 401)
        blocked = client.get("/api/v1/getMe", headers=bad)
        t.eq("Open API：超限后 429", blocked.status_code, 429)
        t.check("Open API：429 带 Retry-After",
                int(blocked.headers.get("retry-after", "0")) >= 1,
                blocked.headers.get("retry-after", "<missing>"))
        t.eq("Open API：429 带 retry_after 字段",
             int(blocked.json().get("retry_after") or 0) >= 1, True)
        rate_limit.auth_limiter().clear(key)
        t.eq("Open API：clear 后恢复 401",
             client.get("/api/v1/getMe", headers=bad).status_code, 401)
    finally:
        rate_limit.configure()


def _check_webhook_limit(t: SelfTest, h: Harness) -> None:
    t.section("p2:rate-limit")
    stack = h.stack(
        tag="p2_webhook_limit",
        STUDIO_WEBHOOK_RATE_LIMIT="2",
        STUDIO_WEBHOOK_RATE_WINDOW="60",
    )
    client, _built = h.client(stack)
    try:
        first = client.post("/api/im/webhook/telegram/no_such_bot", json={})
        second = client.post("/api/im/webhook/telegram/no_such_bot", json={})
        t.eq("Webhook：上限内照常处理", [first.status_code, second.status_code], [404, 404])
        blocked = client.post("/api/im/webhook/telegram/no_such_bot", json={})
        t.eq("Webhook：超限后 429", blocked.status_code, 429)
        t.check("Webhook：429 带 Retry-After",
                int(blocked.headers.get("retry-after", "0")) >= 1,
                blocked.headers.get("retry-after", "<missing>"))
        t.eq("Webhook：429 纯文本体", blocked.text, "rate_limited")
        other = client.post("/api/im/webhook/telegram/other_bot", json={})
        t.eq("Webhook：不同 Bot 独立计数", other.status_code, 404)
        rate_limit.webhook_limiter().clear(webhook_key("telegram", "no_such_bot", "testclient"))
        t.eq("Webhook：clear 后恢复处理",
             client.post("/api/im/webhook/telegram/no_such_bot", json={}).status_code, 404)
    finally:
        rate_limit.configure()


def _check_guest_limit(t: SelfTest, h: Harness) -> None:
    t.section("p2:rate-limit")
    stack = h.stack(
        tag="p2_guest_limit",
        STUDIO_AUTH_FAILURE_LIMIT="2",
        STUDIO_AUTH_FAILURE_WINDOW="300",
    )
    client, _built = h.client(stack=stack)
    key = auth_key("guest", "testclient")
    try:
        first = client.get("/book/garbage-token")
        second = client.get("/book/garbage-token")
        t.eq("访客门户：上限内失败照常返回", [first.status_code, second.status_code], [400, 400])
        blocked = client.get("/book/garbage-token")
        t.eq("访客门户：验签失败超限后 429", blocked.status_code, 429)
        t.check("访客门户：429 带 Retry-After",
                int(blocked.headers.get("retry-after", "0")) >= 1,
                blocked.headers.get("retry-after", "<missing>"))
        rate_limit.auth_limiter().clear(key)
        t.eq("访客门户：clear 后恢复验签失败页", client.get("/book/garbage-token").status_code, 400)
    finally:
        rate_limit.configure()


class _SlowProvider:
    """让 Provider 响应晚于引擎超时预算的脚本化传输。"""

    def __init__(self, delay: float) -> None:
        self.delay = delay
        self.calls: List[Dict[str, Any]] = []

    async def __call__(self, method: str, url: str, headers: Dict[str, str],
                       payload: Dict[str, Any], timeout: float) -> Tuple[int, Any]:
        self.calls.append({"method": method, "url": url})
        await asyncio.sleep(self.delay)
        return 200, _reply("迟到的回复")


class _AdvancingTransport:
    """一次 Provider 调用就把假时钟推进到执行预算之外（不依赖真实睡眠）。"""

    def __init__(self, box: Dict[str, float], jump: float = 300.0) -> None:
        self.box = box
        self.jump = jump
        self.calls = 0

    async def __call__(self, method: str, url: str, headers: Dict[str, str],
                       payload: Dict[str, Any], timeout: float) -> Tuple[int, Any]:
        self.calls += 1
        self.box["now"] += self.jump
        return 200, _reply(calls=[("read_file", {"path": "a.txt"})])


def _check_tool_reliability(t: SelfTest, h: Harness) -> None:
    t.section("p2:tool-reliability")
    conf = h.settings()
    db = h.database("p2_tool_reliability")
    db.attach_field_cipher(cipher_from_settings(conf))
    bot = db.create_bot("p2tool", 5501)
    bot_id = str(bot["id"])
    workspace = conf.agent_dir(bot_id)
    workspace.mkdir(parents=True, exist_ok=True)
    _profile(db, bot_id, {
        "allowed_capabilities": ["file.read"],
        "allowed_paths": [str(workspace)],
    })

    # ---------------------------------------------------------- 截断与 trace
    transport = _replies(_reply("长" * 9000))
    engine, registry = _engine(db, conf, transport)
    _bind(registry, bot_id, "p2-reply")
    result = h.async_run(engine.run, bot_id, "给我一段很长的结论", correlation_id="corr-p2-trace")
    t.eq("工具循环：结论按上限截断", len(result["content"]), MAX_REPLY_CHARS)
    t.eq("工具循环：trace_id 取连接 id", result["trace_id"], "corr-p2-trace")
    run = db.get_tool_loop_run(result["run_id"])
    t.eq("工具循环：state 记录 trace_id", run["state"]["trace_id"], "corr-p2-trace")
    assistant = [m for m in run["state"]["messages"] if m["role"] == "assistant"][-1]
    t.eq("工具循环：回喂上下文同样截断", len(assistant["content"]), MAX_REPLY_CHARS)

    engine_b, registry_b = _engine(db, conf, _replies(_reply("ok")))
    _bind(registry_b, bot_id, "p2-reply-b")
    fallback = h.async_run(engine_b.run, bot_id, "没给连接 id")
    t.eq("工具循环：无连接 id 时 trace 退化为运行 id", fallback["trace_id"], fallback["run_id"])

    # ---------------------------------------------------------- Provider 超时
    slow = _SlowProvider(1.2)
    engine_p, registry_p = _engine(db, conf, slow)
    engine_p.provider_timeout = 1.0
    _bind(registry_p, bot_id, "p2-slow-provider")
    timed_out = h.async_run(engine_p.run, bot_id, "慢模型")
    t.eq("工具循环：Provider 超时终止", timed_out["status"], "failed")
    t.eq("工具循环：Provider 超时错误码", timed_out["error"], "provider_timeout")
    t.check("工具循环：Provider 超时留事件",
            any(e["kind"] == "error" and e["reason"] == "provider_timeout"
                for e in timed_out["events"]), "")

    # ------------------------------------------------------ 单次执行时间预算
    box = {"now": 1000.0}
    advancing = _AdvancingTransport(box)
    engine_r, registry_r = _engine(db, conf, advancing, clock=lambda: box["now"])
    _bind(registry_r, bot_id, "p2-run-budget")
    overrun = h.async_run(engine_r.run, bot_id, "超预算循环")
    t.eq("工具循环：执行预算耗尽终止", overrun["status"], "failed")
    t.eq("工具循环：执行预算错误码", overrun["error"], "run_timeout")
    t.eq("工具循环：预算耗尽后不再执行工具",
          any(e["kind"] == "tool_call" for e in overrun["events"]), False)

    # ------------------------------------------------------------- 单工具超时
    async def slow_tool(_bot_id: str, _args: Dict[str, Any]) -> Dict[str, Any]:
        await asyncio.sleep(0.8)
        return {"ok": True}

    engine_t, registry_t = _engine(db, conf, _replies(
        _reply(calls=[("slow_probe", {"path": "a.txt"})]), _reply("慢工具之后继续")))
    engine_t.tool_timeout = 0.5
    engine_t.register(ToolSpec(
        name="slow_probe", capability="file.read", description="超时探针",
        parameters={"type": "object"}, resource=("file", "read"),
        target_arg="path", executor=slow_tool,
    ))
    _bind(registry_t, bot_id, "p2-slow-tool")
    surviving = h.async_run(engine_t.run, bot_id, "调用超时工具")
    t.eq("工具循环：单工具超时不拖垮循环", surviving["status"], "completed")
    t.eq("工具循环：超时记为稳定错误码",
          [e["reason"] for e in surviving["events"] if e["kind"] == "tool_result"], ["timeout"])

    # ------------------------------------------------------------ 调用次数上限
    capped_transport = _replies(
        _reply(calls=[("read_file", {"path": "a.txt"})]),
        _reply(calls=[("read_file", {"path": "b.txt"})]),
        _reply("不该走到这里"),
    )
    engine_c, registry_c = _engine(db, conf, capped_transport)
    engine_c.max_total_calls = 1
    _bind(registry_c, bot_id, "p2-cap")
    capped = h.async_run(engine_c.run, bot_id, "连续读文件")
    t.eq("工具循环：调用次数上限终止", capped["status"], "failed")
    t.eq("工具循环：调用次数错误码", capped["error"], "max_calls")
    t.eq("工具循环：上限后不再请求模型", len(capped_transport.calls), 2)

    # ---------------------------------------------------------------- 协作取消
    _profile(db, bot_id, {
        "allowed_capabilities": ["file.read", "file.write"],
        "allowed_paths": [str(workspace)],
    })
    engine_w, registry_w = _engine(db, conf, _replies(
        _reply(calls=[("write_file", {"path": "cancel-me.txt", "content": "x"})]), _reply("写完了")))
    _bind(registry_w, bot_id, "p2-cancel")
    pending = h.async_run(engine_w.run, bot_id, "写一笔待审")
    t.eq("工具循环：敏感工具挂起", pending["status"], "awaiting_user")
    request_id = str(pending["request_id"])
    cancelled = engine_w.cancel(pending["run_id"], by="selftest")
    t.eq("工具循环：取消返回状态", [cancelled["cancelled"], cancelled["status"]], [True, "cancelled"])
    t.eq("工具循环：取消后挂起请求作废", engine_w.broker.get(request_id).status, "expired")
    t.eq("工具循环：取消后无待审", engine_w.broker.status()["awaiting_user"], 0)
    again = engine_w.cancel(pending["run_id"])
    t.eq("工具循环：重复取消幂等", [again["ok"], again["cancelled"]], [True, False])
    late = h.async_run(engine_w.resume, bot_id, request_id, "irrelevant")
    t.eq("工具循环：取消后迟到回执被拒绝", late.get("ok"), False)
    reentry = h.async_run(engine_w._advance, db.get_tool_loop_run(pending["run_id"]))
    t.eq("工具循环：取消后的循环入口直接返回", reentry["status"], "cancelled")

    engine_rc, registry_rc = _engine(db, conf, _replies(
        _reply(calls=[("write_file", {"path": "race.txt", "content": "y"})]), _reply("完成")))
    _bind(registry_rc, bot_id, "p2-race")
    raced = h.async_run(engine_rc.run, bot_id, "并发取消竞态")
    race_request = str(raced["request_id"])
    db.update_tool_loop_run(raced["run_id"], status="cancelled", error="cancelled")
    receipt = build_hmac_receipt(
        race_request, "approve", conf.ensure_a2a_secret(),
        at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    )
    rejected = h.async_run(engine_rc.resume, bot_id, race_request, receipt)
    t.eq("工具循环：取消与回执竞态时拒绝续跑", rejected.get("error"), "run_cancelled")

    engine_done, registry_done = _engine(db, conf, _replies(_reply("已完成")))
    _bind(registry_done, bot_id, "p2-done")
    done = h.async_run(engine_done.run, bot_id, "已完成任务")
    done_cancel = engine_done.cancel(done["run_id"])
    t.eq("工具循环：完成态重复取消不改状态",
          [done_cancel["cancelled"], done_cancel["status"]], [False, "completed"])
    missing = engine_done.cancel("tr_no_such_run")
    t.eq("工具循环：取消不存在的运行", [missing["ok"], missing["error"]], [False, "not_found"])

    # ------------------------------------------------------------ 上下文预算
    engine_ctx, _registry_ctx = _engine(db, conf, _replies())
    engine_ctx.max_context_chars = 4096
    messages = [
        {"role": "system", "content": "s" * 100},
        {"role": "user", "content": "u" * 100},
        {"role": "assistant", "content": "a" * 1500},
        {"role": "tool", "content": "t" * 1500},
        {"role": "assistant", "content": "b" * 1500},
        {"role": "tool", "content": "z" * 1500},
    ]
    trimmed, dropped = engine_ctx._trim_context(list(messages))
    t.eq("上下文：按整组丢最旧", dropped, 2)
    t.eq("上下文：保留 system 与初始任务", [m["role"] for m in trimmed[:2]], ["system", "user"])
    t.eq("上下文：尾部整组保留且无孤儿 tool",
          [m["role"] for m in trimmed[2:]], ["assistant", "tool"])
    t.check("上下文：裁剪后落入预算",
            sum(len(json.dumps(m, ensure_ascii=False)) for m in trimmed) <= 4096, "")
    same, none_dropped = engine_ctx._trim_context(messages[:2])
    t.eq("上下文：只有两条时不裁剪", [same, none_dropped], [messages[:2], 0])

    capped_state = {"messages": [{"role": "system", "content": "s"},
                                 {"role": "user", "content": "u"}]}
    for index in range(94):
        capped_state["messages"].append({
            "role": "assistant" if index % 2 == 0 else "tool", "content": f"m{index}",
        })
    engine_ctx._append_tool_message(capped_state, {"id": "call_cap", "name": "read_file"}, "结果")
    roles = [m["role"] for m in capped_state["messages"]]
    t.eq("上下文：消息条数封顶", len(roles), 95)
    t.eq("上下文：封顶后仍保留头部", roles[:2], ["system", "user"])
    t.eq("上下文：封顶不产生孤儿 tool", roles[2], "assistant")
    t.eq("上下文：新工具消息仍在尾部", roles[-1], "tool")


def _check_workflow_reliability(t: SelfTest, h: Harness) -> None:
    t.section("p2:workflow-reliability")
    graph = _chain_graph()
    profile = _allowed_profile()
    inputs = {"message": "/meet 明天十点",
              "expert_outputs": {"expert": "要点：预算与排期"},
              "tool_outputs": {"tool": "资料：上一版纪要"}}

    async def slow_async(_request: Dict[str, Any]) -> str:
        await asyncio.sleep(0.5)
        return "不该到达"

    async_engine = WorkflowEngine(expert_executor=slow_async, node_timeout=0.05)
    timed = h.async_run(async_engine.execute, graph, profile=profile,
                        inputs={"message": "/meet x"})
    t.eq("工作流：异步节点超时失败", timed["status"], "failed")
    t.eq("工作流：节点超时错误码", (timed.get("error") or {}).get("code"), "node_timeout")
    t.eq("工作流：超时节点可定位", (timed.get("error") or {}).get("node_id"), "expert")
    t.eq("工作流：超时后无交付物", timed["deliverable"]["text"], "")

    def slow_sync(_request: Dict[str, Any]) -> str:
        time.sleep(0.2)
        return "不该到达"

    sync_engine = WorkflowEngine(expert_executor=slow_sync, node_timeout=0.05)
    sync_timed = h.async_run(sync_engine.execute, graph, profile=profile,
                             inputs={"message": "/meet x"})
    t.eq("工作流：同步执行器同样受超时约束",
          (sync_timed.get("error") or {}).get("code"), "node_timeout")

    def sync_expert(_request: Dict[str, Any]) -> str:
        return "同步执行器结果"

    sync_ok = WorkflowEngine(
        expert_executor=sync_expert,
        tool_executor=lambda _request: "同步工具结果",
        approver=lambda _request: True,
    )
    ok = h.async_run(sync_ok.execute, graph, profile=profile, inputs={"message": "/meet x"})
    t.eq("工作流：同步执行器走线程仍成功", ok["status"], "succeeded")
    t.contains("工作流：交付物包含同步结果", ok["deliverable"]["text"], "同步执行器结果")

    box = {"now": 1000.0}

    class _StepClock:
        def __init__(self) -> None:
            self.calls = 0

        def __call__(self) -> float:
            self.calls += 1
            return box["now"] + (10_000.0 if self.calls > 3 else 0.0)

    timeout_engine = WorkflowEngine(clock=_StepClock(), total_timeout=120.0)
    expired = h.async_run(timeout_engine.execute, graph, profile=profile, inputs=inputs)
    t.eq("工作流：总预算耗尽失败", expired["status"], "failed")
    t.eq("工作流：总超时错误码", (expired.get("error") or {}).get("code"), "workflow_timeout")

    probes = {"n": 0}

    def cancel_probe() -> bool:
        probes["n"] += 1
        return probes["n"] > 1

    cancel_engine = WorkflowEngine(cancel_check=cancel_probe)
    cancelled = h.async_run(cancel_engine.execute, graph, profile=profile, inputs=inputs)
    t.eq("工作流：取消探针终止执行", cancelled["status"], "cancelled")
    t.eq("工作流：取消错误码", (cancelled.get("error") or {}).get("code"), "cancelled_by_user")
    t.eq("工作流：取消前完成的节点保留",
          [item["node_id"] for item in cancelled["trace"]], ["start"])

    def broken_probe() -> bool:
        raise RuntimeError("probe down")

    tolerant = WorkflowEngine(
        cancel_check=broken_probe,
        expert_executor=sync_expert,
        tool_executor=lambda _request: "工具结果",
        approver=lambda _request: True,
    )
    survived = h.async_run(tolerant.execute, graph, profile=profile,
                           inputs={"message": "/meet x"})
    t.eq("工作流：取消探针故障不拖垮执行", survived["status"], "succeeded")

    t.raises("工作流：超长输入被拒", WorkflowError,
             lambda: h.async_run(WorkflowEngine().execute, graph, profile=profile,
                                 inputs={"message": "x" * (MAX_INPUT_TEXT_CHARS + 1)}))

    # ------------------------------------------------------------ HTTP 契约
    db = h.database("p2_workflow_http")
    bot = db.create_bot("p2wfb", 5502)
    stack = h.stack("p2_workflow_http", db=db)
    client, _built = h.client(stack=stack)
    auth = h.auth()
    created = client.post("/api/admin/workflows", headers=auth, json={
        "bot_id": bot["id"], "name": "P2 可靠性", "graph": graph, "profile": profile})
    t.eq("工作流 HTTP：保存成功", created.status_code, 200)
    workflow_id = created.json()["workflow"]["workflow_id"]

    bad_key = client.post(f"/api/admin/workflows/{workflow_id}/run",
                          headers={**auth, "Idempotency-Key": "short"}, json=inputs)
    t.eq("工作流 HTTP：非法幂等键被拒", bad_key.status_code, 400)
    t.eq("工作流 HTTP：非法幂等键原因", bad_key.json()["reason"], "bad_idempotency_key")

    idem_headers = {**auth, "Idempotency-Key": "p2-idem-key-0001"}
    first = client.post(f"/api/admin/workflows/{workflow_id}/run",
                        headers=idem_headers, json=inputs)
    t.eq("工作流 HTTP：首次触发挂起", first.json()["status"], "awaiting_user")
    t.eq("工作流 HTTP：首次触发非重放", first.json()["idempotent"], False)
    run_id = first.json()["run"]["run_id"]
    t.check("工作流 HTTP：幂等运行 id 形状确定",
            run_id.startswith("wr_") and len(run_id) == 19, run_id)

    second = client.post(f"/api/admin/workflows/{workflow_id}/run",
                         headers=idem_headers, json=inputs)
    t.eq("工作流 HTTP：同键重复触发被识别", second.json()["idempotent"], True)
    t.eq("工作流 HTTP：同键返回同一运行", second.json()["run"]["run_id"], run_id)
    t.eq("工作流 HTTP：重复触发不改变状态", second.json()["status"], "awaiting_user")

    single = client.get(f"/api/admin/workflows/{workflow_id}/runs/{run_id}", headers=auth)
    t.eq("工作流 HTTP：单次运行可查询", single.status_code, 200)
    t.eq("工作流 HTTP：查询返回挂起节点", single.json()["awaiting_node"], "approve")

    cancel = client.post(f"/api/admin/workflows/{workflow_id}/runs/{run_id}/cancel", headers=auth)
    t.eq("工作流 HTTP：取消运行", [cancel.json()["cancelled"], cancel.json()["status"]],
          [True, "cancelled"])
    again = client.post(f"/api/admin/workflows/{workflow_id}/runs/{run_id}/cancel", headers=auth)
    t.eq("工作流 HTTP：重复取消幂等", again.json()["cancelled"], False)
    after = client.get(f"/api/admin/workflows/{workflow_id}/runs/{run_id}", headers=auth)
    t.eq("工作流 HTTP：取消错误码落库", after.json()["error"], "cancelled_by_user")
    decided = client.post(f"/api/admin/workflows/{workflow_id}/runs/{run_id}/decision",
                          headers=auth, json={"approve": True})
    t.eq("工作流 HTTP：取消后不能再审批", decided.status_code, 409)
    t.eq("工作流 HTTP：取消后审批拒绝码", decided.json()["reason"], "bad_state")
    replay_cancelled = client.post(f"/api/admin/workflows/{workflow_id}/run",
                                   headers=idem_headers, json=inputs)
    t.eq("工作流 HTTP：取消后同键重放返回原运行",
          replay_cancelled.json()["status"], "cancelled")

    fresh = client.post(f"/api/admin/workflows/{workflow_id}/run", headers=auth, json=inputs)
    fresh_id = fresh.json()["run"]["run_id"]
    t.ne("工作流 HTTP：新触发生成新运行", fresh_id, run_id)
    approve = client.post(f"/api/admin/workflows/{workflow_id}/runs/{fresh_id}/decision",
                          headers=auth, json={"approve": True})
    t.eq("工作流 HTTP：审批恢复仍成功", approve.json()["status"], "succeeded")

    huge = client.post(f"/api/admin/workflows/{workflow_id}/run", headers=auth,
                       json={"message": "x" * (MAX_INPUT_TEXT_CHARS + 1)})
    t.eq("工作流 HTTP：超长输入 400", huge.status_code, 400)
    t.eq("工作流 HTTP：超长输入原因", huge.json()["reason"], "input_too_large")


# ------------------------------------------------------------------ P2-01 模块 Facade
def _check_module_facades(t: SelfTest) -> None:
    t.section("p2:module-facades")
    from . import (
        agent_runtime,
        agent_types,
        database,
        db_schema,
        guest_portal,
        guest_tokens,
        i18n,
        i18n_catalog,
        im_bridge,
        im_codecs,
    )

    t.check("拆分：i18n 目录别名指向 i18n_catalog", i18n._ADMIN is i18n_catalog.ADMIN_CATALOG)
    t.check("拆分：工作流目录别名同源", i18n._ADMIN_WORKFLOW is i18n_catalog.ADMIN_WORKFLOW_CATALOG)
    t.check("拆分：官网目录别名同源", i18n._SITE is i18n_catalog.SITE_CATALOG)

    t.eq("拆分：schema 版本单一来源", database.SCHEMA_VERSION, db_schema.SCHEMA_VERSION)
    t.check("拆分：迁移表同一对象", database._MIGRATIONS is db_schema.MIGRATIONS)
    t.eq("拆分：迁移步数", len(db_schema.MIGRATIONS), 14)

    t.check("拆分：GuestError 同一类型", guest_portal.GuestError is guest_tokens.GuestError)
    t.check("拆分：GUEST_ERRORS 同一映射", guest_portal.GUEST_ERRORS is guest_tokens.GUEST_ERRORS)
    t.check("拆分：sign_token 同一函数", guest_portal.sign_token is guest_tokens.sign_token)
    t.check("拆分：verify_token 同一函数", guest_portal.verify_token is guest_tokens.verify_token)
    t.check("拆分：令牌掩码同一函数", guest_portal.token_mask is guest_tokens.token_mask)

    t.check("拆分：ImBridgeError 同一类型", im_bridge.ImBridgeError is im_codecs.ImBridgeError)
    t.check("拆分：prepare_inbound 同一函数", im_bridge.prepare_inbound is im_codecs.prepare_inbound)
    t.check("拆分：parse_telegram_update 同一函数",
           im_bridge.parse_telegram_update is im_codecs.parse_telegram_update)
    t.check("拆分：wecom_decrypt 同一函数", im_bridge.wecom_decrypt is im_codecs.wecom_decrypt)

    t.check("拆分：ExecutionProfile 同一类", agent_runtime.ExecutionProfile is agent_types.ExecutionProfile)
    t.check("拆分：Peer 同一类", agent_runtime.Peer is agent_types.Peer)
    t.check("拆分：SlotResult 同一类", agent_runtime.SlotResult is agent_types.SlotResult)
    t.check("拆分：wire_identity 同一函数", agent_runtime.wire_identity is agent_types.wire_identity)

    # 叶子模块不得反向导入它自己的父模块（防循环依赖）。每个叶子用全新解释器
    # 单独验证，因为父模块之间本就可能有正常依赖（如 agent_types → orchestrator →
    # database），只有「叶子 → 自己的父模块」才是要禁止的边。
    root = Path(__file__).resolve().parent.parent
    pairs = (
        ("app.i18n_catalog", "app.i18n"),
        ("app.db_schema", "app.database"),
        ("app.guest_tokens", "app.guest_portal"),
        ("app.im_codecs", "app.im_bridge"),
        ("app.agent_types", "app.agent_runtime"),
    )
    offenders: List[str] = []
    for leaf, parent in pairs:
        code = (
            "import importlib, sys\n"
            f"importlib.import_module({leaf!r})\n"
            f"print('parent-loaded' if {parent!r} in sys.modules else 'clean')\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode != 0:
            offenders.append(f"{leaf}:exit{proc.returncode}")
        elif proc.stdout.strip() != "clean":
            offenders.append(f"{leaf}->{parent}")
    t.eq("拆分：叶子模块不导入自己的父模块", offenders, [])


# ------------------------------------------------------------ P2-08 API 契约
def _ts_fields(source: str, type_name: str) -> List[Tuple[str, bool]]:
    """从 console/src/types.ts 提取某个类型的 ``(字段名, 是否可选)`` 列表。"""
    match = re.search(
        r"export type %s = \{(.*?)\n\};" % re.escape(type_name), source, re.S
    )
    if not match:
        return []
    fields: List[Tuple[str, bool]] = []
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        found = re.match(r"([A-Za-z_][A-Za-z0-9_]*)(\??):", line)
        if found:
            fields.append((found.group(1), found.group(2) == "?"))
    return fields


def _check_api_contract(t: SelfTest, h: Harness) -> None:
    t.section("p2:api-contract")
    studio_root = Path(__file__).resolve().parents[1]
    src = studio_root.parent / "console" / "src"
    types_ts = src / "types.ts"
    api_ts = src / "api.ts"
    bundle = studio_root / "static" / "liquid" / "lg-console.js"

    t.check("契约：前端类型定义在仓库内", types_ts.is_file(), str(types_ts))
    t.check("契约：前端 API 封装在仓库内", api_ts.is_file(), str(api_ts))
    bundle_size = bundle.stat().st_size if bundle.is_file() else 0
    t.check("契约：玻璃控制台产物已入库", bundle_size > 100_000, f"{bundle_size} bytes")

    source = types_ts.read_text(encoding="utf-8") if types_ts.is_file() else ""
    api_source = api_ts.read_text(encoding="utf-8") if api_ts.is_file() else ""

    overview_ts = _ts_fields(source, "OverviewResponse")
    status_ts = _ts_fields(source, "StatusResponse")
    bots_ts = _ts_fields(source, "BotsResponse")
    botrow_ts = _ts_fields(source, "BotRow")
    scope_ts = _ts_fields(source, "ScopeResponse")
    t.check("契约：前端响应类型可解析",
            len(overview_ts) >= 20 and len(status_ts) >= 8 and len(bots_ts) == 3,
            f"{len(overview_ts)}/{len(status_ts)}/{len(bots_ts)}")
    t.check("契约：前端非 2xx 一律抛错",
            "if (!response.ok)" in api_source and "throw new ApiFailure" in api_source,
            "")
    t.check("契约：前端解包 FastAPI detail 信封",
            "payload.detail && payload.detail.description" in api_source, "")
    t.check("契约：401 触发重新登录事件",
            "lg-console-unauthorized" in api_source, "")

    stack = h.stack("p2_api_contract")
    stack.db.create_bot("p2contract", 5601)
    client, _built = h.client(stack)
    auth = h.auth()

    overview = client.get("/api/admin/overview", headers=auth)
    status = client.get("/api/admin/status", headers=auth)
    bots = client.get("/api/admin/bots", headers=auth)
    t.eq("契约：三个只读端点均 200",
         [overview.status_code, status.status_code, bots.status_code], [200, 200, 200])

    overview_json = overview.json()
    status_json = status.json()
    bots_json = bots.json()
    t.eq("契约：OverviewResponse 与后端字段集一致",
         sorted(overview_json), sorted(name for name, _ in overview_ts))
    t.eq("契约：StatusResponse 与后端字段集一致",
         sorted(status_json), sorted(name for name, _ in status_ts))
    t.eq("契约：BotsResponse 与后端字段集一致",
         sorted(bots_json), sorted(name for name, _ in bots_ts))

    from .db_schema import SCHEMA_VERSION

    t.eq("契约：schema_version 与迁移版本同源",
         status_json.get("schema_version"), SCHEMA_VERSION)
    t.check("契约：消息统计字段齐全",
            {"incoming", "outgoing", "breakdown"} <= set(overview_json.get("messages") or {}),
            str(overview_json.get("messages"))[:120])
    t.check("契约：Bot 汇总字段齐全", "total" in (overview_json.get("bots") or {}),
            str(overview_json.get("bots")))

    rows = bots_json.get("bots") or []
    t.check("契约：测试 Bot 出现在列表", len(rows) >= 1, str(len(rows)))
    row = rows[0] if rows else {}
    t.eq("契约：BotRow 声明字段全部存在",
         [name for name, _ in botrow_ts if name not in row], [])

    bot_id = str(row.get("id") or "")
    scope = client.get(f"/api/admin/bots/{bot_id}/scope", headers=auth).json()
    t.eq("契约：ScopeResponse 必填字段全部存在",
         [name for name, optional in scope_ts if not optional and name not in scope], [])
    t.check("契约：权限状态由后端下发",
            isinstance(scope.get("scoped"), bool) and isinstance(scope.get("grants"), list),
            str(scope)[:120])

    unauth = client.get("/api/admin/status")
    unauth_json = unauth.json()
    detail = (unauth_json.get("detail") or {}) if isinstance(unauth_json, dict) else {}
    t.eq("契约：缺少凭证返回 401", unauth.status_code, 401)
    t.eq("契约：401 使用 detail 包裹信封",
         [detail.get("ok"), detail.get("error_code")], [False, 401])
    t.check("契约：401 描述非空", bool(detail.get("description")), str(detail))

    invalid = client.post("/api/admin/bots", headers=auth, json={"name": ""})
    invalid_json = invalid.json()
    t.eq("契约：参数错误使用 fail 信封",
         [invalid.status_code, invalid_json.get("ok"), invalid_json.get("error_code")],
         [400, False, 400])
    t.check("契约：fail 信封无 detail 包装",
            bool(invalid_json.get("description")) and "detail" not in invalid_json,
            str(invalid_json)[:120])

    spec = client.get("/api/openapi.json")
    paths = (spec.json().get("paths") or {}) if spec.status_code == 200 else {}
    required_paths = (
        "/api/admin/status",
        "/api/admin/overview",
        "/api/admin/bots",
        "/api/admin/workflows/{workflow_id}/run",
        "/api/v1/tasks",
    )
    t.eq("契约：OpenAPI 可读取", spec.status_code, 200)
    t.eq("契约：关键路由均登记在 OpenAPI",
         [path for path in required_paths if path not in paths], [])

    served = client.get("/static/liquid/lg-console.js")
    t.eq("契约：控制台产物可由服务端分发", served.status_code, 200)
    t.check("契约：产物以 JavaScript 分发",
            "javascript" in served.headers.get("content-type", "").lower(),
            served.headers.get("content-type", ""))


def group_p2_engineering(test: SelfTest, h: Harness) -> None:
    """P2 工程化项回归闸门（分项追加）。"""
    _check_limiter_unit(test)
    _check_limiter_config(test, h)
    _check_admin_limit(test, h)
    _check_open_api_limit(test, h)
    _check_webhook_limit(test, h)
    _check_guest_limit(test, h)
    _check_tool_reliability(test, h)
    _check_workflow_reliability(test, h)
    _check_api_contract(test, h)
    _check_module_facades(test)


GROUPS = {"p2_engineering": group_p2_engineering}
