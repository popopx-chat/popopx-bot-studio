"""生产级工作流运行时：Draft / Published / Run 三层与可恢复执行。

与 v1 ``workflows.py`` 的差别不是「多了几个节点」，而是三件工程事实：

* **发布不可变**：``workflow_versions_v2`` 每行是一份带摘要的图快照；Run 记录
  ``workflow_id + version``，回滚只是把旧版本重新标成 ``published``，从不改写历史。
* **节点有账**：每次尝试都写 ``workflow_run_nodes``（执行器、输入输出摘要、错误码、
  ``trace_id``、起止时间），Run 的 checkpoint 每完成一个节点就落库。
* **执行走统一状态机**：``tool``/``expert`` 节点通过 :class:`TaskRuntime` 派发，
  审批节点通过 ``TaskOrchestrator`` 的 Ed25519 审批绑定暂停/恢复，不另造一套。
"""

from __future__ import annotations

import ast
import asyncio
import hashlib
import json
import operator
import re
import secrets
import time
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

from . import admin_audit
from .database import Database
from .task_lifecycle import TaskError, TaskOrchestrator
from .task_runtime import TaskDispatchWorker, TaskRuntime, TaskRuntimeError
from .tool_registry import ToolError

WORKFLOW_KINDS_V2 = (
    "trigger", "expert", "tool", "output", "condition", "parallel", "loop",
    "subworkflow", "approval", "noop",
)
RUN_STATUSES_V2 = ("queued", "running", "awaiting_approval", "succeeded", "failed", "cancelled")
MAX_NODES_V2 = 64
MAX_LOOP_ITERATIONS = 50
MAX_SUBWORKFLOW_DEPTH = 3
MAX_CHECKPOINT_BYTES = 262_144
_NODE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
_CAPABILITY_RE = re.compile(r"^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*){1,7}$")
_ALLOWED_FUNCS = {"len": len, "str": str, "int": int, "float": float, "bool": bool,
                  "min": min, "max": max, "abs": abs, "sorted": sorted, "round": round}
_ALLOWED_AST = (
    ast.Expression, ast.Constant, ast.Name, ast.Load, ast.Tuple, ast.List, ast.Dict,
    ast.Subscript, ast.Slice, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare,
    ast.IfExp, ast.Call, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod,
    ast.Pow, ast.USub, ast.UAdd, ast.Not, ast.And, ast.Or, ast.Eq, ast.NotEq,
    ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.Is, ast.IsNot,
)


class WorkflowError(RuntimeError):
    def __init__(self, code: str, detail: str = "", status_code: int = 409) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")

    def to_body(self) -> Dict[str, Any]:
        return {"ok": False, "error": self.code, "detail": self.detail}


class _Pause(Exception):
    def __init__(self, task_id: str, node_id: str, next_node: str, context: Mapping[str, Any]) -> None:
        self.task_id = str(task_id)
        self.node_id = str(node_id)
        self.next_node = str(next_node)
        self.context = dict(context)
        super().__init__(f"awaiting approval via {task_id}")


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _json_load(text: Any, default: Any) -> Any:
    try:
        value = json.loads(str(text or ""))
    except (TypeError, ValueError):
        return default
    return value


def _digest(value: Any) -> str:
    return hashlib.sha256(_json_dump(value).encode("utf-8")).hexdigest()


def _clip_checkpoint(value: Mapping[str, Any]) -> Dict[str, Any]:
    text = _json_dump(dict(value))
    if len(text.encode("utf-8")) <= MAX_CHECKPOINT_BYTES:
        return dict(value)
    return {"next": str(value.get("next") or ""), "truncated": True,
            "note": "context exceeded checkpoint limit"}


def normalize_graph(graph: Mapping[str, Any]) -> Dict[str, Any]:
    """校验并归一化 ``{"start": id, "nodes": [...]}``；失败一律 raise。"""
    if not isinstance(graph, Mapping):
        raise WorkflowError("graph_invalid", "工作流图必须是对象", 400)
    start = str(graph.get("start") or "")
    raw_nodes = graph.get("nodes")
    if not isinstance(raw_nodes, list) or not raw_nodes:
        raise WorkflowError("graph_invalid", "nodes 必须是非空数组", 400)
    if len(raw_nodes) > MAX_NODES_V2:
        raise WorkflowError("graph_too_large", f"节点数不得超过 {MAX_NODES_V2}", 400)
    nodes: Dict[str, Dict[str, Any]] = {}
    for raw in raw_nodes:
        if not isinstance(raw, Mapping):
            raise WorkflowError("node_invalid", "节点必须是对象", 400)
        node = dict(raw)
        node_id = str(node.get("id") or "")
        if not _NODE_ID_RE.match(node_id):
            raise WorkflowError("node_id_invalid", f"节点 id 不合法：{node_id!r}", 400)
        if node_id in nodes:
            raise WorkflowError("node_duplicate", f"节点 id 重复：{node_id}", 400)
        kind = str(node.get("kind") or "")
        if kind not in WORKFLOW_KINDS_V2:
            raise WorkflowError("node_kind_invalid", f"未知节点类型 {kind!r}", 400)
        config = node.get("config") or {}
        if not isinstance(config, Mapping):
            raise WorkflowError("node_config_invalid", f"{node_id}.config 必须是对象", 400)
        retry = node.get("retry") or {}
        if not isinstance(retry, Mapping):
            raise WorkflowError("retry_invalid", "retry 必须是对象", 400)
        attempts = int(retry.get("attempts") or 1)
        if attempts < 1 or attempts > 5:
            raise WorkflowError("retry_invalid", "retry.attempts 必须在 1–5", 400)
        node["retry"] = {"attempts": attempts,
                         "backoff_seconds": max(0.0, float(retry.get("backoff_seconds") or 0.0))}
        if node.get("input_map") is not None and not isinstance(node.get("input_map"), Mapping):
            raise WorkflowError("input_map_invalid", "input_map 必须是对象", 400)
        nodes[node_id] = node
    if start not in nodes:
        raise WorkflowError("start_missing", "start 节点不存在", 400)

    def _require_ref(value: Any, label: str) -> Optional[str]:
        if value in (None, ""):
            return None
        ref = str(value)
        if ref not in nodes:
            raise WorkflowError("node_ref_missing", f"{label} 引用了不存在的节点 {ref!r}", 400)
        return ref

    edges: Dict[str, List[str]] = {}
    for node_id, node in nodes.items():
        kind = node["kind"]
        config = node.get("config") or {}
        nexts: List[str] = []
        if kind == "condition":
            when = str(config.get("when") or "").strip()
            if not when:
                raise WorkflowError("condition_invalid", f"{node_id} 缺少 when 表达式", 400)
            then_id = _require_ref(config.get("then"), f"{node_id}.then")
            else_id = _require_ref(config.get("else"), f"{node_id}.else")
            nexts = [ref for ref in (then_id, else_id) if ref]
        elif kind == "parallel":
            branches = config.get("branches")
            if not isinstance(branches, list) or not branches:
                raise WorkflowError("parallel_invalid", f"{node_id} 缺少 branches", 400)
            flat: List[str] = []
            for branch in branches:
                if not isinstance(branch, list) or not branch:
                    raise WorkflowError("parallel_invalid", "每个 branch 必须是非空节点数组", 400)
                flat.extend(str(item) for item in branch)
            for ref in flat:
                _require_ref(ref, f"{node_id}.branches")
        elif kind == "loop":
            body = config.get("body")
            if not isinstance(body, list) or not body:
                raise WorkflowError("loop_invalid", f"{node_id} 缺少 body", 400)
            for ref in body:
                _require_ref(str(ref), f"{node_id}.body")
            iterations = int(config.get("iterations") or config.get("max_iterations") or 1)
            if iterations < 1 or iterations > MAX_LOOP_ITERATIONS:
                raise WorkflowError("loop_invalid", f"循环次数必须在 1–{MAX_LOOP_ITERATIONS}", 400)
        elif kind == "subworkflow":
            if not str(config.get("workflow_id") or "").strip():
                raise WorkflowError("subworkflow_invalid", f"{node_id} 缺 workflow_id", 400)
        elif kind == "approval":
            capability = str(config.get("capability") or "workflow.approval")
            if not _CAPABILITY_RE.match(capability):
                raise WorkflowError("approval_invalid", "审批 capability 形状不合法", 400)
        else:
            next_id = _require_ref(node.get("next"), f"{node_id}.next")
            if next_id:
                nexts = [next_id]
        node["next"] = nexts[0] if len(nexts) == 1 and kind != "condition" else node.get("next")
        edges[node_id] = nexts

    # 只沿 next/then/else 找环；loop body / parallel branches 是有界内部链。
    state: Dict[str, int] = {}

    def _visit(node_id: str) -> None:
        color = state.get(node_id, 0)
        if color == 1:
            raise WorkflowError("graph_cycle", f"检测到环：{node_id}", 400)
        if color == 2:
            return
        state[node_id] = 1
        for ref in edges.get(node_id, []):
            _visit(ref)
        state[node_id] = 2

    for node_id in nodes:
        _visit(node_id)
    return {"start": start, "nodes": [nodes[key] for key in nodes],
            "digest": _digest({"start": start, "nodes": list(nodes.values())})}


def _node_map(graph: Mapping[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {str(node["id"]): dict(node) for node in graph.get("nodes") or []}


def _check_ast(tree: ast.AST) -> None:
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_AST):
            raise WorkflowError("expression_denied", f"表达式不允许 {type(node).__name__}", 400)
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_FUNCS:
                raise WorkflowError("expression_denied", "只允许调用白名单函数", 400)
            if node.keywords:
                raise WorkflowError("expression_denied", "表达式不允许关键字参数", 400)
        if isinstance(node, ast.Attribute):
            raise WorkflowError("expression_denied", "表达式不允许属性访问", 400)


def evaluate(expression: Any, scope: Mapping[str, Any]) -> Any:
    """只解释白名单 AST 节点；不调用内置 ``eval``/``compile``。

    表达式求值用显式递归解释器：常量、变量、容器、下标/切片、算术/比较/
    布尔、条件表达式与白名单函数调用。其余节点在 ``_check_ast`` 阶段拒绝。
    """
    text = str(expression or "").strip()
    if text.startswith("="):
        text = text[1:].strip()
    if not text:
        return None
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise WorkflowError("expression_invalid", str(exc)[:96], 400) from None
    _check_ast(tree)
    names = {key: value for key, value in scope.items()}
    names.update(_ALLOWED_FUNCS)
    try:
        return _interpret(tree.body, names)
    except WorkflowError:
        raise
    except Exception as exc:  # noqa: BLE001 - 运行期类型错误只暴露类型名
        raise WorkflowError("expression_failed", type(exc).__name__, 400) from None


_BIN_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_CMP_OPS = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
    ast.In: lambda left, right: left in right,
    ast.NotIn: lambda left, right: left not in right,
    ast.Is: operator.is_, ast.IsNot: operator.is_not,
}


def _interpret(node: ast.AST, names: Mapping[str, Any]) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in names:
            return names[node.id]
        raise WorkflowError("expression_failed", f"未知名字 {node.id}"[:96], 400)
    if isinstance(node, ast.Tuple):
        return tuple(_interpret(item, names) for item in node.elts)
    if isinstance(node, ast.List):
        return [_interpret(item, names) for item in node.elts]
    if isinstance(node, ast.Dict):
        out: Dict[Any, Any] = {}
        for key, value in zip(node.keys, node.values):
            if key is None:
                raise WorkflowError("expression_denied", "不允许字典展开", 400)
            out[_interpret(key, names)] = _interpret(value, names)
        return out
    if isinstance(node, ast.Subscript):
        value = _interpret(node.value, names)
        return value[_interpret(node.slice, names)]
    if isinstance(node, ast.Slice):
        bounds = [
            _interpret(item, names) if item is not None else None
            for item in (node.lower, node.upper, node.step)
        ]
        return slice(*bounds)
    if isinstance(node, ast.BinOp):
        return _BIN_OPS[type(node.op)](_interpret(node.left, names), _interpret(node.right, names))
    if isinstance(node, ast.UnaryOp):
        operand = _interpret(node.operand, names)
        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.UAdd):
            return +operand
        return not operand
    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            result: Any = True
            for item in node.values:
                result = _interpret(item, names)
                if not result:
                    return result
            return result
        result = False
        for item in node.values:
            result = _interpret(item, names)
            if result:
                return result
        return result
    if isinstance(node, ast.Compare):
        left = _interpret(node.left, names)
        for op, comparator in zip(node.ops, node.comparators):
            right = _interpret(comparator, names)
            if not _CMP_OPS[type(op)](left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.IfExp):
        return _interpret(node.body, names) if _interpret(node.test, names) else _interpret(node.orelse, names)
    if isinstance(node, ast.Call):
        function = names.get(node.func.id) if isinstance(node.func, ast.Name) else None
        if function not in _ALLOWED_FUNCS.values():
            raise WorkflowError("expression_denied", "只允许调用白名单函数", 400)
        return function(*(_interpret(arg, names) for arg in node.args))
    raise WorkflowError("expression_denied", f"表达式不允许 {type(node).__name__}", 400)


def resolve(value: Any, scope: Mapping[str, Any]) -> Any:
    if isinstance(value, str) and value.startswith("="):
        return evaluate(value, scope)
    if isinstance(value, Mapping):
        return {str(key): resolve(item, scope) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve(item, scope) for item in value]
    return value


class WorkflowRuntime:
    """Draft / Published / Run 的唯一写入口。"""

    def __init__(
        self,
        db: Database,
        *,
        taskbus: Optional[TaskOrchestrator] = None,
        task_runtime: Optional[TaskRuntime] = None,
        worker: Optional[TaskDispatchWorker] = None,
        clock: Any = time.time,
    ) -> None:
        self.db = db
        self.taskbus = taskbus
        self.task_runtime = task_runtime
        self.worker = worker
        if self.worker is None and self.task_runtime is not None:
            self.worker = TaskDispatchWorker(self.task_runtime)
        self.clock = clock
        # 同一 Run 内节点可重复执行（循环/并行/恢复）；每次调用取全局序号，
        # 既保证派发幂等键不冲突，也让节点账每次执行各占一行。
        self._invoke_counts: Dict[Tuple[str, str], int] = {}

    # ------------------------------------------------------------- Draft
    def save_draft(
        self,
        workflow_id: str,
        *,
        name: str,
        graph: Mapping[str, Any],
        description: str = "",
        profile: Optional[Mapping[str, Any]] = None,
        bot_id: str = "",
        actor: str = "",
    ) -> Dict[str, Any]:
        wid = self._workflow_id(workflow_id)
        if not str(name or "").strip():
            raise WorkflowError("name_required", "工作流需要名字", 400)
        normalized = normalize_graph(graph)
        moment = float(self.clock())
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT revision FROM workflow_drafts WHERE workflow_id = ?", (wid,)
            ).fetchone()
            revision = (int(row["revision"]) + 1) if row is not None else 1
            conn.execute(
                "INSERT INTO workflow_drafts (workflow_id, bot_id, name, description, graph_json, "
                "profile_json, revision, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(workflow_id) DO UPDATE SET bot_id = excluded.bot_id, "
                "name = excluded.name, description = excluded.description, "
                "graph_json = excluded.graph_json, profile_json = excluded.profile_json, "
                "revision = excluded.revision, updated_at = excluded.updated_at",
                (
                    wid, str(bot_id)[:128], str(name)[:200], str(description)[:1000],
                    _json_dump(normalized), _json_dump(dict(profile or {})), revision,
                    moment, moment,
                ),
            )
        admin_audit.record(
            self.db, "workflow.update", bot_id=str(bot_id), target=wid,
            fields=("name", "description", "graph", "profile"), actor=actor,
        )
        return self.draft(wid) or {}

    def draft(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM workflow_drafts WHERE workflow_id = ?", (self._workflow_id(workflow_id),)
            ).fetchone()
        if row is None:
            return None
        record = dict(row)
        record["graph"] = _json_load(record.pop("graph_json", "{}"), {})
        record["profile"] = _json_load(record.pop("profile_json", "{}"), {})
        return record

    def drafts(self, *, limit: int = 100) -> List[Dict[str, Any]]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT workflow_id FROM workflow_drafts ORDER BY updated_at DESC LIMIT ?",
                (max(1, min(int(limit), 200)),),
            ).fetchall()
        return [item for item in (self.draft(str(row["workflow_id"])) for row in rows) if item]

    # ------------------------------------------------------------- Published
    def publish(
        self,
        workflow_id: str,
        *,
        graph: Optional[Mapping[str, Any]] = None,
        name: str = "",
        profile: Optional[Mapping[str, Any]] = None,
        note: str = "",
        bot_id: str = "",
        actor: str = "",
    ) -> Dict[str, Any]:
        wid = self._workflow_id(workflow_id)
        draft = self.draft(wid)
        if graph is None:
            if draft is None:
                raise WorkflowError("draft_missing", "没有草稿可发布", 404)
            graph = draft["graph"]
            profile = profile if profile is not None else draft["profile"]
            bot_id = bot_id or str(draft.get("bot_id") or "")
            name = name or str(draft.get("name") or "")
        normalized = normalize_graph(graph)
        moment = float(self.clock())
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT MAX(version) AS version FROM workflow_versions_v2 WHERE workflow_id = ?",
                (wid,),
            ).fetchone()
            version = (int(row["version"]) + 1) if row is not None and row["version"] is not None else 1
            conn.execute(
                "INSERT INTO workflow_versions_v2 (workflow_id, version, digest, graph_json, "
                "profile_json, status, note, published_at) VALUES (?, ?, ?, ?, ?, 'published', ?, ?)",
                (
                    wid, version, normalized["digest"], _json_dump(normalized),
                    _json_dump(dict(profile or {})), str(note)[:200], moment,
                ),
            )
        admin_audit.record(
            self.db, "workflow.publish", bot_id=str(bot_id), target=wid,
            detail=f"v{version}", actor=actor,
        )
        return self.version(wid, version) or {}

    def version(self, workflow_id: str, version: int) -> Optional[Dict[str, Any]]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM workflow_versions_v2 WHERE workflow_id = ? AND version = ?",
                (self._workflow_id(workflow_id), int(version)),
            ).fetchone()
        return self._version_from_row(row) if row is not None else None

    def latest_version(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM workflow_versions_v2 WHERE workflow_id = ? AND status = 'published' "
                "ORDER BY version DESC LIMIT 1",
                (self._workflow_id(workflow_id),),
            ).fetchone()
        return self._version_from_row(row) if row is not None else None

    def versions(self, workflow_id: str) -> List[Dict[str, Any]]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT * FROM workflow_versions_v2 WHERE workflow_id = ? ORDER BY version DESC",
                (self._workflow_id(workflow_id),),
            ).fetchall()
        return [self._version_from_row(row) for row in rows]

    def rollback(self, workflow_id: str, version: int, *, actor: str = "") -> Dict[str, Any]:
        wid = self._workflow_id(workflow_id)
        target = self.version(wid, version)
        if target is None:
            raise WorkflowError("version_missing", "目标版本不存在", 404)
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE workflow_versions_v2 SET status = 'retired' WHERE workflow_id = ? AND version > ?",
                (wid, int(version)),
            )
            conn.execute(
                "UPDATE workflow_versions_v2 SET status = 'published' WHERE workflow_id = ? AND version = ?",
                (wid, int(version)),
            )
        admin_audit.record(
            self.db, "workflow.rollback", target=wid, detail=f"v{version}", actor=actor
        )
        return self.version(wid, version) or {}

    @staticmethod
    def _version_from_row(row: Any) -> Dict[str, Any]:
        record = dict(row)
        record["graph"] = _json_load(record.pop("graph_json", "{}"), {})
        record["profile"] = _json_load(record.pop("profile_json", "{}"), {})
        return record

    # ------------------------------------------------------------- Run
    def run(
        self,
        workflow_id: str,
        *,
        inputs: Optional[Mapping[str, Any]] = None,
        version: Optional[int] = None,
        bot_id: str = "",
        trace_id: str = "",
        actor: str = "",
    ) -> Dict[str, Any]:
        raise WorkflowError("use_start_async", "请使用 await runtime.start(...)", 400)

    async def start(
        self,
        workflow_id: str,
        *,
        inputs: Optional[Mapping[str, Any]] = None,
        version: Optional[int] = None,
        bot_id: str = "",
        trace_id: str = "",
        actor: str = "",
        _depth: int = 0,
    ) -> Dict[str, Any]:
        wid = self._workflow_id(workflow_id)
        chosen = self.version(wid, version) if version is not None else self.latest_version(wid)
        if chosen is None:
            raise WorkflowError("published_missing", "没有已发布版本", 404)
        if _depth > MAX_SUBWORKFLOW_DEPTH:
            raise WorkflowError("subworkflow_depth", "子工作流嵌套超过上限")
        run_id = "run-" + secrets.token_hex(10)
        moment = float(self.clock())
        trace = str(trace_id or f"wf-{run_id}")
        payload = dict(inputs or {})
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO workflow_run_records (run_id, workflow_id, version, bot_id, status, "
                "inputs_json, checkpoint_json, output_json, trace_id, correlation_id, created_at, "
                "updated_at) VALUES (?, ?, ?, ?, 'running', ?, '{}', '{}', ?, ?, ?, ?)",
                (
                    run_id, wid, int(chosen["version"]), str(bot_id)[:128],
                    _json_dump(payload), trace, run_id, moment, moment,
                ),
            )
        admin_audit.record(
            self.db, "workflow.run", bot_id=str(bot_id), target=wid,
            detail=f"v{chosen['version']}:{run_id}", actor=actor,
        )
        return await self._drive(run_id, chosen["graph"], {"inputs": payload, "steps": {}, "output": None}, depth=_depth)

    async def _drive(
        self,
        run_id: str,
        graph: Mapping[str, Any],
        context: Dict[str, Any],
        *,
        depth: int,
        start_at: str = "",
        trace_id: str = "",
    ) -> Dict[str, Any]:
        nodes = _node_map(graph)
        previous_nodes = getattr(self, "_active_nodes", None)
        self._active_nodes = nodes
        node_id = str(start_at or graph.get("start") or "")
        run = self.run_record(run_id)
        trace = str(trace_id or (run or {}).get("trace_id") or f"wf-{run_id}")
        self._set_run(run_id, status="running")
        try:
            last_output: Any = {}
            while node_id:
                node = nodes.get(node_id)
                if node is None:
                    raise WorkflowError("node_ref_missing", f"运行中找不到节点 {node_id!r}")
                scope = self._scope(context, trace=trace, run_id=run_id)
                output, next_id = await self._run_node(
                    node, context, scope, run_id=run_id, trace=trace,
                    bot_id=str((run or {}).get("bot_id") or ""), depth=depth,
                )
                context["steps"][str(node["id"])] = output
                if node.get("output_key"):
                    context["steps"][str(node["output_key"])] = output
                if str(node["kind"]) == "output":
                    context["output"] = output
                last_output = output
                node_id = next_id
                self._set_checkpoint(run_id, {
                    "next": node_id, "context": context,
                })
            output = context.get("output")
            if output is None:
                # 没有 output 节点时取本次实际执行的最后一步；不能靠 steps 的键序，
                # 检查点过 JSON 落库后键序不稳定（恢复续跑会拿错步骤）。
                output = last_output
            self._set_run(run_id, status="succeeded", output=output,
                          finished_at=float(self.clock()), error_code="", detail="")
            return self.run_record(run_id) or {}
        except _Pause as pause:
            self._set_run(
                run_id, status="awaiting_approval",
                checkpoint={"next": pause.next_node, "context": pause.context,
                            "approval_task_id": pause.task_id, "approval_node": pause.node_id},
            )
            return self.run_record(run_id) or {}
        except WorkflowError as exc:
            self._set_run(run_id, status="failed", error_code=exc.code, detail=exc.detail,
                          finished_at=float(self.clock()))
            return self.run_record(run_id) or {}
        except Exception as exc:  # noqa: BLE001 - 运行失败只暴露类型名
            self._set_run(run_id, status="failed", error_code="workflow_crashed",
                          detail=type(exc).__name__, finished_at=float(self.clock()))
            return self.run_record(run_id) or {}
        finally:
            if previous_nodes is not None:
                self._active_nodes = previous_nodes
            else:
                self.__dict__.pop("_active_nodes", None)

    def _scope(self, context: Mapping[str, Any], *, trace: str, run_id: str) -> Dict[str, Any]:
        steps = context.get("steps") or {}
        return {
            "inputs": context.get("inputs") or {},
            "context": steps,
            "steps": steps,
            "output": context.get("output"),
            "trace_id": trace,
            "run_id": run_id,
        }

    async def _run_node(
        self,
        node: Mapping[str, Any],
        context: Dict[str, Any],
        scope: Mapping[str, Any],
        *,
        run_id: str,
        trace: str,
        bot_id: str,
        depth: int,
    ) -> Tuple[Any, str]:
        kind = str(node["kind"])
        node_id = str(node["id"])
        if kind == "trigger":
            return dict(context.get("inputs") or {}), str(node.get("next") or "")
        if kind == "condition":
            truth = bool(evaluate((node.get("config") or {}).get("when"), scope))
            target = (node.get("config") or {}).get("then" if truth else "else")
            return {"when": truth}, str(target or "")
        if kind == "approval":
            return await self._approval_node(node, context, run_id=run_id, bot_id=bot_id)
        if kind == "noop":
            return {}, str(node.get("next") or "")
        if kind == "parallel":
            branches = (node.get("config") or {}).get("branches") or []
            outputs: List[Any] = []
            merged: Dict[str, Any] = {}
            # 分支是独立的有界链：按顺序执行各自列表，再合并步骤。
            async def _run_branch(items: Iterable[Any], index: int) -> Dict[str, Any]:
                local_steps: Dict[str, Any] = {}
                last: Any = {}
                for item in items:
                    child_id = str(item)
                    child = self._graph_nodes.get(child_id)
                    if child is None:
                        raise WorkflowError("node_ref_missing", f"分支引用未知节点 {child_id!r}")
                    child_scope = {
                        "inputs": context.get("inputs") or {},
                        "context": {**(context.get("steps") or {}), **local_steps},
                        "steps": {**(context.get("steps") or {}), **local_steps},
                        "output": context.get("output"),
                        "branch": index,
                        "trace_id": trace,
                        "run_id": run_id,
                    }
                    child_out, _ = await self._run_node(
                        child, {"inputs": context.get("inputs") or {}, "steps": {**local_steps}},
                        child_scope, run_id=run_id, trace=trace, bot_id=bot_id, depth=depth,
                    )
                    local_steps[str(child_id)] = child_out
                    last = child_out
                return {"branch": index, "steps": local_steps, "result": last}
            results = await asyncio.gather(*[_run_branch(branch, idx) for idx, branch in enumerate(branches)])
            for result in results:
                merged.update(result.get("steps") or {})
                outputs.append(result.get("result"))
            return {"branches": outputs, "steps": merged}, str(node.get("next") or "")
        if kind == "loop":
            config = node.get("config") or {}
            body = [str(item) for item in config.get("body") or []]
            raw_iterations = config.get("iterations")
            if isinstance(raw_iterations, str) and raw_iterations.startswith("="):
                iterations = int(evaluate(raw_iterations, scope) or 1)
            else:
                iterations = int(raw_iterations or config.get("max_iterations") or 1)
            iterations = max(1, min(iterations, MAX_LOOP_ITERATIONS))
            items: List[Any] = []
            for index in range(iterations):
                local_steps: Dict[str, Any] = {}
                last: Any = {}
                for child_id in body:
                    child = self._graph_nodes.get(child_id)
                    if child is None:
                        raise WorkflowError("node_ref_missing", f"循环引用未知节点 {child_id!r}")
                    child_scope = {
                        "inputs": context.get("inputs") or {},
                        "context": {**(context.get("steps") or {}), **local_steps},
                        "steps": {**(context.get("steps") or {}), **local_steps},
                        "item": scope.get("item") if index == 0 else last,
                        "index": index,
                        "trace_id": trace,
                        "run_id": run_id,
                    }
                    child_out, _ = await self._run_node(
                        child, {"inputs": context.get("inputs") or {}, "steps": local_steps},
                        child_scope, run_id=run_id, trace=trace, bot_id=bot_id, depth=depth,
                    )
                    local_steps[child_id] = child_out
                    last = child_out
                items.append(local_steps)
            return {"iterations": iterations, "items": items}, str(node.get("next") or "")
        if kind == "subworkflow":
            if depth >= MAX_SUBWORKFLOW_DEPTH:
                raise WorkflowError("subworkflow_depth", "子工作流嵌套超过上限")
            config = node.get("config") or {}
            target_id = str(config.get("workflow_id") or "")
            chosen = (self.version(target_id, int(config["version"]))
                      if config.get("version") is not None else self.latest_version(target_id))
            if chosen is None:
                raise WorkflowError("subworkflow_missing", f"子工作流 {target_id!r} 没有已发布版本")
            sub_inputs = resolve(config.get("inputs") or {}, scope)
            sub_run = await self.start(
                target_id,
                version=int(chosen["version"]),
                inputs=sub_inputs if isinstance(sub_inputs, Mapping) else {},
                bot_id=bot_id,
                trace_id=f"{trace}.{node['id']}",
                _depth=depth + 1,
            )
            if str(sub_run.get("status")) != "succeeded":
                raise WorkflowError(
                    "subworkflow_failed",
                    f"{sub_run.get('error_code') or sub_run.get('status')}",
                )
            return {"run_id": sub_run.get("run_id"), "output": sub_run.get("output")}, str(node.get("next") or "")
        # 执行器节点：tool / expert（以及未来扩展示例）
        return await self._executor_node(node, context, scope, run_id=run_id, trace=trace, bot_id=bot_id)

    def _resolve_scope_value(self, node: Mapping[str, Any], scope: Mapping[str, Any]) -> Any:
        config = node.get("config") or {}
        if node.get("input_map"):
            return resolve(node["input_map"], scope)
        if isinstance(config.get("input"), Mapping):
            return resolve(config["input"], scope)
        return {key: value for key, value in scope.items() if key in ("inputs", "context", "steps", "item", "index")}

    async def _executor_node(
        self, node: Mapping[str, Any], context: Mapping[str, Any], scope: Mapping[str, Any],
        *, run_id: str, trace: str, bot_id: str,
    ) -> Tuple[Any, str]:
        config = node.get("config") or {}
        kind = str(node["kind"])
        executor_kind = str(config.get("executor_kind") or ("provider" if kind == "expert" else "local"))
        executor_ref = str(config.get("executor_ref") or config.get("tool") or "")
        tool_id = str(config.get("tool_id") or "")
        permissions = config.get("permissions") or []
        target = str(config.get("target") or "")
        tool_registry = getattr(self, "tool_registry", None)
        if tool_id and tool_registry is not None:
            try:
                tool_registry.authorize(
                    bot_id, tool_id, permissions=permissions, target=target, consume=True
                )
                tool = tool_registry.get(tool_id)
            except ToolError as exc:
                raise WorkflowError(
                    "tool_denied", f"{exc.code}: {exc.detail}"[:128]
                ) from None
            executor_kind = str(tool.get("execution_target") or executor_kind)
            executor_ref = str(config.get("executor_ref") or tool.get("name") or executor_ref)
        payload = self._resolve_scope_value(node, scope)
        if kind == "expert" and "messages" not in payload and "prompt" not in payload:
            prompt = str(config.get("prompt") or "")
            if prompt:
                payload = {"prompt": resolve(prompt, scope)}
        timeout = float(config.get("timeout_seconds") or 60.0)
        attempts = int((node.get("retry") or {}).get("attempts") or 1)
        backoff = float((node.get("retry") or {}).get("backoff_seconds") or 0.0)
        last_error: Optional[WorkflowError] = None
        count_key = (run_id, str(node["id"]))
        for attempt in range(1, attempts + 1):
            seq = int(self._invoke_counts.get(count_key, 0)) + 1
            self._invoke_counts[count_key] = seq
            node_trace = f"{trace}.{node['id']}.{seq}"
            started = float(self.clock())
            self._record_node(run_id, str(node["id"]), seq, status="running",
                              executor=executor_kind, input_doc=payload, trace=node_trace,
                              started_at=started)
            try:
                output = await self._invoke_executor(
                    executor_kind, executor_ref, payload, timeout, run_id=run_id,
                    node_id=str(node["id"]), attempt=seq, trace=node_trace, bot_id=bot_id,
                )
            except WorkflowError as exc:
                last_error = exc
                self._record_node(run_id, str(node["id"]), seq, status="failed",
                                  executor=executor_kind, input_doc=payload,
                                  error_code=exc.code, output_doc={}, trace=node_trace,
                                  started_at=started, finished_at=float(self.clock()))
                if attempt < attempts:
                    if backoff:
                        await asyncio.sleep(backoff)
                    continue
                break
            self._record_node(run_id, str(node["id"]), seq, status="succeeded",
                              executor=executor_kind, input_doc=payload, output_doc=output,
                              trace=node_trace, started_at=started,
                              finished_at=float(self.clock()))
            return output, str(node.get("next") or "")
        assert last_error is not None
        catch_id = str(node.get("catch") or "")
        if catch_id:
            child = self._graph_nodes.get(catch_id)
            if child is None:
                raise WorkflowError("node_ref_missing", f"catch 引用未知节点 {catch_id!r}")
            child_scope = {
                "inputs": context.get("inputs") or {},
                "context": context.get("steps") or {},
                "steps": context.get("steps") or {},
                "error": {"code": last_error.code, "detail": last_error.detail},
                "trace_id": trace,
                "run_id": run_id,
            }
            child_out, _ = await self._run_node(
                child, {"inputs": context.get("inputs") or {}, "steps": {}},
                child_scope, run_id=run_id, trace=trace, bot_id=bot_id, depth=0,
            )
            return {"caught": last_error.code, "result": child_out}, str(node.get("next") or "")
        fallback = node.get("fallback")
        if isinstance(fallback, Mapping):
            value = fallback.get("value")
            if isinstance(fallback.get("expression"), str):
                value = evaluate(fallback["expression"], scope)
            return {"fallback": True, "result": value}, str(node.get("next") or "")
        raise last_error

    async def _invoke_executor(
        self, kind: str, ref: str, payload: Mapping[str, Any], timeout: float,
        *, run_id: str, node_id: str, attempt: int, trace: str, bot_id: str,
    ) -> Any:
        if self.task_runtime is None or self.worker is None or self.taskbus is None:
            raise WorkflowError("runtime_required", "工作流执行需要 TaskRuntime/TaskDispatchWorker")
        try:
            submitted = self.task_runtime.submit(
                idempotency_key=f"wf-{run_id}-{node_id}-{attempt}",
                capability="workflow.node.run",
                executor_kind=kind,
                executor_ref=ref,
                payload=payload,
                bot_id=bot_id,
                approval_required=False,
                timeout_seconds=timeout,
                trace_id=trace,
                correlation_id=run_id,
            )
        except TaskRuntimeError as exc:
            raise WorkflowError(exc.code, exc.detail, exc.status_code) from None
        except TaskError as exc:
            raise WorkflowError(exc.code, exc.detail, exc.status_code) from None
        task_id = str(submitted["task"]["task_id"])
        deadline = float(self.clock()) + timeout + 10.0
        while float(self.clock()) < deadline:
            await self.worker.run_once()
            task = self.taskbus.get(task_id)
            status = str(task["status"])
            if status in ("SUCCEEDED", "FAILED", "CANCELLED", "REJECTED", "EXPIRED", "REVOKED"):
                if status == "SUCCEEDED":
                    return task.get("result") or {}
                raise WorkflowError(
                    "node_executor_failed",
                    f"{task.get('error_code') or status}",
                )
            await asyncio.sleep(0.01)
        await self.task_runtime.cancel(task_id, reason="workflow_node_timeout")
        raise WorkflowError("node_timeout", f"节点 {node_id} 执行超时")

    async def _approval_node(
        self, node: Mapping[str, Any], context: Mapping[str, Any], *, run_id: str, bot_id: str,
    ) -> Tuple[Any, str]:
        if self.taskbus is None:
            raise WorkflowError("runtime_required", "审批节点需要 TaskOrchestrator")
        config = node.get("config") or {}
        owner = str((context.get("inputs") or {}).get("owner_identity") or "")
        if not owner:
            raise WorkflowError("approval_owner_missing", "审批节点需要 inputs.owner_identity")
        capability = str(config.get("capability") or "workflow.approval")
        key = f"wf-{run_id}-approval-{node['id']}"
        created = self.taskbus.create(
            idempotency_key=key,
            channel="internal",
            capability=capability,
            request={"workflow_id": node.get("workflow_id", ""), "run_id": run_id,
                     "node_id": str(node["id"]), "reason": str(config.get("reason") or "")[:200]},
            owner_identity=owner,
            target=str(bot_id),
            approval_required=True,
        )
        task = created["task"]
        if str(task["status"]) == "CREATED":
            self.taskbus.transition(str(task["task_id"]), "VALIDATING")
            self.taskbus.transition(str(task["task_id"]), "PENDING_APPROVAL")
        raise _Pause(str(task["task_id"]), str(node["id"]), str(node.get("next") or ""), context)

    async def resume(
        self,
        run_id: str,
        *,
        approved: bool = True,
        approver_identity: str = "",
        actor: str = "",
        reason: str = "",
    ) -> Dict[str, Any]:
        run = self.run_record(run_id)
        if run is None:
            raise WorkflowError("run_not_found", "运行不存在", 404)
        checkpoint = run.get("checkpoint") or {}
        if str(run["status"]) == "awaiting_approval":
            task_id = str(checkpoint.get("approval_task_id") or "")
            if not task_id or self.taskbus is None:
                raise WorkflowError("approval_state_missing", "缺少绑定审批")
            if approved:
                self.taskbus.approve(
                    task_id, approver_identity=approver_identity or "", actor=actor
                )
                task = self.taskbus.get(task_id)
                # 审批范围按任务建单时记录的目标复核（与 TaskRuntime.approve 同约定）；
                # 不带目标的任务保持空清单指纹。
                recorded = [str(task.get("target") or "")] if str(task.get("target") or "") else []
                self.taskbus.approvals.authorize(task, targets=recorded, consume=True)
            else:
                self.taskbus.reject(
                    task_id, approver_identity=approver_identity or "", reason=reason or "rejected",
                    actor=actor,
                )
                self._set_run(run_id, status="cancelled", error_code="approval_rejected",
                              detail=str(reason)[:128], finished_at=float(self.clock()))
                admin_audit.record(
                    self.db, "workflow.resume", target=str(run["workflow_id"]),
                    detail=f"rejected:{run_id}", actor=actor,
                )
                return self.run_record(run_id) or {}
        elif str(run["status"]) != "running":
            raise WorkflowError("run_not_resumable", f"当前状态 {run['status']} 不可恢复", 409)
        if not checkpoint.get("next"):
            raise WorkflowError("checkpoint_missing", "没有可恢复的检查点")
        chosen = self.version(str(run["workflow_id"]), int(run["version"]))
        if chosen is None:
            raise WorkflowError("version_missing", "运行引用的版本不存在")
        admin_audit.record(
            self.db, "workflow.resume", target=str(run["workflow_id"]),
            detail=f"{run_id}:v{run['version']}", actor=actor,
        )
        context = checkpoint.get("context") if isinstance(checkpoint.get("context"), Mapping) else {}
        context.setdefault("inputs", run.get("inputs") or {})
        context.setdefault("steps", {})
        context.setdefault("output", None)
        return await self._drive(
            run_id, chosen["graph"], dict(context), depth=0,
            start_at=str(checkpoint["next"]), trace_id=str(run.get("trace_id") or ""),
        )

    # ------------------------------------------------------------- triggers
    async def fire_due(self, *, now: Optional[float] = None, limit: int = 50) -> Dict[str, Any]:
        moment = float(now if now is not None else self.clock())
        started: List[Dict[str, Any]] = []
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT * FROM workflow_versions_v2 WHERE status = 'published' ORDER BY workflow_id, version"
            ).fetchall()
        seen = set()
        for row in rows:
            wid = str(row["workflow_id"])
            if wid in seen:
                continue
            seen.add(wid)
            version = self._version_from_row(row)
            if len(started) >= limit:
                break
            nodes = _node_map(version["graph"])
            for node in nodes.values():
                if node.get("kind") != "trigger":
                    continue
                config = node.get("config") or {}
                interval = int(config.get("interval_seconds") or 0)
                if interval <= 0:
                    continue
                bucket = int(moment // interval)
                inserted = self._claim_trigger(wid, str(node["id"]), f"cron:{bucket}", moment, run_id="")
                if not inserted:
                    continue
                run = await self.start(
                    wid, version=version["version"],
                    inputs={"trigger": "cron", "bucket": bucket,
                            "owner_identity": str(config.get("owner_identity") or "")},
                    bot_id=str(config.get("bot_id") or ""),
                    trace_id=f"cron:{wid}:{node['id']}:{bucket}",
                )
                self._claim_trigger(wid, str(node["id"]), f"cron:{bucket}", moment,
                                    run_id=str(run.get("run_id") or ""), update=True)
                started.append(run)
        return {"ok": True, "started": started, "count": len(started)}

    async def trigger_event(
        self, workflow_id: str, event: str, *, inputs: Optional[Mapping[str, Any]] = None,
        dedupe_key: str = "", actor: str = "",
    ) -> Dict[str, Any]:
        wid = self._workflow_id(workflow_id)
        chosen = self.latest_version(wid)
        if chosen is None:
            raise WorkflowError("published_missing", "没有已发布版本", 404)
        nodes = _node_map(chosen["graph"])
        matched = [node for node in nodes.values()
                   if node.get("kind") == "trigger"
                   and str((node.get("config") or {}).get("event") or "") == str(event)]
        if not matched:
            raise WorkflowError("trigger_not_found", f"没有监听 {event!r} 的触发器", 404)
        trigger = matched[0]
        bucket = f"event:{event}:{dedupe_key or secrets.token_hex(6)}"
        if not self._claim_trigger(wid, str(trigger["id"]), bucket, float(self.clock()), run_id=""):
            raise WorkflowError("trigger_duplicate", "该事件已被消费", 409)
        config = trigger.get("config") or {}
        payload = dict(inputs or {})
        payload.setdefault("trigger", "event")
        payload.setdefault("event", event)
        payload.setdefault("owner_identity", str(config.get("owner_identity") or ""))
        run = await self.start(
            wid, version=chosen["version"], inputs=payload,
            bot_id=str(config.get("bot_id") or ""), trace_id=f"event:{wid}:{event}",
        )
        self._claim_trigger(wid, str(trigger["id"]), bucket, float(self.clock()),
                            run_id=str(run.get("run_id") or ""), update=True)
        admin_audit.record(
            self.db, "workflow.trigger", target=wid, detail=f"{event}:{run.get('run_id')}",
            actor=actor,
        )
        return run

    def _claim_trigger(self, workflow_id: str, node_id: str, bucket: str, moment: float,
                       *, run_id: str, update: bool = False) -> bool:
        if update:
            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE workflow_trigger_state SET run_id = ?, fired_at = ? "
                    "WHERE workflow_id = ? AND trigger_node = ? AND bucket = ?",
                    (run_id, moment, workflow_id, node_id, bucket),
                )
            return True
        try:
            with self.db.transaction() as conn:
                conn.execute(
                    "INSERT INTO workflow_trigger_state (workflow_id, trigger_node, bucket, "
                    "fired_at, run_id) VALUES (?, ?, ?, ?, ?)",
                    (workflow_id, node_id, bucket, moment, run_id),
                )
        except Exception:
            return False
        return True

    # ------------------------------------------------------------- records
    def run_record(self, run_id: str) -> Optional[Dict[str, Any]]:
        with self.db._lock:
            row = self.db.conn.execute(
                "SELECT * FROM workflow_run_records WHERE run_id = ?", (str(run_id),)
            ).fetchone()
        if row is None:
            return None
        record = dict(row)
        record["inputs"] = _json_load(record.pop("inputs_json", "{}"), {})
        record["checkpoint"] = _json_load(record.pop("checkpoint_json", "{}"), {})
        record["output"] = _json_load(record.pop("output_json", "{}"), {})
        return record

    def runs(self, *, workflow_id: str = "", status: str = "", limit: int = 50) -> List[Dict[str, Any]]:
        clauses = []
        params: List[Any] = []
        if workflow_id:
            clauses.append("workflow_id = ?")
            params.append(self._workflow_id(workflow_id))
        if status:
            if status not in RUN_STATUSES_V2:
                raise WorkflowError("status_invalid", f"未知运行状态 {status!r}", 400)
            clauses.append("status = ?")
            params.append(status)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        params.append(max(1, min(int(limit), 200)))
        with self.db._lock:
            rows = self.db.conn.execute(
                f"SELECT run_id FROM workflow_run_records{where} ORDER BY created_at DESC LIMIT ?",
                tuple(params),
            ).fetchall()
        return [item for item in (self.run_record(str(row["run_id"])) for row in rows) if item]

    def run_nodes(self, run_id: str) -> List[Dict[str, Any]]:
        with self.db._lock:
            rows = self.db.conn.execute(
                "SELECT * FROM workflow_run_nodes WHERE run_id = ? ORDER BY started_at, attempt",
                (str(run_id),),
            ).fetchall()
        out = []
        for row in rows:
            record = dict(row)
            record["input"] = _json_load(record.pop("input_json", "{}"), {})
            record["output"] = _json_load(record.pop("output_json", "{}"), {})
            out.append(record)
        return out

    def _set_run(self, run_id: str, **fields: Any) -> None:
        allowed = {"status", "checkpoint", "output", "error_code", "detail", "finished_at"}
        updates: Dict[str, Any] = {}
        for key, value in fields.items():
            if key not in allowed:
                continue
            if key == "checkpoint":
                updates["checkpoint_json"] = _json_dump(_clip_checkpoint(value))
            elif key == "output":
                updates["output_json"] = _json_dump(
                    dict(value) if isinstance(value, Mapping) else {"result": value}
                )
            else:
                updates[key] = value
        updates["updated_at"] = float(self.clock())
        columns = ", ".join(f"{key} = ?" for key in updates)
        with self.db.transaction() as conn:
            conn.execute(
                f"UPDATE workflow_run_records SET {columns} WHERE run_id = ?",
                (*updates.values(), str(run_id)),
            )

    def _set_checkpoint(self, run_id: str, checkpoint: Mapping[str, Any]) -> None:
        self._set_run(run_id, checkpoint=checkpoint)

    def _record_node(
        self, run_id: str, node_id: str, attempt: int, *, status: str, executor: str,
        input_doc: Mapping[str, Any], output_doc: Any = None, error_code: str = "",
        trace: str, started_at: float, finished_at: float = 0.0,
    ) -> None:
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO workflow_run_nodes (run_id, node_id, attempt, status, executor, "
                "input_json, output_json, error_code, trace_id, started_at, finished_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(run_id, node_id, attempt) "
                "DO UPDATE SET status = excluded.status, executor = excluded.executor, "
                "input_json = excluded.input_json, output_json = excluded.output_json, "
                "error_code = excluded.error_code, trace_id = excluded.trace_id, "
                "started_at = excluded.started_at, finished_at = excluded.finished_at",
                (
                    str(run_id), str(node_id), int(attempt), str(status)[:32],
                    str(executor)[:32], _json_dump(dict(input_doc or {})),
                    _json_dump(_jsonable(output_doc)), str(error_code)[:64],
                    str(trace)[:128], float(started_at), float(finished_at),
                ),
            )

    @property
    def _graph_nodes(self) -> Dict[str, Dict[str, Any]]:
        return getattr(self, "_active_nodes", {})

    def bind_graph(self, graph: Mapping[str, Any]) -> None:
        """运行前绑定节点表（内部使用；子工作流/并行共用）。"""
        self._active_nodes = _node_map(graph)

    @staticmethod
    def _workflow_id(value: str) -> str:
        text = str(value or "")
        if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._:-]{1,127}$", text):
            raise WorkflowError("workflow_id_invalid", "workflow_id 形状不合法", 400)
        return text


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return f"<{type(value).__name__}>"


__all__ = (
    "MAX_LOOP_ITERATIONS",
    "MAX_SUBWORKFLOW_DEPTH",
    "RUN_STATUSES_V2",
    "WORKFLOW_KINDS_V2",
    "WorkflowError",
    "WorkflowRuntime",
    "evaluate",
    "normalize_graph",
    "resolve",
)
