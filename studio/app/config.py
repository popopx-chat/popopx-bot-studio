"""Studio runtime configuration.

Loads ``.env`` style configuration, validates the loopback-only networking
invariant and reports files whose permissions are wider than 0600.
"""

from __future__ import annotations

import os
import re
import secrets
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlsplit

from .i18n import FALLBACK_LOCALE, LOCALES, normalize_locale

DEFAULT_PORT = 8090
DEFAULT_HOST = "127.0.0.1"
DEFAULT_CLI_BIN_PATH = "/usr/local/bin/popopx-cli"
#: ``STUDIO_ENV``：development / test / production。只有 production 会触发
#: 「弱管理令牌拒绝启动」等上线校验；旧安装不设该变量时保持 development 兼容。
ENVIRONMENTS = ("development", "test", "production")
WEAK_ADMIN_TOKENS = {
    "replace-me-with-locally-generated-random-token",
    "changeme",
    "change-me",
    "admin",
    "token",
    "password",
}
DEFAULT_WS_PORT_BASE = 5230
DEFAULT_CLI_WS_PORT_MAX = 5299
DEFAULT_MAC_NODE_PORT = 18920
DEFAULT_MAC_NODE_URL = f"http://127.0.0.1:{DEFAULT_MAC_NODE_PORT}"
DEFAULT_GUEST_TTL_HOURS = 72
SECURE_FILE_MODE = 0o600
SECURE_DIR_MODE = 0o700

_ENV_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$")
_UNSAFE_ID = re.compile(r"[^A-Za-z0-9_.-]+")
_LOOPBACK_NAMES = {"localhost", "::1", "ip6-localhost", "ip6-loopback"}
_TRUE_VALUES = {"1", "true", "yes", "on"}


class ConfigError(RuntimeError):
    """Raised when the environment cannot produce a safe Studio config."""


def parse_env_text(text: str) -> Dict[str, str]:
    """Parse ``KEY=value`` lines, honouring quotes and ``#`` comments."""
    values: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = _ENV_LINE.match(line)
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            values[key] = value[1:-1]
            continue
        # Unquoted values may carry a trailing comment.
        if "#" in value:
            value = value.split("#", 1)[0].strip()
        values[key] = value
    return values


def load_env_file(path: Path, environ: Dict[str, str] | None = None) -> Dict[str, str]:
    """Return the pairs from *path* that *environ* does not already define."""
    env = os.environ if environ is None else environ
    if not path.is_file():
        return {}
    parsed = parse_env_text(path.read_text(encoding="utf-8"))
    return {k: v for k, v in parsed.items() if k not in env}


def find_env_file(start: Optional[Path] = None) -> Optional[Path]:
    """Locate the ``.env`` shipped next to the repository root or in *start*."""
    explicit = os.environ.get("STUDIO_ENV_FILE")
    if explicit:
        candidate = Path(explicit).expanduser()
        return candidate if candidate.is_file() else None
    base = (start or Path(__file__).resolve().parent).resolve()
    for directory in [base, *base.parents][:6]:
        candidate = directory / ".env"
        if candidate.is_file():
            return candidate
    cwd_candidate = Path.cwd() / ".env"
    return cwd_candidate if cwd_candidate.is_file() else None


def managed_env_dir(env: Dict[str, str]) -> Path:
    """向导托管配置（``studio.env``）所在的数据目录，按给定环境映射解析。"""
    override = env.get("POPOPX_STUDIO_DATA_DIR") or env.get("STUDIO_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return default_data_dir()


def is_loopback_host(host: str) -> bool:
    """True for addresses that cannot be reached from another machine."""
    lowered = host.strip().strip("[]").lower()
    if lowered in _LOOPBACK_NAMES:
        return True
    if lowered.startswith("127."):
        parts = lowered.split(".")
        return len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts)
    if lowered.startswith("::1"):
        return True
    return False


def is_loopback_http_url(url: str) -> bool:
    """True only for ``http(s)`` URLs whose host is loopback.

    The Mac Node connector uses this as its SSRF gate: anything that is not a
    literal loopback name or address is refused before a socket is opened.
    """
    candidate = str(url or "").strip()
    if not candidate:
        return False
    parts = urlsplit(candidate)
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc:
        return False
    if parts.username or parts.password:
        return False
    host = parts.hostname or ""
    return is_loopback_host(host)


def mode_of(path: Path) -> Optional[int]:
    try:
        return stat.S_IMODE(path.stat().st_mode)
    except OSError:
        return None


def bot_dir_name(bot_id: str) -> str:
    """Sanitize a Bot identifier before it becomes a directory name.

    ``bot_id`` normally comes from :func:`app.database.new_bot_id` and is already
    safe, but the agent modules hand this straight to ``mkdir``.
    """
    cleaned = _UNSAFE_ID.sub("_", str(bot_id or "").strip())[:80].strip(".")
    return cleaned or "default"


def permission_warnings(
    paths: Iterable[Tuple[str, Optional[Path]]],
    *,
    expected: int = SECURE_FILE_MODE,
) -> List[str]:
    """Describe every path whose mode is wider than *expected*.

    ``label`` keeps the warning actionable for an operator who has never seen
    the file layout before.
    """
    warnings: List[str] = []
    for label, path in paths:
        if path is None:
            continue
        mode = mode_of(path)
        if mode is None:
            continue
        if mode & ~expected:
            warnings.append(
                f"{label} {path} 权限为 0{mode:o}（应为 0{expected:o}），"
                f"请执行 chmod {expected:o} '{path}'"
            )
    return warnings


def default_data_dir() -> Path:
    """零配置默认目录：``~/.popopx-studio``（可用环境变量覆盖）。"""
    override = os.environ.get("POPOPX_STUDIO_DATA_DIR") or os.environ.get("STUDIO_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return (Path.home() / ".popopx-studio").resolve()


@dataclass
class Settings:
    """Immutable view of the Studio environment."""

    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    admin_token: str = ""
    #: 管理员令牌来源：``process_env`` / ``studio_env`` / ``env_file``；空串表示
    #: 未显式配置（零配置引导可能从 ``admin.token`` 生成，向导改写文件后活进程
    #: 按文件实时解析；显式来源保持原有优先级，不参与文件解析）。
    admin_token_source: str = ""
    environment: str = "development"
    #: ``POPOPX_STUDIO_STRICT_SECRETS=1``：关闭零配置引导里的自动生成动作
    #: （管理员令牌 / 密钥文件必须由运维显式提供；production 环境始终如此）。
    strict_secrets: bool = False
    #: 历史客户端的过渡开关：为 True 时才接受 ``?token=`` 查询串凭证。
    #: 默认关闭（P0-01）；开启会在每次使用查询串认证时返回弃用告警头。
    allow_query_token: bool = False
    #: 管理面鉴权失败限流（``limit`` 次 / ``window`` 秒 / 每来源 IP）；limit=0 关闭。
    auth_failure_limit: int = 20
    auth_failure_window: int = 300
    #: 入站 IM Webhook 限流（per platform+bot+IP）；limit=0 关闭。
    webhook_rate_limit: int = 300
    webhook_rate_window: int = 60
    #: 结构化日志：``STUDIO_LOG_FORMAT=json`` 输出单行 JSON，默认 text 便于本地开发。
    log_format: str = "text"
    #: CLI 备份保留份数（``python3 -m app.main --backup``）；0 表示停用清理。
    backup_keep: int = 20
    data_dir: Path = field(default_factory=default_data_dir)
    cli_bin_path: Path = field(default_factory=lambda: Path(DEFAULT_CLI_BIN_PATH))
    ws_port_base: int = DEFAULT_WS_PORT_BASE
    ws_port_max: int = DEFAULT_CLI_WS_PORT_MAX
    cli_smp_servers: Optional[str] = None
    default_locale: str = "en"
    env_file: Optional[Path] = None
    allow_lan: bool = False
    agent_enabled: bool = True
    needle_asset_dir: Optional[str] = None
    needle_timeout_seconds: float = 2.0
    reasoner_enabled: bool = False
    reasoner_base_url: str = ""
    reasoner_model: str = ""
    reasoner_api_key: str = ""
    reasoner_timeout_seconds: float = 20.0
    mac_node_enabled: bool = False
    mac_node_url: str = DEFAULT_MAC_NODE_URL
    mac_node_token: str = ""
    mac_node_timeout_seconds: float = 8.0
    guest_enabled: bool = True
    guest_secret: str = ""
    guest_public_base: str = ""
    guest_default_ttl_hours: int = DEFAULT_GUEST_TTL_HOURS
    agent_a2a_secret: str = ""
    meeting_base_url: str = ""
    #: 允许模型 Provider 注册/探测的远端域名（逗号分隔）；为空时只允许回环地址。
    provider_probe_domains: str = ""
    #: PAP v1 生态调用（Service Suite hub + Mac Node worker）。
    eco_enabled: bool = False
    eco_agent_id: str = "bot-studio"
    eco_suite_url: str = ""
    eco_suite_token: str = ""
    eco_callback_base_url: str = ""
    #: 可信来源产品 → Ed25519 公钥（base64url）；只从配置读，不做 TOFU。
    eco_trusted_sources: Dict[str, str] = field(default_factory=dict)
    eco_node_url: str = ""
    eco_node_token: str = ""
    eco_node_pubkey: str = ""
    eco_node_id: str = ""
    eco_node_mdns: bool = True
    eco_node_allow_private: bool = False
    #: 签名安装包校验与自更新。
    update_enabled: bool = False
    update_pubkey: str = ""
    update_check_interval_hours: int = 0
    update_install_dir: str = ""
    update_restart_command: List[str] = field(default_factory=list)
    #: 签名在线更新（release-manifest.json + Ed25519 + 双目录切换）。
    studio_auto_update: str = "manual"
    studio_update_pubkey: str = ""
    studio_update_install_dir: str = ""
    studio_update_stop_command: List[str] = field(default_factory=list)
    studio_update_start_command: List[str] = field(default_factory=list)
    studio_update_restart_command: List[str] = field(default_factory=list)
    studio_update_health_url: str = ""
    studio_update_health_timeout: float = 60.0
    studio_update_poll_interval: float = 1.0
    studio_update_grace_seconds: float = 30.0
    startup_warnings: List[str] = field(default_factory=list)
    _field_secret: str = field(default="", init=False, repr=False)
    _eco_secret: str = field(default="", init=False, repr=False)

    @property
    def state_file(self) -> Path:
        return self.data_dir / "studio.state.json"

    @property
    def guest_key_file(self) -> Path:
        return self.data_dir / "guest.key"

    @property
    def a2a_key_file(self) -> Path:
        return self.data_dir / "a2a.key"

    @property
    def field_key_file(self) -> Path:
        return self.data_dir / "field.key"

    @property
    def eco_key_file(self) -> Path:
        return self.data_dir / "eco.key"

    @property
    def admin_token_file(self) -> Path:
        return self.data_dir / "admin.token"

    def _read_key(self, path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8").strip() if path.is_file() else ""
        except OSError:
            return ""

    def _write_key(self, path: Path, generated: str, label: str) -> str:
        """0600 独占落盘；并发里晚到者以磁盘上的值为准，绝不各写一份。"""
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, SECURE_FILE_MODE)
            try:
                os.write(descriptor, generated.encode("utf-8"))
            finally:
                os.close(descriptor)
            os.chmod(path, SECURE_FILE_MODE)
        except FileExistsError:
            return self._read_key(path) or generated
        except OSError as exc:
            self.startup_warnings.append(f"{label}密钥无法写入 {path}：{exc}，本次运行使用内存密钥")
        return generated

    def _ensure_key(self, path: Path, label: str) -> str:
        """密钥只落在数据目录里，不经过管理 API：拿到控制台令牌的人也伪造不了它。"""
        return self._read_key(path) or self._write_key(path, secrets.token_urlsafe(32), label)

    def ensure_guest_secret(self) -> str:
        """Return the HMAC key for guest links, creating ``guest.key`` on demand.

        The key never travels through the admin API, so a link survives a restart
        and cannot be forged by anyone holding only the console token.
        """
        if not self.guest_secret:
            self.guest_secret = self._ensure_key(self.guest_key_file, "访客链接")
        return self.guest_secret

    def ensure_a2a_secret(self) -> str:
        """A2A 帧的 HMAC 主密钥，落在独立的 ``a2a.key`` 里。

        与访客令牌分文件：轮换其中一条通道不会让另一条通道的历史签名失效，
        而 A2A 的按对端密钥就是这把主密钥与对方身份派生出来的（见 :mod:`app.a2a`）。
        """
        if not self.agent_a2a_secret:
            self.agent_a2a_secret = self._ensure_key(self.a2a_key_file, "A2A 协商")
        return self.agent_a2a_secret

    def ensure_field_secret(self) -> str:
        """SQLite/IM 凭据字段加密的主密钥，落在独立的 ``field.key``。

        与 A2A、访客密钥分文件：轮换审批签名不会让库里的密文变成乱码，反过来也一样。
        """
        if not self._field_secret:
            self._field_secret = self._ensure_key(self.field_key_file, "字段加密")
        return self._field_secret

    def ensure_eco_secret(self) -> str:
        """PAP 本机身份种子，落在独立的 ``eco.key``（base64url，解码后 32 字节）。

        与发布签名密钥分离：轮换本机 PAP 身份不影响已发布安装包的验签信任根。
        """
        if not self._eco_secret:
            self._eco_secret = self._ensure_key(self.eco_key_file, "PAP 生态")
        return self._eco_secret

    @property
    def db_file(self) -> Path:
        return self.data_dir / "studio.db"

    @property
    def bots_dir(self) -> Path:
        return self.data_dir / "bots"

    @property
    def backups_dir(self) -> Path:
        return self.data_dir / "backups"

    def cli_data_dir(self, bot_id: str) -> Path:
        return self.bots_dir / bot_dir_name(bot_id) / "cli-data"

    def wrapper_path(self, bot_id: str) -> Path:
        return self.bots_dir / bot_dir_name(bot_id) / "run-cli.sh"

    def pid_file(self, bot_id: str) -> Path:
        return self.bots_dir / bot_dir_name(bot_id) / "cli.pid"

    def agent_dir(self, bot_id: str) -> Path:
        """Per-Bot 替身机器人隔离目录（偏好规则与协商缓存）。"""
        return self.bots_dir / bot_dir_name(bot_id) / "agent"

    def ensure_directories(self) -> None:
        for directory in (self.data_dir, self.bots_dir, self.backups_dir):
            directory.mkdir(parents=True, exist_ok=True)
            mode = mode_of(directory)
            if mode is None or not (mode & ~SECURE_DIR_MODE):
                continue
            # 账本与冷备都落在这里，权限位一旦放宽，本机其它用户就能读到全部 Bot 令牌。
            try:
                os.chmod(directory, SECURE_DIR_MODE)
                self.startup_warnings.append(
                    f"数据目录 {directory} 原权限 0{mode:o}，已收紧为 0{SECURE_DIR_MODE:o}"
                )
            except OSError as exc:
                self.startup_warnings.append(
                    f"数据目录 {directory} 权限为 0{mode:o}（应为 0{SECURE_DIR_MODE:o}），收紧失败：{exc}"
                )

    def security_warnings(self) -> List[str]:
        """Permission findings for ``.env`` and the on-disk state artifacts."""
        pairs: List[Tuple[str, Optional[Path]]] = [
            ("配置文件", self.env_file),
            ("状态文件", self.state_file if self.state_file.exists() else None),
            ("SQLite 密钥文件", self.data_dir / "studio.key" if (self.data_dir / "studio.key").exists() else None),
        ]
        if self.guest_key_file.exists():
            pairs.append(("访客链接密钥文件", self.guest_key_file))
        if self.a2a_key_file.exists():
            pairs.append(("A2A 协商密钥文件", self.a2a_key_file))
        if self.field_key_file.exists():
            pairs.append(("字段加密主密钥", self.field_key_file))
        if self.eco_key_file.exists():
            pairs.append(("PAP 生态密钥文件", self.eco_key_file))
        if self.admin_token_file.exists():
            pairs.append(("管理员令牌文件", self.admin_token_file))
        findings = permission_warnings(pairs)
        if self.bots_dir.is_dir():
            # 目录位是 0710/0700 级别，用 0600 去比对会把 x 位误报成越权。
            findings.extend(
                permission_warnings(
                    ((f"替身机器人隔离目录 {path.name}", path) for path in sorted(self.bots_dir.glob("*/agent"))),
                    expected=SECURE_DIR_MODE,
                )
            )
        return findings


def _int_env(env: Dict[str, str], key: str, default: int) -> int:
    raw = env.get(key)
    if raw is None or raw == "":
        return default
    try:
        return int(str(raw).strip())
    except ValueError as exc:
        raise ConfigError(f"{key} 必须是整数，当前值 {raw!r}") from exc


def _bool_env(env: Dict[str, str], key: str, default: bool) -> bool:
    raw = env.get(key)
    if raw is None or str(raw).strip() == "":
        return default
    return str(raw).strip().lower() in _TRUE_VALUES


def _float_env(env: Dict[str, str], key: str, default: float, *, minimum: float, maximum: float) -> float:
    raw = env.get(key)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        value = float(str(raw).strip())
    except ValueError as exc:
        raise ConfigError(f"{key} 必须是数字，当前值 {raw!r}") from exc
    if not minimum <= value <= maximum:
        raise ConfigError(f"{key}={value} 超出允许范围 {minimum}–{maximum}")
    return value


_ECO_AGENT_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


def _json_object_env(env: Dict[str, str], key: str) -> Dict[str, str]:
    """一个 ``{"name": "value"}`` 形式的 JSON 对象；空值等价于未配置。"""
    import json

    raw = str(env.get(key) or "").strip()
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{key} 不是合法 JSON：{exc}") from exc
    if not isinstance(parsed, dict):
        raise ConfigError(f"{key} 必须是 JSON 对象")
    values: Dict[str, str] = {}
    for name, value in parsed.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(value, str) or not value.strip():
            raise ConfigError(f"{key} 的键和值都必须是非空字符串")
        values[name.strip()] = value.strip()
    return values


def _json_argv_env(env: Dict[str, str], key: str) -> List[str]:
    """重启命令只接受字符串数组（argv），永不经过 shell。"""
    import json

    raw = str(env.get(key) or "").strip()
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{key} 不是合法 JSON：{exc}") from exc
    if not isinstance(parsed, list) or not parsed:
        raise ConfigError(f"{key} 必须是非空字符串数组")
    if not all(isinstance(item, str) and item.strip() for item in parsed):
        raise ConfigError(f"{key} 的每一项都必须是非空字符串")
    return [str(item) for item in parsed]


def _http_url_error(value: str, *, remote_https_only: bool = True) -> str:
    """回环任意 http(s)，远端只许 https（默认端口 443）。返回错误文本或空串。"""
    if any(char.isspace() or ord(char) < 33 or ord(char) == 127 for char in value):
        return "含空白或控制字符"
    parts = urlsplit(value)
    scheme = (parts.scheme or "").lower()
    if scheme not in {"http", "https"}:
        return f"协议 {parts.scheme or '(空)'} 不被允许"
    if parts.username or parts.password:
        return "不允许内嵌账号密码"
    if parts.fragment:
        return "不允许 fragment"
    host = (parts.hostname or "").strip()
    if not host:
        return "缺少主机名"
    loopback = is_loopback_host(host)
    if scheme == "http" and not loopback:
        return "明文 http 只允许回环地址"
    if scheme == "https" and not loopback and remote_https_only:
        try:
            port = parts.port
        except ValueError:
            return "端口不合法"
        if port not in (None, 443):
            return "远端 https 只允许 443 端口"
    return ""


def _node_url_error(value: str, *, allow_private: bool, pinned_key: str) -> str:
    """Mac Node 只许回环；私有网段须显式开关 + 公钥钉扎；链路本地一律拒绝。"""
    import ipaddress

    problem = _http_url_error(value, remote_https_only=False)
    if problem:
        return problem
    host = (urlsplit(value).hostname or "").strip().lower().rstrip(".")
    if is_loopback_host(host):
        return ""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return "非回环主机必须是私有网段 IP 字面量（拒绝 DNS 名以防重绑定）"
    if address.is_link_local or address.is_multicast or address.is_unspecified:
        return f"拒绝链路本地/组播/未指定地址 {host}"
    if not address.is_private:
        return f"{host} 不是私有网段地址"
    if not allow_private:
        return "私有网段节点需显式设置 ECO_NODE_ALLOW_PRIVATE=1"
    if not pinned_key.strip():
        return "私有网段节点必须同时配置 ECO_NODE_PUBKEY（钉扎回调签名钥）"
    return ""


def load_settings(
    environ: Dict[str, str] | None = None,
    *,
    env_file: Optional[Path] = None,
) -> Settings:
    """Build *Settings* from ``os.environ`` plus the first ``.env`` found."""
    env = dict(os.environ if environ is None else environ)
    # 优先级：进程环境 > data 目录的向导托管配置（studio.env）> 仓库 .env。
    # 托管配置只由 /setup 向导写入（HOST/PORT/ALLOW_LAN 等无秘密项），必须先于
    # 仓库 .env 合并，否则仓库 .env 会压过向导在浏览器里做出的选择。
    managed_env_file = managed_env_dir(env) / "studio.env"
    managed_token = False
    if managed_env_file.is_file():
        managed_pairs = load_env_file(managed_env_file, env)
        for key, value in managed_pairs.items():
            env.setdefault(key, value)
        managed_token = bool((managed_pairs.get("STUDIO_ADMIN_TOKEN") or "").strip())
    resolved_env_file = env_file if env_file is not None else find_env_file()
    file_token = False
    if resolved_env_file is not None:
        file_pairs = load_env_file(resolved_env_file, env)
        for key, value in file_pairs.items():
            env.setdefault(key, value)
        file_token = bool((file_pairs.get("STUDIO_ADMIN_TOKEN") or "").strip())

    host = (env.get("STUDIO_HOST") or DEFAULT_HOST).strip() or DEFAULT_HOST
    allow_lan = (env.get("STUDIO_ALLOW_LAN") or "").strip().lower() in {"1", "true", "yes", "on"}
    if not is_loopback_host(host) and not allow_lan:
        raise ConfigError(
            f"STUDIO_HOST={host} 非回环地址；Studio 默认只监听 127.0.0.1，"
            "如确需对外暴露请显式设置 STUDIO_ALLOW_LAN=1"
        )

    data_dir = Path(
        env.get("POPOPX_STUDIO_DATA_DIR") or env.get("STUDIO_DATA_DIR") or default_data_dir()
    ).expanduser().resolve()
    cli_bin = Path(env.get("CLI_BIN_PATH") or DEFAULT_CLI_BIN_PATH).expanduser()
    port = _int_env(env, "STUDIO_PORT", DEFAULT_PORT)
    if not 1 <= port <= 65535:
        raise ConfigError(f"STUDIO_PORT={port} 超出合法端口范围")
    ws_port_base = _int_env(env, "BOT_WS_PORT_BASE", DEFAULT_WS_PORT_BASE)
    ws_port_max = _int_env(env, "BOT_WS_PORT_MAX", DEFAULT_CLI_WS_PORT_MAX)
    if ws_port_max < ws_port_base:
        raise ConfigError("BOT_WS_PORT_MAX 必须不小于 BOT_WS_PORT_BASE")

    admin_token = (env.get("STUDIO_ADMIN_TOKEN") or "").strip()
    if admin_token and not managed_token and not file_token:
        # 令牌只能来自进程环境（两份文件都已因优先级被排除或本身没有该键）。
        admin_token_source = "process_env"
    elif admin_token and managed_token:
        admin_token_source = "studio_env"
    elif admin_token and file_token:
        admin_token_source = "env_file"
    else:
        admin_token_source = ""
    environment = (env.get("STUDIO_ENV") or "development").strip().lower() or "development"
    if environment not in ENVIRONMENTS:
        raise ConfigError(
            f"STUDIO_ENV={environment!r} 无效，可选 {ENVIRONMENTS}"
        )
    allow_query_token = _bool_env(env, "STUDIO_ALLOW_QUERY_TOKEN", False)
    auth_failure_limit = _int_env(env, "STUDIO_AUTH_FAILURE_LIMIT", 20)
    if auth_failure_limit < 0:
        raise ConfigError("STUDIO_AUTH_FAILURE_LIMIT 不能为负数")
    auth_failure_window = _int_env(env, "STUDIO_AUTH_FAILURE_WINDOW", 300)
    if auth_failure_window < 1:
        raise ConfigError("STUDIO_AUTH_FAILURE_WINDOW 必须是正整数秒")
    webhook_rate_limit = _int_env(env, "STUDIO_WEBHOOK_RATE_LIMIT", 300)
    if webhook_rate_limit < 0:
        raise ConfigError("STUDIO_WEBHOOK_RATE_LIMIT 不能为负数")
    webhook_rate_window = _int_env(env, "STUDIO_WEBHOOK_RATE_WINDOW", 60)
    if webhook_rate_window < 1:
        raise ConfigError("STUDIO_WEBHOOK_RATE_WINDOW 必须是正整数秒")
    log_format = (env.get("STUDIO_LOG_FORMAT") or "text").strip().lower() or "text"
    if log_format not in {"text", "json"}:
        raise ConfigError("STUDIO_LOG_FORMAT 只能是 text 或 json")
    backup_keep = _int_env(env, "STUDIO_BACKUP_KEEP", 20)
    if backup_keep < 0:
        raise ConfigError("STUDIO_BACKUP_KEEP 不能为负数")
    if environment == "production":
        # 生产环境尽早失败：弱令牌等于把管理面交给任何人。
        if not admin_token:
            raise ConfigError("STUDIO_ENV=production 时必须设置 STUDIO_ADMIN_TOKEN")
        if admin_token.lower() in WEAK_ADMIN_TOKENS or len(admin_token) < 16:
            raise ConfigError(
                "STUDIO_ENV=production 时 STUDIO_ADMIN_TOKEN 不能是弱值（至少 16 字符且非示例占位）"
            )
    smp_servers = (env.get("BOT_SMP_SERVERS") or "").strip() or None
    raw_locale = (env.get("STUDIO_LOCALE") or "").strip()
    locale = normalize_locale(raw_locale) or FALLBACK_LOCALE

    mac_node_url = (env.get("MAC_NODE_URL") or DEFAULT_MAC_NODE_URL).strip() or DEFAULT_MAC_NODE_URL
    mac_node_enabled = _bool_env(env, "MAC_NODE_ENABLED", False)
    if mac_node_enabled and not is_loopback_http_url(mac_node_url):
        # 桥接器持有 Mac Node 令牌，指向非回环地址等于把令牌外送，一律拒绝启动。
        raise ConfigError(
            f"MAC_NODE_URL={mac_node_url} 非回环地址；Mac Node 桥只允许 "
            "http://127.0.0.1:18920 或 http://localhost:18920"
        )
    reasoner_base_url = (env.get("REASONER_BASE_URL") or "").strip()
    if reasoner_base_url:
        parts = urlsplit(reasoner_base_url)
        plain_remote = parts.scheme == "http" and not is_loopback_host(parts.hostname or "")
        if parts.scheme not in {"http", "https"} or not parts.netloc or plain_remote:
            raise ConfigError(
                f"REASONER_BASE_URL={reasoner_base_url} 无效：明文 http 只允许回环地址，"
                "远端推理服务必须使用 https"
            )

    eco_enabled = _bool_env(env, "ECO_ENABLED", False)
    eco_agent_id = (env.get("ECO_AGENT_ID") or "bot-studio").strip() or "bot-studio"
    if not _ECO_AGENT_RE.match(eco_agent_id):
        raise ConfigError(
            f"ECO_AGENT_ID={eco_agent_id!r} 无效：必须匹配 {_ECO_AGENT_RE.pattern}"
        )
    eco_suite_url = (env.get("ECO_SUITE_URL") or "").strip()
    if eco_suite_url:
        problem = _http_url_error(eco_suite_url)
        if problem:
            raise ConfigError(f"ECO_SUITE_URL={eco_suite_url} 无效：{problem}")
    eco_callback_base_url = (env.get("ECO_CALLBACK_BASE_URL") or "").strip().rstrip("/")
    if eco_callback_base_url:
        problem = _http_url_error(eco_callback_base_url)
        if problem:
            raise ConfigError(f"ECO_CALLBACK_BASE_URL={eco_callback_base_url} 无效：{problem}")
    eco_trusted_sources = _json_object_env(env, "ECO_TRUSTED_SOURCES")
    eco_node_url = (env.get("ECO_NODE_URL") or "").strip().rstrip("/")
    eco_node_allow_private = _bool_env(env, "ECO_NODE_ALLOW_PRIVATE", False)
    eco_node_pubkey = (env.get("ECO_NODE_PUBKEY") or "").strip()
    if eco_node_url:
        problem = _node_url_error(
            eco_node_url, allow_private=eco_node_allow_private, pinned_key=eco_node_pubkey
        )
        if problem:
            raise ConfigError(f"ECO_NODE_URL={eco_node_url} 无效：{problem}")

    update_enabled = _bool_env(env, "UPDATE_ENABLED", False)
    update_check_interval_hours = _int_env(env, "UPDATE_CHECK_INTERVAL_HOURS", 0)
    if update_check_interval_hours < 0:
        raise ConfigError("UPDATE_CHECK_INTERVAL_HOURS 不能为负数")
    if 0 < update_check_interval_hours < 1:
        raise ConfigError("UPDATE_CHECK_INTERVAL_HOURS 最小为 1 小时（0 表示只手动检查）")
    update_install_dir = (env.get("UPDATE_INSTALL_DIR") or "").strip()
    if update_install_dir:
        expanded = Path(update_install_dir).expanduser()
        if not expanded.is_absolute():
            raise ConfigError("UPDATE_INSTALL_DIR 必须是绝对路径")
        update_install_dir = str(expanded)
    update_restart_command = _json_argv_env(env, "UPDATE_RESTART_COMMAND")
    update_pubkey = (env.get("UPDATE_PUBKEY") or "").strip()

    studio_auto_update = (env.get("POPOPX_STUDIO_AUTO_UPDATE") or "manual").strip().lower()
    if studio_auto_update not in {"manual", "security_only", "auto"}:
        raise ConfigError("POPOPX_STUDIO_AUTO_UPDATE 只允许 manual/security_only/auto")
    studio_update_pubkey = (env.get("POPOPX_STUDIO_UPDATE_PUBKEY") or update_pubkey or "").strip()
    studio_update_install_dir = (
        env.get("POPOPX_STUDIO_UPDATE_INSTALL_DIR") or update_install_dir or ""
    ).strip()
    if studio_update_install_dir:
        expanded = Path(studio_update_install_dir).expanduser()
        if not expanded.is_absolute():
            raise ConfigError("POPOPX_STUDIO_UPDATE_INSTALL_DIR 必须是绝对路径")
        studio_update_install_dir = str(expanded)
    studio_update_stop_command = _json_argv_env(env, "POPOPX_STUDIO_UPDATE_STOP_COMMAND")
    studio_update_start_command = _json_argv_env(env, "POPOPX_STUDIO_UPDATE_START_COMMAND")
    studio_update_restart_command = (
        _json_argv_env(env, "POPOPX_STUDIO_UPDATE_RESTART_COMMAND") or update_restart_command
    )
    studio_update_health_url = (env.get("POPOPX_STUDIO_UPDATE_HEALTH_URL") or "").strip()
    if studio_update_health_url:
        problem = _http_url_error(studio_update_health_url)
        if problem:
            raise ConfigError(f"POPOPX_STUDIO_UPDATE_HEALTH_URL 无效：{problem}")
        if not is_loopback_host(urlsplit(studio_update_health_url).hostname or ""):
            raise ConfigError("POPOPX_STUDIO_UPDATE_HEALTH_URL 只允许回环地址")
    studio_update_health_timeout = _float_env(
        env, "POPOPX_STUDIO_UPDATE_HEALTH_TIMEOUT", 60.0, minimum=5.0, maximum=600.0
    )
    studio_update_poll_interval = _float_env(
        env, "POPOPX_STUDIO_UPDATE_POLL_INTERVAL", 1.0, minimum=0.05, maximum=30.0
    )
    studio_update_grace_seconds = _float_env(
        env, "POPOPX_STUDIO_UPDATE_GRACE_SECONDS", 30.0, minimum=0.0, maximum=600.0
    )

    settings = Settings(
        host=host,
        port=port,
        admin_token=admin_token,
        admin_token_source=admin_token_source,
        environment=environment,
        strict_secrets=_bool_env(env, "POPOPX_STUDIO_STRICT_SECRETS", False),
        allow_query_token=allow_query_token,
        auth_failure_limit=auth_failure_limit,
        auth_failure_window=auth_failure_window,
        webhook_rate_limit=webhook_rate_limit,
        webhook_rate_window=webhook_rate_window,
        log_format=log_format,
        backup_keep=backup_keep,
        data_dir=data_dir,
        cli_bin_path=cli_bin,
        ws_port_base=ws_port_base,
        ws_port_max=ws_port_max,
        cli_smp_servers=smp_servers,
        default_locale=locale,
        env_file=resolved_env_file if resolved_env_file and resolved_env_file.is_file() else None,
        allow_lan=allow_lan,
        agent_enabled=_bool_env(env, "AGENT_ENABLED", True),
        needle_asset_dir=(env.get("NEEDLE3_ASSET_DIR") or "").strip() or None,
        needle_timeout_seconds=_float_env(
            env, "NEEDLE3_TIMEOUT_SECONDS", 2.0, minimum=0.05, maximum=120.0
        ),
        reasoner_enabled=_bool_env(env, "REASONER_ENABLED", False),
        reasoner_base_url=reasoner_base_url,
        reasoner_model=(env.get("REASONER_MODEL") or "").strip(),
        reasoner_api_key=(env.get("REASONER_API_KEY") or "").strip(),
        reasoner_timeout_seconds=_float_env(
            env, "REASONER_TIMEOUT_SECONDS", 20.0, minimum=0.5, maximum=300.0
        ),
        mac_node_enabled=mac_node_enabled,
        mac_node_url=mac_node_url,
        mac_node_token=(env.get("MAC_NODE_TOKEN") or "").strip(),
        mac_node_timeout_seconds=_float_env(
            env, "MAC_NODE_TIMEOUT_SECONDS", 8.0, minimum=0.2, maximum=120.0
        ),
        guest_enabled=_bool_env(env, "GUEST_ENABLED", True),
        guest_secret=(env.get("GUEST_SECRET") or "").strip(),
        guest_public_base=(env.get("GUEST_PUBLIC_BASE_URL") or "").strip(),
        guest_default_ttl_hours=_int_env(env, "GUEST_DEFAULT_TTL_HOURS", DEFAULT_GUEST_TTL_HOURS),
        agent_a2a_secret=(env.get("AGENT_A2A_SECRET") or "").strip(),
        meeting_base_url=(env.get("AGENT_MEETING_BASE_URL") or "").strip(),
        provider_probe_domains=(env.get("STUDIO_PROVIDER_PROBE_DOMAINS") or "").strip(),
        eco_enabled=eco_enabled,
        eco_agent_id=eco_agent_id,
        eco_suite_url=eco_suite_url,
        eco_suite_token=(env.get("ECO_SUITE_TOKEN") or "").strip(),
        eco_callback_base_url=eco_callback_base_url,
        eco_trusted_sources=eco_trusted_sources,
        eco_node_url=eco_node_url,
        eco_node_token=(env.get("ECO_NODE_TOKEN") or "").strip(),
        eco_node_pubkey=eco_node_pubkey,
        eco_node_id=(env.get("ECO_NODE_ID") or "").strip(),
        eco_node_mdns=_bool_env(env, "ECO_NODE_MDNS", True),
        eco_node_allow_private=eco_node_allow_private,
        update_enabled=update_enabled,
        update_pubkey=update_pubkey,
        update_check_interval_hours=update_check_interval_hours,
        update_install_dir=update_install_dir,
        update_restart_command=update_restart_command,
        studio_auto_update=studio_auto_update,
        studio_update_pubkey=studio_update_pubkey,
        studio_update_install_dir=studio_update_install_dir,
        studio_update_stop_command=studio_update_stop_command,
        studio_update_start_command=studio_update_start_command,
        studio_update_restart_command=studio_update_restart_command,
        studio_update_health_url=studio_update_health_url,
        studio_update_health_timeout=studio_update_health_timeout,
        studio_update_poll_interval=studio_update_poll_interval,
        studio_update_grace_seconds=studio_update_grace_seconds,
    )
    if raw_locale and locale != raw_locale:
        settings.startup_warnings.append(
            f"STUDIO_LOCALE={raw_locale} 不在 {len(LOCALES)} 语种支持列表内，已回退到 {locale}"
        )
    settings.startup_warnings.extend(settings.security_warnings())
    if not admin_token:
        settings.startup_warnings.append(
            "未设置 STUDIO_ADMIN_TOKEN：零配置服务启动（--serve）会自动生成一次性管理员令牌并写入 "
            f"{settings.admin_token_file}；其它命令请显式设置令牌或使用 --token"
        )
    if allow_query_token:
        settings.startup_warnings.append(
            "STUDIO_ALLOW_QUERY_TOKEN=1：URL 查询串令牌仅为历史客户端过渡保留，"
            "凭证会进入访问日志与浏览器历史，请尽快迁移到 X-Studio-Token / Authorization 头"
        )
    if not settings.cli_bin_path.exists():
        settings.startup_warnings.append(
            f"未找到 CLI 二进制 {settings.cli_bin_path}：Bot 生命周期操作将降级为离线模式，"
            "请运行 install_ubuntu22.sh / install_macos.sh 或设置 CLI_BIN_PATH"
        )
    if settings.guest_enabled and not settings.guest_secret:
        settings.startup_warnings.append(
            f"未设置 GUEST_SECRET：访客一次性链接将使用 {settings.guest_key_file} 中自动生成的密钥"
        )
    if settings.reasoner_enabled and not settings.reasoner_base_url:
        settings.startup_warnings.append(
            "REASONER_ENABLED=1 但未设置 REASONER_BASE_URL：话术生成将只用模板回退"
        )
    if settings.agent_enabled and not settings.mac_node_enabled:
        settings.startup_warnings.append(
            "MAC_NODE_ENABLED 未开启：日历落地（创建/改期/取消）只生成待确认卡片，不会写入 Mac 日历"
        )
    return settings
