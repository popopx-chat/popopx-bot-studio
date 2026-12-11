"""P0 加固自检：Query Token、CSRF、凭证加密、身份边界与 A2A 审计。

分组键名 ``hardening`` 由编排层注册进 :data:`app.selftest.SELF_TEST_GROUPS`，
也可以单独跑。所有断言都打在真实路由/真实账本上：不 mock 鉴权、不跳过校验，
唯一的外部依赖是 :class:`Harness` 的假 CLI（本组根本不会启动它）。
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List

from fastapi.testclient import TestClient

from .a2a import A2A_PREFIX, Negotiator, encode_frame
from .agent_admin import ADMIN_PREFIX as AGENT_ADMIN_PREFIX
from .config import load_settings
from .database import Database, SCHEMA_VERSION
from .field_crypto import is_encrypted
from .logging_utils import (
    JsonFormatter,
    bind_request_id,
    bind_trace_id,
    register_known_secrets,
    reset_request_context,
    scrub,
)
from .main import (
    API_PREFIX,
    COOKIE_SESSION_MAX_AGE,
    CSRF_COOKIE,
    CSRF_HEADER,
    OPEN_API_PREFIX,
    TOKEN_COOKIE,
    create_app,
)
from .selftest import Harness, SelfTest


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: List[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(self.format(record))


def _cookie_attrs(response: Any, name: str) -> str:
    for header in response.headers.get_list("set-cookie"):
        if header.startswith(f"{name}="):
            return header
    return ""


# --------------------------------------------------------------------- P0-01/02
def _check_query_token_and_csrf(t: SelfTest, h: Harness) -> None:
    t.section("hardening:query-token")
    stack = h.stack(tag="hardening")
    app = create_app(stack=stack, managed=False)
    client = TestClient(app)
    h._clients.append(client)
    api = API_PREFIX
    auth = h.auth()

    t.eq("默认设置不接受查询串令牌", stack.settings.allow_query_token, False)
    denied = client.get(f"{api}/session", params={"token": "self-test-token"})
    t.eq("查询串令牌被 401 拒绝", denied.status_code, 401)
    t.check("拒绝响应不回显令牌", "self-test-token" not in denied.text, denied.text[:200])
    t.eq("请求头方式仍可用", client.get(f"{api}/session", headers=auth).status_code, 200)
    t.eq("Bearer 方式仍可用",
         client.get(f"{api}/session",
                    headers={"Authorization": "Bearer self-test-token"}).status_code, 200)
    t.eq("错误令牌不泄露期望值",
         client.get(f"{api}/session", headers={"X-Studio-Token": "wrong"}).status_code, 401)

    enabled = load_settings(h.env(STUDIO_ALLOW_QUERY_TOKEN="1"))
    t.eq("显式开关才打开兼容模式", enabled.allow_query_token, True)
    t.check("打开兼容模式会给出弃用警告",
            any("STUDIO_ALLOW_QUERY_TOKEN" in w for w in enabled.startup_warnings),
            str(enabled.startup_warnings))

    t.section("hardening:csrf")
    issue_response = client.post(f"{api}/session/cookie", headers=auth)
    issued = issue_response.json()
    csrf = str(issued["csrf_token"])
    t.check("CSRF Token 长度足够", len(csrf) >= 24, str(len(csrf)))
    t.eq("会话 Cookie 有效期", issued["expires_in"], COOKIE_SESSION_MAX_AGE)
    t.eq("HTTP 下 Secure 关闭", issued["secure"], False)
    t.eq("SameSite 固定 strict", issued["same_site"], "strict")

    token_cookie = _cookie_attrs(issue_response, TOKEN_COOKIE)
    csrf_cookie = _cookie_attrs(issue_response, CSRF_COOKIE)
    t.contains("凭证 Cookie 是 HttpOnly", token_cookie.lower(), "httponly")
    t.contains("凭证 Cookie SameSite=strict", token_cookie.lower(), "samesite=strict")
    t.check("凭证 Cookie 的 CSRF Cookie 可被同源 JS 读取",
            "httponly" not in csrf_cookie.lower(), csrf_cookie)
    t.contains("CSRF Cookie 也限定同站", csrf_cookie.lower(), "samesite=strict")

    cookie_only = client.get(f"{api}/session")
    t.eq("Cookie 可读会话", cookie_only.status_code, 200)
    t.eq("会话标注 Cookie 来源", cookie_only.json()["auth_source"], "cookie")
    t.eq("Cookie 会话要求 CSRF", cookie_only.json()["csrf_required"], True)

    no_origin = client.post(f"{api}/bots", json={"name": "csrf-no-origin", "start": False})
    t.eq("缺少 Origin/Referer 的状态修改被拒", no_origin.status_code, 403)
    t.eq("拒绝走统一错误码", no_origin.json()["error"], "csrf_failed")
    t.contains("拒绝原因点明同源", no_origin.json()["description"], "Origin")
    t.check("CSRF 拒绝不泄露令牌", csrf not in no_origin.text, no_origin.text[:200])
    t.check("CSRF 拒绝带 request_id", bool(no_origin.json().get("request_id")), str(no_origin.json()))
    t.eq("request_id 与响应头一致",
         no_origin.json().get("request_id"), no_origin.headers.get("x-request-id"))

    evil = client.post(f"{api}/bots", json={"name": "csrf-evil", "start": False},
                       headers={"Origin": "https://evil.example", CSRF_HEADER: csrf})
    t.eq("跨站 Origin 被拒", evil.status_code, 403)
    t.contains("跨站原因", evil.json()["description"], "不一致")

    wrong = client.post(f"{api}/bots", json={"name": "csrf-wrong", "start": False},
                        headers={"Origin": "http://testserver", CSRF_HEADER: csrf + "x"})
    t.eq("双重提交不匹配被拒", wrong.status_code, 403)
    t.contains("不匹配原因", wrong.json()["description"], "不匹配")

    created = client.post(f"{api}/bots", json={"name": "csrf-ok", "start": False},
                          headers={"Origin": "http://testserver", CSRF_HEADER: csrf})
    t.eq("同源 + 正确 CSRF 放行", created.status_code, 200)
    t.eq("放行后确实创建", created.json()["bot"]["name"], "csrf-ok")

    referer_ok = client.post(f"{api}/bots", json={"name": "csrf-referer", "start": False},
                             headers={"Referer": "http://testserver/console", CSRF_HEADER: csrf})
    t.eq("无 Origin 时 Referer 同源也可用", referer_ok.status_code, 200)
    referer_bad = client.post(f"{api}/bots", json={"name": "csrf-referer-bad", "start": False},
                              headers={"Referer": "http://evil.example/console", CSRF_HEADER: csrf})
    t.eq("跨站 Referer 被拒", referer_bad.status_code, 403)

    header_post = client.post(f"{api}/bots", json={"name": "csrf-header", "start": False}, headers=auth)
    t.eq("请求头认证的状态修改无需 CSRF", header_post.status_code, 200)
    bearer_post = client.post(f"{api}/bots", json={"name": "csrf-bearer", "start": False},
                              headers={"Authorization": "Bearer self-test-token"})
    t.eq("Bearer 认证的状态修改无需 CSRF", bearer_post.status_code, 200)

    names = [row["name"] for row in client.get(f"{api}/bots", headers=auth).json()["bots"]]
    t.check("所有 CSRF 失败请求都没落库",
            all(name not in names for name in ("csrf-no-origin", "csrf-evil", "csrf-wrong", "csrf-referer-bad")),
            str(names))

    before_get = len(names)
    t.eq("GET 不能触发 Cookie 签发", client.get(f"{api}/session/cookie").status_code, 405)
    t.eq("带写意图参数的 GET 只走只读列表",
         client.get(f"{api}/bots", params={"name": "csrf-get"}, headers=auth).status_code, 200)
    after_get = len(client.get(f"{api}/bots", headers=auth).json()["bots"])
    t.eq("GET 前后 Bot 数量不变", after_get, before_get)

    fresh = TestClient(create_app(stack=stack, managed=False))
    h._clients.append(fresh)
    no_csrf_cookie = fresh.post(
        f"{api}/bots", json={"name": "csrf-no-cookie", "start": False},
        cookies={TOKEN_COOKIE: "self-test-token"},
        headers={"Origin": "http://testserver", CSRF_HEADER: csrf},
    )
    t.eq("缺 CSRF Cookie 被拒", no_csrf_cookie.status_code, 403)
    t.contains("拒绝原因点明双重提交", no_csrf_cookie.json()["description"], "双重提交")
    t.eq("同一 Cookie 仍可读（GET 不是状态修改）",
         fresh.get(f"{api}/session", cookies={TOKEN_COOKIE: "self-test-token"}).status_code, 200)

    secure_client = TestClient(create_app(stack=stack, managed=False), base_url="https://testserver")
    h._clients.append(secure_client)
    secure_response = secure_client.post(f"{api}/session/cookie", headers=auth)
    secure_issued = secure_response.json()
    secure_cookie = _cookie_attrs(secure_response, TOKEN_COOKIE)
    t.eq("HTTPS 下声明 Secure", secure_issued["secure"], True)
    t.contains("HTTPS 的 Set-Cookie 带 secure", secure_cookie.lower(), "secure")

    t.eq("应用没有入站 WebSocket 路由（P0-01 的 WS 面不适用）",
         [route.path for route in app.routes if route.__class__.__name__ == "APIWebSocketRoute"], [])

    logout = client.delete(f"{api}/session/cookie", headers=auth)
    t.eq("登出成功", logout.status_code, 200)
    cleared = _cookie_attrs(logout, TOKEN_COOKIE)
    t.contains("登出清空凭证 Cookie", cleared, "Max-Age=0")
    t.eq("登出后 Cookie 会话失效", client.get(f"{api}/session").status_code, 401)


# ----------------------------------------------------------------------- P0-03
def _check_secret_storage(t: SelfTest, h: Harness) -> None:
    t.section("hardening:secret-storage")
    t.eq("账本 schema 版本", SCHEMA_VERSION, 16)
    stack = h.stack(tag="hardeningsecrets")
    db = stack.db
    bot = db.create_bot("sealedbot", 5386)
    token = str(bot["bot_token"])
    bid = str(bot["id"])

    raw = db.conn.execute(
        "SELECT bot_token, bot_token_hash FROM bots WHERE id = ?", (bid,)
    ).fetchone()
    t.check("Bot 令牌落盘不是明文", raw["bot_token"] != token, raw["bot_token"][:24])
    t.eq("Bot 令牌落盘是完整封套", is_encrypted(raw["bot_token"]), True)
    t.check("Bot 令牌指纹是 64 位十六进制",
            re.fullmatch(r"[0-9a-f]{64}", raw["bot_token_hash"] or "") is not None,
            str(raw["bot_token_hash"])[:16])
    t.eq("按指纹仍能反查", db.get_bot_by_token(token)["id"], bid)
    t.eq("读接口还原明文", db.get_bot(bid)["bot_token"], token)
    t.check("读接口不返回指纹列", "bot_token_hash" not in db.get_bot(bid), str(sorted(db.get_bot(bid))))
    t.check("列表接口也不返回指纹列",
            all("bot_token_hash" not in row for row in db.list_bots()), "hash leaked")

    db.update_bot(bid, bot_token="rotated-token-0001")
    t.eq("轮换后旧令牌失效", db.get_bot_by_token(token), None)
    t.eq("轮换后新令牌可用", db.get_bot_by_token("rotated-token-0001")["id"], bid)

    db.update_bot(bid, webhook_secret="whsec-hardening-123456")
    webhook_raw = db.conn.execute(
        "SELECT webhook_secret FROM bots WHERE id = ?", (bid,)
    ).fetchone()["webhook_secret"]
    t.eq("Webhook Secret 落盘加密", is_encrypted(webhook_raw), True)
    t.eq("Webhook Secret 读回明文", db.get_bot(bid)["webhook_secret"], "whsec-hardening-123456")

    db.set_plugin_config("llm_bridge", {"api_key": "sk-hardening-12345678"}, bot_id=bid, enabled=True)
    plugin_raw = db.conn.execute(
        "SELECT config FROM plugin_configs WHERE bot_id = ? AND plugin_id = 'llm_bridge'", (bid,)
    ).fetchone()["config"]
    t.eq("插件配置整包加密", is_encrypted(plugin_raw), True)
    t.eq("插件配置解密后仍是 JSON",
         db.effective_plugin_config("llm_bridge", bid)[1]["api_key"], "sk-hardening-12345678")

    db.create_provider("HardeningProv", "openai", "https://api.example.com/v1",
                       api_key="sk-provider-hardening-123456")
    provider_id = db.list_providers()[0]["id"]
    provider_raw = db.conn.execute(
        "SELECT api_key FROM model_providers WHERE id = ?", (provider_id,)
    ).fetchone()["api_key"]
    t.eq("Provider Key 落盘加密", is_encrypted(provider_raw), True)
    t.eq("Provider Key 读回明文", db.get_provider(provider_id)["api_key"],
         "sk-provider-hardening-123456")

    guest_token = "guest-token-hardening-0123456789"
    link = db.create_guest_link(bid, guest_token)
    guest_raw = db.conn.execute(
        "SELECT token, token_hash FROM guest_links WHERE link_id = ?", (link["link_id"],)
    ).fetchone()
    t.check("访客令牌落盘不是明文", guest_raw["token"] != guest_token, guest_raw["token"][:24])
    t.eq("访客令牌落盘是完整封套", is_encrypted(guest_raw["token"]), True)
    t.check("访客令牌指纹是 64 位十六进制",
            re.fullmatch(r"[0-9a-f]{64}", guest_raw["token_hash"] or "") is not None,
            str(guest_raw["token_hash"])[:16])
    t.eq("按明文令牌仍能反查", db.get_guest_link(token=guest_token)["link_id"], link["link_id"])
    t.eq("读接口还原访客令牌", db.get_guest_link(link["link_id"])["token"], guest_token)
    t.check("访客列表不返回指纹列",
            all("token_hash" not in row for row in db.list_guest_links(bid)), "hash leaked")
    t.eq("重复访客令牌仍被唯一性拦下",
         isinstance(_try(lambda: db.create_guest_link(bid, guest_token)), Exception), True)

    t.section("hardening:legacy-migration")
    legacy_path = h.root / "hardening_legacy.db"
    legacy = Database(legacy_path)
    legacy.migrate()
    plain = legacy.create_bot("legacyhard", 5387)
    plain_token = str(plain["bot_token"])
    legacy.update_bot(str(plain["id"]), webhook_secret="whsec-legacy-123456")
    legacy.create_guest_link(str(plain["id"]), "guest-legacy-token-0123456789")
    legacy.set_plugin_config("legacy_plugin", {"api_key": "sk-legacy-12345678"},
                             bot_id=str(plain["id"]), enabled=True)
    legacy.create_provider("LegacyProv", "openai", "https://api.example.com/v1",
                           api_key="sk-provider-legacy-123456")
    legacy_raw = legacy.conn.execute(
        "SELECT bot_token, webhook_secret FROM bots WHERE id = ?", (plain["id"],)
    ).fetchone()
    t.eq("迁移前确实是明文", is_encrypted(legacy_raw["bot_token"]), False)
    legacy.close()

    reopened = Database(legacy_path)
    cipher = _cipher_of(stack)
    sealed = reopened.attach_field_cipher(cipher)
    t.check("迁移确实封存了四类行", sealed >= 4, str(sealed))
    upgraded = reopened.conn.execute(
        "SELECT bot_token, webhook_secret, bot_token_hash FROM bots WHERE id = ?", (plain["id"],)
    ).fetchone()
    t.eq("旧 Bot 令牌已升级为密文", is_encrypted(upgraded["bot_token"]), True)
    t.eq("旧 Webhook Secret 已升级为密文", is_encrypted(upgraded["webhook_secret"]), True)
    t.eq("旧令牌补齐指纹后仍可反查",
         reopened.get_bot_by_token(plain_token)["id"], str(plain["id"]))
    guest_row = reopened.conn.execute(
        "SELECT token FROM guest_links WHERE bot_id = ?", (plain["id"],)
    ).fetchone()
    t.eq("旧访客令牌已升级为密文", is_encrypted(guest_row["token"]), True)
    t.eq("旧访客令牌仍可反查",
         reopened.get_guest_link(token="guest-legacy-token-0123456789")["bot_id"], str(plain["id"]))
    plugin_row = reopened.conn.execute(
        "SELECT config FROM plugin_configs WHERE bot_id = ?", (plain["id"],)
    ).fetchone()
    t.eq("旧插件配置已升级为密文", is_encrypted(plugin_row["config"]), True)
    provider_row = reopened.conn.execute(
        "SELECT api_key FROM model_providers WHERE name = 'LegacyProv'"
    ).fetchone()
    t.eq("旧 Provider Key 已升级为密文", is_encrypted(provider_row["api_key"]), True)
    t.eq("再次迁移幂等", reopened.attach_field_cipher(cipher), 0)
    reopened.close()


def _cipher_of(stack: Any) -> Any:
    from .field_crypto import cipher_from_settings

    return cipher_from_settings(stack.settings)


def _try(fn: Any) -> Any:
    try:
        fn()
        return None
    except Exception as exc:  # noqa: BLE001 - 只用于断言「确实抛错」
        return exc


# ----------------------------------------------------------------------- P0-04
def _check_identity_matrix(t: SelfTest, h: Harness) -> None:
    t.section("hardening:identity-boundary")
    stack = h.stack(tag="hardeningmatrix")
    client = TestClient(create_app(stack=stack, managed=False))
    h._clients.append(client)
    auth = h.auth()
    db = stack.db
    bot = db.create_bot("matrixbot", 5388)
    bot_token = str(bot["bot_token"])
    issued = client.post(f"{AGENT_ADMIN_PREFIX}/guest/links", headers=auth,
                         json={"bot_id": str(bot["id"])})
    t.eq("矩阵用访客链接可签发", issued.status_code, 200)
    guest_token = str(issued.json()["link"]["token"])
    t.check("访客令牌与 Bot 令牌不同源", guest_token != bot_token)

    admin_get = client.get(f"{API_PREFIX}/session")
    t.eq("无凭证的管理面是 401", admin_get.status_code, 401)

    bot_as_admin = client.get(f"{API_PREFIX}/session",
                              headers={"X-Studio-Token": bot_token})
    t.eq("Bot 令牌不能登管理面", bot_as_admin.status_code, 401)
    bot_bearer_as_admin = client.get(f"{API_PREFIX}/session",
                                     headers={"Authorization": f"Bearer {bot_token}"})
    t.eq("Bot Bearer 不能登管理面", bot_bearer_as_admin.status_code, 401)

    guest_as_admin = client.get(f"{API_PREFIX}/session",
                                headers={"X-Studio-Token": guest_token})
    t.eq("访客令牌不能登管理面", guest_as_admin.status_code, 401)
    guest_query_as_admin = client.get(f"{API_PREFIX}/session", params={"token": guest_token})
    t.eq("访客令牌放查询串也无效", guest_query_as_admin.status_code, 401)
    guest_cookie_as_admin = client.get(f"{API_PREFIX}/session",
                                       cookies={TOKEN_COOKIE: guest_token})
    t.eq("访客令牌放 Cookie 也无效", guest_cookie_as_admin.status_code, 401)

    admin_as_bot = client.get(f"{OPEN_API_PREFIX}/getMe",
                              headers={"Authorization": "Bearer self-test-token"})
    t.eq("管理令牌不能当 Bot 令牌", admin_as_bot.status_code, 401)
    t.eq("Bot 面拒绝文案不点名管理令牌",
         admin_as_bot.json()["description"], "Bot Token 无效或对应 Bot 已删除")
    admin_path = client.get(f"{OPEN_API_PREFIX}/bot{'self-test-token'}/getMe")
    t.eq("管理令牌嵌路径也无效", admin_path.status_code, 401)

    bot_ok = client.get(f"{OPEN_API_PREFIX}/getMe",
                        headers={"Authorization": f"Bearer {bot_token}"})
    t.eq("Bot 身份访问自己的面正常", bot_ok.status_code, 200)
    t.eq("Bot 面不回显令牌", "bot_token" in json.dumps(bot_ok.json()), False)

    as_guest = client.get(f"/book/{guest_token}")
    t.eq("访客令牌只打开访客页", as_guest.status_code, 200)
    t.check("访客页不泄露管理令牌", "self-test-token" not in as_guest.text, as_guest.text[:200])

    bad_guest = client.get("/book/not-a-signed-guest-token")
    t.check("伪造访客令牌进不了门户", bad_guest.status_code != 200, str(bad_guest.status_code))
    admin_in_guest = client.get("/book/self-test-token")
    t.check("管理令牌不能换访客身份", admin_in_guest.status_code != 200,
            str(admin_in_guest.status_code))
    t.check("访客拒绝页不回显令牌", "self-test-token" not in admin_in_guest.text,
            admin_in_guest.text[:200])


# ----------------------------------------------------------------------- P0-05
def _check_a2a_audit(t: SelfTest, h: Harness) -> None:
    t.section("hardening:a2a-audit")
    db = h.database("hardening_a2a")
    clock = 1_800_000_000.0
    key = b"p0-a2a-session-key-material-0123456789"
    nego = Negotiator(db, clock=lambda: clock, key_provider=lambda peer: key)
    opened = h.async_run(
        nego.start, "bot_p0a", "peer_p0",
        owner_slots=[{"start": clock + 3600.0, "end": clock + 7200.0}],
        duration_minutes=60, owner_tz="UTC", peer_tz="UTC",
        window=(clock, clock + 86400.0),
    )
    nid = str(opened["negotiation_id"])
    slot = {"start": clock + 3600.0, "end": clock + 7200.0}

    forged = encode_frame("counter", {"slots": [slot]}, negotiation_id=nid,
                          sender="peer_p0", key=b"not-the-key", ts=clock)
    t.eq("错误签名被拒", h.async_run(nego.inbound, "bot_p0a", forged,
                                     peer_identity="peer_p0")["reason"], "signature")
    t.eq("缺失签名被拒", h.async_run(nego.inbound, "bot_p0a", A2A_PREFIX + "onlyblob",
                                     peer_identity="peer_p0")["reason"], "frame")
    stale = encode_frame("counter", {"slots": [slot]}, negotiation_id=nid,
                         sender="peer_p0", key=key, ts=clock - 3600.0)
    t.eq("过期帧被拒", h.async_run(nego.inbound, "bot_p0a", stale,
                                   peer_identity="peer_p0")["reason"], "expired")
    tampered = encode_frame("sync", {}, negotiation_id=nid, sender="peer_p0", key=key, ts=clock)
    blob, signature = tampered[len(A2A_PREFIX):].split(".", 1)
    flipped = ("A" if blob[10] != "A" else "B")
    tampered = A2A_PREFIX + blob[:10] + flipped + blob[11:] + "." + signature
    t.eq("篡改帧体被拒", h.async_run(nego.inbound, "bot_p0a", tampered,
                                     peer_identity="peer_p0")["reason"], "signature")
    replay_frame = encode_frame("sync", {}, negotiation_id=nid, sender="peer_p0", key=key, ts=clock)
    first = h.async_run(nego.inbound, "bot_p0a", replay_frame, peer_identity="peer_p0")
    t.eq("首帧被接受", first["accepted"], True)
    t.eq("重放帧被拒", h.async_run(nego.inbound, "bot_p0a", replay_frame,
                                   peer_identity="peer_p0")["reason"], "replay")
    wrong_sender = encode_frame("counter", {"slots": [slot]}, negotiation_id=nid,
                                sender="mallory", key=key, ts=clock)
    t.eq("冒名发送方被拒", h.async_run(nego.inbound, "bot_p0a", wrong_sender,
                                       peer_identity="peer_p0")["reason"], "wrong_peer")
    cross = encode_frame("counter", {"slots": [slot]}, negotiation_id=nid,
                         sender="peer_p0", key=key, ts=clock)
    other = h.async_run(nego.inbound, "bot_p0attacker", cross, peer_identity="peer_p0")
    t.eq("别的 Bot 不能接管协商", other["accepted"], False)
    t.eq("攻击者名下没有提案", len(db.list_proposals("bot_p0attacker", status="pending")), 0)

    owner_rows = db.recent_negotiations("bot_p0a", stage="a2a", level="warn")
    attacker_rows = db.recent_negotiations("bot_p0attacker", stage="a2a", level="warn")
    rejected_details = " | ".join(str(row.get("detail") or "") for row in owner_rows)
    t.eq("失败审计覆盖签名错误", "signature" in rejected_details, True)
    t.eq("失败审计覆盖缺签名", "frame" in rejected_details, True)
    t.eq("失败审计覆盖过期", "expired" in rejected_details, True)
    t.eq("失败审计覆盖重放", "replay" in rejected_details, True)
    t.eq("失败审计覆盖冒名", "发送方" in rejected_details, True)
    t.check("跨界尝试在攻击者名下留痕",
            any("无法落账" in str(row.get("detail") or "") for row in attacker_rows),
            str(attacker_rows[:2]))
    all_rows = json.dumps(owner_rows + attacker_rows, ensure_ascii=False)
    t.check("审计里没有原始帧", A2A_PREFIX not in all_rows, all_rows[:200])
    t.check("审计里没有会话密钥", key.decode("utf-8") not in all_rows, all_rows[:200])
    t.check("审计里没有竞品令牌材料", "not-the-key" not in all_rows, all_rows[:200])
    t.check("协商结果不回显密钥", key.decode("utf-8") not in json.dumps(first), str(first))
    t.check("提案仍只有主人一份", len(db.list_proposals("bot_p0a", status="open")) == 0, "unexpected")


# ------------------------------------------------------------------- P2-02/03
def _check_logging(t: SelfTest, h: Harness) -> None:
    t.section("hardening:logging")
    known = "p0-log-secret-abcdef123456"
    register_known_secrets([known])
    t.eq("已知密钥被替换", scrub(f"token={known}"), "token=****")
    t.contains("Bearer 形状被脱敏", scrub("Authorization: Bearer abcdefghijklmnop"), "Bearer ****")
    t.contains("sk- 形状被脱敏", scrub("api_key: sk-abcdefghij"), "****")

    rid = bind_request_id("req_hardening_0001")
    tid = bind_trace_id("trace_hardening_0001")
    try:
        record = logging.LogRecord("popopx.hardening", logging.INFO, __file__, 1,
                                   "hello %s", (known,), None)
        record.component = "hardening"
        record.operation = "probe"
        record.secret_extra = known
        payload = json.loads(JsonFormatter().format(record))
        t.eq("JSON 日志带 request_id", payload["request_id"], "req_hardening_0001")
        t.eq("JSON 日志带 trace_id", payload["trace_id"], "trace_hardening_0001")
        t.eq("已知密钥不出现在消息里", payload["message"], "hello ****")
        t.check("白名单外字段不落日志", "secret_extra" not in payload, str(payload))
        t.check("整行不含已知密钥", known not in json.dumps(payload), json.dumps(payload)[:200])
        t.eq("非法 request id 被替换", bind_request_id("bad id!").var.get()[:4], "req_")
    finally:
        reset_request_context(rid, tid)

    stack = h.stack(tag="hardeninglog")
    client = TestClient(create_app(stack=stack, managed=False))
    h._clients.append(client)
    access = logging.getLogger("popopx.studio.access")
    capture = _Capture()
    capture.setFormatter(JsonFormatter())
    access.addHandler(capture)
    old_level = access.level
    access.setLevel(logging.INFO)
    try:
        response = client.get(f"{API_PREFIX}/session", headers=h.auth(),
                              params={"locale": "de", "token": known})
        t.eq("请求成功", response.status_code, 200)
        t.check("响应回显 request_id", bool(response.headers.get("x-request-id")),
                str(dict(response.headers)))
        t.check("request_id 形状正确",
                re.fullmatch(r"req_[0-9a-f]{16}", response.headers.get("x-request-id", "")) is not None,
                response.headers.get("x-request-id", ""))
        t.check("确实记录了访问日志", bool(capture.lines), "no access log")
        line = json.loads(capture.lines[-1])
        t.eq("访问日志只记 path", line.get("path"), f"{API_PREFIX}/session")
        t.eq("访问日志带状态码", line.get("status"), 200)
        t.check("访问日志不含查询串", "locale=" not in capture.lines[-1] and "token=" not in capture.lines[-1],
                capture.lines[-1][:200])
        t.check("访问日志不含令牌", known not in capture.lines[-1], capture.lines[-1][:200])
        custom = client.get(f"{API_PREFIX}/session", headers={**h.auth(), "X-Request-ID": "req_custom_0001"})
        t.eq("合法 X-Request-ID 被沿用", custom.headers.get("x-request-id"), "req_custom_0001")
        injected = client.get(f"{API_PREFIX}/session",
                              headers={**h.auth(), "X-Request-ID": "bad id with spaces"})
        t.check("非法 X-Request-ID 被替换",
                re.fullmatch(r"req_[0-9a-f]{16}", injected.headers.get("x-request-id", "")) is not None,
                injected.headers.get("x-request-id", ""))
    finally:
        access.removeHandler(capture)
        access.setLevel(old_level)


def _check_error_envelope(t: SelfTest, h: Harness) -> None:
    t.section("hardening:errors")
    stack = h.stack(tag="hardeningerrors")
    client = TestClient(create_app(stack=stack, managed=False))
    h._clients.append(client)
    invalid = client.post(f"{AGENT_ADMIN_PREFIX}/orch/grants/not-a-number/toggle",
                          headers=h.auth())
    t.eq("路径参数类型错误是 422", invalid.status_code, 422)
    body = invalid.json()
    t.eq("422 用统一封套", sorted(body), ["description", "error", "error_code", "ok", "problems", "request_id"])
    t.eq("422 错误串稳定", body["error"], "invalid_request")
    t.check("422 不回显原始输入", "not-a-number" not in invalid.text, invalid.text[:200])
    t.eq("422 带 request_id", body["request_id"], invalid.headers.get("x-request-id"))
    t.check("422 问题列表只给位置与原因",
            all(sorted(problem) == ["loc", "msg"] for problem in body["problems"]), str(body["problems"]))

    from fastapi import FastAPI
    from .errors import install_error_handlers

    probe = FastAPI()
    install_error_handlers(probe)

    @probe.get("/boom")
    async def boom() -> Dict[str, Any]:
        raise RuntimeError("p0-secret-internal-message")

    crash = TestClient(probe, raise_server_exceptions=False).get("/boom")
    t.eq("未处理异常折叠为 500", crash.status_code, 500)
    t.eq("500 错误串稳定", crash.json()["error"], "internal")
    t.check("500 不回显异常正文", "p0-secret-internal-message" not in crash.text, crash.text[:200])
    t.check("500 响应不含堆栈", "Traceback" not in crash.text, crash.text[:200])


def group_hardening(test: SelfTest, h: Harness) -> None:
    """P0 五项加固的回归闸门；全部走真实应用装配。"""
    _check_query_token_and_csrf(test, h)
    _check_secret_storage(test, h)
    _check_identity_matrix(test, h)
    _check_a2a_audit(test, h)
    _check_logging(test, h)
    _check_error_envelope(test, h)


GROUPS = {"hardening": group_hardening}
