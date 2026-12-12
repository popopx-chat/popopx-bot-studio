"""开箱即用（Out-of-the-Box）：零配置引导、行业模板、连接二维码与 Live Playground。

模板是仓库内 ``studio/seed_templates/*.json``：预置人设、关键词意图、知识片段
与已发布的工作流 v2 图（内置回答 → 人工审批 → 交付回执）。匹配与回答完全在
本进程完成，不需要外部模型、CLI 或 Mac Node。

连接串：``popopx://bot/<bot_id>?fp=<fingerprint>&pap=<endpoint>``。指纹来自
``eco.key`` 的域分离派生（``popopx.bot.identity.v1|<bot_id>`` → Ed25519 公钥
指纹），不新增任何密钥文件；端点就是本机签名 PAP 入站路由。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import time
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple
from urllib.parse import quote

from fastapi import Depends, Request
from fastapi.responses import JSONResponse

from . import admin_audit, pap_crypto, pap_suite
from .bot_supervisor import QR_BORDER, QR_MAX_BYTES
from .config import Settings, is_loopback_host
from .database import Database
from .i18n import normalize_locale
from .task_lifecycle import ApprovalError, TaskError
from .workflow_runtime import WorkflowError

SEED_SCHEMA = "popopx.studio.seed-template.v1"
SEED_PLUGIN_ID = "studio.seed_template"
SEED_DIR = Path(__file__).resolve().parents[1] / "seed_templates"
PLAYGROUND_OWNER = "studio-console-owner"
WORKFLOW_PREFIX = "seed_"

_TEMPLATE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,63}$")
_INTENT_ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
_COPY_KEYS = ("name", "summary", "persona", "greeting", "approval_reason")
_LOCALES = ("en", "zh-Hans")
_CACHE: Dict[str, Dict[str, Any]] = {}


class QuickstartError(RuntimeError):
    def __init__(self, code: str, detail: str = "", status_code: int = 400) -> None:
        self.code = str(code)
        self.detail = str(detail or code)
        self.status_code = int(status_code)
        super().__init__(f"{self.code}: {self.detail}")


# --------------------------------------------------------------- template
def localized(values: Any, locale: str) -> str:
    if not isinstance(values, Mapping):
        return ""
    if locale in values:
        return str(values[locale])
    if str(locale or "").lower().startswith("zh"):
        return str(values.get("zh-Hans") or values.get("en") or "")
    return str(values.get("en") or next(iter(values.values()), ""))


def _lint(doc: Any, path: str) -> List[str]:
    problems: List[str] = []

    def add(where: str, message: str) -> None:
        problems.append(f"{path}: {where}: {message}")

    if not isinstance(doc, Mapping):
        return [f"{path}: 顶层必须是 JSON 对象"]
    if doc.get("schema") != SEED_SCHEMA:
        add("schema", f"必须是 {SEED_SCHEMA!r}")
    template_id = doc.get("id")
    if not isinstance(template_id, str) or not _TEMPLATE_ID_RE.match(template_id):
        add("id", "必须匹配 [a-z][a-z0-9_]{2,63}")
    copy = doc.get("copy")
    if not isinstance(copy, Mapping):
        add("copy", "必须是对象")
    else:
        for locale in _LOCALES:
            block = copy.get(locale)
            if not isinstance(block, Mapping):
                add(f"copy.{locale}", "缺失")
                continue
            for key in _COPY_KEYS:
                text = block.get(key)
                if not isinstance(text, str) or not text.strip():
                    add(f"copy.{locale}.{key}", "必须是非空字符串")
                elif len(text) > 600:
                    add(f"copy.{locale}.{key}", "过长（>600）")
    fallback = doc.get("fallback")
    if not isinstance(fallback, Mapping):
        add("fallback", "必须是对象")
    else:
        for locale in _LOCALES:
            if not str(fallback.get(locale) or "").strip():
                add(f"fallback.{locale}", "必须是非空字符串")
    knowledge = doc.get("knowledge")
    knowledge_ids: set = set()
    if not isinstance(knowledge, list) or not knowledge:
        add("knowledge", "必须是非空数组")
        knowledge = []
    for index, item in enumerate(knowledge):
        where = f"knowledge[{index}]"
        if not isinstance(item, Mapping):
            add(where, "必须是对象")
            continue
        kid = str(item.get("id") or "")
        if not _INTENT_ID_RE.match(kid):
            add(f"{where}.id", "形状不合法")
        elif kid in knowledge_ids:
            add(f"{where}.id", "重复")
        knowledge_ids.add(kid)
        for key in ("title", "content"):
            block = item.get(key)
            if not isinstance(block, Mapping):
                add(f"{where}.{key}", "必须是对象")
                continue
            for locale in _LOCALES:
                if not str(block.get(locale) or "").strip():
                    add(f"{where}.{key}.{locale}", "必须是非空字符串")
    intents = doc.get("intents")
    intent_ids: set = set()
    if not isinstance(intents, list) or not 2 <= len(intents) <= 12:
        add("intents", "必须是 2–12 条的数组")
        intents = []
    for index, item in enumerate(intents):
        where = f"intents[{index}]"
        if not isinstance(item, Mapping):
            add(where, "必须是对象")
            continue
        iid = str(item.get("id") or "")
        if not _INTENT_ID_RE.match(iid):
            add(f"{where}.id", "形状不合法")
        elif iid in intent_ids:
            add(f"{where}.id", "重复")
        intent_ids.add(iid)
        keywords = item.get("keywords")
        if (
            not isinstance(keywords, list)
            or not 2 <= len(keywords) <= 24
            or not all(isinstance(word, str) and word.strip() for word in keywords)
        ):
            add(f"{where}.keywords", "必须是 2–24 个非空字符串")
        answer = item.get("answer")
        if not isinstance(answer, Mapping):
            add(f"{where}.answer", "必须是对象")
        else:
            for locale in _LOCALES:
                if not str(answer.get(locale) or "").strip():
                    add(f"{where}.answer.{locale}", "必须是非空字符串")
        refs = item.get("knowledge", [])
        if not isinstance(refs, list):
            add(f"{where}.knowledge", "必须是数组")
            refs = []
        for ref in refs:
            if str(ref) not in knowledge_ids:
                add(f"{where}.knowledge", f"引用了未知片段 {ref!r}")
    workflow = doc.get("workflow")
    if not isinstance(workflow, Mapping):
        add("workflow", "必须是对象")
    else:
        for key in ("name", "description"):
            block = workflow.get(key)
            if not isinstance(block, Mapping):
                add(f"workflow.{key}", "必须是对象")
                continue
            for locale in _LOCALES:
                if not str(block.get(locale) or "").strip():
                    add(f"workflow.{key}.{locale}", "必须是非空字符串")
    order = doc.get("order", 99)
    if not isinstance(order, int) or isinstance(order, bool):
        add("order", "必须是整数")
    return problems


def load_template(template_id: str) -> Dict[str, Any]:
    key = str(template_id or "")
    if not _TEMPLATE_ID_RE.match(key):
        raise QuickstartError("template_invalid", f"模板 id 不合法：{key!r}", 404)
    cached = _CACHE.get(key)
    if cached is not None:
        return cached
    path = SEED_DIR / f"{key}.json"
    if not path.is_file():
        raise QuickstartError("template_missing", f"模板 {key!r} 不存在", 404)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise QuickstartError("template_unreadable", f"{path.name}: {exc}", 500) from None
    problems = _lint(doc, path.name)
    if problems:
        raise QuickstartError("template_invalid", "; ".join(problems[:4]), 500)
    _CACHE[key] = dict(doc)
    return _CACHE[key]


def all_templates() -> List[Dict[str, Any]]:
    if not SEED_DIR.is_dir():
        return []
    ids = sorted(path.stem for path in SEED_DIR.glob("*.json"))
    loaded = []
    for template_id in ids:
        try:
            loaded.append(load_template(template_id))
        except QuickstartError:
            continue
    return sorted(loaded, key=lambda doc: (int(doc.get("order", 99)), str(doc["id"])))


def template_view(template: Mapping[str, Any], locale: str = "en") -> Dict[str, Any]:
    copy = template.get("copy") or {}
    def field(name: str) -> str:
        return localized({code: block.get(name) for code, block in copy.items()}, locale)
    return {
        "id": str(template["id"]),
        "name": field("name"),
        "summary": field("summary"),
        "persona": field("persona"),
        "greeting": field("greeting"),
        "intents": [str(item["id"]) for item in template.get("intents") or []],
        "knowledge_count": len(template.get("knowledge") or []),
        "tool_ids": [tool_id_for(str(template["id"]), phase) for phase in ("answer", "finalize")],
    }


def tool_id_for(template_id: str, phase: str) -> str:
    return f"starter.{template_id}.{phase}"


# ------------------------------------------------------------------ match
def match_template(template: Mapping[str, Any], message: str, locale: str) -> Dict[str, Any]:
    text = str(message or "").casefold()
    best: Optional[Mapping[str, Any]] = None
    best_hits: List[str] = []
    for intent in template.get("intents") or []:
        hits = [str(word) for word in intent.get("keywords") or [] if str(word).casefold() in text]
        if len(hits) > len(best_hits):
            best, best_hits = intent, hits
    knowledge = {str(item["id"]): item for item in template.get("knowledge") or []}
    if best is None:
        return {
            "template": str(template["id"]),
            "intent": "fallback",
            "answer": localized(template.get("fallback"), locale),
            "matched_keywords": [],
            "sources": [],
            "locale": locale,
            "approval_required": True,
        }
    sources = []
    for ref in best.get("knowledge") or []:
        item = knowledge.get(str(ref))
        if item is None:
            continue
        sources.append({
            "id": str(item["id"]),
            "title": localized(item.get("title"), locale),
            "content": localized(item.get("content"), locale),
        })
    return {
        "template": str(template["id"]),
        "intent": str(best["id"]),
        "answer": localized(best.get("answer"), locale),
        "matched_keywords": best_hits,
        "sources": sources,
        "locale": locale,
        "approval_required": True,
    }


# ------------------------------------------------------------------ apply
def seed_binding(db: Database, bot_id: str) -> Optional[Dict[str, Any]]:
    try:
        record = db.get_plugin_config(SEED_PLUGIN_ID, bot_id=str(bot_id))
    except Exception:  # noqa: BLE001 - 解密失败按「不是种子 Bot」处理
        return None
    if record is None:
        return None
    binding = record.get("config") if isinstance(record.get("config"), Mapping) else {}
    if str(binding.get("schema") or "") != "popopx.studio.seed-binding.v1":
        return None
    return dict(binding)


def seed_bots(db: Database) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for record in db.list_plugin_configs():
        if str(record.get("plugin_id") or "") != SEED_PLUGIN_ID or not record.get("bot_id"):
            continue
        binding = record.get("config") if isinstance(record.get("config"), Mapping) else {}
        bot_id = str(record.get("bot_id"))
        bot = db.get_bot(bot_id)
        if bot is None:
            continue
        out.append({
            "bot_id": bot_id,
            "name": bot.get("name"),
            "display_name": bot.get("display_name"),
            "template_id": str(binding.get("template_id") or ""),
            "workflow_id": str(binding.get("workflow_id") or ""),
            "locale": str(binding.get("locale") or ""),
            "applied_at": float(binding.get("applied_at") or 0.0),
        })
    return sorted(out, key=lambda row: (row["applied_at"], row["bot_id"]))


def _seed_graph(template: Mapping[str, Any], locale: str) -> Dict[str, Any]:
    template_id = str(template["id"])
    answer_tool = tool_id_for(template_id, "answer")
    finalize_tool = tool_id_for(template_id, "finalize")
    copy = template.get("copy") or {}
    reason = localized({
        code: block.get("approval_reason") for code, block in copy.items()
    }, locale)
    return {
        "start": "start",
        "nodes": [
            {"id": "start", "kind": "trigger", "config": {}, "next": "answer"},
            {
                "id": "answer",
                "kind": "tool",
                "config": {
                    "tool_id": answer_tool,
                    "executor_ref": answer_tool,
                    "timeout_seconds": 30,
                    "input": {"input": {"message": "=inputs['message']"}},
                },
                "next": "approval",
            },
            {
                "id": "approval",
                "kind": "approval",
                "config": {"capability": "workflow.approval", "reason": reason[:200]},
                "next": "finalize",
            },
            {
                "id": "finalize",
                "kind": "tool",
                "config": {
                    "tool_id": finalize_tool,
                    "executor_ref": finalize_tool,
                    "timeout_seconds": 30,
                    "input": {"input": {
                        "message": "=inputs['message']",
                        "answer": "=steps['answer']",
                        "approved": True,
                    }},
                },
            },
        ],
    }


def _tool_spec(template: Mapping[str, Any], phase: str) -> Dict[str, Any]:
    template_id = str(template["id"])
    tool_id = tool_id_for(template_id, phase)
    return {
        "tool_id": tool_id,
        "name": tool_id,
        "description": (
            f"Seed template {template_id} {phase}: fully local, zero external model."
        ),
        "execution_target": "builtin_starter",
        "permissions": ["tool.invoke"],
        "risk_level": "low",
        "timeout_seconds": 30,
    }


def apply_template(
    db: Database,
    tools: Any,
    workflows: Any,
    template_id: str,
    *,
    bot_id: str,
    locale: str,
    persona: str = "",
    actor: str = "quickstart",
) -> Dict[str, Any]:
    """把模板落到已创建的 Bot 上；任何一步失败都回滚工作流行（Bot 由调用方删）。"""
    template = load_template(template_id)
    bound_locale = normalize_locale(locale) or "en"
    workflow_id = f"{WORKFLOW_PREFIX}{template['id']}_{bot_id}"
    binding = {
        "schema": "popopx.studio.seed-binding.v1",
        "template_id": str(template["id"]),
        "locale": bound_locale,
        "owner_identity": PLAYGROUND_OWNER,
        "workflow_id": workflow_id,
        "persona": str(persona or "")[:600],
        "applied_at": time.time(),
    }
    try:
        db.set_plugin_config(SEED_PLUGIN_ID, binding, bot_id=str(bot_id), enabled=True)
        for phase in ("answer", "finalize"):
            spec = _tool_spec(template, phase)
            tools.register(spec, actor=actor)
            tools.grant(
                str(bot_id), spec["tool_id"],
                permissions=["tool.invoke"], actor=actor,
            )
        graph = _seed_graph(template, bound_locale)
        workflow_name = localized(template["workflow"].get("name"), bound_locale)[:200]
        description = localized(template["workflow"].get("description"), bound_locale)[:1000]
        workflows.save_draft(
            workflow_id, name=workflow_name, graph=graph,
            description=description, bot_id=str(bot_id), actor=actor,
        )
        published = workflows.publish(workflow_id, note="seed-template", actor=actor)
    except Exception as exc:
        with db.transaction() as conn:
            conn.execute("DELETE FROM workflow_drafts WHERE workflow_id = ?", (workflow_id,))
            conn.execute("DELETE FROM workflow_versions_v2 WHERE workflow_id = ?", (workflow_id,))
            conn.execute(
                "DELETE FROM bot_tool_grants WHERE bot_id = ? AND tool_id IN (?, ?)",
                (str(bot_id), tool_id_for(str(template["id"]), "answer"),
                 tool_id_for(str(template["id"]), "finalize")),
            )
        if isinstance(exc, QuickstartError):
            raise
        raise QuickstartError(
            "template_apply_failed", f"{type(exc).__name__}: {exc}"[:200], 500
        ) from None
    return {
        "binding": binding,
        "template": template_view(template, bound_locale),
        "tools": [tool_id_for(str(template["id"]), phase) for phase in ("answer", "finalize")],
        "workflow": {
            "workflow_id": workflow_id,
            "version": int(published.get("version") or 1),
            "name": workflow_name,
        },
    }


# ---------------------------------------------------------------- connect
def bot_identity(settings: Settings, bot_id: str) -> Tuple[str, str]:
    """返回 (公钥 base64url, 指纹)；种子从 ``eco.key`` 域分离派生。"""
    raw = pap_crypto.b64url_decode(settings.ensure_eco_secret())
    if raw is None:
        raise QuickstartError("eco_secret_invalid", "PAP 生态密钥形状不合法", 500)
    seed = hmac.new(
        raw, f"popopx.bot.identity.v1|{bot_id}".encode("utf-8"), hashlib.sha256
    ).digest()
    public_key = pap_crypto.public_key_b64_from_seed(pap_crypto.b64url_encode(seed))
    return public_key, pap_crypto.fingerprint(public_key)


def connect_uri(settings: Settings, bot_id: str) -> Dict[str, Any]:
    _, fingerprint = bot_identity(settings, bot_id)
    host = settings.host if is_loopback_host(settings.host) else "127.0.0.1"
    endpoint = f"http://{host}:{int(settings.port)}{pap_suite.INBOUND_PATH}"
    uri = f"popopx://bot/{bot_id}?fp={fingerprint}&pap={quote(endpoint, safe=':/')}"
    return {"uri": uri, "fingerprint": fingerprint, "pap": endpoint}


def qr_matrix(text: str) -> Dict[str, Any]:
    import qrcode
    from qrcode.constants import ERROR_CORRECT_Q

    size = len(str(text or "").encode("utf-8"))
    if size > QR_MAX_BYTES:
        raise QuickstartError(
            "qr_capacity", f"待编码文本 {size} 字节，超出二维码容量 {QR_MAX_BYTES} 字节", 409
        )
    qr = qrcode.QRCode(
        version=None, error_correction=ERROR_CORRECT_Q, box_size=1, border=QR_BORDER
    )
    qr.add_data(str(text))
    qr.make(fit=True)
    matrix = qr.get_matrix()
    return {
        "size": len(matrix),
        "rows": [[1 if cell else 0 for cell in row] for row in matrix],
    }


def connect_info(settings: Settings, db: Database, bot_id: str) -> Dict[str, Any]:
    binding = seed_binding(db, bot_id)
    if binding is None:
        raise QuickstartError("not_seed_bot", "该 Bot 不是开箱即用模板创建的", 404)
    info = connect_uri(settings, bot_id)
    info.update({
        "bot_id": bot_id,
        "template_id": str(binding.get("template_id") or ""),
        "workflow_id": str(binding.get("workflow_id") or ""),
        "qr": qr_matrix(info["uri"]),
    })
    return info


# -------------------------------------------------------------- playground
def _find_answer(value: Any, depth: int = 0) -> Optional[Mapping[str, Any]]:
    if not isinstance(value, Mapping) or depth > 3:
        return None
    candidate = value.get("answer")
    if isinstance(candidate, str) and candidate:
        return value
    for key in ("result", "output"):
        found = _find_answer(value.get(key), depth + 1)
        if found is not None:
            return found
    return None


def playground_view(run: Mapping[str, Any]) -> Dict[str, Any]:
    status = str(run.get("status") or "")
    answer: Mapping[str, Any] = {}
    if status == "awaiting_approval":
        checkpoint = run.get("checkpoint") if isinstance(run.get("checkpoint"), Mapping) else {}
        context = checkpoint.get("context") if isinstance(checkpoint.get("context"), Mapping) else {}
        steps = context.get("steps") if isinstance(context.get("steps"), Mapping) else {}
        answer = _find_answer(steps.get("answer")) or {}
    else:
        answer = _find_answer(run.get("output")) or {}
    checkpoint = run.get("checkpoint") if isinstance(run.get("checkpoint"), Mapping) else {}
    approval = None
    if status == "awaiting_approval":
        approval = {
            "task_id": str(checkpoint.get("approval_task_id") or ""),
            "node_id": str(checkpoint.get("approval_node") or ""),
        }
    return {
        "run_id": str(run.get("run_id") or ""),
        "workflow_id": str(run.get("workflow_id") or ""),
        "status": status,
        "error_code": str(run.get("error_code") or ""),
        "answer": {
            "text": str(answer.get("answer") or ""),
            "intent": str(answer.get("intent") or ""),
            "sources": list(answer.get("sources") or []),
        },
        "approval": approval,
    }


async def playground_start(stack: Any, bot_id: str, message: str, *, actor: str = "console") -> Dict[str, Any]:
    binding = seed_binding(stack.db, str(bot_id))
    if binding is None:
        raise QuickstartError("not_seed_bot", "该 Bot 不是开箱即用模板创建的", 404)
    text = str(message or "").strip()
    if not text:
        raise QuickstartError("message_required", "message 不能为空", 400)
    run = await stack.workflows.start(
        str(binding.get("workflow_id") or ""),
        inputs={"message": text[:4000], "owner_identity": str(binding.get("owner_identity") or PLAYGROUND_OWNER)},
        bot_id=str(bot_id),
        actor=actor,
    )
    return playground_view(run)


async def playground_resolve(
    stack: Any, run_id: str, *, decision: str, reason: str = "", actor: str = "console",
) -> Dict[str, Any]:
    run = stack.workflows.run_record(str(run_id))
    if run is None:
        raise QuickstartError("run_missing", "运行不存在", 404)
    if not str(run.get("workflow_id") or "").startswith(WORKFLOW_PREFIX):
        raise QuickstartError("not_seed_workflow", "只允许处理模板工作流的运行", 403)
    binding = seed_binding(stack.db, str(run.get("bot_id") or ""))
    owner = str((binding or {}).get("owner_identity") or PLAYGROUND_OWNER)
    approved = str(decision or "").lower() == "approve"
    if not approved and str(decision or "").lower() != "reject":
        raise QuickstartError("decision_invalid", "decision 只能是 approve 或 reject", 400)
    resumed = await stack.workflows.resume(
        str(run_id), approved=approved, approver_identity=owner,
        actor=actor, reason=str(reason or "")[:120],
    )
    view = playground_view(resumed)
    view["decided"] = "approved" if approved else "rejected"
    return view


# ------------------------------------------------------------------ routes
MAX_BODY_BYTES = 256 * 1024
_BOT_NAME_RE = re.compile(r"^[a-z0-9_-]{3,64}$")


def _error(exc: Any) -> JSONResponse:
    status = int(getattr(exc, "status_code", 400) or 400)
    if status < 400:
        status = 400
    return JSONResponse(
        status_code=status,
        content={
            "ok": False,
            "error": str(getattr(exc, "code", "error")),
            "detail": str(getattr(exc, "detail", "")),
        },
    )


async def _read_json(request: Request, cap: int = MAX_BODY_BYTES) -> Dict[str, Any]:
    ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if ctype != "application/json":
        raise QuickstartError("content_type_invalid", "只接受 application/json", 415)
    chunks: List[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > cap:
            raise QuickstartError("body_too_large", f"报文超过 {cap} 字节", 413)
        chunks.append(chunk)
    try:
        parsed = json.loads(b"".join(chunks).decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise QuickstartError("body_invalid", "报文不是合法 JSON", 400) from None
    if not isinstance(parsed, dict):
        raise QuickstartError("body_invalid", "报文必须是 JSON 对象", 400)
    return parsed


def add_quickstart_routes(app: Any, require_admin: Any) -> None:
    def _stack(request: Request) -> Any:
        return getattr(request.app.state, "stack", None)

    @app.get("/api/admin/quickstart", include_in_schema=False)
    async def quickstart_status(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        stack = _stack(request)
        if stack is None:
            return _error(QuickstartError("not_available", "未装配", 503))
        bots = stack.db.list_bots()
        seeds = seed_bots(stack.db)
        locale = str(stack.settings.default_locale or "en")
        try:
            templates = [template_view(doc, locale) for doc in all_templates()]
        except QuickstartError as exc:
            return _error(exc)
        return {
            "ok": True,
            "bot_count": len(bots),
            "seed_bots": seeds,
            "templates": templates,
            "owner_identity": PLAYGROUND_OWNER,
            "zero_config": {
                "data_dir": str(stack.settings.data_dir),
                "admin_token_file": str(stack.settings.admin_token_file),
                "admin_token_source": "env" if stack.settings.admin_token else "none",
                "strict_secrets": bool(stack.settings.strict_secrets),
                "builtin_executor": "builtin_starter",
            },
        }

    @app.post("/api/admin/quickstart/bots", include_in_schema=False)
    async def quickstart_create(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        stack = _stack(request)
        if stack is None:
            return _error(QuickstartError("not_available", "未装配", 503))
        try:
            body = await _read_json(request)
            template_id = str(body.get("template") or "").strip()
            template = load_template(template_id)
            name = str(body.get("name") or "").strip() or (
                f"{template['id']}-{secrets.token_hex(2)}"
            )
            if not _BOT_NAME_RE.match(name):
                raise QuickstartError("name_invalid", "Bot 名称只允许小写字母/数字/_/-（3–64）")
            wanted = str(body.get("locale") or "").strip()
            locale = normalize_locale(wanted) if wanted else str(stack.settings.default_locale or "en")
            if wanted and not normalize_locale(wanted):
                raise QuickstartError("locale_invalid", f"不支持的语种 {wanted!r}")
            copy = template.get("copy") or {}
            default_display = localized({
                code: block.get("name") for code, block in copy.items()
            }, locale)
            display_name = str(body.get("display_name") or "").strip() or default_display
            persona = str(body.get("persona") or "").strip() or localized({
                code: block.get("persona") for code, block in copy.items()
            }, locale)
            welcome = localized({
                code: block.get("greeting") for code, block in copy.items()
            }, locale)
            port = await stack.supervisor.pick_free_port()
            try:
                bot = await stack.supervisor.create_bot(
                    name,
                    display_name=display_name[:120],
                    welcome_text=welcome,
                    default_locale=locale,
                    start=False,
                )
            except Exception as exc:  # noqa: BLE001 - 名称/端口冲突等映射为 400
                raise QuickstartError(
                    "bot_create_failed", f"{type(exc).__name__}: {exc}"[:200], 400
                ) from None
            bot_id = str(bot["id"])
            try:
                applied = apply_template(
                    stack.db, stack.tools, stack.workflows, template_id,
                    bot_id=bot_id, locale=locale, persona=persona,
                )
            except Exception:
                await stack.supervisor.remove_bot(bot_id, hard=True)
                raise
            admin_audit.record(
                stack.db, "bot.create", bot_id=bot_id, target=template_id,
                fields=("template", "name", "display_name", "locale", "persona"),
                detail="quickstart",
            )
            return {
                "ok": True,
                "bot": stack.supervisor.detail(bot_id),
                "template": applied["template"],
                "tools": applied["tools"],
                "workflow": applied["workflow"],
                "connect": connect_info(stack.settings, stack.db, bot_id),
                "playground_ready": True,
            }
        except QuickstartError as exc:
            return _error(exc)

    @app.get("/api/admin/quickstart/bots/{bot_id}/connect", include_in_schema=False)
    async def quickstart_connect(bot_id: str, request: Request, _settings: Any = Depends(require_admin)) -> Any:
        stack = _stack(request)
        if stack is None:
            return _error(QuickstartError("not_available", "未装配", 503))
        try:
            return {"ok": True, **connect_info(stack.settings, stack.db, bot_id)}
        except QuickstartError as exc:
            return _error(exc)

    @app.post("/api/admin/quickstart/playground", include_in_schema=False)
    async def quickstart_playground(request: Request, _settings: Any = Depends(require_admin)) -> Any:
        stack = _stack(request)
        if stack is None:
            return _error(QuickstartError("not_available", "未装配", 503))
        try:
            body = await _read_json(request)
            result = await playground_start(
                stack, str(body.get("bot_id") or ""), str(body.get("message") or "")
            )
            return {"ok": True, **result}
        except (QuickstartError, WorkflowError, TaskError, ApprovalError) as exc:
            return _error(exc)

    @app.get("/api/admin/quickstart/playground/{run_id}", include_in_schema=False)
    async def quickstart_playground_get(run_id: str, request: Request, _settings: Any = Depends(require_admin)) -> Any:
        stack = _stack(request)
        if stack is None:
            return _error(QuickstartError("not_available", "未装配", 503))
        run = stack.workflows.run_record(str(run_id))
        if run is None:
            return _error(QuickstartError("run_missing", "运行不存在", 404))
        if not str(run.get("workflow_id") or "").startswith(WORKFLOW_PREFIX):
            return _error(QuickstartError("not_seed_workflow", "只允许查看模板工作流的运行", 403))
        return {"ok": True, **playground_view(run)}

    @app.post("/api/admin/quickstart/playground/{run_id}/resolve", include_in_schema=False)
    async def quickstart_playground_resolve(run_id: str, request: Request, _settings: Any = Depends(require_admin)) -> Any:
        stack = _stack(request)
        if stack is None:
            return _error(QuickstartError("not_available", "未装配", 503))
        try:
            body = await _read_json(request)
            result = await playground_resolve(
                stack, run_id,
                decision=str(body.get("decision") or ""),
                reason=str(body.get("reason") or ""),
            )
            return {"ok": True, **result}
        except (QuickstartError, WorkflowError, TaskError, ApprovalError) as exc:
            return _error(exc)
