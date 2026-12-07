"""出网守卫（SSRF）：scheme/端口白名单、解析后 IP 类别校验、连接钉扎与响应上限。

DNS rebinding 的窗口在「校验解析结果」与「真正连接时再次解析」之间。这里先把域名解析
成 IP 并逐个校验类别，再把连接目标改写成已校验的 IP：``Host`` 头保留原域名、TLS 用
``sni_hostname`` 扩展按域名验证书——连接落在哪个地址是确定的，证书校验也不退化。

策略要点：

* 只允许显式列出的 scheme 与端口（默认：https + 443；回环目标由调用方显式放行）；
* 拒绝回环/私网/链路本地/组播/保留/未指定/非全局地址，以及云 metadata 主机名与
  特殊 metadata 地址；
* 解析缓存 30 秒（缓存期内复用已校验 IP，钉扎让窗口只剩「解析那一刻」）；
* 重定向一律不跟随：3xx 直接按失败处理，杜绝「跳去内网再校验一次」的绕过面；
* 响应体按 ``max_bytes`` 边流边数，超限即断（不先落内存再判断）。
"""

from __future__ import annotations

import ipaddress
import json
import socket
import threading
import time
from functools import partial
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
from urllib.parse import urlsplit, urlunsplit

MAX_URL_CHARS = 2048
DEFAULT_TIMEOUT = 5.0
MAX_RESPONSE_BYTES = 2_000_000
RESOLVE_TTL_SECONDS = 30.0
DEFAULT_PORTS = (443,)
#: 出站 Webhook 授权端口：443 与 8443（历史自定义端口，见 P1-REPORT 偏差记录）。
WEBHOOK_PORTS = (443, 8443)

#: 云厂商 metadata / 实例身份服务的主机名（解析前先按名字拒）。
BLOCKED_HOSTNAMES = frozenset({
    "localhost",
    "metadata",
    "metadata.google.internal",
    "metadata.goog",
    "instance-data",
    "instance-data.ec2.internal",
})

#: 特殊 metadata 地址（其余私有/链路本地由 IP 类别校验覆盖）。
BLOCKED_IPS = frozenset({
    "169.254.169.254",      # AWS / GCP / Azure / OpenStack
    "169.254.170.2",        # AWS ECS task metadata
    "100.100.100.200",      # Alibaba Cloud
    "fd00:ec2::254",        # AWS IMDS IPv6
})


class EgressBlocked(ValueError):
    """``code`` 稳定可判，``description`` 不含任何凭证值。"""

    def __init__(self, code: str, description: str):
        super().__init__(description)
        self.code = code
        self.description = description


def _blocked(code: str, description: str) -> EgressBlocked:
    return EgressBlocked(code, description)


def is_loopback_name(host: str) -> bool:
    name = str(host or "").strip().lower().rstrip(".")
    if name == "localhost" or name.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


def ip_allowed(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> Tuple[bool, str]:
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    if str(ip) in BLOCKED_IPS:
        return False, "metadata 地址"
    if ip.is_loopback:
        return False, "回环地址"
    if ip.is_link_local:
        return False, "链路本地地址"
    if ip.is_private:
        return False, "私有地址"
    if ip.is_multicast:
        return False, "组播地址"
    if ip.is_reserved or ip.is_unspecified:
        return False, "保留/未指定地址"
    if not ip.is_global:
        return False, "非全局可路由地址"
    return True, ""


class Target:
    __slots__ = ("url", "scheme", "host", "port", "path", "query")

    def __init__(self, url: str, scheme: str, host: str, port: int, path: str, query: str):
        self.url = url
        self.scheme = scheme
        self.host = host
        self.port = port
        self.path = path
        self.query = query

    @property
    def default_port(self) -> int:
        return 443 if self.scheme == "https" else 80

    @property
    def host_header(self) -> str:
        return self.host if self.port == self.default_port else f"{self.host}:{self.port}"


def check_url(
    url: Any,
    *,
    schemes: Sequence[str] = ("https",),
    ports: Sequence[int] = DEFAULT_PORTS,
    allow_loopback: bool = False,
) -> Target:
    """语法与类别校验（不做 DNS）；回环目标只有在 ``allow_loopback`` 时才放行。"""
    text = str(url if url is not None else "").strip()
    if not text:
        raise _blocked("bad_url", "URL 不能为空")
    if len(text) > MAX_URL_CHARS:
        raise _blocked("bad_url", f"URL 不得超过 {MAX_URL_CHARS} 字符")
    if any(ch in text for ch in "\r\n\t "):
        raise _blocked("bad_url", "URL 不允许空白或换行")
    parts = urlsplit(text)
    scheme = (parts.scheme or "").lower()
    if scheme not in schemes:
        raise _blocked("bad_scheme", f"不允许的协议 {scheme or '(空)'}；只接受 {'/'.join(schemes)}")
    if parts.username or parts.password:
        raise _blocked("bad_url", "URL 不允许内嵌账号密码")
    host = (parts.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise _blocked("bad_url", "URL 缺少主机名")
    try:
        port = parts.port
    except ValueError as exc:
        raise _blocked("bad_url", "URL 端口不合法") from exc
    default = 443 if scheme == "https" else 80
    if port is None:
        port = default
    if not 1 <= port <= 65535:
        raise _blocked("bad_port", "URL 端口越界")
    loopback = is_loopback_name(host)
    if host in BLOCKED_HOSTNAMES and host != "localhost":
        raise _blocked("blocked_host", "禁止访问云 metadata / 实例身份服务")
    if scheme == "http" and not loopback:
        raise _blocked("bad_scheme", "明文 http 只允许回环目标，远端必须使用 https")
    if not loopback and port not in tuple(ports):
        raise _blocked("bad_port", f"不允许的端口 {port}；只接受 {', '.join(str(p) for p in ports)}")
    if loopback:
        if not allow_loopback:
            raise _blocked("blocked_address", "回环地址默认禁止出网")
    else:
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            ip = None
        if ip is not None:
            allowed, reason = ip_allowed(ip)
            if not allowed:
                raise _blocked("blocked_address", f"IP 字面量属于{reason}，禁止出网")
    return Target(text, scheme, host, port, parts.path or "/", parts.query)


# ------------------------------------------------------------------ resolution
_resolve_cache: Dict[Tuple[str, int], Tuple[float, Tuple[str, ...]]] = {}
_resolve_lock = threading.Lock()


def clear_cache() -> None:
    with _resolve_lock:
        _resolve_cache.clear()


def _validate_resolved(name: str, ips: Iterable[str], *, allow_loopback: bool) -> None:
    """逐个校验解析结果；缓存命中时同样要过这一关，策略不能随缓存被复用。"""
    for address in ips:
        parsed = ipaddress.ip_address(address)
        if parsed.is_loopback and allow_loopback:
            continue
        allowed, reason = ip_allowed(parsed)
        if not allowed:
            raise _blocked("blocked_address", f"{name[:64]} 解析到{reason}，禁止出网")


def resolve_checked(host: str, port: int, *, allow_loopback: bool = False) -> List[str]:
    """解析域名并逐个校验 IP 类别；任一地址不合规即整体拒绝（不给攻击者挑入口）。"""
    name = str(host or "").strip().lower().rstrip(".")
    if name in BLOCKED_HOSTNAMES and name != "localhost":
        raise _blocked("blocked_host", "禁止访问云 metadata / 实例身份服务")
    try:
        literal = ipaddress.ip_address(name)
    except ValueError:
        literal = None
    if literal is not None:
        allowed, reason = ip_allowed(literal)
        if literal.is_loopback and allow_loopback:
            return [name]
        if not allowed:
            raise _blocked("blocked_address", f"目标属于{reason}，禁止出网")
        return [name]
    now = time.monotonic()
    key = (name, int(port))
    with _resolve_lock:
        cached = _resolve_cache.get(key)
    if cached is not None and now - cached[0] < RESOLVE_TTL_SECONDS:
        # 缓存里只存解析结果，不存策略结论：按本次调用者的 allow_loopback 重新校验。
        _validate_resolved(name, cached[1], allow_loopback=allow_loopback)
        return list(cached[1])
    try:
        infos = socket.getaddrinfo(name, port, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise _blocked("resolve_failed", f"域名解析失败：{name[:64]}") from exc
    ips: List[str] = []
    for info in infos:
        address = str(info[4][0]).split("%", 1)[0]
        if address not in ips:
            ips.append(address)
    if not ips:
        raise _blocked("resolve_failed", f"域名没有可用地址：{name[:64]}")
    _validate_resolved(name, ips, allow_loopback=allow_loopback)
    with _resolve_lock:
        if len(_resolve_cache) > 512:
            _resolve_cache.clear()
        _resolve_cache[key] = (now, tuple(ips))
    return ips


def pinned_target(target: Target, ip: str) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
    """把 URL 连接目标改写成已校验 IP 的 (URL, 额外请求头, httpx 扩展)。"""
    host_part = f"[{ip}]" if ":" in ip else ip
    netloc = host_part if target.port == target.default_port else f"{host_part}:{target.port}"
    pinned = urlunsplit((target.scheme, netloc, target.path, target.query, ""))
    headers = {"Host": target.host_header}
    extensions: Dict[str, Any] = {}
    if target.scheme == "https":
        extensions["sni_hostname"] = target.host
    return pinned, headers, extensions


class EgressResponse:
    """最小响应壳：状态码 + 有界字节；让调用方继续用自己的解析方式。"""

    __slots__ = ("status_code", "headers", "content", "url")

    def __init__(self, status_code: int, headers: Any, content: bytes, url: str):
        self.status_code = status_code
        self.headers = headers
        self.content = content
        self.url = url

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", "replace")

    def json(self) -> Any:
        return json.loads(self.text)


async def request(
    client: Any,
    method: str,
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    content: Any = None,
    json_body: Any = None,
    timeout: Optional[float] = None,
    max_bytes: int = MAX_RESPONSE_BYTES,
    schemes: Sequence[str] = ("https",),
    ports: Sequence[int] = DEFAULT_PORTS,
    allow_loopback: bool = False,
) -> EgressResponse:
    """受控出网：校验 → 解析 → 钉扎连接 → 有界读取；3xx 一律拒绝。"""
    target = check_url(url, schemes=schemes, ports=ports, allow_loopback=allow_loopback)
    request_headers = dict(headers or {})
    extensions: Dict[str, Any] = {}
    request_url = target.url
    if is_loopback_name(target.host):
        if not allow_loopback:
            raise _blocked("blocked_address", "回环地址默认禁止出网")
    else:
        literal = None
        try:
            literal = ipaddress.ip_address(target.host)
        except ValueError:
            literal = None
        if literal is None:
            import asyncio  # 延迟导入：模块导入期不依赖事件循环

            loop = asyncio.get_running_loop()
            ips = await loop.run_in_executor(
                None, partial(resolve_checked, target.host, target.port, allow_loopback=allow_loopback)
            )
            request_url, pinned_headers, extensions = pinned_target(target, ips[0])
            request_headers.update(pinned_headers)
    request = client.build_request(
        method.upper(), request_url,
        headers=request_headers, content=content, json=json_body,
        timeout=timeout,
    )
    if extensions:
        request.extensions = {**request.extensions, **extensions}
    response = await client.send(request, stream=True)
    try:
        if 300 <= response.status_code < 400:
            raise _blocked("redirect_blocked", f"目标返回重定向 HTTP {response.status_code}，拒绝跟随")
        chunks: List[bytes] = []
        total = 0
        async for chunk in response.aiter_bytes():
            total += len(chunk)
            if total > max_bytes:
                raise _blocked("response_too_large", f"响应超过 {max_bytes} 字节上限，已中断")
            chunks.append(chunk)
        return EgressResponse(int(response.status_code), response.headers, b"".join(chunks), target.url)
    finally:
        await response.aclose()


__all__ = (
    "BLOCKED_HOSTNAMES",
    "BLOCKED_IPS",
    "DEFAULT_PORTS",
    "EgressBlocked",
    "EgressResponse",
    "MAX_RESPONSE_BYTES",
    "Target",
    "WEBHOOK_PORTS",
    "check_url",
    "clear_cache",
    "ip_allowed",
    "is_loopback_name",
    "pinned_target",
    "request",
    "resolve_checked",
)
