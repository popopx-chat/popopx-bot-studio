"""浏览器初始化向导 ``/setup``：状态机、永久防重装锁、配置落盘与 Tunnel 指南。

状态文件是 ``<data_dir>/setup.state.json``（0600，不含任何秘密）。一旦写入了
``completed: true``，向导即永久锁定：``POST /api/setup/complete`` 恒返回
``403 setup_already_completed``，``GET /setup`` 恒 302 跳首页；只有人工删除
状态文件才会重新武装。

向导最多写三个文件（全部 0600、原子替换）：

* ``<data_dir>/admin.token``——管理员凭证；零配置进程按文件实时解析，向导
  完成后浏览器会话立即生效，无需重启；
* ``<data_dir>/studio.env``——托管配置（HOST/PORT/ALLOW_LAN），加载优先级
  进程环境 > ``studio.env`` > 仓库 ``.env``；
* ``<data_dir>/setup.state.json``——完成状态与模式记录，最后写入（提交点）。

安全边界（与 service-suite 的 setup 标准一致）：

* 直连回环且无 ``X-Forwarded-*``/``Forwarded``/``CF-Connecting-IP`` 头时
  可免令牌完成首次初始化；反代/远程来源必须携带现有管理员令牌（401）；
* ``STUDIO_ENV=production``、``POPOPX_STUDIO_STRICT_SECRETS=1`` 或令牌来自
  显式配置（进程环境/studio.env/仓库 .env）时向导整体不可用
  （``403 setup_requires_external_config``）——外部配置拥有管理面。

Cloudflare Tunnel 分步指南是本模块的①单一数据源（``tunnel_guide``）：向导页
与控制台「设置」面板共用同一份中英双语、可整段复制的命令清单。
"""

from __future__ import annotations

import json
import logging
import os
import re
import secrets
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from fastapi import Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from .config import Settings, WEAK_ADMIN_TOKENS, is_loopback_host

SETUP_SCHEMA = "popopx.studio.setup-state.v1"
SETUP_STATE_FILE = "setup.state.json"
MANAGED_ENV_FILE = "studio.env"
MODES = ("loopback", "tunnel", "domain")
LOCALES = ("zh", "en")
PASSWORD_MIN = 12
PASSWORD_MAX = 128
BODY_LIMIT = 16 * 1024
#: 出现任一转发头就说明请求可能经过反向代理，回环来源不再可信。
FORWARDED_HEADER_KEYS = (
    "x-forwarded-for",
    "x-forwarded-host",
    "x-forwarded-proto",
    "forwarded",
    "x-real-ip",
    "cf-connecting-ip",
)
_DOMAIN_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$")
_IPV4_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
_PORT_RE = re.compile(r"^\d{1,5}$")


# ------------------------------------------------------------------ state
def state_path(settings: Settings) -> Path:
    return settings.data_dir / SETUP_STATE_FILE


def managed_env_path(settings: Settings) -> Path:
    return settings.data_dir / MANAGED_ENV_FILE


def read_state(settings: Settings) -> Dict[str, Any]:
    try:
        payload = json.loads(state_path(settings).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(payload, dict) or payload.get("schema") != SETUP_SCHEMA:
        return {}
    return payload


def is_completed(settings: Settings) -> bool:
    return read_state(settings).get("completed") is True


def external_lock(settings: Settings) -> str:
    """向导不可用的外部原因；空串表示可用。

    显式配置（进程环境 / 仓库 .env / 手工 studio.env / 严格密钥模式）拥有
    管理面，向导不得覆盖；完成后由状态文件兜底，与此函数无关。
    """
    if settings.environment == "production":
        return "production"
    if settings.strict_secrets:
        return "strict_secrets"
    if settings.admin_token_source:
        return settings.admin_token_source
    return ""


def _write_atomic(path: Path, text: str, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        os.fchmod(descriptor, mode)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


# ------------------------------------------------------------ credential
def peer_may_skip_credential(headers: Mapping[str, str], client_host: str) -> bool:
    """直连回环且没有任何转发痕迹时才允许免令牌调用向导接口。

    ``headers`` 可以传 Starlette ``Headers``（大小写不敏感）或小写键的普通
    dict——后者是本仓库自检里的通行写法。
    """
    host = str(client_host or "").strip().strip("[]").lower()
    if not host or not is_loopback_host(host):
        return False
    for name in FORWARDED_HEADER_KEYS:
        if str(headers.get(name) or "").strip():
            return False
    return True


# ------------------------------------------------------------- validate
def _parse_port(value: Any) -> Optional[int]:
    if value in (None, ""):
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        port = value
    else:
        text = str(value).strip()
        if not _PORT_RE.match(text):
            return None
        port = int(text)
    return port if 1 <= port <= 65535 else None


def validate_payload(payload: Any) -> Tuple[Dict[str, Any], List[str]]:
    """返回 (清洗后的字段, 问题清单)；问题非空时禁止落盘。"""
    problems: List[str] = []
    if not isinstance(payload, Mapping):
        return {}, ["请求体必须是 JSON 对象"]
    mode = str(payload.get("mode") or "").strip().lower()
    if mode not in MODES:
        problems.append("mode 只允许 " + " / ".join(MODES))
    password = str(payload.get("password") or "")
    if len(password) < PASSWORD_MIN:
        problems.append(f"管理员密码至少 {PASSWORD_MIN} 个字符")
    elif len(password) > PASSWORD_MAX:
        problems.append(f"管理员密码不能超过 {PASSWORD_MAX} 个字符")
    elif password.strip().lower() in WEAK_ADMIN_TOKENS:
        problems.append("管理员密码不能是常见弱口令/示例占位")
    language = str(payload.get("language") or "zh").strip().lower()
    if language not in LOCALES:
        problems.append("language 只允许 zh 或 en")
    allow_lan = payload.get("allow_lan") is True
    host = str(payload.get("host") or "").strip() or "127.0.0.1"
    domain = str(payload.get("domain") or "").strip().lower().rstrip(".")
    if mode == "domain":
        if not domain:
            problems.append("自有域名模式必须填写域名")
        elif len(domain) > 253 or not _DOMAIN_RE.match(domain):
            problems.append("域名必须是合法小写 DNS 名（不含协议与端口）")
    else:
        domain = ""
        if allow_lan:
            problems.append("只有自有域名模式允许额外开启局域网监听")
    if allow_lan:
        if is_loopback_host(host):
            problems.append("开启局域网监听时 host 不能是回环地址")
        elif not _IPV4_RE.match(host):
            problems.append("局域网监听 host 必须是 IPv4 字面量（如 192.168.1.10）")
        elif any(int(part) > 255 for part in host.split(".")):
            problems.append("局域网监听 host 不是合法 IPv4 地址")
    else:
        host = "127.0.0.1"
    raw_port = payload.get("port")
    port = _parse_port(raw_port)
    if raw_port not in (None, "") and port is None:
        problems.append("port 必须是 1-65535 的整数")
    clean = {
        "mode": mode,
        "password": password,
        "language": language,
        "allow_lan": allow_lan and mode == "domain",
        "host": host,
        "domain": domain,
        "port": port,
    }
    return clean, problems


# ---------------------------------------------------------------- apply
def _managed_env_text(settings: Settings, host: str, port: int, allow_lan: bool) -> str:
    lines = [
        "# 由 /setup 初始化向导写入；每次初始化整体重写，请勿手工混排。",
        "# 加载优先级：进程环境 > 本文件 > 仓库 .env（见 config.load_settings）。",
        f"STUDIO_HOST={host}",
        f"STUDIO_PORT={int(port)}",
        f"STUDIO_ALLOW_LAN={'1' if allow_lan else '0'}",
    ]
    return "\n".join(lines) + "\n"


def apply_setup(settings: Settings, clean: Dict[str, Any]) -> Dict[str, Any]:
    """落盘顺序：托管配置 → 管理员令牌 → 状态（提交点，最后写）。

    任何一步抛错都不会留下「已锁定但配置未写完」的半状态：状态文件缺失时
    向导仍可用，重新提交即可。
    """
    target_port = clean["port"] if clean["port"] is not None else settings.port
    _write_atomic(
        managed_env_path(settings),
        _managed_env_text(settings, clean["host"], target_port, bool(clean["allow_lan"])),
    )
    _write_atomic(settings.admin_token_file, clean["password"])
    state = {
        "schema": SETUP_SCHEMA,
        "completed": True,
        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "mode": clean["mode"],
        "domain": clean["domain"],
        "host": clean["host"],
        "port": int(target_port),
        "language": clean["language"],
        "allow_lan": bool(clean["allow_lan"]),
    }
    _write_atomic(state_path(settings), json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    restart_required = (
        int(target_port) != int(settings.port)
        or clean["host"] != settings.host
        or bool(clean["allow_lan"]) != bool(settings.allow_lan)
    )
    return {"state": state, "restart_required": restart_required}


# ---------------------------------------------------------------- status
def status(settings: Settings, *, peer_skip: bool, authenticated: bool) -> Dict[str, Any]:
    state = read_state(settings)
    completed = state.get("completed") is True
    lock = "" if completed else external_lock(settings)
    payload: Dict[str, Any] = {
        "schema": "popopx.studio.setup-status.v1",
        "completed": completed,
        "locked_reason": "completed" if completed else lock,
        "requires_credential": (not completed) and not lock and not peer_skip,
    }
    if peer_skip or authenticated:
        payload.update(
            {
                "host": settings.host,
                "port": settings.port,
                "mode": state.get("mode") or "",
                "domain": state.get("domain") or "",
                "completed_at": state.get("completed_at") or "",
                "language": state.get("language") or "",
                "guide": tunnel_guide(settings.port, state.get("domain") or ""),
            }
        )
    return payload


# ----------------------------------------------------------------- guide
def tunnel_guide(port: int, domain: str = "") -> Dict[str, Any]:
    """中英双语 Cloudflare Tunnel 分步指南（单一数据源，页面与控制台共用）。"""
    origin = f"http://127.0.0.1:{int(port)}"
    hostname = domain or "studio.example.com"
    return {
        "zh": {
            "title": "Cloudflare Tunnel 零公网穿透（无需公网 IP、无需开放端口）",
            "intro": (
                "cloudflared 在本机把回环端口安全地映射到你的域名：Studio 始终只监听 "
                f"127.0.0.1:{int(port)}，公网流量由 Cloudflare 边缘终结 TLS 后经隧道送达。"
            ),
            "steps": [
                {
                    "title": "1. 安装 cloudflared",
                    "commands": [
                        "# macOS（Homebrew）\nbrew install cloudflared",
                        "# Debian/Ubuntu（amd64）\n"
                        "curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb -o cloudflared.deb\n"
                        "sudo dpkg -i cloudflared.deb",
                    ],
                },
                {
                    "title": "2. 登录 Cloudflare（浏览器授权一次）",
                    "commands": ["cloudflared tunnel login"],
                },
                {
                    "title": "3. 创建命名隧道",
                    "commands": ["cloudflared tunnel create popopx-studio"],
                },
                {
                    "title": "4. 把域名路由到隧道",
                    "commands": [f"cloudflared tunnel route dns popopx-studio {hostname}"],
                },
                {
                    "title": "5. 写入口配置 ~/.cloudflared/config.yml",
                    "commands": [
                        "tunnel: popopx-studio\n"
                        "credentials-file: /root/.cloudflared/<隧道ID>.json\n"
                        "ingress:\n"
                        f"  - hostname: {hostname}\n"
                        f"    service: {origin}\n"
                        "  - service: http_status:404"
                    ],
                },
                {
                    "title": "6. 运行隧道（常驻安装见下一步注释）",
                    "commands": [
                        "cloudflared tunnel run popopx-studio",
                        "# 常驻为系统服务：\nsudo cloudflared service install",
                    ],
                },
                {
                    "title": "7. 打开 https://<你的域名>/ 验收",
                    "commands": [
                        f"curl -sS -o /dev/null -w '%{{http_code}}\\n' https://{hostname}/healthz"
                    ],
                },
            ],
            "notes": [
                "向导完成后 /setup 永久锁定；远程浏览器在完成前必须填写现有管理员令牌。",
                "本机没有域名也可以先试临时隧道（每次启动换随机域名）：\n"
                f"cloudflared tunnel --url {origin}",
                "Studio 不需要任何防火墙入站端口；Cloudflare 面板也无需加规则。",
            ],
        },
        "en": {
            "title": "Cloudflare Tunnel zero-exposure ingress (no public IP, no open ports)",
            "intro": (
                "cloudflared maps a loopback port to your domain from this machine: Studio keeps "
                f"listening on 127.0.0.1:{int(port)} only, and public traffic is TLS-terminated at "
                "Cloudflare's edge and delivered through the tunnel."
            ),
            "steps": [
                {
                    "title": "1. Install cloudflared",
                    "commands": [
                        "# macOS (Homebrew)\nbrew install cloudflared",
                        "# Debian/Ubuntu (amd64)\n"
                        "curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb -o cloudflared.deb\n"
                        "sudo dpkg -i cloudflared.deb",
                    ],
                },
                {
                    "title": "2. Log in to Cloudflare (one browser approval)",
                    "commands": ["cloudflared tunnel login"],
                },
                {
                    "title": "3. Create a named tunnel",
                    "commands": ["cloudflared tunnel create popopx-studio"],
                },
                {
                    "title": "4. Route your domain to the tunnel",
                    "commands": [f"cloudflared tunnel route dns popopx-studio {hostname}"],
                },
                {
                    "title": "5. Write ~/.cloudflared/config.yml",
                    "commands": [
                        "tunnel: popopx-studio\n"
                        "credentials-file: /root/.cloudflared/<TUNNEL_ID>.json\n"
                        "ingress:\n"
                        f"  - hostname: {hostname}\n"
                        f"    service: {origin}\n"
                        "  - service: http_status:404"
                    ],
                },
                {
                    "title": "6. Run the tunnel (install as a service below)",
                    "commands": [
                        "cloudflared tunnel run popopx-studio",
                        "# Run as a system service:\nsudo cloudflared service install",
                    ],
                },
                {
                    "title": "7. Open https://<your-domain>/ to verify",
                    "commands": [
                        f"curl -sS -o /dev/null -w '%{{http_code}}\\n' https://{hostname}/healthz"
                    ],
                },
            ],
            "notes": [
                "The wizard locks /setup permanently once completed; remote browsers must supply "
                "the current admin token before completion.",
                "No domain yet? Try a quick tunnel (random hostname per run):\n"
                f"cloudflared tunnel --url {origin}",
                "Studio needs no inbound firewall ports and no Cloudflare dashboard rules.",
            ],
        },
    }


# ---------------------------------------------------------------- routes
def add_setup_routes(app: Any) -> None:  # noqa: ANN401 - FastAPI app
    from . import rate_limit  # noqa: PLC0415
    from .main import (  # noqa: PLC0415 - main 顶层导入本模块，反向引用延后
        COOKIE_SESSION_MAX_AGE,
        CSRF_COOKIE,
        STATIC_DIR,
        TOKEN_COOKIE,
        _host_matches,
        fail,
        log_event,
        ok,
        stack_of,
        token_ok,
    )

    page = STATIC_DIR / "setup.html"

    def cookie_secure(request: Request) -> bool:
        forwarded = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
        return request.url.scheme == "https" or forwarded == "https"

    def peer_host(request: Request) -> str:
        return request.client.host if request.client else ""

    def may_skip(request: Request) -> bool:
        return peer_may_skip_credential(request.headers, peer_host(request))

    @app.get("/setup", include_in_schema=False)
    async def setup_page(request: Request) -> Any:  # noqa: ANN401
        settings = stack_of(request).settings
        if is_completed(settings):
            return RedirectResponse("/", status_code=302)
        if not page.is_file():
            return fail(404, "初始化页尚未安装（缺少 setup.html）")
        response = HTMLResponse(page.read_text(encoding="utf-8"))
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/setup/status", include_in_schema=False)
    async def setup_status(request: Request) -> Dict[str, Any]:
        settings = stack_of(request).settings
        return ok(
            status(settings, peer_skip=may_skip(request), authenticated=token_ok(request, settings))
        )

    @app.post("/api/setup/complete", include_in_schema=False)
    async def setup_complete(request: Request) -> Any:  # noqa: ANN401
        settings = stack_of(request).settings
        if is_completed(settings):
            return fail(403, "初始化已完成，向导已永久锁定", error="setup_already_completed")
        lock = external_lock(settings)
        if lock:
            return fail(
                403,
                "配置由外部环境管理，向导不可用；请直接维护现有配置",
                error="setup_requires_external_config",
                reason=lock,
            )
        if not may_skip(request):
            limiter = rate_limit.auth_limiter()
            key = rate_limit.auth_key("setup", peer_host(request))
            retry = limiter.check(key)
            if retry:
                return fail(429, "认证失败次数过多，请稍后再试", error="setup_rate_limited")
            if not token_ok(request, settings):
                limiter.record(key)
                log_event(
                    "security", "setup.auth_failure", result="denied",
                    level=logging.WARNING, client=peer_host(request),
                    method=request.method, path=request.url.path, status=401,
                )
                return fail(401, "远程访问需要现有管理员令牌", error="setup_requires_token")
            limiter.clear(key)
        # 双重提交式 CSRF 之外还有两层：强制 JSON Content-Type（跨站 fetch 必
        # 触发预检）与 Origin/Referer 同源比较（curl 无这两头时放行）。
        content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
        if content_type != "application/json":
            return fail(415, "只接受 application/json", error="setup_invalid_content_type")
        origin = request.headers.get("origin", "")
        referer = request.headers.get("referer", "")
        host_header = request.headers.get("host", "")
        if origin and not _host_matches(origin, host_header):
            return fail(403, "Origin 与请求 Host 不一致", error="setup_cross_origin")
        if not origin and referer and not _host_matches(referer, host_header):
            return fail(403, "Referer 与请求 Host 不一致", error="setup_cross_origin")
        body = await request.body()
        if len(body) > BODY_LIMIT:
            return fail(413, "请求体过大", error="setup_body_too_large")
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return fail(400, "请求体必须是 JSON", error="setup_invalid_payload")
        clean, problems = validate_payload(payload)
        if problems:
            return fail(
                400, "参数校验失败", error="setup_invalid_payload", problems=problems
            )
        result = apply_setup(settings, clean)
        state = result["state"]
        csrf = secrets.token_urlsafe(24)
        secure = cookie_secure(request)
        response = JSONResponse(
            ok(
                {
                    "completed": True,
                    "mode": state["mode"],
                    "restart_required": bool(result["restart_required"]),
                    "redirect": "/",
                }
            )
        )
        response.set_cookie(
            TOKEN_COOKIE, clean["password"], max_age=COOKIE_SESSION_MAX_AGE, path="/",
            httponly=True, samesite="strict", secure=secure,
        )
        response.set_cookie(
            CSRF_COOKIE, csrf, max_age=COOKIE_SESSION_MAX_AGE, path="/",
            httponly=False, samesite="strict", secure=secure,
        )
        log_event(
            "security", "setup.completed", client=peer_host(request),
            method=request.method, path=request.url.path, status=200,
            mode=state["mode"], restart_required=bool(result["restart_required"]),
        )
        return response
