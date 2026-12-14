"""初始化向导自检分组：/setup 状态机、永久防重装锁、配置落盘与一键部署脚本。

全部断言走真实 ``FastAPI``/``SQLite``（临时数据目录），外加对仓库根
``install.sh`` 的语法/帮助/预检/干跑与静态契约普查。不连接任何外部网络。
"""

from __future__ import annotations

import json
import os
import stat
import tempfile
from pathlib import Path
from typing import Any, Dict

from fastapi.testclient import TestClient

from . import setup_wizard
from .bootstrap import prepare_zero_config
from .config import load_settings

REPO = Path(__file__).resolve().parents[2]
WIZARD_FILE = Path(setup_wizard.__file__)
PAGE_FILE = WIZARD_FILE.parents[1] / "static" / "setup.html"
INSTALL_SH = REPO / "install.sh"


def _mode(path: Path) -> int:
    try:
        return stat.S_IMODE(path.stat().st_mode)
    except OSError:
        return 0


def _json(response: Any) -> Dict[str, Any]:
    assert response.status_code is not None
    return response.json()


# ---------------------------------------------------------------- state
def _state_machine(t: Any, h: Any) -> None:
    fresh = h.root / "setup-state" / "var"
    settings = h.settings(STUDIO_ADMIN_TOKEN=None, STUDIO_DATA_DIR=str(fresh))
    settings.ensure_directories()
    t.eq("初始状态：完全未初始化", setup_wizard.read_state(settings), {})
    t.eq("初始状态：is_completed False", setup_wizard.is_completed(settings), False)
    t.eq("初始化前向导可用（development 零配置）", setup_wizard.external_lock(settings), "")

    envsettings = h.settings(STUDIO_ADMIN_TOKEN="env-provided-token-123456")
    t.eq("令牌来源：进程环境", envsettings.admin_token_source, "process_env")
    t.eq("显式令牌 → 向导被外部配置锁定", setup_wizard.external_lock(envsettings), "process_env")
    strict = h.settings(STUDIO_ADMIN_TOKEN=None, POPOPX_STUDIO_STRICT_SECRETS="1")
    t.eq("严格密钥模式 → 锁定", setup_wizard.external_lock(strict), "strict_secrets")
    production = h.settings(STUDIO_ADMIN_TOKEN="env-provided-token-123456", STUDIO_ENV="production")
    t.eq("production → 锁定", setup_wizard.external_lock(production), "production")

    clean, problems = setup_wizard.validate_payload(
        {"password": "correct-horse-battery", "mode": "tunnel", "language": "zh"}
    )
    t.eq("合法隧道载荷：无问题", problems, [])
    t.eq("合法隧道载荷：绑定仍是回环", clean["host"], "127.0.0.1")
    t.eq("合法隧道载荷：端口缺省为 None（沿用现有端口）", clean["port"], None)

    cases = [
        ("弱密码被拒", {"password": "short", "mode": "loopback", "language": "zh"}),
        ("示例占位密码被拒",
         {"password": "replace-me-with-locally-generated-random-token", "mode": "loopback", "language": "zh"}),
        ("未知模式被拒", {"password": "correct-horse-battery", "mode": "public", "language": "zh"}),
        ("非法语种被拒", {"password": "correct-horse-battery", "mode": "loopback", "language": "fr"}),
        ("域名模式必须有域名", {"password": "correct-horse-battery", "mode": "domain", "language": "zh"}),
        ("非域名模式的局域网开关被拒",
         {"password": "correct-horse-battery", "mode": "loopback", "language": "zh", "allow_lan": True}),
    ]
    for label, payload in cases:
        _, found = setup_wizard.validate_payload(payload)
        t.check(label, bool(found), str(payload))

    _, found = setup_wizard.validate_payload(
        {"password": "correct-horse-battery", "mode": "domain", "language": "zh",
         "domain": "https://bad.example/x", "allow_lan": True, "host": "127.0.0.1"}
    )
    t.check("带协议的域名被拒", len(found) >= 1, str(found))
    _, found = setup_wizard.validate_payload(
        {"password": "correct-horse-battery", "mode": "domain", "language": "zh",
         "domain": "studio.example.com", "allow_lan": True, "host": "0.0.0.0"}
    )
    t.check("开放监听带合法 IPv4 通过", found == [], str(found))
    _, found = setup_wizard.validate_payload(
        {"password": "correct-horse-battery", "mode": "domain", "language": "zh",
         "domain": "studio.example.com", "allow_lan": True, "host": "not-an-ip"}
    )
    t.check("开放监听的非法 host 被拒", bool(found), str(found))
    _, found = setup_wizard.validate_payload(
        {"password": "correct-horse-battery", "mode": "loopback", "language": "zh", "port": "abc"}
    )
    t.check("非数字端口被拒", bool(found), str(found))

    # 凭证门：直连回环免令牌；任何转发痕迹或非回环来源都要令牌。
    t.eq("回环直连可跳过凭证", setup_wizard.peer_may_skip_credential({}, "127.0.0.1"), True)
    t.eq("IPv6 回环可跳过凭证", setup_wizard.peer_may_skip_credential({}, "::1"), True)
    t.eq("非回环来源必须带令牌", setup_wizard.peer_may_skip_credential({}, "10.0.0.8"), False)
    t.eq("X-Forwarded-For 使回环不再可信",
         setup_wizard.peer_may_skip_credential({"x-forwarded-for": "1.2.3.4"}, "127.0.0.1"), False)
    t.eq("CF-Connecting-IP 使回环不再可信",
         setup_wizard.peer_may_skip_credential({"cf-connecting-ip": "1.1.1.1"}, "127.0.0.1"), False)
    t.eq("仅 X-Forwarded-Proto 也视为转发",
         setup_wizard.peer_may_skip_credential({"x-forwarded-proto": "https"}, "127.0.0.1"), False)

    # apply_setup：三类文件的形态与权限（提交点最后写状态）。
    applied = setup_wizard.apply_setup(settings, clean)
    t.eq("apply：restart_required False（端口未变）", applied["restart_required"], False)
    token_file = settings.admin_token_file
    t.check("apply：admin.token 是所设密码", token_file.read_text().strip() == "correct-horse-battery")
    t.eq("apply：admin.token 权限 0600", _mode(token_file), 0o600)
    managed = setup_wizard.managed_env_path(settings)
    managed_text = managed.read_text()
    t.eq("apply：studio.env 权限 0600", _mode(managed), 0o600)
    t.contains("apply：studio.env 写 HOST", managed_text, "STUDIO_HOST=127.0.0.1")
    t.contains("apply：studio.env 写 PORT", managed_text, f"STUDIO_PORT={settings.port}")
    t.contains("apply：studio.env 关局域网", managed_text, "STUDIO_ALLOW_LAN=0")
    state = setup_wizard.read_state(settings)
    t.eq("apply：状态 schema", state.get("schema"), setup_wizard.SETUP_SCHEMA)
    t.eq("apply：状态 completed", state.get("completed"), True)
    t.eq("apply：状态记录模式", state.get("mode"), "tunnel")
    t.eq("apply：状态不含密码", "password" in json.dumps(state), False)
    t.eq("apply：is_completed True", setup_wizard.is_completed(settings), True)

    # 重启一致性：studio.env 不写令牌 → 新进程来源为空、按文件解析。
    reloaded = load_settings({"STUDIO_DATA_DIR": str(fresh)})
    t.eq("重启：托管配置不引入令牌来源", reloaded.admin_token_source, "")
    t.eq("重启：端口来自 studio.env", reloaded.port, settings.port)

    # 加载优先级：进程环境 > studio.env > 仓库 .env。
    with tempfile.TemporaryDirectory() as scratch:
        scratch_dir = Path(scratch)
        managed_file = scratch_dir / "studio.env"
        managed_file.write_text("STUDIO_PORT=9123\nSTUDIO_ADMIN_TOKEN=managed-token-123456\n")
        repo_env = scratch_dir / "repo.env"
        repo_env.write_text("STUDIO_PORT=9456\nSTUDIO_ADMIN_TOKEN=repo-token-123456\n")
        merged = load_settings({"STUDIO_DATA_DIR": str(scratch_dir)}, env_file=repo_env)
        t.eq("优先级：studio.env 胜过仓库 .env（端口）", merged.port, 9123)
        t.eq("优先级：studio.env 胜过仓库 .env（令牌）", merged.admin_token, "managed-token-123456")
        t.eq("优先级：来源标 studio_env", merged.admin_token_source, "studio_env")
        override = load_settings(
            {"STUDIO_DATA_DIR": str(scratch_dir), "STUDIO_PORT": "9555",
             "STUDIO_ADMIN_TOKEN": "process-token-123456"},
            env_file=repo_env,
        )
        t.eq("优先级：进程环境胜过一切（端口）", override.port, 9555)
        t.eq("优先级：进程环境胜过一切（令牌）", override.admin_token, "process-token-123456")
        t.eq("优先级：来源标 process_env", override.admin_token_source, "process_env")


# ---------------------------------------------------------------- routes
def _routes(t: Any, h: Any) -> None:
    from .main import build_stack, create_app

    fresh = h.root / "setup-e2e" / "var"
    settings = h.settings(STUDIO_ADMIN_TOKEN=None, STUDIO_DATA_DIR=str(fresh))
    settings.ensure_directories()
    stack = build_stack(settings)
    h._stacks.append(stack)
    client = TestClient(create_app(stack=stack, managed=False), follow_redirects=False)
    h._clients.append(client)

    status = _json(client.get("/api/setup/status"))
    t.eq("状态接口 200", status.get("ok"), True)
    t.eq("未初始化：completed False", status.get("completed"), False)
    t.eq("未初始化：无锁定原因", status.get("locked_reason"), "")
    t.eq("TestClient 非回环 → 需要凭证", status.get("requires_credential"), True)
    t.eq("未认证不泄露 host/port", "port" in status, False)
    t.eq("未认证不泄露指南", "guide" in status, False)

    page = client.get("/setup")
    t.eq("向导页 200", page.status_code, 200)
    t.contains("向导页是双语页面", page.text, "Cloudflare Tunnel")
    t.eq("向导页禁止缓存", page.headers.get("cache-control"), "no-store")

    no_token = _json(client.post("/api/setup/complete", json={"password": "x"}))
    t.eq("无凭证 → setup_requires_token", no_token.get("error"), "setup_requires_token")
    wrong = _json(client.post(
        "/api/setup/complete", headers={"X-Studio-Token": "definitely-wrong"},
        json={"password": "correct-horse-battery", "mode": "tunnel"},
    ))
    t.eq("错误令牌 → setup_requires_token", wrong.get("error"), "setup_requires_token")
    t.eq("请求体校验先于落盘：studio.env 不存在",
         setup_wizard.managed_env_path(settings).exists(), False)
    t.eq("请求体校验先于落盘：状态文件不存在",
         setup_wizard.state_path(settings).exists(), False)

    info = prepare_zero_config(settings)
    token = info["token"]
    t.check("零配置令牌已生成", len(token) >= 40)
    bad = client.post(
        "/api/setup/complete", headers={"X-Studio-Token": token},
        json={"password": "short", "mode": "nope"},
    )
    t.eq("有凭证但载荷非法 → 400", bad.status_code, 400)
    t.eq("载荷非法 → setup_invalid_payload", bad.json().get("error"), "setup_invalid_payload")
    t.check("载荷问题清单非空", bool(bad.json().get("problems")), str(bad.json()))
    ctype = client.post(
        "/api/setup/complete",
        headers={"X-Studio-Token": token, "Content-Type": "text/plain"},
        content="{}",
    )
    t.eq("非 JSON Content-Type → 415", ctype.status_code, 415)
    cross = client.post(
        "/api/setup/complete",
        headers={"X-Studio-Token": token, "Origin": "http://evil.example"},
        json={"password": "correct-horse-battery", "mode": "tunnel", "language": "zh"},
    )
    t.eq("跨源 Origin → 403", cross.status_code, 403)
    t.eq("跨源错误码", cross.json().get("error"), "setup_cross_origin")

    payload = {"password": "correct-horse-battery", "mode": "tunnel", "language": "en"}
    done = client.post("/api/setup/complete", headers={"X-Studio-Token": token}, json=payload)
    t.eq("合法提交 → 200", done.status_code, 200)
    body = done.json()
    t.eq("提交后 completed", body.get("completed"), True)
    t.eq("隧道模式无需重启", body.get("restart_required"), False)
    t.eq("提交后跳转首页", body.get("redirect"), "/")
    cookies = {chunk.split("=", 1)[0] for chunk in done.headers.get_list("set-cookie")}
    t.check("提交后自动登录（两枚 Cookie）",
            {"studio_token", "studio_csrf"} <= {c.strip() for c in cookies}, str(cookies))
    t.eq("admin.token 已是新密码：0600",
         (settings.admin_token_file.read_text().strip() == "correct-horse-battery")
         and _mode(settings.admin_token_file) == 0o600, True)
    t.eq("状态文件 0600", _mode(setup_wizard.state_path(settings)), 0o600)

    # 永久防重装锁：403 + 文件字节不变 + 页面 302。
    token_before = settings.admin_token_file.read_bytes()
    env_before = setup_wizard.managed_env_path(settings).read_bytes()
    second = client.post(
        "/api/setup/complete", headers={"X-Studio-Token": token},
        json={"password": "another-horse-battery", "mode": "loopback", "language": "zh"},
    )
    t.eq("二次提交 → 403", second.status_code, 403)
    t.eq("二次提交错误码 setup_already_completed",
         second.json().get("error"), "setup_already_completed")
    t.eq("二次提交不覆盖 admin.token", settings.admin_token_file.read_bytes(), token_before)
    t.eq("二次提交不覆盖 studio.env",
         setup_wizard.managed_env_path(settings).read_bytes(), env_before)
    redirect = client.get("/setup")
    t.eq("完成后 GET /setup → 302", redirect.status_code, 302)
    t.eq("完成后跳转首页", redirect.headers.get("location"), "/")

    # 活进程令牌解析：新密码立即可用，旧零配置令牌立即失效。
    plain = TestClient(create_app(stack=stack, managed=False), follow_redirects=False)
    current = plain.get("/api/admin/session", headers={"X-Studio-Token": "correct-horse-battery"})
    t.eq("新密码换会话 200", current.status_code, 200)
    stale = plain.get("/api/admin/session", headers={"X-Studio-Token": token})
    t.eq("旧令牌立即失效 401", stale.status_code, 401)
    authed_status = _json(plain.get(
        "/api/setup/status", headers={"X-Studio-Token": "correct-horse-battery"}
    ))
    t.eq("认证状态：completed", authed_status.get("completed"), True)
    t.eq("认证状态：锁定原因 completed", authed_status.get("locked_reason"), "completed")
    t.eq("认证状态：含端口", authed_status.get("port"), settings.port)
    t.check("认证状态：含中英双语指南",
            {"zh", "en"} <= set((authed_status.get("guide") or {}).keys()),
            str(authed_status.get("guide")))
    t.eq("完成后不再需要凭证", authed_status.get("requires_credential"), False)

    # 外部配置管理的实例：向导整体不可用且不写任何文件。
    locked_dir = h.root / "setup-locked" / "var"
    locked_settings = h.settings(
        STUDIO_ADMIN_TOKEN="env-provided-token-123456", STUDIO_DATA_DIR=str(locked_dir)
    )
    locked_settings.ensure_directories()
    locked_stack = build_stack(locked_settings)
    h._stacks.append(locked_stack)
    locked_client = TestClient(create_app(stack=locked_stack, managed=False), follow_redirects=False)
    locked_status = _json(locked_client.get("/api/setup/status"))
    t.eq("外部配置：状态可用", locked_status.get("ok"), True)
    t.eq("外部配置：锁定原因 process_env", locked_status.get("locked_reason"), "process_env")
    blocked = locked_client.post(
        "/api/setup/complete", headers={"X-Studio-Token": "env-provided-token-123456"},
        json={"password": "correct-horse-battery", "mode": "tunnel"},
    )
    t.eq("外部配置：提交 403", blocked.status_code, 403)
    t.eq("外部配置：错误码 setup_requires_external_config",
         blocked.json().get("error"), "setup_requires_external_config")
    t.eq("外部配置：原因透出", blocked.json().get("reason"), "process_env")
    t.eq("外部配置：不写状态文件",
         setup_wizard.state_path(locked_settings).exists(), False)


# ----------------------------------------------------------------- guide
def _guide(t: Any, h: Any) -> None:
    guide = setup_wizard.tunnel_guide(8090)
    t.check("指南双语齐备", {"zh", "en"} <= set(guide.keys()), str(sorted(guide)))
    zh, en = guide["zh"], guide["en"]
    t.check("指南标题不同语言", zh["title"] != en["title"])
    t.eq("指南七步（中文）", len(zh["steps"]), 7)
    t.eq("指南七步（英文）", len(en["steps"]), 7)
    commands = "\n".join(cmd for step in zh["steps"] for cmd in step["commands"])
    t.contains("指南把回环端口写进 service", commands, "service: http://127.0.0.1:8090")
    t.contains("指南含 cloudflared 安装", commands, "cloudflared")
    t.contains("指南含临时隧道备选",
               "\n".join(zh["notes"]), "cloudflared tunnel --url http://127.0.0.1:8090")
    t.contains("指南提醒永久锁定", "\n".join(zh["notes"]), "永久锁定")
    custom = setup_wizard.tunnel_guide(9123, "studio.example.org")
    custom_commands = "\n".join(cmd for step in custom["zh"]["steps"] for cmd in step["commands"])
    t.contains("自定义端口被插值", custom_commands, "service: http://127.0.0.1:9123")
    t.contains("自定义域名被插值", custom_commands, "studio.example.org")
    t.check("每步至少一条命令",
            all(step["commands"] for step in en["steps"]))
    t.check("英文注记非空", len(en["notes"]) >= 2)


# ------------------------------------------------------------- installer
def _installer(t: Any, h: Any) -> None:
    from .selftest import run_bash  # noqa: PLC0415 - 运行期复用同一 bash 运行器

    source = INSTALL_SH.read_text(encoding="utf-8")
    t.contains("安装脚本存在且检查 bash 严格模式", source, "set -euo pipefail")
    t.contains("安装脚本打印 /setup 链接", source, "/setup")
    t.contains("安装脚本默认回环", source, 'HOST="127.0.0.1"')
    t.contains("安装脚本显式 --lan 才开放", source, 'LAN=1')
    t.contains("安装脚本写 STUDIO_ALLOW_LAN", source, "STUDIO_ALLOW_LAN")
    t.contains("安装脚本支持 --uninstall", source, "--uninstall")
    t.contains("安装脚本支持 --dry-run", source, "--dry-run")
    t.contains("安装脚本支持 --check", source, "--check")
    t.contains("安装脚本隔离数据目录", source, "POPOPX_STUDIO_DATA_DIR")
    t.check("安装脚本可执行位", os.access(INSTALL_SH, os.X_OK), oct(_mode(INSTALL_SH)))

    syntax = run_bash(["install.sh", "--bogus"], timeout=60)
    t.eq("未知选项退出码 2", syntax.returncode, 2)
    t.contains("未知选项有中文提示", syntax.stderr, "未知选项")
    helped = run_bash(["install.sh", "--help"], timeout=60)
    t.eq("--help 退出 0", helped.returncode, 0)
    t.contains("--help 打印用法", helped.stdout, "用法：")
    checked = run_bash(["install.sh", "--check"], timeout=120)
    t.eq("--check 预检通过（CI 需 Python ≥ 3.11）", checked.returncode, 0)
    t.contains("--check 报告通过", checked.stdout, "预检通过")
    dry = run_bash(
        ["install.sh", "--dry-run", "--port", "18077", "--data-dir", str(h.root / "dryrun")],
        timeout=120,
    )
    t.eq("--dry-run 退出 0", dry.returncode, 0)
    t.contains("--dry-run 不落盘且给出初始化链接", dry.stdout, "http://127.0.0.1:18077/setup")
    t.check("--dry-run 实际未创建数据目录", not (h.root / "dryrun").exists())
    bad_port = run_bash(["install.sh", "--port", "99999"], timeout=60)
    t.eq("非法端口 → 退出 1", bad_port.returncode, 1)
    t.contains("非法端口有提示", bad_port.stderr, "1-65535")

    page = PAGE_FILE.read_text(encoding="utf-8")
    t.contains("向导页内嵌中文", page, "初始化向导")
    t.contains("向导页内嵌英文", page, "Setup wizard")
    t.contains("向导页处理永久锁定错误码", page, "setup_already_completed")
    t.contains("向导页含一键复制", page, "navigator.clipboard")
    t.eq("向导页零外部资源", __import__("re").search(r'(?:src|href)="https?://', page), None)
    t.check("向导页三种模式齐备",
            all(mode in page for mode in ("loopback", "tunnel", "domain")))


def group_setup_wizard(t: Any, h: Any) -> None:
    _state_machine(t, h)
    _routes(t, h)
    _guide(t, h)
    _installer(t, h)


GROUPS = {"setup_wizard": group_setup_wizard}
