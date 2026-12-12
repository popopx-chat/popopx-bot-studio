"""独立 Agent 平台自检分组：运行时、工作流 v2、工具注册表、运营中心。

四个分组对应架构升级的四层：

* ``platform_runtime``：``TaskRuntime`` + ``TaskDispatchWorker`` 的租约/心跳/
  重试/死信/恢复，以及真实取消、超时回收、持久化限流/会话/nonce；
* ``workflow_engine_v2``：Draft/Published/Run 三层、版本不可变与回滚、
  条件/并行/循环/子工作流/重试/兜底/捕获、Ed25519 审批暂停恢复、
  Cron/事件触发、checkpoint 恢复；
* ``tool_registry``：统一工具模型、按 Bot 授权、文件/域名范围、配额与限流、
  Secret Vault 跨 Bot 隔离、签名回执；
* ``ops_center``：六面板只读视图、trace 串联、适配器状态/探测/开关、API 门禁。

本模块不建真实 socket：远端通道一律用假执行器/假探测函数；真实 Mac Node /
Service Suite / Chat 客户端联调结论只出现在 ``docs/engineering``，并标注 BLOCKED。
"""

from __future__ import annotations

import asyncio
import json
import os
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Mapping, Optional

from .database import Database
from .executors import (
    AgentExecutor,
    CancelReceipt,
    ExecutionHandle,
    ExecutionRequest,
    ExecutionResult,
    ExecutorError,
    ExecutorRegistry,
    LocalExecutor,
    RemoteNodeExecutor,
)
from .field_crypto import cipher_from_settings
from .operations_center import PANELS, OperationsCenter
from .persistent_state import (
    PersistentRateLimiter,
    PersistentSessionBindings,
    RateHitStore,
    persistent_nonce_guard,
)
from .platform_adapters import AdapterHub, PAP_PROTOCOL_VERSION, PlatformAdapter
from .selftest_tasks import _Bus, _Clock, _seed
from .task_lifecycle import TaskError, derive_approval_seed
from .task_runtime import TaskDispatchWorker, TaskRuntime, TaskRuntimeError
from .tool_registry import ToolError, ToolRegistry
from .version import APP_VERSION
from .workflow_runtime import WorkflowError, WorkflowRuntime, evaluate

_ERRORS = (TaskError, TaskRuntimeError, WorkflowError, ToolError)


def _expect_code(t: Any, label: str, code: str, fn: Callable[[], Any]) -> None:
    try:
        fn()
    except _ERRORS as exc:
        t.eq(label, getattr(exc, "code", "?"), code)
        return
    except Exception as exc:  # noqa: BLE001 - 错误类型本身就是断言对象
        t.check(label, False, f"期望 {code}，收到 {type(exc).__name__}: {exc}")
        return
    t.check(label, False, f"期望 {code}，实际未拒绝")


def _expect_async(
    t: Any, harness: Any, label: str, code: str, fn: Callable[[], Any]
) -> None:
    _expect_code(t, label, code, lambda: harness.async_run(fn))


def _expect_raises(t: Any, label: str, exc_type: type, fn: Callable[[], Any]) -> None:
    try:
        fn()
    except exc_type:
        t.check(label, True)
        return
    except Exception as exc:  # noqa: BLE001 - 错误类型本身就是断言对象
        t.check(label, False, f"期望 {exc_type.__name__}，收到 {type(exc).__name__}: {exc}")
        return
    t.check(label, False, f"期望 {exc_type.__name__}，实际未拒绝")


def _new_db(root: Path, name: str) -> Database:
    db = Database(root / name)
    db.migrate()
    return db


# --------------------------------------------------------------- 假执行器


class _GateExecutor(AgentExecutor):
    """前 N 次 ``start`` 抛可重试错误，之后成功；用于退避/死信测试。"""

    def __init__(self, kind: str, failures: int = 0, clock: Callable[[], float] = time.time) -> None:
        self.kind = str(kind)
        self.failures = int(failures)
        self.clock = clock
        self.starts = 0

    def initialize(self) -> None:
        pass

    def validate(self, request: ExecutionRequest) -> None:
        pass

    def start(self, request: ExecutionRequest) -> ExecutionHandle:
        self.starts += 1
        if self.failures > 0:
            self.failures -= 1
            raise ExecutorError("transient_gate", "gate not open", retryable=True)
        return ExecutionHandle(
            handle_ref="gate-" + os.urandom(4).hex(),
            task_id=request.task_id,
            executor_kind=self.kind,
            accepted_at=float(self.clock()),
        )

    async def wait(
        self, handle: ExecutionHandle, *, timeout: Optional[float] = None
    ) -> ExecutionResult:
        return ExecutionResult(status="succeeded", output={"gate": True})

    async def cancel(self, handle: ExecutionHandle) -> CancelReceipt:
        return CancelReceipt(True, False, "not_running", float(self.clock()))

    def get_status(self, handle: ExecutionHandle) -> str:
        return "finished"

    def recover(self, handle: ExecutionHandle) -> Dict[str, Any]:
        return {"state": "lost"}

    def dispose(self) -> None:
        pass


class _LateExecutor(AgentExecutor):
    """``wait`` 由测试显式放行；用于「取消先行、执行结果后到」对账。"""

    kind = "late"

    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self.clock = clock
        self.release: Optional[asyncio.Event] = None

    def initialize(self) -> None:
        pass

    def validate(self, request: ExecutionRequest) -> None:
        pass

    def start(self, request: ExecutionRequest) -> ExecutionHandle:
        self.release = asyncio.Event()
        return ExecutionHandle(
            handle_ref="late-" + os.urandom(4).hex(),
            task_id=request.task_id,
            executor_kind=self.kind,
            accepted_at=float(self.clock()),
        )

    async def wait(
        self, handle: ExecutionHandle, *, timeout: Optional[float] = None
    ) -> ExecutionResult:
        assert self.release is not None
        await self.release.wait()
        return ExecutionResult(status="succeeded", output={"late": True})

    async def cancel(self, handle: ExecutionHandle) -> CancelReceipt:
        return CancelReceipt(True, True, "cancelled", float(self.clock()))

    def get_status(self, handle: ExecutionHandle) -> str:
        return "running"

    def recover(self, handle: ExecutionHandle) -> Dict[str, Any]:
        return {"state": "lost"}

    def dispose(self) -> None:
        pass


class _NoCancelExecutor(AgentExecutor):
    """协议没有取消方法：``supports_cancel=False``，不得推进 CANCEL_REQUESTED。"""

    kind = "nocancel"
    supports_cancel = False

    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self.clock = clock

    def initialize(self) -> None:
        pass

    def validate(self, request: ExecutionRequest) -> None:
        pass

    def start(self, request: ExecutionRequest) -> ExecutionHandle:
        return ExecutionHandle(
            handle_ref="nocon-" + os.urandom(4).hex(),
            task_id=request.task_id,
            executor_kind=self.kind,
            accepted_at=float(self.clock()),
        )

    async def wait(
        self, handle: ExecutionHandle, *, timeout: Optional[float] = None
    ) -> ExecutionResult:
        await asyncio.sleep(0.05)
        return ExecutionResult(status="succeeded", output={"finished": True})

    async def cancel(self, handle: ExecutionHandle) -> CancelReceipt:
        return CancelReceipt(False, False, "protocol has no cancel method", float(self.clock()))

    def get_status(self, handle: ExecutionHandle) -> str:
        return "running"

    def recover(self, handle: ExecutionHandle) -> Dict[str, Any]:
        return {"state": "lost"}

    def dispose(self) -> None:
        pass


# ----------------------------------------------------------- platform_runtime


def group_platform_runtime(t: Any, harness: Any) -> None:
    root = Path(tempfile.mkdtemp(dir=str(harness.root), prefix="platform-"))
    clock = _Clock()
    seed = derive_approval_seed(_seed())
    db = _new_db(root, "runtime.db")
    bus = _Bus(db, clock, seed)

    registry = ExecutorRegistry()
    local = LocalExecutor(clock=clock)
    local.register("echo", lambda **kw: {"echo": kw})
    local.register("boom", lambda **_: (_ for _ in ()).throw(RuntimeError("boom")))

    async def _slow(seconds: float = 5.0) -> Dict[str, Any]:
        await asyncio.sleep(float(seconds))
        return {"slept": seconds}

    local.register("slow", _slow)
    registry.register(local)
    registry.register(_GateExecutor("gate_ok", failures=2, clock=clock))
    registry.register(_GateExecutor("gate_dead", failures=99, clock=clock))
    registry.register(_LateExecutor(clock=clock))
    registry.register(_NoCancelExecutor(clock=clock))
    registry.register(_GateExecutor("offline_probe", failures=0, clock=clock), enabled=False)

    runtime = TaskRuntime(db, taskbus=bus.orch, executors=registry, clock=clock, default_timeout=60.0)
    worker = TaskDispatchWorker(runtime, worker_id="worker-selftest", lease_seconds=5.0, poll_interval=0.05)

    # ---- 成功路径：创建 → 队列 → 派发 → 执行 → 回调
    first = runtime.submit(
        idempotency_key="plat-run-0001",
        capability="local.echo",
        executor_kind="local",
        executor_ref="echo",
        payload={"input": {"n": 3}},
        bot_id="bot-platform",
        trace_id="trace-plat-1",
    )
    tid = str(first["task"]["task_id"])
    t.eq("提交后任务在 QUEUED", first["task"]["status"], "QUEUED")
    t.eq("提交即生成 pending 作业", first["job"]["status"], "pending")
    t.eq("作业携带 trace_id", first["job"]["trace_id"], "trace-plat-1")
    outcome = harness.async_run(worker.run_once)
    t.eq("一轮派发领取 1 个作业", outcome["claimed"], 1)
    task = bus.orch.get(tid)
    t.eq("本地执行成功", task["status"], "SUCCEEDED")
    t.eq("执行输出原样回写", task["result"], {"result": {"echo": {"n": 3}}})
    job = runtime.job(tid)
    t.eq("作业 succeed", job["status"], "succeeded")
    t.eq("作业尝试次数 1", job["attempts"], 1)
    events = [row["event"] for row in runtime.events(str(job["job_id"]))]
    for name in ("job.created", "job.claimed", "job.running", "job.succeeded"):
        t.check(f"派发事件含 {name}", name in events, str(events))

    duplicate = runtime.submit(
        idempotency_key="plat-run-0001",
        capability="local.echo",
        executor_kind="local",
        executor_ref="echo",
        payload={"input": {"n": 3}},
        bot_id="bot-platform",
        trace_id="trace-plat-1",
    )
    t.check("同幂等键返回 duplicate", duplicate["duplicate"] is True)
    t.eq("duplicate 指向同一任务", duplicate["task"]["task_id"], tid)
    with db._lock:
        jobs_for_task = db.conn.execute(
            "SELECT COUNT(*) FROM dispatch_jobs WHERE task_id = ?", (tid,)
        ).fetchone()[0]
    t.eq("duplicate 不产生第二个作业", jobs_for_task, 1)

    # ---- 失败路径
    failed = runtime.submit(
        idempotency_key="plat-fail-0001",
        capability="local.boom",
        executor_kind="local",
        executor_ref="boom",
        payload={"input": {}},
    )
    harness.async_run(worker.run_once)
    failed_task = bus.orch.get(str(failed["task"]["task_id"]))
    t.eq("执行器异常落 FAILED", failed_task["status"], "FAILED")
    t.eq("异常类型只暴露稳定错误码", failed_task["error_code"], "executor_crashed")
    t.eq("失败作业落 failed", runtime.job(str(failed["task"]["task_id"]))["status"], "failed")

    # ---- 校验拒绝与执行器停用
    _expect_code(
        t, "未注册本地函数提交即拒绝", "local_function_missing",
        lambda: runtime.submit(
            idempotency_key="plat-reject-0001", capability="local.echo",
            executor_kind="local", executor_ref="not_registered",
        ),
    )
    _expect_code(
        t, "停用执行器提交即拒绝", "executor_disabled",
        lambda: runtime.submit(
            idempotency_key="plat-offline-0001", capability="local.echo",
            executor_kind="offline_probe", executor_ref="", task_id="task-plat-offline-01",
        ),
    )
    t.eq("停用执行器任务直接 REJECTED",
         bus.orch.get("task-plat-offline-01")["status"], "REJECTED")

    # ---- 审批：错误身份拒绝、正确身份批准后派发、重复批准幂等
    approval = runtime.submit(
        idempotency_key="plat-approve-0001",
        capability="local.echo",
        executor_kind="local",
        executor_ref="echo",
        payload={"input": {"n": 1}},
        approval_required=True,
        owner_identity="owner@chat",
    )
    approve_tid = str(approval["task"]["task_id"])
    t.eq("需审批任务停 PENDING_APPROVAL", approval["task"]["status"], "PENDING_APPROVAL")
    t.check("审批前没有派发作业", approval["job"] is None)
    _expect_code(
        t, "非所有者不能批准", "approval_owner_mismatch",
        lambda: runtime.approve(approve_tid, approver_identity="intruder@chat"),
    )
    approved = runtime.approve(approve_tid, approver_identity="owner@chat")
    t.eq("批准后进入 QUEUED", approved["task"]["status"], "QUEUED")
    t.check("批准后生成作业", approved["job"] is not None and approved["job"]["status"] == "pending")
    harness.async_run(worker.run_once)
    t.eq("批准后正常执行成功", bus.orch.get(approve_tid)["status"], "SUCCEEDED")
    _expect_code(
        t, "已批准任务不能二次批准", "unexpected_status",
        lambda: runtime.approve(approve_tid, approver_identity="owner@chat"),
    )

    rejected_task = runtime.submit(
        idempotency_key="plat-reject-0002",
        capability="local.echo",
        executor_kind="local",
        executor_ref="echo",
        approval_required=True,
        owner_identity="owner@chat",
    )
    rejected_tid = str(rejected_task["task"]["task_id"])
    bus.orch.reject(rejected_tid, approver_identity="owner@chat", reason="selftest_reject")
    t.eq("拒绝后任务 REJECTED", bus.orch.get(rejected_tid)["status"], "REJECTED")
    t.check("拒绝后没有派发作业", runtime.job(rejected_tid) is None)

    # ---- 真实取消：执行器收线并返回确认回执
    cancelled = runtime.submit(
        idempotency_key="plat-cancel-0001",
        capability="local.slow",
        executor_kind="local",
        executor_ref="slow",
        payload={"input": {"seconds": 5}},
        timeout_seconds=30.0,
    )
    cancel_tid = str(cancelled["task"]["task_id"])

    async def _cancel_flow() -> Dict[str, Any]:
        running = asyncio.create_task(worker.run_once())
        for _ in range(300):
            if bus.orch.get(cancel_tid)["status"] == "RUNNING":
                break
            await asyncio.sleep(0.01)
        receipt = await runtime.cancel(cancel_tid, reason="selftest_cancel")
        await running
        return receipt

    cancel_outcome = harness.async_run(_cancel_flow)
    t.eq("取消后任务 CANCELLED", bus.orch.get(cancel_tid)["status"], "CANCELLED")
    t.check("取消回执 supported+confirmed",
            cancel_outcome["cancel"]["supported"] is True
            and cancel_outcome["cancel"]["confirmed"] is True)
    t.eq("取消后作业 cancelled", runtime.job(cancel_tid)["status"], "cancelled")
    cancel_events = [row["event"] for row in runtime.events(str(cancel_outcome["job"]["job_id"]))]
    t.check("取消事件落库", "job.cancel" in cancel_events, str(cancel_events))

    # ---- 取消先行、结果后到：取消获胜但保留 late_outcome 供审计
    late = registry.get("late")
    late_sub = runtime.submit(
        idempotency_key="plat-late-0001",
        capability="local.late",
        executor_kind="late",
        executor_ref="",
        payload={},
        timeout_seconds=30.0,
    )
    late_tid = str(late_sub["task"]["task_id"])

    async def _late_flow() -> None:
        running = asyncio.create_task(worker.run_once())
        for _ in range(300):
            if bus.orch.get(late_tid)["status"] == "RUNNING":
                break
            await asyncio.sleep(0.01)
        bus.orch.cancel(late_tid, reason="selftest_late")
        assert late.release is not None
        late.release.set()
        await running

    harness.async_run(_late_flow)
    late_task = bus.orch.get(late_tid)
    t.eq("后到结果仍落 CANCELLED", late_task["status"], "CANCELLED")
    late_job = runtime.job(late_tid)
    t.eq("后到结果的作业 cancelled", late_job["status"], "cancelled")
    late_receipt = json.loads(late_job["cancel_receipt"] or "{}")
    t.eq("保留实际执行结果 late_outcome", late_receipt.get("late_outcome"), "succeeded")

    # ---- 协议不支持取消：保持原状态、如实回执，后续结果照常完成
    nocancel = registry.get("nocancel")
    nocon_sub = runtime.submit(
        idempotency_key="plat-nocon-0001",
        capability="local.nocancel",
        executor_kind="nocancel",
        executor_ref="",
        payload={},
        timeout_seconds=30.0,
    )
    nocon_tid = str(nocon_sub["task"]["task_id"])

    async def _nocancel_flow() -> Dict[str, Any]:
        running = asyncio.create_task(worker.run_once())
        for _ in range(300):
            if bus.orch.get(nocon_tid)["status"] == "RUNNING":
                break
            await asyncio.sleep(0.01)
        receipt = await runtime.cancel(nocon_tid, reason="selftest_nocancel")
        await running
        return receipt

    nocon_outcome = harness.async_run(_nocancel_flow)
    t.check("不支持取消时回执 supported=False", nocon_outcome["cancel"]["supported"] is False)
    t.eq("不支持取消不进入 CANCELLED", bus.orch.get(nocon_tid)["status"], "SUCCEEDED")
    t.eq("不支持取消的作业最终 succeed", runtime.job(nocon_tid)["status"], "succeeded")

    # ---- 超时回收：取消执行器并落 FAILED
    timeout_sub = runtime.submit(
        idempotency_key="plat-timeout-0001",
        capability="local.slow",
        executor_kind="local",
        executor_ref="slow",
        payload={"input": {"seconds": 5}},
        timeout_seconds=0.2,
    )
    timeout_tid = str(timeout_sub["task"]["task_id"])
    harness.async_run(worker.run_once)
    timeout_task = bus.orch.get(timeout_tid)
    t.eq("超时任务 FAILED", timeout_task["status"], "FAILED")
    t.eq("超时错误码", timeout_task["error_code"], "executor_timeout")
    t.check("超时结果带取消回执", isinstance((timeout_task.get("result") or {}).get("cancel"), Mapping))

    # ---- 指数退避重试：2 次可重试失败后成功
    retry_sub = runtime.submit(
        idempotency_key="plat-retry-0001",
        capability="local.gate",
        executor_kind="gate_ok",
        executor_ref="",
        payload={},
        max_attempts=3,
    )
    retry_tid = str(retry_sub["task"]["task_id"])
    first_round = harness.async_run(worker.run_once)
    t.eq("首次可重试失败→retrying", first_round["results"][0]["status"], "retrying")
    t.eq("重试期间任务停在 DISPATCHING（已过派发边界）",
         bus.orch.get(retry_tid)["status"], "DISPATCHING")
    clock.advance(3)
    second_round = harness.async_run(worker.run_once)
    t.eq("第二次仍可重试", second_round["results"][0]["status"], "retrying")
    clock.advance(5)
    third_round = harness.async_run(worker.run_once)
    t.eq("第三次成功", third_round["results"][0]["status"], "succeeded")
    t.eq("重试后任务 SUCCEEDED", bus.orch.get(retry_tid)["status"], "SUCCEEDED")
    t.eq("作业累计尝试 3 次", runtime.job(retry_tid)["attempts"], 3)

    # ---- 死信：达到 max_attempts 后作业 dead、任务 FAILED
    dead_sub = runtime.submit(
        idempotency_key="plat-dead-0001",
        capability="local.gate",
        executor_kind="gate_dead",
        executor_ref="",
        payload={},
        max_attempts=2,
    )
    dead_tid = str(dead_sub["task"]["task_id"])
    harness.async_run(worker.run_once)
    clock.advance(3)
    harness.async_run(worker.run_once)
    dead_job = runtime.job(dead_tid)
    t.eq("耗尽重试后作业 dead", dead_job["status"], "dead")
    t.eq("死信保留稳定原因", dead_job["last_error"], "transient_gate")
    dead_task = bus.orch.get(dead_tid)
    t.eq("死信任务 FAILED", dead_task["status"], "FAILED")
    t.eq("死信任务错误码", dead_task["error_code"], "transient_gate")
    t.check("dead_letters 能看到死信",
            any(row["job_id"] == dead_job["job_id"] for row in runtime.dead_letters()))

    # ---- 崩溃恢复：租约过期 requeue；已接收执行按丢失处理；尝试耗尽判死
    lease_sub = runtime.submit(
        idempotency_key="plat-lease-0001",
        capability="local.echo",
        executor_kind="local",
        executor_ref="echo",
        payload={"input": {"n": 9}},
    )
    lease_tid = str(lease_sub["task"]["task_id"])
    with db.transaction() as conn:
        conn.execute(
            "UPDATE dispatch_jobs SET status = 'leased', attempts = 1, lease_owner = 'ghost', "
            "lease_expires_at = ? WHERE task_id = ?",
            (clock.now - 1.0, lease_tid),
        )
    recovered = worker.recover(now=clock.now)
    t.eq("过期租约 requeue", recovered["requeued"], 1)
    t.eq("requeue 后作业回 pending", runtime.job(lease_tid)["status"], "pending")
    clock.advance(3)
    harness.async_run(worker.run_once)
    t.eq("租约恢复后任务完成", bus.orch.get(lease_tid)["status"], "SUCCEEDED")

    lost_sub = runtime.submit(
        idempotency_key="plat-lost-0001",
        capability="local.echo",
        executor_kind="local",
        executor_ref="echo",
        payload={"input": {"n": 1}},
    )
    lost_tid = str(lost_sub["task"]["task_id"])
    bus.orch.transition(lost_tid, "DISPATCHING")
    with db.transaction() as conn:
        conn.execute(
            "UPDATE dispatch_jobs SET status = 'accepted', attempts = 1, lease_expires_at = ? "
            "WHERE task_id = ?",
            (clock.now - 1.0, lost_tid),
        )
    recovered = worker.recover(now=clock.now)
    t.eq("执行中丢租约记 lost", recovered["lost"], 1)
    t.eq("执行器丢失任务 FAILED", bus.orch.get(lost_tid)["status"], "FAILED")
    t.eq("执行器丢失错误码", bus.orch.get(lost_tid)["error_code"], "executor_lost")

    dead_lease_sub = runtime.submit(
        idempotency_key="plat-lease-dead-0001",
        capability="local.echo",
        executor_kind="local",
        executor_ref="echo",
        payload={"input": {"n": 2}},
        max_attempts=2,
    )
    dead_lease_tid = str(dead_lease_sub["task"]["task_id"])
    bus.orch.transition(dead_lease_tid, "DISPATCHING")
    with db.transaction() as conn:
        conn.execute(
            "UPDATE dispatch_jobs SET status = 'leased', attempts = 2, lease_expires_at = ? "
            "WHERE task_id = ?",
            (clock.now - 1.0, dead_lease_tid),
        )
    recovered = worker.recover(now=clock.now)
    t.eq("租约耗尽记 dead", recovered["dead"], 1)
    t.eq("租约耗尽任务 FAILED", bus.orch.get(dead_lease_tid)["status"], "FAILED")
    t.eq("租约耗尽错误码", bus.orch.get(dead_lease_tid)["error_code"], "max_attempts_exceeded")

    # ---- 回调去重跨实例持久化；终态任务拒绝新回调
    result_dedupe = f"worker:{job['job_id']}:1:result"
    persisted = _Bus(db, clock, seed)
    duplicate_callback = persisted.orch.record_callback(
        tid, channel="internal", dedupe_id=result_dedupe, outcome="succeeded",
    )
    t.check("重复回调幂等", duplicate_callback.get("duplicate") is True)
    t.eq("重复回调不改终态", persisted.orch.get(tid)["status"], "SUCCEEDED")
    _expect_code(
        t, "终态任务拒绝新回调", "task_state_conflict",
        lambda: persisted.orch.record_callback(
            tid, channel="internal", dedupe_id="worker:other:1:result", outcome="failed",
        ),
    )

    # ---- 持久化限流：重启不清零，窗口过后恢复
    store = RateHitStore(db, clock=clock)
    limiter = PersistentRateLimiter(
        store, scope="guest-selftest", window_seconds=60.0, window_hits=2,
        burst_seconds=10.0, burst_hits=2,
    )
    t.eq("限流第 1 次放行", limiter.hit("key-a", clock.now), 0.0)
    t.eq("限流第 2 次放行", limiter.hit("key-a", clock.now), 0.0)
    t.check("限流第 3 次拒绝", limiter.hit("key-a", clock.now) > 0)
    restarted = PersistentRateLimiter(
        RateHitStore(db, clock=clock), scope="guest-selftest", window_seconds=60.0,
        window_hits=2, burst_seconds=10.0, burst_hits=2,
    )
    t.check("新实例仍读到历史命中", restarted.hit("key-a", clock.now) > 0)
    burst = PersistentRateLimiter(
        store, scope="burst-selftest", window_seconds=60.0, window_hits=100,
        burst_seconds=10.0, burst_hits=2,
    )
    burst.hit("key-b", clock.now)
    burst.hit("key-b", clock.now)
    t.check("突发窗口拒绝第 3 次", burst.hit("key-b", clock.now) > 0)
    clock.advance(61)
    t.eq("窗口过后恢复放行", restarted.hit("key-a", clock.now), 0.0)

    # ---- 持久化会话登记
    bindings = PersistentSessionBindings(db)
    until = bindings.open("link-selftest", "digest-a", now=clock.now, until=clock.now + 30)
    t.check("会话登记返回截止时间", until >= clock.now + 30)
    t.check("有效期内 live", bindings.live("link-selftest", "digest-a", clock.now))
    t.check("摘要不符不 live", not bindings.live("link-selftest", "digest-b", clock.now))
    clock.advance(31)
    t.check("过期后不 live", not bindings.live("link-selftest", "digest-a", clock.now))
    t.eq("forget 清理整条链路", bindings.forget("link-selftest"), 1)
    t.eq("清理后计数 0", bindings.count("link-selftest"), 0)

    # ---- 持久化 nonce：跨编排器实例仍拒绝重放；guard 回调可直接注入
    bus.orch.guard_nonce("source-selftest", "nonce-1", clock.now + 60)
    fresh_bus = _Bus(db, clock, seed)
    _expect_code(
        t, "新实例拒绝已消费 nonce", "replayed_nonce",
        lambda: fresh_bus.orch.guard_nonce("source-selftest", "nonce-1", clock.now + 60),
    )
    fresh_bus.orch.guard_nonce("source-selftest", "nonce-2", clock.now + 60)
    t.check("不同 nonce 各自可用", True)
    guard = persistent_nonce_guard(fresh_bus.orch)
    guard("source-selftest", "nonce-3", clock.now + 60)
    _expect_code(
        t, "guard 回调同样拒绝重放", "replayed_nonce",
        lambda: guard("source-selftest", "nonce-3", clock.now + 60),
    )

    # ---- 统计视图：作业/执行器/工作者自述
    stats = runtime.stats()
    t.check("统计含 jobs 分桶", isinstance(stats.get("jobs"), Mapping) and "succeeded" in stats["jobs"])
    t.eq("统计列出 6 类执行器", len(stats["executors"]), 6)
    t.check("停用执行器显示 enabled=False", stats["executors"]["offline_probe"]["enabled"] is False)
    worker_status = worker.status()
    t.eq("工作者自述 worker_id", worker_status["worker_id"], "worker-selftest")
    t.check("未启动循环时 running=False", worker_status["running"] is False)
    audits = db.list_admin_audit(limit=200)
    t.check("任务运行审计可查", any(row["action"] == "task_runtime.submit" for row in audits))


# --------------------------------------------------------- workflow_engine_v2


def group_workflow_engine_v2(t: Any, harness: Any) -> None:
    root = Path(tempfile.mkdtemp(dir=str(harness.root), prefix="workflow2-"))
    clock = _Clock()
    seed = derive_approval_seed(_seed())
    db = _new_db(root, "workflow2.db")
    bus = _Bus(db, clock, seed)

    registry = ExecutorRegistry()
    local = LocalExecutor(clock=clock)
    calls = {"add": 0, "flaky": 0}

    def fn_add(x: int = 0, y: int = 0) -> int:
        calls["add"] += 1
        return int(x) + int(y)

    def fn_echo(v: Any = None) -> Dict[str, Any]:
        return {"echo": v}

    def fn_boom(**_: Any) -> int:
        raise RuntimeError("boom")

    def fn_mark(n: int = 0) -> Dict[str, Any]:
        return {"i": n}

    def fn_flaky(**_: Any) -> Dict[str, Any]:
        calls["flaky"] += 1
        if calls["flaky"] == 1:
            raise RuntimeError("flaky")
        return {"attempt": calls["flaky"]}

    for name, fn in (
        ("fn_add", fn_add), ("fn_echo", fn_echo), ("fn_boom", fn_boom),
        ("fn_mark", fn_mark), ("fn_flaky", fn_flaky),
    ):
        local.register(name, fn)
    registry.register(local)
    runtime = TaskRuntime(db, taskbus=bus.orch, executors=registry, clock=clock, default_timeout=60.0)
    worker = TaskDispatchWorker(runtime, worker_id="wf-worker", lease_seconds=5.0, poll_interval=0.05)
    workflows = WorkflowRuntime(
        db, taskbus=bus.orch, task_runtime=runtime, worker=worker, clock=clock,
    )
    tools = ToolRegistry(db, clock=clock)
    workflows.tool_registry = tools

    def tool_node(node_id: str, function: str, inputs: Mapping[str, Any], **extra: Any) -> Dict[str, Any]:
        node = {
            "id": node_id,
            "kind": "tool",
            "config": {"executor_kind": "local", "executor_ref": function,
                       "input": {"input": dict(inputs)}},
        }
        node.update(extra)
        return node

    def add_graph(start: str, y: int) -> Dict[str, Any]:
        return {
            "start": start,
            "nodes": [
                {"id": "start", "kind": "trigger", "config": {}, "next": start},
                tool_node(start, "fn_add", {"x": "=inputs['x']", "y": y}),
            ],
        }

    # ---- 草稿校验：每种坏图都有稳定错误码
    _expect_code(
        t, "nodes 必须非空", "graph_invalid",
        lambda: workflows.save_draft("wf-empty", name="Empty", graph={"start": "a", "nodes": []}),
    )
    _expect_code(
        t, "start 必须存在", "start_missing",
        lambda: workflows.save_draft(
            "wf-nostart", name="NoStart",
            graph={"start": "missing", "nodes": [{"id": "a", "kind": "noop"}]},
        ),
    )
    _expect_code(
        t, "环被拒绝", "graph_cycle",
        lambda: workflows.save_draft(
            "wf-cycle", name="Cycle",
            graph={"start": "a", "nodes": [
                {"id": "a", "kind": "noop", "next": "b"},
                {"id": "b", "kind": "noop", "next": "a"},
            ]},
        ),
    )
    _expect_code(
        t, "未知引用被拒绝", "node_ref_missing",
        lambda: workflows.save_draft(
            "wf-badref", name="BadRef",
            graph={"start": "a", "nodes": [{"id": "a", "kind": "noop", "next": "ghost"}]},
        ),
    )
    _expect_code(
        t, "重复节点 id 被拒绝", "node_duplicate",
        lambda: workflows.save_draft(
            "wf-dup", name="Dup",
            graph={"start": "a", "nodes": [
                {"id": "a", "kind": "noop"}, {"id": "a", "kind": "noop"},
            ]},
        ),
    )
    _expect_code(
        t, "未知节点类型被拒绝", "node_kind_invalid",
        lambda: workflows.save_draft(
            "wf-kind", name="Kind",
            graph={"start": "a", "nodes": [{"id": "a", "kind": "shell"}]},
        ),
    )
    _expect_code(
        t, "approval capability 形状被校验", "approval_invalid",
        lambda: workflows.save_draft(
            "wf-appr-bad", name="BadAppr",
            graph={"start": "a", "nodes": [
                {"id": "a", "kind": "approval", "config": {"capability": "Bad Cap"}},
            ]},
        ),
    )
    _expect_code(
        t, "循环次数上限被校验", "loop_invalid",
        lambda: workflows.save_draft(
            "wf-loop-bad", name="BadLoop",
            graph={"start": "a", "nodes": [
                {"id": "a", "kind": "loop", "config": {"body": ["b"], "iterations": 51}},
                {"id": "b", "kind": "noop"},
            ]},
        ),
    )
    _expect_code(
        t, "retry 上限被校验", "retry_invalid",
        lambda: workflows.save_draft(
            "wf-retry-bad", name="BadRetry",
            graph={"start": "a", "nodes": [
                {"id": "a", "kind": "noop", "retry": {"attempts": 9}},
            ]},
        ),
    )

    # ---- 表达式解释器：白名单外一律拒绝
    t.eq("表达式算术", evaluate("=1+2*3", {}), 7)
    t.eq("表达式下标", evaluate("=steps['a'][1]", {"steps": {"a": [10, 20]}}), 20)
    t.eq("表达式条件", evaluate("=inputs['ok'] and 1 or 0", {"inputs": {"ok": False}}), 0)
    _expect_code(t, "拒绝属性访问", "expression_denied", lambda: evaluate("=x.y", {"x": {}}))
    _expect_code(
        t, "拒绝非白名单调用", "expression_denied",
        lambda: evaluate("=__import__('os')", {}),
    )

    # ---- 未发布不可运行；发布后版本不可变、可回滚
    _expect_async(
        t, harness, "未发布工作流不能运行", "published_missing",
        lambda: workflows.start("wf-never-run"),
    )
    workflows.save_draft("wf-basic", name="Basic", graph=add_graph("add", 5))
    t.eq("草稿 revision 从 1 开始", workflows.draft("wf-basic")["revision"], 1)
    v1 = workflows.publish("wf-basic", note="v1")
    t.eq("首个发布版本为 1", v1["version"], 1)
    v1_digest = v1["digest"]
    basic_run = harness.async_run(
        lambda: workflows.start("wf-basic", inputs={"x": 2}, trace_id="trace-wf-basic")
    )
    t.eq("v1 运行成功", basic_run["status"], "succeeded")
    t.eq("v1 运行输出", basic_run["output"], {"result": 7})
    t.eq("运行记录版本", basic_run["version"], 1)
    t.eq("运行保留 trace_id", basic_run["trace_id"], "trace-wf-basic")

    workflows.save_draft("wf-basic", name="Basic", graph=add_graph("add", 100))
    t.eq("再次保存 revision 递增", workflows.draft("wf-basic")["revision"], 2)
    v2 = workflows.publish("wf-basic", note="v2")
    t.eq("第二个发布版本为 2", v2["version"], 2)
    t.eq("旧版本字节不变", workflows.version("wf-basic", 1)["digest"], v1_digest)
    default_run = harness.async_run(lambda: workflows.start("wf-basic", inputs={"x": 2}))
    t.eq("默认跑最新版本", default_run["version"], 2)
    t.eq("v2 输出不同", default_run["output"], {"result": 102})

    rolled = workflows.rollback("wf-basic", 1)
    t.eq("回滚把 v1 标回 published", rolled["status"], "published")
    t.eq("回滚后 latest 是 v1", workflows.latest_version("wf-basic")["version"], 1)
    t.eq("v2 变 retired", workflows.version("wf-basic", 2)["status"], "retired")
    rolled_run = harness.async_run(lambda: workflows.start("wf-basic", inputs={"x": 2}))
    t.eq("回滚后默认跑 v1", rolled_run["output"], {"result": 7})
    pinned_run = harness.async_run(
        lambda: workflows.start("wf-basic", version=2, inputs={"x": 2})
    )
    t.eq("显式钉旧版本仍可复现历史", pinned_run["output"], {"result": 102})

    # ---- 条件分支
    branch_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "branch"},
            {"id": "branch", "kind": "condition",
             "config": {"when": "=inputs['flag']", "then": "pathA", "else": "pathB"}},
            tool_node("pathA", "fn_add", {"x": 0, "y": 12}),
            tool_node("pathB", "fn_add", {"x": 0, "y": 99}),
        ],
    }
    workflows.save_draft("wf-branch", name="Branch", graph=branch_graph)
    workflows.publish("wf-branch")
    taken = harness.async_run(lambda: workflows.start("wf-branch", inputs={"flag": True}))
    t.eq("条件为真走 then", taken["output"], {"result": 12})
    else_run = harness.async_run(lambda: workflows.start("wf-branch", inputs={"flag": False}))
    t.eq("条件为假走 else", else_run["output"], {"result": 99})

    # ---- 并行分支：各自执行、按分支归并
    parallel_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "par"},
            {"id": "par", "kind": "parallel", "config": {"branches": [["pA"], ["pB"]]}},
            tool_node("pA", "fn_add", {"x": 0, "y": 12}),
            tool_node("pB", "fn_add", {"x": 0, "y": 99}),
        ],
    }
    workflows.save_draft("wf-par", name="Parallel", graph=parallel_graph)
    workflows.publish("wf-par")
    par_run = harness.async_run(lambda: workflows.start("wf-par"))
    t.eq("并行运行成功", par_run["status"], "succeeded")
    t.eq("并行分支数", len(par_run["output"]["branches"]), 2)
    t.eq("分支 1 结果", par_run["output"]["branches"][0], {"result": 12})
    t.eq("分支 2 结果", par_run["output"]["branches"][1], {"result": 99})
    t.check("并行合并步骤含两个分支节点",
            {"pA", "pB"} <= set(par_run["output"]["steps"]))

    # ---- 有界循环
    loop_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "loop1"},
            {"id": "loop1", "kind": "loop", "config": {"body": ["mark"], "iterations": 3}},
            tool_node("mark", "fn_mark", {"n": "=index"}),
        ],
    }
    workflows.save_draft("wf-loop", name="Loop", graph=loop_graph)
    workflows.publish("wf-loop")
    loop_run = harness.async_run(lambda: workflows.start("wf-loop"))
    t.eq("循环次数", loop_run["output"]["iterations"], 3)
    t.eq("循环产出 3 轮", len(loop_run["output"]["items"]), 3)
    t.eq("首轮 index=0", loop_run["output"]["items"][0]["mark"]["result"]["i"], 0)
    t.eq("末轮 index=2", loop_run["output"]["items"][2]["mark"]["result"]["i"], 2)

    # ---- 子工作流：独立 Run，trace 带父节点后缀
    sub_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "echo"},
            tool_node("echo", "fn_echo", {"v": "=inputs['v']"}),
        ],
    }
    workflows.save_draft("wf-sub", name="Sub", graph=sub_graph)
    workflows.publish("wf-sub")
    sub_main = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "sub1"},
            {"id": "sub1", "kind": "subworkflow",
             "config": {"workflow_id": "wf-sub", "inputs": {"v": "=inputs['v']"}}},
        ],
    }
    workflows.save_draft("wf-submain", name="SubMain", graph=sub_main)
    workflows.publish("wf-submain")
    main_run = harness.async_run(
        lambda: workflows.start("wf-submain", inputs={"v": "hello"}, trace_id="trace-sub-main")
    )
    t.eq("父子工作流运行成功", main_run["status"], "succeeded")
    t.eq("子运行输出回传", main_run["output"]["output"]["result"]["echo"], "hello")
    sub_run = workflows.run_record(str(main_run["output"]["run_id"]))
    t.check("子运行独立落库", sub_run is not None)
    t.eq("子运行 trace 带父节点后缀", sub_run["trace_id"], "trace-sub-main.sub1")
    t.eq("子运行成功", sub_run["status"], "succeeded")

    # ---- 重试 / 兜底 / 捕获
    retry_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "flaky"},
            tool_node("flaky", "fn_flaky", {}, retry={"attempts": 2, "backoff_seconds": 0.01}),
        ],
    }
    workflows.save_draft("wf-retry", name="Retry", graph=retry_graph)
    workflows.publish("wf-retry")
    retry_run = harness.async_run(lambda: workflows.start("wf-retry"))
    t.eq("重试后工作流成功", retry_run["status"], "succeeded")
    retry_nodes = workflows.run_nodes(str(retry_run["run_id"]))
    t.eq("两次节点尝试都落账", len(retry_nodes), 2)
    t.eq("首次尝试 failed", retry_nodes[0]["status"], "failed")
    t.eq("首次错误码", retry_nodes[0]["error_code"], "node_executor_failed")
    t.eq("第二次尝试 succeeded", retry_nodes[1]["status"], "succeeded")
    t.eq("节点执行器记录", retry_nodes[1]["executor"], "local")
    t.check("节点记录 trace 前缀",
            str(retry_nodes[1]["trace_id"]).startswith(str(retry_run["trace_id"]) + ".flaky"))

    fallback_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "fb"},
            tool_node("fb", "fn_boom", {}, fallback={"value": {"fallback": "static"}}),
        ],
    }
    workflows.save_draft("wf-fallback", name="Fallback", graph=fallback_graph)
    workflows.publish("wf-fallback")
    fb_run = harness.async_run(lambda: workflows.start("wf-fallback"))
    t.eq("兜底后工作流成功", fb_run["status"], "succeeded")
    t.check("兜底标记", fb_run["output"].get("fallback") is True)
    t.eq("兜底值", fb_run["output"]["result"], {"fallback": "static"})

    catch_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "cb"},
            tool_node("cb", "fn_boom", {}, catch="handler"),
            tool_node("handler", "fn_echo", {"v": "=error['code']"}),
        ],
    }
    workflows.save_draft("wf-catch", name="Catch", graph=catch_graph)
    workflows.publish("wf-catch")
    catch_run = harness.async_run(lambda: workflows.start("wf-catch"))
    t.eq("捕获后工作流成功", catch_run["status"], "succeeded")
    t.eq("捕获记录错误码", catch_run["output"]["caught"], "node_executor_failed")
    t.eq("捕获分支看到错误码",
         catch_run["output"]["result"]["result"]["echo"], "node_executor_failed")

    # ---- 审批暂停 / 恢复 / 拒绝
    approval_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "hold"},
            {"id": "hold", "kind": "approval",
             "config": {"capability": "workflow.approval"}, "next": "after"},
            tool_node("after", "fn_echo", {"v": "=inputs['v']"}),
        ],
    }
    workflows.save_draft("wf-approval", name="Approval", graph=approval_graph)
    workflows.publish("wf-approval")
    paused = harness.async_run(
        lambda: workflows.start("wf-approval", inputs={"owner_identity": "owner@chat", "v": "go"})
    )
    t.eq("审批节点暂停等待", paused["status"], "awaiting_approval")
    approval_task_id = str(paused["checkpoint"]["approval_task_id"])
    t.eq("内部审批任务 PENDING_APPROVAL",
         bus.orch.get(approval_task_id)["status"], "PENDING_APPROVAL")
    _expect_async(
        t, harness, "非所有者恢复被拒", "approval_owner_mismatch",
        lambda: workflows.resume(
            str(paused["run_id"]), approved=True, approver_identity="intruder@chat",
        ),
    )
    resumed = harness.async_run(
        lambda: workflows.resume(
            str(paused["run_id"]), approved=True, approver_identity="owner@chat",
        )
    )
    t.eq("批准后运行完成", resumed["status"], "succeeded")
    t.eq("审批后节点继续执行", resumed["output"]["result"]["echo"], "go")
    t.check("审批后节点落运行账",
            any(row["node_id"] == "after" and row["status"] == "succeeded"
                for row in workflows.run_nodes(str(paused["run_id"]))))

    rejected_pause = harness.async_run(
        lambda: workflows.start("wf-approval", inputs={"owner_identity": "owner@chat", "v": "go"})
    )
    rejected_run = harness.async_run(
        lambda: workflows.resume(
            str(rejected_pause["run_id"]), approved=False,
            approver_identity="owner@chat", reason="selftest_denied",
        )
    )
    t.eq("拒绝后运行 cancelled", rejected_run["status"], "cancelled")
    t.eq("拒绝原因落错误码", rejected_run["error_code"], "approval_rejected")
    t.eq("被拒审批任务 REJECTED",
         bus.orch.get(str(rejected_pause["checkpoint"]["approval_task_id"]))["status"], "REJECTED")

    # ---- Cron 触发：同一 bucket 去重，跨 bucket 再触发
    cron_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {"interval_seconds": 60}, "next": "beat"},
            tool_node("beat", "fn_echo", {"v": "beat"}),
        ],
    }
    workflows.save_draft("wf-cron", name="Cron", graph=cron_graph)
    workflows.publish("wf-cron")
    fire1 = harness.async_run(lambda: workflows.fire_due(now=clock.now))
    t.eq("首次到点触发 1 次", fire1["count"], 1)
    t.eq("触发运行成功", fire1["started"][0]["status"], "succeeded")
    fire2 = harness.async_run(lambda: workflows.fire_due(now=clock.now))
    t.eq("同 bucket 不重复触发", fire2["count"], 0)
    clock.advance(61)
    fire3 = harness.async_run(lambda: workflows.fire_due(now=clock.now))
    t.eq("下一个 bucket 再次触发", fire3["count"], 1)
    t.ne("两次触发是不同 Run", fire1["started"][0]["run_id"], fire3["started"][0]["run_id"])

    # ---- 事件触发：dedupe_key 幂等
    event_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {"event": "selftest.ping"}, "next": "ping"},
            tool_node("ping", "fn_echo", {"v": "ping"}),
        ],
    }
    workflows.save_draft("wf-event", name="Event", graph=event_graph)
    workflows.publish("wf-event")
    event_run = harness.async_run(
        lambda: workflows.trigger_event("wf-event", "selftest.ping", dedupe_key="dup-1")
    )
    t.eq("事件触发运行成功", event_run["status"], "succeeded")
    _expect_async(
        t, harness, "同 dedupe_key 拒绝重复事件", "trigger_duplicate",
        lambda: workflows.trigger_event("wf-event", "selftest.ping", dedupe_key="dup-1"),
    )
    second_event = harness.async_run(
        lambda: workflows.trigger_event("wf-event", "selftest.ping", dedupe_key="dup-2")
    )
    t.ne("不同 dedupe_key 是新 Run", second_event["run_id"], event_run["run_id"])
    _expect_async(
        t, harness, "未监听的事件被拒绝", "trigger_not_found",
        lambda: workflows.trigger_event("wf-event", "selftest.other"),
    )

    # ---- checkpoint 恢复：从落盘位置续跑，不重放已完成节点
    checkpoint_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "c_add"},
            tool_node("c_add", "fn_add", {"x": 7, "y": 5}, next="c_echo"),
            tool_node("c_echo", "fn_echo", {"v": "=steps['c_add']['result']"}),
        ],
    }
    workflows.save_draft("wf-checkpoint", name="Checkpoint", graph=checkpoint_graph)
    workflows.publish("wf-checkpoint")
    before_calls = calls["add"]
    checkpoint_run = harness.async_run(
        lambda: workflows.start("wf-checkpoint", trace_id="trace-cp-1")
    )
    t.eq("checkpoint 首次运行成功", checkpoint_run["status"], "succeeded")
    t.eq("首跑执行一次 add", calls["add"], before_calls + 1)
    context = (checkpoint_run["checkpoint"] or {}).get("context") or {}
    workflows._set_run(
        str(checkpoint_run["run_id"]), status="running", error_code="", finished_at=0.0,
        checkpoint={"next": "c_echo", "context": context},
    )
    resumed_cp = harness.async_run(
        lambda: workflows.resume(str(checkpoint_run["run_id"]))
    )
    t.eq("checkpoint 恢复成功", resumed_cp["status"], "succeeded")
    t.eq("恢复不重放已完成节点", calls["add"], before_calls + 1)
    t.eq("恢复后继续输出", resumed_cp["output"]["result"]["echo"], 12)

    # ---- 工具授权统一走 ToolRegistry；未授权默认拒绝
    bot = db.create_bot("wfbot", 5470)
    bot_id = str(bot["id"])
    tools.register({
        "tool_id": "wf.echo", "name": "WfEcho", "permissions": [],
        "execution_target": "local",
    })
    tools.grant(bot_id, "wf.echo")
    authorized_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "toolcall"},
            {"id": "toolcall", "kind": "tool",
             "config": {"tool_id": "wf.echo", "executor_ref": "fn_echo",
                        "input": {"input": {"v": "=inputs['v']"}}}},
        ],
    }
    workflows.save_draft("wf-tool", name="ToolAuth", graph=authorized_graph)
    workflows.publish("wf-tool")
    allowed_run = harness.async_run(
        lambda: workflows.start("wf-tool", inputs={"v": "ok"}, bot_id=bot_id)
    )
    t.eq("已授权工具节点成功", allowed_run["status"], "succeeded")
    denied_run = harness.async_run(
        lambda: workflows.start("wf-tool", inputs={"v": "no"}, bot_id="bot-not-granted")
    )
    t.eq("未授权工具运行失败", denied_run["status"], "failed")
    t.eq("拒绝原因收敛为 tool_denied", denied_run["error_code"], "tool_denied")

    # ---- 运行记录与节点账
    runs = workflows.runs(workflow_id="wf-checkpoint")
    t.check("运行记录可按工作流检索", any(row["run_id"] == checkpoint_run["run_id"] for row in runs))
    t.check("运行记录状态过滤有效",
            all(row["status"] == "succeeded"
                for row in workflows.runs(workflow_id="wf-checkpoint", status="succeeded")))
    _expect_code(
        t, "未知运行状态过滤被拒绝", "status_invalid",
        lambda: workflows.runs(status="bogus"),
    )


# ------------------------------------------------------------- tool_registry


def group_tool_registry(t: Any, harness: Any) -> None:
    root = Path(tempfile.mkdtemp(dir=str(harness.root), prefix="tools-"))
    clock = _Clock()
    db = _new_db(root, "tools.db")
    conf = harness.settings()
    conf.ensure_directories()
    cipher = cipher_from_settings(conf)
    t.check("字段加密器装配成功", cipher is not None)
    tools = ToolRegistry(db, cipher=cipher, clock=clock)
    bot_a = db.create_bot("toolbota", 5471)
    bot_b = db.create_bot("toolbotb", 5472)
    bot_a_id = str(bot_a["id"])
    bot_b_id = str(bot_b["id"])

    # ---- 注册模型校验
    _expect_code(
        t, "tool_id 形状校验", "tool_id_invalid",
        lambda: tools.register({"tool_id": "Bad ID", "name": "Bad"}),
    )
    _expect_code(
        t, "风险级别校验", "risk_level_invalid",
        lambda: tools.register({"tool_id": "demo.badrisk", "name": "BadRisk", "risk_level": "extreme"}),
    )
    _expect_code(
        t, "执行目标校验", "execution_target_invalid",
        lambda: tools.register({"tool_id": "demo.badtarget", "name": "BadTarget", "execution_target": "shell"}),
    )
    _expect_code(
        t, "超时上限校验", "timeout_invalid",
        lambda: tools.register({"tool_id": "demo.badtimeout", "name": "BadTimeout", "timeout_seconds": 3601}),
    )
    spec = tools.register({
        "tool_id": "demo.echo",
        "name": "DemoEcho",
        "description": "selftest tool",
        "input_schema": {"type": "object"},
        "output_schema": {"type": "object"},
        "provider": "local",
        "execution_target": "local",
        "permissions": ["file.read", "network"],
        "timeout_seconds": 5,
        "risk_level": "low",
        "version": "1.2.3",
    })
    t.eq("注册返回统一模型", spec["tool_id"], "demo.echo")
    t.eq("保留版本号", spec["version"], "1.2.3")
    t.eq("权限排序去重", spec["permissions"], ["file.read", "network"])
    t.check("默认启用", spec["enabled"] is True)
    t.check("list 能取回", any(row["tool_id"] == "demo.echo" for row in tools.list()))

    # ---- 按 Bot 授权：默认拒绝、不得扩权
    _expect_code(
        t, "未授权 Bot 默认拒绝", "tool_not_granted",
        lambda: (tools.register({"tool_id": "demo.rate", "name": "DemoRate"}),
                 tools.authorize(bot_a_id, "demo.rate")),
    )
    _expect_code(
        t, "给未知 Bot 授权被拒", "bot_not_found",
        lambda: tools.grant("bot-missing", "demo.echo"),
    )
    _expect_code(
        t, "授权超出工具声明权限被拒", "permission_not_declared",
        lambda: tools.grant(bot_a_id, "demo.echo", permissions=["file.read", "command.exec"]),
    )
    grant = tools.grant(bot_a_id, "demo.echo", permissions=["file.read"])
    t.eq("授权按请求子集落库", grant["permissions"], ["file.read"])
    t.check("Bot B 不在 A 的授权里", tools.grant_of(bot_b_id, "demo.echo") is None)
    _expect_code(
        t, "请求未授权权限被拒", "permission_not_granted",
        lambda: tools.authorize(bot_a_id, "demo.echo", permissions=["network"]),
    )
    file_root = root / "files"
    file_root.mkdir()
    tools.set_policy(bot_a_id, file_roots=[str(file_root)])
    ok_path = str(file_root / "note.txt")
    allowed = tools.authorize(bot_a_id, "demo.echo", target=ok_path)
    t.eq("默认按授权全量放行", allowed["permissions"], ["file.read"])
    t.eq("放行结果带风险级", allowed["risk_level"], "low")

    # ---- 文件范围
    t.check("文件根内放行",
            tools.authorize(bot_a_id, "demo.echo", permissions=["file.read"], target=ok_path)["allowed"])
    _expect_code(
        t, "文件根外拒绝", "file_scope_denied",
        lambda: tools.authorize(
            bot_a_id, "demo.echo", permissions=["file.read"],
            target=str(root / "outside.txt"),
        ),
    )
    _expect_code(
        t, "缺目标路径拒绝", "file_scope_denied",
        lambda: tools.authorize(bot_a_id, "demo.echo", permissions=["file.read"]),
    )

    # ---- 域名范围
    tools.grant(bot_a_id, "demo.echo", permissions=["file.read", "network"])
    tools.set_policy(bot_a_id, file_roots=[str(file_root)], allowed_domains=["example.com"])
    t.check("白名单域名放行",
            tools.authorize(bot_a_id, "demo.echo", permissions=["network"],
                            target="api.example.com")["allowed"])
    _expect_code(
        t, "非白名单域名拒绝", "domain_scope_denied",
        lambda: tools.authorize(bot_a_id, "demo.echo", permissions=["network"], target="evil.test"),
    )

    # ---- 配额：窗口内扣减，窗口滚动后恢复
    quota = tools.grant(bot_a_id, "demo.echo",
                        permissions=["file.read"], quota={"max_calls": 2, "window_seconds": 3600})
    t.check("配额写入授权", quota["quota"]["max_calls"] == 2)
    t.eq("配额第 1 次剩余 1",
         tools.authorize(bot_a_id, "demo.echo", permissions=["file.read"],
                         target=ok_path, consume=True)["remaining"], 1)
    t.eq("配额第 2 次剩余 0",
         tools.authorize(bot_a_id, "demo.echo", permissions=["file.read"],
                         target=ok_path, consume=True)["remaining"], 0)
    _expect_code(
        t, "配额耗尽 fail closed", "quota_exceeded",
        lambda: tools.authorize(bot_a_id, "demo.echo", permissions=["file.read"],
                                target=ok_path, consume=True),
    )
    clock.advance(3601)
    t.check("配额窗口滚动后恢复",
            tools.authorize(bot_a_id, "demo.echo", permissions=["file.read"],
                            target=ok_path, consume=True)["remaining"] == 1)

    # ---- 限流：命中历史持久化，窗口过后恢复
    tools.register({"tool_id": "demo.rate", "name": "DemoRate"})
    tools.grant(bot_a_id, "demo.rate")
    tools.set_policy(bot_a_id, rate_limit={"hits": 2, "window_seconds": 60})
    tools.authorize(bot_a_id, "demo.rate", consume=True)
    tools.authorize(bot_a_id, "demo.rate", consume=True)
    _expect_code(
        t, "限流超限拒绝", "tool_rate_limited",
        lambda: tools.authorize(bot_a_id, "demo.rate", consume=True),
    )
    restarted = ToolRegistry(db, cipher=cipher, clock=clock)
    _expect_code(
        t, "新实例仍读历史命中", "tool_rate_limited",
        lambda: restarted.authorize(bot_a_id, "demo.rate", consume=True),
    )
    clock.advance(61)
    t.check("限流窗口过后恢复",
            tools.authorize(bot_a_id, "demo.rate", consume=True)["allowed"])

    # ---- 停用工具：立即拒绝；恢复后再次可用
    tools.set_enabled("demo.rate", False)
    _expect_code(
        t, "停用工具拒绝调用", "tool_disabled",
        lambda: tools.authorize(bot_a_id, "demo.rate"),
    )
    tools.set_enabled("demo.rate", True)
    t.check("重新启用后可用", tools.authorize(bot_a_id, "demo.rate")["allowed"])

    # ---- Secret Vault：AAD 绑 Bot，跨 Bot 搬行也解不开
    tools.put_secret(bot_a_id, "api_key", "s3cr3t-value", note="selftest")
    t.eq("Secret 读回明文", tools.get_secret(bot_a_id, "api_key"), "s3cr3t-value")
    with db._lock:
        raw_row = db.conn.execute(
            "SELECT ciphertext FROM bot_secrets WHERE bot_id = ? AND secret_name = 'api_key'",
            (bot_a_id,),
        ).fetchone()
    t.check("密文不含明文", "s3cr3t-value" not in str(raw_row["ciphertext"]))
    listed = tools.list_secrets(bot_a_id)
    t.eq("Secret 列表只有元数据", set(listed[0]), {"secret_name", "note", "created_at", "updated_at"})
    _expect_code(
        t, "跨 Bot 读取不存在", "secret_not_found",
        lambda: tools.get_secret(bot_b_id, "api_key"),
    )
    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO bot_secrets (bot_id, secret_name, ciphertext, note, created_at, updated_at) "
            "VALUES (?, 'copied', ?, '', ?, ?)",
            (bot_b_id, str(raw_row["ciphertext"]), clock.now, clock.now),
        )
    _expect_code(
        t, "被搬走的密文解不开（AAD 隔离）", "secret_unavailable",
        lambda: tools.get_secret(bot_b_id, "copied"),
    )
    t.eq("vault:// 引用解析", tools.resolve_secret_refs(bot_a_id, ["vault://api_key"]),
         {"api_key": "s3cr3t-value"})
    _expect_code(
        t, "非法引用形状拒绝", "secret_ref_invalid",
        lambda: tools.resolve_secret_refs(bot_a_id, ["plain://api_key"]),
    )
    t.check("删除 Secret", tools.delete_secret(bot_a_id, "api_key") is True)
    _expect_code(
        t, "删除后不再可读", "secret_not_found",
        lambda: tools.get_secret(bot_a_id, "api_key"),
    )

    # ---- 签名回执：可验、篡改必失败、无参数/凭据
    receipt = tools.signed_receipt(
        seed_b64url=_seed(), bot_id=bot_a_id, tool_id="demo.echo", task_id="task-receipt-01",
        outcome="succeeded", detail="selftest", at=clock.now,
    )
    t.check("回执验签通过", ToolRegistry.verify_receipt(receipt))
    t.check("回执只含标识与结果",
            set(receipt["claims"]) == {
                "receipt_version", "bot_id", "tool_id", "task_id",
                "outcome", "detail", "issued_at"})
    tampered = json.loads(json.dumps(receipt))
    tampered["claims"]["outcome"] = "failed"
    t.check("篡改 claims 验签失败", ToolRegistry.verify_receipt(tampered) is False)
    signature = receipt["signature"]
    flipped = ("B" if signature[0] == "A" else "A") + signature[1:]
    t.check("篡改签名验签失败",
            ToolRegistry.verify_receipt({**receipt, "signature": flipped}) is False)

    # ---- 跨 Bot 隔离：B 无授权、无策略、无 Secret
    t.eq("B 没有任何授权", tools.grants(bot_b_id), [])
    _expect_code(
        t, "B 调用 A 的工具被拒", "tool_not_granted",
        lambda: tools.authorize(bot_b_id, "demo.echo"),
    )
    t.eq("B 的策略为空", tools.policy(bot_b_id)["file_roots"], [])
    t.eq("B 的 Secret 只有被搬来的那行元数据",
         [row["secret_name"] for row in tools.list_secrets(bot_b_id)], ["copied"])


# ---------------------------------------------------------------- ops_center


def group_ops_center(t: Any, harness: Any) -> None:
    stack = harness.stack(tag="ops")
    db = stack.db
    bot = db.create_bot("opsbot", 5480)
    bot_id = str(bot["id"])
    payload_marker = "PAYLOAD-MARK-should-not-leak"
    secret_marker = "OPS-SECRET-MARK"

    submit = stack.task_runtime.submit(
        idempotency_key="ops-health-0001",
        capability="local.health",
        executor_kind="local",
        executor_ref="studio.local.health",
        payload={"input": {"marker": payload_marker}},
        bot_id=bot_id,
        trace_id="trace-ops-1",
    )
    ops_tid = str(submit["task"]["task_id"])
    harness.async_run(stack.dispatch_worker.run_once)
    t.eq("运营中心样例任务成功", stack.taskbus.get(ops_tid)["status"], "SUCCEEDED")

    stack.tools.register({
        "tool_id": "ops.demo", "name": "OpsDemo", "permissions": [],
        "execution_target": "local",
    })
    stack.tools.grant(bot_id, "ops.demo")
    stack.tools.put_secret(bot_id, "api_key", secret_marker)

    wf_graph = {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "check"},
            {"id": "check", "kind": "tool",
             "config": {"executor_kind": "local", "executor_ref": "studio.local.health",
                        "input": {"input": {}}}},
        ],
    }
    stack.workflows.save_draft("wf-ops-run", name="OpsRun", graph=wf_graph)
    stack.workflows.publish("wf-ops-run")
    wf_run = harness.async_run(
        lambda: stack.workflows.start("wf-ops-run", trace_id="trace-ops-wf")
    )
    t.eq("运营中心样例工作流成功", wf_run["status"], "succeeded")

    center = stack.ops
    t.check("OperationsCenter 已装配", isinstance(center, OperationsCenter))

    # ---- 六面板
    panels = center.panels()
    t.eq("六个面板齐全", set(panels), set(PANELS))
    t.eq("面板名单固定", set(PANELS), {
        "bot_fleet", "workflow_monitor", "task_center",
        "integration_center", "security_center", "resource_center",
    })
    _expect_raises(t, "未知面板报 KeyError", KeyError, lambda: center.panel("bogus"))

    fleet = panels["bot_fleet"]
    t.check("Bot Fleet 列出 Bot", any(row["bot_id"] == bot_id for row in fleet["bots"]))
    t.eq("Bot Fleet 统计授权", fleet["bots"][0]["tool_grants"], 1)
    t.check("隔离说明无隐式继承", "继承" in fleet["isolation"]["note"])

    monitor = panels["workflow_monitor"]
    t.check("Workflow Monitor 统计成功运行", monitor["runs_by_status"].get("succeeded", 0) >= 1)
    t.eq("Workflow Monitor 统计已发布", monitor["published_workflows"], 1)
    t.check("Workflow Monitor 列出最近运行",
            any(row["run_id"] == wf_run["run_id"] for row in monitor["recent_runs"]))

    tasks_panel = panels["task_center"]
    t.check("Task Center 列出任务",
            any(row["task_id"] == ops_tid for row in tasks_panel["recent_tasks"]))
    t.check("Task Center 运行时分桶", tasks_panel["runtime"]["jobs"].get("succeeded", 0) >= 1)
    t.eq("Task Center 工作者自述", tasks_panel["worker"]["worker_id"], stack.dispatch_worker.worker_id)

    integration = panels["integration_center"]
    hub = integration["adapters"]
    t.eq("适配器协议版本与产品版本解耦", PAP_PROTOCOL_VERSION, "pap.v1")
    t.ne("协议版本不等于产品版本", PAP_PROTOCOL_VERSION, APP_VERSION)
    t.eq("适配器面板同一协议版本", hub["protocol_version"], "pap.v1")
    t.check("四类适配器各自列状态",
            {"chat", "node", "service", "external_pap"} <= set(hub["adapters"]))
    t.eq("Node 未配置如实展示", hub["adapters"]["node"]["reachable"], "not_configured")
    t.eq("External PAP 未配置如实展示",
         hub["adapters"]["external_pap"]["reachable"], "not_configured")
    t.check("Chat 无探针不冒充在线",
            hub["adapters"]["chat"]["reachable"] == "unknown")
    enabled_kinds = set(integration["executors"]["enabled_executors"])
    # builtin_starter 是开箱即用的内置本地执行器（零外部模型/CLI），同属「仅本地」。
    t.check("默认启用仅本地执行器",
            enabled_kinds == {"local", "provider", "mcp", "plugin", "builtin_starter"},
            str(enabled_kinds))
    t.eq("远端节点执行器默认停用",
         integration["executors"]["executors"]["remote_node"]["enabled"], False)
    t.eq("远端服务执行器默认停用",
         integration["executors"]["executors"]["external_service"]["enabled"], False)
    t.check("远端执行器声明不支持取消", RemoteNodeExecutor.supports_cancel is False)

    security = panels["security_center"]
    t.check("Security Center 审批分桶", isinstance(security["approvals"], Mapping))
    t.eq("Security Center 统计工具授权", security["tool_grants"], 1)
    t.eq("Security Center 统计 Secret", security["secrets"], 1)
    t.check("审计说明零明文", "无令牌" in security["note"])

    resources = panels["resource_center"]
    t.check("Resource Center 作业分桶", resources["jobs_by_status"].get("succeeded", 0) >= 1)
    t.eq("Resource Center 统计工作流运行", resources["workflow_runs"], 1)
    t.check("Resource Center 统计运行节点", resources["workflow_run_nodes"] >= 1)
    t.eq("Resource Center 统计工具", resources["tools_registered"], 1)
    t.check("Resource Center 统计限流命中表存在", isinstance(resources["rate_hits"], int))

    blob = json.dumps(panels, ensure_ascii=False)
    t.check("面板不泄露请求正文", payload_marker not in blob)
    t.check("面板不泄露 Secret 明文", secret_marker not in blob)
    t.check("面板不泄露管理令牌", "self-test-token" not in blob)

    # ---- trace 串联：任务/作业/事件/工作流/节点
    trace = center.trace(task_id=ops_tid)
    t.check("trace 带回任务", any(row["task_id"] == ops_tid for row in trace["tasks"]))
    t.eq("trace 带回 1 个作业", len(trace["jobs"]), 1)
    t.check("trace 带回派发事件", len(trace["events"]) >= 2)
    t.check("trace 时间线非空", len(trace["timeline"]) >= 3)
    t.check("trace 不含请求正文", payload_marker not in json.dumps(trace, ensure_ascii=False))
    by_trace = center.trace(trace_id="trace-ops-1")
    t.check("trace_id 检索到作业", len(by_trace["jobs"]) == 1)
    limited = center.trace(trace_id="trace-ops-1", limit=1)
    t.check("trace limit 生效", len(limited["jobs"]) <= 1)
    empty = center.trace()
    t.eq("无标识符返回空时间线", empty["timeline"], [])

    wf_trace = center.trace(trace_id="trace-ops-wf")
    t.eq("工作流 trace 命中运行", len(wf_trace["runs"]), 1)
    t.check("工作流 trace 命中节点", len(wf_trace["nodes"]) >= 1)
    kinds = {row["kind"] for row in wf_trace["timeline"]}
    t.check("时间线含工作流与节点", {"workflow_run", "workflow_node"} <= kinds)

    # ---- 适配器探测/开关：失败只记状态，不影响本地执行
    probe_node = harness.async_run(center.probe_adapter, "node")
    t.eq("未配置适配器探测如实返回", probe_node["reachable"], "not_configured")
    toggled = center.toggle_adapter("chat", False)
    t.check("开关落 enabled=False", toggled["enabled"] is False)
    t.eq("停用后 reachable=skipped", toggled["reachable"], "skipped")
    center.toggle_adapter("chat", True)
    t.check("重新启用恢复", center.toggle_adapter("chat", True)["enabled"] is True)
    t.check("适配器开关落审计",
            any(row["action"] == "adapter.toggle" for row in db.list_admin_audit(limit=100)))
    _expect_raises(
        t, "未知适配器探测报 KeyError", KeyError,
        lambda: harness.async_run(center.probe_adapter, "ghost"),
    )

    # 独立假适配器：探测成功/失败/超时互不影响
    async def ok_probe() -> Mapping[str, Any]:
        return {"reachable": "ok", "detail": "fake reachable"}

    async def bad_probe() -> Mapping[str, Any]:
        raise RuntimeError("probe boom")

    async def slow_probe() -> Mapping[str, Any]:
        await asyncio.sleep(0.2)
        return {"reachable": "ok"}

    class _FakeA(PlatformAdapter):
        name = "fake_a"

    class _FakeB(PlatformAdapter):
        name = "fake_b"

    class _FakeC(PlatformAdapter):
        name = "fake_c"

    fake_hub = AdapterHub()
    fake_hub.register(_FakeA(enabled=True, configured=True, probe_fn=ok_probe, clock=clock_now))
    fake_hub.register(_FakeB(enabled=True, configured=True, probe_fn=bad_probe, clock=clock_now))
    fake_hub.register(_FakeC(enabled=True, configured=True, probe_fn=slow_probe,
                             probe_timeout=0.05, clock=clock_now))
    fake_center = OperationsCenter(SimpleNamespace(db=db, adapters=fake_hub))
    ok_result = harness.async_run(fake_center.probe_adapter, "fake_a")
    t.eq("假适配器探测成功", ok_result["reachable"], "ok")
    bad_result = harness.async_run(fake_center.probe_adapter, "fake_b")
    t.eq("探测异常收敛为 failed", bad_result["reachable"], "failed")
    t.check("探测异常只记类型名", "RuntimeError" in bad_result["last_error"])
    slow_result = harness.async_run(fake_center.probe_adapter, "fake_c")
    t.eq("探测超时收敛为 failed", slow_result["reachable"], "failed")
    t.eq("超时原因", slow_result["last_error"], "probe_timeout")
    fake_center.toggle_adapter("fake_a", False)
    t.check("停用 A 不影响 B", fake_hub.status()["adapters"]["fake_b"]["enabled"] is True)
    t.eq("停用 A 后 A skipped",
         fake_hub.status()["adapters"]["fake_a"]["reachable"], "skipped")
    _expect_raises(
        t, "假适配器开关未知名称报错", KeyError,
        lambda: fake_center.toggle_adapter("ghost", True),
    )

    # 探测失败 + 适配器未配置，本地执行照常
    second = stack.task_runtime.submit(
        idempotency_key="ops-health-0002",
        capability="local.health",
        executor_kind="local",
        executor_ref="studio.local.health",
        payload={},
        bot_id=bot_id,
    )
    harness.async_run(stack.dispatch_worker.run_once)
    t.eq("适配器失败不阻塞本地执行",
         stack.taskbus.get(str(second["task"]["task_id"]))["status"], "SUCCEEDED")

    # ---- HTTP 路由：页面公开、API 需管理员令牌
    client, _built = harness.client(stack)
    page = client.get("/ops")
    t.eq("运营中心页面可访问", page.status_code, 200)
    t.contains("页面标题正确", page.text, "Operations Center")
    t.eq("未带令牌访问面板被拒", client.get("/api/admin/ops/panels").status_code, 401)
    with_token = client.get("/api/admin/ops/panels", headers=harness.auth())
    t.eq("管理员令牌访问面板成功", with_token.status_code, 200)
    body = with_token.json()
    t.check("API 返回六面板", set(body["panels"]) == set(PANELS))
    t.eq("单面板查询未知名字 404",
         client.get("/api/admin/ops/panels?panel=bogus", headers=harness.auth()).status_code, 404)
    adapters_api = client.get("/api/admin/ops/adapters", headers=harness.auth())
    t.eq("适配器 API 可访问", adapters_api.status_code, 200)
    t.eq("适配器 API 协议版本", adapters_api.json()["hub"]["protocol_version"], "pap.v1")
    t.eq("trace 缺标识符 400",
         client.get("/api/admin/ops/trace", headers=harness.auth()).status_code, 400)
    trace_api = client.get(
        f"/api/admin/ops/trace?task_id={ops_tid}", headers=harness.auth()
    )
    t.eq("trace API 可查询", trace_api.status_code, 200)
    t.check("trace API 带回任务",
            trace_api.json()["trace"]["tasks"][0]["task_id"] == ops_tid)
    probe_api = client.post(
        "/api/admin/ops/adapters/probe", json={"name": "node"}, headers=harness.auth()
    )
    t.eq("探测 API 可访问", probe_api.status_code, 200)
    t.eq("探测 API 返回真实状态", probe_api.json()["result"]["reachable"], "not_configured")
    t.eq("未知适配器探测 404",
         client.post("/api/admin/ops/adapters/probe", json={"name": "ghost"},
                     headers=harness.auth()).status_code, 404)
    toggle_api = client.post(
        "/api/admin/ops/adapters/toggle",
        json={"name": "chat", "enabled": False}, headers=harness.auth(),
    )
    t.eq("开关 API 可访问", toggle_api.status_code, 200)
    t.check("开关 API 生效", toggle_api.json()["adapter"]["enabled"] is False)
    client.post(
        "/api/admin/ops/adapters/toggle",
        json={"name": "chat", "enabled": True}, headers=harness.auth(),
    )
    t.eq("未知适配器开关 404",
         client.post("/api/admin/ops/adapters/toggle", json={"name": "ghost"},
                     headers=harness.auth()).status_code, 404)


def clock_now() -> float:
    return time.time()


GROUPS = {
    "platform_runtime": group_platform_runtime,
    "workflow_engine_v2": group_workflow_engine_v2,
    "tool_registry": group_tool_registry,
    "ops_center": group_ops_center,
}


__all__ = ("GROUPS",)
