"""可视化零代码工作流：图谱 Schema、校验、执行与模板导入导出。

控制台画布只负责摆放节点与连线，保存前必须经过这里的两道闸：

* **结构闸**：``normalize_graph`` 把任意 JSON 收敛成固定形状——节点 id 唯一、边端点
  存在、触发器无入边、输出节点无出边、无环（Kahn + DFS 定位环路）、所有节点从触发器
  可达、每个分支最终落到输出节点；
* **策略闸**：工具节点在保存时算一次 ``check_resource``（只做判断、不碰磁盘），执行时
  再算一次。默认拒绝：画像白名单没有放行的资源永远拿不到策略决定 ``allowed=True``，
  执行器根本不会被调用。

执行模型是离线、可注入执行器的：AI 专家与工具节点的内容必须由调用方提供
（``expert_executor`` / ``tool_executor`` 或请求里的 ``expert_outputs`` /
``tool_outputs``），引擎本身不伪造模型输出。执行器返回的一切文本都按不可信数据处理：
先 ``sanitize_tool_output`` 去掉隐藏层与伪造控制帧，再以不可信边界传入下游；最终交付物
用 ``sanitize_tool_text`` 出品，绝不把内部边界发给用户。
"""

from __future__ import annotations

import asyncio
import copy
import hashlib
import inspect
import json
import math
import re
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from . import output_guard
from .cron_expr import CronError, parse_cron, validate_timezone
from .orchestrator import normalize_profile
from .resource_policy import PolicyDecision, check_resource, default_operation
from .safe_regex import SafeRegexError, is_soft_match, validate_pattern

WORKFLOW_SCHEMA = "popopx.workflow.v1"
WORKFLOW_KINDS = (
    "trigger_message",
    "trigger_schedule",
    "ai_expert",
    "tool",
    "approval",
    "output",
)
TOOL_RESOURCE_KINDS = ("file", "command", "domain")
OUTPUT_FORMATS = ("text", "markdown", "json")
TRIGGER_MATCHES = ("any", "contains", "prefix", "regex")

MAX_NODES = 64
MAX_EDGES = 256
MAX_TITLE_CHARS = 120
MAX_TEXT_CHARS = 8000
MAX_RESOURCE_CHARS = 2048
MAX_PREVIEW_CHARS = 500
RUN_OUTPUT_MAX_CHARS = 200000
#: 单节点执行器超时（秒）；同步执行器在线程里跑，超时只丢弃结果、不杀线程。
NODE_TIMEOUT_SECONDS = 30.0
#: 整次执行的墙钟预算（秒）；每个节点开始前检查，超时即失败并保留已有轨迹。
WORKFLOW_TIMEOUT_SECONDS = 120.0
#: 触发消息单条上限；超长输入直接拒绝而不是悄悄截断匹配语义。
MAX_INPUT_TEXT_CHARS = 65536

_RUN_OK = "succeeded"
_RUN_AWAITING = "awaiting_user"
_RUN_FAILED = "failed"
_RUN_CANCELLED = "cancelled"
_RESULT_STATUSES = ("succeeded", "skipped")

_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_TEMPLATE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,63}$")
TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "workflow_templates"
MAX_TEMPLATE_BYTES = 512000


class WorkflowError(ValueError):
    """Schema/策略/执行错误；``code`` 是给 API 与画布显示机的稳定错误码。"""

    def __init__(self, code: str, message: str, *, node_id: str = "", detail: Any = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.node_id = node_id
        self.detail = detail

    def as_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "node_id": self.node_id,
            "detail": self.detail,
        }


# --------------------------------------------------------------------- helpers
def _text(value: Any, limit: int, default: str = "") -> str:
    text = str(value if value is not None else "").strip()
    return text[:limit] if text else default


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _number(value: Any, default: float = 0.0) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result if math.isfinite(result) else default


def _canonical(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise WorkflowError("unserializable", f"工作流内容不可序列化：{exc}") from exc


def graph_digest(graph: Mapping[str, Any], profile: Optional[Mapping[str, Any]]) -> str:
    body = _canonical({"graph": graph, "profile": profile or {}})
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ validation
def _node_config(kind: str, raw: Mapping[str, Any], node_id: str) -> Dict[str, Any]:
    config = dict(raw)
    if kind in ("trigger_message", "trigger_schedule"):
        if kind == "trigger_message":
            match = _text(config.get("match"), 16, "any").lower()
            if match not in TRIGGER_MATCHES:
                raise WorkflowError(
                    "bad_config",
                    f"消息触发器 {node_id} 的 match 必须是 {TRIGGER_MATCHES}",
                    node_id=node_id,
                )
            pattern = _text(config.get("pattern"), 512)
            if match != "any" and not pattern:
                raise WorkflowError(
                    "bad_config",
                    f"消息触发器 {node_id} 需要 pattern（match={match}）",
                    node_id=node_id,
                )
            if match == "regex" and pattern:
                try:
                    validate_pattern(pattern)
                except SafeRegexError as exc:
                    raise WorkflowError(
                        "bad_config",
                        f"消息触发器 {node_id} 的正则不可用：{exc.description}",
                        node_id=node_id,
                    ) from exc
            return {"match": match, "pattern": pattern}
        cron = _text(config.get("cron"), 64)
        try:
            parse_cron(cron)
        except CronError as exc:
            raise WorkflowError(
                "bad_config",
                f"定时触发器 {node_id} 的 cron 不可用：{exc.description}",
                node_id=node_id,
            ) from exc
        timezone_name = _text(config.get("timezone"), 64, "UTC") or "UTC"
        try:
            validate_timezone(timezone_name)
        except CronError as exc:
            raise WorkflowError(
                "bad_config",
                f"定时触发器 {node_id} 的时区不可用：{exc.description}",
                node_id=node_id,
            ) from exc
        return {"cron": cron, "timezone": timezone_name}
    if kind == "ai_expert":
        prompt = _text(config.get("prompt"), MAX_TEXT_CHARS)
        if not prompt:
            raise WorkflowError(
                "bad_config", f"AI 专家节点 {node_id} 需要 prompt", node_id=node_id
            )
        return {
            "prompt": prompt,
            "expert": _text(config.get("expert"), 64, "general") or "general",
            "output_key": _text(config.get("output_key"), 64, node_id) or node_id,
        }
    if kind == "tool":
        tool = _text(config.get("tool"), 64)
        if not tool or not re.match(r"^[a-z][a-z0-9_.\-]{1,63}$", tool):
            raise WorkflowError(
                "bad_config", f"工具节点 {node_id} 需要合法的工具名", node_id=node_id
            )
        resource_kind = _text(config.get("resource_kind"), 16).lower()
        if resource_kind not in TOOL_RESOURCE_KINDS:
            raise WorkflowError(
                "bad_config",
                f"工具节点 {node_id} 的 resource_kind 必须是 {TOOL_RESOURCE_KINDS}",
                node_id=node_id,
            )
        resource = _text(config.get("resource"), MAX_RESOURCE_CHARS)
        if not resource:
            raise WorkflowError(
                "bad_config", f"工具节点 {node_id} 需要资源值", node_id=node_id
            )
        operation = _text(config.get("operation"), 16).lower() or default_operation(resource_kind)
        return {
            "tool": tool,
            "resource_kind": resource_kind,
            "resource": resource,
            "operation": operation,
            "base_dir": _text(config.get("base_dir"), MAX_RESOURCE_CHARS),
            "output_key": _text(config.get("output_key"), 64, node_id) or node_id,
        }
    if kind == "approval":
        return {
            "prompt": _text(config.get("prompt"), MAX_TEXT_CHARS, "确认执行结果并交付") or "确认执行结果并交付",
            "approver": _text(config.get("approver"), 64, "owner") or "owner",
        }
    format_name = _text(config.get("format"), 16, "text").lower()
    if format_name not in OUTPUT_FORMATS:
        raise WorkflowError(
            "bad_config",
            f"输出节点 {node_id} 的 format 必须是 {OUTPUT_FORMATS}",
            node_id=node_id,
        )
    return {
        "format": format_name,
        "title": _text(config.get("title"), MAX_TITLE_CHARS),
        "channel": _text(config.get("channel"), 64, "chat") or "chat",
    }


def _position(raw: Any) -> Dict[str, float]:
    source = _mapping(raw)
    return {
        "x": round(max(0.0, min(_number(source.get("x"), 0.0), 4000.0)), 1),
        "y": round(max(0.0, min(_number(source.get("y"), 0.0), 4000.0)), 1),
    }


def _find_cycle(adjacency: Mapping[str, List[str]]) -> List[str]:
    """DFS 找一条真实环路（Kahn 剩余集合还包含环的下游节点，不适合当证据）。"""
    state: Dict[str, int] = {}
    stack: List[str] = []

    def visit(node: str) -> Optional[List[str]]:
        state[node] = 1
        stack.append(node)
        for target in adjacency.get(node, []):
            if state.get(target) == 1:
                index = stack.index(target)
                return stack[index:] + [target]
            if state.get(target, 0) == 0:
                found = visit(target)
                if found:
                    return found
        stack.pop()
        state[node] = 2
        return None

    for node in adjacency:
        if state.get(node, 0) == 0:
            found = visit(node)
            if found:
                return found
    return []


def normalize_graph(raw: Any) -> Dict[str, Any]:
    """收敛并校验工作流图谱；任何结构错误都以 :class:`WorkflowError` 抛出。"""
    graph = _mapping(raw)
    raw_nodes = graph.get("nodes")
    raw_edges = graph.get("edges", [])
    if not isinstance(raw_nodes, Sequence) or isinstance(raw_nodes, (str, bytes)) or not raw_nodes:
        raise WorkflowError("empty_graph", "工作流至少需要一个节点")
    if not isinstance(raw_edges, Sequence) or isinstance(raw_edges, (str, bytes)):
        raise WorkflowError("bad_edges", "edges 必须是数组")
    if len(raw_nodes) > MAX_NODES:
        raise WorkflowError("graph_too_large", f"节点数超过上限 {MAX_NODES}")
    if len(raw_edges) > MAX_EDGES:
        raise WorkflowError("graph_too_large", f"连线数超过上限 {MAX_EDGES}")

    nodes: List[Dict[str, Any]] = []
    seen: Dict[str, str] = {}
    for index, raw_node in enumerate(raw_nodes):
        node = _mapping(raw_node)
        node_id = _text(node.get("id"), 64)
        if not node_id or not _ID_RE.match(node_id):
            raise WorkflowError("bad_node_id", f"第 {index + 1} 个节点 id 非法：{node_id!r}")
        if node_id in seen:
            raise WorkflowError("duplicate_node", f"节点 id 重复：{node_id}", node_id=node_id)
        kind = _text(node.get("kind"), 32)
        if kind not in WORKFLOW_KINDS:
            raise WorkflowError(
                "bad_node_kind", f"节点 {node_id} 的类型 {kind!r} 不在 {WORKFLOW_KINDS}", node_id=node_id
            )
        seen[node_id] = kind
        nodes.append(
            {
                "id": node_id,
                "kind": kind,
                "title": _text(node.get("title"), MAX_TITLE_CHARS, node_id) or node_id,
                "config": _node_config(kind, _mapping(node.get("config")), node_id),
                "position": _position(node.get("position")),
            }
        )

    edges: List[Dict[str, str]] = []
    edge_seen = set()
    incoming: Dict[str, int] = {node["id"]: 0 for node in nodes}
    outgoing: Dict[str, int] = {node["id"]: 0 for node in nodes}
    adjacency: Dict[str, List[str]] = {node["id"]: [] for node in nodes}
    for index, raw_edge in enumerate(raw_edges):
        edge = _mapping(raw_edge)
        source = _text(edge.get("source"), 64)
        target = _text(edge.get("target"), 64)
        if source not in seen or target not in seen:
            raise WorkflowError(
                "bad_edge",
                f"第 {index + 1} 条连线端点不存在：{source!r} → {target!r}",
            )
        if source == target:
            raise WorkflowError("self_loop", f"节点 {source} 不能连向自己", node_id=source)
        key = (source, target)
        if key in edge_seen:
            raise WorkflowError("duplicate_edge", f"重复连线 {source} → {target}")
        edge_seen.add(key)
        edges.append({"source": source, "target": target, "label": _text(edge.get("label"), 64)})
        incoming[target] += 1
        outgoing[source] += 1
        adjacency[source].append(target)

    for node in nodes:
        node_id = node["id"]
        kind = node["kind"]
        if kind.startswith("trigger_") and incoming[node_id]:
            raise WorkflowError(
                "trigger_has_input", f"触发器 {node_id} 不能有入边", node_id=node_id
            )
        if kind == "output" and outgoing[node_id]:
            raise WorkflowError("output_has_output", f"输出节点 {node_id} 不能有出边", node_id=node_id)
        if kind != "output" and outgoing[node_id] == 0:
            raise WorkflowError(
                "dangling_node", f"节点 {node_id} 没有后续节点，分支必须落到输出节点", node_id=node_id
            )
        if kind.startswith("trigger_") and outgoing[node_id] == 0:
            raise WorkflowError(
                "dangling_trigger", f"触发器 {node_id} 没有后续节点", node_id=node_id
            )

    triggers = [node["id"] for node in nodes if node["kind"].startswith("trigger_")]
    outputs = [node["id"] for node in nodes if node["kind"] == "output"]
    if not triggers:
        raise WorkflowError("no_trigger", "工作流至少需要一个触发器")
    if not outputs:
        raise WorkflowError("no_output", "工作流至少需要一个输出节点")

    indegree = dict(incoming)
    queue = [node["id"] for node in nodes if indegree[node["id"]] == 0]
    order: List[str] = []
    while queue:
        current = queue.pop(0)
        order.append(current)
        for target in adjacency[current]:
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    if len(order) != len(nodes):
        cycle = _find_cycle(adjacency)
        raise WorkflowError(
            "cycle_detected",
            f"工作流存在环路：{' → '.join(cycle)}",
            node_id=cycle[0] if cycle else "",
            detail={"cycle": cycle, "blocked": sorted(set(seen) - set(order))},
        )

    reachable = set()
    stack = list(triggers)
    while stack:
        current = stack.pop()
        if current in reachable:
            continue
        reachable.add(current)
        stack.extend(adjacency[current])
    unreachable = [node["id"] for node in nodes if node["id"] not in reachable]
    if unreachable:
        raise WorkflowError(
            "unreachable_node",
            f"节点无法从任何触发器到达：{', '.join(unreachable)}",
            node_id=unreachable[0],
            detail={"nodes": unreachable},
        )

    return {"nodes": nodes, "edges": edges, "_order": order}


def public_graph(graph: Mapping[str, Any]) -> Dict[str, Any]:
    """去掉内部字段后的图谱（写库、导出、回显都用它）。"""
    return {
        "nodes": [copy.deepcopy(node) for node in graph.get("nodes", [])],
        "edges": [copy.deepcopy(edge) for edge in graph.get("edges", [])],
    }


def _policy_decisions(graph: Mapping[str, Any], profile: Optional[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    decisions: List[Dict[str, Any]] = []
    for node in graph.get("nodes", []):
        if node.get("kind") != "tool":
            continue
        config = node.get("config") or {}
        decision: PolicyDecision = check_resource(
            profile,
            config.get("resource_kind", ""),
            config.get("resource", ""),
            operation=config.get("operation", ""),
            base_dir=config.get("base_dir", ""),
        )
        entry = decision.as_dict()
        entry["node_id"] = node.get("id", "")
        entry["tool"] = config.get("tool", "")
        decisions.append(entry)
    return decisions


def validate_workflow(
    graph: Any,
    profile: Optional[Mapping[str, Any]] = None,
    *,
    schema_version: str = WORKFLOW_SCHEMA,
) -> Dict[str, Any]:
    """返回可直接回显给画布的校验报告；结构错误不抛异常。"""
    errors: List[Dict[str, Any]] = []
    normalized: Optional[Dict[str, Any]] = None
    try:
        if schema_version != WORKFLOW_SCHEMA:
            raise WorkflowError(
                "bad_schema", f"schema 必须是 {WORKFLOW_SCHEMA}，收到 {schema_version!r}"
            )
        normalized = normalize_graph(graph)
    except WorkflowError as exc:
        errors.append(exc.as_dict())
    if normalized is None:
        return {
            "valid": False,
            "runnable": False,
            "errors": errors,
            "warnings": [],
            "policy": [],
            "order": [],
            "stats": {},
        }
    canonical_profile = normalize_profile(profile)
    policy = _policy_decisions(normalized, canonical_profile)
    warnings = [
        {
            "code": "policy_denied",
            "node_id": item["node_id"],
            "message": f"工具节点 {item['node_id']} 的资源未获 ExecutionProfile 白名单放行（{item['reason']}）",
        }
        for item in policy
        if not item["allowed"]
    ]
    return {
        "valid": True,
        "runnable": not warnings,
        "errors": [],
        "warnings": warnings,
        "policy": policy,
        "order": normalized["_order"],
        "stats": {
            "nodes": len(normalized["nodes"]),
            "edges": len(normalized["edges"]),
            "triggers": sum(1 for n in normalized["nodes"] if n["kind"].startswith("trigger_")),
            "outputs": sum(1 for n in normalized["nodes"] if n["kind"] == "output"),
        },
        "digest": graph_digest(public_graph(normalized), canonical_profile),
    }


# --------------------------------------------------------------- templates
def default_template() -> Dict[str, Any]:
    """画布「新建示例」：消息触发 → AI 专家 → 工具 → 人工审批 → 交付物。

    工具节点故意指向一个未在空画像里放行的域名：默认拒绝策略会把它标成不可执行，
    操作者必须在 ExecutionProfile 里显式加入白名单后才能真正运行。
    """
    return {
        "schema": WORKFLOW_SCHEMA,
        "name": "会议纪要助手",
        "description": "收到消息后由 AI 专家整理要点，调用白名单工具补充资料，主人审批后输出纪要。",
        "profile": {},
        "graph": {
            "nodes": [
                {
                    "id": "start",
                    "kind": "trigger_message",
                    "title": "收到消息",
                    "config": {"match": "any"},
                    "position": {"x": 40, "y": 160},
                },
                {
                    "id": "expert",
                    "kind": "ai_expert",
                    "title": "AI 专家",
                    "config": {"prompt": "根据用户消息整理一份会议纪要草稿。", "expert": "assistant"},
                    "position": {"x": 260, "y": 160},
                },
                {
                    "id": "tool",
                    "kind": "tool",
                    "title": "白名单工具",
                    "config": {
                        "tool": "web.fetch",
                        "resource_kind": "domain",
                        "resource": "api.example.com",
                        "operation": "connect",
                    },
                    "position": {"x": 480, "y": 160},
                },
                {
                    "id": "approve",
                    "kind": "approval",
                    "title": "主人审批",
                    "config": {"prompt": "确认纪要内容并交付？", "approver": "owner"},
                    "position": {"x": 700, "y": 160},
                },
                {
                    "id": "deliver",
                    "kind": "output",
                    "title": "交付纪要",
                    "config": {"format": "markdown", "title": "会议纪要", "channel": "chat"},
                    "position": {"x": 920, "y": 160},
                },
            ],
            "edges": [
                {"source": "start", "target": "expert"},
                {"source": "expert", "target": "tool"},
                {"source": "tool", "target": "approve"},
                {"source": "approve", "target": "deliver"},
            ],
        },
    }


def _template_order(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    try:
        return max(0, min(int(value), 1_000_000))
    except (TypeError, ValueError):
        return 0


def load_workflow_template(template_id: str) -> Dict[str, Any]:
    """从 ``studio/workflow_templates/<id>.json`` 读取并校验行业模板。

    模板必须是 ``popopx.workflow.v1``、只含已实现节点，并通过结构/策略校验；
    任何失败都抛 :class:`WorkflowError`，不会把半坏的图交给调用方。
    """
    key = str(template_id or "").strip()
    if not _TEMPLATE_ID_RE.fullmatch(key):
        raise WorkflowError("template_invalid", f"模板 id 不合法：{key!r}")
    path = TEMPLATE_DIR / f"{key}.json"
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise WorkflowError("template_missing", f"模板 {key} 不存在", detail={"template_id": key}) from None
    except OSError as exc:
        raise WorkflowError("template_unreadable", f"模板 {key} 读取失败：{exc}") from None
    if len(raw) > MAX_TEMPLATE_BYTES:
        raise WorkflowError("template_too_large", f"模板 {key} 超过 {MAX_TEMPLATE_BYTES} 字节")
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise WorkflowError("template_invalid", f"模板 {key} 不是合法 UTF-8 JSON：{exc}") from None
    if not isinstance(document, Mapping):
        raise WorkflowError("template_invalid", f"模板 {key} 根节点必须是对象")
    imported = import_workflow(document)
    report = validate_workflow(imported["graph"], imported["profile"])
    if not report["valid"]:
        first = report["errors"][0] if report["errors"] else {"code": "invalid", "message": "未知结构错误"}
        raise WorkflowError(
            "template_invalid",
            f"模板 {key} 未通过校验：{first.get('message', '')}",
            node_id=str(first.get("node_id") or ""),
            detail={"template_id": key, "validation": report},
        )
    return {
        **imported,
        "id": key,
        "industry": _text(document.get("industry"), 120),
        "order": _template_order(document.get("order")),
        "validation": report,
    }


def list_workflow_templates() -> List[Dict[str, Any]]:
    """返回模板目录摘要（按 ``order``、``id`` 排序）；坏模板直接报错而不是跳过。"""
    items: List[Dict[str, Any]] = []
    if not TEMPLATE_DIR.is_dir():
        return items
    for path in sorted(TEMPLATE_DIR.glob("*.json")):
        if path.name.startswith("."):
            continue
        template = load_workflow_template(path.stem)
        graph = template["graph"]
        items.append(
            {
                "id": template["id"],
                "name": template["name"],
                "description": template["description"],
                "industry": template["industry"],
                "order": template["order"],
                "schema": template["schema_version"],
                "nodes": len(graph["nodes"]),
                "edges": len(graph["edges"]),
                "kinds": sorted({node["kind"] for node in graph["nodes"]}),
                "digest": template["validation"]["digest"],
                "runnable": template["validation"]["runnable"],
            }
        )
    items.sort(key=lambda item: (item["order"], item["id"]))
    return items


def export_workflow(record: Mapping[str, Any]) -> Dict[str, Any]:
    """数据库记录 → 可下载的 JSON 模板（节点坐标一并导出，导入可原样复现画布）。"""
    return {
        "schema": record.get("schema_version") or WORKFLOW_SCHEMA,
        "name": record.get("name", ""),
        "description": record.get("description", ""),
        "profile": record.get("profile") or {},
        "graph": public_graph(record.get("graph") or {}),
    }


def import_workflow(payload: Any) -> Dict[str, Any]:
    """解析导入模板；返回建库参数，名称/描述缺失时给出可读默认值。"""
    root = _mapping(payload)
    template = root.get("workflow") if isinstance(root.get("workflow"), Mapping) else root
    schema = _text(template.get("schema"), 64, WORKFLOW_SCHEMA) or WORKFLOW_SCHEMA
    if schema != WORKFLOW_SCHEMA:
        raise WorkflowError("bad_schema", f"schema 必须是 {WORKFLOW_SCHEMA}，收到 {schema!r}")
    graph = template.get("graph")
    if not isinstance(graph, Mapping):
        raise WorkflowError("bad_graph", "导入模板缺少 graph 对象")
    size = len(_canonical(graph).encode("utf-8"))
    if size > 400000:
        raise WorkflowError("graph_too_large", f"图谱 JSON 超过 400000 字节（实际 {size}）")
    normalized = normalize_graph(graph)
    profile = normalize_profile(template.get("profile"))
    return {
        "schema_version": WORKFLOW_SCHEMA,
        "name": _text(template.get("name"), MAX_TITLE_CHARS, "导入的工作流") or "导入的工作流",
        "description": _text(template.get("description"), 2000),
        "graph": public_graph(normalized),
        "profile": profile,
    }


# ------------------------------------------------------------------ execution
def _as_text(result: Any) -> str:
    if isinstance(result, str):
        return result
    if isinstance(result, Mapping):
        for key in ("text", "output", "content", "result"):
            value = result.get(key)
            if isinstance(value, str):
                return value
        try:
            return json.dumps(result, ensure_ascii=False, sort_keys=True, default=str)
        except (TypeError, ValueError):
            return str(result)
    return str(result)


async def _maybe_await(value: Any) -> Any:
    if hasattr(value, "__await__"):
        return await value
    return value


def _clean_untrusted(result: Any, *, source: str) -> Tuple[str, str]:
    """执行器结果 → (可读文本, 带边界的上下文块)。两者都先剥隐藏层。"""
    text = output_guard.sanitize_untrusted_text(
        _as_text(result), max_chars=output_guard.TOOL_OUTPUT_MAX_CHARS
    )
    wrapped = output_guard.sanitize_tool_output(text, source=source)
    return text, wrapped


class WorkflowEngine:
    """按拓扑序执行图谱；审批节点在缺少审批人时挂起为 ``awaiting_user``。

    ``expert_executor`` / ``tool_executor`` 是 ``async`` 或同步可调用对象，入参是一个
    只读请求字典（节点配置 + 上游文本），返回值可以是字符串或含 ``text`` 的映射。
    引擎从不自带模型或 MCP 客户端：缺执行器时节点失败并给出 ``*_executor_missing``，
    由调用方决定接哪个后端，绝不静默伪造内容。
    """

    def __init__(
        self,
        *,
        expert_executor: Optional[Callable[[Dict[str, Any]], Any]] = None,
        tool_executor: Optional[Callable[[Dict[str, Any]], Any]] = None,
        approver: Optional[Callable[[Dict[str, Any]], Any]] = None,
        clock: Callable[[], float] = time.time,
        node_timeout: float = NODE_TIMEOUT_SECONDS,
        total_timeout: float = WORKFLOW_TIMEOUT_SECONDS,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> None:
        self.expert_executor = expert_executor
        self.tool_executor = tool_executor
        self.approver = approver
        self.clock = clock
        self.node_timeout = max(0.05, float(node_timeout))
        self.total_timeout = max(0.1, float(total_timeout))
        self.cancel_check = cancel_check

    async def _invoke(self, fn: Callable[[Dict[str, Any]], Any], request: Dict[str, Any],
                      *, node_id: str) -> Any:
        """执行器统一入口：协程直接等待，同步函数丢进线程，两者都受节点超时约束。"""

        async def call() -> Any:
            if inspect.iscoroutinefunction(fn):
                return await fn(request)
            return await _maybe_await(await asyncio.to_thread(fn, request))

        try:
            return await asyncio.wait_for(call(), timeout=self.node_timeout)
        except asyncio.TimeoutError as exc:
            raise WorkflowError(
                "node_timeout",
                f"节点 {node_id} 执行超过 {self.node_timeout:g} 秒",
                node_id=node_id,
            ) from exc

    def _cancelled(self) -> bool:
        if self.cancel_check is None:
            return False
        try:
            return bool(self.cancel_check())
        except Exception:  # noqa: BLE001 - 取消探针失败不能反过来拖垮执行
            return False

    async def execute(
        self,
        graph: Any,
        *,
        profile: Optional[Mapping[str, Any]] = None,
        inputs: Optional[Mapping[str, Any]] = None,
        workflow_id: str = "",
        run_id: str = "",
        resume_state: Optional[Mapping[str, Any]] = None,
        resume_from: str = "",
        approval_decision: Optional[bool] = None,
    ) -> Dict[str, Any]:
        normalized = normalize_graph(graph)
        canonical_profile = normalize_profile(profile)
        nodes = {node["id"]: node for node in normalized["nodes"]}
        adjacency = {node["id"]: [] for node in normalized["nodes"]}
        predecessors = {node["id"]: [] for node in normalized["nodes"]}
        for edge in normalized["edges"]:
            adjacency[edge["source"]].append(edge["target"])
            predecessors[edge["target"]].append(edge["source"])

        payload = _mapping(inputs)
        message_text = str(payload.get("message") or "")
        if len(message_text) > MAX_INPUT_TEXT_CHARS:
            raise WorkflowError(
                "input_too_large",
                f"触发消息超过 {MAX_INPUT_TEXT_CHARS} 字符上限",
            )
        state: Dict[str, Dict[str, Any]] = {}
        trace: List[Dict[str, Any]] = []
        if resume_state:
            raw_results = _mapping(resume_state.get("nodes"))
            for node_id, result in raw_results.items():
                if node_id not in nodes or not isinstance(result, Mapping):
                    raise WorkflowError("bad_resume", f"恢复状态包含未知节点 {node_id!r}")
                if result.get("status") not in _RESULT_STATUSES:
                    raise WorkflowError("bad_resume", f"节点 {node_id} 的恢复状态非法")
                state[node_id] = dict(result)
            for node_id in normalized["_order"]:
                if node_id in state:
                    trace.append(self._trace_entry(nodes[node_id], state[node_id]))
        if resume_from:
            if resume_from not in nodes or nodes[resume_from]["kind"] != "approval":
                raise WorkflowError("bad_resume", f"恢复点 {resume_from!r} 不是审批节点")
            if resume_from in state:
                raise WorkflowError("bad_resume", f"审批节点 {resume_from} 已执行过")
            if approval_decision is None:
                raise WorkflowError("bad_resume", "恢复审批必须给出 approval_decision")

        digests = graph_digest(public_graph(normalized), canonical_profile)
        if resume_state and resume_state.get("digest") not in (None, digests):
            raise WorkflowError("workflow_changed", "工作流在审批期间被修改，拒绝按旧轨迹恢复")

        awaiting: Optional[str] = None
        failure: Optional[Dict[str, Any]] = None
        order = normalized["_order"]
        started_at = self.clock()
        deadline = started_at + self.total_timeout

        for position, node_id in enumerate(order):
            if awaiting or failure:
                break
            if self._cancelled():
                failure = WorkflowError("cancelled_by_user", "工作流已被取消")
                break
            if self.clock() > deadline:
                failure = WorkflowError(
                    "workflow_timeout",
                    f"工作流执行超过 {self.total_timeout:g} 秒总预算",
                )
                break
            node = nodes[node_id]
            if node_id in state:
                continue
            kind = node["kind"]
            upstream_ids = predecessors[node_id]
            upstream = {pid: state[pid] for pid in upstream_ids}
            blocked = [pid for pid in upstream_ids if state[pid].get("status") != "succeeded"]
            if blocked:
                state[node_id] = self._result(node, "skipped", text="", key=node_id, reason="upstream_skipped")
                trace.append(self._trace_entry(node, state[node_id]))
                continue
            try:
                if kind == "trigger_message":
                    message = message_text
                    if not self._message_matches(node["config"], message):
                        raise WorkflowError(
                            "trigger_no_match",
                            f"消息触发器 {node_id} 未命中：{node['config'].get('match')}",
                            node_id=node_id,
                        )
                    text = message or "（空消息）"
                    state[node_id] = self._result(node, "succeeded", text=text, key=node_id)
                elif kind == "trigger_schedule":
                    fired = str(payload.get("trigger") or "manual")
                    state[node_id] = self._result(
                        node,
                        "succeeded",
                        text=f"定时触发已点火（{fired}，{node['config'].get('cron')}）",
                        key=node_id,
                        data={"trigger": fired, "cron": node["config"].get("cron")},
                    )
                elif kind == "ai_expert":
                    text = await self._run_expert(node, upstream, payload, workflow_id)
                    state[node_id] = self._result(node, "succeeded", text=text, key=node["config"]["output_key"])
                elif kind == "tool":
                    text = await self._run_tool(node, upstream, payload, canonical_profile, workflow_id, run_id)
                    state[node_id] = self._result(node, "succeeded", text=text, key=node["config"]["output_key"])
                elif kind == "approval":
                    request = {
                        "node": copy.deepcopy(node),
                        "workflow_id": workflow_id,
                        "run_id": run_id,
                        "prompt": node["config"].get("prompt", ""),
                        "approver": node["config"].get("approver", "owner"),
                        "upstream": {
                            pid: self._preview(state[pid].get("text", "")) for pid in upstream_ids
                        },
                    }
                    if resume_from == node_id:
                        approved = bool(approval_decision)
                    elif self.approver is not None:
                        approved = bool(await self._invoke(self.approver, request, node_id=node_id))
                    else:
                        awaiting = node_id
                        break
                    if not approved:
                        return self._finish(
                            _RUN_CANCELLED,
                            state,
                            trace,
                            normalized,
                            payload,
                            profile=canonical_profile,
                            error=WorkflowError(
                                "approval_denied",
                                f"审批节点 {node_id} 被拒绝",
                                node_id=node_id,
                            ),
                            started_at=started_at,
                        )
                    state[node_id] = self._result(
                        node,
                        "succeeded",
                        text=f"已由 {node['config'].get('approver', 'owner')} 审批通过",
                        key=node_id,
                        data={"approved": True, "approver": node["config"].get("approver", "owner")},
                    )
                else:  # output
                    deliverable = self._deliverable(node, upstream)
                    state[node_id] = self._result(
                        node,
                        "succeeded",
                        text=deliverable["text"],
                        key=node_id,
                        data=deliverable,
                    )
            except WorkflowError as exc:
                failure = exc
                state[node_id] = self._result(
                    node, "failed", text="", key=node_id, reason=exc.code
                )
                trace.append(self._trace_entry(node, state[node_id]))
                break
            trace.append(self._trace_entry(node, state[node_id]))

        if awaiting:
            pending = {
                "status": _RUN_AWAITING,
                "awaiting_node": awaiting,
                "trace": trace,
                "state": state,
                "deliverable": self._deliverable_from_state(normalized, state),
                "error": None,
                "digest": digests,
                "elapsed_ms": round((self.clock() - started_at) * 1000, 1),
            }
            return pending
        if failure:
            status = _RUN_CANCELLED if failure.code == "cancelled_by_user" else _RUN_FAILED
            return self._finish(
                status,
                state,
                trace,
                normalized,
                payload,
                profile=canonical_profile,
                error=failure,
                started_at=started_at,
            )
        return self._finish(
            _RUN_OK,
            state,
            trace,
            normalized,
            payload,
            profile=canonical_profile,
            error=None,
            started_at=started_at,
        )

    # ------------------------------------------------------------------ steps
    @staticmethod
    def _message_matches(config: Mapping[str, Any], message: str) -> bool:
        match = str(config.get("match") or "any")
        pattern = str(config.get("pattern") or "")
        if match == "any":
            return True
        if match == "contains":
            return pattern in message
        if match == "prefix":
            return message.startswith(pattern)
        if match == "regex":
            # 静态闸交给保存期；运行期再兜一层真超时，坏模式一律按不命中处理。
            return is_soft_match(pattern, message)
        return False

    async def _run_expert(
        self,
        node: Mapping[str, Any],
        upstream: Mapping[str, Mapping[str, Any]],
        payload: Mapping[str, Any],
        workflow_id: str,
    ) -> str:
        supplied = _mapping(payload.get("expert_outputs"))
        node_id = node["id"]
        if node_id in supplied:
            raw = supplied[node_id]
        elif self.expert_executor is not None:
            request = {
                "node": copy.deepcopy(dict(node)),
                "prompt": node["config"].get("prompt", ""),
                "expert": node["config"].get("expert", "general"),
                "workflow_id": workflow_id,
                "upstream": {
                    pid: self._wrapped_context(result) for pid, result in upstream.items()
                },
            }
            raw = await self._invoke(self.expert_executor, request, node_id=node_id)
        else:
            raise WorkflowError(
                "expert_executor_missing",
                f"AI 专家节点 {node_id} 没有执行器，也没有随请求提供 expert_outputs",
                node_id=node_id,
            )
        text, _wrapped = _clean_untrusted(raw, source=f"ai_expert:{node_id}")
        if not text.strip():
            raise WorkflowError(
                "expert_empty_output", f"AI 专家节点 {node_id} 返回空内容", node_id=node_id
            )
        return text

    async def _run_tool(
        self,
        node: Mapping[str, Any],
        upstream: Mapping[str, Mapping[str, Any]],
        payload: Mapping[str, Any],
        profile: Mapping[str, Any],
        workflow_id: str,
        run_id: str,
    ) -> str:
        node_id = node["id"]
        config = node["config"]
        decision = check_resource(
            profile,
            config.get("resource_kind", ""),
            config.get("resource", ""),
            operation=config.get("operation", ""),
            base_dir=config.get("base_dir", ""),
        )
        if not decision.allowed:
            raise WorkflowError(
                "policy_denied",
                f"工具节点 {node_id} 被默认拒绝策略挡下：{decision.reason}",
                node_id=node_id,
                detail=decision.as_dict(),
            )
        supplied = _mapping(payload.get("tool_outputs"))
        if node_id in supplied:
            raw = supplied[node_id]
        elif self.tool_executor is not None:
            request = {
                "node": copy.deepcopy(dict(node)),
                "tool": config.get("tool", ""),
                "resource_kind": config.get("resource_kind", ""),
                "resource": config.get("resource", ""),
                "operation": config.get("operation", ""),
                "policy": decision.as_dict(),
                "workflow_id": workflow_id,
                "run_id": run_id,
                "upstream": {
                    pid: self._wrapped_context(result) for pid, result in upstream.items()
                },
            }
            raw = await self._invoke(self.tool_executor, request, node_id=node_id)
        else:
            raise WorkflowError(
                "tool_executor_missing",
                f"工具节点 {node_id} 没有执行器，也没有随请求提供 tool_outputs",
                node_id=node_id,
            )
        text, _wrapped = _clean_untrusted(raw, source=f"tool:{config.get('tool', node_id)}")
        if not text.strip():
            raise WorkflowError(
                "tool_empty_output", f"工具节点 {node_id} 返回空内容", node_id=node_id
            )
        return text

    @staticmethod
    def _wrapped_context(result: Mapping[str, Any]) -> str:
        return output_guard.sanitize_tool_output(
            str(result.get("text") or ""), source=str(result.get("key") or "upstream")
        )

    @staticmethod
    def _preview(text: Any) -> str:
        return output_guard.sanitize_tool_text(str(text or ""), max_chars=MAX_PREVIEW_CHARS)

    def _result(
        self,
        node: Mapping[str, Any],
        status: str,
        *,
        text: str,
        key: str,
        reason: str = "",
        data: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        return {
            "status": status,
            "kind": node["kind"],
            "title": node["title"],
            "key": key,
            "text": text,
            "reason": reason,
            "data": dict(data or {}),
            "at": self.clock(),
        }

    def _trace_entry(self, node: Mapping[str, Any], result: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "node_id": node["id"],
            "kind": node["kind"],
            "title": node["title"],
            "status": result.get("status", ""),
            "reason": result.get("reason", ""),
            "preview": self._preview(result.get("text", "")),
            "at": round(float(result.get("at") or 0.0), 3),
        }

    def _deliverable(self, node: Mapping[str, Any], upstream: Mapping[str, Mapping[str, Any]]) -> Dict[str, Any]:
        config = node["config"]
        sections = [
            {
                "node_id": pid,
                "kind": state.get("kind", ""),
                "title": state.get("title", pid),
                "text": str(state.get("text") or ""),
            }
            for pid, state in upstream.items()
            if state.get("status") == "succeeded"
        ]
        format_name = config.get("format", "text")
        title = config.get("title", "") or node["title"]
        if format_name == "markdown":
            body = "\n\n".join(
                (f"### {section['title']}\n\n{section['text']}" if len(sections) > 1 else section["text"])
                for section in sections
            )
            text = f"## {title}\n\n{body}".strip()
        elif format_name == "json":
            payload = {"title": title, "sections": sections}
            text = json.dumps(
                output_guard.sanitize_payload(payload), ensure_ascii=False, sort_keys=True
            )
        else:
            text = "\n\n".join(section["text"] for section in sections)
        return {
            "node_id": node["id"],
            "format": format_name,
            "title": title,
            "channel": config.get("channel", "chat"),
            "text": output_guard.sanitize_tool_text(text, max_chars=RUN_OUTPUT_MAX_CHARS),
            "sources": [section["node_id"] for section in sections],
        }

    def _deliverable_from_state(
        self, graph: Mapping[str, Any], state: Mapping[str, Mapping[str, Any]]
    ) -> Dict[str, Any]:
        outputs = []
        for node in graph["nodes"]:
            result = state.get(node["id"])
            if node["kind"] == "output" and result and result.get("status") == "succeeded":
                outputs.append(result.get("data") or {})
        text = "\n\n".join(str(item.get("text") or "") for item in outputs if item.get("text"))
        return {"outputs": outputs, "text": text}

    def _finish(
        self,
        status: str,
        state: Dict[str, Dict[str, Any]],
        trace: List[Dict[str, Any]],
        graph: Mapping[str, Any],
        inputs: Mapping[str, Any],
        *,
        profile: Mapping[str, Any],
        error: Optional[WorkflowError],
        started_at: float,
    ) -> Dict[str, Any]:
        deliverable = self._deliverable_from_state(graph, state)
        return {
            "status": status,
            "awaiting_node": "",
            "trace": trace,
            "state": state,
            "deliverable": deliverable,
            "error": error.as_dict() if error else None,
            "digest": graph_digest(public_graph(graph), profile),
            "inputs_digest": hashlib.sha256(_canonical(inputs).encode("utf-8")).hexdigest(),
            "elapsed_ms": round((self.clock() - started_at) * 1000, 1),
        }


def run_summary(result: Mapping[str, Any]) -> Dict[str, Any]:
    """引擎结果 → 可写进运行记录的精简输出（完整节点文本另存 ``state``）。"""
    state = {
        node_id: {
            "status": value.get("status", ""),
            "kind": value.get("kind", ""),
            "title": value.get("title", ""),
            "key": value.get("key", ""),
            "text": value.get("text", ""),
            "reason": value.get("reason", ""),
            "data": value.get("data", {}),
        }
        for node_id, value in _mapping(result.get("state")).items()
    }
    return {
        "state": state,
        "digest": result.get("digest", ""),
        "deliverable": result.get("deliverable") or {},
        "awaiting_node": result.get("awaiting_node") or "",
    }


__all__ = (
    "MAX_INPUT_TEXT_CHARS",
    "MAX_NODES",
    "MAX_TEMPLATE_BYTES",
    "NODE_TIMEOUT_SECONDS",
    "OUTPUT_FORMATS",
    "TEMPLATE_DIR",
    "TOOL_RESOURCE_KINDS",
    "TRIGGER_MATCHES",
    "WORKFLOW_KINDS",
    "WORKFLOW_SCHEMA",
    "WORKFLOW_TIMEOUT_SECONDS",
    "WorkflowEngine",
    "WorkflowError",
    "default_template",
    "export_workflow",
    "graph_digest",
    "import_workflow",
    "list_workflow_templates",
    "load_workflow_template",
    "normalize_graph",
    "public_graph",
    "run_summary",
    "validate_workflow",
)
