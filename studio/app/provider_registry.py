"""统一模型 Provider 注册表：多端点、主备绑定、失败切换与回环探测。

凭据边界：

* API Key 只在**出网那一刻**从账本解出，管理接口一律返回 ``****`` + 末 4 位；
* 账本里落的是 :mod:`app.field_crypto` 的 AES-256-GCM 密文，裸 SQLite 读不出明文；
* 错误串与审计只收稳定错误码，不收响应体、不收请求头、不收 Base URL 里的账号信息。

探测/注册目标的安全策略与 ``Mac Node`` 同级：明文 ``http`` 只允许回环，远端必须
``https`` 且域名在 ``STUDIO_PROVIDER_PROBE_DOMAINS`` 里显式列出。空列表等于「只信本机」，
这是默认拒绝红色约束的延伸，而不是可以靠请求参数放宽的开关。
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request

from . import admin_audit
from .config import Settings, is_loopback_host
from .database import Database, LedgerError, PROVIDER_KINDS
from .field_crypto import mask_secret
from .net_guard import EgressBlocked, request as guarded_request

TRANSPORT = Callable[[str, str, Dict[str, str], Dict[str, Any], float], Awaitable[Tuple[int, Any]]]
DEFAULT_TIMEOUT = 20.0
PROBE_TIMEOUT = 5.0
MAX_MESSAGES = 64
MAX_CONTENT_CHARS = 60000
MAX_TOOL_RESULT_CHARS = 20000


class ProviderError(RuntimeError):
    """``code`` 可进审计；``message`` 不得包含 Key 或响应正文。"""

    def __init__(self, code: str, message: str = "", *, retryable: bool = False,
                 status: int = 0) -> None:
        super().__init__(message or code)
        self.code = str(code)
        self.message = str(message or code)
        self.retryable = bool(retryable)
        self.status = int(status or 0)


@dataclass
class ProviderReply:
    content: str
    provider_id: str
    model: str
    used: str = "primary"
    switched: bool = False
    finish_reason: str = ""
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    attempts: List[Dict[str, Any]] = field(default_factory=list)
    latency_ms: float = 0.0


def provider_domains(settings: Any) -> List[str]:
    raw = str(getattr(settings, "provider_probe_domains", "") or "")
    return [item.strip().lower().lstrip(".") for item in raw.split(",") if item.strip()]


def validate_provider_url(url: Any, settings: Any) -> str:
    """收敛到无尾斜杠的 Base URL；不合法直接抛 ``base_url_blocked``。"""
    text = str(url or "").strip()
    if not text or len(text) > 500:
        raise ProviderError("bad_base_url", "Base URL 为空或过长")
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") or not parts.netloc or not parts.hostname:
        raise ProviderError("bad_base_url", "Base URL 必须是 http(s) 绝对地址")
    if parts.username or parts.password:
        raise ProviderError("bad_base_url", "Base URL 不允许内嵌账号密码")
    if parts.query or parts.fragment:
        raise ProviderError("bad_base_url", "Base URL 不允许查询串或片段")
    try:
        port = parts.port
    except ValueError as exc:
        raise ProviderError("bad_base_url", "Base URL 端口不合法") from exc
    if port is not None and not 1 <= port <= 65535:
        raise ProviderError("bad_base_url", "Base URL 端口越界")
    host = (parts.hostname or "").lower()
    if is_loopback_host(host):
        return text.rstrip("/")
    if parts.scheme != "https":
        raise ProviderError("base_url_blocked", "远端 Provider 必须使用 https")
    allowed = provider_domains(settings)
    if not any(host == item or host.endswith("." + item) for item in allowed):
        raise ProviderError(
            "base_url_blocked",
            "远端 Provider 域名未列入 STUDIO_PROVIDER_PROBE_DOMAINS",
        )
    return text.rstrip("/")


def chat_endpoint(base_url: str, kind: str) -> str:
    base = str(base_url or "").rstrip("/")
    if kind == "ollama":
        if base.endswith("/api/chat"):
            return base
        if base.endswith("/api"):
            return base + "/chat"
        return base + "/api/chat"
    if base.endswith("/chat/completions"):
        return base
    if base.endswith("/v1"):
        return base + "/chat/completions"
    return base + "/v1/chat/completions"


def probe_endpoint(base_url: str, kind: str) -> str:
    base = str(base_url or "").rstrip("/")
    if kind == "ollama":
        if base.endswith("/api/tags"):
            return base
        if base.endswith("/api"):
            return base + "/tags"
        return base + "/api/tags"
    if base.endswith("/models"):
        return base
    if base.endswith("/v1"):
        return base + "/models"
    return base + "/v1/models"


def public_provider(record: Mapping[str, Any]) -> Dict[str, Any]:
    """管理视图：Key 永远只露末 4 位；布尔位单独给，前端不必猜空串含义。"""
    raw_key = str(record.get("api_key") or "")
    return {
        "id": str(record.get("id") or ""),
        "name": str(record.get("name") or ""),
        "kind": str(record.get("kind") or ""),
        "base_url": str(record.get("base_url") or ""),
        "model": str(record.get("model") or ""),
        "enabled": bool(record.get("enabled")),
        "note": str(record.get("note") or ""),
        "api_key": mask_secret(raw_key),
        "has_api_key": bool(raw_key),
        "last_probe_at": float(record.get("last_probe_at") or 0.0),
        "last_probe_status": str(record.get("last_probe_status") or ""),
        "created_at": float(record.get("created_at") or 0.0),
        "updated_at": float(record.get("updated_at") or 0.0),
    }


def _tool_specs(tools: Optional[Sequence[Mapping[str, Any]]]) -> List[Dict[str, Any]]:
    specs: List[Dict[str, Any]] = []
    for item in tools or ():
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        specs.append({
            "type": "function",
            "function": {
                "name": name[:64],
                "description": str(item.get("description") or "")[:1024],
                "parameters": item.get("parameters") or {"type": "object", "properties": {}},
            },
        })
    return specs[:32]


def _clean_messages(messages: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    rows = list(messages or ())
    if len(rows) > MAX_MESSAGES:
        head = [row for row in rows[:2] if str(row.get("role") or "").lower() == "system"]
        rows = (head or rows[:1]) + rows[-(MAX_MESSAGES - len(head or rows[:1])):]
    cleaned: List[Dict[str, Any]] = []
    for item in rows:
        role = str(item.get("role") or "user").lower()
        if role not in ("system", "user", "assistant", "tool"):
            role = "user"
        entry: Dict[str, Any] = {
            "role": role,
            "content": str(item.get("content") or "")[:MAX_CONTENT_CHARS],
        }
        for extra in ("name", "tool_call_id"):
            if item.get(extra):
                entry[extra] = str(item.get(extra))[:64]
        if isinstance(item.get("tool_calls"), list):
            entry["tool_calls"] = item["tool_calls"][:8]
        cleaned.append(entry)
    return cleaned


def _arguments(raw: Any) -> Tuple[Dict[str, Any], str]:
    if isinstance(raw, Mapping):
        return dict(raw), ""
    text = str(raw or "").strip()
    if not text:
        return {}, ""
    try:
        import json  # noqa: PLC0415 - 与下面的解析保持同一份标准库

        parsed = json.loads(text)
    except (TypeError, ValueError):
        return {}, "arguments_not_json"
    if not isinstance(parsed, Mapping):
        return {}, "arguments_not_object"
    return dict(parsed), ""


def _parse_openai(payload: Any, provider: Mapping[str, Any]) -> Tuple[str, str, List[Dict[str, Any]]]:
    if not isinstance(payload, Mapping):
        raise ProviderError("bad_response", "响应不是 JSON 对象")
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ProviderError("bad_response", "响应缺少 choices")
    first = choices[0] if isinstance(choices[0], Mapping) else {}
    message = first.get("message") if isinstance(first.get("message"), Mapping) else {}
    content = message.get("content")
    if isinstance(content, list):
        content = "".join(
            str(part.get("text") or "") for part in content if isinstance(part, Mapping)
        )
    calls: List[Dict[str, Any]] = []
    for index, raw in enumerate(message.get("tool_calls") or []):
        if not isinstance(raw, Mapping):
            continue
        function = raw.get("function") if isinstance(raw.get("function"), Mapping) else {}
        name = str(function.get("name") or "").strip()
        if not name:
            continue
        arguments, problem = _arguments(function.get("arguments"))
        call = {
            "id": str(raw.get("id") or f"call_{index}")[:64],
            "name": name[:64],
            "arguments": arguments,
        }
        if problem:
            call["arguments_error"] = problem
        calls.append(call)
    return str(content or ""), str(first.get("finish_reason") or ""), calls


def _parse_ollama(payload: Any, provider: Mapping[str, Any]) -> Tuple[str, str, List[Dict[str, Any]]]:
    if not isinstance(payload, Mapping):
        raise ProviderError("bad_response", "响应不是 JSON 对象")
    message = payload.get("message") if isinstance(payload.get("message"), Mapping) else {}
    content = message.get("content") or payload.get("response") or ""
    calls: List[Dict[str, Any]] = []
    for index, raw in enumerate(message.get("tool_calls") or []):
        if not isinstance(raw, Mapping):
            continue
        function = raw.get("function") if isinstance(raw.get("function"), Mapping) else raw
        name = str(function.get("name") or "").strip()
        if not name:
            continue
        arguments, problem = _arguments(function.get("arguments"))
        call = {
            "id": str(raw.get("id") or f"call_{index}")[:64],
            "name": name[:64],
            "arguments": arguments,
        }
        if problem:
            call["arguments_error"] = problem
        calls.append(call)
    return str(content or ""), str(payload.get("done_reason") or ""), calls


class ProviderRegistry:
    """账本 + 传输层之间的唯一入口；所有方法都不持有跨请求的明文 Key。"""

    def __init__(
        self,
        db: Database,
        *,
        settings: Optional[Settings] = None,
        transport: Optional[TRANSPORT] = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.db = db
        self.settings = settings
        self.clock = clock
        self._transport = transport or self._default_transport
        self._switches = 0
        self._calls = 0
        self._failures = 0
        self._probes = 0

    # ------------------------------------------------------------- transport
    async def _default_transport(
        self,
        method: str,
        url: str,
        headers: Dict[str, str],
        payload: Dict[str, Any],
        timeout: float,
    ) -> Tuple[int, Any]:
        """真实出网：禁代理、禁重定向、禁自动跟随，避免把 Bearer 交给第三方。"""
        import httpx  # noqa: PLC0415 - pinned dependency, imported lazily

        try:
            async with httpx.AsyncClient(
                timeout=timeout, trust_env=False, follow_redirects=False
            ) as client:
                response = await guarded_request(
                    client,
                    method.upper(),
                    url,
                    headers=headers,
                    json_body=None if method.upper() == "GET" else payload,
                    timeout=timeout,
                    allow_loopback=True,
                    schemes=("http", "https"),
                    max_bytes=5_000_000,
                )
        except EgressBlocked as exc:
            raise ProviderError("egress_blocked", exc.description) from exc
        except httpx.TimeoutException as exc:
            raise ProviderError("timeout", "Provider 请求超时", retryable=True) from exc
        except httpx.HTTPError as exc:
            raise ProviderError("transport_error", type(exc).__name__) from exc
        try:
            body: Any = response.json()
        except ValueError as exc:
            raise ProviderError(
                "bad_response", f"响应不是 JSON（HTTP {response.status_code}）",
                retryable=response.status_code >= 500, status=response.status_code,
            ) from exc
        return int(response.status_code), body

    def _headers(self, provider: Mapping[str, Any]) -> Dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        key = str(provider.get("api_key") or "")
        if key:
            headers["Authorization"] = "Bearer " + key
        return headers

    def _payload(
        self,
        provider: Mapping[str, Any],
        messages: Sequence[Mapping[str, Any]],
        tools: Optional[Sequence[Mapping[str, Any]]],
    ) -> Dict[str, Any]:
        model = str(provider.get("model") or "")
        cleaned = _clean_messages(messages)
        kind = str(provider.get("kind") or "openai")
        if kind == "ollama":
            body: Dict[str, Any] = {"model": model, "messages": cleaned, "stream": False}
            specs = _tool_specs(tools)
            if specs:
                body["tools"] = specs
            return body
        body = {"model": model, "messages": cleaned, "temperature": 0}
        specs = _tool_specs(tools)
        if specs:
            body["tools"] = specs
            body["tool_choice"] = "auto"
        return body

    async def _call(
        self,
        provider: Mapping[str, Any],
        messages: Sequence[Mapping[str, Any]],
        tools: Optional[Sequence[Mapping[str, Any]]],
        *,
        timeout: float,
    ) -> Tuple[str, str, List[Dict[str, Any]]]:
        kind = str(provider.get("kind") or "openai")
        if kind not in PROVIDER_KINDS:
            raise ProviderError("bad_provider", "未知 Provider 类型")
        url = chat_endpoint(str(provider.get("base_url") or ""), kind)
        if self.settings is not None:
            validate_provider_url(str(provider.get("base_url") or ""), self.settings)
        payload = self._payload(provider, messages, tools)
        try:
            status, body = await asyncio.wait_for(
                self._transport("POST", url, self._headers(provider), payload, timeout),
                timeout=timeout + 5.0,
            )
        except asyncio.TimeoutError as exc:
            raise ProviderError("timeout", "Provider 请求超时", retryable=True) from exc
        except ProviderError:
            raise
        except Exception as exc:  # noqa: BLE001 - 传输层异常统一收敛，不回显原文
            raise ProviderError("transport_error", type(exc).__name__) from exc
        if status >= 500:
            raise ProviderError("http_5xx", f"Provider HTTP {status}", retryable=True, status=status)
        if status < 200 or status >= 300:
            raise ProviderError("http_error", f"Provider HTTP {status}", status=status)
        parser = _parse_ollama if kind == "ollama" else _parse_openai
        return parser(body, provider)

    # --------------------------------------------------------------- public
    def create(self, name: str, kind: str, base_url: str, **fields: Any) -> Dict[str, Any]:
        if self.settings is not None:
            base_url = validate_provider_url(base_url, self.settings)
        return self.db.create_provider(name, kind, base_url, **fields)

    def update(self, provider_id: str, **fields: Any) -> Dict[str, Any]:
        if "base_url" in fields and self.settings is not None:
            fields["base_url"] = validate_provider_url(fields["base_url"], self.settings)
        return self.db.update_provider(provider_id, **fields)

    def list(self) -> List[Dict[str, Any]]:
        return self.db.list_providers()

    def get(self, provider_id: str) -> Optional[Dict[str, Any]]:
        return self.db.get_provider(provider_id)

    def delete(self, provider_id: str) -> bool:
        return self.db.delete_provider(provider_id)

    def bind(self, bot_id: str, *, primary_id: str = "", fallback_id: str = "") -> Dict[str, Any]:
        for role, identifier in (("primary", primary_id), ("fallback", fallback_id)):
            if identifier and self.db.get_provider(identifier) is None:
                raise ProviderError("unknown_provider", f"{role} Provider {identifier} 不存在")
        return self.db.set_model_binding(bot_id, primary_id=primary_id, fallback_id=fallback_id)

    def binding(self, bot_id: str) -> Dict[str, Any]:
        record = self.db.get_model_binding(bot_id)
        for role in ("primary", "fallback"):
            identifier = str(record.get(f"{role}_id") or "")
            provider = self.db.get_provider(identifier) if identifier else None
            record[f"{role}_name"] = str((provider or {}).get("name") or "")
            record[f"{role}_ready"] = bool(provider and provider.get("enabled"))
        return record

    def _audit_switch(
        self,
        bot_id: str,
        primary: Mapping[str, Any],
        fallback: Mapping[str, Any],
        error: ProviderError,
        *,
        correlation_id: str = "",
    ) -> None:
        self._switches += 1
        try:
            self.db.log_negotiation(
                "reasoner",
                "provider_failover",
                bot_id=bot_id,
                level="warn",
                correlation_id=correlation_id,
                detail=(f"{primary.get('id')}->{fallback.get('id')} {error.code}")[:160],
                data={
                    "primary_id": str(primary.get("id") or ""),
                    "fallback_id": str(fallback.get("id") or ""),
                    "error_code": error.code,
                    "status": error.status,
                },
            )
        except Exception:  # noqa: BLE001 - 审计是旁路
            pass
        try:
            admin_audit.record(
                self.db,
                "provider.switch",
                target=str(fallback.get("id") or ""),
                fields=("primary_id", "fallback_id"),
                detail=f"{error.code}",
            )
        except Exception:  # noqa: BLE001
            pass

    async def chat(
        self,
        bot_id: str,
        messages: Sequence[Mapping[str, Any]],
        *,
        tools: Optional[Sequence[Mapping[str, Any]]] = None,
        timeout: float = DEFAULT_TIMEOUT,
        correlation_id: str = "",
    ) -> ProviderReply:
        binding = self.db.get_model_binding(bot_id)
        primary_id = str(binding.get("primary_id") or "")
        fallback_id = str(binding.get("fallback_id") or "")
        primary = self.db.get_provider(primary_id) if primary_id else None
        fallback = self.db.get_provider(fallback_id) if fallback_id else None
        if primary is None and fallback is not None:
            primary, fallback = fallback, None
        if primary is None:
            raise ProviderError("no_provider", "该 Bot 未绑定模型 Provider")
        if not primary.get("enabled"):
            raise ProviderError("provider_disabled", "主用 Provider 已停用")
        attempts: List[Dict[str, Any]] = []
        started = self.clock()
        self._calls += 1
        try:
            content, finish_reason, calls = await self._call(primary, messages, tools, timeout=timeout)
        except ProviderError as exc:
            self._failures += 1
            attempts.append({"role": "primary", "provider_id": primary.get("id"),
                             "status": exc.status, "error_code": exc.code})
            if not exc.retryable or not fallback or not fallback.get("enabled"):
                raise
            try:
                content, finish_reason, calls = await self._call(
                    fallback, messages, tools, timeout=timeout
                )
            except ProviderError as second:
                self._failures += 1
                attempts.append({"role": "fallback", "provider_id": fallback.get("id"),
                                 "status": second.status, "error_code": second.code})
                raise ProviderError(
                    second.code,
                    f"主备 Provider 均失败（{exc.code}/{second.code}）",
                    retryable=False,
                    status=second.status,
                ) from second
            self._audit_switch(bot_id, primary, fallback, exc, correlation_id=correlation_id)
            attempts.append({"role": "fallback", "provider_id": fallback.get("id"),
                             "status": 200, "error_code": ""})
            used_provider = fallback
            used_role = "fallback"
            switched = True
        else:
            attempts.append({"role": "primary", "provider_id": primary.get("id"),
                             "status": 200, "error_code": ""})
            used_provider = primary
            used_role = "primary"
            switched = False
        return ProviderReply(
            content=content[:MAX_CONTENT_CHARS],
            provider_id=str(used_provider.get("id") or ""),
            model=str(used_provider.get("model") or ""),
            used=used_role,
            switched=switched,
            finish_reason=finish_reason,
            tool_calls=calls[:8],
            attempts=attempts,
            latency_ms=round((self.clock() - started) * 1000.0, 3),
        )

    async def probe(
        self, provider_id: str, *, timeout: float = PROBE_TIMEOUT
    ) -> Dict[str, Any]:
        provider = self.db.get_provider(provider_id)
        if provider is None:
            raise ProviderError("not_found", "Provider 不存在")
        base_url = str(provider.get("base_url") or "")
        if self.settings is not None:
            base_url = validate_provider_url(base_url, self.settings)
        kind = str(provider.get("kind") or "openai")
        url = probe_endpoint(base_url, kind)
        started = self.clock()
        self._probes += 1
        status = 0
        code = ""
        try:
            status, _body = await asyncio.wait_for(
                self._transport("GET", url, self._headers(provider), {}, timeout),
                timeout=timeout + 2.0,
            )
            if status >= 400:
                code = f"http_{status}"
            elif status < 200 or status >= 300:
                code = "bad_status"
        except asyncio.TimeoutError:
            code = "timeout"
        except ProviderError as exc:
            code = exc.code
        except Exception as exc:  # noqa: BLE001
            code = type(exc).__name__.lower()[:40]
        ok = not code
        stamp = self.clock()
        try:
            self.db.update_provider(
                provider_id,
                last_probe_at=stamp,
                last_probe_status=("ok" if ok else code)[:40],
            )
        except LedgerError:
            pass
        try:
            self.db.log_negotiation(
                "reasoner",
                "provider_probe",
                level="info" if ok else "warn",
                detail=str(provider.get("id") or "")[:64],
                data={
                    "provider_id": str(provider.get("id") or ""),
                    "kind": kind,
                    "status": int(status),
                    "error_code": code,
                },
                latency_ms=round((stamp - started) * 1000.0, 3),
            )
        except Exception:  # noqa: BLE001
            pass
        return {
            "provider": public_provider(self.db.get_provider(provider_id) or provider),
            "ok": ok,
            "status": int(status),
            "error_code": code,
            "latency_ms": round((stamp - started) * 1000.0, 3),
        }

    def health(self) -> Dict[str, Any]:
        return {
            "providers": len(self.db.list_providers()),
            "calls": self._calls,
            "failures": self._failures,
            "switches": self._switches,
            "probes": self._probes,
        }


def add_provider_routes(app: Any) -> None:
    from .main import body_of, fail, ok, require_admin, stack_of  # noqa: PLC0415

    def registry(request: Request) -> ProviderRegistry:
        found = getattr(stack_of(request), "providers", None)
        if found is None:
            raise HTTPException(
                status_code=503,
                detail={"ok": False, "error_code": 503, "description": "Provider 注册表未装配"},
            )
        return found

    def need(provider_id: Any) -> str:
        value = str(provider_id or "").strip()
        if not value:
            raise HTTPException(status_code=400, detail={"ok": False, "description": "缺少 Provider id"})
        return value

    def audited(db: Database, action: str, *, bot_id: str = "", target: str,
                fields: Sequence[str], detail: str = "") -> None:
        try:
            admin_audit.record(
                db, action, bot_id=bot_id, target=target, fields=fields, detail=detail
            )
        except Exception:  # noqa: BLE001 - 审计失败不改变业务结果
            pass

    def error_response(exc: Exception) -> Any:
        if isinstance(exc, ProviderError):
            return fail(400, exc.message, error=exc.code)
        if isinstance(exc, LedgerError):
            return fail(400, str(exc), error="ledger")
        raise exc

    @app.get("/api/admin/providers")
    async def providers_list(request: Request, _=Depends(require_admin)) -> Dict[str, Any]:
        reg = registry(request)
        records = reg.list()
        return ok({
            "providers": [public_provider(item) for item in records],
            "total": len(records),
            "kinds": list(PROVIDER_KINDS),
            "health": reg.health(),
        })

    @app.post("/api/admin/providers")
    async def providers_create(request: Request, _=Depends(require_admin)) -> Any:
        body = await body_of(request)
        try:
            record = registry(request).create(
                str(body.get("name") or ""),
                str(body.get("kind") or "openai"),
                str(body.get("base_url") or ""),
                model=str(body.get("model") or ""),
                api_key=str(body.get("api_key") or ""),
                enabled=bool(body.get("enabled", True)),
                note=str(body.get("note") or ""),
            )
        except (ProviderError, LedgerError) as exc:
            return error_response(exc)
        audited(stack_of(request).db, "provider.create", target=str(record.get("id") or ""),
                fields=("name", "kind", "base_url", "model", "api_key", "enabled"))
        return ok({"provider": public_provider(record)})

    @app.post("/api/admin/providers/{provider_id}")
    async def providers_update(request: Request, provider_id: str, _=Depends(require_admin)) -> Any:
        body = await body_of(request)
        allowed = ("name", "kind", "base_url", "model", "api_key", "enabled", "note")
        changes: Dict[str, Any] = {}
        for key in allowed:
            if key not in body:
                continue
            value = body.get(key)
            if key == "api_key":
                text = str(value or "")
                if not text or text.startswith("****"):
                    continue
                changes[key] = text
                continue
            if key == "enabled":
                changes[key] = bool(value)
            else:
                changes[key] = str(value or "")
        if not changes:
            return fail(400, "没有可更新的字段")
        try:
            record = registry(request).update(need(provider_id), **changes)
        except (ProviderError, LedgerError) as exc:
            return error_response(exc)
        audited(stack_of(request).db, "provider.update", target=str(record.get("id") or ""),
                fields=tuple(changes))
        return ok({"provider": public_provider(record)})

    @app.delete("/api/admin/providers/{provider_id}")
    async def providers_delete(request: Request, provider_id: str, _=Depends(require_admin)) -> Any:
        identifier = need(provider_id)
        try:
            removed = registry(request).delete(identifier)
        except (ProviderError, LedgerError) as exc:
            return error_response(exc)
        if not removed:
            return fail(404, "Provider 不存在")
        audited(stack_of(request).db, "provider.delete", target=identifier, fields=("id",))
        return ok({"deleted": identifier})

    @app.post("/api/admin/providers/{provider_id}/probe")
    async def providers_probe(request: Request, provider_id: str, _=Depends(require_admin)) -> Any:
        try:
            result = await registry(request).probe(need(provider_id))
        except (ProviderError, LedgerError) as exc:
            return error_response(exc)
        return ok(result)

    @app.get("/api/admin/bots/{bot_id}/binding")
    async def binding_get(request: Request, bot_id: str, _=Depends(require_admin)) -> Any:
        stack = stack_of(request)
        if stack.db.get_bot(bot_id) is None:
            return fail(404, "Bot 不存在")
        return ok({"binding": registry(request).binding(bot_id)})

    @app.post("/api/admin/bots/{bot_id}/binding")
    async def binding_set(request: Request, bot_id: str, _=Depends(require_admin)) -> Any:
        body = await body_of(request)
        primary_id = str(body.get("primary_id") or body.get("primary") or "")
        fallback_id = str(body.get("fallback_id") or body.get("fallback") or "")
        try:
            record = registry(request).bind(
                bot_id, primary_id=primary_id, fallback_id=fallback_id
            )
        except (ProviderError, LedgerError) as exc:
            return error_response(exc)
        audited(stack_of(request).db, "provider.bind", bot_id=bot_id, target=bot_id,
                fields=("primary_id", "fallback_id"))
        versioner = getattr(stack_of(request), "versions", None)
        if versioner is not None:
            versioner.snapshot_safely(bot_id, note="provider.bind")
        return ok({"binding": registry(request).binding(bot_id)})


__all__ = (
    "DEFAULT_TIMEOUT",
    "MAX_MESSAGES",
    "PROBE_TIMEOUT",
    "ProviderError",
    "ProviderRegistry",
    "ProviderReply",
    "add_provider_routes",
    "chat_endpoint",
    "probe_endpoint",
    "provider_domains",
    "public_provider",
    "validate_provider_url",
)
