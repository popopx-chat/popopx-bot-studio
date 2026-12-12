"""TaskRuntime + TaskDispatchWorker：统一权威任务状态与真实派发消费者。

所有本地 Agent 执行都必须经过这里：创建/审批走 ``TaskOrchestrator``（16 态），
派发作业落在 ``dispatch_jobs``（带租约、心跳、退避、最大次数与死信），由
``TaskDispatchWorker`` 消费。HTTP/PAP 发送成功不等于 ``running``：只有执行器
``start()`` 返回句柄并且任务跃迁到 ``ACCEPTED``/``RUNNING`` 才算真正开始。
执行失败只有「未接收之前」可重试；一旦进入 ``RUNNING``，失败就是终态，避免
同一任务在被远端执行后再次派发。
"""

from __future__ import annotations

import asyncio
import json
import secrets
import time
from typing import Any, Dict, Iterable, List, Mapping, Optional

from . import admin_audit
from .database import Database
from .executors import (
    CancelReceipt,
    ExecutionHandle,
    ExecutionRequest,
    ExecutionResult,
    ExecutorError,
    ExecutorRegistry,
)
from .task_lifecycle import ApprovalError, TaskError, TaskOrchestrator

JOB_STATUSES = (
    "pending", "leased", "accepted", "running", "succeeded", "failed", "cancelled", "dead",
)
JOB_TERMINAL = ("succeeded", "failed", "cancelled", "dead")
JOB_MAX_ATTEMPTS = 5
LEASE_SECONDS = 30.0
_OUTPUT_LIMIT = 262_144


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _json_load(text: Any, default: Any) -> Any:
    try:
        value = json.loads(str(text or ""))
    except (TypeError, ValueError):
        return default
    return value if isinstance(value, (dict, list)) else default


def _clip(value: Any) -> Dict[str, Any]:
    try:
        text = _json_dump(value)
    except (TypeError, ValueError):
        return {"truncated": True, "detail": "output_not_serializable"}
    if len(text.encode("utf-8")) > _OUTPUT_LIMIT:
        return {"truncated": True, "bytes": len(text.encode("utf-8"))}
    return dict(value) if isinstance(value, Mapping) else {"result": value}


class TaskRuntimeError(RuntimeError):
    def __init__(self, code: str, detail: str = "", status_code: int = 409) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


def _job_from_row(row: Any) -> Dict[str, Any]:
    record = dict(row)
    record["payload"] = _json_load(record.pop("payload_json", "{}"), {})
    record["cancel_requested"] = bool(record.get("cancel_requested"))
    return record


class TaskRuntime:
    """唯一派发入口；审批、状态机与作业表在这里对齐。"""

    def __init__(
        self,
        db: Database,
        *,
        taskbus: TaskOrchestrator,
        executors: ExecutorRegistry,
        clock: Optional[Any] = None,
        default_timeout: float = 120.0,
    ) -> None:
        self.db = db
        self.taskbus = taskbus
        self.executors = executors
        self._clock = clock or time.time
        self.default_timeout = max(1.0, float(default_timeout))
        self.executors.initialize_all()

    # ------------------------------------------------------------- 读取
    def get(self, task_id: str) -> Dict[str, Any]:
        return self.taskbus.get(task_id)

    def job(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM dispatch_jobs WHERE task_id = ?", (str(task_id),)
            ).fetchone()
        return _job_from_row(row) if row is not None else None

    def jobs(self, *, status: str = "", limit: int = 50) -> List[Dict[str, Any]]:
        capped = max(1, min(int(limit), 200))
        with self.db._lock:
            if status:
                if status not in JOB_STATUSES:
                    raise TaskRuntimeError("job_status_invalid", f"未知作业状态 {status!r}", 400)
                rows = self.db.conn.execute(
                    "SELECT * FROM dispatch_jobs WHERE status = ? "
                    "ORDER BY updated_at DESC LIMIT ?",
                    (status, capped),
                ).fetchall()
            else:
                rows = self.db.conn.execute(
                    "SELECT * FROM dispatch_jobs ORDER BY updated_at DESC LIMIT ?", (capped,)
                ).fetchall()
        return [_job_from_row(row) for row in rows]

    def dead_letters(self, limit: int = 50) -> List[Dict[str, Any]]:
        return self.jobs(status="dead", limit=limit)

    def stats(self) -> Dict[str, Any]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT status, COUNT(*) AS count FROM dispatch_jobs GROUP BY status"
            ).fetchall()
        counts = {status: 0 for status in JOB_STATUSES}
        for row in rows:
            counts[str(row["status"])] = int(row["count"])
        return {
            "jobs": counts,
            "executors": self.executors.status(),
            "enabled_executors": self.executors.kinds(),
        }

    def _event(self, job: Mapping[str, Any], event: str, *, detail: str = "", actor: str = "") -> None:
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO dispatch_events (job_id, task_id, event, detail, actor, ts) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    str(job.get("job_id") or ""), str(job.get("task_id") or ""),
                    str(event)[:64], str(detail)[:200], str(actor)[:64], float(self._clock()),
                ),
            )

    def events(self, job_id: str, *, limit: int = 100) -> List[Dict[str, Any]]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT * FROM dispatch_events WHERE job_id = ? ORDER BY id LIMIT ?",
                (str(job_id), max(1, min(int(limit), 500))),
            ).fetchall()
        return [dict(row) for row in rows]

    # ------------------------------------------------------------- 提交
    def submit(
        self,
        *,
        idempotency_key: str,
        capability: str,
        executor_kind: str,
        executor_ref: str = "",
        payload: Optional[Mapping[str, Any]] = None,
        bot_id: str = "",
        approval_required: bool = False,
        owner_identity: str = "",
        target: str = "",
        timeout_seconds: Optional[float] = None,
        max_attempts: int = JOB_MAX_ATTEMPTS,
        priority: int = 100,
        trace_id: str = "",
        correlation_id: str = "",
        task_id: Optional[str] = None,
        actor: str = "",
    ) -> Dict[str, Any]:
        """创建任务并（在无需审批时）入队一个派发作业。"""
        body = dict(payload or {})
        meta = {
            "executor_kind": str(executor_kind),
            "executor_ref": str(executor_ref),
            "bot_id": str(bot_id),
            "timeout_seconds": float(timeout_seconds or self.default_timeout),
            "max_attempts": int(max_attempts),
            "priority": int(priority),
            "trace_id": str(trace_id),
        }
        request_doc = {"payload": body, "_dispatch": meta}
        request = ExecutionRequest(
            task_id=str(task_id or ""),
            bot_id=str(bot_id),
            executor_ref=str(executor_ref),
            payload=body,
            timeout_seconds=float(timeout_seconds or self.default_timeout),
            trace_id=str(trace_id),
            correlation_id=str(correlation_id or bot_id),
        )
        created = self.taskbus.create(
            idempotency_key=str(idempotency_key),
            channel="internal",
            capability=str(capability),
            request=request_doc,
            owner_identity=str(owner_identity),
            target=str(target or executor_ref),
            approval_required=bool(approval_required),
            expires_in=0.0,
            task_id=task_id,
            actor=actor,
        )
        task = created["task"]
        tid = str(task["task_id"])
        if created.get("duplicate"):
            return {"task": self.get(tid), "job": self.job(tid), "duplicate": True}
        request.task_id = tid
        try:
            executor = self.executors.get(str(executor_kind))
        except ExecutorError as exc:
            self.taskbus.transition(tid, "VALIDATING", actor=actor)
            self.taskbus.transition(
                tid, "REJECTED", actor=actor, error_code=exc.code, detail=exc.detail
            )
            raise TaskRuntimeError(exc.code, exc.detail, 400) from None
        self.taskbus.transition(tid, "VALIDATING", actor=actor)
        try:
            executor.validate(request)
        except ExecutorError as exc:
            self.taskbus.transition(
                tid, "REJECTED", actor=actor, error_code=exc.code, detail=exc.detail
            )
            raise TaskRuntimeError(exc.code, exc.detail, 400) from None
        if approval_required:
            self.taskbus.transition(tid, "PENDING_APPROVAL", actor=actor)
            self._audit("task_runtime.submit", task, detail="approval_required")
            return {"task": self.get(tid), "job": None, "duplicate": False}
        self.taskbus.transition(tid, "QUEUED", actor=actor)
        job = self._insert_job(
            task=tid,
            executor_kind=str(executor_kind),
            executor_ref=str(executor_ref),
            payload=body,
            bot_id=str(bot_id),
            timeout_seconds=request.timeout_seconds,
            max_attempts=max_attempts,
            priority=priority,
            trace_id=str(trace_id),
            correlation_id=str(correlation_id or tid),
        )
        self._audit("task_runtime.submit", self.get(tid), detail=str(job["job_id"]))
        return {"task": self.get(tid), "job": job, "duplicate": False}

    def approve(
        self,
        task_id: str,
        *,
        approver_identity: str,
        ttl_seconds: float = 900.0,
        actor: str = "",
    ) -> Dict[str, Any]:
        """Ed25519 审批后立即消费一次并派发；审批不跨执行复用。"""
        outcome = self.taskbus.approve(
            task_id,
            approver_identity=approver_identity,
            ttl_seconds=ttl_seconds,
            one_time=True,
            actor=actor,
        )
        task = outcome["task"]
        if outcome.get("duplicate") and self.job(task_id) is not None:
            return {"task": self.get(task_id), "job": self.job(task_id), "duplicate": True}
        job = self._enqueue_approved(task, actor=actor)
        return {"task": self.get(task_id), "job": job, "duplicate": False}

    def _enqueue_approved(self, task: Mapping[str, Any], *, actor: str = "") -> Dict[str, Any]:
        tid = str(task["task_id"])
        if str(task["status"]) != "APPROVED":
            raise TaskRuntimeError("not_approved", f"当前 {task['status']}，需先审批", 409)
        request_doc = _json_load(task.get("request_json", "{}"), {})
        body = request_doc.get("payload") if isinstance(request_doc.get("payload"), Mapping) else {}
        meta = request_doc.get("_dispatch") if isinstance(request_doc.get("_dispatch"), Mapping) else {}
        kind = str(meta.get("executor_kind") or "local")
        try:
            executor = self.executors.get(kind)
            executor.validate(ExecutionRequest(
                task_id=tid,
                bot_id=str(meta.get("bot_id") or ""),
                executor_ref=str(meta.get("executor_ref") or ""),
                payload=body,
                timeout_seconds=float(meta.get("timeout_seconds") or self.default_timeout),
            ))
        except ExecutorError as exc:
            raise TaskRuntimeError(exc.code, exc.detail, 409) from None
        with self.db.transaction() as conn:
            fresh = self.taskbus._require(conn, tid)
            targets = [str(fresh.get("target") or "")] if str(fresh.get("target") or "") else []
            try:
                # 这里只做执行前复核（绑定/范围/有效期）；一次性审批的真正消费
                # 落在不可回退的 DISPATCHING 跃迁，避免同一个审批被消费两次。
                self.taskbus.approvals.authorize(
                    fresh, targets=targets, consume=False, conn=conn
                )
            except ApprovalError as exc:
                raise TaskRuntimeError(exc.code, exc.detail, exc.status_code) from None
            if fresh["status"] != "APPROVED":
                raise TaskRuntimeError("unexpected_status", str(fresh["status"]), 409)
            self.taskbus._transition_locked(conn, fresh, "QUEUED", actor=actor)
        job = self._insert_job(
            task=tid,
            executor_kind=kind,
            executor_ref=str(meta.get("executor_ref") or ""),
            payload=body,
            bot_id=str(meta.get("bot_id") or ""),
            timeout_seconds=float(meta.get("timeout_seconds") or self.default_timeout),
            max_attempts=int(meta.get("max_attempts") or JOB_MAX_ATTEMPTS),
            priority=int(meta.get("priority") or 100),
            trace_id=str(meta.get("trace_id") or ""),
            correlation_id=tid,
        )
        self._audit("task_runtime.approved", self.get(tid), detail=str(job["job_id"]))
        return job

    def _insert_job(
        self,
        *,
        task: str,
        executor_kind: str,
        executor_ref: str,
        payload: Mapping[str, Any],
        bot_id: str,
        timeout_seconds: float,
        max_attempts: int,
        priority: int,
        trace_id: str,
        correlation_id: str,
    ) -> Dict[str, Any]:
        moment = float(self._clock())
        job_id = "job-" + secrets.token_hex(10)
        try:
            with self.db.transaction() as conn:
                conn.execute(
                    "INSERT INTO dispatch_jobs (job_id, task_id, executor_kind, executor_ref, "
                    "payload_json, status, priority, attempts, max_attempts, next_attempt_at, "
                    "timeout_seconds, trace_id, correlation_id, bot_id, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, 'pending', ?, 0, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        job_id, str(task), str(executor_kind), str(executor_ref)[:128],
                        _json_dump(payload), int(priority),
                        max(1, min(int(max_attempts), 20)), moment,
                        max(1.0, float(timeout_seconds)), str(trace_id)[:64],
                        str(correlation_id)[:128], str(bot_id)[:128], moment, moment,
                    ),
                )
        except Exception:
            try:
                self.taskbus.transition(
                    str(task), "FAILED", error_code="enqueue_failed",
                    detail="dispatch job could not be persisted",
                )
            except TaskError:
                pass
            raise
        self._event({"job_id": job_id, "task_id": task}, "job.created")
        return self.job(str(task)) or {}

    # ------------------------------------------------------------- 取消
    async def cancel(self, task_id: str, *, actor: str = "", reason: str = "") -> Dict[str, Any]:
        """真实取消：下游收信号、执行器取消并返回回执，确认后才落 CANCELLED。

        执行器自报 ``supports_cancel=False`` 时（PAP node / suite 协议没有取消
        方法），不把任务推进 ``CANCEL_REQUESTED``——否则会留下永远等不到确认
        的中间态；改为保持原状态并如实返回不支持的回执。
        """
        task = self.get(task_id)
        job = self.job(task_id)
        if str(task["status"]) in ("CANCELLED", "SUCCEEDED", "FAILED", "EXPIRED", "REVOKED", "REJECTED"):
            return {"task": task, "job": job, "duplicate": True, "cancel": None}
        if job is not None and str(job["status"]) not in ("pending", "leased", "dead", "failed", "succeeded"):
            executor = self.executors.get(str(job["executor_kind"]))
            if not bool(getattr(executor, "supports_cancel", True)):
                handle = ExecutionHandle(
                    handle_ref=str(job.get("handle_ref") or ""),
                    task_id=task_id,
                    executor_kind=str(job["executor_kind"]),
                    accepted_at=float(job.get("accepted_at") or 0.0),
                )
                receipt = await executor.cancel(handle)
                self._event(job, "job.cancel_unsupported", detail=str(receipt.to_body())[:200])
                return {"task": self.get(task_id), "job": self.job(task_id),
                        "duplicate": False, "cancel": receipt.to_body()}
        self.taskbus.cancel(task_id, actor=actor, reason=reason)
        if job is None:
            confirmed = self.taskbus.confirm_cancel(task_id, actor=actor)
            return {"task": confirmed["task"], "job": None, "cancel": {"confirmed": True}}
        if str(job["status"]) in ("pending", "leased", "dead", "failed", "succeeded"):
            self._set_job(job["job_id"], status="cancelled", cancel_requested=1,
                          cancel_receipt="cancelled_before_start", finished_at=self._clock())
            self._event(job, "job.cancelled", detail="before_start")
            confirmed = self.taskbus.confirm_cancel(
                task_id, actor=actor, result={"cancel": "cancelled_before_start"}
            )
            return {"task": confirmed["task"], "job": self.job(task_id),
                    "cancel": {"supported": True, "confirmed": True}}
        executor = self.executors.get(str(job["executor_kind"]))
        handle = ExecutionHandle(
            handle_ref=str(job.get("handle_ref") or ""),
            task_id=task_id,
            executor_kind=str(job["executor_kind"]),
            accepted_at=float(job.get("accepted_at") or 0.0),
        )
        receipt = await executor.cancel(handle)
        self._set_job(
            job["job_id"], cancel_requested=1,
            cancel_receipt=_json_dump(receipt.to_body()),
            status="cancelled" if receipt.confirmed else str(job["status"]),
            finished_at=self._clock() if receipt.confirmed else 0.0,
        )
        self._event(job, "job.cancel", detail=str(receipt.to_body())[:200])
        if receipt.confirmed:
            confirmed = self.taskbus.confirm_cancel(
                task_id, actor=actor, result={"cancel": receipt.to_body()}
            )
            return {"task": confirmed["task"], "job": self.job(task_id),
                    "cancel": receipt.to_body()}
        return {"task": self.get(task_id), "job": self.job(task_id),
                "cancel": receipt.to_body()}

    # ------------------------------------------------------------- 作业表
    def _set_job(self, job_id: str, **fields: Any) -> None:
        allowed = {
            "status", "attempts", "lease_owner", "lease_expires_at", "heartbeat_at",
            "next_attempt_at", "cancel_requested", "cancel_receipt", "handle_ref",
            "last_error", "accepted_at", "started_at", "finished_at", "dead_at", "payload_json",
            "executor_kind", "executor_ref",
        }
        updates = {key: value for key, value in fields.items() if key in allowed}
        if not updates:
            return
        updates["updated_at"] = float(self._clock())
        columns = ", ".join(f"{key} = ?" for key in updates)
        with self.db.transaction() as conn:
            conn.execute(
                f"UPDATE dispatch_jobs SET {columns} WHERE job_id = ?",
                (*updates.values(), str(job_id)),
            )

    def _audit(self, action: str, task: Mapping[str, Any], *, detail: str = "") -> None:
        admin_audit.record(
            self.db, action, bot_id=str(task.get("bot_id") or ""),
            target=str(task.get("task_id") or ""), detail=str(detail)[:128],
        )


class TaskDispatchWorker:
    """租约 + 心跳 + 指数退避 + 死信的任务派发消费者。"""

    def __init__(
        self,
        runtime: TaskRuntime,
        *,
        worker_id: str = "",
        lease_seconds: float = LEASE_SECONDS,
        batch_size: int = 4,
        poll_interval: float = 0.25,
    ) -> None:
        self.runtime = runtime
        self.db: Database = runtime.db
        self.worker_id = worker_id or "worker-" + secrets.token_hex(4)
        self.lease_seconds = max(2.0, float(lease_seconds))
        self.batch_size = max(1, min(int(batch_size), 16))
        self.poll_interval = max(0.05, float(poll_interval))
        self._loop_task: Optional[asyncio.Task] = None
        self._stopping = asyncio.Event()
        self._draining = False
        self._drain_result: Dict[str, Any] = {}
        self._active_jobs: set[str] = set()
        self.processed = 0
        self.failed = 0

    # ------------------------------------------------------------- loop
    async def start(self) -> None:
        if self._loop_task is not None and not self._loop_task.done():
            return
        self._stopping = asyncio.Event()
        self._loop_task = asyncio.get_running_loop().create_task(self._loop())

    async def stop(self) -> None:
        self._stopping.set()
        task = self._loop_task
        self._loop_task = None
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass

    # ------------------------------------------------------------- drain
    def _active_lease_count(self) -> int:
        try:
            with self.db.transaction() as conn:
                row = conn.execute(
                    "SELECT COUNT(*) AS total FROM dispatch_jobs "
                    "WHERE status IN ('leased','accepted','running')"
                ).fetchone()
            return int(row["total"] if row is not None else 0)
        except Exception:  # noqa: BLE001 - 排空探测不能因 DB 异常卡死
            return len(self._active_jobs)

    async def enter_drain_mode(self, *, timeout: float = 30.0) -> Dict[str, Any]:
        """停止认领新作业并等待活跃租约收尾；超时只审计，不强杀执行。"""
        limit = max(0.0, float(timeout))
        loop = asyncio.get_running_loop()
        started = loop.time()
        self._draining = True
        try:
            self.recover()
        except Exception:  # noqa: BLE001 - 过期租约回收失败不阻断排空观测
            pass
        deadline = started + limit
        while True:
            active = max(len(self._active_jobs), self._active_lease_count())
            if active == 0 or loop.time() >= deadline:
                break
            await asyncio.sleep(0.05)
        active = max(len(self._active_jobs), self._active_lease_count())
        waited = max(0.0, loop.time() - started)
        result: Dict[str, Any] = {
            "draining": True,
            "drained": active == 0,
            "active": active,
            "waited_seconds": round(waited, 3),
            "timeout_seconds": limit,
            "timed_out": active > 0,
        }
        if active > 0:
            admin_audit.record(
                self.db,
                "self_update.drain_timeout",
                target=self.worker_id,
                detail=f"active={active} waited={waited:.1f}s timeout={limit:.0f}s",
                actor="",
            )
        self._drain_result = dict(result)
        return result

    def resume_claims(self) -> Dict[str, Any]:
        self._draining = False
        self._drain_result = {"draining": False, "resumed_at": time.time()}
        return dict(self._drain_result)

    def drain_status(self) -> Dict[str, Any]:
        result = dict(self._drain_result)
        result.setdefault("draining", self._draining)
        result.setdefault("active", max(len(self._active_jobs), self._active_lease_count()))
        return result

    async def _loop(self) -> None:
        while not self._stopping.is_set():
            try:
                outcome = await self.run_once()
            except Exception:  # noqa: BLE001 - 轮询异常不能杀死循环
                outcome = {"claimed": 0}
            delay = self.poll_interval if outcome.get("claimed") else min(2.0, self.poll_interval * 4)
            try:
                await asyncio.wait_for(self._stopping.wait(), timeout=delay)
            except asyncio.TimeoutError:
                continue

    # ------------------------------------------------------------- 单轮
    async def run_once(self, *, now: Optional[float] = None) -> Dict[str, Any]:
        moment = float(now if now is not None else self.runtime._clock())
        recovered = self.recover(now=moment)
        claimed = self._claim(now=moment)
        results = []
        for row in claimed:
            results.append(await self._process(row))
        return {
            "worker_id": self.worker_id,
            "recovered": recovered,
            "claimed": len(claimed),
            "results": results,
        }

    def _claim(self, *, now: float) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        dead_tasks: List[str] = []
        if self._draining:
            return rows
        with self.db.transaction() as conn:
            due = conn.execute(
                "SELECT * FROM dispatch_jobs WHERE status = 'pending' AND next_attempt_at <= ? "
                "ORDER BY priority, created_at LIMIT ?",
                (now, self.batch_size),
            ).fetchall()
            for row in due:
                attempts = int(row["attempts"]) + 1
                if attempts > int(row["max_attempts"]):
                    conn.execute(
                        "UPDATE dispatch_jobs SET status = 'dead', dead_at = ?, updated_at = ?, "
                        "last_error = 'max_attempts_exceeded' WHERE job_id = ?",
                        (now, now, str(row["job_id"])),
                    )
                    dead_tasks.append(str(row["task_id"]))
                    continue
                cursor = conn.execute(
                    "UPDATE dispatch_jobs SET status = 'leased', attempts = ?, lease_owner = ?, "
                    "lease_expires_at = ?, heartbeat_at = ?, updated_at = ? "
                    "WHERE job_id = ? AND status = 'pending'",
                    (
                        attempts, self.worker_id, now + self.lease_seconds, now, now,
                        str(row["job_id"]),
                    ),
                )
                if cursor.rowcount:
                    fresh = conn.execute(
                        "SELECT * FROM dispatch_jobs WHERE job_id = ?", (str(row["job_id"]),)
                    ).fetchone()
                    if fresh is not None:
                        rows.append(_job_from_row(fresh))
        for row in rows:
            self.runtime._event(row, "job.claimed", actor=self.worker_id)
        for task_id in dead_tasks:
            self._fail_task(task_id, "max_attempts_exceeded", "派发次数已达上限")
        return rows

    def recover(self, *, now: Optional[float] = None) -> Dict[str, int]:
        """租约回收：未接收的作业回到 pending；已接收的进程内执行按丢失处理。"""
        moment = float(now if now is not None else self.runtime._clock())
        requeued = 0
        lost = 0
        dead = 0
        active_rows: List[Dict[str, Any]] = []
        dead_tasks: List[str] = []
        with self.db.transaction() as conn:
            leased = conn.execute(
                "SELECT * FROM dispatch_jobs WHERE status = 'leased' AND lease_expires_at <= ?",
                (moment,),
            ).fetchall()
            for row in leased:
                if int(row["attempts"]) >= int(row["max_attempts"]):
                    conn.execute(
                        "UPDATE dispatch_jobs SET status = 'dead', dead_at = ?, updated_at = ?, "
                        "last_error = 'lease_expired_max_attempts' WHERE job_id = ?",
                        (moment, moment, str(row["job_id"])),
                    )
                    dead_tasks.append(str(row["task_id"]))
                    dead += 1
                    continue
                backoff = min(300.0, float(2 ** min(int(row["attempts"]), 9)))
                conn.execute(
                    "UPDATE dispatch_jobs SET status = 'pending', lease_owner = '', "
                    "lease_expires_at = 0, next_attempt_at = ?, updated_at = ?, "
                    "last_error = 'lease_expired' WHERE job_id = ?",
                    (moment + backoff, moment, str(row["job_id"])),
                )
                requeued += 1
            active = conn.execute(
                "SELECT * FROM dispatch_jobs WHERE status IN ('accepted','running') "
                "AND lease_expires_at <= ?",
                (moment,),
            ).fetchall()
            active_rows = [_job_from_row(row) for row in active]
            for row in active:
                conn.execute(
                    "UPDATE dispatch_jobs SET status = 'failed', finished_at = ?, updated_at = ?, "
                    "last_error = 'executor_lost' WHERE job_id = ?",
                    (moment, moment, str(row["job_id"])),
                )
                lost += 1
        for row in active_rows:
            self.runtime._event(row, "job.recovered", detail="executor_lost")
            self._fail_task(str(row["task_id"]), "executor_lost", "执行进程重启，执行器句柄已丢失")
        for task_id in dead_tasks:
            self._fail_task(task_id, "max_attempts_exceeded", "派发次数已达上限")
        return {"requeued": requeued, "lost": lost, "dead": dead}

    def _fail_task(self, task_id: str, code: str, detail: str) -> None:
        try:
            task = self.runtime.get(task_id)
        except TaskError:
            return
        status = str(task["status"])
        try:
            if status == "CANCEL_REQUESTED":
                self.runtime.taskbus.confirm_cancel(
                    task_id, result={"cancel": {"supported": True, "confirmed": False,
                                                "detail": code}}
                )
            elif status in ("DISPATCHING", "ACCEPTED", "RUNNING"):
                self.runtime.taskbus.record_callback(
                    task_id, channel="internal",
                    dedupe_id=f"worker:recover:{code}:{int(float(self.runtime._clock()))}",
                    outcome="failed", error_code=code, detail=detail,
                )
        except TaskError:
            pass

    # ------------------------------------------------------------- 执行
    async def _process(self, row: Dict[str, Any]) -> Dict[str, Any]:
        job_id = str(row["job_id"])
        task_id = str(row["task_id"])
        self._active_jobs.add(job_id)
        heartbeat = asyncio.get_running_loop().create_task(self._heartbeat(job_id))
        try:
            try:
                task = self.runtime.get(task_id)
            except TaskError as exc:
                self._finish(job_id, "failed", error=exc.code)
                return {"job_id": job_id, "task_id": task_id, "status": "failed"}
            if str(task["status"]) in ("CANCEL_REQUESTED", "CANCELLED"):
                self._finish(job_id, "cancelled", error="cancelled_before_dispatch")
                try:
                    self.runtime.taskbus.confirm_cancel(
                        task_id, result={"cancel": {"supported": True, "confirmed": True,
                                                    "detail": "cancelled_before_dispatch"}}
                    )
                except TaskError:
                    pass
                return {"job_id": job_id, "task_id": task_id, "status": "cancelled"}
            if str(task["status"]) == "QUEUED":
                # 审批范围在建单时按任务目标绑定；派发跃迁的授权复核必须用同一目标。
                bound = str(task.get("target") or row.get("executor_ref") or "")
                targets = [bound] if bound else None
                self.runtime.taskbus.transition(
                    task_id, "DISPATCHING", actor=self.worker_id, targets=targets,
                )
                task = self.runtime.get(task_id)
            if str(task["status"]) != "DISPATCHING":
                self._finish(job_id, "failed", error=f"task_status_{task['status']}".lower())
                return {"job_id": job_id, "task_id": task_id, "status": "failed"}
            return await self._execute(job_id, task_id, row)
        except TaskError as exc:
            self._finish(job_id, "failed", error=exc.code)
            self.runtime._event(row, "job.task_conflict", detail=exc.code, actor=self.worker_id)
            self.failed += 1
            return {"job_id": job_id, "task_id": task_id, "status": "failed", "error": exc.code}
        finally:
            heartbeat.cancel()
            try:
                await heartbeat
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
            self._active_jobs.discard(job_id)

    async def _execute(self, job_id: str, task_id: str, job: Mapping[str, Any]) -> Dict[str, Any]:
        kind = str(job["executor_kind"])
        try:
            executor = self.runtime.executors.get(kind)
        except ExecutorError as exc:
            return self._dispatch_failure(job, exc.code, exc.detail, retryable=False)
        task = self.runtime.get(task_id)
        raw_payload = job.get("payload")
        if not isinstance(raw_payload, Mapping):
            raw_payload = _json_load(job.get("payload_json", "{}"), {})
        request = ExecutionRequest(
            task_id=task_id,
            bot_id=str(job.get("bot_id") or ""),
            executor_ref=str(job.get("executor_ref") or ""),
            payload=raw_payload,
            timeout_seconds=float(job.get("timeout_seconds") or 120.0),
            trace_id=str(job.get("trace_id") or ""),
            correlation_id=str(job.get("correlation_id") or task_id),
            permissions=tuple(str(item) for item in (task.get("scope") or {}).get("permissions", []) or ()),
        )
        try:
            handle = executor.start(request)
        except ExecutorError as exc:
            return self._dispatch_failure(job, exc.code, exc.detail, retryable=exc.retryable)
        self.runtime._set_job(
            job_id, status="accepted", handle_ref=handle.handle_ref,
            accepted_at=float(self.runtime._clock()), started_at=float(self.runtime._clock()),
        )
        self.runtime.taskbus.transition(task_id, "ACCEPTED", actor=self.worker_id,
                                        detail_code="executor_accepted")
        self.runtime.taskbus.transition(task_id, "RUNNING", actor=self.worker_id)
        self.runtime._event(job, "job.running", detail=kind, actor=self.worker_id)
        try:
            result = await executor.wait(handle, timeout=float(request.timeout_seconds))
        except ExecutorError as exc:
            if exc.code == "executor_timeout":
                receipt = await executor.cancel(handle)
                self.runtime._event(job, "job.timeout", detail=str(receipt.to_body())[:200])
                return self._complete_task(
                    job, outcome="failed", error_code="executor_timeout",
                    detail="执行超时，已取消并回收句柄",
                    result={"cancel": receipt.to_body()},
                )
            result = ExecutionResult(status="failed", error_code=exc.code, detail=exc.detail)
        except asyncio.CancelledError:
            task_now = self.runtime.get(task_id)
            if str(task_now["status"]) in ("CANCEL_REQUESTED", "CANCELLED"):
                if str(task_now["status"]) == "CANCEL_REQUESTED":
                    try:
                        self.runtime.taskbus.confirm_cancel(
                            task_id, result={"cancel": {"supported": True, "confirmed": True,
                                                        "detail": "executor_cancelled"}}
                        )
                    except TaskError:
                        pass
                self.runtime._event(job, "job.cancelled", detail="executor_cancelled")
                return {"job_id": job_id, "task_id": task_id, "status": "cancelled"}
            receipt = await executor.cancel(handle)
            self.runtime._event(job, "job.worker_stopped", detail=str(receipt.to_body())[:120])
            self._complete_task(
                job, outcome="failed", error_code="worker_stopped",
                detail="派发进程停止，执行已取消", result={"cancel": receipt.to_body()},
            )
            raise
        if result.status == "succeeded":
            return self._complete_task(
                job, outcome="succeeded", result=dict(result.output or {}),
                detail="executor_succeeded",
            )
        return self._complete_task(
            job, outcome="failed", error_code=result.error_code or "executor_failed",
            detail=result.detail or "执行器返回失败", result=dict(result.output or {}),
        )

    def _dispatch_failure(
        self, job: Mapping[str, Any], code: str, detail: str, *, retryable: bool
    ) -> Dict[str, Any]:
        job_id = str(job["job_id"])
        task_id = str(job["task_id"])
        attempts = int(job.get("attempts") or 0)
        max_attempts = int(job.get("max_attempts") or JOB_MAX_ATTEMPTS)
        if retryable and attempts < max_attempts:
            backoff = min(300.0, float(2 ** min(attempts, 9)))
            self.runtime._set_job(
                job_id, status="pending", last_error=str(code)[:128],
                lease_owner="", lease_expires_at=0, handle_ref="",
                next_attempt_at=float(self.runtime._clock()) + backoff,
            )
            self.runtime._event(job, "job.retry", detail=f"{code} backoff={backoff:.0f}s")
            self.failed += 1
            return {"job_id": job_id, "task_id": task_id, "status": "retrying", "error": code}
        self.runtime._set_job(job_id, status="dead", dead_at=float(self.runtime._clock()),
                              last_error=str(code)[:128], finished_at=float(self.runtime._clock()))
        self.runtime._event(job, "job.dead", detail=code)
        try:
            self.runtime.taskbus.record_callback(
                task_id, channel="internal", dedupe_id=f"worker:{job_id}:{attempts}:dispatch",
                outcome="failed", error_code=str(code)[:64], detail=str(detail)[:128],
            )
        except TaskError:
            pass
        self.failed += 1
        return {"job_id": job_id, "task_id": task_id, "status": "dead", "error": code}

    def _complete_task(
        self,
        job: Mapping[str, Any],
        *,
        outcome: str,
        result: Optional[Mapping[str, Any]] = None,
        error_code: str = "",
        detail: str = "",
    ) -> Dict[str, Any]:
        job_id = str(job["job_id"])
        task_id = str(job["task_id"])
        attempts = int(job.get("attempts") or 0)
        try:
            current = self.runtime.get(task_id)
        except TaskError:
            current = None
        if current is not None and str(current["status"]) == "CANCEL_REQUESTED":
            # 取消先行、执行后到：取消获胜，保留实际执行结果供审计，但状态落 CANCELLED。
            self.runtime._set_job(
                job_id, status="cancelled", finished_at=float(self.runtime._clock()),
                cancel_receipt=_json_dump({"late_outcome": outcome}),
            )
            self.runtime._event(job, "job.cancel_confirmed", detail=f"late_{outcome}")
            try:
                self.runtime.taskbus.confirm_cancel(
                    task_id,
                    result={"cancel": {"supported": True, "confirmed": True,
                                       "detail": "executor_finished_after_cancel"},
                            "execution_outcome": outcome},
                )
            except TaskError:
                pass
            self.failed += 1
            return {"job_id": job_id, "task_id": task_id, "status": "cancelled"}
        self.runtime._set_job(
            job_id, status="succeeded" if outcome == "succeeded" else "failed",
            finished_at=float(self.runtime._clock()), last_error="" if outcome == "succeeded" else error_code,
        )
        self.runtime._event(job, f"job.{outcome}", detail=error_code or detail)
        try:
            self.runtime.taskbus.record_callback(
                task_id,
                channel="internal",
                dedupe_id=f"worker:{job_id}:{attempts}:result",
                outcome=outcome,
                result=_clip(result or {}),
                error_code=error_code[:64],
                detail=str(detail)[:128],
            )
        except TaskError as exc:
            self.runtime._event(job, "job.callback_conflict", detail=exc.code)
            self.failed += 1
            return {"job_id": job_id, "task_id": task_id, "status": "failed", "error": exc.code}
        if outcome == "succeeded":
            self.processed += 1
        else:
            self.failed += 1
        return {"job_id": job_id, "task_id": task_id, "status": outcome}

    def _finish(self, job_id: str, status: str, *, error: str = "", **extra: Any) -> None:
        self.runtime._set_job(
            job_id, status=status, last_error=str(error)[:128],
            finished_at=float(self.runtime._clock()) if status in JOB_TERMINAL else 0.0,
            **extra,
        )

    async def _heartbeat(self, job_id: str) -> None:
        interval = max(0.5, self.lease_seconds / 3.0)
        while True:
            await asyncio.sleep(interval)
            now = float(self.runtime._clock())
            try:
                self.runtime._set_job(
                    job_id, heartbeat_at=now, lease_expires_at=now + self.lease_seconds
                )
            except Exception:  # noqa: BLE001 - 心跳失败让租约自然过期
                return

    def status(self) -> Dict[str, Any]:
        return {
            "worker_id": self.worker_id,
            "running": bool(self._loop_task and not self._loop_task.done()),
            "processed": self.processed,
            "failed": self.failed,
            "lease_seconds": self.lease_seconds,
        }


def dead_rows(db: Database, moment: float) -> List[Dict[str, Any]]:
    """最近刚刚被判死的作业（供恢复路径补一次任务失败回调）。"""
    with db._lock:
        rows = db.conn.execute(
            "SELECT * FROM dispatch_jobs WHERE status = 'dead' AND dead_at = ?", (moment,)
        ).fetchall()
    return [_job_from_row(row) for row in rows]


__all__ = (
    "JOB_MAX_ATTEMPTS",
    "JOB_STATUSES",
    "JOB_TERMINAL",
    "TaskDispatchWorker",
    "TaskRuntime",
    "TaskRuntimeError",
)
